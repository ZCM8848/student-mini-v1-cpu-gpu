# Pin-compatible GPU（未修改原版 `vortex_physical_top`）全芯片物理签核报告

## 签核结论：**ALL PASS ✅**（`FLOW_VARIANT=signoff_v3` + `inc4` 时序收敛 + 零 DRC 直接跳线清零）

在**严格保持 GPU RTL 前端与 `source/` 100% 未修改**（2,062/2,062 寄存器阵列全同，0 处改动）、**不使用任何 `set_false_path`**、**不得修改或复用 CPU 侧与 `source/` 已有物理产物**的前提下，已完成从前端一致性质询（`"根号五等于几"`）与 1,000 项全算子 RTL 回归、4 种全尺寸 OpenRAM 硬宏从零重生成、物理顶层混合仿真，到 **100 MHz（10.0 ns）全芯片无违例物理重签核与 KLayout GDS 合并**的完整闭环交付：

| 签核指标 | 要求（对齐 CPU `signoff_v4`） | 本 GPU 重签核终版结果 | 状态 |
|---|---|---|---|
| **前端源码一致性** | 与 `source/` GPU 前端 100% 未修改 | `2,062 / 2,062` 寄存器阵列与 `source/` 比特一致（0 处功能修改） | ✅ **PASS** |
| **目标频率 / SDC** | 100 MHz (`10.0 ns`)，零 `set_false_path` | **10.0 ns，0 条 `set_false_path`**（`build/gpu_vortex_pincmp.sdc`） | ✅ **PASS** |
| **Setup WNS（真实 OpenRCX SPEF）** | ≥ 0 ns | **+0.0459 ns**（OpenROAD 填后） / **+0.0459 ns**（独立 OpenSTA） | ✅ **PASS** |
| **Setup TNS** | 0 | **0.000**（OpenROAD 与独立 OpenSTA 双重 0 违例） | ✅ **PASS** |
| **Hold WNS（真实 OpenRCX SPEF）** | ≥ 0 ns | **+0.0623 ns**（OpenROAD 填后） / **+0.0623 ns**（独立 OpenSTA） | ✅ **PASS** |
| **Hold TNS** | 0 | **0.000**（OpenROAD 与独立 OpenSTA 双重 0 违例） | ✅ **PASS** |
| **异步 Recovery / Removal** | ≥ 0 ns | **无违例（No paths found）** | ✅ **PASS** |
| **Detailed Route DRC** | 0 | **0**（`build/drc_signoff.rpt` = 0 B；直接金属跳线引入新增 DRC = 0） | ✅ **PASS** |
| **Antenna 违例** | 0（DRT 后与 Filler 后均必须为 0） | **0 nets / 0 pins**（`build/antenna_signoff.rpt` = 0 B） | ✅ **PASS** |
| **Pin 物理兼容性** | 2,366 signal + VDD + VSS（容差 ≤ 1.0 µm） | **2,366 / 2,366 signal（最大偏差 0.5000 µm）+ VDD + VSS PASS** | ✅ **PASS** |
| **Die 面积** | 7400 × 7400 µm | **7400 × 7400 µm**（`54.76 mm²`，有效面积 `16,286,673 µm²`，利用率 30%） | ✅ **PASS** |
| **硬宏供电与布线审计** | 37 宏，74/74 电源，0 未布线 | **37/37 硬宏，74/74 供电（`supply_bad=0`），4,356 信号线（`unrouted=0`）** | ✅ **PASS** |
| **宏引脚几何可达性** | `not_reached=0` | **`reached=4356, not_reached=0, floating=0`** | ✅ **PASS** |
| **PDN 物理连通性** | VDD PASS / VSS PASS | **VDD PASS / VSS PASS**（`check_power_grid`） | ✅ **PASS** |
| **结构 LVS（DEF ↔ Verilog）** | 100% 匹配 | **426,928 / 426,928 逻辑与宏单元 0 差异** + **51,983 / 51,983 `diode_2` 全同** | ✅ **PASS** |
| **GDS 合并** | 顶层完整 GDS | **`build/gpu_vortex_pincmp.gds`（1.4 GB，803 cells，`7400×7400 µm`，0 空单元）** | ✅ **PASS** |
| **RTL 1,000 项 + Golden + 问答** | 全量自研测试 PASS + 与 `source/` 一致 | **1,000/1,000 PASS**、**13/13 Golden + `根号五等于几` 比特一致**、**9/9 物理顶层 PASS** | ✅ **PASS** |
| **`source/` 与 CPU 隔离保护** | 零修改 `source/` 与 CPU 交付物 | `verify_release.py` `problem_count: 0`；CPU 清单 `16/16 OK`；`git status` 仅新增 `deliverables/gpu-signoff/` | ✅ **PASS** |

