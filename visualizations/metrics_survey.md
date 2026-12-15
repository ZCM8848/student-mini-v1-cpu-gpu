# 学术界与工业界 AI SoC / Edge LLM 芯片评价指标与可视化标准调研

本文档梳理顶会（**ISSCC / JSSC / ISCA / MICRO / DAC**）与工业界权威基准（**MLPerf Inference v4.1 / MLPerf Tiny / HuggingFace Optimum & vLLM Serving SLOs**）中用于评估“通用处理器扩展 + AI/LLM 边缘推理芯片”的核心指标体系，并将其逐一映射至本项目的最终交付产物（**CPU 优化核 `signoff_v5_1r1w`** 与 **GPU 全芯片物理签核版 `gpu_vortex_pincmp`**）。

---

## 一、大语言模型与边缘生成式推理指标（LLM Serving & MLPerf）

现代 LLM 推理包含计算密集的 **Prefill（首 token 前置编码）** 与访存/带宽受限的 **Decode（自回归逐 token 生成）** 两个物理特性截然不同的阶段（MLPerf Inference v4.1 Interactive Scenario / Edge LLM benchmarks）：

| 指标 | 定义与计算式 | 物理/工程含义 | 本项目对应数据与图版 |
|---|---|---|---|
| **TTFT** (Time to First Token) | $t_{\text{tok}_0} - t_{\text{submit}}$（以首 token 结束周期 $\div f_{\text{clk}}$ 计） | 用户提交 prompt 到看到首字响应的等待时间；反映 Prefill 与固定调度开销 | `exp2_nano_llm.json`（p50/p95/p99/max）；[fig04](figures/fig04_nano_sqrt5_timeline.png), [fig06](figures/fig06_llm_serving_distributions.png) |
| **TPOT** (Time Per Output Token) | $\frac{T_{\text{E2E}} - \text{TTFT}}{N_{\text{out}} - 1}$ | 单个会话 decode 阶段每输出一个后续 token 的平均周期/毫秒数 | 13 会话逐项统计（CPU Gate p50 6.43 ms vs Base 7.56 ms）；[fig05](figures/fig05_nano_13sessions_speedup.png), [fig06](figures/fig06_llm_serving_distributions.png) |
| **ITL** (Inter-Token Latency) | $\Delta t_k = t_k - t_{k-1}\ (k \ge 1)$ | 任意相邻两输出 token 的瞬时时间间隔；比均值 TPOT 更敏感地暴露尾延迟抖动、存储刷新/DMA 阻塞 | 13 会话逐拍 ITL 分位数（p50/p90/p95/p99/max）；[fig04](figures/fig04_nano_sqrt5_timeline.png), [fig06](figures/fig06_llm_serving_distributions.png) |
| **Prefill / Decode / Output Throughput** | $\frac{N_{\text{in}}}{\text{TTFT}}$、$\frac{N_{\text{out}}-1}{T_{\text{E2E}}-\text{TTFT}}$、$\frac{N_{\text{out}}}{T_{\text{E2E}}}$（`tok/s`） | 分别表征前置并行算力与自回归访存-算力耦合吞吐，避免“混淆首尾阶段” | `exp2_nano_llm.json`（含含/不含 EOS 两种统计口径）；[fig06](figures/fig06_llm_serving_distributions.png) |
| **Energy per Token & Tokens/Joule** | $E_{\text{tok}} = \frac{P_{\text{SAIF}} \cdot T_{\text{E2E}}}{N_{\text{out}}}$（mJ/tok），$\eta_E = E_{\text{tok}}^{-1}$（tok/J） | MLPerf Power / Edge AI 关键能效指标，区分每问答 token 能耗与纯内容 token（去 EOS）能耗 | `sqrt5` CPU Gate 1.791 mJ/tok（558.4 tok/J）vs GPU 22.05 mJ/tok（13 会话均值 1.867 vs 22.44 mJ/tok）；[fig11](figures/fig11_energy_per_op_and_token.png) |
| **SLA Goodput & Tail Ratio** | 满足给定 TTFT/ITL 阈值的会话比例；$p99 / p50$ | 区分“均快但偶发超时”的伪优化，审视交互稳定性 | 13 会话 ITL/TTFT 分位箱线与分布图；[fig06](figures/fig06_llm_serving_distributions.png) |
| **HW Time vs Wall Clock** | 芯片周期时间 $N_{\text{cyc}} / f_{\text{clk}}$ vs 仿真器宿主墙钟 $t_{\text{wall}}$ | **课程真实性红线**：禁止拿宿主墙钟或 SimX 充当硬件加速；必须独立呈报两者 | `sqrt5` 五次实测墙钟 vs 100 MHz 硬件毫秒；[fig04](figures/fig04_nano_sqrt5_timeline.png) |

