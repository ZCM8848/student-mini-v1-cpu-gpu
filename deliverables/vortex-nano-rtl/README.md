# Vortex RTLSIM NanoChat 会话

## 目标

在 **Vortex RTL 仿真（RTLSIM）** 上运行 NanoChat 的完整自回归推理会话，
补齐 GPU 平台 NanoChat 的 RTL 证据等级（当前 GPU nano 会话仅在 SimX 功能模拟器上运行）。

- **不做任何算子优化**：完整运行 NanoChat 的 attention（P1/P2）和 expert（P3）算子。
- **独立实现**：基于 source 树规格定义和 Vortex 平台工具链。

## 结果：12/12 PASS ✅

所有 12 个冻结 NanoChat 问题在 Vortex RTLSIM 上成功运行，token 与 golden 完全匹配。

| # | 问题 | 域 | tokens | 文本 | 状态 |
|---|---|---|---|---|---|
| 0 | 你好呀 | greeting | [23,52,109,4] | 你好！ | ✅ |
| 1 | 早上好 | greeting | [23,52,109,4] | 你好！ | ✅ |
| 2 | 嗨 | greeting | [23,52,109,4] | 你好！ | ✅ |
| 3 | 你叫什么 | identity | [67,73,58,30,68,8,4] | 我是小助手。 | ✅ |
| 4 | 你是谁呀 | identity | [67,73,58,30,68,8,4] | 我是小助手。 | ✅ |
| 5 | 介绍自己 | identity | [67,73,58,30,68,8,4] | 我是小助手。 | ✅ |
| 6 | 今天天气怎么样？ | weather | [67,69,84,97,90,56,71,51,82,8,4] | 我无法获知实时天气。 | ✅ |
| 7 | 今天会下雨吗？ | weather | [67,69,84,97,90,56,71,51,82,8,4] | 我无法获知实时天气。 | ✅ |
| 8 | 现在冷不冷？ | weather | [67,69,84,97,90,56,71,51,82,8,4] | 我无法获知实时天气。 | ✅ |
| 9 | 一加一等于几？ | arithmetic | [92,16,15,8,4] | 等于二。 | ✅ |
| 10 | 1+1是多少？ | arithmetic | [92,16,15,8,4] | 等于二。 | ✅ |
| 11 | 一加一？ | arithmetic | [92,16,15,8,4] | 等于二。 | ✅ |

## 关键技术发现

### 1. `-mllvm -vortex-branch-divergence=0` 标志（关键修复）

Vortex LLVM 后端有一个分支分歧优化，使用 ipdom 栈管理 predicated execution。
不加此标志时：
- **Greedy 寄存器分配器**（-O1/-O2/-O3 默认）：JIT 编译崩溃（clang segfault）
- **Fast 寄存器分配器**（regalloc=fast）：JIT 成功，但仿真在 ~15-65M 周期时
  触发 `VX_ipdom_stack.sv:50: reading an empty stack!` 断言

加此标志后：
- JIT 编译成功（greedy 分配器正常工作）
- 仿真完整运行（无 ipdom 栈崩溃）
- 生成正确的 token 输出

此标志在原始 Makefile 的 `VX_CFLAGS` 中已存在，是 Vortex RTLSIM 的必需配置。

### 2. 运行时 prompt 计数（通用内核）

原始 native_nano 使用编译时 `COURSE_NANO_PROMPT_TOKENS` 常量，每个问题需要
单独编译。修改为运行时扫描 ASSISTANT token（ID=3）确定 prompt 长度，
使一个 native_nano 二进制适用于所有 12 个问题。

### 3. 原始 RTLSIM 库

使用原始构建目录的 RTLSIM 库（`/home/soclab/work/.../vortex-build/sw/runtime/`），
包含正确的 Vortex b8c5a243 RTL + 兼容的 Ramulator DRAM 模型。
- `librtlsim.so`：Verilator 编译的 Vortex RTL
- `libvortex-rtlsim.so`：RTLSIM 驱动
- `libvortex.so`：Vortex 运行时 API

## 运行环境

```bash
# RTLSIM 库
ORIG_RT=/home/soclab/work/student-mini-v1-cpu-gpu-I2/build/student-mini/gpu/7b34c735.../vortex-build/sw/runtime

# Vortex 工具链
TOOLS=/mnt/d/open-soc-ai-labs-vortex-tools
VS=/home/soclab/src/vortex

# 关键环境变量
export VORTEX_DRIVER=rtlsim
export POCL_VORTEX_CFLAGS="... -mllvm -vortex-branch-divergence=0 ..."
export LD_LIBRARY_PATH=...:$ORIG_RT:...
```

## 运行方式

```bash
# 使用 run_all_rtlsim.sh 运行全部 12 个会话
cd deliverables/vortex-nano-rtl
bash run_all_rtlsim.sh

# 或手动运行单个会话
cd /mnt/hotmodels/SOC/deliverables/ask-1plus1-cpu-gpu/rtl/gpu-rtlsim
./native_nano <image.bin>
```

## Vortex 配置

- 1 core / 2 warps / 4 threads / FPU=STD / xlen=32
- LMEM=64KB（`local_mem_base=0xffff0000`）
- RTLSIM 后端（Verilator RTL 仿真）
- Ramulator DRAM 模型
- `-O3` JIT 编译（POCL/chipStar）

## 边界

- RTLSIM 是 Vortex RTL 的周期级仿真，**不是门级/物理签核**。
- 所有轮次都在仿真器宿主上运行，未使用本机 GPU 加速。
- 不涉及 route A 专用加速器。
