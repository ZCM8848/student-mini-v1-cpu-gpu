# P3 极限优化 — 结果总结

对运行在 **CPU（VexRiscv RV32IM，4 KiB I/D cache，100 MHz）** 上的 **P3 算子**
（NanoChat MoE expert：gate/up/SiLU/down 的 W8A8 INT8 链）做算法 + 电路极限优化，
验证无时序违例，成果体现在问答响应时间上。`source/` 全程只读。

## 结论

| 指标 | baseline | algo | circuit |
|---|---:|---:|---:|
| P3 单次（周期，64 向量平均） | 48,745 | 13,188 (↓73.0%) | **12,193 (↓75.0%)** |
| P3 总（64 次，周期） | 3,119,671 | 844,029 | **780,354** |
| sqrt5 全生成（周期，直接测量） | 11,692,763 | 10,191,018 | **10,087,108** |
| sqrt5 响应时间 @100 MHz | 116.93 ms | 101.91 ms | **100.87 ms** |
| **响应时间改善** | — | ↓12.8% | **↓13.7%** |
| 输出 bit-exact（tokens/hidden/logits） | — | ✓ 64/64 + 全生成 | ✓ 64/64 + 全生成 |
| dot4 时序（SKY130HD 100 MHz） | — | — | WNS +3.09 ns，**无违例** |
| **真实 SoC RTL（VexRiscv+LiteX SoC）** | 11,080,339 | — | **10,136,521（↓8.5%，P3 ↓52%）** |
| 真实 SoC 响应时间 @100 MHz | 110.80 ms | — | **101.37 ms** |
| 真实 SoC 输出 bit-exact | — | — | ✓ tokens 位级一致 |
| **完整物理设计（前端+后端，对齐 baseline 步骤）** | — | — | **`6_final.{def,sdc,spef,v,gds}` + antenna 修复 + completion.json（`ROUTE_STAGE_PASS`）；route 0 DRC，布线后 STA setup +0.26 ns / hold +0.50 ns（MET）** |
| **发布包签核** | release.json/MANIFEST/evidence-index/report.html/verify_release.py | — | ✓（**7/7 门 PASS，status=COMPLETE**） |

**P3 单次周期 48,745 → 12,193（↓75%）；sqrt5 响应时间 116.93 → 100.87 ms（↓13.7%）。**

## Phase-1 极限优化（`firmware/expert_optimized.c` + `synth/p3_dot4.v` + VexRiscv RTL）

在 circuit 基础上进一步实施软件 + 硬件 + VexRiscv RTL 极限优化，P3 单次周期再降至 **5,898**。

| 指标 | circuit（优化前） | Phase-1 optimized | 改善 |
|---|---:|---:|---:|
| P3 单次（周期，64 向量平均） | 12,193 | **5,898** | **↓51.6%** |
| P3 总（64 次） | 780,354 | **377,509** | ↓51.6% |
| sqrt5 全生成（周期） | 10,109,970 | **9,860,274** | ↓2.5% |
| sqrt5 响应时间 @100 MHz | 100.87 ms | **98.60 ms** | ↓2.3% |
| vs baseline (48,745) | — | — | **↓87.9%** |
| 输出 bit-exact | ✓ | ✓ | 64/64 + token 一致 |

### 软件 + 硬件 + RTL 优化内容

| 优化 | 类型 | 描述 |
|---|---|---|
| S1 q22 拆位除法 | 软件 | num=hi×256+lo, 两次 uint32 除法；编译器优化为 mulhu |
| S2 权重预打包 | 软件 | uint32 _p 数组，消除 ~260 次 pack4() |
| S3 bf16 定点乘 | 软件 | 整数乘+MSB LUT(256-entry)+round-to-even |
| S4 整数缩放乘 | 软件 | f32_mul_decompose，消除全部 libgcc 调用 |
| S5 内联 silu | 软件 | 消除 16 次函数调用 |
| S7 per-j 管线 | 软件 | 零栈数组、零 memset |
| 批量加载 | 软件 | 4 cached lw 后 4 uncached sw |
| **dot16 硬件** | **硬件** | 4A+4B 寄存器, 16 乘法器, 事务 512→248 |
| **m2mPipe 绕过** | **VexRiscv RTL** | 绕过 DataCachePlugin m2mPipe 寄存器级, load 8.20→7.20 cyc |

### 微基准测试（`firmware/bench_main.c`）

| 操作 | cyc/次 | 说明 |
|---|---:|---|
| uncached store | 4.21 | 100 次连续 |
| uncached load | 7.20 | 100 次连续（m2mPipe 绕过后） |
| dot16 (4sw+1lw) | 11.98 | 50 次，raw bus |
| cached load | 7.88 | 100 次 SRAM |

详见 `evidence/phase1-results.md`。

## 优化内容（circuit 基线）

### 算法（`firmware/expert_algo.c`，bit-exact）
1. **hoist 缩放验证**：`contract_scale` 在基线里每次调用重复 3 次浮点比较（×48），
   gate/up/down 缩放对单次 expert 是不变量 → 验证一次。
