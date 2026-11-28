# P3 算子极限优化（CPU / VexRiscv RV32IM）

本目录对运行在 **CPU（VexRiscv RV32IM，4 KiB I/D cache，100 MHz）** 上的 **P3 算子**
（NanoChat MoE 专家算子 `mini_native_scalar_expert` = gate/up/SiLU/down 的 W8A8 INT8 链）
进行算法 + 电路的极限优化，验证无时序违例，并把成果体现在问答响应时间上。

`source/` 全程只读，未做任何修改；所有产物只写入本目录。

## 目录

```
p3-optimize/
├── README.md              # 本文件：目标、方法、结论
├── analysis/              # P3 热点与可优化点分析
├── firmware/              # 基线与优化版 P3 固件（RV32IM 裸机 C）
├── vectors/               # 真实 P3 I/O 测试向量（从功能模型捕获）
├── tools/                 # 向量提取器、评估脚本
├── rtl/                   # VexRiscv RTL（基线/优化副本）+ Verilator testbench
├── synth/                 # OpenROAD 综合 + 时序签核（SKY130HD, 100 MHz）
├── evidence/              # 周期日志、输出比对、时序报告、端到端结果
└── reproduce.sh           # 一键复现
```

## 结论（摘要）

详见 `evidence/SUMMARY.md`。

- **算法优化**（`firmware/expert_algo.c`，bit-exact）：hoist 缩放验证/计算 +
  q5.11 特化为移位（消除 32 次 64 位除法）+ q22 参数预计算 + 循环展开。
  P3 单次 48,745 → 13,188 周期（**↓73.0%**）。
- **电路优化**（`synth/p3_dot4.v` + `firmware/expert_circuit.c`）：CPU 紧耦合
  INT8 4 路点积计算寄存器（无 DMA，CPU 驱动）。P3 单次再降到 12,193 周期
  （**vs baseline ↓75.0%**）。
- **Phase-1 极限优化**（`firmware/expert_optimized.c` + `synth/p3_dot4.v` 升级为 dot16 +
  `rtl/VexRiscv_Full_4k.v` m2mPipe 绕过）：S1 q22 拆位除法 + S2 权重预打包 + S3 bf16 定点乘 +
  S4 整数缩放乘 + S5 内联 silu + S7 per-j 管线 + 批量加载 + MSB LUT +
  dot16 硬件（4A+4B, 16 乘法器, 事务 512→248）+ VexRiscv m2mPipe 寄存器级绕过（load 8.20→7.20 cyc）。
  P3 单次再降到 **5,898 周期（vs baseline ↓87.9%, vs circuit ↓51.6%）**。
  sqrt5 响应时间 100.87 → **98.60 ms（↓2.3%）**。
  详见 `evidence/phase1-results.md`。
- **时序**：dot4 在 SKY130HD 100 MHz 下综合级 WNS **+3.09 ns**；布线后含寄生 STA
  WNS **+0.26 ns**（均 MET，无违例）。
- **真实 SoC RTL**（直接测量，VexRiscv+LiteX SoC RTL，仅换 P3 expert）：`根号五等于几`
  全生成 11,080,339 → **10,136,521 周期 = 110.80 → 101.37 ms（↓8.5%）**，P3 ↓52%，
  输出 token bit-identical。objcopy 保 `student_mini_native_nano.c` 字节不变（避免代码布局回归）。
- **完整物理设计**（前端+后端，对齐 baseline 步骤）：ORFS/yosys 综合 + OpenROAD 全后端
  （floorplan→PDN→place→CTS→route→**antenna 修复**→filler→寄生提取→STA→`6_final.{def,sdc,spef,v}`+GDS+
  `completion.json`），detailed_route **0 DRC 违例**，antenna 修复后 0 违例（插 1 二极管），
  布线后含寄生 STA setup +0.26 ns / hold +0.50 ns（MET）。产物在 `evidence/phys/`，
  与 baseline `physical/cpu/top/` 同流程同产物集（baseline CPU top WNS 0.065 ns / DRC 0 / antenna 0）。
- **dot4 功耗**：post-route `report_power`（SPEF+sky130hd liberty）= **0.575 mW**
  （internal 0.427 + switching 0.147 + leakage ~0）；CPU SoC 功耗沿用 baseline（硬件未改）。
- **发布包签核**：`release.json`(**7/7 门 PASS, status=COMPLETE**) + `MANIFEST.sha256`(65 文件) +
  `evidence-index.json`(30 证据) + `report.html` + `verify_release.py`（verify 0 bad）。
- **端到端**（直接测量，同一 VexRiscv RTL，仅换 P3 固件）：`根号五等于几`
  全生成 11,692,763 → 10,087,108 周期 = **116.93 → 100.87 ms（↓13.7%）**，
  输出 token 位级一致。standalone 基线与真实 LiteX RTL 基线（11,080,339）差 5.5%。

## 边界

- 周期测量在真实 VexRiscv RV32IM RTL（Verilator 5.040）上，单 hart、单周期 Wishbone SRAM；
  p3_dot4 由 `rtl/tb.cpp` 按 `synth/p3_dot4.v` 行为精确建模（组合读 + 寄存器写）。
- 物理设计：前端 ORFS+yosys 0.69 综合，后端自定义 OpenROAD 脚本（`synth/orfs/backend.tcl`）
  全流程 floorplan→PDN→place→CTS→route→filler→寄生提取→STA→DEF/GDS；SKY130HD 100 MHz；
  detailed_route 0 DRC 违例；布线后含寄生 STA setup +0.26 ns（MET）。物理对象为优化后新增的
  dot4 电路（VexRiscv 核心沿用 source/ 已签核物理实现，未改）。
- 端到端为**直接测量**（同一 standalone RTL，仅 P3 固件不同，其余阶段用源树原码）；
  standalone 基线与真实 LiteX RTL 基线差 5.5%，方向一致。
- 不涉及 route A 专用加速器。
- 不是 sign-off 级 antenna/金属密度全检（TritonRoute DRC 0 违例）；dot4 功耗为默认活动估计
  （trace-driven gatesim 程序已构建于 `synth/gatesim-build/`，可后续用 SAIF 精化）。
