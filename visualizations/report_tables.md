# SOC 最终技术报告核心实测数据总表（自动生成自 exp1–exp19）

> 本文档所有数字由 [`scripts/export_report_tables.py`](scripts/export_report_tables.py) 自动从 `experiments/exp1`–`exp19` JSON 生成，确保报告正文、图版与表格 100% 数值同源。

### 表 1 · 项目核心交付 KPI 总览 (最终 GitHub main 产物实测)

| 评估维度 | CPU 基线 | CPU 候选 v5 | 对比结论 |
| --- | --- | --- | --- |
| 1000 题算子门级几何平均提速 | 1.00× | 1.85× (P3 5.56×) | 总周期 -68.8% (0/1000 失配) |
| 13 会话 NanoChat E2E (100 MHz) | 1080.2 ms | 876.8 ms | 1.24× Geomean / 104.9 tok/s |
| 30-SAIF 同口径平均功耗 | 181.7 mW | 195.9 mW | +7.8% 功率换高提速 |
| 13 会话总能耗 / 每 Token 能耗 | 196.3 mJ (2.133 mJ/tok) | 171.8 mJ (1.867 mJ/tok) | 能耗 -12.5%, EDP -28.9% |
| 加速硬件面积开销 (p3_dot4) | 0 µm² (无硬件加速) | 79,516 µm² (13,892 门) | 仅占裸片 0.33% (有效逻辑 8.02%) |
| 物理签核 & 静态 IR-Drop | DRC/Ant=0 (23.92 mm²) | DRC/Ant=0, 结构LVS/PDN PASS | C4 0.46 mV / 8-Pad WB 23.36 mV |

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

> Sign Test p = 9.13e-252，>5% 退化 0 例（注：Gate 25 例微慢 <=+0.95%，RTL 574 例微慢 <=+3.46%，均远低于 5% 门限）。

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
| 签核违例 (DRC/Ant/LVS/PDN) | 0 / 0 / 结构PASS / PASS | 0 / 0 / 结构PASS / PASS |
| 静态 IR-Drop (C4 / 8-Pad WB) | C4 0.462 mV / 8-Pad 23.36 mV | PDN 连通性 PASS (未跑 PDNSim 电压) |
| EM 峰值支路电流 (PDNSim) | 2535.0 µA (均值 30.00 µA) | — |

> p3_dot4 含 256 个寄存器与 16-MAC 组合树，基于 Yosys SKY130HD TT stat -liberty 精确统计。结构 LVS 为 DEF<->post-route Verilog 实例/单元名逐一比对（CPU 67,302/67,302 见 deliverables/p3-optimize/cpu_evidence/results/candidate/physical/structural_lvs_audit.log；GPU 426,928/426,928），非晶体管级 Netgen/Calibre LVS。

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
| B1.3 alpha*C*V^2*f 功耗 | CPU C_wire=1114.5 pF, alpha_data=0.02157; GPU alpha_data=0.00207, Vdd=1.8 V | CPU Sw 63.8 / GPU Sw 430.2 mW | CPU 30-SAIF Sw 53.4 mW (Total 195.9 mW); Cell Internal 占 180nm 总功耗 72.5%~74.2% |
| B3.1 Setup / Hold 方程代换 | CPU v5 T_clk=10.000 ns (Launch/Cap 传播) | Setup Req=12.578 vs Arr=12.266 ns | CPU Setup +0.312 / Hold +0.322 ns MET; GPU OpenSTA (+0.046/+0.062) 在 PT 翻为 -0.10/-0.18 ns |

> B1.1–B1.3 与 B3.1 全部直接解析自 SKY130HD Liberty、deliverables/p3-optimize/synth/pincmp/build_v5_1r1w/sta_signoff.rpt、cpu_soc_pincmp_v5.spef、deliverables/p3-optimize/cpu_evidence/results/candidate/power/gatesim_v5.json、deliverables/gpu-p3-optimize/work/power_saifs/ord_0000.saif.gz 与 exp17_hand_model_vs_sim.json，未引入虚构经验常数。

### 表 13a · B1.1 关键路径 35 级 Logical Effort vs OpenSTA 逐级明细表

