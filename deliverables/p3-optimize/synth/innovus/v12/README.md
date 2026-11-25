# V12 CPU + P3 rebuild in Innovus

Target: harden the V12 **44,967-cell** P3-optimised CPU netlist at 100 MHz
with 0 routing DRC / 0 antenna / non-negative setup+hold.  This is a **new
equivalent implementation**; it is not byte-identical to the original V12
OpenROAD layout (whose DEF/GDS/ODB were not preserved in the repository).

> **Review branch:** `review/v12-p3-innovus`.  See the repository-root
> [`README_REVIEW.md`](../../../../../README_REVIEW.md) for the tech stack,
> P3 optimisation scope, current status and improvement backlog.
> **Do not commit to `main`.**

## Inputs (`input/`)

| file | origin | SHA-256 / notes |
|---|---|---|
| `soc_mapped.v` | worktree `chip-top-build/soc_mapped.v` | `6e62caae...`; 44,930 stdcells + 12 `output_vortex_sp` + 25 ROM = 44,967 |
| `6_final_v12.sdc` | V12 ORFS result | 10 ns, original false_path version |
| `6_final_base.sdc` | generated | clock + I/O delays only |
| `macro-placement-v2.tcl` | V12 ORFS config | 12 SRAM + 25 ROM coordinates |
| `config.mk` | V12 ORFS config | die 5200x4600, core 20..5180/4580 |

## Generated views (`tech/`)

| file | purpose |
|---|---|
| `output_vortex_sp_innovus.lef` | LEF copy with unused `din0[32]/dout0[32]` removed |
| `output_vortex_sp_innovus.lib` | Liberty copy with `spare_wen0` input pin added |
| `sky130_fd_sc_hd__nom_innovus.tlef` | PDK tech LEF copy with the Innovus cut-layer fix |
| `sky130A_cadence.map` | streamOut layer map |
| `output_vortex_sp.gds` | 32.4 MB OpenRAM SRAM GDS |

Generated with `prep_sram_views.py` (SRAM) and the baseline helper
`../prep_tech_lef.py` (tech LEF).

## Flow

1. `make_base_sdc.py` extracts the clock/I-O part of the V12 SDC.
2. `scripts/v12_mmmc.tcl` creates the MMMC objects (std + 12 SRAM + 25 ROM).
3. `scripts/v12_import_test.tcl` validates `init_design` with the Tcl globals
   (`init_verilog`, `init_lef_file`, `init_top_cell`, `-setup/-hold`).
4. `scripts/v12_multicycle.tcl` applies the legal memory-bus multicycle:
   setup 2 / hold 1 on 64 `DAT_MISO` flop D pins plus the 44 `lineLoader` and
   51 `uncached` memory-bus nets (RTL basis: SRAM endpoint FSM
   `IDLE -> READ_WAIT -> READ_RSP`, and the registered LiteDRAM response).
5. `scripts/v12_floorplan.tcl` — 5200x4600 die/core, V12 macro coordinates,
   22 fixed I/O pins, `addNet VDD/GND`, `globalNetConnect`, core rings,
   met4 stripes only in the three free y-bands (20–469, 822–3519, 3871–4580)
   so they clear the two SRAM rows, full-width met5 stripes and `sroute`;
   saves `work/floorplan2.enc`.
6. `scripts/v12_pg_via_fix.tcl` — removes the eight PG edge shapes that sat
   inside macro met3/met4 pins (2 spacing + 6 NSMETAL), then re-runs
   `verifyGeometry` and `verifyPowerVia`; saves `work/floorplan2.enc`.
7. `scripts/v12_place_route.tcl` — place / CTS / route
   (`drouteFixAntenna`); saves `work/routed2.enc`.
8. `scripts/v12_opt_final.tcl` — low-effort post-route extraction, OCV
   (`onChipVariation`, `-cppr both`) with `setDelayCalMode -SIAware false`,
   two setup/DRV/hold passes; saves `work/pnr2.enc`.
9. `scripts/v12_final_outputs.tcl` — sign-off `timeDesign`,
   `verifyGeometry -noOverlap -antenna`, `defOut`, `saveNetlist`,
   `write_sdc`, `rcOut`; writes `output/6_final.def/.v/.sdc/.spef`.
10. `scripts/v12_gds.tcl` — `streamOut -merge` with the std-cell, SRAM and
    25 ROM GDS; writes `output/6_final.gds`.

## Run

