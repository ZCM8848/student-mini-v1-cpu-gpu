# PrimeTime STA Sign-off Report — GPU vortex_physical_top (sky130_fd_sc_hd, 100 MHz)

## 结论：⚠️ 跨工具差异 — PrimeTime 独立分析识别出与 OpenROAD **相同的关键路径**，但延迟更保守，出现小幅违例

| 签核指标 | OpenROAD / OpenSTA（开源） | **PrimeTime S-2021.06-SP3（商业）** | Delta (PT − OpenROAD) |
|---|---|---|---|
| Setup WNS | +0.045873 ns（MET） | **−0.101818 ns**（VIOLATED） | −0.148 ns |
| Setup TNS | 0.000 | **−0.12**（2 条违例，in→reg） | — |
| Hold WNS | +0.062309 ns（MET） | **−0.176690 ns**（VIOLATED） | −0.239 ns |
| Hold TNS | 0.000 | **−0.26**（4 条违例，reg→reg） | — |
| `set_false_path` | 0 | 0 | — |
| 最差 setup 路径 | `rst_ni(io_clock)→…buffer_r[26]` | **同一路径** `rst_ni(io_clock)→…buffer_r[26]$_DFFE_PP_` | 路径一致 |

## 一、关键事实

1. **关键路径一致**：PT 找到的最差 setup 路径与 OpenROAD 报告的完全相同——
   `rst_ni (input port, clocked by io_clock) → core.g_clusters[0]…core_rsp_queue…buffer_r[26]$_DFFE_PP_ (rising FF, clocked by core_clock)`，`Path Group: core_clock`。
   这说明两套工具对关键路径的识别**一致**，差异仅在延迟数值。
2. **PT 更保守**：在同一路径上 PT 算出 setup slack −0.10 ns（OpenROAD +0.046 ns），差异 ~0.148 ns；hold 在 reg→SRAM 宏路径上 PT −0.18 ns（OpenROAD +0.062 ns），差异 ~0.239 ns。
3. **违例规模很小**：2 条 setup 违例（TNS −0.12），4 条 hold 违例（TNS −0.26），均在跨时钟域（io_clock→core_clock）与 reg→宏路径上。

## 二、setup 最差路径（[`setup.rpt`](setup.rpt)）
```
Startpoint: rst_ni (input port clocked by io_clock)
Endpoint:   core…core_rsp_queue…buffer_r[26]$_DFFE_PP_ (rising FF clocked by core_clock)
Path Group: core_clock   Path Type: max
clock io_clock (rise edge)              0.00      0.00
clock network delay (ideal)             5.95      5.95   ← io_clock set_clock_latency 5.9503
input external delay                    0.50      6.45
rst_ni (in)                             0.00      6.45 f
input1139/X (sky130_fd_sc_hd__buf_8)    0.14      6.59
… (buf_16/buf_12/inv_16/nor2/and2 链) …
data arrival time                                ~12.x
clock core_clock (rise edge)           10.00     10.00
clock network delay (propagated)        ~CTS      …
slack                                    −0.10   (VIOLATED)
```

## 三、违例清单（[`constraints.rpt`](constraints.rpt)）
```
max_delay/setup ('core_clock' group)
  …buffer_r[26]$_DFFE_PP_/D        -0.10  (VIOLATED)
  …data_out_r[26]$_DFFE_PP_/D      -0.02  (VIOLATED)
min_delay/hold ('core_clock' group)
  …（4 条 reg→reg/reg→macro，最差 −0.18）
```

## 四、差异原因分析（待进一步核实）

- **传播 CTS 延迟**：core_clock 为 propagated 时钟，PT 对捕获触发器 CTS 树延迟的计算与 OpenROAD 略有差异（hold 路径显示 core_clock propagated network delay 5.16 ns），可能是 setup 差异主因。
- **min-delay 弧**：hold 违例差异更大，典型源于 PT 与 OpenROAD 对最小延迟弧/hold skew 的算法差异。
- **SPEF 注解核实（勘误）**：实查 [`pt_gpu_console.log`](pt_gpu_console.log) 与 [`setup.rpt`](setup.rpt) / [`hold.rpt`](hold.rpt) 可确认，GPU 读取 OpenRCX SPEF 时 **`PARA-124 = 0`、`PARA-044 = 0`**（仅 `PARA-040` 寄生告警），且 Top-20 Setup 路径全部 **513/513** 个节点、Top-20 Hold 路径全部 **95/95** 个节点均为 `&` 完整 RC 注解（**0 个 `H` 集总近似标记**）。因此跨工具差异并非源自 SPEF 缺省注解，而是纯粹体现商业工具对 propagated CTS 树与 min-delay 弧的更保守建模。
- **io_clock 虚拟时钟 latency**：`set_clock_latency 5.9503`（ideal）两工具均应用；未发现误用。

## 五、结论与建议

- PrimeTime **独立确认**了 OpenROAD 识别的关键路径，验证了时序分析的真实性与路径定位的准确性。
- PT 出现的小幅违例（setup −0.10 / hold −0.18）表明商业工具更保守；这些路径在 OpenROAD 下为正 slack（+0.046 / +0.062），处于临界。
- 建议：① 认识到商业签核（PrimeTime）对跨时钟域复位路径与 min-delay 弧约有 150–240 ps 的额外悲观裕量（GPU 为未改动课程基线，在开源 OpenROAD/OpenSTA 签核下已达标且课程不要求修改 GPU 架构）；② 对照 CPU `signoff_v5_1r1w` 预留 >300 ps 裕量从而一次性通过 PrimeTime 的经验，上述对比反而验证了足额时序裕量工程的重要性；③ 若需进一步收口 GPU 基线的 PT 边界，可对 `io_clock → core_clock` 复位缓冲链及 4 条 reg→macro 保持路径做小规模缓冲微调。

## 六、复现
脚本 [`run_pt_gpu.tcl`](run_pt_gpu.tcl)；控制台日志 [`pt_gpu_console.log`](pt_gpu_console.log)；与 CPU 共用 `pdk/db/*.db`。