| 级 | 实例名 | 单元 | C_in/C_L (pF) | g | h | p | 手算 LE (ns) | STA 门 (ns) | STA 线 (ns) | 误差 (%) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | _73544_ | dfxtp_4 | 0.00155 / 0.01400 | 1.50 | 9.01 | 7.35 | 0.2272 | 0.353 | 0.000 | -35.65 |
| 2 | place26878 | buf_12 | 0.00919 / 0.13100 | 1.35 | 14.26 | 5.29 | 0.2671 | 0.162 | 0.053 | +64.89 |
| 3 | rebuffer28489 | buf_8 | 0.00701 / 0.02000 | 1.35 | 2.85 | 5.29 | 0.0995 | 0.137 | 0.001 | -27.35 |
| 4 | place26877 | buf_16 | 0.01364 / 0.13800 | 1.35 | 10.12 | 5.29 | 0.2063 | 0.161 | 0.047 | +28.12 |
| 5 | place26864 | buf_16 | 0.01364 / 0.12500 | 1.35 | 9.16 | 5.29 | 0.1923 | 0.192 | 0.038 | +0.14 |
| 6 | place26858 | buf_16 | 0.01364 / 0.04300 | 1.35 | 3.15 | 5.29 | 0.1039 | 0.147 | 0.005 | -29.31 |
| 7 | place26857 | buf_4 | 0.00240 / 0.02300 | 1.35 | 9.58 | 5.29 | 0.1984 | 0.141 | 0.001 | +40.72 |
| 8 | _39374_ | mux4_2 | 0.00545 / 0.00600 | 3.20 | 1.10 | 17.64 | 0.2303 | 0.507 | 0.000 | -54.58 |
| 9 | _39377_ | mux4_2 | 0.00179 / 0.01900 | 3.20 | 10.62 | 17.64 | 0.5619 | 0.535 | 0.002 | +5.03 |
| 10 | _39390_ | mux4_2 | 0.00179 / 0.08900 | 3.20 | 49.75 | 17.64 | 1.9248 | 0.713 | 0.028 | +169.96 |
| 11 | place23075 | buf_12 | 0.00919 / 0.04400 | 1.35 | 4.79 | 5.29 | 0.1280 | 0.246 | 0.008 | -47.98 |
| 12 | _39440_ | mux4_2 | 0.00179 / 0.03400 | 3.20 | 19.01 | 17.64 | 0.8539 | 0.571 | 0.006 | +49.55 |
| 13 | place22882 | buf_12 | 0.00919 / 0.04300 | 1.35 | 4.68 | 5.29 | 0.1264 | 0.193 | 0.009 | -34.53 |
| 14 | _39538_ | mux2_4 | 0.00227 / 0.02500 | 2.20 | 11.02 | 11.76 | 0.3918 | 0.313 | 0.002 | +25.18 |
| 15 | _39539_ | xnor2_4 | 0.01593 / 0.00700 | 3.00 | 0.44 | 11.76 | 0.1423 | 0.146 | 0.000 | -2.52 |
| 16 | _39540_ | nand4_1 | 0.00231 / 0.02000 | 2.00 | 8.65 | 11.76 | 0.3163 | 0.242 | 0.002 | +30.70 |
| 17 | _39541_ | nor4_4 | 0.00836 / 0.00800 | 3.00 | 0.96 | 11.76 | 0.1592 | 0.314 | 0.000 | -49.30 |
| 18 | place22150 | buf_4 | 0.00240 / 0.01700 | 1.35 | 7.08 | 5.29 | 0.1617 | 0.183 | 0.001 | -11.65 |
| 19 | _40723_ | nand3_4 | 0.00878 / 0.08400 | 1.67 | 9.57 | 8.82 | 0.2700 | 0.223 | 0.037 | +21.06 |
| 20 | place22060 | buf_12 | 0.00919 / 0.05700 | 1.35 | 6.20 | 5.29 | 0.1488 | 0.250 | 0.016 | -40.50 |
| 21 | _40949_ | clkinvlp_4 | 0.00869 / 0.02200 | 1.05 | 2.53 | 3.23 | 0.0641 | 0.112 | 0.002 | -42.73 |
| 22 | rebuffer28526 | buf_4 | 0.00240 / 0.00600 | 1.35 | 2.50 | 5.29 | 0.0943 | 0.117 | 0.000 | -19.38 |
| 23 | _41852_ | nand3_1 | 0.00235 / 0.02100 | 1.67 | 8.92 | 8.82 | 0.2581 | 0.195 | 0.003 | +32.35 |
| 24 | place21975 | buf_4 | 0.00240 / 0.01500 | 1.35 | 6.25 | 5.29 | 0.1494 | 0.250 | 0.001 | -40.23 |
| 25 | place21974 | buf_4 | 0.00240 / 0.00700 | 1.35 | 2.92 | 5.29 | 0.1004 | 0.131 | 0.000 | -23.32 |
| 26 | _41853_ | inv_2 | 0.00446 / 0.01200 | 1.00 | 2.69 | 2.94 | 0.0613 | 0.063 | 0.000 | -2.72 |
| 27 | place21935 | buf_12 | 0.00919 / 0.27100 | 1.35 | 29.50 | 5.29 | 0.4911 | 0.181 | 0.246 | +171.30 |
| 28 | _41854_ | nand3_1 | 0.00235 / 0.01000 | 1.67 | 4.25 | 8.82 | 0.1732 | 0.215 | 0.000 | -19.46 |
| 29 | place21865 | buf_12 | 0.00919 / 0.17700 | 1.35 | 19.27 | 5.29 | 0.3407 | 0.239 | 0.064 | +42.55 |
| 30 | _43333_ | o21ai_4 | 0.00914 / 0.03000 | 2.00 | 3.28 | 8.82 | 0.1674 | 0.291 | 0.002 | -42.47 |
| 31 | wire625 | buf_12 | 0.00919 / 0.00400 | 1.35 | 0.44 | 5.29 | 0.0640 | 0.141 | 0.000 | -54.62 |
| 32 | wire624 | clkbuf_2 | 0.00218 / 0.01000 | 1.30 | 4.59 | 5.29 | 0.1225 | 0.114 | 0.000 | +7.45 |
| 33 | wire17608 | buf_12 | 0.00919 / 0.21500 | 1.35 | 23.40 | 5.29 | 0.4015 | 0.132 | 0.226 | +204.15 |
| 34 | wire17607 | clkbuf_1 | 0.00210 / 0.00300 | 1.30 | 1.43 | 5.29 | 0.0778 | 0.143 | 0.000 | -45.58 |
| 35 | wire27517 | clkbuf_1 | 0.00210 / 0.01100 | 1.30 | 5.24 | 5.29 | 0.1318 | 0.153 | 0.000 | -13.87 |
| 合计 | 35 级 | — | — | — | — | — | 9.4077 | 8.206 | 0.800 | +14.64 |

