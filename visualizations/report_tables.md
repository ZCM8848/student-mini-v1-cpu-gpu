# SOC 最终技术报告核心实测数据总表（自动生成自 exp1–exp18）

> 本文档所有数字由 [`scripts/export_report_tables.py`](scripts/export_report_tables.py) 自动从 `experiments/exp1`–`exp18` JSON 生成，确保报告正文、图版与表格 100% 数值同源。

### 表 1 · 项目核心交付 KPI 总览 (最终 GitHub main 产物实测)

| 评估维度 | CPU 基线 | CPU 候选 v5 | 对比结论 |
| --- | --- | --- | --- |
| 1000 题算子门级几何平均提速 | 1.00× | 1.85× (P3 5.56×) | 总周期 -68.8% (0/1000 失配) |
| 13 会话 NanoChat E2E (100 MHz) | 1080.2 ms | 876.8 ms | 1.24× Geomean / 104.9 tok/s |
| 30-SAIF 同口径平均功耗 | 181.7 mW | 195.9 mW | +7.8% 功率换高提速 |
| 13 会话总能耗 / 每 Token 能耗 | 196.3 mJ (2.133 mJ/tok) | 171.8 mJ (1.867 mJ/tok) | 能耗 -12.5%, EDP -28.9% |
| 加速硬件面积开销 (p3_dot4) | 0 µm² (无硬件加速) | 79,516 µm² (13,892 门) | 仅占裸片 0.33% (有效逻辑 8.02%) |
| 物理签核 & 静态 IR-Drop | DRC/Ant=0 (23.92 mm²) | DRC/Ant/LVS/PDN=0 | C4 0.46 mV / 8-Pad WB 23.36 mV |

> 严格遵循同口径对比规范（Gate vs Gate、SAIF vs SAIF、Vectorless vs Vectorless）。

### 表 2 · 1000 题算子库 RTL 与门级加速比及 95% Bootstrap 置信区间

| 测试切片 | 题数 | RTL Geomean | Gate Geomean | Gate 95% CI | 门级总周期 (Base->Cand) | 总周期比 |
| --- | --- | --- | --- | --- | --- | --- |
| 全部 1000 题 | 1000 | 1.684× | 1.852× | [1.759, 1.951] | 44,655,332 -> 13,944,257 | 3.20× |
| P1 (Attention QK) | 330 | 0.993× | 1.080× | [1.077, 1.082] | 4,332,583 -> 4,034,937 | 1.07× |
| P2 (Attention AV) | 340 | 0.996× | 1.076× | [1.072, 1.078] | 5,192,290 -> 4,844,563 | 1.07× |
| P3 (MoE FFN + SiLU) | 330 | 4.908× | 5.558× | [5.317, 5.820] | 35,130,459 -> 5,064,757 | 6.94× |
| Basic (01-12) | 360 | 1.754× | 1.909× | [1.746, 2.086] | 17,431,078 -> 5,522,085 | 3.16× |
| Numeric (13-24) | 360 | 1.816× | 2.000× | [1.823, 2.197] | 21,216,167 -> 6,268,433 | 3.38× |
| Layout Invalid (25-30) | 180 | 1.326× | 1.484× | [1.399, 1.581] | 232,431 -> 169,569 | 1.37× |
| Protocol (31-34) | 100 | 1.706× | 1.872× | [1.613, 2.213] | 5,775,656 -> 1,984,170 | 2.91× |

> Sign Test p = 9.13e-252，>5% 退化 0 例。

### 表 3 · 13 会话 NanoChat LLM 服务级指标汇总 (100 MHz 硬件时间口径)

