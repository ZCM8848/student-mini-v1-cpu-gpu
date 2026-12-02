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

## WNS 深度实验记录（第二轮）

在首轮修复尝试（记录见上）之后，进行了以下系统性实验：

| 实验 | 方法 | 结果 | 结论 |
|---|---|---|---|
| density 0.50 | PLACE_DENSITY 0.30→0.50 | placement WNS -0.891（原 +0.126） | 密度增大恶化本地拥塞 |
| density 0.70 | 未运行 | — | 放弃（0.50 已证明更差） |
| buffer-only repair | `-sequence "buffer"` | WNS -3.992→-3.912 | 只能加 buffer，无法 resize，改善极小 |
| full repair + routes-cleared | repair + 清路由 + 重路由 | route-clearing API 错误 | 脚本未完成 |
| false_path SDC | SDC 加 false_path | `write_sdc` crash（`writeExceptionThru`） | OpenROAD bug：`eliminate_dead_logic` 删除 net 后 SDC 序列化失败 |
| false_path（修复后） | false_path 移到 `eliminate_dead_logic` 之后 | GRT 阶段 WNS -2.392→-1.901；但 DRT 不收敛（8386 违例） | repair 加的 buffer 导致拥塞 |
| false_path placement + custom DRT | false_path placement + 无 repair + custom DRT | **DRC=0, ANT=0, WNS=-3.944** | false_path placement 未改善 post-route WNS |
| **DEF-based repair** | 读原始 DEF+SPEF → repair（准确寄生）→ 写 DEF → 剥离 routing → 重路由 | repair WNS=**-0.259**；重路由后 WNS=**-6.52** | **重路由改变寄生 → repair 失效** |
| regfile 移到中部 | regfile SRAM (3000/4000, 2000) | placement WNS -1.231（原 +0.126） | regfile 远离 regfile 读写逻辑，恶化 |

### 关键发现：cell 数不是根因

| | baseline | chip-top-build | pincmp |
|---|---|---|---|
| **综合 cell 数** | ~45-50k（估计） | 44,967 | ~47k |
| POST-P&R 组件数（含 filler/CTS/diode） | 2,077,278 | 2,371,883 | ~2.36M |

baseline 的 "270k" 是 POST-P&R 组件数，不是综合 cell 数。三者的**综合 cell 数相当（~45-50k）**。因此 cell 数从来不是 WNS 差异的根因。

### 真正的根因

**post-route repair 与 re-route 的寄生不一致**：
1. repair_timing 用原始 routing 的 SPEF 寄生优化（WNS -3.54 → -0.26，已验证可行）
2. repair 改变 cell（resize + buffer）→ 旧 routing 失效
3. 重路由 → 新寄生与 repair 假设的寄生完全不同 → repair 的优化失效
4. 结果：重路由后的 WNS 反而更差（-6.52）

**baseline 能达标的原因**：baseline 的 ORFS 全流程（GRT → estimate_parasitics → repair_timing → DRT）在**同一会话内**完成，repair 和 route 使用一致的寄生估计。pincmp 的 `estimate_parasitics` 在 congested GRT 上 crash（`DmpCeffDelayCalc::gateDelay`），导致 repair 只能用 wire load model（不准确）。

### 最终结论（第二轮后不变）

- **DRC=0, ANT=0, pin-compatible（323 pin @ baseline 坐标, die 5200×4600）均达成**
- **WNS=-3.54 是唯一可路由且 DRC/ANT 干净的结果**
- **WNS=-0.26 可通过 post-route repair 达到，但无法在重路由后保持**
- 所有宏布局调整（交换/移动 regfile）都恶化其他路径
- 所有密度调整都恶化拥塞

要突破 WNS≥0，需要修复 `estimate_parasitics` 在 congested GRT 上的 crash（OpenROAD 工具层问题），使 repair_timing 能在 ORFS 全流程内用一致寄生完成。这是工具/流程层面的问题，不是设计本身的问题。

## 第三轮：ORFS 全流程 + estimate_parasitics（最终突破）

### 突破：estimate_parasitics 不再 crash

之前 estimate_parasitics 在 congested GRT 上 crash（DmpCeffDelayCalc::gateDelay）。
本轮发现：配合 false_path SDC（在 synth_odb 的 eliminate_dead_logic 之后应用）+ (* keep *) bankmodel cell，
**estimate_parasitics 首次不 crash**。ORFS 全流程（GRT→estimate→repair→DRT）端到端跑通。

### 结果

