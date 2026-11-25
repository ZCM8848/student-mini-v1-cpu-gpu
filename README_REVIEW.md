# V12 P3 CPU rebuild — agent review branch

Branch: **`review/v12-p3-innovus`** (base `main` @ `b50b2cf`).

> **Do not commit to `main`.** All review/improvement changes belong on this
> branch. `main` is intentionally left at `b50b2cf`; nothing is pushed to
> `origin/main` from this branch.

## 1. What the project is

- **SoC:** VexRiscv RV32IM + LiteX SoC, sky130A (`sky130_fd_sc_hd`).
- **P3 operator:** `p3_dot4` INT8 dot-product block at `0xF0001000` (custom
  circuit used by the NanoChat P3 expert).
- **Memories:** 12 × OpenRAM `vortex_sp_32x1024_w4` SRAM + 25 ×
  `student_mini_cpu_rom_bank_NN` hard ROM macros.
- **V12 input netlist:** 44,967 instances (44,930 stdcells + 12 SRAM + 25 ROM);
  post-route netlist adds CTS/opt buffers. Die 5200 × 4600 µm, 100 MHz (10 ns).
- This is a **new equivalent implementation** built in Innovus from the
  surviving V12 `soc_mapped.v`; it is **not** a byte-identical reproduction of
  the lost V12 OpenROAD DEF/GDS.

## 2. What is being optimised

**CPU P3 operator performance**, not the whole LLM or GPU:

| variant | P3 implementation |
|---|---|
| baseline | shipped scalar `student_mini_native_nano.c` |
| algo | `deliverables/p3-optimize/firmware/expert_algo.c` |
| circuit | `expert_circuit.c` + `p3_dot4` custom INT8 MAC |

RTL measurements (already recorded):

- isolated P3: **48,745 → 12,193 cycles/call** (baseline → circuit, −75%);
- end-to-end sqrt5: **11,080,339 → 10,136,521 cycles** (−8.5%);
- tokens of all variants bit-identical.

Physical V12 sign-off:

- setup **WNS +0.001 ns / TNS 0 / 0 violating paths**;
- hold **WNS +0.208 ns / TNS 0**;
- 44,967-cell input, 12 SRAM + 25 ROM, 100 MHz.

**Important:** P&R changes Fmax/area/power/DRC, **not** the P3 instruction
cycle count. The P3 speed-up is in the RTL/algorithm/circuit; a post-layout
replay verifies function/power, not the cycle gain.

## 3. Tech stack

| layer | tools / views |
|---|---|
| PDK | sky130A `sky130_fd_sc_hd`; OpenRAM SRAM LEF/LIB/GDS; 25 ROM LEF/LIB/GDS |
| RTL / SoC | VexRiscv RV32IM, LiteX SoC, `p3_dot4` custom MAC |
| P&R / STA | Cadence **Innovus 21.10-p004** (`timeDesign`, OCV, SI off) |
| Simulation | Synopsys **VCS 2020.12** + Verdi + LC 2021.06 (server); Verilator 5.032 (WSL); zero-delay gatesim `tools/gatesim/gatesim.cpp` |
| Scripts | Tcl (Innovus), Python 3 (views/evidence), Bash |
| Hosts | CentOS 7 `vm002` (112 vCPU, 944 GiB); Windows + WSL Ubuntu |
| Flow root | `deliverables/p3-optimize/synth/innovus/v12/` |

## 4. Current status

| item | result |
|---|---|
| Setup | **+0.001 ns**, TNS 0, 0 paths |
| Hold | **+0.208 ns**, TNS 0 |
| max_cap / max_fanout / max_length | 0 / 0 / 0 |
| max_tran | 30 nets, worst −0.008 ns |
| Routing DRC | 0 wiring / 0 NSMETAL / 0 overlap / 0 PG spacing |
| Signal antenna | **0** (`ANTENNA: Regular` / `Pin`) |
| PG antenna markers | 8,872 (VDD/GND special wires only) |
| Legal multicycle | setup 2 / hold 1 on 63 `DAT_MISO` D pins + 44 `lineLoader` + 51 `uncached` nets; **no false_path** |
| Density | 3.889% |

Outputs (uncompressed SHA-256 in `output/SHA256SUMS`):

| file | bytes |
|---|---:|
| `output/6_final.def` | 96,359,485 |
| `output/6_final.v` | 11,682,974 |
| `output/6_final.sdc` | 5,980 |
| `output/6_final.spef` | 82,923,581 |
| `output/6_final.gds` | 142,975,206 |

