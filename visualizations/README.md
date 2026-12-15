# SOC 最终交付独立评测与可视化图库 (`visualizations/`)

本目录承载为**最终技术报告与答辩展示（Slides）**构建的独立评测实验数据与 37 张科研级多维对比图版（每张均同步提供无损矢量 `.svg` 与高分栅格 `.png`），以及直接服务技术报告撰写的 Markdown / LaTeX 自动数据总表。

> **数据独立性与真实性声明**：本目录所有数值与图形**100% 实时计算并抽取自最终 [`deliverables/`](../deliverables) 产物**与只读 [`source/`](../source) 冻结基线表，不复用任何旧版缓存实验结果；`deliverables/` 与 `source/` 原件完全只读未作任何篡改。

---

## 一、目录结构

- [`gallery.html`](gallery.html)：全量 37 张图版可视化浏览页（按报告章节分组，含结论摘要与 PNG/SVG 直链）
- [`report_tables.md`](report_tables.md) & [`report_tables.tex`](report_tables.tex)：由 `exp1`–`exp19` 自动导出的 21 组最终报告核心实测数据总表（Markdown 与 LaTeX `booktabs` 双格式，数值与图版 100% 同源）
- [`metrics_survey.md`](metrics_survey.md)：学界与工业界（MLPerf Inference v4.1 / Tiny、ISSCC / JSSC / ISCA / Roofline）AI SoC 与 Edge LLM 评价指标调研及本项目映射
- `experiments/`：面向最终交付物实时跑出的 19 组机读评测数据包：
  - `exp1_ops_stats.json` — 1000 题算子统计（Paired Bootstrap 95% CI, Sign Test, 4 类分布, RTL/Gate 一致性, `MINI-31/32/33` 90/90 协议）
  - `exp2_nano_llm.json` — 13 会话 NanoChat LLM 服务指标（TTFT / TPOT / ITL 分位数, Prefill/Decode `tok/s`, $\sqrt{5}$ 对齐时间轴, 硬件 vs 墙钟）
  - `exp3_arch_ablation.json` — CPU/GPU 热点剖析, A0–A4 全消融与 Amdahl 协同, CPI/总线字节拆解, 门级 80/20 OLS 解析模型, Roofline 点位
  - `exp4_ppa_energy.json` — 同口径 Vectorless & 30-SAIF 功耗, 单次算子与每 Token 能耗, EDP / ADP / EDAP / `tok/s/W` / `tok/s/mm²` 与 Pareto 前沿
  - `exp5_physical_sta.json` & `exp5_def_geometry.npz` — 最终 `post_signoff_v5.odb` + OpenRCX SPEF 实测 Top-1000 Setup/Hold Slack、关键路径拆解、6-Corner PVT $F_{\max}$ 及双芯片最终 DEF 宏布局/密度栅格
  - `exp6_factorial_2x3.json` — 完整 $2^3$ 正交全因子消融（新编译并实跑全部 8/8 个角，全 0/1000 bit-mismatch，Yates 主效应与交互效应闭合）
  - `exp7_waveform_traces.json` — Verilator 实测硬件波形捕获（`p3_dot4` 18 拍 Wishbone 突发、`MINI-32` 17 拍 UART 反压保持、`MINI-33` 异步复位恢复）
  - `exp8_physical_extras.json` & `exp8_cpu_core_zoom.png` — CPU v5 (`438→0`) 与 GPU inc4 (`1271→0`) Antenna/DRC 收敛曲线、CPU 分层线长 (`6.75 m` / `562,107` 通孔)、CPU 核心走廊 `5 µm/px` 显微图与 GPU GDS SHA-256 同源验证
  - `exp9_sdf_timing_sim.json` — 全芯片 `67,301` 单元 OpenROAD Post-RCX SDF 延迟统计（`159,978` IOPATH + `167,260` INTERCONNECT）与 `p3_dot4`（Yosys+OpenSTA SKY130HD TT, `13,892` 单元）Icarus `-gspecify -Tmax` 200 向量 `$sdf_annotate` 实测（`200/200 PASS`, `4.313–5.713 ns < 10.0 ns`）
  - `exp10_power_grid_irdrop.json` & `exp10_irdrop_grids.npz` — OpenROAD PDNSim 全芯片 `VDD`/`VSS` 静态 IR-Drop 与 EM 电流分析（`1,776,103` 节点、`1,251,547` 支路：C4 VDD 最差 `0.462 mV`，8-Pad 周边打线压力最差 `23.36 mV` / `1.30%`，EM 峰值 `2535.0 µA`）
  - `exp11_cpu_gds_and_area.json` — KLayout `0.30.12` 真实 DEF+GDS 全芯片及 `140×140 µm` `p3_dot4` 核心微距渲染，搭配 `post_signoff_v5.odb` 全实例与 Yosys `p3_dot4` 面积拆解（`p3_dot4` `13,892` 门 / `79,516 µm²`，仅占裸片 `0.332%`）
  - `exp12_pin_compat_and_wafer_econ.json` — 321 根顶层信号引脚逐根坐标/金属层对照（`321/321` 匹配，最大偏移 `0.0020 µm`，零扩片税），以及 200 mm 晶圆排片（CPU `1,127` vs GPU `483` Gross DPW）与 Murphy 良率/成本效率核算
  - `exp13_power_density_thermal.json` & `exp13_power_thermal_grids.npz` — OpenROAD 全芯片实例功耗空间映射与 QFN-48 2D 稳态热扩散解（均功率密度 `8.19 mW/mm²` vs GPU `23.83 mW/mm²`，$T_{\max}=32.35\ ^\circ\text{C}$）
  - `exp14_inst_dna_and_scaling.json` — Verilator P3 全 330 题 RV32IM 指令级周期 DNA 与 64-Bin 执行条形码（软浮点 `71.7%→10.2%`），以及自编译裸机维度 Scaling Law 扫描（$d \in [16..256]$）与 4 KB D-Cache 拐点观测
  - `exp15_edge_battery_hci.json` — 人类交互 HCI 响应红线（`23.3 ms` vs `100 ms` 线；`104.9 tok/s` vs `18 tok/s` 阅读线）与 CR2032 / 300 mAh / 500 mAh 边缘电池续航推演
  - `exp16_commercial_crossval.json` — 商业 EDA（Synopsys PrimeTime / Formality / VCS + Cadence Conformal）独立交叉验证统计、`42` 条同路径 STA 相关性对照及日志勘误审计边界
  - `exp17_hand_model_vs_sim.json` — 第一性原理手算物理模型 vs EDA 签核仿真（`B1.1` Logical Effort `35` 级关键路径 vs OpenSTA、`B1.2` SPEF 广义 Elmore & `0.5RC` vs OpenRCX/STA、`B1.3` $\alpha C V^2 f$ vs 30-SAIF/PT PX、`B3.1` 建立/保持时间方程代换）
  - `exp18_gpu_sw_opt.json` — GPU P3 纯软件优化（`1,000` 算子 `1.236×` / `p3_ok 2.390×`、`9` 变体消融、`13` 句 NanoChat `1.323×` & 能耗 `-23.8%`、PT 3-Corner PVT 与 PX Vectorless、双平台 A+D 满分对照）
  - `exp19_format_and_migration.json` — `C.1` `P3_OK` BF16-RNE vs RTZ（`1,737/7,840` 偏差）、Q5.11 vs Q5.7（`2,560/15,680` Q 偏差）、GPU Q22 32 位移位溢出保护（`56/306` 偏差）受控消融，`B2.3` 落选方案实测对比（`v4` `152.32 mW` / standalone `dot16` `79,516 µm²` & `1.301 mW`）与 `C.4` `180→28→7 nm` 线延迟/静态漏电一阶解析外推预测
