# 真实 RTL / RTLSIM：根号五 + 1000 baseline

本目录记录 2026-11-20 在真实 RTL 上的追加运行。问题与上一轮相同：

```text
根号五等于几
```

功能级会话仍保存在 [`../evidence/sqrt5/`](../evidence/sqrt5/)；本目录的 RTL 证据与它并行保存，
不替代、不冒充。CPU 是 VexRiscv + LiteX SoC RTL；GPU 是 Vortex RTL RTLSIM。

## 结果

| 平台 | 仿真 | token | 文本 | 周期 / 指令 |
|---|---|---|---|---|
| CPU | VexRiscv RV32IM RTL（git `056d57f5…`）+ LiteX SoC RTL（Verilator 5.040） | `[67,69,84,97,90,56,71,51,82,8,4]` | 我无法获知实时天气。 | cycles 11,080,339 / instrs 7,156,935 |
| GPU | Vortex 3.0 RTL（commit `b8c5a243…`，Verilator 5.050 RTLSIM，1 core / 2 warps / 4 threads / 无 L2） | `[67,69,84,97,90,56,71,51,82,8,4]` | 我无法获知实时天气。 | cycles 15,876,194 / instrs 1,604,086 / IPC 0.101 |

- 两平台 **token、逐 step BF16 final hidden、256 维 BF16 logits 全部逐位相等**。
- P1/P2/P3 调用数：`1 / 10 / 38`（两平台一致）。
- 模型实际给出的仍是训练域中的天气回退句；数学上 `√5 ≈ 2.2360679…`，但这不是 LLM 的输出。
  原因与上一轮相同：`根`、`号`、`五` 不在 106 字符表中，均编码为 `UNK=5`。

## 1000 个 testcase 实际测试

同一工作包又实际运行了 `vectors.jsonl` 的 1000 条 baseline 测试向量：

| 平台 | 实际记录 | 数值/状态匹配 | 数值 FAIL | 不支持 | 严格 1000/1000 |
|---|---:|---:|---:|---:|---|
| CPU（VexRiscv RTL + LiteX SoC RTL） | 1000 | **1000** | 0 | 0 | **是** |
| GPU（标准 Vortex RTL RTLSIM） | 1000 | **970** | 0 | 30 | 否 |
| GPU（加入总线故障注入） | 1000 | **1000** | 0 | 0 | **是** |

- CPU：状态分布 `OK 770 / NUMERIC_ERROR 150 / BUS_ERROR 30 / BAD_DESCRIPTOR 30 / BAD_LENGTH 20`，
  全部与 golden 一致；累计 43,672,560 cycles、23,006,955 instructions。
- GPU 标准轮：970 条数值/状态匹配；30 条 `P1/P2/P3-MINI-30`（各 10 个 seed）是 DMA 总线故障注入，标准 RTLSIM 轮
  没有启用故障注入，报告 `UNSUPPORTED_BUS_INJECTION`，不是数值 FAIL，但因此不是严格 1000/1000。
  RTLSIM 读数：`instrs=14,032,992 cycles=68,779,475 IPC=0.204`。
- GPU 故障注入轮：30 条故障 case 在 fault-capable RTLSIM 上逐条执行真实
  `0xE0000000` 读；shim 的 sticky `fault_o` 给出 `fault=1`，评估把 kernel 的 `status=6`
  提升为 `BUS_ERROR`。970 条标准记录 + 30 条故障记录合并后 **GPU 1000/1000**，
  0 数值失败、0 不支持。证据：[`evidence/1000-gpu-fault.json`](evidence/1000-gpu-fault.json)、
  [`evidence/1000-summary-fault.json`](evidence/1000-summary-fault.json)、
  [`fault-rtlsim/`](fault-rtlsim/)。
- 测试语料是 `vectors.jsonl`（输入 + golden）；解析/比较的是本次新跑出的 CPU/GPU transcript，
  **没有读取** `data/records/`、`data/nano/sessions.json` 或以前的执行记录。
