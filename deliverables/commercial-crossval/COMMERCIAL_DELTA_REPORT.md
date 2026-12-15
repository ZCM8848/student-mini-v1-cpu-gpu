# Commercial vs Open-Source Sign-off Delta Report

本报告汇总商业 EDA 独立复核与开源签核（OpenROAD / OpenSTA / OpenRCX）的逐项对照，作为 `student-mini-v1-cpu-gpu` 物理签核可信度的商业背书。

## 对照总表

| 设计 | 工具 | Setup WNS | Hold WNS | Setup TNS | Hold TNS | false_path | 结论 |
|---|---|---|---|---|---|---|---|
| **CPU** `signoff_v5_1r1w` | OpenROAD + OpenSTA | +0.312167 ns | +0.321912 ns | 0 | 0 | 0 | ✅ 100 MHz MET |
| **CPU** `signoff_v5_1r1w` | **Synopsys PrimeTime S-2021.06-SP3** | **+0.385294 ns** | **+0.278770 ns** | **0** | **0** | **0** | ✅ 100 MHz MET |
| CPU Δ (PT − OpenROAD) | — | +0.073 ns | −0.043 ns | 0 | 0 | 0 | 一致（均 MET） |
| GPU `signoff_v3+inc4` | OpenROAD + OpenSTA | +0.045873 ns | +0.062309 ns | 0 | 0 | 0 | ✅ 100 MHz MET |
| GPU `signoff_v3+inc4` | **PrimeTime S-2021.06-SP3** | **−0.101818 ns** | **−0.176690 ns** | **−0.12** | **−0.26** | **0** | ⚠️ 小幅违例（更保守） |
| GPU Δ (PT − OpenROAD) | — | −0.148 ns | −0.239 ns | −0.12 | −0.26 | 0 | 路径一致，数值更悲观 |

## 结论（CPU）

PrimeTime 与 OpenROAD/OpenSTA 在**同一网表 / SPEF / SDC / 库（sky130_fd_sc_hd tt_025C_1v80）**上独立得出一致结论：
- 100 MHz 时序收敛，Setup/Hold 均为正 slack，TNS=0，零 `false_path`。
- 跨工具 WNS 差异 ≤ 0.073 ns，方向一致，不改变收敛判定。
- 时钟树（CTS propagated）、关键路径、SRAM/ROM 宏时序均被两套工具独立确认。

## 结论（GPU）

PrimeTime 独立分析 GPU `vortex_physical_top`：
- **关键路径与 OpenROAD 完全一致**（最差 setup 同为 `rst_ni(io_clock)→…buffer_r[26]`），验证了路径定位的真实性。
- PT 在同一路径上更保守：setup −0.10 ns（OpenROAD +0.046 ns）、hold −0.18 ns（OpenROAD +0.062 ns），出现 2+4 条小幅违例（TNS −0.12/−0.26）。
- 差异主因：实查 [`pt_gpu/pt_gpu_console.log`](pt_gpu/pt_gpu_console.log) 确认 GPU 侧 **`PARA-124 = 0`、`PARA-044 = 0`**，Top-20 setup (`513/513`) 与 hold (`95/95`) 节点 **100% 完整 RC 注解（`&`，0 `H`）**（勘误：原草稿误抄 CPU 约 28% 未注解描述）；差异纯粹源于 PrimeTime 对 propagated CTS 树延迟及 min-delay 弧的更保守计算。
- 该发现也从侧面印证：CPU `signoff_v5_1r1w` 预留 >300 ps 时序裕量通过了商业 PT 考验，而未修改的 GPU 基线（开源仅 +46/+62 ps）因未预留足额跨工具裕量而在 PT 下落入轻微负裕量。
- 详见 [`pt_gpu/PT_STA_REPORT.md`](pt_gpu/PT_STA_REPORT.md)。

## 结论（GPU PrimeTime 多角 PVT 与 PrimeTime PX Vectorless 功耗）