---

## 二、学界与工业界芯片 PPA、效率与物理签核指标（ISSCC / JSSC / ISCA）

在 **ISSCC / JSSC / VLSI** 等集成电路顶会与 **ISCA / MICRO** 体系结构顶会上，AI SoC 与专用加速器必须同时展示**算力密度、能效边界、面积代价与物理签核闭合程度**：

| 维度 | 学界标准指标 | 公式 / 口径 | 在本项目中的体现 |
|---|---|---|---|
| **能量与能效 FOM** | **EDP / ED²P / ADAP / EDAP** | $\text{EDP} = E \cdot T$；$\text{ADP} = A \cdot T$；$\text{EDAP} = E \cdot T \cdot A$ | 同口径 SAIF 下，CPU Gate 30-SAIF 平均功耗 195.93 mW（P3 201.40 vs 基线 P3 SAIF 184.03 mW，+9.44%）、全 330 题 P3 算子均值能量 **-84.22%**（195.91→30.91 µJ；注：`P3-MINI-01` 10-seed SAIF 窗为 25.18 µJ / `-82%`）、P3 EDP **-97.73%**；13 会话 Nano 能量 **-12.5%**（196.27→171.80 mJ）、EDP **-28.9%**；[fig11](figures/fig11_energy_per_op_and_token.png), [fig12](figures/fig12_ppa_pareto_edp.png) |
| **System Efficiency** | **tok/s/W**（功率归一化吞吐）与 **tok/s/mm²**（面积归一化吞吐） | $\frac{\text{Output tok/s}}{P_{\text{SAIF}}}$；$\frac{\text{Output tok/s}}{A_{\text{die}}}$ | 在 23.92 mm² CPU 硅片上取得 **535.5 tok/s/W** 与 **4.39 tok/s/mm²**，对比 54.76 mm² GPU（44.6 tok/s/W、1.06 tok/s/mm²）直观体现边缘能效与面积密度优势；[fig12](figures/fig12_ppa_pareto_edp.png) |
| **PPA Pareto Frontier** | 双目标 / 多目标 Pareto 前沿 | Latency vs Energy（含等 EDP 曲率线）及 normalized PPA radar/profile | 比较 CPU Baseline、CPU Candidate（`signoff_v5_1r1w`）与 GPU Signoff；[fig12](figures/fig12_ppa_pareto_edp.png), [fig18](figures/fig18_cpu_vs_gpu_executive_dashboard.png) |
| **Signoff Power Rigor** | **Vectorless vs SAIF** + 功耗构成拆分 | Dynamic（Internal + Switching）vs Leakage；标注门级 SAIF Toggle Coverage（≥98%）与 0-mismatch 校验周期数 | 明确区分**Vectorless-vs-Vectorless**（CPU Base 163.0 → Cand 188.92 mW，3 位简表 189.0 mW）与**SAIF-vs-SAIF**（CPU Base 180.3–184.0 → Cand 192.9–201.4 mW；GPU Vectorless 1381.5 vs SAIF 1305.0 mW），杜绝跨口径混比；[fig10](figures/fig10_power_30saif_breakdown.png) |
| **Silicon Anatomy & Density** | **Die / Core Utilization / Macro vs Logic Breakdown / Routing Density** | Die Area ($\text{mm}^2$)、Macro Count & Area、Filler/Tap/Antenna/Clock/Seq/Comb 拆分、同比例 1:1 Floorplan | CPU `5.2 × 4.6 mm`（23.92 mm²，25 ROM + 12 SRAM = 37 宏占 `7.81 mm²`，有效标准单元 `0.991 mm²`，`p3_dot4` 硬件加速仅占 `79.5k µm²` = 裸片 `0.332%`）vs GPU `7.4 × 7.4 mm`（54.76 mm²，37 SRAM 宏，30% 利用率）；[fig13](figures/fig13_dual_die_floorplan_scale.png), [fig14](figures/fig14_cpu_layout_density_anatomy.png), [fig28](figures/fig28_cpu_gds_and_area_breakdown.png) |
| **Timing & PVT Closure** | **Setup/Hold Slack Histogram、Critical Path Wire-vs-Cell Ratio、Multi-Corner $F_{\max}$ & SDF** | Post-RCX SPEF 实测最坏建立/保持裕量（WNS/TNS）；关键路径拆分；`TT/SS/FF` PVT 角 $F_{\max}$ 及 `$sdf_annotate` 反标门仿 | CPU `signoff_v5_1r1w` 在 TT@100 MHz 取得 Setup WNS `+0.312 ns`（$F_{\max}=103.22\text{ MHz}$）、Hold WNS `+0.322 ns`；诚实披露 `ss_100C_1v60` 降频至 `51.6 MHz` 与宏库 TT 边界；`p3_dot4` `$sdf_annotate` 200 向量 `200/200 PASS`（`4.31–5.71 ns < 10.0 ns`）；[fig15](figures/fig15_sta_slack_critical_path.png), [fig16](figures/fig16_multicorner_fmax_sensitivity.png), [fig26](figures/fig26_sdf_timing_verification.png) |
| **Physical Signoff & Power Integrity** | **DRC / Antenna / Structural LVS / PDN / Static IR-Drop & EM / Pin Compat** | 0 违例收敛记录、静态 IR-Drop 压降（5% 签核阈值）与 EM 支路电流分布、引脚 100% 兼容 | CPU 与 GPU 双芯片 DRC=0, Antenna=0, 结构 LVS=100% (DEF↔Verilog: CPU 67,302/67,302, GPU 426,928/426,928；未跑晶体管级 LVS), PDN=PASS, Pin=PASS；OpenROAD PDNSim 实测 `signoff_v5` 全网格 C4 VDD 压降 `0.462 mV`（VSS `0.307 mV`），8-Pad 周边打线最差 `23.36 mV`（`1.30%`）、EM 峰值 `2535 µA`；321 根信号引脚 `321/321` 叠合最大偏移仅 `0.0020 µm`（零硅片税、200mm 晶圆 1,127 DPW）；[fig17](figures/fig17_signoff_closure_and_gates.png), [fig27](figures/fig27_power_grid_irdrop_em.png), [fig29](figures/fig29_pin_compat_dropin_microscope.png), [fig30](figures/fig30_wafer_map_silicon_economics.png) |
| **Power Density & Thermal Diffusion** | **2D Power Density ($\text{mW/mm}^2$) & Package Thermal Map** | 实例级功耗空间瓦片密度 + 一阶 QFN 稳态热扩散场 | CPU 平均功率密度 `8.19 mW/mm²`（GPU `23.83 mW/mm²`，低 `2.91×`），QFN-48 ($\theta_{JA}=35^\circ\text{C/W}$) 稳态峰值仅 `32.35°C`；[fig31](figures/fig31_power_density_thermal_map.png) |
| **Edge HCI & Architectural Scaling** | **HCI 100ms Threshold / Battery Autonomy / Hidden-Dim Scaling** | 人类阅读流速对照、典型微型电池可执行轮数、隐层维度与 D-Cache 拐点 | `23.3 ms` TTFT 快过 Nielsen 100ms 线 `4.3×`，`500 mAh` 可运行 `428.4k` 轮（`142.9` 天）；自编译裸机 $d=16\to 256$ 揭示 4KB D-Cache 拐点（`dot16` 边际 `3.06→4.32×`）；[fig32](figures/fig32_rv32im_instruction_dna.png), [fig33](figures/fig33_hidden_dim_scaling_dcache.png), [fig34](figures/fig34_edge_hci_and_battery_autonomy.png) |

