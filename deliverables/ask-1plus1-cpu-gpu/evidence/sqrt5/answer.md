# 根号五等于几 — CPU / GPU 功能级目标模型会话

- 问题：`根号五等于几`
- 提示 token：`[1, 2, 5, 5, 5, 92, 16, 27, 3]`
- CPU（vexriscv-rv32im-functional）：`[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]` → **我无法获知实时天气。**
- GPU（vortex-simx-functional）：`[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]` → **我无法获知实时天气。**
- 真实 RTL/RTLSIM：CPU VexRiscv RV32IM RTL + LiteX SoC RTL (Verilator); GPU Vortex RTL RTLSIM (1 core / 2 warps / 4 threads); both produce the same tokens and bitwise-identical hidden/logits；证据 rtl/evidence/comparison.json
- 两平台 token 一致：`True`
- 两平台逐 step hidden/logits 位级一致：`True`
- 冻结 12 题回归：`24/24` 通过
- 检查点 SHA-256：`809472c0b65cab930dbf05254f23bf6dd4a13f3b6b6ee76f08e4c086a9446b74`

说明：本文件是功能级目标模型会话，不是 RTL/门级签核；真实 RTL/RTLSIM 结果见 `rtl/README.md`（仅 `根号五等于几`）。
本机 x86 只作为解释器，未使用本机 GPU、CUDA、OpenCL 或 SIMD 加速。
