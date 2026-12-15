# Deliverables

本目录存放面向最终课程验收的 CPU 与 GPU 全部交付物（`source/` 全程只读未修改）：

- [`ask-1plus1-cpu-gpu/`](ask-1plus1-cpu-gpu/README.md) — 对 student-mini-v1 的 NanoChat
  提问 `1+1等于几` 和 `根号五等于几`：包含 CPU/GPU 功能级目标模型、12 题回归和证据；
  `根号五等于几` 另有真实 VexRiscv RTL 与 Vortex RTLSIM 重跑，并实际运行了 CPU/GPU
  各 1000 条 baseline testcase（CPU 1000/1000；GPU 标准 RTLSIM 970 数值匹配 + 30 条
  故障注入不支持，加入 RTLSIM 总线故障注入后 GPU 1000/1000），
  见 [`rtl/README.md`](ask-1plus1-cpu-gpu/rtl/README.md)。

- [`p3-optimize/`](p3-optimize/README.md) — **CPU（VexRiscv RV32IM）极限优化与物理签核**：
  - 核心优化：算法优化 + `p3_dot4` 紧耦合点积硬件 + 原生 1R1W OpenRAM SRAM（`vortex_sp_32x1024_w4`）+ `student_mini_native_dma_bridge` 硬件总线故障捕获。
  - 物理签核（[`synth/pincmp/build_v5_1r1w/`](p3-optimize/synth/pincmp/build_v5_1r1w/SIGNOFF_REPORT.md)）：SKY130HD 100 MHz，Setup WNS `+0.3122 ns`、Hold WNS `+0.3219 ns`、TNS `0.0`、DRC `0`、Antenna `0`、PDN PASS、0 条 `set_false_path`。
  - 终版验收证据（[`cpu_evidence/README.md`](p3-optimize/cpu_evidence/README.md) / [`CPU_FINAL_REPORT.md`](p3-optimize/cpu_evidence/CPU_FINAL_REPORT.md)）：4 象限 4,000/4,000 算子通过（门级 geomean **1.8515x**，`p3_ok` **6.9737x**）、52/52 Nano 会话比特一致（门级 E2E geomean **1.2398x**，`sqrt5` `100.54 ms`）、30-SAIF 0 失配实测功耗 **195.93 mW**（`RUBRIC_AUTO_CPU = 10/10`）。

- [`gpu-signoff/`](gpu-signoff/README.md) — **GPU（未修改 `vortex_physical_top`）全芯片物理签核与门级验收**：
  - 从零生成 4 种全尺寸 OpenRAM 硬宏（37 个实例，位于 [`openram/staged/`](gpu-signoff/openram/staged/)，CPU/GPU 共用）。
  - 物理签核（[`SIGNOFF_REPORT.md`](gpu-signoff/SIGNOFF_REPORT.md)）：SKY130HD 100 MHz（`signoff_v3 + inc4`），Setup WNS `+0.0459 ns`、Hold WNS `+0.0623 ns`、TNS `0.0`、DRC `0`、Antenna `0`、0 条 `set_false_path`。
  - 门级与功耗证据（[`gpu_evidence/GPU_EVIDENCE_REPORT.md`](gpu-signoff/gpu_evidence/GPU_EVIDENCE_REPORT.md)）：1,000/1,000 算子 RTL 与门级 0 失配、13/13 Nano 门级比特一致、30-SAIF 均值功耗 **1,304.98 mW**（`sqrt5` `242.59 mJ`）。

- [`gpu-p3-optimize/`](gpu-p3-optimize/OPTIMIZATION_REPORT.md) — **GPU P3 纯软件优化与双象限门级闭环（零硬件重签核，复用 `signoff_v3 + inc4`）**：
  - 核心优化：溢安全 32 位 Q22 重计算（修复 `mag << shift` 32 位左移溢出 Bug）、Q5.11 scale 预分解外提、SiLU LUT 内联与 dot16 展开（`G_A4_p3_sw_opt`，100% 合法复用已签核物理网表）。
  - 实测验收（[`OPTIMIZATION_REPORT.md`](gpu-p3-optimize/OPTIMIZATION_REPORT.md) / [`results/summary.json`](gpu-p3-optimize/results/summary.json)）：1,000/1,000 RTL 与门级（`124,457,401` 周期 `0` 失配、`0` 竞争），几何平均加速 **`1.2358×`**（`p3_ok` **`2.3900×`**，最大退化 `+2.00%`，`0` 题 >5%）；**90/90** `MINI-31/32/33` 引脚级协议恢复；**13/13** NanoChat RTL/门级比特一致，E2E 几何平均 **`1.3228×`**（`sqrt5` `144.02 ms` / `188.03 mJ`，能耗 **-22.49%**）；9 组消融实验归因；30-SAIF 均值 `1,305.52 mW`（100% 标注，`0` 失配）；`RUBRIC_AUTO_GPU = 10/10`。

- [`commercial-crossval/`](commercial-crossval/README.md) — **独立商业 EDA 交叉验证（Synopsys + Cadence）**：
  - **CPU `signoff_v5_1r1w`**：Synopsys PrimeTime S-2021.06-SP3 独立确认 100 MHz 收敛（Setup WNS `+0.385 ns` / Hold WNS `+0.279 ns`，TNS `0.0`）；Synopsys Formality（`17,257` 功能点全部等价，仅 20+30 ROM PG 伪影）与 Cadence Conformal LEC（`16,327/16,327` 可达点全部 Equivalent，0 Non-eq）双商业形式等价背书；Synopsys VCS 复现 baseline RTL 根号五 `11/11` golden token（0 失配）。
  - **GPU 未修改基线**：PrimeTime TT 复核定位与 OpenSTA 完全相同的关键路径（`rst_ni -> buffer_r[26]`，Top-20 `100%` 完整 RC 注解 / `0` `PARA-124`，跨工具保守差异 `-0.102 / -0.177 ns`）；PrimeTime 3 角 PVT（FF Setup MET / SS `50.99 MHz`）；PrimeTime PX Vectorless **`1.645 W`**（静态漏电 `0.454 mW` 对齐 OpenROAD `0.453 mW`）；VCS + PT SDF 完成 426k 单元 395 MB SDF 连通性验证。
  - **严格审计边界**：已核实勘误并剔除缺失 `genus` 阻塞的 Innovus/Tempus、0% 注解的 PT 3-SAIF、遇 `sv2v` 层次引用阻塞的 GPU LEC 与未通过 `idle_status` 的 VCS 功能试跑，其余 59 项有效原始日志与报表经 [`COMMERCIAL_MANIFEST.sha256`](commercial-crossval/COMMERCIAL_MANIFEST.sha256) 锁定。