> 路径为 _73544_/CLK -> data_mem_quad3/wmask0[0]；逐级门+线和为 9.006 ns（STA arrival 12.266 - launch 3.258 = 9.008 ns，差 0.002 ns 系 3 位小数增量舍入），逐级 MAPE 43.74%；来源 sta_signoff.rpt 与 exp17_hand_model_vs_sim.json。

### 表 13b · B1.2 关键网广义 Elmore 延迟 vs 0.693tau vs 集总 0.5RC 对照表

| 关键网 (驱动 -> 负载) | 节点/R段 | R_tot (Ω) | C_tot (pF) | OpenSTA (ns) | Elmore tau (ns) | 0.693tau (ns) | 0.5RC (ns) | tau / 0.693tau / 0.5RC 误差 (%) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| place21935/X -> _41854_/C | 48/47 | 1889.96 | 0.26951 | 0.246 | 0.26933 | 0.18668 | 0.25468 | +9.48 / -24.11 / +3.53 |
| wire17608/X -> wire17607/A | 5/4 | 1276.91 | 0.21533 | 0.226 | 0.24486 | 0.16973 | 0.13748 | +8.35 / -24.90 / -39.17 |
| place21865/X -> _43333_/A1 | 18/17 | 1104.76 | 0.17781 | 0.064 | 0.07369 | 0.05108 | 0.09822 | +15.14 / -20.19 / +53.47 |
| place26878/X -> rebuffer28489/A | 28/27 | 855.63 | 0.12934 | 0.053 | 0.05652 | 0.03918 | 0.05534 | +6.64 / -26.08 / +4.42 |
| place22060/X -> _40949_/A | 10/9 | 485.71 | 0.05778 | 0.016 | 0.01723 | 0.01194 | 0.01403 | +7.69 / -25.38 / -12.31 |
| 5 网均值误差 | — | — | — | — | — | — | — | +9.46 / -24.13 / +1.99 |

> 直接从 cpu_soc_pincmp_v5.spef (65,880 网) 解析分布式 RC 树（tau_D = Sum R_ik C_k）；数据同源 exp17_hand_model_vs_sim.json。

### 表 14 · GPU P3 纯软件优化、消融剖析与双平台 A+D 满分对照总表

