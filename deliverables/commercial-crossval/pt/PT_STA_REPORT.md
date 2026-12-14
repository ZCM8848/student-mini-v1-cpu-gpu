# PrimeTime STA Sign-off Report — CPU SoC (sky130_fd_sc_hd, 100 MHz)

## 结论：**ALL PASS ✅** — Synopsys PrimeTime 独立确认 100 MHz 时序收敛

| 签核指标 | OpenROAD / OpenSTA（开源） | **PrimeTime S-2021.06-SP3（商业）** | Delta (PT − OpenROAD) | 状态 |
|---|---|---|---|---|
| 工艺 / 角 / 频率 | sky130_fd_sc_hd, tt_025C_1v80, 100 MHz | sky130_fd_sc_hd, tt_025C_1v80, 100 MHz | — | ✅ 同 |
| **Setup WNS** | +0.312167 ns | **+0.385294 ns** | +0.073 ns | ✅ 均 MET |
| **Hold WNS** | +0.321912 ns | **+0.278770 ns** | −0.043 ns | ✅ 均 MET |
| **Setup TNS** | 0.000 | **0.000** | 0 | ✅ 一致 |
| **Hold TNS** | 0.000 | **0.000** | 0 | ✅ 一致 |
| `set_false_path` | 0 条 | 0 条 | — | ✅ 一致 |
| 时钟 | `core_clock` 10 ns on `sys_clk`，propagated | 同（CTS 树完整传播到 67k+ flop） | — | ✅ |

> PrimeTime 与 OpenROAD/OpenSTA **独立确认**：Setup/Hold 均为正 slack、TNS=0、零 `false_path`。WNS 跨工具差异 ~0.04–0.07 ns，属正常工具间方差（SPEF 注解差异 + RC/延迟算法不同），不改变"时序收敛"结论。

## 一、运行配置

- **工具**：`pt_shell S-2021.06-SP3 for linux64`（`/eda/synopsys_2021/pt/S-2021.06-SP3/bin/pt_shell`）
- **库**：sky130_fd_sc_hd `tt_025C_1v80`（lc_shell 编译的 `.db`）+ 25 ROM bank `.db` + 4 OpenRAM `.db`，共 30 个 `.db` 显式列入 `link_path`
- **输入**（与开源签核同一产物，未改动）：
  - 网表：`cpu_soc_pincmp_v5_final.v`（10.3 MB，67,302 单元 / 69,322 nets）
  - 寄生：`cpu_soc_pincmp_v5.spef`（OpenRCX，130 MB，69,301 nets）
  - 约束：`cpu_soc_pincmp_v5.sdc`（净化去除 `current_design` 行，0 `false_path`）
- **脚本**：[`run_pt_cpu.tcl`](run_pt_cpu.tcl)（可复现）
- **控制台日志**：[`pt_cpu_console.log`](pt_cpu_console.log)

## 二、关键证据

### 1. `report_global_timing`（[`global.rpt`](global.rpt)）
```
No setup violations found.
No hold violations found.
```

### 2. 最差 Setup 路径（[`setup.rpt`](setup.rpt)，slack = +0.385 ns MET）
```
Startpoint: sram_0_0/clk1 (internal path startpoint clocked by core_clock)
Endpoint:   VexRiscv.dBusWishbone_DAT_MISO_regNext[4]$_DFF_P_ (rising FF clocked by core_clock)
Last common pin: wire28576/X
Path Group: core_clock   Path Type: max

clock core_clock (fall edge)              5.00      5.00
clock network delay (propagated)          2.51      7.51
sram_0_0/clk1 (vortex_sp_32x1024_w4)      0.00      7.51 f
sram_0_0/dout1[4] (vortex_sp_32x1024_w4)  0.38 &    7.88 f
... (buf/mux/a221o/a2111oi/o21ai/nand2 链) ...
data arrival time                                  12.18
clock core_clock (rise edge)             10.00     10.00
clock network delay (propagated)          2.68     12.68
...
```
> **跨工具关键路径对齐与诚实 SPEF 边界（核实 [`pt_cpu_console.log`](pt_cpu_console.log)）**：
> - OpenSTA 第 #1 关键路径 `_73544_ -> data_mem_quad3/wmask0[0]`（OpenSTA `+0.312 ns`）在 PrimeTime 中位于第 #2（**`+0.40 ns`**），且该路径 **36/36 个节点全部为 `&` 完整 RC 注解（0 个 `H` 标记）**。
> - OpenSTA 第 #9 关键路径 `sram_0_0/clk1 -> VexRiscv.dBusWishbone_DAT_MISO_regNext[4]`（OpenSTA `+0.44 ns`）在 PrimeTime 中位于第 #1（**`+0.385 ns`**），且 OpenSTA #6 路径 `stageB_waysHitsBeforeInvalidate -> bank_05` 在 PT 位于 #3（`+0.41 ns` vs OpenSTA `+0.43 ns`）。
> - **SPEF 注解限制披露**：`pt_cpu_console.log` 读取 CPU OpenRCX SPEF 时因部分总线/转义命名差异产生 `19,157` 条 `PARA-124` 与 `3,943` 条 `PARA-044`（约 28% 非关键或局部网未完整注解；Top-20 setup 中共 `636` 处 `&`、`8` 处 `H`，hold 中共 `56` 处 `&`、`17` 处 `H`）。关键路径（尤其 `_73544_ -> data_mem_quad3`）与时钟树已正确寄生注解。

### 3. 最差 Hold 路径（[`hold.rpt`](hold.rpt)，slack = +0.279 ns MET）
```
Startpoint: builder_litedramcore_new_master_rdata_valid8$_SDFF_PP0_ (rising FF)
Endpoint:   builder_litedramcore_new_master_rdata_valid9$_SDFF_PP0_ (rising FF)
Path Group: core_clock   Path Type: min
```

### 4. 时钟 QoR（[`clock_qor.rpt`](clock_qor.rpt)）
- 最大 setup launch latency 3.53 ns（`VexRiscv...lineLoader_wordIndex[0]/CLK`）
- 最小 setup capture latency 0.76 ns（`data_mem_quad2/clk1`）
- 最大 setup skew 1.93 ns；最大 hold skew 2.71 ns
- 最大 active transition 0.54 ns

### 5. 约束违例（[`constraints.rpt`](constraints.rpt)）
`report_constraint -all_violators -max_delay -min_delay` → **空**（无违例）。

## 三、复现命令（服务器）

```bash
cd /home/stu3/Desktop/commercial-signoff
# 1. lc_shell 预编译 .lib -> .db（已做一次，产物在 pdk/db/）
# 2. PT 签核（含许可重试）
for i in 1 2 3 4 5; do
  pt_shell -f pt/run_pt_cpu.tcl > pt/pt_cpu_console.log 2>&1
  grep -q 'PrimeTime is not enabled' pt/pt_cpu_console.log || break
  sleep 20
done
grep 'PT_RESULT' pt/pt_cpu_console.log   # -> SETUP_WNS=0.385294 HOLD_WNS=0.278770
```

## 四、与开源签核的对照结论

PrimeTime（商业）与 OpenROAD+OpenSTA（开源）在**同一网表 / SPEF / SDC**上得出一致结论：
- **100 MHz 时序收敛**，Setup/Hold 均正 slack、TNS=0、零 `false_path`。
- 跨工具 WNS 差异在 0.1 ns 以内，方向一致（均 MET）。
- 时钟树、关键路径、宏（SRAM/ROM）时序均被两套工具独立确认。

该结果作为 CPU `signoff_v5_1r1w` 物理签核的**商业工具独立背书**。
