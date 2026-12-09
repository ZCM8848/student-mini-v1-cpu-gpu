# GPU 13-session gate-level per-cycle replay report

## Status: ALL PASS ✅ (13/13 sessions, 0 cycle mismatches over 157.3M cycles)

Extends the prior sqrt5-only gate replay (`gpu_nano_sqrt5.json`, 18.4M cycles) to **all 13
NanoChat sessions** (12 `sessions.json` + `根号5等于几？`). Every session's RTL port trace was
recorded on `vortex_phys_trace` RTLSIM and replayed cycle-by-cycle through the post-route GPU
gate netlist; the gate netlist is verified cycle-equivalent to RTL (0 mismatched output ports).

The existing `gpu_nano_sqrt5.json`, `gpu.json`, `SIGNOFF_REPORT.md`, and `GPU_EVIDENCE_REPORT.md`
are retained unchanged. This is a NEW evidence file.

## Result

| metric | value |
|---|---|
| sessions | 13 (12 sessions.json + sqrt5) |
| gate engine | `gatesim_nosaif_readfirst` (read-first negedge OpenRAM port order matching RTL) |
| netlist | `deliverables/gpu-signoff/build/gpu_vortex_pincmp_final.v` (`vortex_physical_top`) |
| gatesim program | `gpu_evidence/harness/gatesim_program/{program.txt,saifmap.txt}` |
| total cycles checked | **157,301,563** |
| total mismatched cycles | **0** |
| all pass | **true** |
| token match (all 13) | **true** (every session output bit-identical to `sessions.json` golden) |

### Per-session

| # | question | domain | RTL cycles | gate checked | mismatch | pass |
|---|---|---|---:|---:|---:|:---:|
| 0 | 你好呀 | greeting | 7,041,494 | 7,045,312 | 0 | ✅ |
| 1 | 早上好 | greeting | 7,027,915 | 7,031,737 | 0 | ✅ |
| 2 | 嗨 | greeting | 5,664,820 | 5,668,642 | 0 | ✅ |
| 3 | 你叫什么 | identity | 11,053,724 | 11,057,484 | 0 | ✅ |
| 4 | 你是谁呀 | identity | 11,046,484 | 11,050,240 | 0 | ✅ |
| 5 | 介绍自己 | identity | 11,049,418 | 11,053,186 | 0 | ✅ |
| 6 | 今天天气怎么样？ | weather | 19,307,189 | 19,311,053 | 0 | ✅ |
| 7 | 今天会下雨吗？ | weather | 18,379,834 | 18,383,717 | 0 | ✅ |
| 8 | 现在冷不冷？ | weather | 17,543,087 | 17,546,968 | 0 | ✅ |
| 9 | 一加一等于几？ | arithmetic | 10,949,791 | 10,953,612 | 0 | ✅ |
| 10 | 1+1是多少？ | arithmetic | 10,973,199 | 10,977,019 | 0 | ✅ |
| 11 | 一加一？ | arithmetic | 8,783,911 | 8,787,732 | 0 | ✅ |
| 12 | 根号5等于几？ | math_sqrt5 | 18,430,980 | 18,434,861 | 0 | ✅ |

(gate checked cycles = RTL cycles + a few thousand reset-release head; replay begins at the
`rst_ni` deassertion cycle via `--begin`, with output comparison gated by `gpu_rule` qualifiers
and `--check-from`.)

## Method (reuses existing GPU harness; no existing file modified)

1. **Record**: for each session, compile a traced `native_nano` binary against
   `vortex_phys_trace` (the RTLSIM build with port tracing) from the session image
   (`source/.../selected-native-image/<hash>` for the 12 sessions, `nano_images/sqrt5_qmark`
   for sqrt5); run full generation on RTLSIM → `port-trace.txt`.
2. **Replay**: `gatesim_nosaif_readfirst gatesim_program/program.txt saifmap.txt port-trace.txt
   <out> --begin <rst_ni_release> --qualify <qualify.txt> --check-from <begin> --mismatch-log 200`
   → `gatesim.json` (cycles, checked, mismatched, races).
3. **Package**: aggregate 13 `gatesim.json` into `gpu_nano_13.json`.

Driver: `gpu_evidence/harness/record_nano_13_gate.py` (NEW; reuses `record_nano_sqrt5_trace.py`'s
compile/project flow + `student_mini_gate_power.reset_release_cycle/trace_layout/write_qualifiers/gpu_rule`).

## Boundary

- Gate netlist = post-route `gpu_vortex_pincmp_final.v`; OpenRAM macros use the read-first
  behavioral model matching RTL (the same convention that resolved the sqrt5 "假失败" — see
  `GPU_EVIDENCE_REPORT.md` Sec 06). 0 races, 0 mismatches on all 13 sessions.
- `vortex_phys_trace` RTLSIM is the host; the GPU itself is not a real device.
- This file is NEW; `gpu_nano_sqrt5.json` (sqrt5 run_a write-first + run_b read-first) is retained.
