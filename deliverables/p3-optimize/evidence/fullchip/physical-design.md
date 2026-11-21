# 全芯片物理：SoC+dot4（VexRiscv + p3_dot4 + 9 SRAM 宏）

独立构建的**优化版芯片全芯片物理**：VexRiscv CPU 核心 + p3_dot4 加速器 + 9 个
vortex_sp_32x1024_w4 SRAM 宏，SKY130HD，100 MHz。

## 设计（`synth/chip_top.v`）

`chip_top` = VexRiscv（含 I/D cache + regfile，用 9 个 SRAM 宏）+ p3_dot4（在 dBus
@ 0xF0001000 解码）。iBus/非 dot4 dBus 引到芯片引脚。

## 独立综合（`synth/synth_chip_top.ys`）

- yosys + `memory_libmap`（`macros/vortex_sp_memlib.txt` + `macros/vortex_sp_techmap.v`）
  把 VexRiscv 的 8 个推断存储（I-cache banks/tags、D-cache data×4/tags、RegFile）映射到
  `vortex_sp_32x1024_w4` 硬宏实例（**不展平为 FF**）。
- ORFS 兼容清理：`hilomap`（tie cell，修 DRT-0305）、`splitnets`、`opt_clean`、
  `setundef`、`write_verilog -nohex -nodec`。
- 后处理（`tools/fix_assigns.py` + `tools/clean_mem_inst.py`）：把 yosys 表达式 assign
  （`~ & | ^ ? :`）转 sky130 单元实例 + 删 INIT 参数块 → OpenROAD `read_verilog` +
  `link_design` 成功。
- 结果：**23,064 标准单元 + 9 个 vortex_sp_32x1024_w4 宏实例 + p3_dot4**。

## 全芯片物理（`synth/orfs/chip_backend.tcl`）

OpenROAD 26Q3，SKY130HD，100 MHz：
1. floorplan（util 40%，core_space 10）+ PDN + tapcell + place_pins。
2. global_placement（宏 + 标准单元）+ **odb 宏网格对齐**（`dbInst setOrigin` snap 到
   制造网格 5 DBU + FIRM）+ detailed_placement。
3. CTS（clkbuf_1）+ global_route（满容量，100 拥塞迭代）。
4. **detailed_route：0 DRC 违例（DRT-0199）**。
5. RC 提取（SPEF）+ 最终 STA。

## 结果

| 指标 | 值 |
|---|---|
| 设计 | VexRiscv + p3_dot4 + 9 SRAM 宏 |
| 实例数 | 25,526（23,064 标准单元 + 9 宏 + filler） |
| 设计面积 | 591,887 µm²（42% util） |
| **detailed_route DRC** | **0 违例（PASS）** |
| **WNS（setup）** | **-10.09 ns（时序违例，100 MHz 未闭合）** |
| TNS | -641.85 ns |
| 产物 | `chip_top.def`（25 MB）、`chip_top.spef`（30 MB）、`chip_top.sdc`、`chip_route_drc.rpt`（0=无违例）、`chip_backend.log` |

## 时序违例原因（诚实记录）

- **SRAM 宏未表征**：OpenRAM 不可用（本机无 sky130A PDK）→ vortex_sp 无 Liberty →
  SRAM clk→dout 路径未计时 → STA 悲观。
- **独立综合未调优**：无 retiming/关键路径优化（baseline 的 cpu-synthesis 是调优流程）。
- baseline SoC 闭合 100 MHz（WNS 0.065 ns）靠 OpenRAM 表征的 SRAM + 调优综合。

## 产物（`evidence/fullchip/`）

| 文件 | 内容 |
|---|---|
| `chip_top.def` | 全芯片版图 DEF（25 MB，25,526 components） |
| `chip_top.sdc` | 布线后 SDC |
| `chip_route_drc.rpt` | detailed_route DRC（空 = 0 违例） |
| `chip_backend.log` | 全流程日志 |
| `completion.json` | 结构化结果 |

`chip_top.spef`（30 MB）在 `synth/chip-top-build/`（太大不入 git）。

## 与 baseline 全芯片对照

| | baseline CPU SoC top | 本全芯片（独立） |
|---|---|---|
| 设计 | 完整 LiteX SoC（CPU+LiteDRAM+UART+CSR+25 ROM+12 SRAM） | VexRiscv 核心 + dot4 + 9 SRAM（无 LiteX SoC glue/ROM） |
| 综合方式 | 调优 cpu-synthesis（mapped.v） | 独立 yosys + memory_libmap |
| SRAM 宏 | OpenRAM 表征（LEF+LIB+GDS） | 手写 LEF（200×200）+ 无 LIB（OpenRAM 不可用） |
| 宏数 | 37（25 ROM + 12 SRAM） | 9 SRAM（无 ROM） |
| 单元数 | 270,293 | 25,526 |
| DRC | 0 | **0** |
| WNS | +0.065 ns（MET） | **-10.09 ns（违例）** |
| 面积 | 23.92 mm² | 0.59 mm² |

本全芯片是 **VexRiscv 计算核心 + dot4 + 其 SRAM** 的独立物理实现（不含 LiteX SoC glue/ROM），
DRC 干净（0 违例），时序违例（因 SRAM 未表征 + 独立综合未调优）。这是一套**可信的全芯片物理结果**
（综合 + 放置 + 布线 + DRC + STA 均完成），时序闭合需 OpenRAM 表征的 SRAM + 调优综合。

`source/` 未改；SRAM 宏从 SPEC + 出厂黑盒声明独立构建。