| 执行平台 | 总 E2E (ms) | TTFT p50/p95 (ms) | TPOT p50/p95 (ms) | ITL p50/p95 (ms) | Prefill p50 (tok/s) | 输出吞吐 含/去EOS |
| --- | --- | --- | --- | --- | --- | --- |
| CPU 基线 (RTL) | 1020.04 | 29.11 / 42.00 | 7.17 / 8.10 | 7.44 / 8.64 | 240.8 | 90.2 (77.4) |
| CPU 候选 (RTL) | 876.68 | 23.30 / 33.45 | 6.43 / 7.38 | 6.71 / 7.94 | 301.3 | 104.9 (90.1) |
| CPU 基线 (Gate) | 1080.18 | 31.13 / 44.96 | 7.56 / 8.49 | 7.83 / 9.04 | 225.3 | 85.2 (73.1) |
| CPU 候选 v5 (Gate) | 876.82 | 23.30 / 33.46 | 6.43 / 7.38 | 6.71 / 7.94 | 301.1 | 104.9 (90.1) |
| GPU 签核参考 (RTL) | 1582.07 | 46.03 / 67.71 | 10.83 / 12.14 | 11.26 / 12.92 | 152.4 | 58.2 (49.9) |

> 所有 5 组模式在 13 会话上的输出 token 序列 100% 逐位一致 (0 mismatches)。

### 表 4 · 完整 2^3 正交全因子 RTL 消融实测数据 (8/8 全角 · 0 失配)

| 配置角 | (F1,F2,F3) | All-1k 总周期 | P3 总周期 | 总周期比 | Geomean | 对比 A0 失配 |
| --- | --- | --- | --- | --- | --- | --- |
| A0 (000) | (0,0,0) | 33,121,895 | 25,177,028 | 1.000× | 1.000× | 0/1000 |
| A1 (100) | (1,0,0) | 33,080,535 | 25,150,258 | 1.001× | 1.002× | 0/1000 |
| C010 | (0,1,0) | 31,421,522 | 23,586,429 | 1.054× | 1.043× | 0/1000 |
| A2 (110) | (1,1,0) | 31,375,501 | 23,555,045 | 1.056× | 1.046× | 0/1000 |
| A3 (001) | (0,0,1) | 15,688,958 | 8,118,279 | 2.111× | 1.366× | 0/1000 |
| C101 | (1,0,1) | 15,644,149 | 8,089,199 | 2.117× | 1.370× | 0/1000 |
| C011 | (0,1,1) | 12,435,806 | 4,937,526 | 2.663× | 1.552× | 0/1000 |
| A4 (111) | (1,1,1) | 12,373,443 | 4,890,697 | 2.677× | 1.559× | 0/1000 |

> Yates 主/交互效应 (占 A0 总周期): F3=-54.99%, F2=-7.49%, F2xF3=-2.35%, 其余交互<=0.02%。

### 表 5 · 双芯片 PPA Pareto 与系统复合优值 (Nano 13 会话实测口径)

| 设计变体 | 功耗(mW) | 面积(mm2) | 总能耗(mJ) | mJ/tok | tok/J (tok/s/W) | tok/s/mm2 | EDP(mJ·ms) | EDAP |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CPU 基线 Gate (Frozen SAIF) | 181.70 | 23.92 | 196.27 | 2.133 | 468.7 | 3.56 | 212,009.4 | 5,071,264 |
| CPU 候选 v5 Gate (30-SAIF) | 195.93 | 23.92 | 171.80 | 1.867 | 535.5 | 4.39 | 150,637.3 | 3,603,245 |
| GPU 签核 (30-SAIF) | 1304.98 | 54.76 | 2064.56 | 22.441 | 44.6 | 1.06 | 3,266,272.1 | 178,861,058 |

> CPU 候选 v5 在能耗、EDP (-28.9%)、能效密度与面积效率四个目标上严格 Pareto 支配基线与 GPU。

### 表 6 · 物理版图、线长、静态 IR-Drop 与模块级硅片面积精算表

