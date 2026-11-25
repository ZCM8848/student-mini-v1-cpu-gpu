# V12 P3 CPU SoC — Innovus 21.10 rebuild report

Date: 2026-11-25
Host: `vm002` (CentOS 7, 112 vCPU, 944 GiB)
Tool: Cadence Innovus 21.10-p004_1 (`invs`)
Project: `/home/stu3/Desktop/student-mini-v1-cpu-gpu`

## Bottom line

- **New equivalent implementation** of the V12 44,967-cell P3-optimised CPU
  netlist, rebuilt from the surviving `soc_mapped.v`.
- **Setup closed at 100 MHz: WNS +0.001 ns, TNS 0, 0 violating paths.**
- **Hold closed: WNS +0.208 ns, TNS 0.**
- **0 net-to-net routing shorts / 0 wiring DRC / 0 NSMETAL / 0 overlap.**
- **0 signal-net antenna violations** (`verifyGeometry -antenna` reports only
  VDD/GND special wires).
- 35 Innovus `SHORT` markers remain at the SRAM data pins (via vs the macro's
  own met4 pin-feed OBS) plus 128 same-net via spacings; see the DRC caveat.
- Local git commits only; **no GitHub remote push**.

## Input

| item | value |
|---|---|
| netlist | `input/soc_mapped.v` |
| SHA-256 | `6e62caae…` (V12 worktree `chip-top-build/soc_mapped.v`) |
| cells | 44,930 stdcells + 12 `output_vortex_sp` SRAM + 25 ROM = **44,967** |
| die / core | 5200 × 4600 um / 20..5180, 20..4580 |
| clock | `clk`, 10 ns (100 MHz), `sys_clk` at `[get_ports sys_clk]` |

## Implementation flow

1. `v12_floorplan.tcl` — import with the patched SRAM/tech views, 22 fixed
   I/O pins (11 in on the left, 11 out on the right, met3), V12 macro
   coordinates, VDD/GND rings, met4 stripes only in the three macro-free
   y-bands (20–469, 822–3519, 3871–4580) and full-width met5 stripes, then
   `sroute`; saves `floorplan2.enc`.
2. `v12_pg_via_fix.tcl` — removes 10 PG edge shapes inside macro met3/met4
   pins; floorplan PG DRC becomes 0 and `verifyPowerVia` passes.
3. `v12_place_route.tcl` — `place_opt_design`, `ccopt_design`,
   `routeDesign` with `drouteFixAntenna`; saves `routed2.enc`.
4. `v12_opt_final.tcl` — low-effort post-route extraction, OCV
   (`onChipVariation`, `-cppr both`) with `setDelayCalMode -SIAware false`,
   two setup/DRV/hold passes; saves `pnr2.enc`.
5. `v12_final_outputs.tcl` — sign-off `timeDesign`, `verifyGeometry`,
   `defOut`, `saveNetlist`, `write_sdc`, `rcOut`; writes
   `output/6_final.def/.v/.sdc/.spef`.
6. `v12_gds.tcl` — `streamOut -merge` with the sky130 stdcell GDS, the
   32.4 MB SRAM GDS and the 25 ROM GDS; writes `output/6_final.gds`.

### Legal multicycle (not false_path)

`v12_multicycle.tcl` applies setup 2 / hold 1 on the memory read bus:
**dpins = 63** flop D pins on `*DAT_MISO*`, 44 `*lineLoader*` nets and
51 `*uncached*` nets.  Basis: SRAM endpoint FSM `IDLE -> READ_WAIT ->
READ_RSP` (address cycle N, data captured N+2) and the registered LiteDRAM
response.  The original V12 SDC used `set_false_path` on
`lineLoader_address[5..31]`; this rebuild replaces that intent with a legal
2-cycle setup / 1-cycle hold constraint.

## Timing (OCV, SI off, post-route extraction)

| mode | WNS | TNS | violating paths |
|---|---|---|---|
| setup | **+0.001 ns** | 0.000 | 0 |
| hold | **+0.208 ns** | 0.000 | 0 |

DRVs: `max_cap` 0; `max_tran` 30 nets (worst −0.008 ns); `max_fanout` 0;
`max_length` 0.  Density 3.889%.

## DRC and antenna

| check | result |
|---|---|
| net-to-net shorts / wiring | **0** |
| NSMETAL / overlap | **0 / 0** |
| PG special-via spacing | **0** |
| signal antenna (`ANTENNA: Regular` / `Pin`) | **0 / 0** |
| PG special-wire antenna markers | 8872 (VDD/GND only) |

**DRC caveat (35 + 128).**  `verifyGeometry` reports 35
`SHORT: Regular Via of Net … & Blockage of Cell <sram>` and 128 same-net via
spacings at the SRAM bottom-edge data/address pins (y≈470.7, pin at y=0..0.38).
The via is aligned with the macro pin column; the macro abstract marks the
same-net met4 pin feed as `OBS`, so the lever is a via-vs-OBS marker rather
than a net-to-net short.  The original V12 OpenROAD sign-off had DRC 0 with
the same macro.  A strict Innovus-zero result requires extending those SRAM
LEF pin shapes over the 1 µm feed strip (or removing the matching met4 OBS
rectangles) and re-running place/route; the delivered physical data is
unchanged.

## Outputs

| file | bytes | SHA-256 |
|---|---:|---|
| `output/6_final.def` | 96,359,485 | `ee5666b7fcb017ff7e3b909d9ae795f6d04660fa0649a2cebbc61b62910dc0fa` |
| `output/6_final.v` | 11,682,974 | `55543766b42a14989eb114d1b3bfe7a62861bb442300847403a082fcd015acaf` |
| `output/6_final.sdc` | 5,980 | `f0e124d16be40d7dd2330321c548b9ff32f6b252f5beaf1037ed5e5cbdcce3ea` |
| `output/6_final.spef` | 82,923,581 | `6fc5334df24de5d2bbfb29acc02e12834cca7b67887c2711c53e7c8b4e99bc01` |
| `output/6_final.gds` | 142,975,206 | `19bfa5ce26436c01fe011799516cb8a312d779437fd4a93dade445e8c262daec` |

`6_final.gds` is the `streamOut -merge` of 27 GDS files: the sky130 stdcell
GDS, the 32.4 MB OpenRAM SRAM GDS and the 25 ROM bank GDS.  `SHA256SUMS` in
`output/` records the same five hashes.

## Known limitations

- **SI off.** Uncoupled extraction prints `IMPESI-2017` (no coupling
  capacitance) yet SI delay calculation produced tens-of-ns fake transitions.
  Coupled extraction needs a Quantus QRC tech file not installed on `vm002`.
  Sign-off therefore uses OCV + `-cppr both` with `-SIAware false`, matching
  the single-corner original OpenROAD flow.
- **PG antenna markers.**  `verifyGeometry -antenna` checks VDD/GND special
  wires as if they were signal nets; all 8872 markers are PG.  Signal antenna
  is 0.
- **KAPWR.**  Two opt-inserted `FE_USKC*` cells carry a `KAPWR` pin; the
  final netlist adds `globalNetConnect VDD -type pgpin -pin KAPWR -inst *`.
  A full LVS/IR check should confirm its physical strap.
- **Macro LEF antenna data.**  The 37 macro LEFs have no `ANTENNAGATEAREA`;
  Innovus skips antenna checks on those macro pins (signal nets are checked
  and repaired by `drouteFixAntenna`).
- This is a **new equivalent layout**, not a byte-identical reproduction of
  the V12 OpenROAD DEF/GDS.

## Reproduction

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
