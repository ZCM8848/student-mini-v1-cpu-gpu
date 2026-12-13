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
| `cpu.json` | 1000-case operator regression × candidate gate-level (PASS **1000/1000**, unified name matching other quadrants, includes 4-category breakdown) |
| `cpu_ops.json` | 1000-case operator regression × candidate gate-level (identical copy of `cpu.json`) |
| `cpu_protocol.json` | 90-case MINI-31/32/33 hardware protocol qualification on `signoff_v5_1r1w` gate netlist (PASS **90/90**, `0` stability violations, `0` pre-reset completions) |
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
- **Speedup vs baseline gate**: E2E total-cycle speedup **1.2319×** (`108,017,891 -> 87,682,353`); E2E geomean **1.2398×**; MoE-FFN **7.4195×** (`19,325,431 -> 2,604,677` cycles).
- **1000-case operator gate regression**: `1000/1000 PASS` (`13,944,257` cycles total vs baseline `44,655,332`, `1.8515×` geomean / `3.2024×` sum; `p3_ok` `6.9737×` geomean), regression gate (threshold 1.05, matching 8-shard boundaries) `passed = true` (`reg_gt_5pct_count = 0`, worst `1.0095×` on `ord=448 P2-MINI-12`).
- **90-case MINI-31/32/33 gate protocol qualification**: `90/90 PASS` (`MINI-31` `30/30` `stalled=8,234`; `MINI-32` `30/30` `stalled=141,440`; `MINI-33` `30/30` `completions_before_reset=0`), `0` stability violations.

## Reproduce

```bash
cd deliverables/p3-optimize/cpu_evidence/harness
python3 -B analyze_soc_grid.py \
  --ops  ../results/candidate/gate/cand_gate_ops_all.jsonl \
  --nano ../results/candidate/gate/cand_gate_nano_all.jsonl \
  --wall ../results/candidate/gate/cand_gate_sqrt5_walls.log \
  --base-ops  ../results/baseline/gate/base_gate_ops_all.jsonl \
  --base-nano ../results/baseline/gate/base_gate_nano_all.jsonl \
  --out-ops  ../results/candidate/gate/cpu.json \
  --out-nano ../results/candidate/gate/cpu_nano.json
```

The candidate gate binary is `../scratch/Vcand_soc_gate` (linked from Verilator
obj_dir `obj_cand_gate`, built from `cpu_soc_pincmp_v5_final.v`). For ops (1,000 cases), 8 shards matched `base_gate` boundaries (`0..125, ..., 875..1000`) with `+ROMDIR=../scratch/rom_cand_ops --dram ../scratch/inputs.bin` (matching 10-shard `cand_rtl` 0-cycle parity verified separately). For Nano (13 sessions), 13 parallel workers ran `+ROMDIR=../scratch/rom_cand_nano --dram ../scratch/nano_dram.bin` (with `--shard $s $((s+1))`, plus 5 runs of `--shard 12 13` for `sqrt5`).

## Boundary

- Gate-level netlist = post-route `cpu_soc_pincmp_v5_final.v` (signoff_v5:
  DRC 0, antenna 0, setup +0.312 ns, hold +0.322 ns). Behavioral ROM (1-cycle read)
  and OpenRAM/SRAM models; not a timing-accurate standard-cell SDF annotation run.
- 13 sessions = 12 frozen `sessions.json` questions + `根号5等于几？` (sqrt5).
- `source/` read-only; all outputs written under `cpu_evidence/results/candidate/gate/`.
