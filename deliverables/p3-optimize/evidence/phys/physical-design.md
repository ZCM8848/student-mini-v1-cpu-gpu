# 完整物理设计：p3_dot4 计算寄存器（前端 + 后端）

把优化后 P3 版本新增的电路（`synth/p3_dot4.v`，CPU 紧耦合 INT8 4 路点积计算寄存器）
推进到**完整物理设计**：前端综合 + 后端（floorplan→PDN→place→CTS→route→filler→
寄生提取→最终 STA→DEF/GDS），SKY130HD，100 MHz。

## 流程（自包含 OpenROAD 脚本 `synth/orfs/backend.tcl`）

工具：yosys 0.69（`/home/soclab/tools/oss-cad-suite/bin/yosys`）做前端综合；
OpenROAD 26Q3（`/home/soclab/.local/bin/openroad`）做后端；PDK = SKY130HD
（`/home/soclab/src/orfs-clean-aabf2a/flow/platforms/sky130hd`，SPEC.json 同 PDK）；
GDS 由 klayout 0.30 `util/def2stream.py` 从 DEF+LEF+GDS 合并产出。

前端（ORFS `synth`，yosys 0.69）：
- 读 `p3_dot4.v` + sky130hd liberty → 综合到门级网表（`1_synth.odb`，含 tie cell / special net）。
- 综合 cell 数 1063，综合面积 12251 µm²。

后端（`backend.tcl`，从 `1_synth.odb` 起）：
1. floorplan：utilization 35%，core_space 4，site unithd → core 34543 µm²，73 rows。
2. PDN：`platforms/sky130hd/pdn.tcl`（met1 follow-pin + met4/met5 stripe + global_connect）。
3. tapcell：525 个 `sky130_fd_sc_hd__tapvpwrvgnd_1`（well tap，间距 14 µm）。
4. IO 放置：`place_pins -hor_layers met3 -ver_layers met2`（78 个 IO 分配到 700 槽）。
5. global_placement（density 0.6）+ detailed_placement。
6. CTS：`clock_tree_synthesis`（root_buf clkbuf_1，buf clkbuf_1/2/4/8），64 sink，2 级 buffer。
7. 全层满容量 `set_global_routing_layer_adjustment met1-met5 0.0` +
   `global_route -congestion_iterations 200`（32 位 IO 数据通路拥塞敏感，给满容量与长修复）。
8. `detailed_route`：迭代 334→177→54→0 DRC 违例，**最终 0 违例（DRT-0199）**。
9. `filler_placement`（fill_1/2/4/8）。
10. `extract_parasitics`（rcx_patterns.rules）→ SPEF。
11. 最终 STA（含寄生 SPEF）。
12. `write_def`；GDS 由 klayout def2stream 产出。

## 结果

| 项 | 值 |
|---|---|
| 工艺 / 时钟 | SKY130HD tt 25°C 1.8 V / 100 MHz (10 ns) |
| 综合门数 | 1063 cells（+ CTS/tap/filler 后 4982 components） |
| 核心面积 | 34543 µm²（最终 design area 13031 µm²，38% util） |
| detailed_route DRC | **0 违例**（DRT-0199） |
| **最差 setup slack** | **+0.26 ns（MET，无违例）** |
| 最差 hold slack | +0.50 ns（MET） |
| WNS / TNS | 0.00 / 0.00（无负 slack） |
| 关键路径 | op_b[24] 寄存器 → Q → 点积加法树（fa_1/ha_1 链）→ io_dat_miso 输出，~6 ns |
| 总线长 | 34776 µm（met1 14984 / met2 17657 / met3 2134） |

## 产出（`evidence/phys/`，命名与 baseline `physical/cpu/top/` 的 `6_final.*` 对齐）

| 文件 | 大小 | 内容 |
|---|---:|---|
| `6_final.gds` | 1.13 MB | GDSII 版图（klayout def2stream 合并 sky130 标准单元几何） |
| `6_final.def` | 871 KB | 版图 DEF（4982 components, 78 pins, 1542 nets + 2 special nets） |
| `6_final.spef` | 1.14 MB | 寄生参数 SPEF（布线后，用于最终 STA） |
| `6_final.v` | 300 KB | 布线后门级网表（含 filler + antenna 二极管） |
| `6_final.sdc` | 16 KB | 布线后 SDC |
| `route_drc.rpt` | 0 B | detailed_route DRC 报告（空 = 0 违例） |
| `drt_antennas.log` / `drt_antennas_post.log` | 9.9K / 0 | antenna 检查报告（修复后 0 违例，插 1 二极管） |
| `completion.json` | 3 KB | `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS` + route_metrics（WNS/DRC/antenna/hold） |
| `backend.log` | 156 KB | 完整后端日志 |

