# P3 优化与双芯片签核

`student-mini-v1` CPU × GPU 异构 SoC 的验收技术报告。**先讲清楚 P3 为什么慢、原来哪里不足、我们改了什么、仿真得到什么；再扩展到物理签核、商业 EDA 复核与硅成本。** 共 12 个章节，全部由仓库实证数据驱动。

> **直接打开 `index.html`**：单文件、离线、无外部依赖（约 3.2 MB）。需要支持 WebGL2 的桌面或移动浏览器；WebGL2 不可用时自动降级为文字与 2D 图表。
>
> **版式**：除封面外采用**毛玻璃仪表盘**——图表卡片 2×2 或 3 栏铺满页面，3D 退到背景/留白窗口（最多约占一页的 1/4），不再由整片硅片占据视觉中心。第 04 章背景改为**微观 3D 天线结构**：长金属线、通孔、栅极、二极管与等离子体/电荷粒子，而不是整颗芯片。


---

## 叙事主线

1. **P3 为什么是瓶颈** — P3 是 NanoChat MoE 的 FFN 专家算子（W8A8 INT8，gate / up / SiLU / down）。基线把 Q5.11 换算、Q22 重量化与 SiLU 全放在 RV32IM 标量软件里，浮点/量化辅助函数占据大量周期。P3 占 1,000 题门级基线总周期的 **78.7%**。
2. **原来哪里不足** — A0 P3 热点：`student_mini_execute` 27.26%、`__mulsf3` 18.83%、Q5.11 换算 13.44%、Q22 重量化 8.59%、`__gtsf2` 7.36%；I-bus 取指字节数 17.6 MB。
3. **我们做了什么** — 软件 S1–S7（常量外提、Q5.11 移位特化、预计算 Q22/SiLU LUT、dot16 调度）、硬件 `p3_dot4`（16-MAC Wishbone MMIO，13,892 gates / 79,516 µm²）、`m2sPipe` 气泡旁路、恢复 12 颗原生 1R1W SRAM + 25 ROM + DMA 故障保护，并重做物理签核。
4. **仿真表明** — 4,000/4,000 四象限通过；1,000 题门级几何平均 **1.8515×**，P3 **5.558×** / 总周期 **6.94×**；Nano E2E **1.2398×**、MoE-FFN **7.4195×**、sqrt5 **100.54 ms**；0 失配。
5. **后面再拓出去** — 天线/时序/功耗/等价验证、91 次提交与 37 张图、GPU 纯软件优化（`G_A4_p3_sw_opt`）、商业 PrimeTime/Formality/Conformal/VCS 独立复核、200 mm 晶圆良率与每单位硅成本、引脚兼容与边缘电池续航。

---

## 章节

