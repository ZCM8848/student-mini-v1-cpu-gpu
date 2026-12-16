# group-d 原生配图说明（报告图 14、15、16、18、19）

生成方式：`make_figs.py` 只读取 `visualizations/experiments/*.json`，用 matplotlib 重画；没有读取、裁切、嵌入或描摹任何旧 PNG/SVG。所有数值由 `validate.py` 重新计算并与 JSON 字段核对（输出见下）。共享样式来自 `report/native/plot_style.py`，字号 8–9.5 pt，300 dpi，白底；每图一个 `figNN.png`，未拆成多图。

## 图 14（旧 fig36_hand_models_vs_eda）
- 数据：`exp17_hand_model_vs_sim.json` 的 `b1_1_logical_effort`、`b1_2_elmore_wire`、`b1_3_power_acv2f`、`b3_1_timing_equations`。
- 重排为 6.5×6.7 in 的 2×2。旧图是 4 个面板塞在 12 in 宽画布上，缩到 165 mm 后字号只有约 3–4 pt，这是“看不清”的主因；新图在 165 mm 下保持 8–9.5 pt。
- (a) 旧 35×2 柱改为 parity 散点 + 1:1 线；突出第 10 级（1.925 vs 0.713 ns）与第 27 级，保留求和/逐级 MAPE 两条关键数字；删除“大扇出 RC 屏蔽”等长注释。
- (b) 旧 5×4 柱改为每网 4 个估计的 dot plot；R/C 标签与平均误差长句删除，误差留在图注/正文。
- (c) 只保留 4 根柱（CPU 手算、CPU 30-SAIF、GPU 手算、GPU OpenROAD 无向量）；CPU OR 无向量、GPU 30-SAIF、GPU PT PX 三根柱删除以免拥挤。数值仍可在图 13/exp17 查到。
- (d) 删除旧 B3.1 公式表和 B1.4 四条归因，改为 OpenSTA/PrimeTime 裕量点图（CPU Setup/Hold、GPU Setup/Hold）。
- 核对：逻辑努力 35 级求和 9.4077 vs 8.206 ns（+14.64%），逐级 MAPE 43.74%；Elmore 均值 +9.46% / −24.13% / +1.99%，0.5RC 单网 −39%～+53%；CPU 30-SAIF 总 195.93 mW，其中 Switching 53.39、Internal 141.97，Internal 占 72.46%；GPU OR 无向量总 1381.48 mW，Internal 1024.38，占 74.15%；CPU 手算 63.77 vs SAIF Switching 53.39（+19.44%）。
- 已知不一致：① exp17 中 GPU PrimeTime 裕量为 −0.10/−0.18 ns（JSON 两位小数），正文引用原始报告为 −102/−177 ps；图中按 JSON 标注。② CPU 30-SAIF 的分量之和为 195.78 mW 而 JSON total=195.93 mW，柱高/柱标按分量和 195.8，与旧图一致。③ 图注建议里的 74.2% 使用 GPU OpenROAD 无向量口径（旧图 badge 也写 74.2%），不是 GPU 30-SAIF。

## 图 15（旧 fig32_rv32im_instruction_dna）
- 数据：`exp14_inst_dna_and_scaling.json` 的 `dna_a0_baseline_p3`、`dna_a4_candidate_p3`。
- 布局改为上 (a) 下 (b)，6.5×5.1 in。7 类颜色与顺序不变，共享图例一次。
- (a) 100% 堆叠条（A0/A4 各一条），只标 ≥7% 的扇区；(b) 64 段等周期切片堆叠柱，两行（A0、A4），删除旧图标题/badge/结论框。
- 核对：百分比和 99.99 / 100.01（原始一位小数舍入）；软浮点 71.68→10.19；P3 周期 25,277,336→5,003,195；Case #670 104,242→19,261（18.48%）；软浮点周期 −97.19%。barcode 每段 1628–1629 拍（A0）或 300–301 拍（A4），无空段。
- 旧图注里的“优化后 77.8% 位于 exec_p3_body”是函数级数据，exp14 没有；本图未复现，需正文/其余图保留。

