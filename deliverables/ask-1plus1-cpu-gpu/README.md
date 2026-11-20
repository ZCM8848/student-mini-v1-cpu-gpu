# student-mini-v1 CPU / GPU 提问与真实 RTL 重跑记录

本交付用同一份 NanoChat 权重，先以 CPU/GPU **功能级目标模型**回答了两个问题：
`1+1等于几` 与追加的 `根号五等于几`；其中 `根号五等于几` 又在
**真实 VexRiscv RTL / Vortex RTL RTLSIM** 上重跑。两条证据链分开保存，互不冒充。

## 结论

### 提问 1：1+1等于几（功能级目标模型）

在交付包的 **CPU（VexRiscv RV32IM 功能模型）** 和
**GPU（Vortex，1 core / 2 warps / 4 threads，SimX 功能模型）**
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
- 本问题**没有**真实 RTL/RTLSIM 轮；证据仅到功能级。

### 提问 2：根号五等于几（功能级目标模型）

同一 LLM、同一 CPU/GPU 功能级目标模型、同一检查点，追加提问 `根号五等于几`：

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
- 功能级证据在 `evidence/sqrt5/`；同一问题的真实 RTL/RTLSIM 证据在 `rtl/`。

### 提问 2 的真实 RTL / RTLSIM 重跑

同一问题另用真实目标 RTL 重跑（与上面的功能级会话并行保存，不互相替代）：

```text
CPU：VexRiscv RV32IM RTL + LiteX SoC RTL（Verilator 5.040）
     [67,69,84,97,90,56,71,51,82,8,4] -> 我无法获知实时天气。
     cycles=11080339 instructions=7156935 p1/p2/p3=1/10/38
GPU：Vortex RTL RTLSIM（Verilator 5.050，1 core / 2 warps / 4 threads）
     [67,69,84,97,90,56,71,51,82,8,4] -> 我无法获知实时天气。
     cycles=15876194 instructions=1604086 IPC=0.101
```

两平台 token、逐 step BF16 hidden 与 256 维 logits 全部逐位相同。CPU 是 VexRiscv + SoC
RTL 仿真，GPU 是 `VORTEX_DRIVER=rtlsim` 的 Vortex RTL 仿真；均不是门级/物理签核。
完整证据、RTL 源绑定和复现命令见 [`rtl/README.md`](rtl/README.md)。

### 1000 个 baseline testcase（实际测试）

同一工作包还实际运行了 `vectors.jsonl` 的 1000 条 baseline 测试向量，并直接从本次
CPU/GPU transcript 解析、与测试向量比较（没有读取 `data/records/` 或以前的执行记录）：

| 平台 | 实际记录 | 数值/状态匹配 | 数值 FAIL | 不支持 | 严格 1000/1000 |
|---|---:|---:|---:|---:|---|
| CPU（VexRiscv RTL + LiteX SoC RTL） | 1000 | **1000** | 0 | 0 | **是** |
| GPU（标准 Vortex RTL RTLSIM） | 1000 | **970** | 0 | 30 | 否 |
| GPU（加入总线故障注入） | 1000 | **1000** | 0 | 0 | **是** |

GPU 标准轮的 30 条不支持项是 `P1/P2/P3-MINI-30` 各 10 个 seed 的 DMA 总线故障注入；
加入 RTLSIM 总线故障注入后，这 30 条在 fault-capable RTLSIM 上逐条执行真实
`0xE0000000` 读，shim 的 sticky `fault_o` 给出 `fault=1`，评估把 kernel 的 `status=6`
提升为 `BUS_ERROR`。970 条标准记录 + 30 条故障记录合并后 **GPU 1000/1000**，0 数值失败、
0 不支持。详细结果见 [`rtl/evidence/1000-results.md`](rtl/evidence/1000-results.md) 与
[`rtl/evidence/1000-gpu-fault.json`](rtl/evidence/1000-gpu-fault.json)。

## 项目观察

