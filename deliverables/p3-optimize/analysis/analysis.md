# P3 成本结构与可优化点分析

## P3 算子 = `mini_native_scalar_expert`

源：`source/.../student_mini_native_nano.c`（SHA 绑定，未改）。每次调用对一路由专家
（expert 0/1，offset=expert×256）或共享专家（expert 2，独立权重）执行：

```
gate/up 循环 (j=0..15):
  ga = Σ_{k=0..15} x[k]·gate_w[offset + k*16 + j]   // stride-16 访存
  ua = Σ_{k=0..15} x[k]·up_w[  offset + k*16 + j]
  g  = course_int32_scale_to_q5_11(ga, input_scale*scale_gate)   // 验证 + 64位乘 + 64位除(2的幂)
  u  = course_int32_scale_to_q5_11(ua, input_scale*scale_up)
  intermediate[j] = course_q22_requantize_int8(silu_q11(g)*u, 2^-6)  // 验证 + 64位乘 + 64位除(24位)
down 循环 (j=0..15):
  acc = Σ_{k=0..15} intermediate[k]·down_w[offset + k*16 + j]
  out[j] = course_bf16_rne_bits(acc * 2^-6 * scale_down)   // 浮点乘 + 位操作
```

- 768 次 INT8 MAC；32 次 q5_11；16 次 q22；16 次 silu_q11(LUT)；16 次 bf16。
- VexRiscv RV32IM **无 FPU**，浮点全软浮点（libgcc __gesf2/__mulsf3 等）；64 位除法走 __udivdi3。

## 实测成本（baseline，48,745 周期/次）

| 段 | 估计占比 | 说明 |
|---|---:|---|
| 32× q5_11 | ~大 | 每次含 contract_scale（3 次浮点比较 ~90 cyc）+ 64 位乘 + **64 位除以 2 的幂**（__udivdi3 ~64 cyc，本可用移位）|
| 16× q22 | ~大 | 验证 + 64 位乘 + 64 位除以 24 位 significand（~64 cyc）|
| 16× silu_q11 + bf16 | 小 | LUT 读 + 浮点乘 |
| 768× MAC | 中 | M 扩展 mul（多级流水）+ 加 |
| 其余 | 中 | 循环/访存/寄存器溢出/函数调用 prologue |

## 可优化点（已实现，bit-exact）

1. **缩放验证 hoist**：`contract_scale` 对 gate/up/down 缩放每次 expert 调用重复 48 次 ×3 浮点比较；
   这些缩放对单次 expert 是不变量 → 验证一次（省 ~4,320 cyc）。
2. **缩放乘法 hoist**：`input_scale*scale_*` 从 j 循环内提到循环外（省 ~32 次浮点乘）。
3. **q5.11 特化（最大单点）**：其 `round_divide_even_u64(product, 1<<(-shift))` 除数恒为 2 的幂 →
   实为 round-to-even **移位**。用 `round_even_shr(product, -shift)`（移位+掩码）替代 `__udivdi3`，
   **消除 32 次 64 位除法**（省 ~32×62 ≈ 1,980 cyc，且去掉函数调用开销）。
4. **q22 参数预计算**：significand/shift 每次 recompute → 预计算（除法本身保留，bit-exact）。
5. **循环展开**（`-funroll-loops`）：16× 内层 k 循环，减少分支与寄存器溢出。

实测：算法优化 P3 48,745 → 13,188（↓73.0%），远超预估 —— 说明 64 位除法与浮点验证的实际
开销（含 __udivdi3 的 shift-subtract 软实现、函数调用、寄存器溢出）比静态估计大得多。

## 电路可优化点（已实现）

P3 的 768 次 INT8 MAC 在算法优化后占比上升。加 CPU 紧耦合 **INT8 4 路点积计算寄存器**
（`synth/p3_dot4.v`）：4 个 sext8 乘 + 加法树，1 周期组合读。权重转置为 out-major 后 4 字打包，
整数 MAC 可结合 → 重组为 `Σ_w dot4(x_word, W_t_word)`，bit-exact。实测 P3 再降到 12,193（vs algo ↓7.6%）。
时序：SKY130HD 100 MHz，综合级 WNS +3.09 ns；布线后含寄生 +0.26 ns（均无违例，见 `evidence/phys/`）。

## 真实 SoC 验证（algo expert）

算法优化版 expert 跑在真实 VexRiscv+LiteX SoC RTL（`evidence/real-soc/`）：
P3 1,943,056 → 932,534 周期（↓52%），总响应时间 110.80 → 101.37 ms（↓8.5%），
token bit-identical。objcopy 保 `student_mini_native_nano.c` 字节不变以避免代码布局回归
（早期内联版本总周期 12.35M，因非 P3 I-cache miss 增加而更慢）。

## 不做的事（bit-exact 约束）

- 不重结合浮点（binary32 边界是 ABI）。
- 不用乘法倒数替代 q22 的 64 位除以 24 位 significand（rounding 不一致）。
- 不改 course_silu_q11 / course_bf16_rne_bits 的位级语义。