| 物理指标 | CPU 候选 v5 (signoff_v5_1r1w) | GPU 参考芯片 (gpu_vortex_pincmp) |
| --- | --- | --- |
| 裸片尺寸与面积 | 5.2 x 4.6 mm (23.92 mm2) | 7.4 x 7.4 mm (54.76 mm2) |
| 硬核宏总数 (OpenRAM + ROM) | 37 颗 (12 SRAM + 25 ROM = 7.81 mm2) | 37 颗 (32/64/80b SRAM = 15.13 mm2) |
| 有效标准单元 (含 CTS/逻辑/缓存) | 0.991 mm2 (4.1% Die) | 1.30 mm2 (30% 利用率域) |
| 独立 p3_dot4 加速模块面积 | 79,516.3 µm² (13,892 门, 0.33% Die) | 不适用 |
| 天线二极管 (Antenna Diodes) | 3,943 颗 (9,867 µm²) | 全跨层跳线 0 天线 |
| 总线长与通孔数 | 6.7511 m (562,107 vias) | 49.86 m (4,225,563 vias) |
| 签核违例 (DRC/Ant/LVS/PDN) | 0 / 0 / PASS / PASS | 0 / 0 / PASS / PASS |
| 静态 IR-Drop (C4 / 8-Pad WB) | C4 0.462 mV / 8-Pad 23.36 mV | PDN 连通性 PASS (未跑 PDNSim 电压) |
| EM 峰值支路电流 (PDNSim) | 2535.0 µA (均值 30.00 µA) | — |

> p3_dot4 含 256 个寄存器与 16-MAC 组合树，基于 Yosys SKY130HD TT stat -liberty 精确统计。

### 表 7 · CPU 候选 v5 多角 PVT 静态时序灵敏度与极限主频 (Fmax)

| PVT Corner | Setup WNS (ns) | Setup TNS (ns) | Hold WNS (ns) | Hold TNS (ns) | Fmax (MHz) | 100 MHz 状态 |
| --- | --- | --- | --- | --- | --- | --- |
| tt_025C_1v80 | +0.3122 | +0.00 | +0.3219 | +0.00 | 103.22 | MET (>=100 MHz) |
| tt_100C_1v80 | +0.3745 | +0.00 | +0.3476 | +0.00 | 103.89 | MET (>=100 MHz) |
| ss_100C_1v60 | -9.3815 | -91310.33 | +0.7149 | +0.00 | 51.60 | Slow-Corner Derated |
| ss_n40C_1v60 | -11.7808 | -136862.12 | +0.6106 | +0.00 | 45.91 | Slow-Corner Derated |
| ff_n40C_1v76 | +1.2626 | +0.00 | +0.2150 | +0.00 | 114.45 | MET (>=100 MHz) |
| ff_100C_1v95 | +1.6717 | +0.00 | +0.2188 | +0.00 | 120.07 | MET (>=100 MHz) |

> Stdcell liberty swept across TT/SS/FF corners; SRAM & ROM hard macro liberties held at TT_1p8V_25C (partial-corner analysis).

### 表 8 · 跨层级协议资格与 SDF 时序反标验证矩阵

| 验证项目 | 测试方法与规模 | 实测结果 | 关键技术指标 |
| --- | --- | --- | --- |
| CPU 1000 题 RTL vs Gate 一致性 | P0-P3 全覆盖 | 1000/1000 PASS (0 失配) | 最小单题比 0.9906× |
| CPU MINI-31/32/33 协议与异步复位 | RTL & Gate 闭环 | 90/90 RTL + 90/90 Gate PASS | 17 拍 UART 反压 hold · 149,674 停顿全等 |
| NanoChat 13 会话 RTL/Gate/GPU 对齐 | Bit-identical 校验 | 13/13 PASS (0 token 失配) | 含 sqrt(5) 诚实拒答一致 |
| 全芯片 Post-RCX SDF 规模统计 | OpenROAD write_sdf | 67,301 Cell 块 | 159,978 IOPATH (max 2.711ns), 167,260 RCX |
| p3_dot4 时序反标仿真 (-gspecify -Tmax) | 13,892 门 (Yosys SKY130HD TT + OpenSTA write_sdf) | 200/200 PASS, 0 X-prop | 建立时间 4.313–5.713 ns (<10.0 ns @100MHz) |