工作区中的发布树是 `source/student-mini-v1-cpu-gpu`。项目是 `student-mini-v1` 的
**route B：CPU + GPU** 工作包：

| 项目 | 交付定义 |
|---|---|
| CPU | VexRiscv RV32IM，单 hart，4 KiB cache profile |
| GPU | Vortex，1 core，2 warps，4 threads，无 L2；功能后端 SimX，真实 RTL 轮使用 RTLSIM |
| LLM | NanoChat：1 layer、hidden=16、1 head、2 路由专家（激活 1）+1 共享专家、11,344 参数、字符表 106（容量 256）、context=32、最多 12 token |
| 冻结会话 | `data/nano/sessions.json`：12 个测试问题 × CPU/GPU |
| 权重 | `sources/build/student-mini/native-nano/.../ptq.npz`，SHA-256 `809472c0…` |
| 数值语义 | `sources/software/student_mini_native_nano.c`、`operator_scalar.c`、`numeric_luts.h` |
| 加速器 | route A 的专用加速器，**本任务明确不涉及**，本交付不读取其 baseline/会话 |

`release.json` 的总体状态是 `PARTIAL_NOT_RELEASED`（资源限制与一小时目标未过），
这不影响本任务；本交付只回答这两个问题，不声称完整发布包或物理签核。

## 实现

release 树本身没有 VexRiscv/Vortex RTL：`sources/third_party/sources.lock.json` 中
`vortex`、`vortex-toolchain-prebuilt` 等条目都是 `fetch=false`。工作包环境另外提供了完整
RTL 与工具链，因此真实 RTL/RTLSIM 追加运行记录在 [`rtl/README.md`](rtl/README.md)。
下面描述的是第一轮功能级实现，按交付包定义的 **CPU/GPU 算子 ABI** 做目标执行：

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

功能级部分不是 RTL/门级/物理签核；它的证据等级是“目标算子 ABI 的功能级执行”。
同一问题的真实 RTL/RTLSIM 结果见 [`rtl/README.md`](rtl/README.md)。

## 目录

```text
deliverables/ask-1plus1-cpu-gpu/
├── README.md
├── OBSERVATION.md
├── run_ask.py                 # 功能级入口：回归 + 提问 + 证据
├── nanochat/
│   ├── checkpoint.py          # stdlib NPZ/NPY 加载与 SHA 绑定
│   ├── numeric.py             # 位精确数值合同与 LUT
│   ├── tokenizer.py           # 字符 tokenizer 与 chat prompt
│   ├── model.py               # 自回归部署循环
│   ├── cpu_vexriscv.py        # CPU 目标模型
│   └── gpu_vortex.py          # GPU 目标模型
├── evidence/
│   ├── README.md              # 证据层级：功能级 vs 真实 RTL
│   ├── answer.json            # 1+1 结论、成员检查、逐 step 位级一致性
│   ├── answer.md              # 1+1 人类可读结论
│   ├── session-cpu.json       # 1+1 CPU 完整会话
│   ├── session-gpu.json       # 1+1 GPU 完整会话
│   ├── regression.json        # 12 题 × CPU/GPU 的 24 条回归
│   └── sqrt5/                 # 追加提问：根号五等于几（功能级）
│       ├── answer.json
│       ├── answer.md
│       ├── session-cpu.json
│       ├── session-gpu.json
│       └── regression.json
└── rtl/                       # 真实 RTL / RTLSIM + 1000 baseline + fault injection
    ├── README.md
    ├── image-sqrt5/           # 9-token 输入镜像与 header
    ├── rtl-src/               # VexRiscv RTL、LiteX sim.v、init 文件
    ├── evidence/              # native、1000、fault-augmented 结果与日志
    ├── cpu-1000/              # CPU 1000-case manifest 与运行日志
    ├── gpu-1000/              # GPU 标准 1000-case manifest 与完整 transcript
    ├── fault-rtlsim/          # fault-capable RTLSIM shim、runtime、30 个故障日志
    ├── run_cpu_rtl.py
    ├── run_cpu_1000.py
    ├── assess_1000.py
    ├── assess_fault.py
    ├── prepare_gpu_rtlsim.py
    ├── extract_cpu.py
    ├── extract_gpu.py
    └── gpu-rtlsim/            # native_nano 构建、RTLSIM 日志
```

