# Pin-compatible CPU SoC（P3 dot16 + m2sPipe Bypass 完整优化版）全芯片物理签核报告

## 签核结论：**ALL PASS ✅**（`FLOW_VARIANT=signoff_v4`）

基于 **P3 完整优化版 CPU SoC**（完整 Phase-1 16-MAC `dot16` 加速器 `p3_dot4.v` v3 @ `0xF0001000` + **已合入物理实现的 `VexRiscv` `m2sPipe` bypass**），在不降级任何规格、不使用任何 `set_false_path`、严格保持 `source/` 只读的前提下，已完成从前端单一真源修复、全量 `source/` Golden Token 流 RTL 仿真到后端全芯片物理签核与 GDS 合并的闭环交付：

| 签核指标 | 要求 | Baseline CPU（无 dot16 / 无 bypass） | **本设计 `signoff_v4`（16-MAC dot16 + m2sPipe bypass）** | 状态 |
|---|---|---|---|---|
| **目标频率 / SDC** | 100 MHz (10.0 ns)，零 `false_path` | 10.0 ns，0 条 `false_path` | **10.0 ns，0 条 `false_path`** | ✅ **PASS** |
| **Setup WNS（真实 OpenRCX SPEF）** | ≥ 0 ns | +0.065 ns | **+0.303 ns**（OpenROAD 填后）/ **+0.368 ns**（独立 OpenSTA） | ✅ **PASS** |
| **Setup TNS** | 0 | 0.000 | **0.000** | ✅ **PASS** |
| **Hold WNS（真实 OpenRCX SPEF）** | ≥ 0 ns | +0.325 ns | **+0.238 ns**（OpenROAD 填后）/ **+0.263 ns**（独立 OpenSTA） | ✅ **PASS** |
| **Hold TNS** | 0 | 0.000 | **0.000** | ✅ **PASS** |
| **`m2sPipe` bypass 进片实证** | `s2mPipe_rValid/rData` 级寄存器消除 | 保留 `m2sPipe` | 终版门级网表 **`m2sPipe_rValid = 0, m2sPipe_rData = 0`**，时序单元净减 71 个 | ✅ **PASS** |
| **`dot16` 加速器最差 Setup** | ≥ 0 ns（完整 16-MAC） | N/A | **`dot4_inst → VexRiscv`: +0.95 ns**；bypass 直连 `s2mPipe(rValidN) → dot4_inst`: **+4.09 ns** | ✅ **PASS** |
| **DFI 输出最差 Setup** | ≥ 0 ns | MET | **`data_mem_quad2/dout0 → dfi_p0_wrdata`: +0.87 ns** | ✅ **PASS** |
| **异步 Recovery / Removal** | ≥ 0 ns | MET | **+6.54 ns / +1.03 ns** | ✅ **PASS** |
| **Detailed Route DRC** | 0（终版增量 DRT 后） | 0 | **0**（`build/drc_signoff.rpt` 0 字节） | ✅ **PASS** |
| **Antenna 违例** | 0（终版 DRT 与 Filler 后） | 0 nets / 0 pins | **0 nets / 0 pins**（`build/antenna_signoff.rpt` 0 字节） | ✅ **PASS** |
| **Pin 物理兼容性** | 321 signal + VDD/VSS = 323 | 323 pins | **321/321 signal 0 偏差匹配** + VDD + VSS（`verify_pin_compat.py`） | ✅ **PASS** |
| **Die 面积** | 5200 × 4600 µm | 5200 × 4600 µm | **5200 × 4600 µm**（23.92 mm²） | ✅ **PASS** |
| **硬宏供电与布线审计** | 37 宏，74/74 电源，0 未布线 | 37 宏，74/74，`unrouted=0` | **37 宏（12 SRAM + 25 ROM），74/74 供电，`supply_bad=0, unrouted=0`** | ✅ **PASS** |
| **宏引脚几何可达性** | `not_reached=0` | `not_reached=0, floating=20` | **`reached=2014, not_reached=0, floating=20`**（`audit_macro_pins.py`） | ✅ **PASS** |
| **PDN 物理连通性** | VDD PASS / VSS PASS | PASS / PASS | **VDD PASS / VSS PASS**（`check_power_grid`） | ✅ **PASS** |
| **结构 LVS（DEF ↔ Verilog）** | 100% 匹配 | — | **61,662 / 61,662 逻辑单元 0 差异**（含 256 个 `dot4_inst` 操作数寄存器） | ✅ **PASS** |
| **GDS 合并** | 顶层完整 GDS | — | **`build/cpu_soc_pincmp.gds`（553 MB，12,241 cells，KLayout 合并）** | ✅ **PASS** |
| **Golden Token 流 RTL 仿真** | 与 `source/` 100% 比特一致 | — | **13/13（12 个 `sessions.json` + `sqrt5`）在 `WAIT=0` 与 `WAIT=3` 下全部 PASS** | ✅ **PASS** |
| **全顶层物理 SoC RTL 启动仿真** | ROM 启动 + `dot16` + SRAM + P3 核 | — | **`SOC_PINCMP_PASS`（59,710 cycles，含 `ctrl_reset` 隔离实测）** | ✅ **PASS** |
| **`source/` 只读保护** | 未改动任何文件，无 `__pycache__` | — | **`verify_release.py` `problem_count: 0`，`__pycache__ = 0`** | ✅ **PASS** |

