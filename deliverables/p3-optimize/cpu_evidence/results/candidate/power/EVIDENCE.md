# task-2336 — Full-chip CPU (pincmp signoff_v5) 30-window SAIF sign-off power

## Status: COMPLETE ✅ (vectorless + 30-window SAIF)

Replaces the prior dot4-only default-activity power estimate (`evidence/phys/power.json`,
0.575 mW on the 4,982-cell dot4 block) with a **full-chip** sign-off power on the
latest V5 pincmp netlist (`synth/pincmp/build_v5_1r1w/cpu_soc_pincmp_v5_final.v`:
61,662 logical instances, 37 hard macros, 63,224 nets, dot16 + m2sPipe bypass,
DRC 0 / antenna 0 / setup +0.303 ns / hold +0.238 ns).

The existing `evidence/phys/power.json` (dot4 block) and `run_base_vectorless_power.tcl`
(baseline) / `run_v5_power.tcl` (candidate v5) scripts are NOT modified; this run
reuses `run_v5_power.tcl` as-is with `SAIF_DIR=scratch/saif_v5`.

## Deliverables

| file | content |
|---|---|
| `cpu_vectorless.json` | full-chip vectorless `report_power` (OpenROAD, post_signoff_v5.odb + OpenRCX SPEF + clean SDC, tt 25°C 1.8 V, 100 MHz, 32 threads) |
| `cpu_workload.json` | 30 per-seed gate-level SAIF windows (P1/P2/P3 MINI-01 seeds 1-10) × OpenROAD report_power + Nano sqrt5 energy |
| `gatesim_v5.json` | gatesim replay metadata (548,559 cycles, 31 marker pairs → 30 workload windows, 67,302 SAIF instances, 233,420 pins, per-window toggles) |
| `gatesim_prog_v5_summary.json` | full-chip gatesim program (102,793 nets, 85,293 elements, 16,173 flops, 37 macros) |
| `vectorless_v5_run.log` | OpenROAD vectorless run transcript |
| `v5_saif30_run.log` | OpenROAD 30-SAIF-window run transcript (run_v5_power.tcl) |

SAIF windows: `cpu_evidence/scratch/saif_v5/window-1..30.saif` (30 × ~18 MB).
Gatesim program: `cpu_evidence/scratch/gatesim_prog_v5/{program.txt,saifmap.txt}`.
Stimulus: `port-trace.txt` (complete traced replay of the 30 workloads).

## Vectorless result (full chip)

| group | internal mW | switching mW | leakage mW | total mW |
|---|---:|---:|---:|---:|
| Sequential | 72.43 | 0.51 | 0.00015 | 72.94 |
| Combinational | 4.25 | 3.92 | 0.00017 | 8.17 |
| Clock | 65.34 | 42.05 | 0.00005 | 107.39 |
| Macro | 0.00 | 0.00 | 0.42 | 0.42 |
| **Total** | **142.02** | **46.48** | **0.42** | **188.92** |

- **Total = 188.92 mW** (dynamic 188.50 + leakage 0.42).
- Macro leakage retained from cleaned liberty; OpenRAM/ROM broken `internal_power`
  analytical groups removed (same treatment as `gpu-signoff/gpu_vectorless.json`).
- Boundary: full CPU die = mapped VexRiscv SoC top (std cells) + 12 OpenRAM SRAM
  macros + 25 ROM-bank hard macros; external SDRAM/host/board excluded.

## 30-window SAIF result

| metric | value |
|---|---|
| windows | 30 (P1-MINI-01 seeds 1-10, P2-MINI-01 seeds 1-10, P3-MINI-01 seeds 1-10) |
| annotation coverage | **100.14%** (233,741 pins annotated / 233,420 SAIF-mapped pins, every window) |
| mean total power | **202.67 mW** |
| range | 194.00 – 205.00 mW (P1 windows ~194-200, P3 windows ~205 — heavier MoE switching) |
| Nano sqrt5 energy | **20.54 mJ** @ 101.37 ms (optimized P3, 10,136,521 cycles) |

Per-window table (internal/switching/leakage/total per group) is in `cpu_workload.json`.
The 30-SAIF mean (202.67 mW) is higher than vectorless (189.00 mW) because the traced
workload activity drives real switching on the data paths and clock tree during P1/P2/P3
computation, whereas vectorless assumes default toggle 0.2.

## Method / chain (all existing scripts reused)

1. `compile_gatesim_rom.py compile --liberty sky130_fd_sc_hd__tt_025C_1v80.lib
   --netlist cpu_soc_pincmp_v5_final.v --top cpu_student_mini_physical_top_asic
   --macro-model vortex_sp_32x1024_w4.v --module-netlist ... --rom-dir rom_cand_nano
   --out gatesim_prog_v5` → `program.txt` + `saifmap.txt` (102,793 nets).
2. `gatesim_rom gatesim_prog_v5/program.txt gatesim_prog_v5/saifmap.txt port-trace.txt
   saif_v5 --windows 1,2,...,30 --stop` → `window-1..30.saif` (67,302 instances,
   233,420 pins annotated).
3. `SAIF_DIR=scratch/saif_v5 openroad -exit run_v5_power.tcl` → vectorless +
   30 × (read_saif + report_power) on `post_signoff_v5.odb` + `cpu_soc_pincmp_v5.spef`
   (32 threads, tt 25°C 1.8 V, 100 MHz).
4. `parse_v5_power.py` → `cpu_vectorless.json` + `cpu_workload.json`.

## Boundary

- Power object = the **full CPU die** (`cpu_soc_pincmp_v5`, signoff_v5), not the
  dot4 increment. The prior `evidence/phys/power.json` (dot4 only, 0.575 mW) is
  retained unchanged for traceability.
- SAIF activity = real traced replay of the 30 official P1/P2/P3 MINI-01 workloads
  through the full-chip gatesim (not default toggle 0.2).
- `source/` read-only; all new outputs under `cpu_evidence/results/candidate/power/`.
