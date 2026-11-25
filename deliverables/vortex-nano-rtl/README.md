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
3. **静态标量分派**：Vortex SPIR-V 不支持函数指针，attention/expert 用静态标量分派
   （与 SimX 路径相同的算子代码，只是后端从 SimX 换成 RTLSIM）。

## Vortex 配置

- 1 core / 2 warps / 4 threads / FPU=STD / xlen=32
- RTLSIM 后端（Verilator RTL 仿真，非 SimX 功能模型）
- 不是门级/物理签核；是 Vortex RTL 的周期级仿真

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

## 运行

```bash
cd deliverables/vortex-nano-rtl
python3 run_vortex_rtlsim.py            # 全流程：导出 image → 构建内核 → RTLSIM 运行 → 验证
python3 run_vortex_rtlsim.py --check     # 只验证已有证据
```

## 依赖

- Python 3 + numpy（image 打包）
- Vortex 工具链：`/mnt/d/open-soc-ai-labs-vortex-tools/`
- Vortex 源码（RTLSIM 构建）
- Verilator（RTL 仿真编译）
- source 树（NanoChat C 模型、权重 ptq.npz、数值 LUT、冻结会话 golden）