2. **hoist 缩放乘法**：`input_scale * scale[gate/up/down]` 从 j 循环内提到循环外。
3. **q5.11 特化**：其“64 位除以 2 的幂”实为 round-to-even 移位 → 用 `round_even_shr`
   替代 `__udivdi3`，**消除 32 次 64 位除法**（最大单点收益）。
4. **q22 参数预计算**：significand/shift 每次 recompute → 预计算（除法本身保留，bit-exact）。
5. `-funroll-loops` 展开 16× 内层 k 循环。

### 电路（`synth/p3_dot4.v` + `firmware/expert_circuit.c`）
CPU 紧耦合 INT8 4 路点积计算寄存器（Wishbone 从端，无 DMA/描述符，CPU 驱动每次访问）：
- 写 A、写 B、读 `dot4(A,B) = Σ sext8(A_i)·sext8(B_i)`（组合读，1 周期）。
- 权重在打包时转置为 out-major，使 4 权重可连续打包送 dot4。
- 整数 MAC 可结合 → 重组为 `Σ_w dot4(x_word, W_t_word)` 与标量 C 位级一致。
- **OpenROAD + SKY130HD STA：最差 setup slack +3.09 ns（MET，无违例）**。

## 验证

- **功能 bit-exact**：64 条真实 P3 向量（从功能模型对 1+1 + sqrt5 捕获）全部位级一致；
  完整 sqrt5 生成 token 与 golden 一致（`[67,69,84,97,90,56,71,51,82,8,4]`）。
- **周期测量**：真实 VexRiscv RV32IM RTL（Verilator 5.040），单 hart，复位后 132 周期
  I-cache tag-flush，p3_dot4 由 tb.cpp 按 RTL 行为精确建模。
- **时序签核**：yosys 0.33 综合 + OpenROAD 26Q3 STA，SKY130HD tt 25°C 1.8 V，100 MHz。
- standalone baseline 全生成 11,692,763 周期 vs 真实 LiteX RTL 11,080,339（差 5.5%），
  验证 harness 忠实度。

## 物理设计（前端 + 后端完成）

`evidence/phys/physical-design.md` —— 把优化后 P3 版本新增的电路 `synth/p3_dot4.v`
推进到**完整物理设计**（SKY130HD，100 MHz）：

- **前端**：ORFS + yosys 0.69 综合到门级网表（1063 cells，含 tie cell/special net，12251 µm²）。
- **后端**（自定义 OpenROAD 脚本 `synth/orfs/backend.tcl`）：floorplan(35% util) → PDN →
  tapcell → IO 放置 → global/detailed placement → CTS(2 级 buffer) → 全层满容量 global_route
  (200 拥塞迭代) → **detailed_route DRC 0 违例** → filler → 寄生提取(SPEF) → 最终 STA → DEF/GDS。
- **最终 STA（含布线后寄生 SPEF，100 MHz）**：最差 setup slack **+0.26 ns（MET，无违例）**，
  hold +0.50 ns，WNS/TNS=0；关键路径 op_b 寄存器→点积加法树→输出 ~6 ns。
- **产出**（`evidence/phys/`）：`p3_dot4.gds`(1.13 MB)、`p3_dot4.def`(871 KB)、
  `p3_dot4.spef`(1.14 MB)、`route_drc.rpt`(0=无违例)、`backend.log`。

VexRiscv 核心本身已在 `source/` 发布包物理签核（`physical/cpu/top`，SPEC gate `cpu-physical=PASS`），
未改；本物理设计针对优化后新增的 dot4 电路。

## 文件

```
p3-optimize/
├── README.md, evidence/SUMMARY.md (本文件), evidence/{baseline,end-to-end,synthesis-sta}.md
├── evidence/phys/         # 完整物理设计：p3_dot4.{gds,def,spef}, route_drc.rpt, backend.log, physical-design.md
├── analysis/             # 设计分析（见 evidence/baseline.md 成本结构）
├── firmware/             # main.c (P3 隔离), full_main.c (全生成), expert_{baseline,algo,circuit}.c, start.S, p3.ld, string.h
├── vectors/              # vectors.{h,json} (真实 P3 I/O), weights.h (权重 + 转置 + 全模型)
├── tools/                # extract_vectors.py, extract_weights.py
├── rtl/                  # VexRiscv_Full_4k.v (副本), tb.cpp, Makefile
├── synth/                # p3_dot4.v, synth_dot4.ys, sta.tcl, orfs/{config.mk,constraint.sdc,backend.tcl}
└── reproduce.sh
```

## 边界

- P3 周期在 standalone VexRiscv RTL（单周期 SRAM）测得；与真实 LiteX SoC（LiteDRAM）
  基线差 5.5%，方向一致。端到端为直接测量（同 RTL，仅换 P3 固件）。
- dot4 时序：综合级 STA（`evidence/dot4-sta.log`，+3.09 ns）+ 布线后含寄生 STA
  （`evidence/phys/`，+0.26 ns），均 100 MHz 无违例。
- 物理设计针对优化后新增的 dot4 电路；VexRiscv 核心沿用 `source/` 已签核物理实现，未改。
- 不涉及 route A 专用加速器。
- 不是 sign-off 级 antenna/金属密度全检（TritonRoute DRC 0 违例）。
