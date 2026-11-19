# student-mini-v1 CPU / GPU 目标模型提问记录

本交付用同一份 NanoChat 权重和同一套 CPU/GPU 目标模型回答了两个问题：
`1+1等于几` 与追加的 `根号五等于几`。

## 结论

### 提问 1：1+1等于几

在交付包的 **CPU（VexRiscv RV32IM）** 和 **GPU（Vortex，1 core / 2 warps / 4 threads，SimX）**
两个目标执行模型上，完整运行 student-mini-v1 NanoChat 的逐 token 自回归推理：

```text
问题：1+1等于几
CPU：[92, 16, 15, 8, 4] -> 等于二。
GPU：[92, 16, 15, 8, 4] -> 等于二。
```

- 两平台 token 完全相同；逐 step 的 BF16 final hidden 与 256 维 logits 也位级相同。
- 交付包冻结的 12 题 × CPU/GPU 回归：**24/24 token 与文本一致**。
- 该问题逐字不在训练集、验证集、测试集或 12 个冻结会话中；`runtime_answer_lookup=false`，
  实际执行了 5 步真实自回归生成（P1 1 次、P2 4 次、P3 26 次）。

### 提问 2：根号五等于几

同一 LLM、同一 CPU/GPU 目标模型、同一检查点，追加提问 `根号五等于几`：

```text
问题：根号五等于几
prompt tokens：[1, 2, 5, 5, 5, 92, 16, 27, 3]
CPU：[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4] -> 我无法获知实时天气。
GPU：[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4] -> 我无法获知实时天气。
```

- 该模型的字符表只有 106 个字符，`根`、`号`、`五` 均不在表中，编码时都变成 `UNK=5`。
- 模型只训练了问候、身份、天气诚实回退、固定算术四类；没有根号/开方域。它实际给出的是
  **天气回退句**，不是数学答案。
- 数学上 `√5 ≈ 2.2360679…`，但这不是该 LLM 的输出；本记录不把外部算术结论冒充为模型回答。
- CPU/GPU 的 token、逐 step final hidden 和 256 维 logits 仍完全一致；12 题回归仍为 24/24。
- 证据在 `evidence/sqrt5/`（`answer.json`、`answer.md`、`session-cpu.json`、`session-gpu.json`）。

## 项目观察

工作区中的发布树是 `source/student-mini-v1-cpu-gpu`。项目是 `student-mini-v1` 的
**route B：CPU + GPU** 工作包：

| 项目 | 交付定义 |
|---|---|
| CPU | VexRiscv RV32IM，单 hart，4 KiB cache profile |
| GPU | Vortex，1 core，2 warps，4 threads，无 L2，功能后端 SimX |
| LLM | NanoChat：1 layer、hidden=16、1 head、2 路由专家（激活 1）+1 共享专家、11,344 参数、字符表 106（容量 256）、context=32、最多 12 token |
| 冻结会话 | `data/nano/sessions.json`：12 个测试问题 × CPU/GPU |
| 权重 | `sources/build/student-mini/native-nano/.../ptq.npz`，SHA-256 `809472c0…` |
| 数值语义 | `sources/software/student_mini_native_nano.c`、`operator_scalar.c`、`numeric_luts.h` |
| 加速器 | route A 的专用加速器，**本任务明确不涉及**，本交付不读取其 baseline/会话 |

`release.json` 的总体状态是 `PARTIAL_NOT_RELEASED`（资源限制与一小时目标未过），
这不影响本任务；本交付只回答问题，不声称完整发布包或物理签核。

## 实现

包内没有 VexRiscv/Vortex RTL：`sources/third_party/sources.lock.json` 中
`vortex`、`vortex-toolchain-prebuilt` 等条目都是 `fetch=false`，且任务不允许访问目录外，
因此无法在本目录内启动真实 RTL 仿真。本实现严格按交付包定义的 **CPU/GPU 算子 ABI**
做功能级目标执行：

- `nanochat/numeric.py`：逐位复现 `operator_scalar.c` 的 binary32/BF16 舍入、
  Q5.11 饱和、Q22→INT8 RNE、`numeric_luts.h` 的 exp/SiLU 表。
