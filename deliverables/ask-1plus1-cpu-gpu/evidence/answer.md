# 1+1等于几 — CPU / GPU 功能级目标模型会话

- 问题：`1+1等于几`
- 提示 token：`[1, 2, 7, 6, 7, 92, 16, 27, 3]`
- CPU（vexriscv-rv32im-functional）：`[92, 16, 15, 8, 4]` → **等于二。**
- GPU（vortex-simx-functional）：`[92, 16, 15, 8, 4]` → **等于二。**
- 本问题没有真实 RTL/RTLSIM 轮；本文件仅记录功能级会话。
- 两平台 token 一致：`True`
- 两平台逐 step hidden/logits 位级一致：`True`
- 冻结 12 题回归：`24/24` 通过
- 检查点 SHA-256：`809472c0b65cab930dbf05254f23bf6dd4a13f3b6b6ee76f08e4c086a9446b74`

说明：这是交付包所定义 CPU/GPU 算子 ABI 的功能级执行，不是 RTL/门级签核。
本机 x86 只作为解释器，未使用本机 GPU、CUDA、OpenCL 或 SIMD 加速。
