# Pin-compatible full CPU SoC sign-off (baseline 321-pin + dot4)

Builds a **pin-compatible** replacement for the baseline CPU SoC
(`source/.../physical/cpu/top/6_final.v`, 321-bit pinout: DFI DDR4 PHY +
asic_reset_i + UART + sim_trace + sys_clk) that also integrates the P3 **dot16**
accelerator (`p3_dot4.v` v3, 4-A×4-B, 16 MACs) on the CPU dBus @ 0xF0001000.

`source/` is read-only throughout; all output is in this directory.

## Why this exists

The existing `chip-top-build/` integrated dot4 into the full SoC BUT removed the
DFI DDR interface (321→22 pins) — not pin-compatible with baseline. This build
keeps the **exact baseline 321-pin pinout** and adds dot4, so it can drop-in
replace the baseline CPU on the same package/PCB.

## RTL transformation (`transform.py`)

Takes `synth/soc_macro.v` (surgery.py output: dot4 already embedded, 37 hard
macros substituted, SDRAM storage removed) and makes 4 minimal changes:

1. **Module header**: 8 ports → 25 ports (baseline-matching names/directions/widths).
2. **16 DFI wires → ports**: `build_soc_coursesimsoc_dfi_p0_*` exposed at top level
   (14 outputs + 2 inputs = rddata/rddata_valid).
3. **Remove 2 bankmodel assigns** (lines ~2491-2492) that drove `dfi_p0_rddata`/
   `rddata_valid` from the dead SDRAM bankmodel — these now come from external pins.
4. **OR asic_reset_i into sys_rst**: `sys_rst = int_rst | asic_reset_i`.

Everything else (dot4 dBus intercept, LiteDRAM controller, SoC glue, 37 macros)
is byte-identical to `soc_macro.v`.

## Pin-compatibility verification

25/25 ports match baseline exactly (321 bits):
- asic_reset_i (input, 1)
- DFI p0: act_n, cas_n, cke, cs_n, odt, ras_n, rddata_en, reset_n, we_n, wrdata_en
  (outputs, 1-bit each) + address[13] + bank[2] + wrdata[128] + wrdata_mask[16]
  (outputs) + rddata[128] + rddata_valid (inputs)
- UART: serial_sink_data[8] + valid + ready, serial_source_data[8] + valid + ready
- sim_trace (output), sys_clk (input)

## Build flow

```
synth_pincmp.ys          # yosys synthesis → build/soc_pincmp_mapped.v
orfs_designs/sky130hd/cpu_soc_pincmp/   # ORFS design config (baseline die/floorpin)
backend.tcl              # OpenROAD full backend (floorplan→route→STA→outputs)
```

## Outputs (`build/`)

| file | content |
|---|---|
| `soc_pincmp_mapped.v` | yosys mapped gate netlist (25 ports = baseline pinout) |
| `cpu_soc_pincmp.def` | final DEF |
| `cpu_soc_pincmp_final.v` | post-route gate netlist |
| `cpu_soc_pincmp.spef` | parasitics |
| `cpu_soc_pincmp.sdc` | post-route SDC |
| `drc.rpt` / `drc2.rpt` | detailed_route DRC |
| `antenna.rpt` | antenna violations |
| `synth_pincmp.log` | synthesis log |

## Sign-off result

| 指标 | 要求 | 实际 | 状态 |
|---|---|---|---|
| Pin 物理坐标 | 323 = baseline | 321/321 signal match + VDD + VSS | ✅ PASS |
| Die 面积 | 5200×4600 µm | 5200×4600 µm | ✅ PASS |
| DRC | 0 | 0 (DRT: 87398→…→0) | ✅ PASS |
| ANT | 0 | 0 | ✅ PASS |
| WNS | ≥ 0 | -3.545 ns | ❌ FAIL |

**结论: FAIL (timing 不满足)。** DRC=0, ANT=0, pin-compatible 达标。
关键路径: `VexRiscv.memory_to_writeBack_MUL_LOW[32]` → `RegFilePlugin_regFile_1.storage`
（MUL→regfile 单周期路径, 13.54ns vs 10ns 目标）。
根因: pincmp 46k cell vs baseline 270k cell → die 稀疏 → MUL 逻辑远离 regfile SRAM。
详见 `SIGNOFF_REPORT.md`。