- `nanochat/model.py`：`mini_native_generate` 的逐行移植（KV cache、P1/P2/P3、
  prefill Top-K、EOS、hidden/logits 证据）。
- `nanochat/cpu_vexriscv.py`：**标量 VexRiscv 目标模型**，单 hart 顺序执行全部算子，
  记录 INT8 MAC、INT32 累加、FP32 操作、BF16 舍入、LUT 读取和权重字节数。
- `nanochat/gpu_vortex.py`：**8-lane Vortex SimX 目标模型**，1 core / 2 warps / 4 threads；
  matmul、embedding、RoPE、attention 的 value lane、expert 行、残差、LM-head argmax
  按 lane 分派；需要逐位保持归约顺序的 RMSNorm reduction 与 prefill Top-K 由 lane 0
  作为标量控制执行，避免浮点重结合。
- 主机 x86 只做 Python 解释和证据落盘；不使用本机 GPU、CUDA、OpenCL、NumPy 或 SIMD。

这不是 RTL/门级/物理签核结果；它的证据等级是“目标算子 ABI 的功能级执行”。

## 目录

```text
deliverables/ask-1plus1-cpu-gpu/
├── README.md
├── OBSERVATION.md
├── run_ask.py                 # 入口：回归 + 提问 + 证据
├── nanochat/
│   ├── checkpoint.py          # stdlib NPZ/NPY 加载与 SHA 绑定
│   ├── numeric.py             # 位精确数值合同与 LUT
│   ├── tokenizer.py           # 字符 tokenizer 与 chat prompt
│   ├── model.py               # 自回归部署循环
│   ├── cpu_vexriscv.py        # CPU 目标模型
│   └── gpu_vortex.py          # GPU 目标模型
└── evidence/
    ├── answer.json            # 1+1 结论、成员检查、逐 step 位级一致性
    ├── answer.md              # 1+1 人类可读结论
    ├── session-cpu.json       # 1+1 CPU 完整会话
    ├── session-gpu.json       # 1+1 GPU 完整会话
    ├── regression.json        # 12 题 × CPU/GPU 的 24 条回归
    └── sqrt5/                 # 追加提问：根号五等于几
        ├── answer.json
        ├── answer.md
        ├── session-cpu.json
        ├── session-gpu.json
        └── regression.json
```

## 复现

只依赖 Python 3 标准库，无网络、无 NumPy：

```bash
cd deliverables/ask-1plus1-cpu-gpu
python3 run_ask.py            # 回归 + 默认问题 + 写 evidence
python3 run_ask.py --check    # 只跑 12 题 × CPU/GPU 回归
python3 run_ask.py --question '根号五等于几' --out evidence/sqrt5
```

运行时会校验：

- `ptq.npz` SHA-256 = `809472c0b65cab930dbf05254f23bf6dd4a13f3b6b6ee76f08e4c086a9446b74`；
- `inputs.json`、`numeric_luts.h` 的 SHA-256 写入每条会话证据；
- `data/nano/sessions.json` 的 12 题 golden token 与文本。

## 证据

- 1+1：CPU 与 GPU 的答案均为 `[92, 16, 15, 8, 4]` → `等于二。`
- 1+1：CPU/GPU 的 5 个 step 的 `final_hidden_bf16` 与 `logits_bf16` 全部相等。
- 根号五：CPU/GPU 均为 `[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]` → `我无法获知实时天气。`
  （11 步生成；`根/号/五` 编码为 UNK，模型没有开方域）。
- 两题回归均为 `24/24`；`platforms_equal=true`，`bitwise_parity=true`。
- 1+1 逐字不在 train/validation/test/frozen_sessions 中，排除答案查表。
- 证据只写到本目录，`source/` 未做任何修改。

## 边界

- **不是** VexRiscv/Vortex RTL、门级、物理、功耗或时序签核。
- **不是** 在本机真实 CPU/GPU 上运行；本机只是解释器，未使用 GPU 加速。
- 数值语义、权重、tokenizer、LUT 和冻结 golden 均来自交付树；没有外部模型或在线服务。
