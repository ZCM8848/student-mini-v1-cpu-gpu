# task-2304 — Candidate (optimized) full-chip gate-level: 13 Nano sessions + 5× sqrt5 timing

## Status: COMPLETE ✅

Produced by aggregating the Dec-8 candidate gate-level simulation of the **full-chip
pincmp signoff_v5** netlist (`synth/pincmp/build_v5_1r1w/cpu_soc_pincmp_v5_final.v`,
61,662 logical instances, dot16 + m2sPipe bypass) through the closed-loop Verilator
gatesim (`Vcand_soc_gate` + `full_soc_tb_top.sv` + `tb_full_soc_closed_loop.cpp`,
25 ROM banks + 12 OpenRAM SRAM + DFI SDRAM model).

This fills the missing 4th quadrant (`candidate/gate/`) of the task-2304 matrix.
The baseline 3 quadrants (`baseline/{rtl,gate}`, `candidate/rtl`) were already present
and are NOT modified.

## Aggregated deliverables

| file | content |
|---|---|
| `cpu_nano.json` | 13 NanoChat sessions × candidate gate-level: cycles, TTFT/TPOT/ITL, op_cycles, tokens, bit-identical check, speedup vs baseline gate |
| `cpu_ops.json` | 1000-case operator regression × candidate gate-level (PASS **1000/1000**) + per-group speedup + regression gate |
| `cand_gate_nano_all.jsonl` | raw 13-session gate transcript (per-session cycles/tokens/step_cycles/op_cycles/hidden) |
| `cand_gate_ops_all.jsonl` | raw 1000-case operator gate transcript |
| `cand_gate_sqrt5_walls.log` | 5× sqrt5 gate-level wall-clock runs |
| `cand_gate_sqrt5_r0.jsonl` | sqrt5 gate-level run-0 detail |

## Key results

- **13 sessions**: `token_mismatches = 0`, `bit_identical = true` (every session
  matches the frozen `sessions.json` golden token-for-token).
- **sqrt5 (session 12) gate-level timing**: `e2e_ms = 100.54`, `ttft_ms = 29.22`,
  `tpot_ms = 7.13`; `op_cycles = {attn_prefill: 124905, attn_decode: 303629,
  moe_ffn: 272932}`.
- **5× sqrt5 gate-level wall-clock**: `[399.50, 387.36, 388.85, 390.04, 390.18] s`,
  median `390.04 s` (hardware cycles identical across runs: 10,143,186).
- **Speedup vs baseline gate**: E2E geomean **1.232×**; MoE-FFN **7.42×**
  (the dot16 accelerator collapses P3 expert cycles).
- **1000-case operator gate regression**: `1000/1000 PASS`, regression gate
  (threshold 1.05) `passed = true`.

## Reproduce

```bash
cd deliverables/p3-optimize/cpu_evidence/harness
python3 analyze_soc_grid.py \
  --ops  ../scratch/cand_gate_ops_all.jsonl \
  --nano ../scratch/cand_gate_nano_all.jsonl \
  --wall ../scratch/cand_gate_sqrt5_walls.log \
  --base-ops  ../scratch/base_gate_ops_all.jsonl \
  --base-nano ../scratch/base_gate_nano_all.jsonl \
  --out-ops  ../results/candidate/gate/cpu_ops.json \
  --out-nano ../results/candidate/gate/cpu_nano.json
```

The candidate gate binary is `../scratch/Vcand_soc_gate` (linked from Verilator
obj_dir `obj_cand_gate`, built from `cpu_soc_pincmp_v5_final.v`). The 13 sessions
were sharded 0-1, 2-3, …, 12 across parallel `Vcand_soc_gate` runs with
`+ROMDIR=../scratch/rom_cand_nano --dram ../scratch/soc_cand_nano.bin`.

## Boundary

- Gate-level netlist = post-route `cpu_soc_pincmp_v5_final.v` (signoff_v5:
  DRC 0, antenna 0, setup +0.303 ns, hold +0.238 ns). Behavioral ROM (1-cycle read)
  and OpenRAM/SRAM models; not a timing-accurate standard-cell SDF annotation run.
- 13 sessions = 12 frozen `sessions.json` questions + `根号5等于几？` (sqrt5).
- `source/` read-only; all outputs written under `cpu_evidence/results/candidate/gate/`.
