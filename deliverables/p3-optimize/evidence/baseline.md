# P3 基线测量（VexRiscv RV32IM RTL, Verilator 5.040）

测量日期：2026-11-20。方法见 `../rtl/tb.cpp` + `../rtl/Makefile`（`make run P3_IMPL=baseline`）。

## 设置

- 核心：`VexRiscv_Full_4k.v`（工作区副本，SHA 见 `../rtl/VexRiscv_Full_4k.v`），RV32IM 单 hart，4 KiB I/D cache。
- 内存：1 MiB 单周期 Wishbone SRAM（零等待），IO 在 0xF0000000（uncached，bit31=1 触发 DataCache bypass）。
- 固件：`firmware/expert_baseline.c` = 源树 `mini_native_scalar_expert` 逐字副本（SHA 绑定 `source/`），+ `source/.../operator_scalar.c`（course_* 原语，未改）。链接 `-lgcc`（软浮点/64 位除法 helper）。
- 输入：64 条真实 P3 向量（`vectors/vectors.h`），从功能模型对 `1+1等于几`(26) + `根号五等于几`(38) 捕获。
- 时钟：复位后约 132 周期 InstructionCache tag-flush，之后开始取指。

## 结果

```
SUMMARY calls=64 passed=64 total_expert_cycles=3119671 final_result=64 end_cycle=3121248
```

- **功能正确**：64/64 输出与 golden 位级一致（`final_result=64`）。
- **总 P3 周期**：3,119,671（64 次调用）。
- **平均每次**：48,745 周期（min ≈ 48,207，max ≈ 50,219）。
- 完整日志：`../rtl/build/run-baseline.log`。

## 端到端基线

基线 `根号五等于几` 真实 RTL 总周期 = **11,080,339**（来自 `../../ask-1plus1-cpu-gpu/rtl/evidence/cpu-rtl.json`，含 cache、LiteX SoC）。

P3 调用数（sqrt5）= 38。基线 P3 占用 ≈ 38 × 48,745 = **1,852,310 周期**（≈ 16.7% 总响应时间）。

响应时间基线 = 11,080,339 / 100 MHz = **110.80 ms**。

> 注：优化版的端到端结果已由**直接测量**得到（非外推）——见 `end-to-end.md` 的"真实 SoC 直接测量"段：优化版真实 SoC 总周期 10,136,521（↓8.5%），P3 ↓52%，token bit-identical。

## 成本结构（分析）

P3（expert）每次调用 48,745 周期，主要来自（无 FPU，全软浮点 + 64 位除法）：
- 32 次 `course_int32_scale_to_q5_11`（gate+up 缩放）：每次含 3 次浮点比较（`contract_scale` 验证 ~90 cyc）+ 64 位乘 + **64 位除以 2 的幂**（`__udivdi3` ~64 cyc，本可用移位）。
- 16 次 `course_q22_requantize_int8`（SiLU×up 重量化）：验证 ~90 + 64 位乘 + 64 位除以 24 位 significand（~64 cyc）。
- 16 次 `course_silu_q11`（LUT，便宜）+ 16 次 `course_bf16_rne_bits`（含浮点乘）。
- 768 次 INT8 MAC（M 扩展，~2 cyc/次 ≈ 1,500 cyc）。
- 其余：循环/访存/寄存器溢出/函数调用开销。

**可优化点（bit-exact）**：
1. 缩放验证 `contract_scale` 每次调用重复 3 次浮点比较 —— gate/up/down 缩放对单次 expert 是不变量，可 hoist 到循环外（省 ~48×90 ≈ 4,320 cyc）。
2. `input_scale * m->scale[gate/up]` 在 j 循环内重复计算 —— hoist（省 ~32 次浮点乘 ≈ 960 cyc）。
3. q5_11 的"64 位除以 2 的幂"实际是 round-to-even 移位 —— 特化为移位（省 32×~62 ≈ 1,980 cyc，且消除 `__udivdi3` 调用）。
4. q22 的 significand/shift 每次 recompute —— 预计算（缩放不变量）。
5. 内层 k 循环 16× 展开 —— 减少分支/寄存器溢出。

电路优化方向：VexRiscv 执行级增加 INT8 打包 MAC / q5 缩放自定义指令；综合 + STA 验证 100 MHz 无违例。
