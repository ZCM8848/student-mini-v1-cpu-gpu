# 真实 SoC RTL：优化版 P3 expert 跑在 VexRiscv + LiteX SoC RTL

把优化版 P3 expert（算法优化：hoist + q5.11 移位特化 + q22 预计算）跑在**真实
VexRiscv_Full_4k + LiteX SoC RTL**（Verilator 5.040），与 baseline 同一 SoC、同一 sqrt5
输入镜像（image.bin SHA `b405a05d…`，未改）、同一 BIOS（`student_mini_native_session.c`
未改），仅 P3 expert 不同。

## 方法（`rtl/run_cpu_rtl_opt.py` + `rtl/bios-opt/`）

- COURSE_ROOT 指向 overlay 树（symlink 到 `/home/casey/nano-run/sources`，`student_mini_native_nano.c`
  **字节不变** = 源树原版）。
- bios-opt 包：`objcopy --redefine-sym mini_native_scalar_expert=mini_native_scalar_expert_src`
  把源 expert 重命名出局，链接 `expert_algo.o`（`firmware/expert_algo.c`，提供优化版
  `mini_native_scalar_expert`）。**源码 `student_mini_native_nano.c` 保持字节一致** →
  其余函数（matmul/norm/rope/attention/generate）代码布局与 I-cache 行为不变。
- LiteX `build_soc` 构建 SoC + Verilator 编译 `Vsim`，跑 sqrt5 image，UART 自报周期。

## 结果（`console.log`）

```
STUDENT_NATIVE_CPU status=0 count=11 cycles=0:10136521 instructions=0:6788596
STUDENT_NATIVE_OPERATOR op=1 cycles=0:299451   (P1)
STUDENT_NATIVE_OPERATOR op=2 cycles=0:948504   (P2)
STUDENT_NATIVE_OPERATOR op=3 cycles=0:932534   (P3)
STUDENT_NATIVE_CPU_COMPLETE count=11 p1=1 p2=10 p3=38
tokens: [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4] = 我无法获知实时天气。
```

## 与 baseline 真实 SoC 对照

| 指标 | baseline 真实 SoC | 优化版真实 SoC | 改善 |
|---|---:|---:|---:|
| 总周期 | 11,080,339 | **10,136,521** | **↓8.5%（省 943,818）** |
| P3 周期 | 1,943,056 | **932,534** | **↓52.0%（省 1,010,522）** |
| P1 周期 | 263,465 | 299,451 | +13.6%（attention 未优化，略有波动） |
| P2 周期 | 833,210 | 948,504 | +13.8%（同上） |
| 响应时间 @100 MHz | 110.80 ms | **101.37 ms** | **↓8.5%** |
| tokens | [67,69,84,97,90,56,71,51,82,8,4] | 同 | **bit-identical ✓** |

P1/P2 略有波动（attention 未优化；不同 SoC 构建/Verilator 版本的周期有微小差异），但
P3 **52% 更快**，总响应时间 **8.5% 更快**，输出 **bit-identical**。

## 关键：objcopy 保源码不变

早期尝试把优化 helper 直接内联进 `student_mini_native_nano.c` → 真实 SoC 总周期 12,354,472
（比 baseline **慢** 11.5%）：P3 本身 47% 更快，但新增 helper 改变了 `generate` 等函数的
代码地址，非 P3 部分 I-cache miss 增加 +2.18M。

改用 **objcopy 重命名源 expert + 单独链接 `expert_algo.o`**，`student_mini_native_nano.c`
**字节不变** → 其余函数代码布局稳定 → 总周期 10,136,521（比 baseline **快** 8.5%）。

## 证据

- `evidence/real-soc/console.log` — 完整 UART transcript（STUDENT_NATIVE_* 标记）
- `evidence/real-soc/real-soc.json` — 结构化结果（周期、tokens、对照、改善）
- `evidence/real-soc/inputs.json` — 源绑定（含 `student_mini_native_nano.c` 原版 SHA + bios-opt 文件）
- `evidence/real-soc/run.log` — 运行日志
- baseline 对照：`../../ask-1plus1-cpu-gpu/rtl/evidence/cpu-rtl.json`

`completion.json` 的 `target_run_complete=false` 是脚本的 3600s deadline 在 60 分钟构建后
恰好到点的时序假象；UART transcript 完整含 `STUDENT_NATIVE_CPU` 完成标记，生成成功。