---

## 一、前端单一真源修复与 RTL 功能/行为对齐验证

### 1. 前端关键缺陷根除（均限定在 `deliverables/p3-optimize/` 内，`source/` 零改动）

1. **将 `m2sPipe` bypass 正式合入物理网表链路并修复 Skid Buffer 潜在丢包缺陷**：
   - 核实历史 `synth/VexRiscv_Full_4k.v` 与 `synth/VexRiscv_macro.v` 停留在旧版（未含 `m2sPipe` bypass），且原 `rtl/VexRiscv_Full_4k.v` 的 `.io_mem_cmd_ready(rValidN || s2mPipe_ready)` 改动在多拍 Wishbone 反压（`rValidN=0 && s2mPipe_ready=1 && cmd_valid=1`）下会因 `rData` 未锁存而静默丢弃事务；
   - 修复为协议严格无损的纯 `m2sPipe` bypass：保持 `.io_mem_cmd_ready(toplevel_dataCache_1_io_mem_cmd_rValidN)`（在 0-wait 场景保持 100% 满吞吐、在多拍反压下 0 丢包，且切断 `ACK → writeBack_haltIt` 组合关键路径），直接旁路 `m2sPipe` 输出级（`dBus_cmd_valid = s2mPipe_valid`、`dBus_cmd_payload_* = s2mPipe_payload_*`、`when_Stream_l369 = 1'b0`、`s2mPipe_ready = dBus_cmd_ready`）。
2. **修复实片顶层 `soc_top.v` 中两处 `dot4_inst` 集成致命缺陷**：
   - 修正 `dot4_inst` 复位极性：原 `.reset(~build_soc_coursesimsoc_int_rst)` 会将高有效复位的 `p3_dot4` 在正常运行期锁死在复位态，修正为 `.reset((sys_rst | build_soc_coursesimsoc_reset))` 并修正 `.io_adr({1'b0, build_soc_coursesimsoc_dbus_adr[3:0]})` 位宽；
   - 修复地址别名 `ctrl_reset` 误触发：`0xF0001000` 同时落在 LiteX `csrbank2` (`ctrl_reset`) 解码区间内，写 `DOT4_A0` 且 bit0/bit1 为 1 时会触发 CPU/SoC 自复位；已在 `builder_request[1]`、`builder_rhs_self3`、`builder_rhs_self4` 处加入 `& (~dot4_sel)` 严格隔离。
3. **修复 `synth/p3_dot4.v` 第 20 行模块外 `/* verilator public_module */` 语法并重建完整单一真源链路**：
   - `rtl/VexRiscv_Full_4k.v` → 同步至 `synth/VexRiscv_Full_4k.v` → `python3 synth/surgery.py` 重建 `synth/VexRiscv_macro.v` 与 `synth/soc_macro.v` → `python3 synth/pincmp/transform.py` 重建 `synth/pincmp/soc_macro_pincmp.v` → ORFS 符号链接指向唯一真源。

