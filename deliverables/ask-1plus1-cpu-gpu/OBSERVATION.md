# 项目观察记录

第一轮观察、代码与产出严格限制在 `/mnt/hotmodels/SOC` 内；`source/` 只读，未创建、修改或删除其中任何文件。
后续真实 RTL/RTLSIM、1000 baseline 和总线故障注入轮使用工作包提供的
`/home/casey/nano-run/sources`、`/home/soclab` 工具链与 RTL 源，最终证据文件仍只写入本交付目录。
以下路径均相对于交付包目录 `deliverables/ask-1plus1-cpu-gpu/`。

## 1. 交付身份与路线

- [`source/student-mini-v1-cpu-gpu/SPEC.json`](../../source/student-mini-v1-cpu-gpu/SPEC.json)
  的 `routes.B` 是 **CPU + GPU**，平台为 `["cpu","gpu"]`，6 个 baseline、2 条优化链；
  `routes.A` 的专用加速器不作为本任务输入。
- [`release.json`](../../source/student-mini-v1-cpu-gpu/release.json) 的总体状态是
  `PARTIAL_NOT_RELEASED`；`one_hour.achieved=false`，资源限制门未过。本任务不依赖该发布状态，
  也不声称完整发布。
- [`README.md`](../../source/student-mini-v1-cpu-gpu/README.md) 说明该包是 CPU+GPU 课程的
  白名单交付，包含 NanoChat 会话、物理实现和证据。

## 2. 冻结硬件

| 平台 | 交付规格 | 来源 |
|---|---|---|
| CPU | VexRiscv RV32IM，单 hart，4 KiB I/D cache profile | `SPEC.json` 的 `hardware.cpu` |
| GPU | Vortex，1 core / 2 warps / 4 threads，L2=0，功能后端 SimX、性能后端 RTLSIM | `SPEC.json` 的 `hardware.gpu` |
| 物理 | SKY130HD，100 MHz，mini profile | `SPEC.json` 的 `hardware.physical` |

## 3. LLM 与冻结会话

- [`data/nano/model-card.json`](../../source/student-mini-v1-cpu-gpu/data/nano/model-card.json)
  ：1 layer、hidden=16、1 head、2 路由专家/激活 1、1 个共享专家、11,344 参数、vocab 256、
  context 32、最多生成 12 token；权重为 PTQ INT8，SHA-256
  `809472c0b65cab930dbf05254f23bf6dd4a13f3b6b6ee76f08e4c086a9446b74`。
- [`data/nano/sessions.json`](../../source/student-mini-v1-cpu-gpu/data/nano/sessions.json)
  ：12 个冻结测试问题 × CPU/GPU；算术三题的期望 token 都是 `[92,16,15,8,4]`，
  期望文本 `等于二。`。
- 模型卡声明 `runtime_answer_lookup=false`，并区分“CPU 参考质量”与
  “VexRiscv/Vortex 目标平台执行”。
- 本次问题 `1+1等于几` 逐字不在 `inputs.json` 的 train/validation/test 中，也不在冻结会话中；
  因此必须真实生成，不能查表。
- 追加问题 `根号五等于几`：字符表没有 `根`、`号`、`五`，三个字都编码为 `UNK=5`；
  功能级模型的实际回答是训练域中的天气回退句，详见 `README.md` 与 `evidence/sqrt5/`。
  同一问题也已在真实 VexRiscv RTL 和 Vortex RTLSIM 上重跑，见 `rtl/README.md`。
  1000 条 baseline 的实际结果为 CPU 1000/1000；GPU 标准 RTLSIM 970/1000 数值通过、
  30 条故障注入不支持；加入 RTLSIM 总线故障注入后 GPU 1000/1000，证据见
  `rtl/evidence/1000-results.md` 与 `rtl/fault-rtlsim/`。

## 4. 数值与固件合同

- [`sources/software/student_mini_native_nano.c`](../../source/student-mini-v1-cpu-gpu/sources/software/student_mini_native_nano.c)
  ：`mini_native_generate` 的完整自回归循环、BF16 舍入、INT8 激活量化、RoPE、attention、
  MoE expert、LM head 与 argmax。
