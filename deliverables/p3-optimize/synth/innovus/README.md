# Innovus sign-off flow (CPU SoC, sky130hd, 100 MHz)

Goal: 0 DRC, 0 antenna, non-negative setup/hold on the delivered CPU SoC,
using Cadence Innovus 21.10 (NanoRoute + Tempus) on the `vm002` server.

## Why the baseline DEF is used

The `deliverables/p3-optimize` V12 flow only has the small `dot4` physical
outputs locally; the 573 MB full-SoC GDS / 366 MB DEF from that run are not in
this repository.  The `source/student-mini-v1-cpu-gpu/physical/cpu/top`
package, however, contains a complete, already validated routed database of
the same CPU SoC:

- `6_final.v.gz`  : 57,360 sky130 cells + 12 `vortex_sp_32x1024_w4` + 25 ROM banks
- `6_final.def.gz`: 2,077,278 components, die 5200 x 4600 um, site `unithd`
- `6_final.spef.gz`, `6_final.sdc` (10 ns, **no false_path / multicycle**)
- recorded result: WNS +0.0648 ns, hold +0.325 ns, DRC 0, antenna 0

The Innovus flow imports this database, re-runs its own DRC/antenna/timing
engines, and (if needed) applies a post-route ECO.

## Files

| file | purpose |
|---|---|
| `prep_tech_lef.py` | build a copy of the PDK tech LEF with a dummy cut layer after `pwell` (Innovus LEF parser requires it; PDK original untouched) |
| `import_check.tcl` | MMMC + LEF + netlist + DEF + SPEF import smoke test |
| `signoff.tcl` | import + `checkDesign` + `timeDesign -postRoute` + `verifyGeometry` + `verifyAntenna` + `saveDesign` |
| `prep_rtl.py`, `synth_dc.tcl` | earlier DC synthesis attempt (kept for reference; DC/LC cannot compile this PDK's Liberty on the available license) |
| `build_db.py` | Liberty sanitizer + LC DB script (kept for reference) |

## Run

```bash
export PROJ=/home/stu3/Desktop/student-mini-v1-cpu-gpu
cd $PROJ
python3 deliverables/p3-optimize/synth/innovus/prep_tech_lef.py
innovus -no_gui -files deliverables/p3-optimize/synth/innovus/signoff.tcl
```

Outputs land in `build/innovus/signoff/`.

## Known limitations

- The 37 macro LEFs carry **no `ANTENNAGATEAREA`** data.  Innovus reports
  `IMPLF-200` and skips antenna checks on those macro pins; nets whose only
  antenna terminal is a macro pin are outside the checked set.  Standard-cell
  nets (the ones that failed in the V12 run) do have full antenna data.
- The macro GDS for `vortex_sp_32x1024_w4` is not in this repository (only the
  raw OpenRAM `output_vortex_sp.gds` is available), so GDS stream-out of the
  SRAM blocks is abstract.  DRC/antenna/timing do not depend on it.
- The PDK has no Cadence `.tf`; the tech LEF is used with the compatibility
  cut layer described above.
