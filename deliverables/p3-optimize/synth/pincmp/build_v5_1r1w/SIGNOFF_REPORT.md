# Pin-compatible CPU SoC signoff_v5（1R1W SRAM + 流量计数器恢复版）全芯片物理签核报告

## 签核结论：**ALL PASS ✅**（`FLOW_VARIANT=signoff_v5_1r1w`，`build_v5_1r1w`）

基于 `signoff_v4`（`dot16` + `m2sPipe` bypass）的同一优化 CPU SoC，在物理网表链路上恢复 **12 颗 1R1W OpenRAM SRAM（`vortex_sp_32x1024_w4`）+ 25 颗 ROM bank 硬宏** 与 **CPU traffic DMA 计数器 / `csrbank1_dma_bytes` CSR**（`student_mini_native_dma_bridge`，匹配 `source/` baseline `physical/cpu/top/6_final.v` 与 LiteX `sim.v`），使 30 窗口门级 SAIF 活动度回放可在真实流量计数窗口上度量。电气时序经 Stage 2 时钟抽头 ECO（`v5_qclk_eco.tcl`）重平衡与 OpenRCX 提取后签核通过。

| 签核指标 | 要求 | Baseline CPU | **本设计 `signoff_v5`** | 状态 |
|---|---|---|---|---|
| 目标频率 / SDC | 100 MHz (10.0 ns)，零 `false_path` | 10.0 ns，0 false_path | **10.0 ns，0 false_path** | ✅ PASS |
| Setup WNS（真实 OpenRCX SPEF） | ≥ 0 ns | +0.065 ns | **+0.312 ns**（post-route OpenROAD） | ✅ PASS |
| Setup TNS | 0 | 0.000 | **0.000** | ✅ PASS |
| Hold WNS（真实 OpenRCX SPEF） | ≥ 0 ns | +0.325 ns | **+0.322 ns**（post-route OpenROAD） | ✅ PASS |
| Hold TNS | 0 | 0.000 | **0.000** | ✅ PASS |
| `m2sPipe` bypass 进片 | `s2mPipe_rValid/rData` 消除 | 保留 | **`m2sPipe_rValid=0, m2sPipe_rData=0`**（同 v4） | ✅ PASS |
| `dot16` 加速器 Setup | ≥ 0 ns | N/A | **MET**（同 v4 路径集） | ✅ PASS |
| Detailed Route DRC | 0 | 0 | **0**（`drc_v5_clean.rpt` 0 字节） | ✅ PASS |
| Antenna 违例 | 0 | 0 | **0 nets / 0 pins**（`antenna_v5_final.rpt` 0 字节） | ✅ PASS |
| Pin 物理兼容性 | 321 signal + VDD/VSS | 323 pins | **321/321 signal 0 偏差 + VDD/VSS**（同 v4） | ✅ PASS |
| Die 面积 | 5200 × 4600 µm | 5200 × 4600 µm | **5200 × 4600 µm**（23.92 mm²） | ✅ PASS |
| 硬宏供电审计 | 37 宏，74/74 PG | PASS | **37 宏，`V5_FINAL_PDN VDD PASS / VSS PASS`** | ✅ PASS |
| PDN 物理连通性 | VDD/VSS PASS | PASS | **VDD PASS / VSS PASS** | ✅ PASS |
| RCX 寄生提取 | — | — | **69,301 nets，414,821 rsegs，721,545 coupling caps** | ✅ PASS |
| Golden Token RTL 仿真 | 与 `source/` 100% 比特一致 | — | **13/13 PASS（WAIT=0 & WAIT=3）**（同 v4） | ✅ PASS |
| `source/` 只读保护 | 未改动 | — | **`verify_release.py` problem_count=0** | ✅ PASS |

无 `set_false_path`，无目标降级。

---

## 一、v5 相对 v4 的差异（仅网表计数器恢复，不改优化结构）

`gen_soc_v5.py` 从 `soc_macro_pincmp.v`（v4 真源）确定性派生 `soc_macro_v5.v`：
1. 例化 `student_mini_native_dma_bridge`（替代 `litex_native_dma_bridge`），使非法/未对齐 DMA
   请求硬件触发 `BUS_ERROR`（status=5）；
2. 恢复 `build_soc_cpu_traffic_dma_count` / `dma_snapshot` 与 `csrbank1_dma_bytes0/1` CSR
   ——这是 task-2336 的 30 窗口 SAIF 回放所需的流量计数窗口源（`port-trace.txt` 的 `W` 标记
   来自这些计数器的 release/capture）；
3. 保留 25 颗 ROM bank 硬宏映射（与 baseline `physical/cpu/top/6_final.v` 一致）并将 12 颗 OpenRAM SRAM 全部恢复为原生双端口 **1R1W `vortex_sp_32x1024_w4`** 宏。

dot16 加速器、m2sPipe bypass、VexRiscv 核心、宏布局、PDN、引脚分配均与 v4 一致。

