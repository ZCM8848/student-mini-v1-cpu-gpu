# Group C 原生图版说明（报告图 6、10、11、12、13）

本目录只包含新绘制的图版与生成/核对脚本。所有图均由项目内 JSON 数据用 matplotlib 重新绘制，未嵌入、裁剪、描摹、重新着色或放大任何旧 PNG/SVG。旧图（`visualizations/figures/fig37`、`fig05`、`fig06`、`fig04`、`fig10`）仅用于核对数据与旧版面板内容。

## 文件

| 文件 | 说明 |
|---|---|
| `fig06.png` | 报告图 6：GPU 1000 算子周期、P3 9 变体消融、NanoChat 时延与能耗 |
| `fig10.png` | 报告图 10：13 段 NanoChat CPU 门级端到端时延与逐会话加速比 |
| `fig11.png` | 报告图 11：TTFT / TPOT / ITL 的 p50–p95 与吞吐率 |
| `fig12.png` | 报告图 12：√5 token 时间轴与芯片时间/仿真墙钟 |
| `fig13.png` | 报告图 13：CPU / GPU 30-SAIF 功耗构成与同口径均值 |
| `manifest.json` | 图号、旧文件、面板、建议图注、来源、数据源与简化说明 |
| `make_figures.py` | 生成全部 5 张图的脚本 |
| `verify_numbers.py` | 不写文件的数值核对脚本（本次 36/36 通过） |

## 重新生成与核对

```powershell
& 'C:\Users\Casey\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\python\python.exe' report/assets/figures-native/group-c/make_figures.py
& 'C:\Users\Casey\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\python\python.exe' report/assets/figures-native/group-c/verify_numbers.py
```

脚本从 `visualizations/experiments/` 读取 exp2/exp4/exp17/exp18，从 `deliverables/gpu-p3-optimize/results/summary.json` 读取 GPU 优化 RTL 的 √5 周期与墙钟；不读取 `demo/`，不写入本目录之外的任何文件。`make_figures.py` 仅通过 `report/native/plot_style.py` 的 `apply_style / C / style_axes / save / panel_label` 输出；未修改 `report/native/`、`report/assets/figures-report/`、内容模块或构建脚本。

## 数据核对（verify_numbers.py 输出摘要）

- 图 6：1000 题几何平均 1.2358×；P3 正常用例 2.3900×；L1 去 Q22 后 P3 330 题总周期较 A4 +57.09%；L2 去 Q5 后 +69.06%；A4 相对 A3 +0.478%（约 +0.48%）；NanoChat 13 段 E2E 几何平均 1.3228×；13 段总能耗 2064.56 → 1572.59 mJ（−23.83%）；√5 能耗 242.59 → 188.03 mJ（−22.49%）；30-SAIF 均值 1304.98 → 1305.52 mW（+0.04%）；网表面积 54.76 mm²，网表未改动。
- 图 10：CPU 门级 13 段总时延 1080.18 → 876.82 ms；E2E 几何平均 1.239809×；逐会话降幅 17.39%–21.05%；输出 token 含/去 EOS 为 92/79；CPU 候选 / GPU 基线 RTL 逐会话比值的几何平均为 1.814×（正文总时间比为 1.804×，两者口径不同）。
- 图 11：CPU 候选 TTFT p50 23.3019 ms；TPOT p50 6.4277 ms；ITL p95 7.9409 ms；输出吞吐（含 EOS）85.17 → 104.92 tok/s；去 EOS 90.10 tok/s（候选）。
- 图 12：CPU 候选门级 11 个 token、100.5416 ms；5 次墙钟中位 390.0413 s；比值 3,879.4（图内按报告口径写作 ≈3,880×）；CPU 候选 RTL 100.5262 ms；GPU 优化 RTL 144.024 ms / 231.939 s（summary.json 的 nano_13.sqrt5）。
- 图 13：CPU 候选 30-SAIF 分项 Internal 141.97 / Switching 53.39 / Leakage 0.422 / Total 195.93 mW；Internal 占 72.46%；手算 αCV²f 63.77 mW，较 Switching +19.44%；CPU 30-SAIF 均值 181.704 → 195.933 mW（+7.8%）；GPU 30-SAIF 1304.98 → 1305.52 mW（+0.04%）；30 窗口范围 CPU 候选 192–202 mW、GPU 基线 1304.839–1305.082 mW。

## 旧图注中的定量声明

当前报告图注的定量声明均成立，没有发现与数据不符的旧声明；需要注意的口径如下：

