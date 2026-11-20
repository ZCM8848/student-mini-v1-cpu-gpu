# Deliverables

- [`ask-1plus1-cpu-gpu/`](ask-1plus1-cpu-gpu/README.md) — 对 student-mini-v1 的 NanoChat
  提问 `1+1等于几` 和 `根号五等于几`：包含 CPU/GPU 功能级目标模型、12 题回归和证据；
  `根号五等于几` 另有真实 VexRiscv RTL 与 Vortex RTLSIM 重跑，并实际运行了 CPU/GPU
  各 1000 条 baseline testcase（CPU 1000/1000；GPU 970 数值匹配 + 30 条故障注入不支持），
  见 [`rtl/README.md`](ask-1plus1-cpu-gpu/rtl/README.md)。
