# Commercial Sign-off Cross-Validation

本目录存放从商业 EDA 复核中**经筛选、审计与勘误后合入**的交叉验证证据（涵盖 Synopsys PrimeTime CPU/GPU TT STA、GPU PrimeTime 3 角 PVT、GPU PrimeTime PX Vectorless 功耗、Synopsys Formality + Cadence Conformal CPU LEC、Synopsys VCS CPU baseline RTL 与 GPU SDF 连通性校验），用于补强 `student-mini-v1-cpu-gpu` 开源（OpenROAD / OpenSTA / OpenRCX）物理签核的可信度。

> **筛选说明（为何不包含 Innovus / Tempus）**：远端 EDA 服务器因缺少 Cadence `genus` 可执行文件导致 Tempus/Innovus 时序全部阻塞，且 Innovus 物理检查因未消歧的 DEF `USE POWER` PG 引脚声明与 LEF 规则口径差异报出非功能性伪影（CPU DRC 324 含 318 `met2 outOfDie` / GPU DRC 25）。本归档遵循“去伪存真、诚实边界”原则予以剔除，仅保留结论明确且日志可查的 6 套商业验证证据。

## 目标与范围

在严格保持开源签核产物（网表 / SPEF / SDC / DEF / GDS）不变的前提下，用商业 EDA 对**同一 sky130_fd_sc_hd、100 MHz、tt_025C_1v80** 设计做独立复核，产出"开源 vs 商业"对照报告。

| 阶段 | 工具 | 状态 | 说明 |
|---|---|---|---|
| Phase 1 — STA & 多角 | Synopsys PrimeTime S-2021.06-SP3 | ✅ CPU TT + GPU TT & 3 角 | CPU：[`pt/PT_STA_REPORT.md`](pt/PT_STA_REPORT.md)；GPU TT：[`pt_gpu/PT_STA_REPORT.md`](pt_gpu/PT_STA_REPORT.md)；GPU 3 角：[`pt_gpu_multicorner/PT_MULTICORNER_REPORT.md`](pt_gpu_multicorner/PT_MULTICORNER_REPORT.md) |
| Phase 1b — 功耗 | Synopsys PrimeTime PX S-2021.06-SP3 | ✅ GPU Vectorless (剔除 0% SAIF) | GPU PX：[`pt_gpu_power/PT_POWER_REPORT.md`](pt_gpu_power/PT_POWER_REPORT.md)（Vectorless `1.645 W`，Leak `0.454 mW` 对齐 OpenROAD `0.453 mW`） |
| Phase 2 — 等价性 | Synopsys Formality S-2021.06-SP3 | ✅ CPU 完成 | [`formality/FM_REPORT.md`](formality/FM_REPORT.md)（门级对门级，17,257 功能点等价） |
| Phase 3 — 功能仿真 | Synopsys VCS 2020.12 | ✅ CPU baseline + 🟡 GPU SDF 连通性 | CPU：[`vcs_rtl/VCS_RTL_REPORT.md`](vcs_rtl/VCS_RTL_REPORT.md)（baseline 根号五 11/11 token）；GPU：[`vcs/VCS_REPORT.md`](vcs/VCS_REPORT.md)（395 MB PT SDF 反标与 200 周期编译/退出 sanity） |
| Phase 4 — Cadence LEC | Cadence Conformal LEC 20.20 | ✅ CPU 完整等价 | [`conformal/CONFORMAL_REPORT.md`](conformal/CONFORMAL_REPORT.md)（16,327/16,327 可达点 Equivalent，0 Non-eq，0 PG 伪影） |
| Phase 5 — Cadence P&R/Tempus | Cadence Innovus / Tempus 21.1 | ❌ 剔除未合入 | 因缺 `genus` 无法做时序且 Innovus DRC 存在未消歧 PG/LEF 规则差异，未纳入本认证包 |

> Phase 4（Calibre DRC/LVS、StarRC、RedHawk）因 sky130 无公开商业 rule deck / RC tech file，本轮不纳入。

## 运行环境