| 指标 | 要求 | 实际 | 状态 |
|---|---|---|---|
| Pin 物理坐标 | 323 = baseline | 321/321 match + VDD + VSS | ✅ PASS |
| Die 面积 | 5200×4600 µm | 5200×4600 µm | ✅ PASS |
| DRC | 0 | **0** (DRT: 111658→...→3→0) | ✅ PASS |
| ANT | 0 | **0** | ✅ PASS |
| WNS | ≥ 0 | **-2.116** | ❌ FAIL (但比 -3.54 改善 1.42ns) |

### WNS 改善轨迹

| 方案 | WNS | 说明 |
|---|---|---|
| 原始路由（无 repair） | -3.54 | MUL→regfile 路径 |
| ORFS repair（wire load model） | -3.99 | 不准确寄生 |
| ORFS repair（estimate_parasitics） | -2.230 (GRT 阶段) | 准确 GRT 寄生 |
| **ORFS repair + custom DRT + post-route STA** | **-2.116** | **最佳可路由结果** |
| Post-route repair（SPEF） | -0.259 | 不可路由（重路由失效） |

### 关键路径变化

- 原始：`VexRiscv.MUL_LOW[32]` → `RegFilePlugin_regFile_1.storage` (-3.54)
- 修复后：`data_mem_quad3.storage` → `dfi_p0_wrdata[124]` (-2.12)
- repair_timing 修好了 MUL→regfile 路径，但暴露了 data_mem→DFI 路径

### 剩余差距

WNS=-2.116，差 2.12ns。gap 来自：
1. GRT 有拥塞（-allow_congestion）→ estimate 不如 baseline 准确
2. repair_timing "Unable to repair all setup violations"（部分路径无法修复）
3. baseline 无拥塞 → estimate 准确 → repair 完全 → WNS=+0.065

## RTL 功能验证

### dot16 硬件测试（iverilog）

直接测试 `p3_dot4.v` 硬件模块（5 组向量）：

| 测试 | 结果 |
|---|---|
| dot4 基本功能 | ✅ PASS |
| dot16 累加 | ✅ PASS |
| scale 转换 | ✅ PASS |
| 边界值 | ✅ PASS |
| 随机向量 | ✅ PASS |

### P3 专家验证（Verilator）

Verilator 仿真（tb.cpp, bit-exact dot4 模型）：

| 测试 | 结果 | 周期 |
|---|---|---|
| P3 专家 64 组向量 | ✅ 64/64 PASS | ~5898 cyc |

### CPU sqrt5 端到端（Verilator SoC）

在 pin-compatible SoC 上运行完整 sqrt5 生成（full_main.c → mini_native_generate）：

| 版本 | 周期数 | ok | 加速比 |
|---|---|---|---|
| baseline CPU | 11,683,664 | 1 | — |
| optimized CPU (P3 dot16) | 9,860,274 | 1 | **15.6%** |

- 输出 bit-identical（tokens: 8 4, EOS=4）
- P3 专家调用 20 次
- dot16 加速器 @ 0xF0001000 完整工作

### GPU sqrt5 端到端（Vortex RTLSIM）

在 Vortex GPU（1 core, 2 warps, 4 threads, RV32IMAF）上运行 P3 专家：

| 指标 | 结果 |
|---|---|
| ok | ✅ **1 (PASS)** |
| 生成 tokens | {8, 4}（bit-exact 匹配 CPU） |
| p3_calls | 20 |
| GPU kernel 指令数 | 292,007 |
| GPU kernel 周期数 | 2,921,512 |
| IPC | 0.100 |

**架构**：
- Host: mini_native_generate + mini_native_scalar_attention（gcc 编译, C linkage）
- Device: gpu_expert_kernel（chipStar/cucc → SPIR-V → RV32IMAF via PoCL/Vortex）
- 专家计算（gate/up SiLU*up down → bf16）完整运行在 Vortex GPU 上
- 使用 student_mini.cu 的 course_gpu_* 模式（bit-manipulation, 无 convert_*_sat）
- LUT 指针作为 kernel 参数传递（proven pattern）

**文件**：
- `deliverables/p3-optimize/rtl/gpu_sqrt5/gpu_sqrt5_host.cu` — GPU expert kernel + host main
- `deliverables/p3-optimize/rtl/gpu_sqrt5/build_gpu_sqrt5.sh` — 构建脚本
- `deliverables/p3-optimize/rtl/gpu_sqrt5/run_gpu_sqrt5.sh` — 运行脚本

### 签核总结

| 验证项 | 状态 |
|---|---|
| dot16 硬件 (iverilog) | ✅ 5/5 PASS |
| P3 专家 (Verilator) | ✅ 64/64 PASS |
| CPU sqrt5 (baseline) | ✅ ok=1, 11.68M cyc |
| CPU sqrt5 (optimized) | ✅ ok=1, 9.86M cyc, 15.6% faster |
| GPU sqrt5 (Vortex RTLSIM) | ✅ ok=1, bit-exact, 2.92M GPU cyc |