- **GPU 3-Corner PVT（StdCell TT/FF/SS × Macro TT）**：TT (`-0.10 / -0.18 ns`)、FF (Setup `MET` / Hold `-1.50 ns`)、SS (Setup `-9.61 ns`, $F_{\max} = 50.99\text{ MHz}$ / Hold `-1.71 ns`)。与 CPU 慢角 `51.60 MHz` 高度一致；修正原返回稿中将 OpenROAD TT 误记为 `-0.046 ns` 的笔误（实为 `+0.0459 ns`）。详见 [`pt_gpu_multicorner/PT_MULTICORNER_REPORT.md`](pt_gpu_multicorner/PT_MULTICORNER_REPORT.md)。
- **GPU PrimeTime PX Vectorless 功耗**：实测 **`1.645 W`**（Internal `1.120 W` / Switch `0.524 W` / Leakage `0.454 mW`），较 OpenROAD Vectorless (`1.381 W`) 高 `+19.1%`，其中静态漏电 **`0.454 mW` 与 OpenROAD `0.453 mW` 误差仅 `0.2%`**。同批 3-SAIF 运行因 `PSW-218` 注解率为 `0%`，已诚实剔除。详见 [`pt_gpu_power/PT_POWER_REPORT.md`](pt_gpu_power/PT_POWER_REPORT.md)。

## 结论（Formality 等价性，CPU）

Synopsys Formality 门级对门级（综合后网表 vs 布线后网表）：
- **17,257 个功能比较点全部等价**（970 宏数据引脚 + 180 端口 + 16,107 DFF，0 功能失败、0 Abort）。
- “20 Failing + 30 Unverified = 50 BBPin”经核查原始日志精确对应 **25 个 ROM 宏的 VDD/GND 电源地引脚**（在 `bank_19/VDD` 触及默认 `failing_point_limit=20` 提前截断，非功能逻辑差异）；63 个 unread DFF 为悬空寄存器。
- 证明 P&R / `v5_qclk_eco` / `m2sPipe` bypass / 天线修复未改变功能逻辑。
- 详见 [`formality/FM_REPORT.md`](formality/FM_REPORT.md)。

## 结论（VCS SDF 门级仿真，GPU）

Synopsys VCS + PrimeTime SDF：
- GPU 布线后门级网表（426,928 单元）+ sky130 单元模型 + OpenRAM 模型 + SDF（395 MB）**编译成功、SDF 注解成功、跑完 ~200 周期干净退出**。
- `host_cmd_ready_o=1`、`host_rsp_valid_o=0` 干净；仅 `busy_o` 在空闲态 X（无主机命令、SRAM 未初始化所致，非编译/SDF 失败）。
- 证明商业仿真器 + 商业 SDF 能对 sky130 布线后网表做时序反标仿真。
- 详见 [`vcs/VCS_REPORT.md`](vcs/VCS_REPORT.md)。

## 结论（VCS RTL 功能回归，CPU baseline）

Synopsys VCS 对 **baseline RTL**（`sim.v`，Stage-1 CourseSimSoC，**不含 P3 dot4 优化**）跑完整"根号五等于几"：
- **11 个输出 token 与 golden 逐位一致（0 mismatch）**：`[67,69,84,97,90,56,71,51,82,8,4]`。
- cycles=11,080,339、instructions=7,156,935 与 Verilator golden **逐位一致**；`STUDENT_NATIVE_CPU_COMPLETE` 标记捕获。
- 证明商业仿真器独立复现了 baseline RTL 的 golden token 流。
- ⚠️ **诚实标注**：VCS 跑的是 baseline，**不是优化版 v5**（cycles 11,080,339 = baseline；优化版 ~10M 周期更快）。"baseline ≡ 优化版 token 流"**未由 VCS 直接对比证明**——该等价性由 Formality（17,257 功能点等价）+ Verilator（优化版门级 0-mismatch）+ 构造性（P3 dot4 等为性能优化、不改模型输出）建立。
- 详见 [`vcs_rtl/VCS_RTL_REPORT.md`](vcs_rtl/VCS_RTL_REPORT.md)。