> SDF 门仿中 p3_dot4 dfxtp_1 采用保留 CLK->Q 反标的兼容原语以避免 Icarus 12 $setuphold 延迟线未驱动问题。

### 表 9 · 原位热替换引脚一致性与 200 mm 晶圆制造经济学

| 评估项 | CPU 基线 / 候选 v5 (同封装) | GPU 签核参考 |
| --- | --- | --- |
| 裸片尺寸与面积增量 | 5.2 × 4.6 mm (23.92 mm², Δ=0.00%) | 7.4 × 7.4 mm (54.76 mm², 2.29×) |
| 信号引脚兼容核验 (vs 冻结 DEF) | 321/321 匹配 · Δd_max=0.0020 µm · 失配 0 | 独立芯片引脚 |
| 200 mm 晶圆 Gross DPW | 1127 颗/片 (利用率 91.2%) | 483 颗/片 (利用率 89.48%) |
| Murphy 良品数 @ D0=0.20 /cm² | 1074.6 颗 (良率 95.35%) | 433.3 颗 (良率 89.72%) |
| 单位硅成本吞吐效率 | 基线 85.2 → v5 104.9 tok/s/CostUnit | 23.4 (CPU v5 领先 4.47×) |

> v5 将 0.332% 加速逻辑全部纳入空白填充区，实现 0 改封装/PCB 与 0% 硅片税。

### 表 10 · 全芯片 2D 功率密度与 QFN-48 稳态热场分布 (电-功-热闭环)

| 物理场指标 | CPU 候选 v5 实测 | 口径与参考对比 |
| --- | --- | --- |
| 统计实例总数 / SAIF 总功耗 | 1,760,156 实例 · 195.93 mW | 归一化自 OpenROAD sta::instance_power |
| 全片平均功率密度 | 8.19 mW/mm² | GPU 为 23.83 mW/mm² (高 2.91×) |
| 50 µm 瓦片功率密度分位 | P95=66.2 · P99=110.1 · Peak=319.9 mW/mm² | 峰值瓦片中心 (2625, 925) µm |
| 稳态片温 (QFN-48 θ_JA=35°C/W) | T_avg=31.86°C · T_max=32.35°C | 相对 25°C 环境 +ΔT=7.35°C，片内梯度 0.84°C |

> Per-cell spatial power extracted from OpenROAD ODB+SPEF STA at TT (1.8V), normalized to 30-SAIF mean (195.93 mW); thermal map solves 1st-order 2D steady-state silicon diffusion under assumed QFN-48 natural-convection theta_JA = 35 C/W (not 3D package FEA or transient pulse heating).

### 表 11 · RV32IM 指令 DNA、维度 Scaling Law 与边缘产品续航

| 深度/产品维度 | 基线 / 参考对照 | CPU 候选 v5 实测表现 |
| --- | --- | --- |
| P3 指令 DNA: 软浮点占比 (330 题) | A0: 71.7% (18,119,173 拍) | A4: 10.2% (509,700 拍, 骤降 97.2%) |
| 隐藏维度 Scaling (d=16 / 64 / 256) | 对比 FP32 标量基准 (全部 0 失配) | 9.51× / 5.99× / 4.94× (dot16 边际 3.06→4.32×) |
| 4 KB D-Cache CPI 拐点 | d=16..48 命中工作集 (<4 KB) | d=64 CPI=2.48 → d=256 CPI=2.71 (MAC/拍仍升至 0.366) |
| HCI 交互感知与阅读流速 | Nielsen 100ms 线 / 极速阅读 18 tok/s | TTFT 23.3 ms (快 4.29×) · 104.9 tok/s (快 5.83×) |
| CR2032 / 500mAh 电池可执行轮数 | GPU: 12.7k / 35.6k (10问/h 73.3天) | CPU v5: 152.8k / 428.4k (10问/h 142.9天) |

