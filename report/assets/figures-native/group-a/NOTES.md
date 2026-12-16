# group-a 原生图版说明（报告图 1、2、3、22）

## 输出

| 报告图号 | 新文件 | 300 dpi 尺寸 | 旧文件（仅用于核对，未读取像素） |
|---:|---|---|---|
| 1 | `fig01.png` | 2007 × 2004 px (6.69 × 6.68 in) | `visualizations/figures/fig13_dual_die_floorplan_scale.png` |
| 2 | `fig02.png` | 1953 × 1631 px (6.51 × 5.44 in) | `visualizations/figures/fig22_four_quadrant_cross_layer.png` |
| 3 | `fig03.png` | 1891 × 1831 px (6.30 × 6.10 in) | `visualizations/figures/fig24_hw_waveform_traces.png` |
| 22 | `fig22.png` | 1950 × 1442 px (6.50 × 4.81 in) | `visualizations/figures/fig21_candidate_genealogy.png` |

全部由 `make_figures.py` 从源 JSON 重绘（matplotlib，`report/native/plot_style.py` 的 `apply_style` / `C` / `style_axes` / `panel_label` / `save`），未嵌入、裁切、描摹旧图或旧图局部。`manifest.json` 给出面板、建议图注、来源与简化说明。

## 复现

```
C:\Users\Casey\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\python\python.exe report/assets/figures-native/group-a/make_figures.py
C:\Users\Casey\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\python\python.exe report/assets/figures-native/group-a/validate_numbers.py
```

`validate_numbers.py` 只读源文件，打印本组图编码的关键数值。输出已与旧脚本中的数值逐项核对。

## 关键数值核对

### 图 1（exp5_physical_sta.json）

- 裸片：CPU 5.20 × 4.60 mm = 23.92 mm²（利用率 38%）；GPU 7.40 × 7.40 mm = 54.76 mm²（利用率 30%）；GPU/CPU = 2.289×。
- 有效放置面积（= physical_metrics.design_area_um2，不含 Filler）：CPU 9.0192 mm²，GPU 16.2867 mm²。
- 硬核宏：CPU 7.8061 mm²（12 颗 SRAM 5.5561 + 25 颗 ROM 2.2500）= 有效放置的 86.55%；GPU 8.4638 mm²（D-Cache 64×128 ×16 = 3.4306；RegFile 32×256 ×16 = 3.0131；SRAM 32×1024 ×4 = 1.8520；DP 80×64 ×1 = 0.1680）= 51.97%。
- 面积账本拆分为 硬核宏 / 其余已放置 / 未放置与填充；两组三项之和分别为 23.92 与 54.76 mm²（舍入误差 0.01）。
- 交叉核对 exp11_cpu_gds_and_area.json：macros_pct_of_die = 32.63%（= 7.8061/23.92），与图 (a) 标注一致。
- 物理版图面板直接使用 DEF 坐标（CPU 37 个、GPU 37 个宏），以 1 mm 比例尺同图展示。

### 图 2（exp1_ops_stats.json、exp2_nano_llm.json）

1000 题总周期：

| 象限 | 总数（拍） | 图 (a) 标注 |
|---|---:|---:|
| 基线 RTL | 39,462,786 | 39.46 M 拍 |
| 基线 Gate | 44,655,332 | 44.66 M 拍 |
| 候选 RTL | 13,946,118 | 13.95 M 拍 |
| 候选 Gate | 13,944,257 | 13.94 M 拍 |

- 与 `deliverables/p3-optimize/cpu_evidence/results/summary.json → soc_4grid` 的四个 `ops_all_cycles_sum` 完全一致。
- 门级/RTL 开销：基线 P1 +8.10%、P2 +7.38%、P3 +14.73%、全量 +13.16%；候选 P1 −0.021%、P2 +0.009%、P3 −0.029%、全量 −0.013%。
- NanoChat 13 会话总周期：基线 RTL 102.00M、基线 Gate 108.02M、候选 RTL 87.67M、候选 Gate 87.68M。
- 旧图 (a) 中 P1/P2/P3 的 4 个象限数值（4.01/4.84/30.62；4.33/5.19/35.13；4.04/4.84/5.07；4.03/4.84/5.06 M）均与源数据一致，保留在矩阵卡片内。

### 图 3（exp7_waveform_traces.json）

- dot4：18 拍；C10 与 C15 为读周期（tag = RD dot16），`miso_i32` 分别为 13 与 −2；ack 与 cyc&stb 逐拍相同；写阶段为 C2–C5（A0–A3）、C6–C9（B0–B3）、C11–C14（B0–B3）。
- MINI-32：46 个采样（C1240–C1285）；ready=0 为 C1240–C1256 共 17 拍；C1257 首次 ready=1；valid=1 从 C1240 到 C1257，C1258 撤销；data 恒为 0x7b。
- MINI-33：46 个采样（C1995–2040）；reset=1 为 C2004–C2018 共 **15** 个采样周期；src_valid 在 C2002 有 1 拍高脉冲；data 在 C2002 由 0x22 变为 0x3a 并保持。
- 旧图/报告写 MINI-33 为 16 周期复位；exp7 原始 JSON 只能数到 15 个 reset=1 采样。图中按数据标 15 拍，详见下方“需报告方确认的口径”。