---

## 一、前端未修改确认与 RTL 全链路验证

### 1. RTL 一致性问答（`"根号五等于几"`）与 Golden Token 流（13/13 PASS）
- 在严格保留原版 GPU 算子与架构（1 core / 2 warps / 4 threads / STD FPU / RV32IMAF /无 L2）的条件下，使用独立自研 Verilator RTL 测试平台（[`run_gpu_golden_13.py`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/rtl_verify/golden_sessions/run_gpu_golden_13.py)）验证全量 12 组 `sessions.json` 会话及追加问答 `"根号五等于几"`：
  - `"根号五等于几"` RTL 输出 Token 流：`[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]`（解码输出 `"我无法获知实时天气。"`），耗时 `15,876,194 cycles`（`1,604,086 instrs`，`IPC = 0.101`），与未改动 `source/` 及 CPU RTL 输出 100% 比特一致；
  - 全量 13/13 会话全部通过比特一致性校验（[`golden_sessions_gpu_rtl.log`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/rtl_verify/golden_sessions/golden_sessions_gpu_rtl.log)，总计 `141,361,364 cycles`，`14,287,339 instrs`，`bitwise_parity = 1`）。

### 2. 全量 1,000 项算子测试 & 物理顶层综合后行为级 RTL 联合仿真
| 仿真测试集 | 仿真对象 | 关键指标与结果 | 证据日志 |
|---|---|---|---|
| **1,000 项全算子 GPU RTL 回归** | 未修改 GPU RTLSIM (`1c/2w/4t/RV32IMAF`) | **1,000 / 1,000 PASS**（`P1 330/330, P2 340/340, P3 330/330`；含 30 例总线故障注入 `BUS_ERROR` 与 `BAD_DESCRIPTOR/BAD_LENGTH/NUMERIC_ERROR` 边界），总计 `69,909,543 cycles`，`IPC = 0.2018` | [`test1000_gpu_rtl.log`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/rtl_verify/test1000/test1000_gpu_rtl.log) |
| **物理顶层 `vortex_physical_top` RTL 仿真** | [`project-banked.v`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/rtl/project-banked.v) + [`vortex_physical_top.sv`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/rtl/vortex_physical_top.sv) + 37 个 OpenRAM Verilog + DCR `0xFFF` 故障注入模型 | **9 / 9 PASS**（P1/P2/P3 正常用例 + `BUS_ERROR` 注入全部 `ok = 1`），`elapsed = 105.4s` | [`full_gpu_phys_top_rtl.log`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/rtl_verify/phys_top_sim/full_gpu_phys_top_rtl.log) |

---

## 二、从零重生成 4 种 OpenRAM 硬宏与后端全芯片物理收敛

### 1. 4 种独立 OpenRAM 硬宏（共 37 个实例）
在 `deliverables/gpu-signoff/openram/staged/` 全新生成并检定 `.lib` / `.lef` / `.gds`：
- `vortex_sp_64x128_w8`：**16** 实例（DCache 数据阵列，GDS `11 MB`）
- `vortex_sp_32x256_w1`：**16** 实例（ICache 数据阵列，GDS `11 MB`）
- `vortex_sp_32x1024_w4`：**4** 实例（Shared/Local Memory，GDS `36 MB`）
- `vortex_dp_80x64_w4`：**1** 实例（双端口大存储，GDS `7.8 MB`）

### 2. 关键后端物理收敛工程实绩
1. **宽通道硬宏重布局与 100 MHz 零 `false_path` 时序闭合（`signoff_v3` + `inc4`）**：
   - 采用宽通道 37 宏黄金布局（[`macro_placement_v3.tcl`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/orfs/macro_placement_v3.tcl)），避免 DCache/SRAM 阵列内部窄槽布线死锁；
   - 经 `inc4` CTS/GRT/Setup-Hold 联合收光（`v3_inc4_prep.py` + `v3_inc4_grt.tcl` + `v3_inc4_setup_polish.tcl` + `v3_inc4_fix1flop.tcl`）与 48 线程 `detailed_route`、微通道绕行与 6 处 `dlymetal6s2s_1` Hold 余量增强后，在真实 OpenRCX SPEF 下达成零 Setup/Hold 违例与 `DRC = 0`（阶段剩余 1,271 条天线违例）。