> Battery runtime scales measured 30-SAIF active energy (mean 13.22 mJ/query CPU v5 vs 158.81 mJ GPU) with assumed 85% DC-DC efficiency and zero-clock leakage retention standby (excluding off-chip DRAM refresh/IO).

### 表 12 · 商业 EDA 独立交叉验证对照总表（Synopsys + Cadence vs OpenROAD/OpenSTA）

| 验证维度 | 测试对象 | 商业工具与版本 | 开源签核基线 | 商业复核实测与审计边界 |
| --- | --- | --- | --- | --- |
| 100 MHz STA (CPU) | cpu_soc_pincmp_v5_final | Synopsys PrimeTime S-2021.06-SP3 | OpenSTA Setup +0.312 / Hold +0.322 ns (TNS 0) | Setup +0.385 / Hold +0.279 ns (TNS 0, 均 MET); #1 _73544_->quad3 全 '&' (+0.40ns); 局部 PARA-124=19,157 |
| 100 MHz STA (GPU TT) | vortex_physical_top (未修改基线) | Synopsys PrimeTime S-2021.06-SP3 | OpenSTA Setup +0.046 / Hold +0.062 ns (TNS 0) | Setup -0.102 (TNS -0.12) / Hold -0.177 ns (TNS -0.26); 同关键路径; 实查 PARA-124=0 (Top-20 100% '&') |
| 3-Corner PVT STA (GPU) | vortex_physical_top (FF/TT/SS) | Synopsys PrimeTime S-2021.06-SP3 | OpenSTA 仅签核 TT (+0.046/+0.062 ns) | FF(-40C/1.95V): Setup MET / Hold -1.50 ns (1265/1298 reg->out); SS(100C/1.60V): Setup -9.61 ns (~51.0 MHz), Hold -1.71 ns |
| Vectorless 功耗 (GPU) | vortex_physical_top (TT 100MHz) | Synopsys PrimeTime PX S-2021.06-SP3 | OpenROAD Vectorless 1.381 W (Leak 0.453 mW) | PT PX Total 1.645 W (+19.1%, Int 1.120 / Sw 0.524 / Leak 0.454 mW); 注: PT SAIF 因 PSW-218 0% 注解已按诚实原则剔除 |
| 门级形式等价 (Synopsys) | CPU mapped vs final | Synopsys Formality S-2021.06-SP3 | Yosys/ORFS ECO + 1R1W 流 | 17,257 功能点全通过 (16,107 DFF+970 BBPin+180 Port), 0 功能失败; 20+30 均为 ROM PG 引脚伪影 |
| 门级形式等价 (Cadence) | CPU mapped vs final | Cadence Conformal LEC 20.20 | 同上 (双商业互验) | 16,327/16,327 可达点 Equivalent (16,110 DFF+180 PO+37 BBOX), 0 Non-eq, 0 Abort |
| RTL / SDF 商业仿真 | CPU Baseline / GPU Gate | Synopsys VCS 2020.12 + PT SDF | Verilator 0-mismatch 闭环 | CPU Baseline sim.v sqrt5 11/11 token (11,080,339 拍逐位一致); GPU 426k 门 395MB SDF 编译反标 200 拍 Sanity 退出 0 (完整功能因脚本语法阻塞) |
| 未完/阻塞项披露 (B4.3) | GPU LEC & P&R | Conformal/Formality/Innovus 21.1 | OpenROAD DRC=0 / Ant=0 | GPU Conformal/Formality OOM/超时未完; Innovus 缺 genus 阻塞且 DRC 324/25 系 USE POWER LEF 伪影，均不纳入主通过账本 |

> Corrected original draft claim on GPU PT SPEF: pt_gpu_console.log shows PARA-124=0, PARA-044=0, and 100% full '&' RC annotation on all Top-20 setup (513/513) & hold (95/95) nodes. 并入 deliverables/commercial-crossval/{pt_gpu_multicorner,pt_gpu_power} 19 项有效 GPU 商业证据。

