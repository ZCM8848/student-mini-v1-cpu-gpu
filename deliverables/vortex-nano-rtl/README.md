# Vortex RTLSIM NanoChat 会话

## 目标

在 **Vortex RTL 仿真（RTLSIM）** 上运行 NanoChat 的完整自回归推理会话，
补齐 GPU 平台 NanoChat 的 RTL 证据等级（当前 GPU nano 会话仅在 SimX 功能模拟器上运行）。

- **不做任何算子优化**：完整运行 NanoChat 的 attention（P1/P2）和 expert（P3）算子。
- **独立实现**：不参考其他 deliverables 目录的实现，仅依赖 source 树中的规格定义
  （NanoChat C 模型、权重、数值语义、冻结会话 golden tokens）和 Vortex 平台工具链。

## 架构

```
                 image.bin (weights + prompt + scales)
                        |
    +-------------------+-------------------+
    |   Vortex RTLSIM (Verilator RTL sim)   |
    |   native_nano kernel (1 launch)       |
    |   mini_native_generate() 全自回归     |
    +-------------------+-------------------+
                        |
             STUDENT_NATIVE_TOKEN 输出
                        |
                  token 验证 (vs golden)
```

### 关键设计

1. **通用内核**：主机启动器运行时从 image 读取 prompt 长度，内核只需构建一次，
   对 12 个冻结问题分别用不同 image.bin 运行。
2. **一次 launch = 完整会话**：`native_nano_kernel` 单次设备启动完成全部 12 步自回归生成。
3. **静态标量分派**：Vortex SPIR-V 不支持函数指针，attention/expert 用静态标量分派。
4. **三分区分配**：Vortex 设备 MAX_MEM_ALLOC_SIZE=8KB（16KB LMEM）或更大（64KB LMEM），
   权重按 embedding(4KB) / lm_head(4KB) / 其余(<4KB) 分三个设备缓冲区分配。
5. **SimpleDram**：用自包含的简单 DRAM 模型替换 Ramulator，消除外部依赖。
6. **noinline 函数**：所有 NanoChat 子函数标记 `__attribute__((noinline))`，
   防止内联成单个巨型函数（触发 LLVM 寄存器分配器崩溃）。

## Vortex 配置

- Vortex 源码：commit `b8c5a243`（与 kernel runtime 兼容的版本）
- 1 core / 2 warps / 4 threads / FPU=STD / xlen=32
- LMEM=64KB（`VX_CFG_LMEM_LOG_SIZE=16`，匹配原始机器配置）
- RTLSIM 后端（Verilator RTL 仿真，非 SimX 功能模型）
- SimpleDram 替换 Ramulator（无外部 DRAM 模拟器依赖）

## 12 个冻结会话

| # | 问题 | 域 | golden tokens | 文本 |
|---|---|---|---|---|
| 0 | 你好呀 | greeting | [23,52,109,4] | 你好！ |
| 1 | 早上好 | greeting | [23,52,109,4] | 你好！ |
| 2 | 嗨 | greeting | [23,52,109,4] | 你好！ |
| 3 | 你叫什么 | identity | [67,73,58,30,68,8,4] | 我是小助手。 |
| 4 | 你是谁呀 | identity | [67,73,58,30,68,8,4] | 我是小助手。 |
| 5 | 介绍自己 | identity | [67,73,58,30,68,8,4] | 我是小助手。 |
| 6 | 今天天气怎么样？ | weather | [67,69,84,97,90,56,71,51,82,8,4] | 我无法获知实时天气。 |
| 7 | 今天会下雨吗？ | weather | [67,69,84,97,90,56,71,51,82,8,4] | 我无法获知实时天气。 |
| 8 | 现在冷不冷？ | weather | [67,69,84,97,90,56,71,51,82,8,4] | 我无法获知实时天气。 |
| 9 | 一加一等于几？ | arithmetic | [92,16,15,8,4] | 等于二。 |
| 10 | 1+1是多少？ | arithmetic | [92,16,15,8,4] | 等于二。 |
| 11 | 一加一？ | arithmetic | [92,16,15,8,4] | 等于二。 |

## 当前状态

### 已完成 ✅

| 组件 | 状态 | 说明 |
|---|---|---|
| `image_pack.py` | ✅ | 自描述 image 格式，12 个问题已打包（11.6KB 每个） |
| `kernel_project.py` | ✅ | NanoChat C → Vortex 设备内核（noinline，三分区分配） |
| `run_vortex_rtlsim.py` | ✅ | 完整编排器（prepare/build/run/verify） |
| RTLSIM 构建 | ✅ | Vortex b8c5a243 RTL + SimpleDram，Verilator 编译通过 |
| 设备初始化 | ✅ | 64KB LMEM (`local_mem_base=0xffff0000`)，内存分配成功 |
| JIT 编译 | ✅ | `-O2 -mllvm -regalloc=fast` 或 `-O3 noinline` 成功（~1 秒） |
| native_nano 二进制 | ✅ | HIP/SPIR-V 内核编译链接成功（162KB ELF） |

### 被阻塞 ❌

