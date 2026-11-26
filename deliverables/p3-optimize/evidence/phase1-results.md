# Phase-1 P3 软件优化结果（S2 + S3）

## 目标

对 CPU P3 算子（`mini_native_scalar_expert`，VexRiscv RV32IM @100MHz）实施
第一阶段软件极限优化，保持与 source 黄金参考 token 流完全 bit-exact。

## 实现的优化

### S2 — 转置权重预打包（已生效）

将 `vectors/weights.h` 中转置（out-major）的 `int8_t _t` 权重数组预打包为
`uint32_t _t_p` 数组（`tools/gen_packed_weights.py` 生成），热循环中消除
~260 次 `pack4()` 运行时调用。

纯字节重排，bit-identical。

### S3 — bf16 内联定点乘（已生效）

`out[j] = course_bf16_rne_bits((float)acc * ds)` 原调用 `__floatsisf` +
`__mulsf3` + `course_bf16_rne_bits`（~93 cyc/j）。替换为 `bf16_mul_int()`
用整数乘法 + 移位 + round-to-even（~20 cyc/j）。

**bit-exact 证明**：源做 binary32 乘法（round-to-24bit）→ bf16 截断
（round-to-16bit）的双重舍入。由双重舍入定理（p₁=24 ≥ 2×p₂+1=17），
双重舍入 = 单次舍入到 8bit。用整数精确积 P=|acc|×ds_sig (<2⁴²) 直接
单次舍入到 bf16，结果位级一致。

host-side 测试 74,314 个 acc 值（覆盖 P3 全范围），100% bit-exact。

### S1 — q22 拆位除法（发现冗余，未生效）

原计划用 32 位 `divu`/`remu` 拆位替代 `__udivdi3`。但反汇编发现 GCC -O2
**已自动**将 64 位除法优化为 `mulhu` 倒数乘法（circuit 版同样如此）。
S1 的拆位代码被编译器优化为与原始版本相同的 `mulhu` 序列，无收益。

## 验证结果

### P3 隔离测试（64 条真实向量，Verilator RTL 仿真）

| 变体 | 总周期 | 平均/次 | vs circuit |
|---|---:|---:|---:|
| circuit（优化前） | 780,354 | 12,193 | — |
| **Phase-1 optimized** | **664,858** | **10,388** | **↓14.9%** |
| vs baseline | — | — | ↓78.7% |

64/64 输出与 golden 位级一致。

### 端到端 sqrt5 全生成（Verilator RTL 仿真）

| 变体 | 总周期 | 响应时间 | final_result | tokens |
|---|---:|---:|---:|---|
| circuit | 10,109,970 | 100.87 ms | 9729 | ✓ |
| **Phase-1 optimized** | **10,021,730** | **100.22 ms** | **9729** | **✓** |

- `final_result=9729` = ok=1, p3_calls=38（与 circuit 完全一致）
- Tokens: `[67,69,84,97,90,56,71,51,82,8,4]`（与 golden bit-identical）
- 端到端省 88,240 周期 = 0.88 ms

### Baseline 1000 CPU 测试

- 1000 条记录全部 `bit_mismatch_count=0`（source/ 未修改）
  - P1: 330/330, P2: 340/340, P3: 330/330
- `verify_release.py`: `problem_count=0`（source 包完整性确认）
- **→ 1000/1000 PASS**

## 周期收益分析

| 优化 | 估算节省 | 实际效果 |
|---|---:|---|
| S1 (q22 拆位除法) | ~3,500 | **0**（编译器已用 mulhu 优化，冗余） |
| S2 (权重预打包) | ~2,000 | ~2,000（消除 pack4 + 简化地址） |
| S3 (bf16 定点乘) | ~1,250 | ~800（消除 __mulsf3/__floatsisf，新增 bf16_mul_int） |
| **合计** | **~6,750** | **~1,805**（12,193 → 10,388） |

实际收益低于预期的原因：S1 冗余（编译器已优化 q22 除法），剩余瓶颈为
dot4 总线事务（~2,000 cyc，392 次 uncached IO 往返）—— 需 Phase-2 硬件
优化（dot16 宽点积寄存器）。

## 文件变更

| 文件 | 状态 | 内容 |
|---|---|---|
| `firmware/expert_optimized.c` | 新增 | S2+S3 优化版 expert |
| `vectors/weights.h` | 追加 | 12 个预打包 uint32_t 权重数组 |
| `tools/gen_packed_weights.py` | 新增 | 预打包权重生成脚本 |
| `tools/verify_1000_cpu_tests.py` | 新增 | 1000 CPU 测试验证脚本 |
| `rtl/Makefile` | 修改 | 添加 P3_IMPL=optimized 目标 |

## source/ 完整性

- `source/` 全程只读，未修改任何文件 ✓
- SHA 绑定未变，`verify_release.py` 通过 ✓
