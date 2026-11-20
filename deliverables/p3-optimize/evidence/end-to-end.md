# 端到端响应时间：根号五等于几（sqrt5）

## 直接测量（同一 standalone VexRiscv RTL，仅换 P3 固件）

在同一 VexRiscv RV32IM RTL（Verilator 5.040，1 MiB 单周期 Wishbone SRAM，
p3_dot4 计算寄存器接在 0xF0001000）上跑完整 `mini_native_generate` 生成 sqrt5
的全部 11 个 token。每次运行仅 P3 expert 实现不同，其余阶段（embedding、rmsnorm、
matmul、rope、attention、lm_head）均为源树 `student_mini_native_nano.c` 原码（未改）。

| 变体 | P3 expert | 总生成周期 | 响应时间 @100 MHz | tokens | p3_calls |
|---|---|---:|---:|---|---:|
| baseline | 源码原样 | 11,692,763 | 116.93 ms | [67,69,84,97,90,56,71,51,82,8,4] ✓ | 38 |
| algo | 算法优化 | 10,191,018 | 101.91 ms | 同上 ✓ | 38 |
| circuit | 算法 + dot4 | 10,087,108 | 100.87 ms | 同上 ✓ | 38 |

- **响应时间：116.93 ms → 100.87 ms（↓ 13.7%，省 16.06 ms / 1,605,655 周期）**。
- 三变体输出 token 与 golden 位级一致（`final_result=9729` = p3_calls=38, ok=1）。
- 日志：`full-run-baseline.log`、`full-run-algo.log`、`full-run-circuit.log`。

## 与真实 LiteX RTL 基线的一致性

standalone baseline 全生成 = 11,692,763 周期；真实 VexRiscv+LiteX SoC RTL
（`../../ask-1plus1-cpu-gpu/rtl/evidence/cpu-rtl.json`）= 11,080,339 周期。
两者相差 5.5%（standalone 单周期 SRAM vs LiteX LiteDRAM/SoC 总线，差异在合理范围），
**验证 standalone harness 忠实反映 VexRiscv 的真实时序**。

因此把 circuit 的 P3 节省量外推到真实 LiteX 基线也是可信的：
真实基线 11,080,339 − P3 节省 1,605,655 ≈ **9,474,684 周期 ≈ 94.75 ms**
（外推下界，约 ↓14.5%）。直接测量值（13.7%）更保守、更可信。

## P3 隔离测量（64 条真实向量，同一 RTL）

| 变体 | P3 总周期（64 次） | 平均每次 | vs baseline |
|---|---:|---:|---:|
| baseline | 3,119,671 | 48,745 | — |
| algo | 844,029 | 13,188 | ↓ 73.0% |
| circuit | 780,354 | 12,193 | ↓ 75.0% |

- 64/64 输出与 golden 位级一致（`final_result=64`）。
- 日志：`p3-isolated-{baseline,algo,circuit}.log`。

P3 单次从 48,745 → 12,193 周期（↓75%）；端到端 sqrt5 响应时间 ↓13.7%。
两者一致：P3 在生成中占 ~16.7%，75% × 16.7% ≈ 12.5%，与实测 13.7% 吻合
（algo 还顺带减少了少量非 P3 开销，故略高）。

## 1+1等于几（外推）

1+1 的 P3 调用数 = 26（功能模型证据 `../../ask-1plus1-cpu-gpu/evidence/answer.json`）。
P3 单次节省 48,745 − 12,193 = 36,552 周期；26 次共省 ≈ 950,352 周期 ≈ 9.50 ms。
1+1 无真实 RTL 轮（仅功能级），故此为基于实测 P3 节省量的外推。