- **00 概览** — 总标题与 4 项核心指标：1.8515×、4,000+4,000、100 MHz、GPU 基线门级回放 178,531,625（RTL 175.12M）+ 优后门级 124,457,401（RTL 121.05M）周期 0 失配。
- **01 诊断 P3 DIAGNOSIS** — P3 占 1,000 题周期环形图、A0 热点条形图、A0→A4 指令 DNA 分组柱状图；三维 CPU 热条。
- **02 方案 P3 SOLUTION** — CPU/GPU 真实版图；2³ 全因子柱状图、A0→A4 P3 周期柱状图、p3_dot4 面积 ROI 环形图。
- **03 结果 SIMULATION RESULTS** — 1.85×/5.56× 核心数字；门级加速比柱状图、总周期分组柱状图、Nano E2E 柱状图；真实端口 trace 回放与 18 拍 Wishbone 波形。
- **04 天线 ANTENNA CLOSURE** — CPU 438→0 / GPU 1,271→0；背景为**微观 3D 天线**（长金属线→通孔→栅极、二极管、等离子体与移动电荷）；图表：收敛曲线、分层线长环形图、规模对照条形图。
- **05 时序 TIMING MARGIN** — Setup/Hold WNS、Top-1000 slack 直方图、86 级关键路径、6 个 PVT 角 Fmax 柱状图、路径构成环形图。
- **06 功耗 POWER & THERMAL** — 30-SAIF 窗口、三维热/IR/EM 场、模块功耗环形图、√5 能耗柱状图、Vectorless vs SAIF 分组柱状图。
- **07 验证 EQUIVALENCE** — 验证体量（CPU 4,000 + GPU 基线 2,000 + GPU 优后 2,000 = 8,000 次算子校验；背景 3D 矩阵为 100×60 = 6,000 点阵视觉示意）、RTL↔Gate 分布、指令 DNA、每算子加速比直方图；GPU 基线门级回放 178,531,625（RTL 175.12M）+ 优后 124,457,401（RTL 121.05M）周期 0 失配。
- **08 提交 REPOSITORY** — 91 次有效提交的三维时间树（main 75 / review 5 / vortex 10 / backup 1）；图表：逐日方柱、分支构成环形图、最大提交 churn 条形图；三维树只在右下留白窗口出现。
- **09 证据 EVIDENCE** — KLayout CPU 全芯片、核心走廊、GPU GDS 叠层、MET2 局部走线与最终指标表。
- **10 商验 COMMERCIAL AUDIT** — PrimeTime vs OpenSTA、42 条同路径散点、Formality/Conformal 等价点柱状图、`fig35` 图版与审计边界。
- **11 成本 COST & DEPLOYMENT** — 200 mm DPW、Murphy 良率随 D0 曲线、tok/s per CostUnit、电池续航分组柱状图；321/321 引脚兼容与 0.0% die 面积增量。

---

## 操作

| 操作 | 效果 |
|---|---|
| 滚轮 / 方向键 / 右侧轨道 | 章节推进（00–11） |
| 在空白处拖拽 | 旋转 3D 模型；双击复位 |
| `T` 或右上角按钮 | 暗黑 ↔ 明亮（自动记忆） |
| `空格`（第 03 章） | 暂停 / 播放端口 trace |
| 拖动进度条 / `0.5×–4×` | 回放定位与速率 |
| 结构 / 金属层 / 密度 | CPU/GPU 3D 版图模式 |
| 热 T / IR DROP / EM | 功耗场纹理切换 |
| 悬停提交节点 | 查看 commit、日期与改动行数 |
| 点击证据大图 | 查看图版与出处 |
| `GUIDE` | 快捷键速查 |

---

## 数据来源

- 根 `README.md` 的「核心验收指标总览」；
- `deliverables/p3-optimize/README.md` 与 [`cpu_evidence/CPU_FINAL_REPORT.md`](../deliverables/p3-optimize/cpu_evidence/CPU_FINAL_REPORT.md)；
- `deliverables/gpu-signoff/SIGNOFF_REPORT.md` 与 `deliverables/gpu-p3-optimize/OPTIMIZATION_REPORT.md`；
- `deliverables/commercial-crossval/COMMERCIAL_DELTA_REPORT.md`；
- `visualizations/report_tables.md` 与 `visualizations/experiments/exp1`–`exp19`；
- `visualizations/figures/fig35_commercial_crossval.png`、`fig36_hand_models_vs_eda.png`、`fig37_gpu_p3_sw_opt_and_ablation.png`。

### P3 叙事相关口径