| 评估维度 | GPU Baseline (未改硬件) | GPU P3 纯软件优化 (A4) | CPU HW v5 + SW 协同对比 |
| --- | --- | --- | --- |
| 1,000 算子 RTL+Gate & 协议 | 1000/1000 通过 (175.1M cyc) | 1000/1000 RTL+Gate (0 mismatches) · 90/90 PASS (MINI-31/32/33) | 1000/1000 RTL+Gate (0 mismatches) · 90/90 RTL + 90/90 Gate PASS |
| 1,000 算子提速 & P3 贡献 | 1.000× (P3 95.66M cyc) | 全量 1.236× (总周期 1.447×) · P3_ok 2.390× | 全量 1.851× · P3 5.56× |
| 消融贡献拆解 (n=330) | A0 95.66M cyc / 8.63M inst | Q22+Q5 贡献核心 (L1 -57.1% / L2 -69.1%), 指令 -59.1% | 16-MAC (dot16) 硬件 + LUT 软件超可加协同 |
| NanoChat 13句 E2E & TTFT/TPOT | 1582.1 ms (TTFT 52.5 ms) | 1204.6 ms (1.323×, TTFT 36.0 ms) | 876.8 ms (1.240×) |
| 30-SAIF 功耗与推理总能耗 | 1305.0 mW / 2064.6 mJ (sqrt5 242.59 mJ) | 1305.5 mW / 1572.6 mJ (-23.83%, sqrt5 -22.49%) | 195.9 mW / 171.8 mJ |
| 硬件重新签核 & 芯片面积 | signoff_v3 (54.76 mm2) | 零重新签核 (54.76 mm2, +0.0% 面积, 10/10) | Closed v5_1r1w (WNS +0.312/+0.322 ns) (23.92 mm2) |

> 数据完全同源提取自 deliverables/gpu-p3-optimize/results/summary.json 与 gpu_ablation.json。

### 表 15 · B2.1/B2.2 预测模型 vs 实测结果诚实对照表

| 建模项 / 优化对象 | 预测来源与时间标签 | 预测值 | 实测值 | 偏差与物理/统计解释 |
| --- | --- | --- | --- | --- |
| CPU P3 contract_scale + q5.11 移位替代 | analysis.md 设计期静态估计（无独立改前 Git 时间戳） | 省 ~4,320 + ~1,980 ≈ 6,300 cyc/次 | 48,745 -> 13,188 cyc (降 35,557 cyc, -73.0%) | 静态估计低估了 libgcc __udivdi3 软除法、调用 prologue 与寄存器溢出放大效应 |
| CPU P3 紧耦合点积硬件演进 | analysis.md 早期 4-MAC 记录 -> 终版 dot16 | 早期 dot4 预计缓解剩余 MAC | dot4 13,188->12,193 (-7.6%); 终版 dot16 将 A3->A4 推至 5.536× (p3_ok 250 题; 全 330 题 p3_all 5.483×) | 扩展至 16-MAC 并叠加转置打包与 m2sPipe 旁路后，边际增益由 7.6% 跃升至 1.722× (p3_ok 口径) |
| CPU P3 软硬朴素乘积 vs Amdahl 协同 | 事后解析模型（exp3 p3_ok 250 题同口径: S_A2 × S_A3） | 1.070× × 3.215× = 3.440× | A4 实测 5.536× (p3_ok 250 题; p3_all 330 题 5.483×) | 超可加 +60.9%: A3 先消除 71.7% 软浮点瓶颈，使 MAC 占比暴露，dot16 方可兑现 |
| CPU 门级周期双变量 OLS 模型 | 事后 80/20 留出回归（exp3） | T = b0 + b1*Inst + b2*BusBytes | 留出 MAPE: P1 1.96% / P2 3.11% / P3 1.88% | R2 均 >= 0.9992，残差主因 D-Cache 局部缺失与流水线气泡 |
| CPU 35 级关键路径 Logical Effort | 事后第一性原理手算（exp17） | Sum_gate = 9.408 ns | OpenSTA Gate = 8.206 ns | 偏差 +14.64%（未计 0.800 ns RCX 线延迟，且固定 tau 忽略慢压摆率） |
| CPU 5 条关键网 Elmore tau_D | 事后分布式 RC 树手算（exp17） | Elmore 一阶矩 tau_D | vs STA 5 网均值误差 +9.46% | 0.693tau 均值 -24.13%，集总 0.5RC 分布 -39.2%~+53.5% |
| CPU/GPU alpha*C*V^2*f 外网翻转功耗 | 事后第一性原理手算（exp17 + 实测 SAIF） | CPU 63.77 / GPU 430.23 mW | CPU SAIF 53.39 / GPU OR 356.65 / PT 524.0 mW | 纯 Sw 误差 CPU +19.44%、GPU +20.63%/-17.90%；不涵 Cell Internal (~73%) |

> 诚实披露：仓库未保留独立修改前预测 Git 时间戳；表内严格区分 deliverables/p3-optimize/analysis/analysis.md 静态估计与事后解析/手算模型，且已统一区分 p3_ok (250 题 5.536×) 与 p3_all (330 题 5.483×) 统计口径。

### 表 15b · B2.3 落选方案与多方案设计取舍总表（速度 / 面积 / 功耗 / 时序实测对照）

