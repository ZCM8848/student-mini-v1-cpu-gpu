# 图号映射：报告图号 ↔ 原生重绘 / 自绘图版文件

最终报告的 29 个图号（含 4(a)/(b)）与最终图版、正文页的对应关系如下。正文页码不含封面（1–72）；图 28 在封底图版（第 73 页）。

图 1–3、5–19、22–27 共 24 张由 `assets/figures-native/group-a..e/` 的脚本从项目 JSON 重绘，脚本、PNG、`manifest.json` 和校验记录都在各自分组目录中。图 4(a)(b) 为自绘 SVG；图 20、21、28 为自绘的 clean 图版。旧报告的可视化裁切 PNG 已从本目录移除，最终报告不再引用。

| 报告图号 | 正文页 | 最终图版文件 | 内容（alt） |
|---:|---:|---|---|
| 1 | 5 | `assets/figures-native/group-a/fig01.png` | (a) 同比例物理版图（CPU 与 GPU，1 mm 比例尺）；(b) 硅片面积账本（硬核宏 / 其余已放置 / 未放置与填充）；(c) 硬核宏面积构成（CPU 与 GPU 各 37 颗） |
| 2 | 8 | `assets/figures-native/group-a/fig02.png` | (a) 四象限总周期（RTL/Gate × 基线/候选，含 P1/P2/P3 分解）；(b) 门级相对 RTL 的周期差（P1/P2/P3/全量 1000）；(c) NanoChat 13 会话四象限总周期 |
| 3 | 15 | `assets/figures-native/group-a/fig03.png` | (a) p3_dot4 Wishbone 突发（18 周期）；(b) MINI-32 UART 反压（C1240–C1285）；(c) MINI-33 异步复位（C1995–C2040） |
| 4(a) | 18 | `assets/figures-report/fig4a_cpu_topology.svg` | CPU 优化后的微架构边界（按 p3_dot4 / soc_macro_v5 重绘） |
| 4(b) | 18 | `assets/figures-report/fig4b_p3_dataflow.svg` | P3 基线与优化路径（按 p3_dot4 / 固件路径重绘） |
| 5 | 20 | `assets/figures-native/group-b/fig05.png` | (a) A0–A4 五档消融（RTL，1000 题）：All-1000 几何平均与 P3 正常 250 题加速比（横向分组柱）；(b) P3 正常 250 题总周期：A0 / A2 / A3 / 朴素 A2×A3 / A4，附协同量标注 |
| 6 | 21 | `assets/figures-native/group-c/fig06.png` | (a) 1000 个算子的基线/优化总周期（P1、P2、P3 正常、P3 异常、全部 1000），y 轴标签同时给出样本数与各组几何平均加速比。；(b) P3 330 题的 9 个消融变体总周期（A0–A4 累积启用、L1–L4 去掉单项），标注 L1/L2 相对 A4 的增幅与 A4 相对 A3 的 +0.48%。；(c) GPU NanoChat 的 13 段平均、√5 端到端、TTFT 均值、TPOT 均值的基线/优化对比。；(d) GPU NanoChat 的 √5 与 13 段总能耗（同 30-SAIF 平均功耗下 −22.5%、−23.8%），并注记 30-SAIF 均值与 54.76 mm² 网表未改动。 |
| 7 | 22 | `assets/figures-native/group-b/fig07.png` | (a) CPU 门级（v5）P1/P2/P3/All-1000 几何平均加速比与 95% CI；(b) GPU 优化版 P1/P2/P3 全部/P3 正常 250 题/All-1000 几何平均加速比与 95% CI；(c) CPU 与 GPU 1000 题总硬件周期优化前后对比（M Cycles @100 MHz） |
| 8 | 24 | `assets/figures-native/group-b/fig08.png` | (a) CPU 门级 1000 题逐题加速比条带（按算子分组，全部点展示）；(b) GPU 优化版 1000 题逐题加速比条带（全部点展示）；(c) 经验累积分布：CPU/GPU 全部 1000 题（实线）与 P3 330 题（虚线） |
| 9 | 25 | `assets/figures-native/group-b/fig09.png` | (a) 四类用例 CPU 门级与 GPU 几何平均加速比及 95% CI；x 轴下方给出各类通过数；(b) 协议与复位资格矩阵：MINI-31/32/33 × CPU RTL / CPU Gate / GPU 的通过数 |
| 10 | 26 | `assets/figures-native/group-c/fig10.png` | (a) 13 段会话 CPU 门级端到端时延（TTFT Prefill + Decode 堆叠）的基线/候选对比，标注候选端到端时延与降幅。；(b) 逐会话端到端加速比：CPU 候选/CPU 基线（GM 1.2398×）与 CPU 候选/GPU 基线 RTL（GM 1.81×）。 |
| 11 | 27 | `assets/figures-native/group-c/fig11.png` | (a) TTFT 的 p50（柱）与 p95（须），CPU 基线门级、CPU 候选门级、GPU RTL 三模式。；(b) TPOT 的 p50 与 p95。；(c) ITL 的 p50 与 p95。；(d) Prefill p50、Decode p50、E2E 含 EOS、E2E 去 EOS 的吞吐率（tok/s）。 |
| 12 | 28 | `assets/figures-native/group-c/fig12.png` | (a) √5 会话 11 个 token 的芯片时间轴（Prefill + Decode + token 输出时刻），含 CPU 候选/基线的 RTL 与 Gate、GPU 基线 RTL 及 GPU 优化 RTL（后者仅按 TTFT/Decode 分段）。；(b) 各模式的芯片时间（ms）与 5 次中位仿真墙钟（s）在对数秒轴上的点—线对比，标注 CPU 候选门级的 ≈3,880× 差距。 |
| 13 | 34 | `assets/figures-native/group-c/fig13.png` | (a) CPU 候选 30-SAIF 平均功耗 Cell Internal / Switching / 漏电构成，以及 αCV²f 手算 63.77 mW 相对实测 Switching 的 +19.4% 对照。；(b) 同口径 30-SAIF 平均功耗：CPU 基线/候选 181.70/195.93 mW（+7.8%），GPU 基线/优化 1304.98/1305.52 mW（+0.04%），并标注 30 窗口范围。 |
| 14 | 35 | `assets/figures-native/group-d/fig14.png` | (a) 逻辑努力：35 级关键路径手算 vs OpenSTA 门延迟（parity 散点）；(b) Elmore：5 条实测线网的 4 种 RC 时延估计（dot plot）；(c) 功耗：αCV²f 手算 vs EDA 的 Switching/Internal/Leakage 拆分；(d) 时序裕量：CPU/GPU Setup/Hold 在 OpenSTA 与 PrimeTime 下的对比 |
| 15 | 47 | `assets/figures-native/group-d/fig15.png` | (a) P3 330 题周期构成（A0 vs A4，100% 水平堆叠）；(b) Case #670 的 64 个等周期切片执行 DNA（A0 在上、A4 在下） |
| 16 | 48 | `assets/figures-native/group-d/fig16.png` | (a) A0→A4：周期降幅归因与总线字节降幅；(b) 门级 OLS 80/20 留出 MAPE；(c) Roofline：实测总线算术强度 vs 有效吞吐（全宽） |
| 17 | 49 | `assets/figures-native/group-b/fig17.png` | (a) 2³ 全 8 个正交配置角：All-1000 几何平均（浅柱）与总周期加速比（深柱）；(b) Yates 主效应与交互效应（占 A0 总周期，负值 = 节省周期；F3/F2/F2×F3 附 P3 口径） |
| 18 | 50 | `assets/figures-native/group-d/fig18.png` | (a) 全芯片 Post-RCX SDF 延迟分布（IOPATH 与 RC 线网，0.60 ns 截断）；(b) p3_dot4 的 200 向量 SDF 反标门仿：输出稳定时间 |
| 19 | 53 | `assets/figures-native/group-d/fig19.png` | (a) 隐藏维度 d 扫描：端到端加速比与 dot16 边际收益；(b) 有效吞吐（MAC/拍）与 4 KiB D-Cache 溢出区 |
| 20 | 55 | `assets/figures-new/metal-stack-clean.png` | SKY130HD 互连堆叠与通孔栈（自绘 clean 图版） |
| 21 | 56 | `assets/figures-new/antenna-effect-clean.png` | 天线效应与天线二极管保护（自绘 clean 图版） |
| 22 | 58 | `assets/figures-native/group-a/fig22.png` | 单面板：核心 RTL 消融（A0–A4）与全芯片签核（signoff_v4、signoff_v5_1r1w）的候选演进、淘汰与晋升流程 |
| 23 | 61 | `assets/figures-native/group-e/fig23.png` | (a) P1/P2/P3 单次算子平均能耗（CPU 基线、CPU 候选 v5、GPU 签核，µJ，对数轴）；(b) NanoChat 13 段会话每输出 token 能量（含/去 EOS；CPU 基线/候选、GPU 基线/优化，mJ/tok）；(c) NanoChat √5 问答每输出 token 能量（含/去 EOS；同上） |
| 24 | 63 | `assets/figures-native/group-e/fig24.png` | (a) Top-1000 Setup/Hold 端点裕量直方图（Post-RCX SPEF）；(b) 100 MHz 签核 WNS：CPU 与 GPU（OpenSTA，均 MET）；(c) 最差 Setup 路径延迟构成：到达 12.27 ns、要求 12.58 ns、裕量 +0.312 ns |
| 25 | 64 | `assets/figures-native/group-e/fig25.png` | (a) 4 组 WNS 哑铃图：OpenSTA vs PrimeTime（CPU/GPU × Setup/Hold）；(b) 42 条匹配关键路径的 OpenSTA–PrimeTime Slack 散点；(c) CPU 门级形式等价：Formality 17,257 点、Conformal 16,327 点；(d) 其他商业复核与排除项：VCS、GPU 商业 LEC、Innovus/Tempus、SPEF 注解 |
| 26 | 65 | `assets/figures-native/group-e/fig26.png` | (a) CPU Die 宏布局原生示意图（5.20 × 4.60 mm，按 DEF 宏坐标绘制）；(b) Die 面积构成：SRAM/ROM 宏、有效标准单元、Filler、Tap/Decap、留白/布线；(c) 有效标准单元 0.991 mm² 的 ODB 分项，以及独立 Yosys 口径的 p3_dot4 面积 |
| 27 | 67 | `assets/figures-native/group-e/fig27.png` | (a) HCI 包络：TTFT p50（横线为最大 TTFT）与输出吞吐，附 100 ms、18 tok/s、7 tok/s 参考线；(b) 三种电池（CR2032 220 mAh、手表 300 mAh、穿戴 500 mAh）的 10 问/小时间歇可执行轮数 |
| 28 | 73 | `assets/figures-new/std-cell-routing-clean.png` | 标准单元行、本地互连与上层金属（自绘 clean 图版） |

## 说明

- **图 4** 不再使用文字密集的旧整图，改为同字号标签的两个矢量面板；图 20、21、28 的完整版与 clean 版都在 `assets/figures-new/`，报告使用 clean 版本。
- **图 2、9、14、16、26** 的旧图注中与逐题汇总或新实验不一致的计数/百分比/硬件条目，已在原生图注和正文中修正；图注中的“数据源/本图由代码从数据原生重绘”给出具体 JSON 与脚本目录。
- **图 4(a)(b)** 的 SVG 是唯一仍位于 `assets/figures-report/` 的图版；其余旧预构建位图已移除。
- `flow-figure-map.json` 保留旧路径作为替换键，供 `build-flow.mjs` 把正文中的旧引用替换为原生文件；它不表示最终报告仍引用旧图。
- 这些页码来自最终正文 PDF；如重新排版，应同时更新 `flow-page-map.json` 后重排本表。