---

## 三、微架构归因、可解释模型与统计学规范（ISCA / MICRO / Eval Rigor）

1. **Roofline Model（算术强度模型）**：将算子按 $\text{OI} = \frac{\text{Ops}}{\text{Bus Bytes}}$（或 $\text{Ops/B}$）投影到“访存带宽斜线”与“算力峰值水平线”平面，证明为什么基线 CPU P3 被标量/浮点与换算指令困在低 $\text{OI}$、高指令开销区，而软件消去浮点除法 + `p3_dot4`/`dot16` SIMD 使有效吞吐大幅左升上移；见 [fig09](figures/fig09_cpi_traffic_roofline.png)。
2. **消融与超可加协同验证（Ablation & Synergy）**：通过 $A0 \to A1 \to A2 \to A3 \to A4$ 阶梯消融并对比 $A2 \times A3$ 朴素乘积预测与 $A4$ 实测值，基于 **Amdahl 定律**揭示“标量浮点/除法软件瓶颈（$S_{A3}=3.21\times$）不先清除，硬件 `dot16`（$S_{A2}=1.07\times$）就被非 MAC 段落主导；软件优化先暴露 42% MAC 占比后，硬件 `dot16` 边际再贡献 $1.72\times$，合力冲至 $5.54\times$”；见 [fig08](figures/fig08_ablation_amdahl_synergy.png)。
3. **CPI 与总流量恒等式归因**：将总周期降幅拆分为“指令数减少贡献”与“CPI 改善贡献”，并对照 I-Bus / D-Bus 字节数降幅验证物理机制闭环；见 [fig09](figures/fig09_cpi_traffic_roofline.png)。
4. **统计显著性与回归零盲区**：对 1000 道冻结算子用例采用 **Paired Bootstrap 95% CI（2000 次有放回抽样，固定 seed）** 与 **Sign Test**，避免单报均值的伪显著；同时按四类用例矩阵（Basic / Numeric / Layout+Invalid / Protocol+Recovery）与逐题散点图（1000 个点全数可见）审视零回归门槛（$<5\%$ 回退）及 `MINI-31/32/33` UART 反压 + 中途异步复位恢复；见 [fig01](figures/fig01_ops_geomean_ci.png)、[fig02](figures/fig02_ops_1000_strip_cdf.png)、[fig03](figures/fig03_category_matrix_protocol.png)。