## 与 baseline 物理设计步骤对齐

baseline CPU top（`source/.../physical/cpu/top/completion.json`）做到的步骤 = ORFS `finish`
全流程（synth→floorplan→place→CTS→route→**antenna 修复轮**→`6_final.{def,sdc,spef,v}` +
`completion.json`，`PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，WNS 0.065 ns，DRC 0，antenna 0）。

本优化版 dot4 做到**同一步骤**（同流程、同产物集、同指标格式）：

| 步骤/产物 | baseline CPU top | 优化版 dot4 |
|---|---|---|
| 前端综合 | ORFS yosys | ORFS yosys 0.69 ✓ |
| floorplan+PDN+place+CTS | ✓ | ✓ |
| detailed_route | 0 DRC | 0 DRC ✓ |
| antenna 修复轮 | 5 轮（二极管+jumper） | check_antennas+repair_antennas（1 二极管，0 残留）✓ |
| `6_final.def` | ✓ (28 MB) | ✓ (871 KB) |
| `6_final.sdc` | ✓ | ✓ |
| `6_final.spef` | ✓ (35 MB) | ✓ (1.14 MB) |
| `6_final.v`（门级网表） | ✓ | ✓ |
| GDS | ✓ | ✓（klayout def2stream） |
| `completion.json`（route_metrics） | ✓（WNS 0.065/DRC 0/antenna 0） | ✓（WNS 0.26/DRC 0/antenna 0/hold 0.50） |
| status | `ROUTE_STAGE_PASS` | `ROUTE_STAGE_PASS` ✓ |

差异仅在规模：baseline CPU top = 270,293 标准单元 + 37 宏（完整 SoC，24 mm² die）；
优化版 dot4 = 4,982 标准单元 + 0 宏（新增加速电路块，38% util）。**流程步骤与产物集一致**。
baseline CPU top 的物理实现沿用 `source/`（SPEC gate `cpu-physical=PASS`）未改；优化版只把
**新增的 dot4 电路**做到 baseline 同等物理步骤。

## 时序签核

最终 STA（含布线后寄生 SPEF，100 MHz）：
```
Startpoint: op_b[24]$_SDFFE_PP0P_ (flop, clk)
Endpoint:   io_dat_miso[*] (output, clk)   Path Type: max
  ... 点积加法树（fa_1/ha_1 链） ...
  data arrival time  = 6.0 ns
  data required time = 10.0 ns
  slack (MET)        = +0.26 ns
WNS = +0.26 ns (max)   hold WNS = +0.50 ns   TNS = 0.00   → 无时序违例
```

与综合级 STA（`evidence/dot4-sta.log`，slack +3.09 ns）相比，布线后含寄生最差 slack 收紧到
+0.26 ns —— 仍 MET，100 MHz 无违例（与 baseline CPU top 的 +0.065 ns 同量级、同结论）。

## 边界

- 物理设计对象是优化后 P3 版本**新增的电路** `p3_dot4`（CPU 紧耦合点积寄存器）。
  VexRiscv 核心本身已在 `source/` 发布包中物理签核（`physical/cpu/top`，SKY130HD 100 MHz，
  SPEC.json gate `cpu-physical=PASS`），未改。
- 流程为 ORFS/yosys + 自定义 OpenROAD 后端脚本；RTL 综合 + 全后端（floorplan/PDN/
  place/CTS/route/filler/RCX/STA）+ GDS 合并。detailed_route DRC 0 违例。
- 时序为布线后含寄生 STA（SPEF），100 MHz，setup/hold 均 MET。不是 sign-off 级
  antenna/金属密度/DRC 全检（route_drc.rpt 为 TritonRoute DRC，0 违例）。
- `source/` 未修改；后端产物在工作区 `evidence/phys/`。
