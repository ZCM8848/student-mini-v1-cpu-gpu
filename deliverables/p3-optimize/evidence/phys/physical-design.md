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

## 产出（`evidence/phys/`）

| 文件 | 大小 | 内容 |
|---|---:|---|
| `p3_dot4.gds` | 1.13 MB | GDSII 版图（含 sky130 标准单元几何，"All LEF cells have matching GDS cells"） |
| `p3_dot4.def` | 871 KB | 版图 DEF（4982 components, 78 pins, 1542 nets + 2 special nets） |
| `p3_dot4.spef` | 1.14 MB | 寄生参数 SPEF（用于最终 STA） |
| `route_drc.rpt` | 0 B | detailed_route DRC 报告（空 = 0 违例） |
| `backend.log` | 147 KB | 完整后端日志（floorplan→route→STA 全程） |

## 时序签核

最终 STA（含布线后寄生 SPEF，100 MHz）：
```
Startpoint: op_b[24]$_SDFFE_PP0P_ (flop, clk)
Endpoint:   io_dat_miso[*] (output, clk)   Path Type: max
  ... 点积加法树（fa_1/ha_1 链） ...
  data arrival time  = 6.0 ns   (clock network delay 0.53 + 数据路径 ~5.5)
  data required time = 10.0 ns  (10 ns period − 2 ns input delay − 2 ns output delay)
  slack (MET)        = +0.26 ns
WNS = +0.26 ns (max)   TNS = 0.00   → 无时序违例
```

与综合级 STA（`evidence/dot4-sta.log`，slack +3.09 ns）相比，布线后含寄生寄生最差
slack 收紧到 +0.26 ns —— 仍 MET，100 MHz 无违例。

## 边界

- 物理设计对象是优化后 P3 版本**新增的电路** `p3_dot4`（CPU 紧耦合点积寄存器）。
  VexRiscv 核心本身已在 `source/` 发布包中物理签核（`physical/cpu/top`，SKY130HD 100 MHz，
  SPEC.json gate `cpu-physical=PASS`），未改。
- 流程为 ORFS/yosys + 自定义 OpenROAD 后端脚本；RTL 综合 + 全后端（floorplan/PDN/
  place/CTS/route/filler/RCX/STA）+ GDS 合并。detailed_route DRC 0 违例。
- 时序为布线后含寄生 STA（SPEF），100 MHz，setup/hold 均 MET。不是 sign-off 级
  antenna/金属密度/DRC 全检（route_drc.rpt 为 TritonRoute DRC，0 违例）。
- `source/` 未修改；后端产物在工作区 `evidence/phys/`。