### 图 22（candidates.json）

| 节点 | status | parent | 1000 题周期 | geomean vs A0 | >5% 退化例 | 最坏比 |
|---|---|---|---:|---:|---:|---:|
| A0 | BASELINE | — | 33,121,895 | 1.0000 | 0 | — |
| A1 | ABLATION | A0 | 33,080,535 | 1.0022 | 0 | — |
| A2 | REJECTED_SOLO_HW | A1 | 31,375,501 | 1.0459 | 10 | 1.3028 |
| A3 | HOLD_SW_ONLY | A0 | 15,688,958 | 1.3661 | 1 | 1.0541 |
| A4 | PROMOTED_CORE | A3 | 12,373,443 | 1.5591 | 0 | 1.0332 |
| signoff_v4 | ARCHIVED_SUPERSEDED | A4 | — | — | — | — |
| signoff_v5_1r1w | PROMOTE | A4 | — | — | — | — |

- `signoff_v5_1r1w.promotion_gates` 共 16 项，全部为 true；图中底部 16 个方块即这 16 项。
- 父链按 parent 字段绘制：A0→A1→A2、A0→A3→A4、A4→signoff_v4 / signoff_v5_1r1w。旧图把 A3 画成 A0 的直接分支并在 A4 处连上 A2 的虚线；数据中 A4 的 parent 是 A3，本图照此绘制。

## 需报告方确认的口径问题（未改动任何 report 文件）

1. **图 2 的“逐题 0 周期差”**：报告 `content-0.mjs` 的图 2 图注与旁注、`CPU_FINAL_REPORT.md §06` 称候选 RTL 与候选 Gate 在 1000 题上逐题 0 周期差。但本图使用的 `exp1_ops_stats.json → per_record` 以及 `results/candidate/{rtl,gate}/*.jsonl` 显示：**570/1000 题周期不同**（Gate−RTL 合计 **−1,861 拍**，范围 −1,751…+1,775；P1/P2/P3 分别为 143/179/248 题不同，差值 −865/+459/−1,455）。1000 题的指令数与输出 bits 完全相同。CPU_FINAL_REPORT §06 提到另一次 10 分片运行得到 `diffs_vs_rtl = 0`，但 results/ 下没有那套逐题文件，无法复核；而正文主表的候选 Gate 总数 13,944,257 与候选 RTL 13,946,118 本身也不相等。图上只按现有数据写“总差 −1,861 拍（−0.01%），逐题差异正负相抵”；建议把图注/旁注改为总周期口径，或补入 10 分片数据后再声称逐题零差。
2. **图 3 的 MINI-33 复位宽度**：旧图及正文/协议测试描述为“16 周期复位”，exp7 采样序列中 `asic_reset_i` 高电平为 C2004–C2018 共 15 拍。可能源于 testbench 在触发当拍先自减（`rst_rem = 16; rst_rem--`）后再驱动 reset，导致实际波形少 1 拍。图上按数据标 15 拍；建议正文/图注统一为“设计 16 拍（exp7 波形采样 15 拍）”或核对 testbench 后再定稿。
3. **图 3 图注中的“随机握手”**：exp7 只有 dot4、MINI-32、MINI-33 三组轨迹，没有 MINI-31 随机反压波形；旧图同样没有。报告图 3 图注若保留“随机握手”，需说明它由 MINI-31 结果（正文/其他图）支持，而不是本图波形；或者把图注限定为“17 拍 UART 反压与中途复位”。
4. **来源行差异**：报告图 2 的来源行写 `summary.json`；图 2 实际绘图数据来自 `exp1_ops_stats.json` 与 `exp2_nano_llm.json`，与 summary.json 四象限总数一致（已在 manifest 中同时列出）。报告图 3 的来源行与旧图一致为 `exp7_waveform_traces.json`。

## 可视化检查

- 四张图均用 `read_image` 逐张检查，修正了标签碰撞（图 1 的 CPU/GPU 说明与比例尺、图 1(b) 图例与 (c) 轴标签、图 2(b) 图例与 P1 标签、图 3(a) 地址标签拥挤）、文字溢出（图 22 卡片）等问题。
- 所有图内文字 ≥ 8 pt；面板标题 9.5 pt、刻度 8.5 pt、轴标题 9 pt（注释 8.0–8.4 pt）；无总标题、图号、图注、来源行、徽章或考核用语。
- 仅使用 `plot_style.py` 的 `C` 调色板（及其透明度混色）。
- 图 1 输出宽度 6.69 in，按 165 mm 置入时约缩小 3%，基础字号约 8.7 pt；其余三图宽度 6.30–6.51 in，置入时字号不缩小或略放大。所有图高度均可在报告版式中重排。
