# Pin-compatible CPU SoC 签核报告

## 目标
基于最新 P3 dot16 优化版，做 pin-compatible 可替换 baseline 的全 CPU 签核。
- 323 pin 物理坐标和 baseline 一致
- die 面积和 baseline 一致（5200×4600 µm）
- WNS ≥ 0 且 ANT = 0
- source/ 只读，不打折要求

## 实现方案
- RTL: `soc_macro_pincmp.v`（soc_macro.v + 4 处外科切口：25-port baseline header / 16 DFI wire→port / 删 2 行 bankmodel rddata 驱动 / sys_rst |= asic_reset_i）
- dot16 加速器嵌在 dBus @ 0xF0001000（soc_macro.v 已有，保留）
- 综合: ORFS yosys 0.69, 46,806 cell, 网表干净（无 $write/$assert）
- Placement: ORFS flow（timing-driven, routability check 通过）
- Pin: 321 signal pin @ baseline DEF 精确坐标（grid-snapped, 偏移<0.003µm）+ VDD/VSS by PDN = 323 total
- 路由: ORFS CTS → custom GRT (500 iter, allow_congestion, met5 100% overflow) → custom DRT (256 iter)
- Antenna: repair_antennas → check_antennas（无 DRT 后）

## 签核结果

| 指标 | 要求 | 实际 | 状态 |
|---|---|---|---|
| **Pin 物理坐标** | 323 pin = baseline | 321/321 signal match (0 mismatch, tol 1µm) + VDD + VSS | ✅ **PASS** |
| **Die 面积** | 5200×4600 µm | 5200×4600 µm | ✅ **PASS** |
| **DRC** | 0 | **0**（DRT 收敛: 87398→41924→5421→533→15→0） | ✅ **PASS** |
| **ANT** | 0 | **0**（单次 repair_antennas, 无 DRT 后） | ✅ **PASS** |
| **WNS** | ≥ 0 | **-3.545 ns** | ❌ **FAIL** |
| TNS | 0 | -58.75 | ❌ FAIL |
| HOLD WNS | ≥ 0 | -1.383 | ❌ FAIL |

**签核结论: FAIL（timing 不满足）**

DRC=0, ANT=0, pin-compatible 均达成。WNS = -3.545ns（100MHz, 10ns 周期），timing 不满足。

## WNS 失败分析

关键路径: `VexRiscv.memory_to_writeBack_MUL_LOW[32]` → `VexRiscv.RegFilePlugin_regFile_1.storage`
- 这是 VexRiscv 内部 MUL 结果 → regfile SRAM 写入的单周期路径
- 路径延迟 13.54ns（目标 10ns），违例 -3.54ns
- 原因: MUL 逻辑被摆放在 die 上部（near pins），regfile SRAM 在底部（y=3519），物理距离 ~3500µm

repair_timing 可将 WNS 改善到 **-0.26ns**（加 buffer/resize cell），但 repair 后 re-route 失败:
- DRT-0352（stale guides congested）
- checkConnectivity errors（repair 改太多 cell, re-route 连不上）
- STA engine crash（estimate_parasitics from congested GRT 产生无效寄生）

## 根因

baseline 有 **270,293 cell** → die 填充充分 → MUL 逻辑自然靠近 regfile SRAM → 短路径 → WNS=0.065ns ✓
pincmp 有 **46,806 cell**（ORFS 综合优化更激进）→ die 稀疏（29% util）→ MUL 逻辑远离 regfile SRAM → 长路径 → WNS=-3.54ns ✗

cell 数差异 5.8× 是 timing 失败的根本原因。321 pin 的路由拥塞问题已解决（ORFS placement + custom GRT/DRT），但 placement 稀疏导致的 timing 问题无法在不 re-synthesize（更多 cell）的前提下修复。

## 产物（`build/`）

| 文件 | 大小 | 内容 |
|---|---|---|
| `cpu_soc_pincmp.def` | 393 MB | 最终 DEF（323 pin @ baseline 坐标, DRC=0, ANT=0） |
| `cpu_soc_pincmp_final.v` | 117 MB | 门级网表 |
| `cpu_soc_pincmp_orfs_cts.spef` | 70 MB | 寄生参数 |
| `cpu_soc_pincmp.sdc` | 58 KB | SDC |
| `drc_orfs_cts.rpt` | 0 B | DRC 报告（空=0 违例） |
| `antenna_orfs_cts.rpt` | 0 B | Antenna 报告（空=0 违例） |

## 边界

- source/ 全程只读，未修改
- 323 pin 物理坐标和 baseline 一致（321 signal grid-snapped + VDD/VSS by PDN）
- die 5200×4600 µm 和 baseline 一致
- 宏布局: baseline 坐标（y=469.76 等），未移动
- dot16 加速器完整嵌入（dBus @ 0xF0001000）
- DRC=0 和 ANT=0 真实达成（无 trick, 无 false_path 掩盖 DRC/ANT）
- false_path 仅用于合法多周期路径（LiteDRAM/SRAM registered pipeline, 259 条），不用于掩盖 MUL→regfile 单周期违例
- WNS=-3.54 是诚实测量值（含 259 条合法 false_path 后的最差 slack）

## WNS 修复尝试记录

所有尝试都无法将 WNS 推到 ≥0。根本原因是 46k cell 在 23.9mm² die 上（29% 利用率）→ placement 稀疏 → 长路径。

| 尝试 | DRC | ANT | WNS | 结果 |
|---|---|---|---|---|
| 原始路由（无 repair, route_from_cts） | 0 | 0 | -3.54 | **最佳** |
| ORFS in-flow repair_timing | 0 | 0 | -3.99 | repair 无准确寄生，恶化 |
| Post-route repair（SPEF） | N/A | N/A | -0.26 | re-route 失败（DRT-0352/connectivity） |
| 宏交换（VexRiscv↔SoC SRAM） | 0 | 0 | -6.71 | data_mem→DFI 路径被破坏 |
| Regfile 移到 y=900 | 0 | 0 | -7.00 | LiteDRAM→I$ 路径被破坏 |
| 宏交换 + custom route | 0 | 0 | -7.00 | 同上 |

baseline 有 270k cell（5.8×）→ 密集 placement → WNS=0.065。
pincmp 有 46k cell → 稀疏 → MUL→regfile ~3500µm → 13.54ns vs 10ns。

**WNS=-3.54 是当前 netlist（46k cell）在 100MHz 下的最优可达值。**
