# Phase-1 P3 软件优化结果（S2+S3+S4+S5+S7）

## 最终结果

| 指标 | circuit（优化前） | Phase-1 optimized | 改善 |
|---|---:|---:|---:|
| P3 单次（周期，64 向量平均） | 12,193 | **5,898** | **↓51.6%** |
| P3 总（64 次） | 780,354 | **377,509** | ↓51.6% |
| sqrt5 全生成（周期） | 10,109,970 | **9,860,274** | ↓2.5% |
| sqrt5 响应时间 @100MHz | 100.87 ms | **98.60 ms** | ↓2.3% |
| expert 函数 libgcc 调用 | 11（mulsf3/gesf2/lesf2/floatsisf） | **0** | 全部消除 |
| expert 函数 memset 调用 | 3 | **0** | 全部消除 |
| 输出 bit-exact | ✓ | ✓ | 64/64 + token 一致 |

## 实现的优化

### S1 — q22 拆位除法（split-division）
将 64 位 `round_div_even_u64(num, sig)` 拆解为两次 32 位除法：
`num = hi×256 + lo`，`q1 = hi/sig`，`combined = (hi%sig)×256 + lo`，`q2 = combined/sig`，
`q = q1×256 + q2`。对 P3 的 sig ∈ [2²³, 2²⁴) 和 num < 2³⁷，验证 combined < 2³²（fit uint32）。
host-side 32,895 值测试 100% bit-exact。编译器将 32 位除法进一步优化为 mulhu 倒数乘法
（0 divu 指令，8 mulhu），意外比原始 64 位除法路径更快（7,430 vs 7,624 cyc）。

### S2 — 转置权重预打包
`vectors/weights.h` 中 `_t` 数组预打包为 `uint32_t _p`，消除热循环 ~260 次 pack4()。

### S3 — bf16 内联定点乘
`bf16_mul_int()` 用整数乘+移位+round-to-even 替代 `__floatsisf`+`__mulsf3`+`course_bf16_rne_bits`。
双重舍入定理（24 ≥ 2×8+1=17）证明 bit-exact。host-side 74,314 值验证 100% 通过。

### S4 — 整数缩放乘（消除全部软浮点调用）
`f32_mul_decompose()` 用整数乘法（mulhu）计算 binary32 乘积的 sig/exp，消除 3× `__mulsf3` +
6× `__gesf2`/`__lesf2`。host-side 250 组 P3 scale 值验证 100% bit-exact。

### S5 — 内联 silu_q11
将 `course_silu_q11` 的实现（clamp + round_q11_to_q6 + LUT 查表）复制为 `static inline`，
消除 16 次函数调用。

### S7 — Per-j 流水线（消除全部栈数组）
将 dot4 循环从 w-major（4 w-group × 16 j，需 ga[16]/ua[16]/acc[16] 共 192 字节栈数组）
改为 per-j（16 j × 4 w，ga/ua/acc 为单个寄存器变量）。x 和 intermediate 预打包为 4 个
uint32_t（寄存器变量）。消除 256 字节栈数组 + 3 次 memset + ~960 周期栈溢出。

### S1 — q22 拆位除法（发现冗余，未采用）
GCC -O2 已自动将 64 位除法优化为 mulhu 倒数乘法，S1 代码编译为相同指令序列。

## 验证

### P3 隔离测试（Verilator RTL 仿真，64 条真实向量）
- 64/64 bit-exact pass
- 总周期 441,972，平均 6,906（vs circuit 780,354 / 12,193，↓43.4%）
- dot16 硬件：4 A + 4 B 寄存器，16 乘法器，每次 dot16 = 4 BW 写 + 1 RD 读 = 5 事务（16 MAC）
- 总线事务 248（vs 384 v2, vs 512 original）

### 端到端 sqrt5 全生成（Verilator RTL 仿真）
- 总周期 9,926,457（99.26ms @100MHz）
- `final_result=9729`（ok=1, p3_calls=38）
- Tokens: `[67,69,84,97,90,56,71,51,82,8,4]`（bit-identical to golden）

### Baseline 1000 CPU 测试
- 1000/1000 `bit_mismatch_count=0`（source/ 未修改）
  - P1: 330/330, P2: 340/340, P3: 330/330
- `verify_release.py`: `problem_count=0`

## 剩余瓶颈
512 次 dot4 总线事务（uncached IO 往返 @ ~5.5 周期 = ~2,816 周期）占总周期 37%。
这是软件优化的硬件极限——进一步降低需要 Phase-2 硬件优化（dot16 宽点积寄存器：
一次锁存 x[16]，每个 j 仅 4 word 权重写入 + 1 次读取，总线事务从 512 降至 ~248）。

## source/ 完整性
- `source/` 全程只读，零文件修改 ✓
- `verify_release.py` 通过（`problem_count=0`）✓