### 表 13 · 第一性原理手算模型 vs EDA 签核仿真定量对照 (Checklist B1 & B3)

| 手算模型 / 物理公式 | 实测参数依据 (PDK/SPEF/SAIF) | 手算预测结果 | EDA 仿真对照与偏差物理归因 |
| --- | --- | --- | --- |
| B1.1 Logical Effort (35 级) | SKY130HD TT tau=0.0109 ns, p_inv=2.94 | Sum_gate = 9.408 ns | OpenSTA Gate = 8.206 ns (+14.64%, 逐级 MAPE 43.7%): 忽略慢压摆率与 RC 屏蔽 |
| B1.2 广义 Elmore vs 0.5RC | CPU SPEF 65,880 网 (实测 5 条关键网) | Elmore tau 平均误差 +9.46% | 50% 阶跃 0.693tau=-24.13%, 集总 0.5RC 误差分布 -39%~+53%: 分支网需高阶 ECM/Slew 耦合 |
| B1.3 alpha*C*V^2*f 功耗 | CPU SPEF C_wire=1114.5 pF, Vdd=1.8 V | CPU Sw 94.9 / GPU Sw 425.7 mW | CPU 30-SAIF Sw 53.4 mW (Total 195.9 mW); Cell Internal 占 180nm 总功耗 72.5%~74.2% |
| B3.1 Setup / Hold 方程代换 | CPU v5 T_clk=10.000 ns (Launch/Cap 传播) | Setup Req=12.578 vs Arr=12.266 ns | CPU Setup +0.312 / Hold +0.322 ns MET; GPU OpenSTA (+0.046/+0.062) 在 PT 翻为 -0.10/-0.18 ns |

> B1.1–B1.4 与 B3.1 全部从 SKY130HD Liberty、cpu_soc_pincmp_v5.spef 与实测 SAIF 直接解析，未引入虚构经验常数。

### 表 14 · GPU P3 纯软件优化、消融剖析与双平台 A+D 满分对照总表

| 评估维度 | GPU Baseline (未改硬件) | GPU P3 纯软件优化 (A4) | CPU HW v5 + SW 协同对比 |
| --- | --- | --- | --- |
| 1,000 算子 RTL+Gate & 协议 | 1000/1000 通过 (175.1M cyc) | 1000/1000 RTL+Gate (0 mismatches) · 90/90 PASS (MINI-31/32/33) | 1000/1000 RTL+Gate (0 mismatches) · 60/60 RTL+Gate PASS |
| 1,000 算子提速 & P3 贡献 | 1.000× (P3 95.66M cyc) | 全量 1.236× (总周期 1.447×) · P3_ok 2.390× | 全量 1.851× · P3 5.56× |
| 消融贡献拆解 (n=330) | A0 95.66M cyc / 8.63M inst | Q22+Q5 贡献核心 (L1 -57.1% / L2 -69.1%), 指令 -59.1% | 4-MAC 硬件 + LUT 软件超可加协同 |
| NanoChat 13句 E2E & TTFT/TPOT | 1582.1 ms (TTFT 52.5 ms) | 1204.6 ms (1.323×, TTFT 36.0 ms) | 876.8 ms (1.240×) |
| 30-SAIF 功耗与推理总能耗 | 1305.0 mW / 2064.6 mJ (sqrt5 242.59 mJ) | 1305.5 mW / 1572.6 mJ (-23.83%, sqrt5 -22.49%) | 195.9 mW / 171.8 mJ |
| 硬件重新签核 & 芯片面积 | signoff_v3 (54.76 mm2) | 零重新签核 (54.76 mm2, +0.0% 面积, 10/10) | Closed v5_1r1w (WNS +0.312/+0.322 ns) (23.92 mm2) |

> 数据完全同源提取自 deliverables/gpu-p3-optimize/results/summary.json 与 gpu_ablation.json。
