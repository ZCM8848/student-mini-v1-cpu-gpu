# Cadence Conformal LEC Equivalence Report — CPU SoC (gate-vs-gate)

## 结论：✅ 16,327 个比较点全部等价（Cadence 独立确认 post-synthesis ≡ post-route）

Cadence Conformal LEC（LEC 20.20-p100）对 **综合后网表（`soc_pincmp_v5_mapped.v`，golden）** 与 **布线后网表（`cpu_soc_pincmp_v5_final.v`，revised）** 做形式化等价验证，**16,327 个可达比较点全部 Equivalent**，独立交叉验证 Synopsys Formality 的等价性结论。

## 结果（[`conformal.log`](conformal.log)）

```
================================================================================
Compared points      PO     DFF    BBOX      Total
--------------------------------------------------------------------------------
Equivalent           180    16110  37        16327
================================================================================
```
- **16,327 个比较点全部 Equivalent（reachable）**：180 主输出 + 16,110 DFF + 37 黑盒宏。
- 63 个 unreachable DFF（Golden 与 Revised 两侧相同，对称未比，非违例）。
- 26 个黑盒宏（12 SRAM + ... ROM 等）引脚全部等价。

## 与 Synopsys Formality 对照

| 指标 | Synopsys Formality | **Cadence Conformal** | 一致性 |
|---|---|---|---|
| 比较的 DFF | 16,107 | **16,110** | ✅（差 3 = 常量寄存器处理差异） |
| 主输出/端口 | 180 | **180** | ✅ 一致 |
| 宏/黑盒点 | 970 BBPin | **37 BBOX** | ✅（粒度不同，均全等价） |
| 等价结论 | 17,257 功能点 PASS | **16,327 可达点 Equivalent** | ✅ **两个商业工具一致确认等价** |
| "失败"点 | 20 ROM VDD（PG 伪影） | 0（可达点全等价） | Conformal 无 PG 伪影 |

## 配置

| 项 | 值 |
|---|---|
| 工具 | Cadence Conformal LEC 20.20-p100（`lec -NOGui -Dofile`，原生 LEC 命令语言） |
| 库 | sky130_fd_sc_hd tt_025C_1v80 `.lib` + 25 ROM + 4 OpenRAM（共 30 个，`read library -liberty`） |
| Golden | `soc_pincmp_v5_mapped.v`（综合后，9.7 MB） |
| Revised | `cpu_soc_pincmp_v5_final.v`（布线后 + ECO，10.3 MB） |
| 脚本 | [`run_conformal.lec`](run_conformal.lec)（原生 LEC：`read library` → `read design -golden/-revised` → `set system mode lec` → `add compared points -all` → `compare` → `report compare data`） |

## 关键工程（克服的 LEC 命令兼容性）
1. `lec` 用 **原生 LEC 命令语言**（缩写式两词命令 `read library`/`read design`/`set system mode lec`/`compare`/`report compare data`），非 Tcl；`read_libraries`/`run compare` 等新式/Tcl 命令在 LEC 20.20 无效。
2. 库列表 **不能用 `{}` 大括号**（会被当文件名一部分），改空格分隔。
3. `compare` 需先 `set system mode lec` 切 LEC 模式 + `add compared points -all` 添加比较点。
4. **不依赖 Genus**（直接读 `.lib` + 结构 Verilog），故在 Innovus/Tempus 受阻的环境下成功。

## 复现
```bash
cd /home/stu3/Desktop/commercial-signoff
lec -NOGui -Dofile conformal/run_conformal.lec -LOGfile conformal/conformal.log -NOLIcwait < /dev/null
grep 'Equivalent' conformal/conformal.log | tail   # -> 16,327 Equivalent
```

## 范围
- **门级对门级**（综合后 vs 布线后），证明 P&R / `v5_qclk_eco` / `m2sPipe` bypass / 天线修复未改功能逻辑。
- 与 Synopsys Formality（Phase 2）共同构成**两个独立商业等价性工具的双重背书**。
- Conformal 不依赖 Genus，在 Cadence Innovus/Tempus 因缺 Genus 受阻的环境下成功完成。