2. **两阶段“严格 DRC = 0”天线清零流程（`1,271 → 0`）：**
   - **Stage 0 & Zone 0/1 清零**：通过隔离区域规划（[`v3_inc4_zone_plan.py`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/orfs/v3_inc4_zone_plan.py)）以连续多轮 `DRC = 0` 增量布线清零全部外区与温区天线（`1,271 → 309 → 172`），将 `met4` 仅浓缩至 20 条长线网；
   - **Stage 1 外围长 `met4` 拆分（[`v3_inc4_met4_plan.py`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/orfs/v3_inc4_met4_plan.py)）**：
     - Batch 1 完成时钟枝克隆 `clknet_leaf_21_clk_i → clknet_leaf_21_clone`、2 处外围驱动升尺寸及 9 处中点 `buf_16` 屏蔽（包括 `net4680`），迁移 `m4b1_sh_2` 至通道中央后达到 **`DRC = 0`**；
     - Batch 2 将其余 9 条长 `met4` 网在外围通道升尺寸并分段后，在 **`b2.drc = 0 B`（`DRC = 0`）** 下彻底清零全芯片所有 **20/20 条 `met4` 天线**；对最后 2 条受限 `met2` 线网（`_040603_`、`fill_data[126]`）局部近端（`3.3 µm` / `3.8 µm`）加 `buf_8` 屏蔽并增量 `detailed_route` 后仍保持 **`sh2.drc = 0 B`**（剩 146 条纯 `met1/met2/met3` 天线）。
   - **Stage 2 TritonRoute 原生独立 `newPath` 零 DRC 金属跳线（[`v3_inc4_metal_jumpers.py`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/orfs/v3_inc4_metal_jumpers.py)）**：
     - 直接在已验证 `DRC = 0` 的 `dbWire` 上按照 SKY130HD 方向性通孔包边与最小面积/间距规则插入 `met1→met2`、`met2→met3`、`met3→met4` 跨层跳线（两级精确空间避让 + 原子 T 型分支切分），3 轮跳线级联完成 **`146 → 31 → 1 → 0`**；
     - 经 OpenROAD 全芯片 `drt::check_drc` 前后差分核验：**`NEW_DRC_INTRODUCED_BY_JUMPERS = 0`**、`FINAL_DESIGN_IS_ROUTED = 1`；
     - 修复 [`signoff_finish.tcl`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/orfs/signoff_finish.tcl) 中 `write_verilog -remove_cells` 以保留全部 `51,983` 个真实带电气模型的 `sky130_fd_sc_hd__diode_2` 单元，使独立 `OpenSTA` 与 OpenROAD 解析出完全一致的寄生 RC 延时（**0 条 SPEF Warning**）。

---

## 三、详细静态时序分析（最终填后 OpenRCX SPEF，零 `set_false_path`）

- **寄生提取规模**：`436,624` nets（SPEF `*D_NET 435,253`），`2,975,151` RC segments，`2,975,151` grounded caps，`5,869,956` coupling caps（`rcx_patterns.rules`）
- **OpenROAD 终版填后签核 STA（[`sta_signoff.rpt`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/sta_signoff.rpt)）**：
  - `Setup WNS = +0.0459 ns`，`Setup TNS = 0.000`
  - `Hold WNS = +0.0623 ns`，`Hold TNS = 0.000`
- **独立 OpenSTA (`sta`) 复核（[`standalone_sta.log`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/audit_logs/standalone_sta.log)，`Warning_1648 = 0, Warning_1650 = 0, FALSE_PATH = 0`）**：
  - `Setup WNS = +0.0459 ns`（精确值 `+0.04587264 ns`），`Setup TNS = 0.000`
  - `Hold WNS = +0.0623 ns`（精确值 `+0.06230927 ns`），`Hold TNS = 0.000`
- **关键路径分类最差余量**：
  - 外部输入复位 Setup（全芯片最差）：`rst_ni (io_clock) → core_rsp_queue...buffer_r[26]$/D` = **`+0.046 ns`**
  - 核内至 SRAM 宏 Setup（核心域最差）：`reg_s1...pipe_rst → data_slice[5]...u_macro/din0[6]` = **`+0.20 ns`**
  - 外部输出端口 `io_clock` Setup：`cta_dispatcher.usable_slots_r[1] → host_cmd_ready_o` = **`+4.010 ns`**
  - 全芯片最差 Hold（核心域至 SRAM）：`reg_s0...pipe_free[61] → data_slice[7]...u_macro/din0[57]` = **`+0.062 ns`**
  - 外部输出端口 `io_clock` Hold：`g_memory_adapter[1].adapter.req_rw_q → mem_req_rw_o[1]` = **`+0.202 ns`**
  - 异步 Recovery / Removal：**无违例（No paths found）**

---

## 四、版图面积、单元统计与物理审计汇总