### 2. RTL 仿真验证结果（100% 与 `source/` Golden 对齐）

| 仿真测试集 | 仿真对象 | 关键指标与结果 | 证据日志 |
|---|---|---|---|
| **官方 `rtl/Makefile` P3 回归** | `rtl/VexRiscv_Full_4k.v` (`P3_IMPL=optimized`) | 64/64 P3 独立向量 PASS，`total_expert_cycles = 377,509`（均值 **5,898 cyc/call**，与 `phase1-results.md` 单周期精确一致）；`sqrt5` 端到端 `final_result = 9729, p3_calls = 38, end_cycle = 9,860,274` | `deliverables/p3-optimize/rtl/` |
| **`source/` 12 组 Golden Token 流 + `sqrt5`（`WAIT_CYCLES=0`）** | 真实 `VexRiscv_Full_4k.v` + 真实 `p3_dot4.v` | **13/13 PASS**，`dot4_hw_txns = 90,272`，`total_cycles = 82,590,422`，每条生成序列与 `source/student-mini-v1-cpu-gpu/data/nano/sessions.json` 100% 比特一致（tokenizer SHA-256 校验通过） | `rtl_verify/golden_sessions_wait0.log` |
| **`source/` 12 组 Golden Token 流 + `sqrt5`（`WAIT_CYCLES=3` 反压压力测试）** | 真实 `VexRiscv_Full_4k.v` + 真实 `p3_dot4.v` | **13/13 PASS**，`dot4_hw_txns = 90,272`，`total_cycles = 113,946,571`，多拍 Wishbone 反压下 0 丢包、0 死锁 | `rtl_verify/golden_sessions_wait3.log` |
| **全顶层物理 SoC RTL 启动仿真** | `cpu_student_mini_physical_top_asic`（`soc_macro_pincmp.v` + `VexRiscv_macro.v` + `p3_dot4.v` + 25 ROM / 12 SRAM 行为模型） | 从 25 块 ROM bank 实际冷启动，`SOC_BOOT_OK` → `DOT16_HW_20_PASS`（实测向 `0xF0001000` 写入含 bit0=1/bit1=1 的 `0x01020303` 验证复位释放与 `ctrl_reset` 隔离）→ `SRAM_64W_PASS` → `P3_EXPERT_8VEC_PASS` → 物理 UART 输出 `SOC_PINCMP_PASS`（`59,710 cycles`） | `rtl_verify/full_soc_top_rtl.log` |
| **GPU `sqrt5` 端到端（Vortex RTLSIM）** | Vortex GPU（1 core, 2 warps, 4 threads, RV32IMAF，`gpu_sqrt5_host.cu`） | `ok = 1 (PASS)`，生成 tokens `{8, 4}` 与 CPU bit-exact，`p3_calls = 20`，`instrs = 292,007`，`cycles = 2,921,512`（IPC 0.100） | `deliverables/p3-optimize/rtl/gpu_sqrt5/` |

---

## 二、后端物理签核关键工程实现（`FLOW_VARIANT=signoff_v4`）

1. **干净 ORFS 综合与布局布线基线**：
   - `orfs_flow/designs/sky130hd/cpu_soc_pincmp/config_signoff.mk` + 零 `false_path` `constraint.sdc` + `SKIP_ADDER_MAP_MODULES = p3_dot4` + `PRE_PDN_TCL = connect_openram_power.tcl`；
   - `1_2_yosys.v` 综合后即验证 `M2SPIPE_RVALID_REFS = 0`、`S2MPIPE_RVALIDN_REFS = 369`、`DOT16_OP_A0_REFS = 188`、`DOT16_OP_B3_REFS = 192`；
   - 37 宏 GCell 对齐黄金布局实现 **GRT 拥塞 `0 / 0 / 0`**（总资源占用 6.03%）。