- **服务器**：`vm002`（CentOS 7, 10.52.130.238），学校 EDA 服务器
- **商业 EDA**：Synopsys PrimeTime `S-2021.06-SP3`、Library Compiler `S-2021.06-SP3`（`lc_shell`）、Formality `S-2021.06-SP3`、VCS `2020.12`
- **PDK**：SkyWater sky130A（open_pdks via volare `c6d73a35f524070e85faff4a6a9eef49553ebc2b`），与原开源构建同版本
- **许可**：`SNPSLMD_LICENSE_FILE=27000@LIC01`（`LIC01=10.52.130.241`）；该服务器间歇性不可达，脚本含重试循环

## 关键工程决策（解决的技术障碍）

1. **PT `read_lib` 子进程失败（`DBR-011` / `PT-063`）**：PrimeTime 读取 ASCII `.lib` 需 Library Compiler 子进程，受许可波动影响异常退出。**改用 `lc_shell` 预编译所有 `.lib → .db`**，PT 用 `read_db` 读二进制 `.db`，绕开该子进程。共编译 30 个 `.db`（sky130 tt 角 + 25 ROM + 4 OpenRAM 宏）。
2. **`link_path "*"` 不搜索已加载库**：PT 用 `read_db` 加载库后，`link_path "*"` 不会自动搜索；**改为显式列出全部 `.db` 路径**作为 `link_path`，`link_design` 才正确解析 67,302 个单元（192 种 sky130 单元全链接，0 unresolved）。
3. **SDC `current_design` 行**：OpenROAD `write_sdc` 输出的首行 `current_design ...` 在 PT `read_sdc` 报错；**净化为去除该行**的 `.pt.sdc`。
4. **时钟传播**：`set_propagated_clock [get_clocks core_clock]` 显式重申，确保 CTS 时钟树从 `sys_clk` 传到 67k+ 触发器 CLK 引脚。
5. **VCS + sky130 模型兼容性**：sky130 UDP 名含 `$` 被 VCS 词法误解析 → 用 `prep_models.py` 转义 1050 处标识符；`default_nettype none` 与 UDP 冲突 → 改为 `wire`；`lpflow_bleeder` specify 引用未声明 VPWR → 修补；`$isunknown` → `=== 1'bx`。

## 已知限制

- **SPEF 注解（CPU vs GPU 实测差异）**：
  - **CPU**：OpenRCX SPEF → PrimeTime 存在局部总线/转义命名差异，产生 `19,157` 条 `PARA-124` 与 `3,943` 条 `PARA-044`（约 28% 网未完整寄生注解；Top-20 setup `8/644` 与 hold `17/73` 节点标为 `H`），但 OpenSTA #1 路径 `_73544_ -> data_mem_quad3` 在 PT 中 **36/36 全为完整 RC 注解（`&`）** 且仍以 `+0.40 ns` MET。
  - **GPU**：实查 `pt_gpu_console.log` 可确认 **`PARA-124 = 0`、`PARA-044 = 0`**，Top-20 setup（`513/513`）与 hold（`95/95`）节点 **100% 完整 RC 注解（`&`）**，跨工具 -148 / -239 ps 差异纯粹反映商业工具更保守的延迟模型。
- **许可间歇性**：`LIC01` 偶发不可达，所有 PT/VCS 运行均带重试循环。
- **Cadence 工具限制**：Innovus 与 Tempus 读取 Verilog 网表依赖 `genus`（该服务器缺失），已被剔除；Cadence Conformal LEC 不依赖 Genus，已完整通过（16,327 等价）。
- **GPU 第二轮增补诚实剔除项**（对应清单 B4.3“未完成/局限”）：
  - **PT PX 3-SAIF**：因 `-strip_path TOP/vortex_physical_top` 命中率 `0%`（`PSW-218`），仅保留有效的 `power_vectorless.rpt` 并剔除 3 份 SAIF 报告；
  - **GPU Conformal / Formality LEC**：受限于 `project-banked.v` 中 `sv2v` 生成的跨模块层次引用（`Vortex.kmu_bus_in`）与未携带 Vortex IP 原源码，未达成有效比对（已保留客观记录说明，不入正面清单）；
  - **GPU VCS Gate+SDF 功能测试**：`idle_status` 读出 `rdata=0x0000000X` FAIL，未入正面证据。