| 方案与状态 | 速度实测/上界 | 面积代价/规模 | 功耗与能耗 | 时序与取舍依据 | 数据出处 |
| --- | --- | --- | --- | --- | --- |
| [CPU] A0_baseline (BASELINE) | 1000 ops 44.66M Gate cyc (1.000×); Nano 13 E2E 1080.2 ms | 23.92 mm² die (8.915M µm² logic+macro, 38% util, 37 macros) | Vectorless 163.00 mW; SAIF 181.70 mW (P3 184.03 mW) | Setup +0.065 / Hold +0.325 ns; 基线对照态 | exp1/exp2/exp4, results/baseline/ |
| [CPU] A3_sw_only (HOLD_SW_ONLY (落选对照)) | Core P3 3.215× (All 1.366×); 1 题慢 +5.41% 超 5% 线 | +0 µm² 硬件 (+0% 面积); 仅软件 ROM 段扩展 | 未重综合物理版图 (估算 ≈ 基线 163–182 mW) | 淘汰为独立终版：单靠软件 1 题超 5% 回退门限，且未释放硬件 dot16 协同 | exp3, candidates.json (A3) |
| [CPU] A2_hw_solo_dot16 (REJECTED_SOLO_HW (落选方案)) | Core P3 1.070× (All 1.046×); 10 题慢 >5% (最差 +30.3%) | +79,516.3 µm² (+13,892 门 standalone dot16) | 预布局 dot16 +1.301 mW @100MHz | 淘汰：软件仍卡在 71.7% 软浮点，导致短向量被 MMIO 读写开销拖慢 | exp3, candidates.json (A2), exp19 dot16 |
| [CPU] Phase1_dot4_4mac (SUPERSEDED_EARLY (早期 4-MAC 落选)) | 独立 64 向量 P3 48,745->12,193 cyc (4.00×); SoC sqrt5 101.37 ms | 12,251 µm² 逻辑 (1,063 单元; 含填充 4,982 单元) | 局部布线后 0.575 mW (+CPU P3 ≈ 184.6 mW) | post-route +0.26 ns MET；升级为 16-MAC dot16 + m2sPipe 以放大硬件增益 | evidence/phys/power.json, evidence/SUMMARY.md |
| [CPU] signoff_v4_1rw (ARCHIVED_SUPERSEDED (v4 物理归档淘汰)) | dot16+m2sPipe+SW (RTL 13/13 Nano WAIT=0/3 PASS; 同架构) | 6.884M µm² (61,662 单元, 29% util, +dot16) | Vectorless 152.32 mW (无 1R1W SRAM 宏功耗且无 DMA bridge) | Setup +0.303 / Hold +0.238 ns, DRC=0, ANT=0；因 1RW 端口冲突与缺 traffic 计数被 v5 替代 | deliverables/p3-optimize/cpu_evidence/results/candidate/power/v4_vectorless_run.log, synth/pincmp/SIGNOFF_REPORT.md |
| [CPU] signoff_v5_1r1w (PROMOTED (终版采纳)) | 1000 ops Gate 1.8515× (P3 5.5578×); Nano 1.2398× (876.8 ms) | 23.92 mm² die (9.019M µm², 38% util, dot16 占 0.332% die / +79,516 µm²) | Vectorless 188.92 mW (3位 189.0); 30-SAIF 195.93 mW (sqrt5 19.70 mJ) | Setup +0.3122 / Hold +0.3219 ns, DRC/ANT=0, 结构 LVS 67,302/67,302, EDP -28.9%, Rubric 10/10 | results/summary.json, sta_signoff.rpt, v5_saif30_run.log |
| [GPU] G_A0_baseline (BASELINE (未改硬件签核基准)) | 1000 ops RTL 175.12M 拍 / Gate 回放 178,531,625 拍; Nano 1582.07 ms | 54.76 mm² die (16.287M µm², 30% util, 426,928 cells, 37 SRAM) | Vectorless 1,381.48 mW (PT 1,645 mW); 30-SAIF 1304.98 mW (Nano 2064.56 mJ) | OpenSTA Setup +0.0459 / Hold +0.0623 ns (PT TT -0.102/-0.177 ns), DRC/ANT=0 | deliverables/gpu-signoff/SIGNOFF_REPORT.md |
| [GPU] G_A1_q22 (ABLATION (部分优化)) | P3 330 题 69,558,350 拍 (p3_ok 1.3866×) | +0 µm² (54.76 mm², 硬件未改) | 复用 signoff_v3+inc4 (~1,305 mW) | 零重签核风险，但未包含 Q5.11 与 dot16 展开，收益未达最大化 | deliverables/gpu-p3-optimize/results/optimized/ablation/gpu_ablation.json |
| [GPU] G_A2_q22_q5 (ABLATION (Q22+Q5 临界方案)) | P3 330 题 41,071,606 拍 (p3_ok 2.4020×) | +0 µm² (54.76 mm², 硬件未改) | 复用 signoff_v3+inc4 (~1,305 mW) | 未包含显式循环展开指令，定案版本加入 S4 unroll 以对齐指令流 | deliverables/gpu-p3-optimize/results/optimized/ablation/gpu_ablation.json |
| [GPU] G_HW_dot16_rejected (REJECTED_TRADEOFF (GPU 硬件加速落选方案)) | 即便强加 16-MAC MMIO，G_A3 后剩余 P3 仅 41.27M 拍（且受 WRITEBACK=0 DCache 写分配阻塞）；Rubric 算子/Nano 已均超满分门槛 | 至少 +79,516.3 µm² (+13,892 门，不含 VX_cache 改动及 MMIO 译码布线膨胀) | 至少 +1.301 mW standalone 增量 + 重布线时钟树波动 | 放弃：原版 GPU 100MHz OpenSTA 仅余 +45.9 ps Setup (PT 已 -102 ps)，改 VX_cache 触发 54.76mm² 全芯片重签核且不增加任何 Rubric 分数 | candidates.json (G_HW_dot16_rejected), OPTIMIZATION_REPORT.md §1, exp19 dot16 |
| [GPU] G_A4_p3_sw_opt (PROMOTED (终版采纳)) | 1000 ops 1.2358× (p3_ok 2.3900×); Nano E2E 1.3228× (1204.57 ms) | +0 µm² (0.00% 面积膨胀, 零 GPU 重签核, 复用 54.76 mm² 网表) | 30-SAIF 1305.52 mW (sqrt5 188.03 mJ, -22.49%; Nano 1572.59 mJ, -23.83%) | 保持原 OpenSTA +0.0459/+0.0623 ns & DRC/ANT=0；1000/1000 RTL+Gate, 90/90 协议, Rubric 10/10 | deliverables/gpu-p3-optimize/results/summary.json, OPTIMIZATION_REPORT.md |