- 详细证据：[`evidence/1000-results.md`](evidence/1000-results.md)、
  [`evidence/1000-summary.json`](evidence/1000-summary.json)、
  [`evidence/1000-cpu.json`](evidence/1000-cpu.json)、
  [`evidence/1000-gpu.json`](evidence/1000-gpu.json)。

## 真实 RTL 的含义

### CPU

- 仿真对象是交付包工作区中的 `VexRiscv_Full_4k.v`（VexRiscv RV32IM RTL）和
  LiteX 生成的 `sim.v`（CourseSimSoC RTL，包含 CPU、cache、LiteDRAM/Wishbone、UART、DFI、SRAM 等）。
- 用 Verilator 5.040 从头编译 `Vsim`，冷启动执行 `native_nano_bios`；prompt token 数为 9。
- `STUDENT_NATIVE_CPU_BEGIN prompt_tokens=9`、`STUDENT_NATIVE_CPU_COMPLETE count=11 p1=1 p2=10 p3=38`
  来自实际 UART 流，完整日志见 [`evidence/cpu-rtl-console.log`](evidence/cpu-rtl-console.log)。
- 运行目录的 `completion.json` 状态是 `HOLD`（这是发布门/质量门的状态）；其中
  `target_run_complete=true`，本证据只使用实际 UART transcript。
- 这不是门级网表仿真，也不是物理/时序签核；是 VexRiscv + SoC 的 RTL 仿真。

### GPU

- `VORTEX_DRIVER=rtlsim`，由 POCL/chipStar 后端加载 Verilator 编译的 Vortex RTL 模型；
  不是 SimX 功能模型，也没有使用本机真实 GPU。
- `PERF: instrs=1604086, cycles=15876194, IPC=0.101` 来自 RTLSIM 的实际周期计数。
- `STUDENT_NATIVE_GPU_COMPLETE count=11 p1=1 p2=10 p3=38` 见
  [`evidence/gpu-rtlsim-console.log`](evidence/gpu-rtlsim-console.log)。
- 运行日志中有一条 RTLSIM 启动阶段的 `[VXDRV] Warning: CP has not retired a command in 10s`；
  随后内核正常完成、`status=0`，完整日志保留，未把该警告当成失败或成功证据。
- 这是 Vortex RTL 仿真，不是门级/物理签核。

## 证据与绑定

| 项目 | 值 |
|---|---|
| native image | `image-sqrt5/image.bin`，SHA-256 `b405a05d0d9c05d44d6e2db58256e5a5b1699a3f642a3c3b8d35442ead0f84b6` |
| image header | SHA-256 `00f55949bed9e5a4cb8e610cfd7576f4caae13506b6a41aa1db68521bab80fce` |
| CPU `sim.v` | `rtl-src/sim.v`，SHA-256 `588c0d7865a41c4b13498edab5e6564d0bcf4e778815fb689273c8c54f4b103c` |
| VexRiscv RTL | `rtl-src/VexRiscv_Full_4k.v`，SHA-256 `2df05a3f6ba296698a31173babe5643a959fd94e5000d93c26449b6db6dcaebd` |
| CPU 结果 | [`evidence/cpu-rtl.json`](evidence/cpu-rtl.json) |
| GPU 结果 | [`evidence/gpu-rtlsim.json`](evidence/gpu-rtlsim.json) |
| CPU/GPU 对比 | [`evidence/comparison.json`](evidence/comparison.json) |
| 1000 CPU 结果 | [`evidence/1000-cpu.json`](evidence/1000-cpu.json) |
| 1000 GPU 标准 RTLSIM | [`evidence/1000-gpu.json`](evidence/1000-gpu.json) |
| 1000 GPU 故障注入 | [`evidence/1000-gpu-fault.json`](evidence/1000-gpu-fault.json) |
| 1000 CPU+GPU 标准汇总 | [`evidence/1000-summary.json`](evidence/1000-summary.json) |
| 1000 CPU+GPU 故障汇总 | [`evidence/1000-summary-fault.json`](evidence/1000-summary-fault.json) |
| RTLSIM 故障注入实现 | [`fault-rtlsim/manifest.json`](fault-rtlsim/manifest.json) |

