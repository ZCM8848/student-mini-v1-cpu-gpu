# 根号五等于几 — 真实 RTL / RTLSIM

- CPU（VexRiscv RTL，Verilator 5.040）：`[67,69,84,97,90,56,71,51,82,8,4]` → **我无法获知实时天气。**
- GPU（Vortex RTL RTLSIM，Verilator 5.050）：`[67,69,84,97,90,56,71,51,82,8,4]` → **我无法获知实时天气。**
- 两平台 token、逐 step BF16 hidden、256 维 logits 全部逐位相同。
- CPU：cycles 11,080,339，instrs 7,156,935；GPU：cycles 15,876,194，instrs 1,604,086，IPC 0.101。
- 模型没有开方域，`根/号/五` 都编码为 UNK=5；输出是天气回退，不是 `√5` 的数学答案。
- 完整数据：[`cpu-rtl.json`](cpu-rtl.json)、[`gpu-rtlsim.json`](gpu-rtlsim.json)、
  [`comparison.json`](comparison.json)。
- 功能级会话在 [`../../evidence/sqrt5/`](../../evidence/sqrt5/)；本目录的 RTL 证据与它并行保存。

这是 RTL 仿真证据，不是门级/物理签核。