> 完整覆盖 CPU 6 档演进（含 A2 独开硬件/A3 纯软件/早期 4-MAC dot4/归档 signoff_v4 实测 152.32 mW/终版 signoff_v5_1r1w）与 GPU 5 档演进（含落选 G_HW_dot16_rejected 实测 standalone 16-MAC 面积 79,516 µm² 与功耗 1.301 mW 下界，完整论证为何不改 54.76 mm² 硬件）。

### 表 16 · B3.2 统一测试条件表（五要素：电压 / 温度 / 工艺角 / 时钟 / 翻转率）

| 测试项目 / 工具 | 电压 (Vdd) | 温度 (°C) | 工艺角 (Corner) | 时钟 (Freq/T) | 翻转率 alpha 与来源 |
| --- | --- | --- | --- | --- | --- |
| CPU v5 OpenSTA 签核 (TT) | 1.80 V | 25 °C | sky130_fd_sc_hd__tt_025C_1v80 | 100 MHz (10.0 ns) | STA 静态最差路径分析（非 SAIF，0 false_path） |
| CPU v5 PrimeTime 交叉复核 | 1.80 V | 25 °C | sky130_fd_sc_hd__tt_025C_1v80 | 100 MHz (10.0 ns) | STA 同约束同网表（S-2021.06-SP3, PARA-124 详见表 12） |
| CPU v5 6-Corner PVT 敏感度 | 1.60–1.95 V | -40~100 °C | tt/ff/ss_n40/ss_100 (宏库 TT) | 100 MHz 基准扫频 | 静态路径评估（ss_100C_1v60 标准单元慢角 51.62 MHz） |
| CPU v5 OpenROAD Vectorless | 1.80 V | 25 °C | sky130_fd_sc_hd__tt_025C_1v80 | 100 MHz (10.0 ns) | 默认 0.1 tog/cyc (alpha_pair=0.05, duty=0.5, Power.cc:912-913 BFS), 188.92 mW |
| CPU v5 OpenROAD 30-SAIF | 1.80 V | 25 °C | sky130_fd_sc_hd__tt_025C_1v80 | 100 MHz (10.0 ns) | 30 窗全网 0.10632 tog/cyc (alpha_data=0.02157, 覆盖 98.34%, gatesim_v5.json) |
| CPU v5 PDNSim 静态 IR/EM | 1.80 V | 25 °C | tt_025C_1v80 (30-SAIF 实例功耗) | 100 MHz (稳态电流) | 归一化至 30-SAIF 平均功耗（C4 0.462 mV / 8-Pad 23.36 mV） |
| CPU p3_dot4 Icarus SDF 后仿 | 1.80 V | 25 °C | tt_025C_1v80 Post-RCX -Tmax | 100 MHz (10.0 ns) | 200 随机+边界向量（-gspecify, 200/200 PASS, 4.31–5.71 ns） |
| GPU OpenSTA 签核 (TT) | 1.80 V | 25 °C | sky130_fd_sc_hd__tt_025C_1v80 | 100 MHz (10.0 ns) | STA 静态路径（WNS +0.0459 / +0.0623 ns, 未修改基线） |
| GPU PrimeTime 3-Corner PVT | 1.95 / 1.80 / 1.60 V | -40 / 25 / 100 °C | ff_n40C_1v95 / tt_025C_1v80 / ss_100C_1v60 | 100 MHz (10.0 ns) | STA 交叉复核（TT -0.102/-0.177 ns, PARA-124=0） |
| GPU OpenROAD Vectorless | 1.80 V | 25 °C | sky130_fd_sc_hd__tt_025C_1v80 | 100 MHz (10.0 ns) | 默认 0.1 tog/cyc (alpha_pair=0.05, duty=0.5, 1,381.48 mW) |
| GPU PrimeTime PX Vectorless | 1.80 V | 25 °C | sky130_fd_sc_hd__tt_025C_1v80 | 100 MHz (base_clock) | register toggle_rate=0.1, static_probability=0.5 (1,645 mW) |
| GPU OpenROAD 30-SAIF (基线/优后) | 1.80 V | 25 °C | sky130_fd_sc_hd__tt_025C_1v80 | 100 MHz (10.0 ns) | ord_0000 1,552,112 引脚: 时钟 2.0 / 数据 0.00415 tog/cyc (alpha_pair=0.00207, 100% 覆盖) |

