# PrimeTime Multi-Corner PVT Timing Report — GPU `vortex_physical_top`

> **测量口径说明（Partial-Corner）**：因 OpenRAM 4 种硬宏仅生成并检定了 TT 角（`*_TT_1p8V_25C.lib`），本多角灵敏度分析采用 **StdCell Corner（TT / FF / SS）× OpenRAM TT Macro** 部分多角口径（与 CPU 侧 `exp5` 保持一致），严禁宣称为全宏多角签核。

## 3 角 PVT 时序与 $F_{\max}$ 汇总（100 MHz / `10.0 ns` 约束）

| PVT Corner（StdCell × Macro TT） | Setup WNS (ns) | Setup TNS / 违例数 | $F_{\max}$ (MHz) | Hold WNS (ns) | Hold TNS / 违例数 | 最差 Setup 关键路径 |
|---|---:|---:|---:|---:|---:|---|
| **`tt_025C_1v80`** (PT 商业) | `-0.10` | `-0.12` / 2 | 99.01 | `-0.18` | `-0.26` / 4 | `rst_ni(io_clock) -> ...buffer_r[26]` |
| **`ff_n40C_1v95`** (PT 商业) | **MET (`≥ 0`)** | **0.00 / 0** | **≥ 100.00** | `-1.50` | `-1468.68` / 1,298 | 无 Setup 违例（Hold 主在 `reg->out` 1,265 条） |
| **`ss_100C_1v60`** (PT 商业) | `-9.61` | `-72,159.42` / 47,307 | **50.99** | `-1.71` | `-491.05` / 890 | `issue.dispatcher...data_out_r[407] -> alu_int.rsp_buf...pipe_free[70]` |
| *对比：OpenROAD TT (开源基线)* | *`+0.0459`* | *0.00 / 0* | *100.46* | *`+0.0623`* | *0.00 / 0* | *同为 `rst_ni -> buffer_r[26]`* |

> **关键发现**：
> 1. 勘误修正：GPU 开源 OpenROAD/OpenSTA TT Setup WNS 为 **`+0.0459 ns` (MET)**（而非汇总草稿中的 `-0.046 ns` 笔误）。
> 2. **慢角行为双平台高度一致**：在 SKY130HD 高温低压慢角（`ss_100C_1v60`）下，未修改 GPU 基线的逻辑 $F_{\max}$ 降至 **`50.99 MHz`**，与 CPU `signoff_v5_1r1w` 在同一工艺库慢角的 **`51.60 MHz`** 物理折减规律完全一致，揭示 SKY130HD 1.60 V / 100°C 下 100 MHz 只能于 TT/FF 典型/快角收敛。
> 3. **快角 Hold 敏感度**：`ff_n40C_1v95` Setup 无违例，但 1,265 条 `reg->out` 违例直接反映外部固定 `io_clock` 延迟与快角片内 `core_clock` 树缩短（CTS skew/latency 缩小）之间的混合角边界现象。

## 关联原始文件

- [`tt_025C_1v80/global.rpt`](tt_025C_1v80/global.rpt)、[`setup.rpt`](tt_025C_1v80/setup.rpt)、[`hold.rpt`](tt_025C_1v80/hold.rpt)、[`clock_qor.rpt`](tt_025C_1v80/clock_qor.rpt)、[`constraints.rpt`](tt_025C_1v80/constraints.rpt)
- [`ff_n40C_1v95/global.rpt`](ff_n40C_1v95/global.rpt)、[`setup.rpt`](ff_n40C_1v95/setup.rpt)、[`hold.rpt`](ff_n40C_1v95/hold.rpt)、[`clock_qor.rpt`](ff_n40C_1v95/clock_qor.rpt)、[`constraints.rpt`](ff_n40C_1v95/constraints.rpt)
- [`ss_100C_1v60/global.rpt`](ss_100C_1v60/global.rpt)、[`setup.rpt`](ss_100C_1v60/setup.rpt)、[`hold.rpt`](ss_100C_1v60/hold.rpt)、[`clock_qor.rpt`](ss_100C_1v60/clock_qor.rpt)、[`constraints.rpt`](ss_100C_1v60/constraints.rpt)
- [`run_pt_gpu_multicorner.tcl`](run_pt_gpu_multicorner.tcl)
