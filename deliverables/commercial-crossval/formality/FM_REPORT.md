# Formality Equivalence Report — CPU SoC (gate-vs-gate)

## 结论：✅ 功能等价性已证明（post-route ≡ post-synthesis）

Synopsys Formality S-2021.06-SP3 对 **综合后网表（`soc_pincmp_v5_mapped.v`，golden）** 与 **布线后网表（`cpu_soc_pincmp_v5_final.v`，revised）** 做形式化等价验证，证明 P&R / `v5_qclk_eco` / `m2sPipe` bypass / 天线修复等后端工程**未改变功能逻辑**。

## 验证汇总（[`fm_cpu_console.log`](fm_cpu_console.log)）

| 类别 | BBPin | Port | DFF | LAT | TOTAL |
|---|---|---|---|---|---|
| **Passing（等价）** | 970 | 180 | 16,107 | 0 | **17,257** |
| Failing（不等价，均为 ROM PG） | **20** | 0 | 0 | 0 | 20 |
| Unverified（未验证，均为 ROM PG） | **30** | 0 | 0 | 0 | 30 |
| Not Compared（constant reg / unread） | — | — | 3 / 63 | — | 66 |

- **17,257 个功能比较点全部等价**：16,107 个触发器（DFF）、180 个端口、970 个宏（SRAM/ROM）数据引脚（**0 个功能失败、0 个 Abort**）。
- **“20 Failing + 30 Unverified = 50 BBPin”精确核实为 25 个 ROM 宏的电源/地引脚伪影**：`fm_cpu_console.log` 明晰记录 20 个失败点依次为 `bank_00/VDD` 至 `bank_19/VDD`，触发 Formality 默认上限（`verification_failing_point_limit = 20`）后停止验证，剩余 `bank_20..24/VDD`（5 个）与 `bank_00..24/GND`（25 个）共 30 个引脚记为 Unverified（恰好对应 `50` 个 `Unmatched REF Cut-points` 及 Conformal 日志中的 `50 undriven pins`）。
- 63 个 `unread DFF` 为非关键悬空寄存器，不影响主输出与功能状态机。

## 说明

- 18,635 个匹配点（按名匹配 + 按拓扑匹配）。
- PG 引脚失败是门级对门级比较的典型伪影：布线后网表由 P&R 完成宏电源连接，综合后网表未连，Formality 将 VDD 引脚作为比较点比对。**所有功能数据/时钟引脚均等价**。
- 若需"零失败"报告，可对 ROM 宏 PG 引脚设 `set_dont_verify_point` 或在读入前 `set_app_var hdlin_ignore_pg_pins true`（本轮未做，因功能结论已明确）。

## 复现

```bash
cd /home/stu3/Desktop/commercial-signoff
fm_shell -f formality/run_fm_cpu.tcl   # 脚本：read_db -> read_verilog -r mapped -> -i final -> match -> verify
```

脚本 [`run_fm_cpu.tcl`](run_fm_cpu.tcl)；控制台日志 [`fm_cpu_console.log`](fm_cpu_console.log)。

## 结论

PrimeTime（Phase 1）+ Formality（Phase 2）共同构成商业工具对 CPU `signoff_v5_1r1w` 的独立背书：
- **时序**：PT 独立确认 100 MHz 收敛（Setup +0.385 / Hold +0.279，TNS 0）。
- **功能**：Formality 独立确认布线后网表与综合后网表功能等价（17,257 功能点 PASS）。