> 严格遵循五要素同口径规范：门级功耗与能耗对比仅在同一仿真口径（30-SAIF vs 30-SAIF 或 Vectorless vs Vectorless）下展开。

### 表 17 · B4.3 参考文献、源码归属与未完/阻塞项清单

| 类别 | 条目 / 文献 / 项目 | 来源 / 版本 / 路径 | 用途与边界说明 |
| --- | --- | --- | --- |
| 参考文献 | Logical Effort | Sutherland, Sproull & Harris, Morgan Kaufmann (1999) | B1.1 关键路径 35 级延迟手算与驱动尺寸比率基准 |
| 参考文献 | Elmore 延迟模型 | W. C. Elmore, J. Appl. Phys. 19(1):55–63 (1948) | B1.2 SPEF 分布式 RC 树一阶矩 tau_D = Sum R_ik C_k 与 0.693tau 对照 |
| 参考文献 | Murphy 晶圆良率模型 | B. T. Murphy, Proc. IEEE 52(12):1537–1545 (1964) | exp12 200 mm 晶圆缺陷密度 D0 敏感度与 Good DPW 计算 |
| 参考文献 | HCI 响应时间阈值 | J. Nielsen, Usability Engineering (1993) | exp15 100 ms 即时交互阈值与 18 tok/s 人类阅读速度对照 |
| 参考文献 | MLPerf Inference v4.1 | Reddi et al., MLCommons Benchmark Suite (2024) | exp2 NanoChat TTFT / TPOT / ITL / 含去 EOS 吞吐指标口径 |
| PDK/工具 | SkyWater SKY130HD PDK | sky130_fd_sc_hd (c6d73a35, tt_025C_1v80 等) | 全部综合、布局布线、STA、功耗与商业复核标准单元库 |
| 开源架构 | VexRiscv (RV32IM) | SpinalHDL VexRiscv_Full_4k + m2sPipe + p3_dot4 | CPU 核架构；仅在 deliverables/ 下扩展硬件加速与总线保护 |
| 开源架构 | Vortex GPGPU (b8c5a243) | vortex_physical_top (1c/2w/4t, RV32IMAF, L2=0) | GPU 硬件全程保持 2,062/2,062 寄存器未改；gpu-p3-optimize 为纯软件优化 |
| 开源 EDA | OpenROAD / ORFS / Yosys | OpenROAD 26Q3-2130 / ORFS aabf2a39 / Yosys 0.69+117 | 主要物理设计、OpenRCX、OpenSTA 3.1.0、PDNSim 与 30-SAIF 功耗平台 |
| 开源 EDA | OpenRAM 硬核存储宏 | deliverables/gpu-signoff/openram/staged/ | 12 颗 CPU SRAM + 37 颗 GPU SRAM 物理硬核生成（双平台共用） |
| 源码边界 | 只读课程基线原件 | source/student-mini-v1-cpu-gpu/ (全程只读) | 黄金向量、评分器 verify_release.py、原始 RTL 与基线物理参考 |
| 源码边界 | 新增与优化交付产物 | deliverables/{p3-optimize,gpu-signoff,gpu-p3-optimize,commercial-crossval}/, visualizations/, demo/, reproduce_all.sh | 本项目自主编写的软件内核、RTL 扩展、物理签核脚本、评测、交叉复核与复现入口 |
| 未完/阻塞 | 晶体管级 LVS (Netgen/Calibre) | deliverables/.../structural_lvs_audit.log | 已完成结构 LVS (DEF<->Verilog 67,302/67,302 与 426,928/426,928 PASS)；晶体管级 GDS 提取未运行 |
| 未完/阻塞 | 无兼容原语全芯片 SDF 后仿 | exp9 / VCS 200-cyc sanity | 已完成 p3_dot4 (200 向量 0 违例) 与 GPU 426k 门 200 拍连通性测试；完整全芯片 SDF 因 Icarus/VCS 内存与原语限制未扩展 |
| 未完/阻塞 | PT PX SAIF / GPU LEC / Innovus | deliverables/commercial-crossval/ | PT SAIF 因 PSW-218 0% 注解剔除；GPU Conformal/Formality OOM 或超时；Innovus 缺 genus 且含 USE POWER LEF 伪影 |
| 未完/阻塞 | 单一合并报告与 5 分钟答辩材料 | 按本次执行范围刻意排除 | 单一合并版 PDF/MD 总报告与 5 分钟讲稿/PPT/视频不在本轮产物修改范围内 |

