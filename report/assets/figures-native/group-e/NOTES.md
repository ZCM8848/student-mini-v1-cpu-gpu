# group-e 原生配图说明（报告图 23–27）

生成脚本：`plot_group_e.py`（仅读取项目 JSON/报告数据，用 matplotlib 重绘；旧 PNG/SVG 未读取、裁剪、描摹或嵌入）。
输出：`fig23.png`–`fig27.png`，300 dpi、白底、`bbox_inches="tight"`，样式来自 `report/native/plot_style.py`（`apply_style`、`C`、`style_axes`、`save`、`panel_label`）。

## 运行方式

```powershell
& 'C:\Users\Casey\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\python\python.exe' `
  'report/assets/figures-native/group-e/plot_group_e.py'
```

脚本在运行时把 `report/.figdeps` 与 `report/native` 加入 `sys.path`。

## 各图数据与核对

### 图 23（exp4 + exp18）
- (a) P1/P2/P3 单次算子能耗：CPU 基线 23.671/27.609/195.907 µJ；CPU 候选 23.586/27.571/30.910 µJ；GPU 签核 1442.31/1649.91/3782.96 µJ。P3 −84.22%，与 exp4 的 `energy_delta_pct` 一致。
- (b)(c) 每输出 token 能量：含/去 EOS 分开绘制。CPU 与 GPU 基线来自 exp4 的 `fom_nano_13` / `fom_sqrt5`；GPU 优化来自 exp18 的 `all13_energy_mj=1572.59`、`sqrt5_energy_mj=188.03`，按不变的输出 token 数（92/79/11/10）相除；GPU 13 段 −23.83%，sqrt5 −22.49%。
- 每 token 的下降率与总能量下降率相同（token 数不变），因此 (b)(c) 直接支持图注中的总能量百分比。
- 原图“去 EOS”两组未删除，而是把原来的单面板拆成 (b)(c) 两个分面，给 8 pt 柱值标签留出间距。
- 原图标题句里的“CPU 平均功率 +7.8%”改由报告正文/建议图注承担，图内不重复；该值已核对（181.704→195.9333 mW，+7.83%）。

### 图 24（exp5 + 真实 STA 报告）
- Top-1000 setup/hold 端点 slack：最小值 0.31/0.32 ns（直方图），精确 WNS 0.312167/0.321912 ns；全部为正、TNS=0。
- 最差 Setup 路径：`_73544_ → data_mem_quad3`；exp5 `critical_path.summary` 取 3.26（发射时钟树）、0.35（Clk→Q）、4.26（逻辑门）、3.57（缓冲/驱动）、0.80（RCX 金属线）ns，到达 12.27 ns。真实 `sta_signoff.rpt` 显示 12.266 ns 到达、12.578 ns 要求、0.312 ns slack，与之一致。
- 分项 3.26+0.35+4.26+3.57+0.80=12.24 ns，与 12.27 ns 到达相差 0.03 ns 是各段两位小数舍入；绘制时按 12.27 ns 归一，并在图内注明“分段四舍五入合计 12.24 ns”。
- (b) 100 MHz WNS：CPU setup/hold 0.312/0.322 ns（OpenSTA），GPU setup/hold 0.0459/0.0623 ns（`gpu_physical_summary.sta_openroad_post_fill_rcx`），均有真实 `sta_signoff.rpt` 支撑。
- 旧图 C 面板（CPU/GPU WNS）保留为 (b)，但只放 4 根柱，不再堆叠更多说明。

### 图 25（exp16 + commercial-crossval 文档）
- (a) WNS：OpenSTA CPU +0.312/+0.322、GPU +0.046/+0.062；PrimeTime CPU +0.385/+0.279、GPU −0.102/−0.177。PT−O 差 +73/−43/−148/−239 ps。与 `pt/PT_STA_REPORT.md`、`pt_gpu/PT_STA_REPORT.md` 一致。
- (b) 42 条匹配路径散点（CPU setup 5、CPU hold 9、GPU setup 14、GPU hold 14），来自 exp16 `matched_paths`。Pearson r≈0.925（只作核对，不画进图）。
- (c) Formality：通过 17,257 = 16,107 DFF + 970 bbpin + 180 port；20 failing + 30 unverified 均为 ROM PG 伪影，0 功能失败。Conformal：等价 16,327 = 16,110 DFF + 180 PO + 37 BBOX；0 Non-eq；63 个对称不可达 DFF。
- (d) VCS CPU 为 baseline RTL 的 √5 11/11 token、11,080,339 周期（非 v5）；VCS GPU 为门级 + PT SDF 200 周期连通性 sanity，非功能回归；GPU 商业 LEC 未完成；Innovus/Tempus 因缺 `genus` 剔除，Innovus DRC 为 PG/LEF 伪影；GPU PT Top-20 为 100% `&` RC 注解，CPU 局部 `PARA-124`。
- 与旧图的差异：旧图写“GPU LEC 未运行（缺 mapped.v / 非必填）”，现按交付文档统一为“未完成（未达成有效比对）”；旧图 3 栏小字压缩为 (c)(d) 两个面板，避免 8 pt 以下文字。
- 需要报告方确认的问题：GPU 商业 LEC 未完成的原因在不同来源中不一致：`deliverables/commercial-crossval/README.md` 与 `COMMERCIAL_DELTA_REPORT.md` 称 `sv2v` 跨模块层次引用受阻；`report/content-3.mjs`、`report/content-5.mjs` 与 `report/content-enrich.mjs` 称 OOM/超时。本图只写“未完成”，不写原因。

### 图 26（exp11 + exp5）
- 原图是 KLayout 光刻版图渲染 + 面积拆解；新版未使用任何旧渲染图，(a) 改为按 exp5 `cpu_def_geometry.macros` 宏坐标绘制的原生 die 示意图（SRAM 12 块、ROM 25 块、dot4 中心取自 exp11）。这是示意图，不是 GDS 光栅图，请在正文中保持这一表述。
- (b) 23.920 mm² 构成：SRAM 12× 5.556（23.23%）、ROM 25× 2.250（9.41%）、有效标准单元 0.991（4.14%）、Filler 12.060（50.42%）、Tap/Decap 0.222（0.93%）、留白/布线残差 2.841（11.88%）。残差 = 23.920 − 已计入实例面积，旧图未单列，属本图的显式补齐。
- (c) 有效标准单元 7 项 ODB 分项合计 990,910.36 µm²，与 `active_std_cells_um2` 完全相等：平铺组合 398,432.13、VexRiscv 394,946.28、CTS 99,758.18、SoC/外设/DMA 55,849.81、保持/时序缓冲 26,879.53、天线二极管 9,866.96、dot4 命名寄存器 5,177.47。
- p3_dot4 79,516.26 µm² 为 Yosys SKY130HD 独立综合口径（8.02% 有效逻辑、0.332% 裸片）；图中与 ODB 分项用虚线隔开并标“独立”，不与上方分项相加。
- 旧图 ROI 文案（P3 5.56×、−84.2% 等）未入图；加速比可在正文/图注表述。

### 图 27（exp15）
- (a) HCI：CPU 候选 TTFT p50 23.3019 ms、输出 104.9242 tok/s、TTFT max 35.2752 ms；CPU 基线 31.1253 ms / 85.1711 tok/s / max 47.3903 ms；GPU 签核 46.0292 ms / 58.1518 tok/s / max 71.1651 ms。点= p50，横线末端= ttft_max_ms；参考线 100 ms、18 tok/s、7 tok/s 来自 exp15 `hci_thresholds`。
- (b) 电池轮数：CR2032 133.77/152.82/12.72k；手表 224.97/257.02/21.39k；穿戴 374.95/428.37/35.65k（CPU 基线/CPU 候选/GPU 签核）。500 mAh CPU 候选 428.37k 轮、`iot_10q_per_hr_days`=142.86 天。
- 模型假设：30-SAIF 活动能耗 + 85% DC-DC + 保持漏电待机，不含片外 DRAM 刷新/IO；不是实测续航。

## 尺寸与字号

按 165 mm 排版宽度，保存后的图像宽度为 5.69–6.35 in，均会被放大或轻微缩小；8.0 pt 的最小标注在 165 mm 宽度下实际为 8.2–9.1 pt，图内没有小于 8 pt 的文字。图内无总标题、图号、图注、来源行、水印或课程口径文字。

## 数据来源汇总

- `visualizations/experiments/exp4_ppa_energy.json`
- `visualizations/experiments/exp5_physical_sta.json`
- `visualizations/experiments/exp11_cpu_gds_and_area.json`
- `visualizations/experiments/exp15_edge_battery_hci.json`
- `visualizations/experiments/exp16_commercial_crossval.json`
- `visualizations/experiments/exp18_gpu_sw_opt.json`
- `deliverables/p3-optimize/synth/pincmp/build_v5_1r1w/sta_signoff.rpt`
- `deliverables/gpu-signoff/build/sta_signoff.rpt`
- `deliverables/commercial-crossval/`（PT/LEC/VCS 报告与 README）
