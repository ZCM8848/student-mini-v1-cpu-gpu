# task-2336 — Full-chip CPU (pincmp signoff_v5) 30-window SAIF sign-off power

## Status: COMPLETE ✅ (vectorless + 0-mismatch 30-window SAIF)

Replaces the prior dot4-only default-activity power estimate (`evidence/phys/power.json`,
0.575 mW on the 4,982-cell dot4 block) with a **full-chip** sign-off power on the
latest V5 pincmp netlist (`synth/pincmp/build_v5_1r1w/cpu_soc_pincmp_v5_final.v`:
61,662 logical instances, 37 hard macros, 63,224 nets, dot16 + m2sPipe bypass,
DRC 0 / antenna 0 / setup +0.312 ns / hold +0.322 ns).

The existing `evidence/phys/power.json` (dot4 block) and `run_base_vectorless_power.tcl`
(baseline) / `run_v5_power.tcl` (candidate v5) scripts are NOT modified; this run
reuses `run_v5_power.tcl` as-is with `SAIF_DIR=scratch/saif_v5`.

## Deliverables

| file | content |
|---|---|
| `cpu_vectorless.json` | full-chip vectorless `report_power` (OpenROAD, post_signoff_v5.odb + OpenRCX SPEF + clean SDC, tt 25°C 1.8 V, 100 MHz, 32 threads) |
| `cpu_power.json` | consolidated baseline vectorless (163.0 mW) + candidate vectorless (189.0 mW) + 30-window 0-mismatch SAIF power & energy |
| `cpu_workload.json` | 30 per-seed gate-level SAIF windows (P1/P2/P3 MINI-01 seeds 1-10) × OpenROAD report_power + Nano sqrt5 energy |
| `gatesim_v5.json` | gatesim replay metadata (541,445 cycles, 541,444 checked, **0 mismatched_cycles**, **0 races**, 31 marker pairs → 30 workload windows, 67,302 SAIF instances, 233,420 mapped pins) |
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
| gatesim cycle parity | **541,444 / 541,444 checked cycles matched (`mismatched_cycles = 0`, `races = 0`)** |
| annotation coverage | **98.34%** (233,741 annotated pins / 237,686 OpenROAD signal+clk+rst+boundary pins, every window) |
| mean total power | **195.93 mW** (median **193.50 mW**) |
| range | 192.00 – 202.00 mW (P1 mean 192.90 mW, P2 mean 193.50 mW, P3 `dot16` mean 201.40 mW) |
| Nano sqrt5 energy | **19.70 mJ** (19.6995 mJ) @ 100.54 ms (signoff_v5 gate P3 session 12, 10,054,160 cycles) |

Per-window table (internal/switching/leakage/total per group) is in `cpu_workload.json` and `cpu_power.json`.
With real matched P1/P2/P3 execution (`mismatched_cycles = 0`), the 30-SAIF mean (195.93 mW)
cleanly distinguishes scalar P1/P2 (192.9–193.5 mW) from active `dot16` P3 switching (201.4 mW).

## Method / chain (all existing scripts reused)

1. `compile_gatesim_rom.py compile --liberty sky130_fd_sc_hd__tt_025C_1v80.lib
   --netlist cpu_soc_pincmp_v5_final.v --top cpu_student_mini_physical_top_asic
   --macro-model vortex_sp_32x1024_w4.v --rom-dir scratch/rom_cand_ops
   --out scratch/gatesim_prog_v5` → `program.txt` + `saifmap.txt` (102,793 nets, `undriven_nets=0`).
2. `Vcand_soc_rtl_trace --dram scratch/inputs.bin --mode 1 +ROMDIR=scratch/rom_cand_ops +PORTTRACE=scratch/port-trace.txt`
   followed by `gatesim_rom gatesim_prog_v5/program.txt gatesim_prog_v5/saifmap.txt scratch/port-trace.txt
   scratch/saif_v5 --windows 1,2,...,30 --stop --check-from 1` → `window-1..30.saif`
   (67,302 instances, 233,741 annotated pins / 237,686 ODB pins, **0 mismatched cycles**, **0 races**).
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