1. **图 6 的 57.09% / 69.06% / 0.48%** 是相对 A4 的 **P3 330 题总周期**变化（`ablation_p3_330[].slowdown_if_dropped_pct` 与 `p3_cycles`），不是 P3 正常用例几何平均的降幅；新图面板 (b) 的条长与标注已统一到这一口径。
2. **图 10 的 17–21%** 是逐会话时间降幅（1 − 候选/基线），对应加速比 1.21–1.27×；图 10 面板 (b) 的 GM 1.81× 是“CPU 候选 / GPU 基线 RTL”逐会话比值的几何平均，而报告正文的 1.80× 是总时间比，不应互换。
3. **图 11 的 1.32× GPU 端到端提升** 来自 exp18（GPU 优化 RTL），exp2 中没有 GPU 优化模式的 TTFT/TPOT/ITL 分布；因此图中 GPU 行是 RTL 基线，1.32× 保留在正文。
4. **图 12 的 3,880×** 是 390.041 s ÷ 0.100542 s = 3,879.4 的四舍五入；图内标 ≈3,880×。GPU 优化 RTL 行没有逐 token 时刻（只有 TTFT/TPOT 与总周期），因此该行只按 TTFT/Decode 分段，行标签注明“仅分段”，不推断逐 token 时刻。
5. **图 13 的分项舍入**：Internal + Switching + Leakage = 141.97 + 53.39 + 0.422 = 195.782 mW，而 30 窗口均值 Total 为 195.933 mW，相差 0.15 mW，原因是功耗日志只打印 3 位有效数字。图中总量按 195.93 绘制，灰段为总量与 Internal/Switching 之差（0.57 mW，包含 0.42 mW 漏电与舍入），视觉上不可见。

## 相对旧图的简化与结构调整

- **图 6**：旧图 4 面板中的 D（双平台 A+D 评分卡与 PrimeTime 3-Corner/PX 表）不再入图；该面板为清单/表格内容，报告正文/表格已有，且不承载本图图注的定量声明。旧图 A 的 P3 All(330) 条省略，新增 All 1000 条。旧图 B 改用 P3 330 题总周期（原图用 P3 正常用例几何平均）。旧图 C 的 TTFT/TPOT/√5/13 段与能耗以更大的独立面板 (c)(d) 重画。
- **图 10**：旧图 A 的 GPU RTL 绝对时延柱删除，以保留 CPU 每段 17–21% 的可读差异；GPU 对比改以逐会话比值保留在面板 (b)。旧图 B 的“vs CPU 基线 / vs GPU RTL”双条全部保留，并新增 GM 标注。
- **图 11**：旧图的 min/p50/p95/max 盒须统一为“柱 = p50、须 = p95”，避免原图“盒身 = p50–min”的视觉歧义；min/mean/max 不再绘制。吞吐旧图为 4 组竖柱，因标签互相挤压改为横向条形，数值更易读；图例移到图顶。
- **图 12**：在旧图 5 种模式基础上，按报告正文的 4 行表格加入 GPU 优化 RTL（仅分段）。面板 (b) 改为对数秒轴的点—线对比；CPU 候选门级与 RTL 的墙钟不同（390.04 s vs 14.42 s）均予保留。
- **图 13**：旧图的 Vectorless 对照与 30 窗口逐点柱状图不再绘制：前者与 30-SAIF 结论分开且图注聚焦 30-SAIF，后者改为范围注记。GPU 30-SAIF 无 internal/switching 分项，因此只比较总功耗；CPU 面板 (a) 新增 Internal/Switching/Leakage 构成与 αCV²f 手算柱的直接对照。

## 版式与可读性检查

- 全部图为 300 dpi、白底 PNG；按 `save()` 的 tight bbox 输出后实际宽度为 6.36–6.42 in（300 dpi 像素宽 1909–1927 px）。报告按 165 mm（6.496 in）放置时放大 1.012–1.021×，最小 8 pt 文字对应约 8.1–8.2 pt；基准 9 pt 对应约 9.1–9.2 pt。
- 字号统一：面板标题 9 pt，面板标签 9 pt，坐标轴标签 9 pt，刻度 8.5 pt，图例 8.2–9 pt，最小注释 8 pt；无图内总标题、图号、图注、来源、徽标或课程/考核用语。
- 图内每个面板均用 `read_image` 逐张检查；修正了图 6 面板 (a)/(b) 图例遮挡、面板 (d) 注释压柱，图 10 图例遮挡，图 11 吞吐数值标签重叠，图 12 图例压住 100.5 ms 标签，图 13 “+100.04%” 公式错误（应为 +0.04%）等问题。
- 图 6 的 (b) 不再使用图例（A/L 行名与颜色已足够区分）；图 6 (c)(d) 与图 10/11/13 的基线/优化配色与样式模块的 CPU/GPU 语义一致。