| 问题 | 说明 |
|---|---|
| ipdom 栈崩溃 | Vortex RTL 断言 `VX_ipdom_stack.sv:50: reading an empty stack!`，~15-65M 周期时崩溃 |

### 根本原因分析

ipdom 栈崩溃的原因是 **LLVM 寄存器分配器版本不兼容**：

1. **Greedy 寄存器分配器**（-O1/-O2/-O3 默认）：生成正确的 RISC-V 代码（原始运行成功），
   但在本机上 **JIT 编译时崩溃**（clang segfault，Greedy Register Allocator pass）。
2. **Fast 寄存器分配器**（`-mllvm -regalloc=fast`）：JIT 编译成功，
   但生成的代码 **触发 Vortex RTL ipdom 栈断言**（所有优化级别均如此）。
3. **原始成功运行** 使用了 chipStar 缓存的 JIT 编译结果（"Loaded from cache"），
   该缓存条目由 Greedy 分配器生成。缓存已被清除，无法重建（因为 Greedy 分配器崩溃）。

### 验证方法

使用原始 RTLSIM 库 + 缓存的 JIT 编译可以成功运行：

```bash
# 原始 RTLSIM 库路径
ORIG_RT=/home/soclab/work/student-mini-v1-cpu-gpu-I2/build/student-mini/gpu/7b34c735d172525619b0b1f620f720c05e6dabfad538fa50b056647f939588c7/vortex-build/sw/runtime

# 原始环境（使用 chipStar 缓存）
cd /mnt/hotmodels/SOC/deliverables/ask-1plus1-cpu-gpu/rtl/gpu-rtlsim
export OCL_ICD_VENDORS=/home/casey/nano-run/opencl/vendors
export LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu:.../chipstar/lib:.../pocl/lib:$ORIG_RT:.../llvm-vortex/lib
export VORTEX_DRIVER=rtlsim POCL_IGNORE_CL_STD=1 POCL_VORTEX_XLEN=32 ...
./native_nano <image.bin>
```

原始运行结果（根号五等于几）：
```
STUDENT_NATIVE_GPU status=0 count=11
STUDENT_NATIVE_TOKEN step=0 token=67 ...
STUDENT_NATIVE_GPU_COMPLETE count=11 p1=1 p2=10 p3=38
PERF: instrs=1604086, cycles=15876194, IPC=0.101
```

## 运行

```bash
cd deliverables/vortex-nano-rtlsim
python3 run_vortex_rtlsim.py --phase prepare    # 打包 image + 准备内核
python3 run_vortex_rtlsim.py --phase build      # 构建 RTLSIM（需 Vortex 源码）
python3 run_vortex_rtlsim.py --phase run        # 运行 12 个会话
python3 run_vortex_rtlsim.py --phase verify     # 验证 token
python3 run_vortex_rtlsim.py                    # 全流程
python3 run_vortex_rtlsim.py --check            # 只验证已有证据
```

## 依赖

- Python 3 + numpy（image 打包）
- Vortex 工具链：`/mnt/d/open-soc-ai-labs-vortex-tools/`
- Vortex 源码（commit b8c5a243）：配置 + RTLSIM 构建
- Verilator（RTL 仿真编译）
- source 树（NanoChat C 模型、权重 ptq.npz、数值 LUT、冻结会话 golden）

## 目录结构

```
deliverables/vortex-nano-rtl/
├── README.md                    # 本文件
├── image_pack.py                # image 打包器（自描述格式）
├── kernel_project.py            # NanoChat C → Vortex 设备内核投影
├── run_vortex_rtlsim.py         # 主编排器（prepare/build/run/verify）
├── build/                       # 构建产物
│   ├── images/                  # 12 个 image.bin（每问题一个）
│   └── kernel/                  # native_nano + RTLSIM 库
│       ├── native_nano          # HIP/SPIR-V 内核二进制
│       ├── native_nano.cu       # 生成的内核源码
│       ├── device_compat.cc     # 设备兼容层
│       ├── Makefile             # Vortex 构建文件
│       └── vortex-build/        # Vortex 构建树
│           ├── sw/runtime/      # librtlsim.so, libvortex-rtlsim.so, libvortex.so
│           ├── sw/kernel/       # libvortex2.a（内核运行时）
│           ├── hw/VX_config.vh  # 硬件配置（64KB LMEM）
│           └── config.mk        # Vortex 构建配置
├── sessions/                    # 每会话证据（运行后生成）
└── evidence/                    # 汇总证据（运行后生成）
```

## 边界

- RTLSIM 是 Vortex RTL 的周期级仿真，**不是门级/物理签核**。
- SimpleDram 是简单 DRAM 模型（固定延迟，无 DRAM 时序仿真），不影响功能正确性。
- JIT 编译使用 `-O2 -mllvm -regalloc=fast`（fast 寄存器分配器），
  因为 Greedy 分配器在本机上崩溃（LLVM 20.1.8 Vortex 分支的已知问题）。
- 不涉及 route A 专用加速器。
- 所有轮次都**不是**在本机真实 GPU 上运行；主机只是仿真器宿主。