- `scripts/`：零硬编码可并行复现脚本（`run_all.sh`、`common_viz.py`、`exp1`–`exp19`、`plot_group_a`–`l`、`export_report_tables.py`、`build_gallery.py`）
- `figures/`：37 套出版级矢量与高分位图（`fig01`–`fig37`，共 74 个图片文件）

---

## 二、覆盖 `example.html` 全部可视化方法并扩展至最终报告章节

| 章节用途 / 报告主题 | 图版编号 | 所覆盖的可视化方法 | 对齐 `example.html` 与学界标准 |
|---|---|---|---|
| 1000 题算子提速 & 双平台规模 | [`fig01_ops_geomean_ci`](figures/fig01_ops_geomean_ci.png) | 分组柱状 + 95% CI 误差棒 + 对数总周期对照 | 几何平均柱状 + 显著性 CI + Sign Test |
| 逐题回归盲区检查 & 一致性 | [`fig02_ops_1000_strip_cdf`](figures/fig02_ops_1000_strip_cdf.png) | 1000 点全量 Strip/Scatter + ECDF + RTL/Gate 1:1 散点 | 全量 1000 点可见 + 无回归门限可视化 |
| 四类覆盖矩阵 & 协议资格 | [`fig03_category_matrix_protocol`](figures/fig03_category_matrix_protocol.png) | 四类矩阵均值/CI + `MINI-31/32/33` 握手与复位资格卡 | 4 类覆盖矩阵 + CPU UART/Reset 恢复实证 |
| $\sqrt{5}$ 会话 & 真实性红线 | [`fig04_nano_sqrt5_timeline`](figures/fig04_nano_sqrt5_timeline.png) | 多模式对齐 Token 甘特时间轴 + 对数硬件/墙钟分离条 | 4 执行对齐 + HW Time vs Wall Clock |
| 13 段 NanoChat 逐问提速 | [`fig05_nano_13sessions_speedup`](figures/fig05_nano_13sessions_speedup.png) | 13 会话堆叠条 (Prefill+Decode) + 逐问提速比 | 13 会话逐问对比与 MoE FFN 拆解 |
| LLM 推理服务 SLA 与吞吐 | [`fig06_llm_serving_distributions`](figures/fig06_llm_serving_distributions.png) | TTFT / TPOT / ITL 分位箱线 (p50/p95/Max) + Prefill/Decode `tok/s` | MLPerf Inference v4.1 含/去 EOS 口径 |
| 双平台 Profiling 瓶颈定位 | [`fig07_profiling_hotspots`](figures/fig07_profiling_hotspots.png) | 100% 堆叠占比条 + CPU/GPU 函数热点横向排序 | 优化先改 P3 的采集证据 |
| 软硬协同消融与 Amdahl | [`fig08_ablation_amdahl_synergy`](figures/fig08_ablation_amdahl_synergy.png) | A0→A4 五档消融阶梯 + 朴素相乘 vs 实测超可加对比 | 剥离变量与 Amdahl 超可加定量证明 |
| 微架构归因与 Roofline | [`fig09_cpi_traffic_roofline`](figures/fig09_cpi_traffic_roofline.png) | 指令/CPI/总线降幅归因 + OLS 留出精度 + Log-Log Roofline | ISCA/MICRO 可证伪解析模型与 Roofline |
| 功耗同口径与 30-SAIF 窗口 | [`fig10_power_30saif_breakdown`](figures/fig10_power_30saif_breakdown.png) | 电路组堆叠对比 + 30 个工作负载 SAIF 窗口条形图 | Vectorless & SAIF 同口径严格隔离 |
| 能耗账本与 Tokens/Joule | [`fig11_energy_per_op_and_token`](figures/fig11_energy_per_op_and_token.png) | 对数单次算子能耗 ($\mu\text{J}$) + 每 Token 能耗 ($\text{mJ/tok}$) | Energy = Power × Time 净减耗账本 |
| ISSCC 多目标 PPA Pareto | [`fig12_ppa_pareto_edp`](figures/fig12_ppa_pareto_edp.png) | 等 EDP 曲线 Pareto 散点 + `tok/s/W`、`tok/s/mm²`、EDAP | ISSCC/JSSC 标准系统优值对比 |
| 双芯片 1:1 Floorplan & 面积 | [`fig13_dual_die_floorplan_scale`](figures/fig13_dual_die_floorplan_scale.png) | DEF 精确坐标 1:1 比例双裸片布局 + 器件面积组成 | CPU 5.2×4.6 mm vs GPU 7.4×7.4 mm |
| CPU 版图与布线热力解剖 | [`fig14_cpu_layout_density_anatomy`](figures/fig14_cpu_layout_density_anatomy.png) | 50 µm Tile 标准单元密度与线网段密度双热力图 + 宏轮廓 | 基于最终 292 MB DEF 实测生成 |
| Post-RCX 时序与关键路径 | [`fig15_sta_slack_critical_path`](figures/fig15_sta_slack_critical_path.png) | Top-1000 Setup/Hold 直方图 + 12.27 ns 关键路径逐级拆解 | 发射时钟/逻辑门/Buffer/RCX 线延迟分摊 |
| 多 Corner 时序灵敏度 | [`fig16_multicorner_fmax_sensitivity`](figures/fig16_multicorner_fmax_sensitivity.png) | 6 PVT 角 Setup/Hold WNS & $F_{\max}$ 对比（含部分角披露） | TT/FF 达标 vs SS 降频物理诚实边界 |
| 物理签核与 Rubric 门控矩阵 | [`fig17_signoff_closure_and_gates`](figures/fig17_signoff_closure_and_gates.png) | 双芯片 DRC/Ant/LVS/PDN 表 + 16/16 门控格 + Rubric 就绪度 | 完整对接 `candidates.json` 与 `rubric.json` |
| 16:9 答辩总览仪表盘 | [`fig18_cpu_vs_gpu_executive_dashboard`](figures/fig18_cpu_vs_gpu_executive_dashboard.png) | Hero KPI 卡 + Amdahl 杠杆 + 三方对照表 + 边界/复现结论 | 开场定调或收尾总结单页幻灯片 |
| 软硬微架构拓扑与 P3 数据流 | [`fig19_arch_and_p3_dataflow`](figures/fig19_arch_and_p3_dataflow.png) | VexRiscv m2sPipe/`p3_dot4`/1R1W 拓扑 + P3 算子前后数据流对比 | 直观解释指令/访存流降幅来源 |
| 双芯片 Antenna/DRC 收敛曲线 | [`fig20_signoff_convergence_history`](figures/fig20_signoff_convergence_history.png) | CPU v5 (`438→0`) & GPU inc4 (`1271→0`) 天线/DRC 多轮收敛轨线 | 验证工程调优闭环（全程 DRC=0） |
| 候选演进谱系与决策树 | [`fig21_candidate_genealogy`](figures/fig21_candidate_genealogy.png) | SW/HW 双支路、v4 1RW 端口退化修复至 v5 胜出的候选谱系图 | 工程决策树与失败方案淘汰记录 |
| 四象限跨层级周期分解 | [`fig22_four_quadrant_cross_layer`](figures/fig22_four_quadrant_cross_layer.png) | RTL vs Gate × Base vs Cand 四象限 P0–P3 分算子周期对比 | 揭示 iBus wait-state 等跨层级微差异 |
| 完整 $2^3$ 正交因子实验 | [`fig23_factorial_2x3_orthogonal`](figures/fig23_factorial_2x3_orthogonal.png) | 8/8 正交角实测柱状对比 + Yates 主效应/交互效应严格分解 | `C010`/`C101`/`C011` 新角实测 0 失配 |
| 真实 RTL 周期级硬件波形 | [`fig24_hw_waveform_traces`](figures/fig24_hw_waveform_traces.png) | `p3_dot4` Wishbone 突发读回、UART 17 拍反压、异步复位捕获波形 | 实测逐周期硬件信号证据（非示意图） |
| 双芯片物理版图视觉实貌 | [`fig25_dual_chip_silicon_showcase`](figures/fig25_dual_chip_silicon_showcase.png) | GPU 3D GDS 叠层 + MET2 局部特写 + CPU `5 µm/px` 走廊 + 分层线长 | SHA-256 同源 GPU GDS & CPU DEF 实图 |
| SDF 时序反标后仿验证 | [`fig26_sdf_timing_verification`](figures/fig26_sdf_timing_verification.png) | 67k 全芯片 SDF 延迟直方图 + `p3_dot4` 200 向量 `$sdf_annotate` 散点 | 200/200 PASS · 0 X 传播 · <10 ns @100MHz |
| 静态 IR-Drop 与 EM 签核 | [`fig27_power_grid_irdrop_em`](figures/fig27_power_grid_irdrop_em.png) | 8-Pad 周边打线压降热力图 + 1.25M 支路 EM 热力图 + C4/VSS 阈值对照 | 23.36 mV 远低于 90 mV (5%) 门限 |
| CPU GDS 版图与面积 ROI | [`fig28_cpu_gds_and_area_breakdown`](figures/fig28_cpu_gds_and_area_breakdown.png) | KLayout CPU v5 全芯片/微距实图 + ODB/Yosys 模块硅片面积精算条 | `p3_dot4` 仅占 0.332% 裸片换 5.56× 提速 |
| 原位热替换引脚叠合证明 | [`fig29_pin_compat_dropin_microscope`](figures/fig29_pin_compat_dropin_microscope.png) | 四边 321 引脚环状叠合图 + Zero-NRE 替换与重流片对比 | 321/321 偏差 ≤0.0020 µm，ΔDie=0% |
| 200mm 晶圆排片与经济学 | [`fig30_wafer_map_silicon_economics`](figures/fig30_wafer_map_silicon_economics.png) | 双芯片实尺度晶圆排片图 + Murphy 良率曲线 + 单位成本吞吐 | CPU 1,127 vs GPU 483 颗，4.47× perf/$ |
| 2D 功率密度与稳态热斑 | [`fig31_power_density_thermal_map`](figures/fig31_power_density_thermal_map.png) | 全芯片 2D 功率密度 + QFN-48 热扩散场 + 模块功耗占比 | 均密度 8.19 mW/mm²，支持无风扇被动散热 |
| RV32IM 指令级执行 DNA | [`fig32_rv32im_instruction_dna`](figures/fig32_rv32im_instruction_dna.png) | 7 类指令周期条对比 + Case #670 64-Bin 执行流 DNA 光谱 | 软浮点 71.7%→10.2%，直观展现脉冲重塑 |
| 维度 Scaling 与 D-Cache 墙 | [`fig33_hidden_dim_scaling_dcache`](figures/fig33_hidden_dim_scaling_dcache.png) | 自编译裸机 d=16..256 提速与 MAC/cyc + 4 KB D-Cache 边界 | d=64 缓存墙前后均持续获得 3.1→4.3× 净增益 |
| 边缘 HCI 红线与电池续航 | [`fig34_edge_hci_and_battery_autonomy`](figures/fig34_edge_hci_and_battery_autonomy.png) | TTFT/速率 vs Nielsen 100ms 与阅读线 + 三款微型电池轮数 | 500 mAh 跑 42.8 万轮 (142.9 天 @10q/h) |
| 商业 EDA 独立交叉验证 | [`fig35_commercial_crossval`](figures/fig35_commercial_crossval.png) | PrimeTime 42 同路径相关性 + 双商业 LEC + 认证边界矩阵 | CPU PT +0.385/+0.279 ns MET；双重 LEC 0 功能失败 |
| 第一性原理手算 vs EDA 仿真 | [`fig36_hand_models_vs_eda`](figures/fig36_hand_models_vs_eda.png) | Logical Effort 35 级 + Elmore 5 网 + $\alpha C V^2 f$ + 时序方程 | 量化 B1.1–B1.4 物理归因与 B3.1 建立/保持代换 |
| GPU P3 纯软件优化与双平台总览 | [`fig37_gpu_p3_sw_opt_and_ablation`](figures/fig37_gpu_p3_sw_opt_and_ablation.png) | GPU 1000 算子 + 9 变体消融 + NanoChat 能耗 + PT 3-Corner | 不改硬件实现 GPU 10/10，双平台齐满 A+D |

---

## 三、一键干净复现

所有脚本通过 `Path(__file__).resolve().parents[2]` 动态定位工作区根目录，不含 `/mnt/hotmodels` 硬编码路径：

```bash
# 从零并行重跑全部 19 个评测实验 + 37 张图版 + 21 张报告总表 + gallery 校验
bash visualizations/scripts/run_all.sh
```

环境依赖：`/usr/bin/python3`（含 `numpy`、`PIL`、`cairo`、`gi` / `Rsvg`、`Noto Sans CJK SC` 字体）、`verilator` + `g++`、`riscv64-unknown-elf-gcc`、`yosys` + `sta` + `iverilog`（SDF 门仿）、`klayout`（`0.30+` 无头版图渲染）与 OpenROAD（`exp5`/`exp9`/`exp10`/`exp11`/`exp13`，可通过 `OPENROAD_BIN` 等环境变量覆盖）。
