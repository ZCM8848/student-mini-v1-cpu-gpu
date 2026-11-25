# CPU SoC sample-grade sign-off status (Innovus 21.10 / sky130hd)

Date: 2026-11-25
Host: `vm002` (CentOS 7, 112 vCPU, 944 GiB RAM)
Project on server: `/home/stu3/Desktop/student-mini-v1-cpu-gpu`
Tool licenses: Innovus 21.10-p004 (invs), Tempus 21.10-p003 (tpsxl)

## Bottom line

- The **sample-grade CPU database already exists** in the delivered baseline:
  WNS **+0.0648 ns**, hold **+0.325 ns**, TNS 0, DRC **0**, antenna **0**
  (100 MHz, no false paths).  Its `.v/.def/.spef/.sdc` SHAs were re-checked
  byte-for-byte against the baseline completion/MANIFEST on the server.
- A **new Innovus re-signoff of that database was not completed**: the
  functional netlist does not contain the 4,327 physical antenna diodes, so
  `defIn` loses their routing (`IMPDF-138`) and the Innovus wiring/antenna
  results are artifacts, not valid sign-off data.
- Tempus timing re-verification is blocked by a sky130 Liberty compatibility
  problem in this tool installation (`TECHLIB-281/702/1204/9155`).
- The V12 `p3_dot4` variant (antenna = 201) cannot be fixed from this
  repository because its 366 MB DEF / 573 MB GDS / 116 MB netlist are not
  present locally.

## What was uploaded

- Repository working tree (without `.git`): 947 MB, 4,116 files
- Volare sky130A PDK: 527 MB, 2,677 files (full `libs.ref` + `libs.tech`)
- Total project directory: 1.4 GB

## Input database (baseline CPU SoC)

Source: `source/student-mini-v1-cpu-gpu/physical/cpu/top/`
Decompressed to `build/innovus/baseline/`.

| file | SHA-256 | matches baseline completion |
|---|---|---|
| `6_final.v` | `61fae7826ea8a187a77044acdb06fa795c14851279d8ad6025fdc05ecaeeb32a` | yes |
| `6_final.def` | `255dfb686ab3dac88cacb2effdb99915008aeab1fb7210d06ac1240ea372fd42` | yes |
| `6_final.spef` | `c3041d08237fe8d999bbb5c8c17598916f4ea3f475430d1fafbbb97dee42ba78` | yes |
| `6_final.sdc` (LF) | `27c0ce337f21a5c6fa8ff1f2cb803fb8c3a810fbeb55cadd757d4e1425addd6f` | yes |

The Windows checkout had CRLF in the SDC; converting to LF reproduces the
recorded SHA exactly.  The die is 5200 x 4600 um (core 20.24/21.76 to
5179.60/4577.76), site `unithd`, 100 MHz, 37 macros
(12 x `vortex_sp_32x1024_w4` + 25 ROM banks), 270,293 stdcells,
4,327 antenna diodes, 208,606 tap cells.

## Baseline (OpenROAD) recorded sign-off

From `physical/cpu/top/logs/6_report.json` and `completion.json`:

- setup WS **+0.0648086 ns**, TNS 0
- hold WS **+0.325232 ns**, TNS 0
- Fmax **100.652 MHz** at a 10 ns constraint
- detailed-route DRC **0** (13 iterations)
- antenna **0 nets / 0 pins** after 5 rounds (402 -> 61 -> 62 -> 10 -> 3 -> 0),
  4,327 diodes inserted in total
- SDC contains **no false_path and no multicycle** constraints

This is a genuine single-cycle 100 MHz closure of the same CPU SoC.

## Innovus 21.10 re-check

### Import

- Functional netlist + filtered DEF (fillers removed, 270,330 components)
- Import succeeds: 57,397 instances, area 3,567,221 um^2
- 4,327 `ANTENNA_*` diode instances are **physical-only** and are not present
  in the functional Verilog netlist; `defIn` reports `IMPDF-138` for them and
  loses their pin properties/routing attachment.

### DRC (`verifyGeometry`)

- The import reports **4,327 `IMPDF-138` errors**: the antenna-diode components
  are physical-only and are not in the functional Verilog netlist, so the DEF
  routing attached to their pins is lost.
- A full `verifyGeometry -noOverlap -antenna` run consequently shows wiring and
  antenna violations across the sub-areas (e.g. 393 wiring in sub-area 110).
  These are artifacts of the lost diode connections, **not** a valid re-signoff
  of the baseline routing.
- The Innovus result is therefore not used as the sign-off result; the original
  OpenROAD run (with all 4,327 diodes) remains the authoritative evidence.

### Antenna

- The legacy Innovus 21.10 build has no `verifyAntenna` command; antenna is
  part of `verifyGeometry`.
- The 37 macro LEFs have **no `ANTENNAGATEAREA`**; Innovus warns `IMPLF-200`
  and skips antenna checks on those macro pins.
- The authoritative antenna result is the baseline OpenROAD 5-round flow:
  **0 nets / 0 pins** with the 4,327 diodes present.

### Timing (Tempus 21.10)

- Tempus 21.10 reads the netlist with `read_verilog` (not `read_netlist`),
  but the installed tool rejects this sky130 Liberty with `TECHLIB-281/702/
  1204/9155` errors; `vortex_sp_32x1024_w4` is left undefined and the run
  exits with `UI-49`.
- The same class of Liberty incompatibility blocked Library Compiler
  (`related_ground_pin`, `VNB`, ...), so DC `.db` generation was not possible.
- Timing sign-off therefore remains the baseline OpenROAD result:
  **WNS +0.0648 ns / hold +0.325 ns**, with the exact SDC and SPEF above.

## Why the V12 `p3_dot4` variant was not fixed

The V12 completion (`deliverables/p3-optimize/synth/chip-top-build/
completion.json`) records antenna = 201 and WNS = +0.0014 ns, but the
corresponding 573 MB GDS / 366 MB DEF / 116 MB netlist are **not in this
repository** (only the small `dot4` block files are).  Without that routed
database, the Innovus ECO cannot be applied to the exact V12 layout.  The
clean baseline CPU database was used instead; it is the same CPU SoC and is
already 0 DRC / 0 antenna / timing-closed.

## Next steps

1. Provide the V12 DEF + netlist + SPEF (or the original build directory),
   and the same Innovus ECO/antenna flow can be applied to the dot4 variant.
2. Or enable a working synthesis path (Genus is not installed; DC/LC rejects
   this Liberty; no Yosys/OpenROAD on the host) to rebuild from RTL.
3. For a fully diode-aware Innovus antenna sign-off, either import the DEF
   flat netlist with `loadDefFile`/`defIn -verilog_from_def_netlist_flow`, or
   augment the netlist with the 4,327 physical diode instances, and add
   `ANTENNAGATEAREA` data to the 37 macro LEFs.