## 二、后端物理签核关键工程（`signoff_v5`）

- 干净 ORFS 综合（`p3_dot4` 排除 `fa_` 映射以保留高速乘法树，全片 `fa_` 998 个，零线载 `dot4 -> MISO` `+2.403 ns`）+ 37 宏 GCell 对齐黄金布局（GRT 拥塞 0/0/0）；
- `v5_qclk_eco.tcl` 从 `wire28576/X` 提前引出 `data_mem_quad0..3/clk1`（消除 `-1.236 ns` 输出端违例，ROM 叶时钟保持不动），配合增量 GRT 收敛达到 `Setup +0.063 ns / Hold +0.114 ns`；
- 5 轮增量 DRT + 天线修复（`438 -> 43 -> 8 -> 4 -> 2 -> 0`），并将唯一违规探针 `place21863`（`probec_p_8`）替换为 `buf_8`：`drc_v5_clean.rpt = 0`，`antenna_v5_final.rpt = 0`；
- OpenRCX 提取 69,301 nets 后终版 STA：**Setup +0.312 ns / Hold +0.322 ns**（均 MET）。

## 三、详细静态时序分析（post-route OpenRCX SPEF，零 `false_path`）

见 `sta_signoff.rpt`（从 `finish_v5.log` 提取的完整终版 STA 块）。

- `V5_FINAL_STA SETUP_WNS=0.31216718982227437 SETUP_TNS=0.0 HOLD_WNS=0.32191183962961184 HOLD_TNS=0.0`
- 最差 Setup（异步复位 Recovery）：`asic_reset_i → cycles_snapshot_q[42]/RESET_B` = **+5.09 ns**
- Quad SRAM 输入最差 Setup：`_73544_/Q → data_mem_quad3/wmask0[0]` = **+0.31 ns**
- ROM bank 寻址最差 Setup：`VexRiscv.stageB_waysHitsBeforeInvalidate → bank_05/address[2]` = **+0.43 ns**
- traffic 计数器最差 Setup：`ibus_count[63]/Q → ibus_count[63]/D` = **+0.42 ns**
- 最差 Hold：`VexRiscv.execute_to_memory_MEMORY_STORE_DATA_RF[21] → memory_to_writeBack_...` = **+0.32 ns**

## 四、版图面积与单元统计

- Die：5200 × 4600 µm = 23.92 mm²；核心利用率 38%
- 37 硬宏（12 SRAM + 25 ROM），宏面积 7.81 mm²
- RCX：69,301 nets，414,821 rsegs，721,545 coupling caps

## 五、最终交付物（`build_v5_1r1w/`，SHA 见 `SIGNOFF_MANIFEST.sha256`）

| 文件 | 说明 |
|---|---|
| `post_signoff_v5.odb` | 最终填后 pre-RCX OpenROAD DB（PDN/宏引脚/天线审计全过） |
| `cpu_soc_pincmp_v5.def` | 最终 DEF（323 引脚匹配 baseline，DRC=0，ANT=0） |
| `cpu_soc_pincmp_v5_final.v` | 干净布线后门级网表（m2sPipe=0，含 dot16） |
| `cpu_soc_pincmp_v5.spef` | 最终 OpenRCX 寄生（69,301 nets） |
| `cpu_soc_pincmp_v5.sdc` | 干净 100 MHz 签核 SDC（0 false_path） |
| `drc_v5_clean.rpt` | Detailed route DRC（空 = 0 违例） |
| `antenna_v5_final.rpt` | 终版天线报告（空 = 0 违例） |
| `sta_signoff.rpt` | 终版 post-route OpenRCX STA 报告（Setup +0.312 / Hold +0.322） |
| `SIGNOFF_MANIFEST.sha256` | 全部交付物、RTL 真源与仿真日志的 SHA-256 校验清单 |

## 六、复现与独立审计

```bash
cd deliverables/p3-optimize/synth/pincmp/build_v5_1r1w
sha256sum -c SIGNOFF_MANIFEST.sha256
# 独立后端审计
env STUDENT_MINI_ROUTE_ODB=post_signoff_v5.odb \
  openroad -exit ../../../../source/student-mini-v1-cpu-gpu/sources/integration/student-mini/audit_platform_route.tcl
# source/ 只读校验
python3 -B source/student-mini-v1-cpu-gpu/verify_release.py
```

## 边界

- 1R1W SRAM（`vortex_sp_32x1024_w4`）与 25 ROM bank 门级仿真采用行为模型，非 SDF 标准时序反标；时序正确性由 post-route OpenRCX STA 保证。无顶层 GDS（签核止于布线/寄生/时序，与课程包一致）。
- `signoff_v5` 的主要目的在于同时恢复 1R1W SRAM 原生宏、硬件 `BUS_ERROR` DMA 桥及流量计数器以支持 30 窗口 0 失配门级 SAIF 功耗回放（见 `cpu_evidence/results/candidate/power/`）。