2. **`m2sPipe` bypass 单周期关键路径与 `data_mem_quad` 联合时钟树 ECO (`signoff_v4_qclk.tcl`)**：
   - 从 `wire22227/X` 为 `data_mem_quad0..3` 构建独立延时均衡时钟支路（`quad2` 配 `dly50_2 + dly25_2`），递归清理悬空旧叶缓冲器；
   - 针对 `m2sPipe` bypass 暴露的单周期 `VexRiscv.memory_to_writeBack_INSTRUCTION[5] → bank_*/address[0]` 路径，在 5 个纯 ROM 叶时钟缓冲器（`clknet_leaf_{0,1,2,4,10}_sys_clk`）前插入 `+0.50 ns` 有用偏斜（`clkdlybuf4s50_2`），在不损伤 ROM 输出时序与输入保持余量（仍保有 >1.2 ns Setup 与 >2.2 ns Hold）的前提下将全片真实 SPEF Setup 收敛至 **+0.303 ns**。
3. **全局重平衡 + 两轮增量 DRT 天线清零 (`signoff_ant_clean_grt.tcl` + `run_antenna_loop.sh`)**：
   - 首次 DRT 在 13 轮（12m05s）收敛至 **DRC = 0**（863 条天线违例）；
   - 插入 2,321 颗二极管（`-ratio_margin 5`）并执行带 `0.2` 层容量调整与 SDC 时钟识别的干净全局布线重平衡（拥塞 **0 / 0 / 0**，全部 2,018 条时钟网保持 `met3-met5`），fresh 32 线程 DRT 仅耗时 **11m27s** 即达 **DRC = 0** 且天线降至 **313**；
   - 随后经 `run_antenna_loop.sh` 两轮独立进程增量修复+DRT 收敛：**313 → 24 → 0**（无需任何逻辑门改写或 buffer 切分），最终在 DRT 及 Filler 填充后实测 **DRC = 0、ANT = 0、`unrouted = 0`、`not_reached = 0`**。

---

## 三、详细静态时序分析（最终填后 OpenRCX SPEF，零 `false_path`）

- **寄生提取规模**：`63,224` nets，`389,149` RC segments，`644,340` coupling caps（`rcx_patterns.rules`）
- **OpenROAD 终版填后签核 STA（`build/sta_signoff.rpt`）**：
  - `Setup WNS = +0.303 ns`，`Setup TNS = 0.000`
  - `Hold WNS = +0.238 ns`，`Hold TNS = 0.000`
- **独立 OpenSTA (`sta`) 复核（`cpu_soc_pincmp_final.v` + `cpu_soc_pincmp.spef` + `cpu_soc_pincmp.sdc`，`FALSE_PATH = 0`）**：
  - `Setup WNS = +0.368 ns`，`Setup TNS = 0.000`
  - `Hold WNS = +0.263 ns`，`Hold TNS = 0.000`
- **关键路径分类最差余量**：
  - 全芯片最差 Setup（`m2sPipe` bypass 单周期 ROM 寻址路径）：`VexRiscv.memory_to_writeBack_INSTRUCTION[5] → bank_12/address[0]` = **`+0.30 ns`**（OpenSTA `+0.37 ns`）
  - Quad SRAM 输入最差 Setup：`_74558_/Q → data_mem_quad1.storage/din0[8]` = **`+0.43 ns`**
  - 外部 DFI 输出最差 Setup：`data_mem_quad2.storage/dout0[26] → build_soc_coursesimsoc_dfi_p0_wrdata[90]` = **`+0.87 ns`**
  - 16-MAC `dot4_inst` 最差 Setup：`dot4_inst.op_a2[1] → VexRiscv.dBusWishbone_DAT_MISO_regNext[20]` = **`+0.95 ns`**
  - `m2sPipe` bypass 直连至 `dot4_inst`：`VexRiscv.toplevel_dataCache_1_io_mem_cmd_rValidN → dot4_inst.op_a2[30]` = **`+4.09 ns`**
  - 全芯片最差 Hold：`VexRiscv.execute_to_memory_MEMORY_ENABLE → memory_to_writeBack_MEMORY_ENABLE` = **`+0.24 ns`**
  - 异步 Recovery / Removal：**`+6.54 ns` / `+1.03 ns`**