## 复现

### 功能级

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

### 真实 RTL / RTLSIM

`根号五等于几` 的 CPU VexRiscv RTL 和 GPU Vortex RTLSIM 复现命令、依赖路径、
`OCL_ICD_VENDORS` 注意事项见 [`rtl/README.md`](rtl/README.md)。

1000 条 baseline 与 RTLSIM 总线故障注入的复现命令见
[`rtl/README.md` 的 1000 节](rtl/README.md#1000-个-baseline-testcase) 和
[`rtl/fault-rtlsim/README.md`](rtl/fault-rtlsim/README.md)。

## 证据

### 功能级

- 1+1：CPU 与 GPU 的答案均为 `[92, 16, 15, 8, 4]` → `等于二。`
- 1+1：CPU/GPU 的 5 个 step 的 `final_hidden_bf16` 与 `logits_bf16` 全部相等。
- 根号五：CPU/GPU 均为 `[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]` → `我无法获知实时天气。`
  （11 步生成；`根/号/五` 编码为 UNK，模型没有开方域）。
- 功能级两题回归均为 `24/24`；`platforms_equal=true`，`bitwise_parity=true`。
- 1+1 逐字不在 train/validation/test/frozen_sessions 中，排除答案查表。
- 每条功能级 `answer.json` / `session-*.json` 都有 `rtl_evidence` 字段；根号五为
  `available=true`，1+1 为 `available=false`，不再把两者混为一谈。

### 真实 RTL / RTLSIM

- 根号五：CPU VexRiscv RTL cycles `11,080,339`、instrs `7,156,935`；GPU Vortex RTLSIM
  cycles `15,876,194`、instrs `1,604,086`、IPC `0.101`。
- 两平台 token、BF16 hidden、256 维 logits 逐位相等；见
  [`rtl/evidence/comparison.json`](rtl/evidence/comparison.json)。
- 1000 条 baseline：CPU 1000/1000；GPU 标准 RTLSIM 970 条数值/状态匹配 + 30 条总线故障注入
  不支持；加入 RTLSIM 总线故障注入后 GPU 1000/1000。见
  [`rtl/evidence/1000-results.md`](rtl/evidence/1000-results.md)、
  [`rtl/evidence/1000-summary-fault.json`](rtl/evidence/1000-summary-fault.json)。
- 具体 RTL 源、SHA 绑定、日志和复现命令见 [`rtl/README.md`](rtl/README.md)。

最终证据文件只写到本目录，`source/` 未做任何修改。

## 边界

- **功能级**证据（`evidence/`）不是 RTL/门级/物理/功耗/时序签核；它只是目标算子 ABI 的功能模型。
- **真实 RTL**证据（`rtl/`）是 VexRiscv + LiteX SoC RTL 和 Vortex RTL RTLSIM；仍**不是**
  门级网表、物理实现、功耗或时序签核。
- GPU 1000/1000 是 **970 条标准 RTLSIM 记录 + 30 条 fault-capable RTLSIM 记录**的合并；
  30 条 `BUS_ERROR` 由真实 `0xE0000000` 读和 RTLSIM sticky fault witness 推导，
  不是单个 1000-case 进程，也不是物理平台故障注入。
- 所有轮次都**不是**在本机真实 CPU/GPU 上运行；主机只是仿真器宿主，未使用本机 GPU 加速。
- 数值语义、权重、tokenizer、LUT 和冻结 golden 均来自交付树；没有外部模型或在线服务。
- `release.json` 的 `PARTIAL_NOT_RELEASED` 状态不变；本交付不声称完整发布包。
