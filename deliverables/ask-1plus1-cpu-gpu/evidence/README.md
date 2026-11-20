# 证据索引与层级

本目录包含**功能级目标模型**会话；真实 RTL/RTLSIM 证据在 `../rtl/evidence/`。

## 1+1等于几（仅功能级）

- `answer.json` / `answer.md`：结论、成员检查、逐 step 位级一致性。
- `session-cpu.json` / `session-gpu.json`：CPU/GPU 功能级完整会话。
  `rtl_evidence.available=false`，不要把这些文件当成 RTL 证据。
- `regression.json`：12 题 × CPU/GPU 的功能级回归（24/24）。

## 根号五等于几（功能级 + 真实 RTL/RTLSIM）

- `sqrt5/answer.json` / `sqrt5/answer.md`：功能级会话结论；
  `rtl_evidence.available=true`，指向 `../rtl/evidence/`。
- `sqrt5/session-cpu.json` / `sqrt5/session-gpu.json`：功能级会话；
  `boundary` 明确写着 “this artifact is not RTL”。
- 真实 RTL/RTLSIM 证据在 `../rtl/evidence/`：
  - `cpu-rtl.json`：VexRiscv RV32IM RTL + LiteX SoC RTL；
  - `gpu-rtlsim.json`：Vortex RTL RTLSIM；
  - `comparison.json`：token / hidden / logits 位级对比；
  - `cpu-rtl-console.log`、`gpu-rtlsim-console.log`：原始运行日志。

## 边界

功能级证据不是 RTL/门级/物理签核；真实 RTL 证据是 RTL/RTLSIM，也不是门级/物理签核。

1000 条 baseline 的实际测试结果在 [`../rtl/evidence/1000-results.md`](../rtl/evidence/1000-results.md)：
CPU 1000/1000；GPU 标准 RTLSIM 970 数值匹配 + 30 条总线故障注入不支持；
加入 RTLSIM 总线故障注入后 GPU 1000/1000。