---

## 四、本评测套件与 `example.html` / 最终交付产物的覆盖对照

- **全面覆盖并超越 `example.html` 的可视化维度**：包含几何平均+CI 柱状图、1000 题逐题分布点图/CDF、4 类题与协议握手资格检查矩阵、$\sqrt{5}$ 对齐时间轴与仿真墙钟分离图、13 会话 LLM 指标（TTFT/TPOT/ITL/tok/s）、CPU/GPU Profiling 拆解、A0–A4 消融与超可加协同图、PPA 代价/功耗/能耗图、1:1 同比例双芯片 Floorplan、晋升门槛与 Rubric 合规面板。
- **全部数据源于最终交付的真实现有产物**（[deliverables/p3-optimize/](../deliverables/p3-optimize)、[deliverables/gpu-signoff/](../deliverables/gpu-signoff)、[deliverables/gpu-p3-optimize/](../deliverables/gpu-p3-optimize) 与 [deliverables/commercial-crossval/](../deliverables/commercial-crossval)，含 `exp1`–`exp19` 全部数据集），完全独立于任何过时实验副本，并与 `verify_release.py`（124 manifest + 76 evidence，0 bad）及 `CPU_EVIDENCE_MANIFEST.sha256`、`gpu_evidence/EVIDENCE_MANIFEST.sha256`、`GPU_OPT_EVIDENCE_MANIFEST.sha256`、`COMMERCIAL_MANIFEST.sha256` 严格绑定。