- P3 热点百分比来自 **exp3 CPU profiling 的 A0 P3**（HLS 允许的独立函数周期剖面）；78.7% 是 330 道 P3 题占 1,000 题门级基线总周期（44,655,332）的比例，不是 P3 内部函数占比。
- A0→A4 的 2³ 全因子是 **core harness 消融**（A0 基线 RTL+标量；A4 m2sPipe+dot16+软件 S1–S7），与最终 signoff 的 `baseline/gate → signoff_v5` 不是同一对照组；两套数字在页面上分别标明。
- 最终 signoff P3 门级总周期 35,130,459 → 5,064,757（6.94×），P3 geomean 5.558×；全集 gate geomean 1.8515× / 总周期比 3.2024×。
- 1,000 题四象限 4,000/4,000 PASS；GPU 未改硬件基线（`signoff_v3 + inc4`）RTL 1,000/1,000（算子周期和 175,122,348 拍）、门级 1,000/1,000（含复位门级回放 178,531,625 拍）；GPU P3 纯软件优化（`G_A4_p3_sw_opt`）复用于同一签核网表，取得 1,000 题 **1.2358×**（`p3_ok` **2.3900×**，RTL 算子和 121,050,601 拍 / 门级回放 124,457,401 拍 0 失配）、90/90 协议恢复、13 会话 Nano E2E **1.3228×**、`sqrt5` **144.02 ms / 188.03 mJ**（30-SAIF **1305.52 mW**）；CPU Nano 门级 E2E geomean 1.2398×、总比 1.2319×、MoE-FFN 7.4195×；sqrt5 门级 100.54 ms。
- I-bus 字节数 17,608,184 → 1,083,488（−93.85%）来自 CPU_FINAL_REPORT 的 A0/A4 profile。

### 商业 EDA 复核

| 检查 | 工具与范围 | 结果 |
|---|---|---|
| CPU STA | PrimeTime S-2021.06-SP3，`signoff_v5_1r1w` | Setup **+0.385294 ns** / Hold **+0.278770 ns**，TNS 0 |
| GPU STA | PrimeTime，未修改基线 | Setup **−0.101818 ns** / Hold **−0.176690 ns**，TNS −0.12 / −0.26 |
| CPU LEC | Formality S-2021.06-SP3 | **17,257** 功能点等价；50 个 ROM VDD/GND PG 伪影，0 功能失败 |
| CPU LEC | Conformal LEC 20.20 | **16,327 / 16,327** 可达点 Equivalent |
| CPU VCS | baseline RTL `sqrt5` | 11/11 token 一致；11,080,339 cycles / 7,156,935 instructions |
| GPU VCS SDF | 426,928 cells / 395 MB SDF | SDF 反标成功，约 200 周期连通性状态 |
| 审计排除 | Innovus / Tempus | 缺 `genus` 且 DRC 含未消歧 PG/LEF 伪影 |

VCS 跑的是 **baseline RTL**，不是优化版 v5；GPU **硬件**是未修改基线（不改 RTL 重签核），而纯软件 P3 优化方案 `G_A4_p3_sw_opt` 单独汇报在同一 `signoff_v3 + inc4` 网表上的 1.2358× / 2.3900× 实测加速比。PrimeTime 的 GPU 负裕量如实保留。

### 成本与部署模型

- 200 mm 晶圆、3 mm 边缘排除、0.08 mm 划片道、D0 = 0.2/cm²（exp12）；
- gross DPW：CPU 1,127 / GPU 483；Murphy yield：95.35% / 89.72%；good DPW：1,074.6 / 433.3；
- 性能/硅成本：CPU base 85.17 → v5 104.92 tok/s/CostUnit；GPU 23.45；v5 为 GPU 的 4.47×；
- 引脚兼容：321/321 匹配，最大坐标偏差 0.002 µm，0 层错配，die 面积增量 0.0%；`p3_dot4` 占 die 0.33%、有效逻辑 8.02%；
- 边缘续航来自 exp15：CPU v5 TTFT p50 23.30 ms，GPU 46.03 ms；CR2032 / 300 mAh / 500 mAh 的估算查询次数已画成图表；
- 以上是公开实验口径下的工程估算，不是商业报价或量产签核。

### 真实 / 示意边界