> 完整引用与资产边界如实披露，确保可复现工程包（reproduce_all.sh）仅依赖明确声明的开源/课程工具链。

### 表 18 · C.1/C.4 数值格式与舍入受控消融及工艺迁移外推预测

| 维度 / 实验组 | 口径 / 工艺节点 | 样本量 / 缩放假设 | 结果 / 预测值 | 结论与诚实边界 |
| --- | --- | --- | --- | --- |
| C.1 BF16 舍入模式验证 | BF16-RNE (黄金参考实现) | P3_OK 250 题 · 7,840 个输出 | 黄金向量失配 0 / 7,840 | P3 整数 MAC -> Q5.11 -> SiLU LUT -> Q22 -> BF16-RNE 链路 100% 逐位对齐课程真值 |
| C.1 BF16-RNE vs RTZ 消融 | 向零截断 (RTZ) 替代偶舍入 | 7,840 个输出 (同一 P3_OK 向量) | 1,737 处偏差 (22.16%) | 首例 P3-MINI-01#1 0xbeed->0xbeec，破坏 bit-exact |
| C.1 Q5.11 vs Q5.7 消融 | 中间激活削减 4 个小数位 | 15,680 个 g/u 中间值 | Q 值偏差 2,560 (16.33%, 最大 15 LSB) | 虽受本批小权重尺度屏蔽致下游 BF16 偏差 0，中间激活精度不可压缩 |
| C.1 GPU Q22 32 位移位保护 | 无保护 u32 左移溢出对照 | 306 个边界 (val x scale) | 56 处误量化 (最大差 128 INT8) | 如 val=33554432 (2^25), scale=2^-6: 127 崩坏为 0，实证需 64 位饱和保护 |
| C.4 180 nm 实测锚点 | SKY130HD 180nm (Measured) | OpenSTA + OpenROAD 30-SAIF 实测 | Gate 8.206 ns / Wire 0.800 ns (8.88%) | Leakage 仅占 0.22%，Internal 占 72.46% |
| C.4 28 nm HKMG 解析外推 | 28nm HKMG Planar (~0.90V) | 假设门 0.18×、线 0.7× (非流片实测) | 预测 Gate 1.477 ns / Wire 0.560 ns (27.5%) | 线延迟占比跃升至 ~27.5%；静态功耗升至 ~8–15%，LE 忽略线压降失真翻倍 |
| C.4 7 nm FinFET 解析外推 | 7nm FinFET (~0.75V) | 假设门 0.08×、线 0.95× (非流片实测) | 预测 Gate 0.656 ns / Wire 0.760 ns (53.7%) | 线延迟反超门延迟 (~53.7%)；Leakage 升至 ~20–35%，alpha*C*V^2*f 漏算项扩大 |

> P1/P2 流水线: INT8 x/k/v -> INT32 dot -> Q5.11[-16,0] delta -> Q1.15 exp_neg LUT (1025 entries) -> online softmax update/merge (ascending split ID) -> Q16 RNE -> FP32 scale -> BF16-RNE | P3 流水线: INT8 x/w -> INT32 dot -> Q5.11 g/u -> SiLU Q11->Q6 LUT (2049 entries) -> Q22 product -> INT8 RNE+sat -> INT32 down dot -> FP32 scale*route -> BF16-RNE。注：28 nm 与 7 nm 均为基于 180 nm 实测锚点的一阶解析外推，非实际先进工艺综合/硅片数据。