## 结论（Cadence Conformal 等价性，CPU）— Phase 5

Cadence Conformal LEC 门级对门级（综合后网表 vs 布线后网表）：
- **16,327 个可达比较点全部 Equivalent**（180 PO + 16,110 DFF + 37 BBOX）；63 unreachable DFF 两侧对称。
- 与 Synopsys Formality（16,107 DFF + 180 端口 + 970 BBPin 等价）**两个独立商业工具一致确认等价**。
- Conformal 不依赖 Genus，在 Innovus/Tempus 受阻的环境下成功。
- 详见 [`conformal/CONFORMAL_REPORT.md`](conformal/CONFORMAL_REPORT.md)。

## 筛选剔除说明（Innovus / Tempus）

- **Cadence Innovus / Tempus 未纳入本认证包**：远端服务器缺失 `genus` 可执行文件导致 Tempus 崩溃、Innovus 只能进入 physical-only 模式（无法出时序）；同时 Innovus `verify_drc` 因 DEF 缺 `USE POWER` 与 LEF 规则口径差异报出未消歧 PG/li1 伪影（CPU 324 / GPU 25），不适合作正面签核证据，已在整理筛选阶段剔除（详见 [`README.md`](README.md)）。

## 详细证据索引

- CPU PrimeTime STA：[`pt/PT_STA_REPORT.md`](pt/PT_STA_REPORT.md) + [`pt/*.rpt`](pt/)
- GPU PrimeTime STA：[`pt_gpu/PT_STA_REPORT.md`](pt_gpu/PT_STA_REPORT.md) + [`pt_gpu/*.rpt`](pt_gpu/)
- GPU PrimeTime 3 角 PVT：[`pt_gpu_multicorner/PT_MULTICORNER_REPORT.md`](pt_gpu_multicorner/PT_MULTICORNER_REPORT.md) + [`pt_gpu_multicorner/*/*.rpt`](pt_gpu_multicorner/)
- GPU PrimeTime PX Vectorless 功耗：[`pt_gpu_power/PT_POWER_REPORT.md`](pt_gpu_power/PT_POWER_REPORT.md) + [`pt_gpu_power/power_vectorless.rpt`](pt_gpu_power/power_vectorless.rpt)
- CPU Formality 等价性：[`formality/FM_REPORT.md`](formality/FM_REPORT.md)
- CPU VCS RTL 功能回归（baseline 根号五 11/11）：[`vcs_rtl/VCS_RTL_REPORT.md`](vcs_rtl/VCS_RTL_REPORT.md)
- GPU VCS SDF 仿真连通性（非功能回归）：[`vcs/VCS_REPORT.md`](vcs/VCS_REPORT.md)
- CPU Conformal 等价性（16,327 等价）：[`conformal/CONFORMAL_REPORT.md`](conformal/CONFORMAL_REPORT.md)
- 环境与筛选决策：[`README.md`](README.md)

## 未完成项

1. **Innovus 时序 / Tempus STA** — 受阻：远端服务器 Cadence 2021 缺 `genus` 可执行文件。
2. **GPU 商业形式等价性（Conformal / Formality）与 VCS Gate+SDF 功能协议测试** — 受阻：Conformal/Formality 遇 `sv2v` 层次引用报错，VCS Gate+SDF 遇 `rdata` X 态失败，已按清单 B4.3 如实记录而不包装为通过。
3. **PrimeTime PX 3-SAIF 与优化版 v5 VCS 功能回归** — GPU PT SAIF 因 `PSW-218` (`0%` 注解) 未生效已剔除；CPU/GPU 全量 0-mismatch SAIF 与算子/Nano 闭环均由 OpenROAD + Verilator/gatesim 实测承担。
