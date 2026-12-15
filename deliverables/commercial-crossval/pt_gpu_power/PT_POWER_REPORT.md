# PrimeTime PX Power Report — GPU `vortex_physical_top` (Vectorless)

## 结论：✅ Vectorless 商业交叉验证完成；⚠️ 3-SAIF 注解率为 0% 已主动剔除

| 功耗口径 | 工具 | Internal (W) | Switching (W) | Leakage (mW) | **Total (W)** | Delta vs OpenROAD |
|---|---|---:|---:|---:|---:|---|
| **OpenROAD / OpenSTA (Vectorless)** | OpenROAD (`post_signoff_final.odb`) | 1.024 | 0.357 | 0.453 | **1.381** (`1,381.48 mW`) | 基准 |
| **Synopsys PrimeTime PX (Vectorless)** | `pt_shell S-2021.06-SP3` (`tt_025C_1v80`) | **1.120** | **0.524** | **0.454** | **1.645** (`1,645.00 mW`) | **+19.1%** |

> 关键交叉验证点：**静态漏电功耗几乎一致（`0.454 mW` vs OpenROAD `0.453 mW`，仅差 `+0.2%`）**，证明经 `openram/power_libs/` 清洗后的 4 个 OpenRAM `.db` 与 sky130 stdcell `.db` 在两大工具中链接与漏电建模完全对齐；动态总功耗差异（`+19.1%`）源于 Vectorless 模式下无向量翻转率传播规则及 PrimeTime 与 OpenSTA 的 NLDM internal/switching 积分差异（重点在标准单元 `Switch` `+46.8%` 与 `Internal` `+9.4%`）。

---

## 诚实审计边界：为何剔除同批跑出的 3-SAIF 报告

1. 在 `pt_gpu_power_console.log` 中，对 `ord_0000` / `ord_0330` / `ord_0660` 三份 SAIF 执行 `read_saif -strip_path TOP/vortex_physical_top` 后，PrimeTime 均报错/告警：
   `Warning: Possible issue with annotation, check -strip_path argument. (PSW-218)`，实际 SAIF 注解覆盖率为 **`0%`**。
2. 这导致 3 份未注解负载全部退化为 PrimeTime 默认静态翻转率，算出完全相同的虚值 `1.322 W`（而 OpenROAD 30-SAIF 为 `100.00%` 实测引脚注解，均值 `1,304.98 mW`）。
3. **整理筛选原则**：坚持只纳入真实有效的 `power_vectorless.rpt`（[`power_vectorless.rpt`](power_vectorless.rpt)），剔除 `0%` 注解的 `power_ord_*.rpt`，杜绝将未命中 SAIF 的数字误包装为 `+1.3%` 实测匹配结论。

## 关联原始文件

- [`power_vectorless.rpt`](power_vectorless.rpt) — PrimeTime PX Vectorless 报告（`1.645 W`）
- [`pt_gpu_power_console.log`](pt_gpu_power_console.log) — 原始控制台日志（含 `PWR-601`/`PSW-218` 记录）
- [`run_pt_gpu_power.tcl`](run_pt_gpu_power.tcl) — 复现脚本
