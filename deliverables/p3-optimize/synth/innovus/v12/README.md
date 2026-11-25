# V12 CPU + P3 rebuild in Innovus

Target: harden the V12 **44,967-cell** P3-optimised CPU netlist at 100 MHz
with 0 routing DRC / 0 antenna / non-negative setup+hold.  This is a **new
equivalent implementation**; it is not byte-identical to the original V12
OpenROAD layout (whose DEF/GDS/ODB were not preserved in the repository).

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
   `addNet VDD/GND`, `globalNetConnect`, rings/stripes/`sroute`; saves
   `build/v12-rebuild/work/floorplan.enc`.
6. `scripts/v12_pnr.tcl` — place / CTS / route (`drouteFixAntenna`), saves
   `work/routed.enc`, switches timing to `onChipVariation` (OCV) so the
   AAE-SI post-route optimizer is allowed, then post-route opt /
   `verifyGeometry -antenna` / `timeDesign` / SPEF / DEF / netlist / SDC;
   saves `work/pnr.enc`.
7. `scripts/v12_gds.tcl` — `streamOut -merge` with the std-cell, SRAM and
   25 ROM GDS; writes `output/6_final.gds`.

## Run

```bash
export PROJ=/home/stu3/Desktop/student-mini-v1-cpu-gpu
cd $PROJ
innovus -no_gui -files deliverables/p3-optimize/synth/innovus/v12/scripts/run_v12_floorplan.tcl
innovus -no_gui -files deliverables/p3-optimize/synth/innovus/v12/scripts/run_v12_pnr.tcl
innovus -no_gui -files deliverables/p3-optimize/synth/innovus/v12/scripts/run_v12_gds.tcl
```

Logs: `build/v12-rebuild/logs/`; reports: `build/v12-rebuild/reports/`;
outputs: `build/v12-rebuild/output/`.

## Boundaries

- The 37 macro LEFs lack `ANTENNAGATEAREA`; Innovus warns `IMPLF-200` and
  skips antenna checks on those macro pins.  The std-cell nets are checked and
  repaired by `drouteFixAntenna`.
- The PDN uses `VDD`/`GND` global nets (the `VSS` net name collides in the
  flat netlist).  Macro `VDD/VSS` and `vccd1/vssd1` pins are tied to them.
- No GitHub remote push is performed from this work.
- Exact V12 DEF/GDS/ODB are not reproducible without the original OpenROAD
  routing database and toolchain; this flow produces a new equivalent.