- **真实**：die 尺寸、宏单元与引脚位置、每层线长、热/IR/EM 网格、端口记录、exp7 波形、slack 数值、关键路径延迟、30 SAIF 窗口、提交图、商业复核数值、晶圆模型与电池模型数值。
- **示意/抽样**：金属层走线按真实层线长比例抽样；天线违例落点按真实版图密度采样；slack 点云按密度采样、数值为真实 Top-1000；关键路径空间形状示意、延迟为实测；trace 按事件序列压缩时间；提交树高度为 log(增删行数)；硅片图做学术插图调色，`fig35`/`fig36`/`fig37` 保留原图配色；总验证 8,000 次算子校验（CPU 4,000 + GPU 基线 2,000 + GPU 优后 2,000），第 07 章三维背景点阵仍按 100×60 = 6,000 点作示意分布。
- CPU 30-SAIF 195.93 mW（98.34% 覆盖）；GPU 基线 1304.98 mW（100%）/ 纯软优后 1305.52 mW（100%）；CPU 无向量功耗 6 位有效数字为 188.9164 mW（README/图表 4 位记 188.92 mW，exp4 及 OpenROAD 3 位简表记 189.0 mW），本演示在 Vectorless 对照使用 exp4 的 189.0，并保留 30-SAIF 主口径。
- CPU 结构 LVS 已完成 DEF↔post-route Verilog 逐实例/单元比对 67,302/67,302 PASS（`structural_lvs_audit.log`，GPU 426,928/426,928；非晶体管级 Netgen/Calibre LVS）；GPU √5 基线 185.89 ms 是 RTL E2E（门级 checked cycles 18,434,861），优后门级为 144.02 ms，两者不混用。

---

## 目录

```text
demo/
├── index.html                  # 最终单文件演示（约 3.2 MB）
├── README.md
├── assets/                     # 4 张硅片图 + fig35/fig36/fig37
├── src/
│   ├── body.html
│   ├── style.css               # 学术蓝图、大字号、暗/亮、响应式
│   ├── data.js                 # 数据包解码与事实表
│   ├── engine.js               # WebGL2 迷你引擎
│   ├── scenes.js               # 12 个章节的 3D 场景（P3 热条、版图、trace、点阵、提交树、晶圆、成本芯片）
│   ├── charts.js               # 柱状、环形、分组、直方、散点、折线
│   └── app.js                  # 滚动、主题、交互
└── build/
    ├── pack_data.py            # 只读抽取 exp1–exp18、trace、DEF、git、problem、commercial、cost、models_gpu
    ├── prep_assets.py          # 只读读取图片
    ├── build.py
    └── data/                   # 构建数据包（含 problem.json / cost.json / commercial.json / models_gpu.json）
```

> 仅在 `demo/` 内写入；未执行 git commit / push，仓库其他路径保持只读。

---

## 复现构建

```bash
python3 -B demo/build/pack_data.py
python3 -B demo/build/prep_assets.py
python3 -B demo/build/build.py
```

依赖：Python 3 + numpy + Pillow；`git` 命令只读读取提交历史；重建不需要联网。

---

## 技术备注

- 3D：单 WebGL2 上下文；学术工程网格背景 + 实例化宏单元/芯片 + 加色导线与点云 + 1/4 分辨率 Bloom + ACES 色调映射；背景不使用星空主视觉。第 04 章使用独立的微观天线场景（长金属线/通孔/栅极/二极管/等离子体/移动电荷），与全芯片/晶圆背景区分。
- 排版：正文 15.5 px，图表统一放大字号；除封面外使用**毛玻璃仪表盘**（半透明、backdrop blur、圆角玻璃卡片）铺满页面，3D 只作为背景和透窗。每个章节优先保证可读性。
- 图表：全部由 `exp1`–`exp19`、`problem.json`、`commercial.json`、`cost.json`、`models_gpu.json` 实时计算，支持 bar / donut / grouped / histogram / scatter / line。
- 兼容：WebGL2 不可用时保留文字与 2D 图表；`prefers-reduced-motion`；移动端相机拉远与卡片布局。