```bash
export PROJ=/home/stu3/Desktop/student-mini-v1-cpu-gpu
cd $PROJ
inn="innovus -no_gui -files"
$inn deliverables/p3-optimize/synth/innovus/v12/scripts/run_v12_floorplan.tcl
$inn deliverables/p3-optimize/synth/innovus/v12/scripts/run_v12_pg_via_fix.tcl
$inn deliverables/p3-optimize/synth/innovus/v12/scripts/run_v12_place_route.tcl
$inn deliverables/p3-optimize/synth/innovus/v12/scripts/run_v12_opt_final.tcl
$inn deliverables/p3-optimize/synth/innovus/v12/scripts/run_v12_final_outputs.tcl
$inn deliverables/p3-optimize/synth/innovus/v12/scripts/run_v12_gds.tcl
```

Logs: `build/v12-rebuild/logs/`; reports: `build/v12-rebuild/reports/`;
outputs: `build/v12-rebuild/output/`.

## Debug findings (2026-11-25)

1. **Top-level pins were never created.**  `init_design` kept the 22 ports as
   logical terminals at (0,0); the DEF had no `PINS` section.  The CTS root
   buffers were therefore driven by an unconnected `sys_clk` net, and
   post-route extraction produced a **57 ns transition** on the root net
   (clock insertion 53.6 ns).  `editPin` now places the 11 inputs on the left
   and 11 outputs on the right (met3, fixed).  After pin placement + reroute,
   clock insertion dropped to **1.44 ns** and the default/IO path group closed
   at **+0.14 ns**.
2. **SI analysis needs coupled parasitics.**  Uncoupled extraction prints
   `IMPESI-2017: no coupling capacitance found`, yet SI-aware delay
   calculation still ran and produced tens-of-ns fake transitions.  Coupled
   extraction requires a Quantus QRC tech file that is not installed, so
   sign-off uses **OCV (`onChipVariation`, `-cppr both`) with
   `setDelayCalMode -SIAware false`**, applied after the postRoute auto-switch.
   Low-effort (`-effortLevel low`) post-route extraction is the only mode that
   does not require the QRC tech file.
3. **PDN vs macro blockages/pins.**  The SRAM macros occupy two full-width
   rows (y=469.76–821.05 and 3519.56–3870.85) with met4 obstructions.  The
   met4 VDD/GND stripes are therefore generated only in the three free
   y-bands (20–469, 822–3519, 3871–4580), at 0.8 um width / 1.2 um spacing;
   the full-width met5 stripes carry power across the macro rows and `sroute`
   connects the macro pins.  Eight PG edge shapes that still sat inside macro
   met3/met4 pins (2 spacing + 6 NSMETAL) were removed, leaving **0 wiring,
   0 short, 0 spacing, 0 NSMETAL, 0 overlap** in the floorplan; `verifyPowerVia`
   passes.
4. **Antenna.**  `verifyGeometry -antenna` flags only `VDD`/`GND` special
   wires; signal-net antenna violations are **0**.  PG special wires are
   excluded from the antenna sign-off count.
5. **One real signal short** on li1 between
   `FE_OFN1044_...DAT_MOSI_19` and `FE_OFN1088_...DAT_MOSI_29` in the first
   (unpinned) route; the clean rerun routes it without a short.

## Review status (branch `review/v12-p3-innovus`)

- Timing: setup **+0.001 ns** / hold **+0.208 ns**, TNS 0.
- Routing DRC: **0 wiring / 0 NSMETAL / 0 overlap / 0 PG spacing**.
- Remaining Innovus markers: **35 via-vs-SRAM pin-feed OBS** + **128 same-net
  via spacings** at the SRAM bottom-edge pins (abstract-view artifact, not a
  net-to-net short).  Signal antenna is **0**; the 8,872 antenna markers are
  VDD/GND special wires.
- Priority improvement items (strict 0 DRC, VCS SDF, SI, KAPWR) are tracked in
  the repository-root [`README_REVIEW.md`](../../../../../README_REVIEW.md) §5.

## Boundaries

- The 37 macro LEFs lack `ANTENNAGATEAREA`; Innovus warns `IMPLF-200` and
  skips antenna checks on those macro pins.  The std-cell nets are checked and
  repaired by `drouteFixAntenna`.
- The PDN uses `VDD`/`GND` global nets (the `VSS` net name collides in the
  flat netlist).  Macro `VDD/VSS` and `vccd1/vssd1` pins are tied to them.
- No GitHub remote push is performed from this work.
- Exact V12 DEF/GDS/ODB are not reproducible without the original OpenROAD
  routing database and toolchain; this flow produces a new equivalent.
