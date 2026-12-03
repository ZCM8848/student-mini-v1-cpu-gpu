# Pin-compatible full CPU SoC sign-off (P3 dot16 + m2sPipe bypass, 323-pin)

Builds and signs off a **physically pin-compatible** replacement for the baseline CPU SoC
(`source/.../physical/cpu/top/6_final.def.gz`, 321 signal pins + VDD/VSS = 323 pins,
`5200 × 4600 µm` die, 37 hard macros) that integrates BOTH:

- the full P3 Phase-1 **16-MAC `dot16`** accelerator (`p3_dot4.v` v3, `op_a0..3 × op_b0..3`) on the CPU dBus @ `0xF0001000` (with active-HIGH reset and `ctrl_reset` CSR-alias isolation fixed), AND
- the **protocol-exact `VexRiscv` `m2sPipe` bypass** (verified bit-identical against all 12 `source/` golden token streams + `sqrt5` under both `WAIT_CYCLES=0` and `WAIT_CYCLES=3` multi-cycle Wishbone backpressure, plus full physical SoC RTL boot simulation).

- `source/` is strictly read-only throughout (`verify_release.py`: `problem_count: 0`, zero `__pycache__`).
- Zero target downgrades; **zero `set_false_path`** in sign-off SDC.

## Sign-off summary (**ALL PASS ✅ — `signoff_v4`**)

| Metric | Requirement | Baseline CPU | **P3 `cpu_soc_pincmp` (`signoff_v4`)** | Status |
|---|---|---|---|---|
| **Clock / SDC** | 100 MHz (10 ns), 0 `false_path` | 10 ns, 0 `false_path` | **10 ns, 0 `false_path`** | ✅ PASS |
| **Setup WNS (OpenRCX SPEF)** | ≥ 0 ns | +0.065 ns | **+0.303 ns** (OpenROAD) / **+0.368 ns** (OpenSTA) | ✅ PASS |
| **Setup TNS** | 0 | 0.000 | **0.000** | ✅ PASS |
| **Hold WNS (OpenRCX SPEF)** | ≥ 0 ns | +0.325 ns | **+0.238 ns** (OpenROAD) / **+0.263 ns** (OpenSTA) | ✅ PASS |
| **Hold TNS** | 0 | 0.000 | **0.000** | ✅ PASS |
| **`m2sPipe` bypass in silicon** | `s2mPipe_rValid/rData` eliminated | present | **`m2sPipe_rValid = 0, m2sPipe_rData = 0`** in `cpu_soc_pincmp_final.v` | ✅ PASS |
| **dot16 (`dot4_inst`) Setup** | ≥ 0 ns (16-MAC) | N/A | **+0.95 ns** (`dot4_inst → VexRiscv`) / **+4.09 ns** (`s2mPipe → dot4_inst`) | ✅ PASS |
| **DFI Output Setup** | ≥ 0 ns | MET | **+0.87 ns** (`quad2/dout0 → dfi_p0_wrdata`) | ✅ PASS |
| **DRC** | 0 (after final DRT) | 0 | **0** (`build/drc_signoff.rpt` = 0 B) | ✅ PASS |
| **Antenna** | 0 (after final DRT & fill) | 0 / 0 | **0 nets / 0 pins** (`build/antenna_signoff.rpt` = 0 B) | ✅ PASS |
| **Pin compatibility** | 321 signal + VDD/VSS | 323 pins | **321/321 signal 0 mismatch** + VDD + VSS | ✅ PASS |
| **Macro & PDN audit** | 37 macros, 74/74 PG, 0 unrouted | PASS | **37 macros, 74/74 PG, `unrouted=0`, `not_reached=0`, VDD/VSS PASS** | ✅ PASS |
| **Structural LVS** | DEF ≡ Verilog | — | **61,662 / 61,662 logical instances match** | ✅ PASS |
| **Golden RTL Verification** | Bit-identical to `source/` golden | — | **13/13 sessions PASS (`WAIT=0` & `WAIT=3`) + full SoC top RTL boot PASS** | ✅ PASS |

See `SIGNOFF_REPORT.md` for full frontend/backend root-cause fixes, RTL simulation logs, timing breakdown, and audit commands.

## Sign-off flow (`signoff_v4`)

```
rtl_verify/
  golden_sessions_wait0.log   # 13/13 source/ golden token streams PASS (WAIT=0, 90,272 dot4 txns)
  golden_sessions_wait3.log   # 13/13 source/ golden token streams PASS (WAIT=3 backpressure)
  full_soc_top_rtl.log        # Full physical SoC RTL boot PASS (ROM -> dot16 -> SRAM -> P3 -> UART)
orfs_flow/designs/sky130hd/cpu_soc_pincmp/
  config_signoff.mk           # Clean ORFS config (PRE_PDN_TCL, SKIP_ADDER_MAP_MODULES=p3_dot4)
  constraint.sdc              # Baseline-equivalent 100 MHz SDC (0 false_path)
  macro-placement-signoff.tcl # 37-macro GCell-aligned golden floorplan (0/0/0 GRT congestion)
signoff_v4_qclk.tcl           # Delay-balanced quad SRAM clock ECO + +0.50ns ROM leaf useful skew
signoff_drt.tcl               # Fresh-process 32-thread detailed route (DRC=0 in ~12 min)
signoff_ant_clean_grt.tcl     # Diode insertion + 0.2-adjusted clean GRT rebalance (0/0/0 overflow)
run_antenna_loop.sh           # Multi-round fresh-process antenna repair + incremental DRT (313->24->0)
signoff_finish.tcl            # Filler placement, global_connect, pre-RCX ODB, DEF/V/SDC/SPEF & final STA
verify_pin_compat.py          # 321-pin physical coordinate/layer verification vs baseline DEF
```

## Final deliverables (`build/`)

| File | Size | Description |
|---|---|---|
| `post_signoff_final.odb` | 853 MB | Final pre-RCX post-fill OpenROAD DB (passes all platform/PDN/pin/antenna audits) |
| `cpu_soc_pincmp.def` | 363 MB | Final DEF (323 pins matching baseline, DRC=0, ANT=0) |
| `cpu_soc_pincmp.gds` | 553 MB | KLayout top-level merged GDS (stdcells + 12 OpenRAM + 25 ROM, 12,241 cells) |
| `cpu_soc_pincmp_final.v` | 8.9 MB | Clean post-route gate netlist (61,662 logical instances, `m2sPipe=0`, full `dot4_inst`) |
| `cpu_soc_pincmp.spef` | 132 MB | Final OpenRCX extracted parasitics (63,224 nets) |
| `cpu_soc_pincmp.sdc` | 39 KB | Clean 100 MHz sign-off SDC (0 `false_path`) |
| `drc_signoff.rpt` | 0 B | Detailed route DRC report (0 violations) |
| `antenna_signoff.rpt` | 0 B | Final post-fill antenna report (0 violations) |
| `sta_signoff.rpt` | 27 KB | Final post-fill OpenRCX STA & design area report |
| `SIGNOFF_MANIFEST.sha256` | 1.5 KB | SHA-256 manifest covering all physical deliverables, RTL truth sources & sim logs |