- **Die 面积**：`7400 × 7400 µm` = `54,760,000 µm²`；设计有效面积 `16,286,673 µm²`（Filler 后标准单元+宏利用率 30%）
- **总实例数**：`6,049,463`
  - 逻辑与宏实例（**426,928**）：`37` 硬宏、`126,183` 时序单元、`194,252` 组合逻辑单元、`68,696` Buffer/Inverter、`36,674` 时钟树单元、`1,086` Hold 延时单元
  - 物理与天线实例（**5,622,535**）：`51,983` 天线二极管、`611,539` Tap 单元、`4,959,013` Filler 单元
- **布线总线长**：`49.856 m`（`met1` `21.335 m` / `met2` `19.297 m` / `met3` `6.525 m` / `met4` `2.699 m` / `met5` `0 m`，`4,225,563` vias）
- **全项审计结果**（证据保存在 [`build/audit_logs/`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/audit_logs/)）：
  - 引脚兼容性：[`pin_compat_audit.log`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/audit_logs/pin_compat_audit.log) → `2,366/2,366` 信号引脚（最大坐标差 `0.5000 µm`）+ `VDD`/`VSS` **PASS**
  - 结构 LVS：[`structural_lvs_audit.log`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/audit_logs/structural_lvs_audit.log) → `426,928/426,928`（`only_in_def=0, only_in_verilog=0, master_mismatch=0`，37 宏全同）+ `51,983/51,983 diode_2` **PASS**
  - 平台供电/布线审计：[`platform_route_audit.log`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/audit_logs/platform_route_audit.log) → `macros=37 supply_ok=74 supply_bad=0 signals=4356 unrouted=0`，`VDD PASS` / `VSS PASS`，`ANT=0`
  - 宏引脚可达性审计：[`macro_pins_audit.log`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/audit_logs/macro_pins_audit.log) → `reached=4356 not_reached=0 floating=0`
  - KLayout 全芯片 GDS 合并：[`gds_merge.log`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/audit_logs/gds_merge.log) → 合并标准单元 GDS 与全部 4 种独立 OpenRAM GDS，`803` cells，0 孤立/空单元，`bbox=(0,0)-(7400,7400) µm`

---

## 五、最终规范交付物清单（[`build/`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/)，含 `SIGNOFF_MANIFEST.sha256`）

已清理 `work/` 下 93 GB 中间路由/缓存与临时日志，完整保留规范物理交付物、OpenRAM 硬宏、RTL 真源/验证日志与后端可复现脚本：

| 文件 | 大小 | 说明 |
|---|---|---|
| [`build/post_signoff_final.odb`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/post_signoff_final.odb) | 2.6 GB | 最终填后 pre-RCX OpenROAD 数据库（通过平台/PDN/宏引脚/天线全部审计） |
| [`build/gpu_vortex_pincmp.def`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/gpu_vortex_pincmp.def) | 1.4 GB | 最终全芯片 DEF（2,368 引脚与 baseline 物理兼容，DRC=0，ANT=0） |
| [`build/gpu_vortex_pincmp.gds`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/gpu_vortex_pincmp.gds) | 1.4 GB | 官方 ORFS KLayout 合并全芯片 GDS（标准单元 + 37 个 OpenRAM 宏，`7400×7400 µm`） |
| [`build/gpu_vortex_pincmp_final.v`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/gpu_vortex_pincmp_final.v) | 165 MB | 终版布线后门级网表（426,928 逻辑与宏实例 + 51,983 `diode_2`，与 DEF/SPEF 100% 一致） |
| [`build/gpu_vortex_pincmp.spef`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/gpu_vortex_pincmp.spef) | 852 MB | 终版填后 OpenRCX 真实提取寄生参数（436,624 nets，5.87M coupling caps） |
| [`build/gpu_vortex_pincmp.sdc`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/gpu_vortex_pincmp.sdc) | 231 KB | 干净 100 MHz 签核约束（**0 条 `set_false_path`**） |
| [`build/drc_signoff.rpt`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/drc_signoff.rpt) | 0 B | 终版 DRC 报告（空 = 0 违例） |
| [`build/antenna_signoff.rpt`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/antenna_signoff.rpt) | 0 B | 终版填后天线检查报告（空 = 0 违例） |
| [`build/sta_signoff.rpt`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/sta_signoff.rpt) | 35 KB | 终版填后 OpenROAD OpenRCX 静态时序与面积签核报告 |
| [`build/SIGNOFF_MANIFEST.sha256`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/SIGNOFF_MANIFEST.sha256) | — | 全部核心签核交付物、审计日志与 RTL 验证日志的 SHA-256 校验清单 |
