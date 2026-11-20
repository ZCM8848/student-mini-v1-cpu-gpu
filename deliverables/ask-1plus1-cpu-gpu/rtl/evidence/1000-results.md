# 1000-case 实际测试结果

测试语料：`source/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl`，1000 条
（P1 330 + P2 340 + P3 330；其中 230 条是预期错误/边界状态）。
本次结果来自新跑出的 CPU RTL 与 GPU RTLSIM transcript，并直接与测试向量
的 `golden` 比较；**没有读取** `data/records/`、`data/nano/sessions.json`
或以前的执行记录。

| 平台 | 实际记录 | 数值/状态匹配 | 数值 FAIL | 不支持 | 严格 1000/1000 |
|---|---:|---:|---:|---:|---|
| CPU（VexRiscv RTL + LiteX SoC RTL） | 1000 | **1000** | 0 | 0 | **是** |
| GPU（标准 Vortex RTL RTLSIM） | 1000 | **970** | 0 | 30 | 否 |
| GPU（加入总线故障注入） | 1000 | **1000** | 0 | 0 | **是** |

## CPU

- 状态分布：`OK` 770、`NUMERIC_ERROR` 150、`BUS_ERROR` 30、`BAD_DESCRIPTOR` 30、
  `BAD_LENGTH` 20（全部与 golden 的预期状态一致）。
- 1000 条记录的累计周期：43,672,560；累计指令：23,006,955。
- 同一 ROM 还执行了 `根号五等于几` 的 native 会话：11 token，
  `[67,69,84,97,90,56,71,51,82,8,4]`，P1/P2/P3 = 1/10/38。
- 证据：[`1000-cpu.json`](1000-cpu.json)、[`1000-cpu-console.log`](1000-cpu-console.log)、
  [`1000-cpu-completion.json`](1000-cpu-completion.json)。

## GPU

- 1000 条记录全部产出；970 条数值记录与 golden 逐位/状态匹配。
- 30 条 `P1/P2/P3-MINI-30`（各 10 个 seed）是 DMA 总线故障注入用例；标准功能级 RTLSIM 轮没有启用故障注入，
  设备报告 `UNSUPPORTED_BUS_INJECTION`，因此标准轮**不能算作 1000/1000 通过**，但也不是数值 FAIL。
- 状态分布：`OK` 770、`NUMERIC_ERROR` 150、`BAD_DESCRIPTOR` 30、`BAD_LENGTH` 20、
  `UNSUPPORTED_BUS_INJECTION` 30。
- RTLSIM 读数：`instrs=14,032,992 cycles=68,779,475 IPC=0.204`。
- 证据：[`1000-gpu.json`](1000-gpu.json)、[`1000-gpu-console.log`](1000-gpu-console.log)、
  [`../gpu-1000/manifest.json`](../gpu-1000/manifest.json)。

## 总线故障注入后的 GPU 结果

已给 RTLSIM 加总线故障注入能力：

- 故障 case 的 kernel 会执行一次真实的 `0xE0000000` 读；RTLSIM shim 在核心存储接口
  检测该保留窗口，置起 sticky `fault_o`，`processor.cpp` 输出
  `STUDENT_GPU_DEVICE_STATUS fault=1`。
- 30 个故障 case 各自用一个 fault-capable RTLSIM 进程运行；kernel 返回 `status=6`，
  评估脚本在 `fault=1` 时将其提升为 `BUS_ERROR`（不是 kernel 直接写 BUS_ERROR）。
- 把这 30 条与标准 1000-case RTLSIM 的 970 条非故障记录合并：**GPU 1000/1000**，
  数值 FAIL 0，不支持 0；状态分布中 `BUS_ERROR=30`。
- 证据：[`1000-gpu-fault.json`](1000-gpu-fault.json)、
  [`1000-summary-fault.json`](1000-summary-fault.json)、
  [`../fault-rtlsim/fault-cases/`](../fault-rtlsim/fault-cases/)。

## 复现命令

```bash
# CPU：1000 baseline + native sqrt-five
cd deliverables/ask-1plus1-cpu-gpu/rtl
PATH=/home/soclab/venv/bin:$PATH /home/soclab/venv/bin/python run_cpu_1000.py \
  --image-dir image-sqrt5 \
  --baseline-input-dir /home/casey/nano-run/baseline-inputs/bcf2f79f54e3aac5bda5a7b56898600757cbb88cb136f4cd4535852ceaac7e6f
python3 assess_1000.py

# GPU：1000 baseline on Vortex RTLSIM
gpu-1000/run_gpu_1000.sh > gpu-1000/console.log 2>&1
python3 assess_1000.py

# 30 个故障 case：对 1000-gpu.json 的 unsupported ordinal 逐个运行
fault-rtlsim/run_fault_rtlsim.sh <ordinal> 1 fault-rtlsim/fault-cases
python3 assess_fault.py
```

CPU 源：`/home/casey/nano-run/sources` 的 VexRiscv RTL + LiteX SoC；
GPU：`/home/soclab/work/student-mini-v1-cpu-gpu-I2/build/student-mini/gpu/7b34…` 的
Vortex RTLSIM 构建，`VORTEX_DRIVER=rtlsim`。故障轮的 RTLSIM shim 源码、构建产物和
host kernel 在 [`../fault-rtlsim/`](../fault-rtlsim/)。

## 结论

- **CPU：1000/1000 通过**（含 230 条预期错误/边界用例），0 个数值失败。
- **GPU（标准 RTLSIM）：970/1000 数值通过，0 个数值失败，30 个总线故障注入不支持**。
- **GPU（加入总线故障注入后）：1000/1000 通过**，其中 970 条来自标准 RTLSIM，30 条来自
  fault-capable RTLSIM；0 个数值失败，0 个不支持。严格 1000/1000 达成。
- 这是 RTL/RTLSIM 证据，不是门级、物理、功耗或时序签核。