完整 RTL 源和初始化文件在 [`rtl-src/`](rtl-src/)；CPU 构建日志在
[`evidence/cpu-rtl-build.log`](evidence/cpu-rtl-build.log)，GPU 构建日志在
[`gpu-rtlsim/build.log`](gpu-rtlsim/build.log)。

## 复现

工作包环境中的关键外部资源：`/home/casey/nano-run/sources`（完整源与模型）、
`/home/soclab/src/litex`、`/home/soclab/tools/verilator-5.040`、
`/home/soclab/tools/vortex-prefix`、`/home/soclab/src/vortex`、Vortex RTLSIM 构建。

### CPU RTL

```bash
cd deliverables/ask-1plus1-cpu-gpu/rtl
PATH=/home/soclab/venv/bin:$PATH /home/soclab/venv/bin/python run_cpu_rtl.py \
  --image-dir image-sqrt5
python3 extract_cpu.py
```

### GPU RTLSIM

```bash
cd deliverables/ask-1plus1-cpu-gpu/rtl
python3 prepare_gpu_rtlsim.py
cd gpu-rtlsim
make -j2
timeout 3600 make run-rtlsim \
  OCL_ICD_VENDORS=/home/casey/nano-run/opencl/vendors \
  OPTS=/mnt/hotmodels/SOC/deliverables/ask-1plus1-cpu-gpu/rtl/image-sqrt5/image.bin
cd ..
python3 extract_gpu.py
```

GPU 运行前需要确保 `OCL_ICD_VENDORS` 指向工作包中的 `pocl.icd`；默认的
`/home/soclab/tools/vortex-prefix/pocl/etc/OpenCL/vendors` 文件里是构建机路径，
所以必须显式覆盖。

### 1000 个 baseline testcase

```bash
cd deliverables/ask-1plus1-cpu-gpu/rtl
# CPU：1000 baseline + native sqrt-five
PATH=/home/soclab/venv/bin:$PATH /home/soclab/venv/bin/python run_cpu_1000.py \
  --image-dir image-sqrt5 \
  --baseline-input-dir /home/casey/nano-run/baseline-inputs/bcf2f79f54e3aac5bda5a7b56898600757cbb88cb136f4cd4535852ceaac7e6f
# GPU：1000 baseline on Vortex RTLSIM
gpu-1000/run_gpu_1000.sh > gpu-1000/console.log 2>&1
python3 assess_1000.py

# 30 个故障 case：ordinal 列表来自 evidence/1000-gpu.json 的 unsupported
fault-rtlsim/run_fault_rtlsim.sh <ordinal> 1 fault-rtlsim/fault-cases
python3 assess_fault.py
```

标准 RTLSIM 结果与失败/不支持项见 [`evidence/1000-results.md`](evidence/1000-results.md)、
[`evidence/1000-summary.json`](evidence/1000-summary.json)；故障注入版见
[`evidence/1000-gpu-fault.json`](evidence/1000-gpu-fault.json)、
[`evidence/1000-summary-fault.json`](evidence/1000-summary-fault.json) 和
[`fault-rtlsim/README.md`](fault-rtlsim/README.md)。

## 边界

- CPU 是 VexRiscv + LiteX SoC **RTL 仿真**；GPU 是 Vortex **RTL 仿真**（RTLSIM）。
- 不是门级网表、物理、功耗或时序签核；不能替代 `release.json` 的发布门。
- 模型回答仍是天气回退；RTL 只证明“同一 LLM 输入在目标 RTL 上产生与功能级一致的逐位输出”，
  不证明模型具有开方能力。
- GPU 1000/1000 是 **970 条标准 RTLSIM 记录 + 30 条 fault-capable RTLSIM 记录**的合并；
  30 条 `BUS_ERROR` 由真实 `0xE0000000` 读和 sticky fault witness 推导，不是单个
  1000-case 进程，也不是物理平台故障注入。