## 图 16（旧 fig09_cpi_traffic_roofline）
- 数据：`exp3_arch_ablation.json` 的 `cpi_bus_decomposition`、`analytical_cycle_model_gate`、`roofline_points`、`roofline_ceilings_100mhz`。
- 旧图三个窄面板拼在 12 in 画布；新图 6.5×6.3 in，上排 (a)(b)，下排 Roofline 占满整行。删除 A0→A4 计数器文字框、OLS 系数框、5% 阈值线和 P3 说明文字。
- 核对：指令/CPI 贡献 90.03/9.97，I+D 总线 −75.84%，P3 总线 −89.55%；OLS 留出 MAPE 1.9639/3.1069/1.8791%，R²=0.999463/0.999182/0.999349；Roofline 9 个点全部画出，P1/P2 为小点、P3 为大点。
- **需要修改的报告图注**：现报告图 16 图注（与旧图内文字）写“P3 在 Roofline 上向右上移动 5.6×”。按 roofline_points：CPU 基线 P3 = (0.0326, 0.0187)，CPU 候选 v5 P3 = (0.2869, 0.1294)；吞吐 0.1294/0.0187 = 6.92×，总线算术强度 0.2869/0.0326 = 8.80×，总周期 35.13M/5.06M = 6.94×。5.5× 实际来自 `ablation.configs.A4.by_operator.p3.speedup_ok_vs_a0 = 5.536×`，与 Roofline 两点不是同一口径。新图与图注建议改用 6.9×（吞吐）或同时给出 OI×8.8。

## 图 18（旧 fig26_sdf_timing_verification）
- 数据：`exp9_sdf_timing_sim.json` 的 `full_chip_sdf` 与 `postroute_dot4_cone_sim`。
- 6.5×3.55 in 双面板；删除旧图“全芯片 SDF 规模”条、绿色结论卡、67k+25 ROM 编译限制说明与 X 传播徽标；保留 13,892 单元、200/200、0 X/Z、max 5.713 ns、10 ns 周期线等必要信息。
- (a) 纵轴改用对数占比：RC 线网第一桶 78.3%，线性轴会把 IOPATH 的 1–9% 分布压到几乎看不见。柱高分别按 159,978 / 167,260 条归一。
- 截断：`hist_counts` 求和等于 count，末桶含所有 >0.575 ns 的尾部（RC p99=5.774 ns、max 36.839 ns），并非只有 0.575–0.60 ns；图轴沿用旧图“0.60 ns 截断”文字。
- 核对：67,301 / 159,978 / 167,260；p3_dot4 13,892 单元、200 向量、200 通过、0 X/Z、min 4.313 / p50 5.015 / p95 5.478 / max 5.713 ns，裕量 4.287 ns。

## 图 19（旧 fig33_hidden_dim_scaling_dcache）
- 数据：`exp14_inst_dna_and_scaling.json` 的 `scaling_law.series`。
- 6.5×3.55 in 双面板；删除旧图 badge、结论框和“命中工作集区”等文字；CPI 拐点改为 (b) 内 8 pt 注记（带白底以遮住虚线）。
- x 轴只标 16/32/64/128/256，48/96/192 为无标签次刻度，避免 128/192/256 在 165 mm 下重叠。
- 核对：d=16 的 dot16/sw/marginal = 9.509/3.106/3.061，d=256 = 4.936/1.144/4.316；`fits_4kb_dcache` 在 16/32/48 为 true、64 起为 false（工作集 4160 B > 4096 B），阴影从 d=64 开始；CPI（SW+dot16）d=32/64/256 = 2.324/2.482/2.705，MAC/拍 d=16/64/256 = 0.231/0.326/0.366；8 个 d 全部 bit-exact。

## validate.py 关键输出
```
[fig14] LE stages 35 sum hand 9.4077 sum gate 8.206 gate_err 14.64 MAPE 43.74
[fig14] Elmore mean err tau/step/0.5rc: 9.46 -24.13 1.99
[fig14] CPU internal share 72.46 GPU OR-vec internal share 74.15
[fig14] CPU/GPU slack: 0.312 0.322 0.0459 0.0623 -0.1 -0.18
[fig15] soft fp pct 71.68 -> 10.19 ... case670 104242 -> 19261 (18.48%)
[fig16] instr/cpi/bus/p3bus: 90.03 9.97 75.84 89.55
[fig16] OLS MAPE: p1 1.9639 p2 3.1069 p3 1.8791; R2 0.999463/0.999182/0.999349
[fig16] roofline ratios: throughput 6.92 OI 8.8 cycles 6.94 (A4/P3-OK geomean 5.5359)
[fig18] 67301 / 159978 / 167260; first-bin ic share 78.32; p3_dot4 200/200, max 5.713, margin 4.287
[fig19] d=16 9.509/3.106/3.061; d=256 4.936/1.144/4.316; fits_4kb false from d=64
```