- [`sources/software/student_mini_native_nano.h`](../../source/student-mini-v1-cpu-gpu/sources/software/include/student_mini_native_nano.h)
  ：19 个 tensor 的 enum 顺序和 attention/expert backend ABI。
- [`sources/software/operator_scalar.c`](../../source/student-mini-v1-cpu-gpu/sources/software/operator_scalar.c)
  ：BF16 RNE、Q5.11 饱和、Q22→INT8 RNE、LUT 索引、整数 RNE 除法。
- [`sources/software/include/numeric_luts.h`](../../source/student-mini-v1-cpu-gpu/sources/software/include/numeric_luts.h)
  ：1025 项 exp Q1.15 表与 2049 项 SiLU Q11 表。
- [`sources/build/student-mini/native-nano/.../ptq.npz`](../../source/student-mini-v1-cpu-gpu/sources/build/student-mini/native-nano/876398eac822028468e275044f350988a847429d5c3a2f3aed2be1e74ca47572/ptq.npz)
  ：INT8 权重与 per-tensor scale；本实现用标准库解析 NPY/NPZ 并校验 SHA。
- [`sources/build/student-mini/native-nano/.../inputs.json`](../../source/student-mini-v1-cpu-gpu/sources/build/student-mini/native-nano/876398eac822028468e275044f350988a847429d5c3a2f3aed2be1e74ca47572/inputs.json)
  ：字符 tokenizer 与完整 dataset 划分。
- [`sources/build/student-mini/native-nano/.../candidate.json`](../../source/student-mini-v1-cpu-gpu/sources/build/student-mini/native-nano/876398eac822028468e275044f350988a847429d5c3a2f3aed2be1e74ca47572/candidate.json)
  ：`quality.ptq_exact` 给出 12 题的 token 级 golden，本实现用它作为第二重回归。

## 5. RTL 资源与各轮证据

- release 树内 [`sources/third_party/sources.lock.json`](../../source/student-mini-v1-cpu-gpu/sources/third_party/sources.lock.json)
  的 `vortex`、`vortex-toolchain-prebuilt`、`llvm-vortex`、`pocl-vortex` 等都是 `fetch=false`；
  仅看 release 树，VexRiscv/Vortex RTL 和工具链不在目录中。
- 工作包环境提供了完整 RTL/工具链：`/home/casey/nano-run/sources` 中有
  `VexRiscv_Full_4k.v`、LiteX 生成的 `sim.v` 与完整 NanoChat 模型；
  `/home/soclab/src/litex`、`/home/soclab/src/vortex`（Vortex 3.0，commit `b8c5a243…`）、
  Verilator 5.040/5.050、`vortex-prefix` 工具链和 Vortex RTLSIM 构建均可用。
- 第一轮（功能级）：在没有使用这些 RTL 资源时，按交付的算子 ABI 做功能级目标执行，
  用两套目标执行模型区分 CPU/GPU；证据在 `evidence/`。
- 第二轮（真实 RTL）：`根号五等于几` 已在 VexRiscv + LiteX SoC RTL 和 Vortex RTL RTLSIM
  上重跑；证据、RTL 源和复现命令见 [`rtl/README.md`](rtl/README.md)。
- 第三轮（1000 baseline）：CPU 实际 1000/1000；GPU 标准 RTLSIM 970 条数值/状态匹配 +
  30 条故障注入不支持，0 数值 FAIL。证据在 `rtl/evidence/1000-*`。
- 第四轮（GPU 总线故障注入）：给 RTLSIM 增加 sticky bus-fault witness；30 个
  `P1/P2/P3-MINI-30` 逐 case 实际执行真实 `0xE0000000` 读并由设备 witness 提升为
  `BUS_ERROR`。970 条标准记录 + 30 条故障记录合并为 GPU 1000/1000；实现与证据在
  `rtl/fault-rtlsim/` 和 `rtl/evidence/1000-summary-fault.json`。
- 所有轮次都明确：主机只做仿真器宿主，不是被测 CPU/GPU；RTL 结果不是门级/物理签核。