`6_final.gds` is the `streamOut -merge` of 27 GDS files (stdcells + SRAM +
25 ROM). See `output/MANIFEST.md` and `V12_REBUILD_REPORT.md`.

## 5. Known issues / improvement backlog

Priority order for the next agent:

1. **35 via-vs-SRAM-pin-feed OBS markers + 128 same-net via spacings**
   (`verifyGeometry` labels them `SHORT` at the SRAM bottom-edge data pins).
   The via is on the same-net met4 pin feed marked `OBS`; it is not a
   net-to-net short. Strict Innovus zero needs an SRAM LEF pin/OBS patch
   (extend the bottom-edge pins over the ~1 µm feed) and a fresh P&R.
2. **VCS SDF post-layout simulation** is not yet run. VCS/LC/Verdi are on
   `vm002`; the sky130 Verilog has **no `specify`** blocks and LC rejects the
   stock Liberty (`TECHLIB-702/1204`), so the first step is a patched Liberty
   → VCS timing model. Then SDF for V12 (`write_sdf`) and the P3 block/CPU
   testbench. `gatesim.cpp` is zero-delay, not SDF.
3. **SI is off** in sign-off: uncoupled extraction has no coupling caps;
   coupled extraction needs a Quantus QRC tech file that is not installed.
   Sign-off is OCV + `-cppr both` + `SIAware false`.
4. **KAPWR**: two opt-inserted `FE_USKC*` cells have `KAPWR` only tied
   logically (`globalNetConnect VDD -pin KAPWR`); confirm the physical strap.
5. **PG antenna markers** (8,872) are VDD/GND special wires; signal antenna is
   0. Any GDS-level DRC/LVS should confirm the PG geometry.
6. **Baseline CPU SDF/replay**: the baseline `6_final.v` lacks the 4,327
   physical antenna diodes that are in its DEF; netlist/SDF consistency must
   be handled before comparing baseline vs V12 SDF.
7. **Host-time / gatesim**: `run_student_mini_cpu_gate_power.py` and
   `student_mini_gatesim.py` exist, and a baseline 45.46M-cycle replay was
   recorded, but its `port-trace.txt` and 25 routed ROM-bank work dirs are not
   in this worktree. Regenerating them is a prerequisite for a CPU-level
   baseline vs V12 post-layout run.

## 6. Key files

```
deliverables/p3-optimize/synth/innovus/v12/
  README.md                 flow, inputs, debug findings, boundaries
  V12_REBUILD_REPORT.md     sign-off report (timing/DRC/antenna/outputs)
  input/soc_mapped.v        V12 44,967-cell netlist
  tech/                     patched SRAM/tech views, SRAM GDS
  scripts/                  floorplan, PG fix, place/route, opt, outputs, GDS
  output/                   6_final.def/.v/.sdc/.spef, MANIFEST, SHA256SUMS
  reports/                  timeDesign/DRC evidence
source/student-mini-v1-cpu-gpu/   original baseline / RTL / firmware
build/  pdk/                     local-only server mirrors (gitignored)
```

`scripts/sync_from_server.sh` mirrors the server workspace to this PC with
`--ignore-existing`; the server is the **source only** and is never modified.

## 7. Review workflow

1. Read `deliverables/p3-optimize/synth/innovus/v12/V12_REBUILD_REPORT.md`
   and `README.md`.
2. Reproduce the sign-off with the commands in `v12/README.md` (or inspect
   `reports/` / `output/SHA256SUMS`).
3. Pick an item from the backlog, implement it, and update the report.
4. Commit only to **`review/v12-p3-innovus`**. Do not commit to `main`, do not
   push `origin/main`. If a remote branch is needed, push only this branch
   after explicit approval.
5. Keep `build/` and `pdk/` out of git (they are local mirrors).

## 8. Local branch facts (at branch creation)

- `main` @ `b50b2cf`, ahead of `origin/main` by 3 local commits; **not pushed**.
- Other local branch: `commercial-cadence-sky130-cpu-p3dot4-gpu-vortex`
  @ `a62f4e9`, checked out in `C:/wt/sky130-p3dot4-gpu`, clean working tree,
  ahead 67 / behind 11 vs `origin/main`, **not merged into main**.
- This branch: `review/v12-p3-innovus`, based on `b50b2cf`, no remote push.