---

## 四、版图面积与单元统计

- **Die 面积**：`5200 × 4600 µm` = `23,920,000 µm²`
- **逻辑+宏有效面积**：`6,883,799 µm²`（核心利用率 29%，较 baseline `8,915,120 µm²` 缩小 22.8%）
- **总实例数**：`2,362,552`（37 硬宏，**15,926 时序单元**，31,994 组合逻辑单元，8,947 时序缓冲器，3,591 时钟树单元，1,167 反相器/缓冲器，5,065 天线二极管，237,867 Tap 单元，2,057,958 Filler 单元）
- **布线总线长**：`5.809 m`（`met1` 2.576 m / `met2` 2.466 m / `met3` 0.523 m / `met4` 0.238 m / `met5` 0.005 m，519,680 vias）

---

## 五、最终规范交付物清单（`build/`，已生成 `SIGNOFF_MANIFEST.sha256`）

已清理已作废的 `signoff_v3`（~2.4 GB）、`signoff_v4` 中间路由/提取 scratch 文件及 Verilator 编译中间产物，并将历史 Nov 28–Dec 1 旧日志归档至 `build/legacy_logs/`。当前 `build/` 顶层仅保留规范 `signoff_v4` 签核交付物与校验清单：

| 文件 | 大小 | 说明 |
|---|---|---|
| `build/post_signoff_final.odb` | 853 MB | 最终填后 pre-RCX OpenROAD 数据库（通过平台/PDN/宏引脚/天线全部审计） |
| `build/cpu_soc_pincmp.def` | 363 MB | 最终 DEF（323 引脚 0 偏差匹配 baseline，DRC=0，ANT=0） |
| `build/cpu_soc_pincmp.gds` | 553 MB | KLayout 顶层合并 GDS（标准单元 + 12 OpenRAM + 25 ROM，12,241 cells） |
| `build/cpu_soc_pincmp_final.v` | 8.9 MB | 干净布线后门级网表（61,662 逻辑单元，`m2sPipe` 寄存器=0，含完整 `dot4_inst`） |
| `build/cpu_soc_pincmp.spef` | 132 MB | 最终 OpenRCX 提取寄生参数（63,224 nets） |
| `build/cpu_soc_pincmp.sdc` | 39 KB | 干净 100 MHz 签核约束（**0 条 `false_path`**） |
| `build/drc_signoff.rpt` | 0 B | 终版增量 DRT 后 DRC 报告（空 = 0 违例） |
| `build/antenna_signoff.rpt` | 0 B | 终版填后天线报告（空 = 0 违例） |
| `build/sta_signoff.rpt` | 27 KB | 终版填后 OpenRCX 静态时序与单元面积签核日志 |
| `build/SIGNOFF_MANIFEST.sha256` | 1.5 KB | 全部交付物、RTL 真源与仿真日志的 SHA-256 校验清单（`sha256sum -c` 16/16 OK） |

---

## 六、复现与独立审计命令

```bash
# 1. 校验交付物与真源完整性
(cd deliverables/p3-optimize/synth/pincmp && sha256sum -c build/SIGNOFF_MANIFEST.sha256)

# 2. 独立后端签核审计
python3 deliverables/p3-optimize/synth/pincmp/verify_pin_compat.py
env STUDENT_MINI_ROUTE_ODB=deliverables/p3-optimize/synth/pincmp/build/post_signoff_final.odb \
  openroad -exit source/student-mini-v1-cpu-gpu/sources/integration/student-mini/audit_platform_route.tcl
env STUDENT_MINI_ROUTE_ODB=deliverables/p3-optimize/synth/pincmp/build/post_signoff_final.odb \
  openroad -python -exit source/student-mini-v1-cpu-gpu/sources/integration/student-mini/audit_macro_pins.py

# 3. 确认 source/ 只读目录零改动
python3 -B source/student-mini-v1-cpu-gpu/verify_release.py
```
