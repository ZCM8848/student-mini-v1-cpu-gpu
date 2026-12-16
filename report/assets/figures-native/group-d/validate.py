#!/usr/bin/env python3
"""Recompute the numeric claims used in group-d figures and check consistency."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
EXP = ROOT / "visualizations" / "experiments"


def load(n):
    return json.loads((EXP / n).read_text())


e17 = load("exp17_hand_model_vs_sim.json")
le, elm, pw, tim = e17["b1_1_logical_effort"], e17["b1_2_elmore_wire"], e17["b1_3_power_acv2f"], e17["b3_1_timing_equations"]
print("[fig14] LE stages", len(le["stages"]), "sum hand", round(sum(s["hand_le_ns"] for s in le["stages"]), 4),
      "sum gate", round(sum(s["opensta_gate_ns"] for s in le["stages"]), 4), "gate_err", le["gate_sum_error_pct"], "MAPE", le["stage_mape_pct"])
print("[fig14] Elmore mean err tau/step/0.5rc:", elm["mean_tau_elmore_vs_sta_err_pct"], elm["mean_step50_vs_sta_err_pct"], elm["mean_lumped_05rc_vs_sta_err_pct"])
cpu_s, cpu_i, cpu_l = pw["cpu_openroad_30saif_mw"]["switching"], pw["cpu_openroad_30saif_mw"]["internal"], pw["cpu_openroad_30saif_mw"]["leakage"]
cpu_tot = pw["cpu_openroad_30saif_mw"]["total"]
gpu_v = pw["gpu_openroad_vectorless_mw"]
print("[fig14] CPU internal share", round(cpu_i / cpu_tot * 100, 2), "GPU OR-vec internal share", round(gpu_v["internal"] / gpu_v["total"] * 100, 2))
print("[fig14] CPU hand", pw["cpu_hand_total_sw_mw"], "vs SAIF switching", cpu_s, "err", pw["cpu_sw_err_pct"])
print("[fig14] GPU hand", pw["gpu_hand_total_sw_mw"], "vs OR-vec switching", gpu_v["switching"], "PT", pw["gpu_primetime_vectorless_w"])
print("[fig14] CPU/GPU slack:", tim["cpu_setup_opensta"]["slack_ns"], tim["cpu_hold_opensta"]["slack_ns"],
      tim["gpu_setup_opensta_wns_ns"], tim["gpu_hold_opensta_wns_ns"], tim["gpu_setup_pt_tt"]["slack_ns"], tim["gpu_hold_pt_tt"]["slack_ns"])

e14 = load("exp14_inst_dna_and_scaling.json")
a0, a4 = e14["dna_a0_baseline_p3"], e14["dna_a4_candidate_p3"]
print("[fig15] soft fp pct", a0["pct_by_cat"]["soft_fp_lut"], "->", a4["pct_by_cat"]["soft_fp_lut"],
      "cycle pct sums", round(sum(a0["pct_by_cat"].values()), 2), round(sum(a4["pct_by_cat"].values()), 2))
print("[fig15] P3 cycles", a0["p3_total_cycles"], "->", a4["p3_total_cycles"], "ratio cand/base", round(a4["p3_total_cycles"] / a0["p3_total_cycles"] * 100, 2), "%")
print("[fig15] soft fp cycles drop pct", round((a0["cycles_by_cat"]["soft_fp_lut"] - a4["cycles_by_cat"]["soft_fp_lut"]) / a0["cycles_by_cat"]["soft_fp_lut"] * 100, 2))
print("[fig15] case670", a0["case670_total_cyc"], "->", a4["case670_total_cyc"], "pct", round(a4["case670_total_cyc"] / a0["case670_total_cyc"] * 100, 2))

e3 = load("exp3_arch_ablation.json")
dec = e3["cpi_bus_decomposition"]; ov = dec["overall"]; p3 = dec["by_operator"]["p3"]; ols = e3["analytical_cycle_model_gate"]["candidate"]
print("[fig16] instr/cpi/bus/p3bus:", ov["instr_share_pct"], ov["cpi_share_pct"], ov["bus_reduction_pct"], p3["bus_reduction_pct"])
print("[fig16] OLS MAPE/R2:", [(o, ols[o]["holdout_mape_pct"], ols[o]["holdout_r2"]) for o in ("p1", "p2", "p3")])
rp = {(p["platform"], p["operator"]): p for p in e3["roofline_points"]}
b = rp[("CPU Baseline (Gate)", "P3")]; c = rp[("CPU Candidate v5 (Gate)", "P3")]
print("[fig16] roofline P3: base", (b["measured_oi_ops_per_bus_byte"], b["ops_per_cycle"]), "cand", (c["measured_oi_ops_per_bus_byte"], c["ops_per_cycle"]))
print("[fig16] roofline ratios: throughput", round(c["ops_per_cycle"] / b["ops_per_cycle"], 2), "OI", round(c["measured_oi_ops_per_bus_byte"] / b["measured_oi_ops_per_bus_byte"], 2),
      "cycles", round(b["total_cycles"] / c["total_cycles"], 2))
print("[fig16] NOTE report caption says P3 moves 5.6x; roofline data gives 6.9x (ops/cycle) / 8.8x (OI). A4/P3-OK geomean from exp3 ablation is",
      e3["ablation"]["configs"]["A4"]["by_operator"]["p3"]["speedup_ok_vs_a0"])

e9 = load("exp9_sdf_timing_sim.json")
fs = e9["full_chip_sdf"]; cs = e9["postroute_dot4_cone_sim"]
print("[fig18] SDF cells/iopath/ic:", fs["sdf_cell_blocks"], fs["iopath"]["count"], fs["interconnect"]["count"],
      "first-bin ic share", round(fs["interconnect"]["hist_counts"][0] / sum(fs["interconnect"]["hist_counts"]) * 100, 2))
print("[fig18] p3_dot4 cells/vectors/passed/x:", cs["extracted_cells"], cs["vectors_tested"], cs["passed"], cs["x_prop_violations"],
      "max", cs["settling_delay_ns"]["max"], "margin", round(cs["target_period_ns"] - cs["settling_delay_ns"]["max"], 3))

sc = e14["scaling_law"]["series"]
print("[fig19] d=16 dot16/sw/marginal:", sc[0]["speedup_dot16_over_base"], sc[0]["speedup_sw_over_base"], sc[0]["dot16_marginal_over_sw"])
print("[fig19] d=256 dot16/sw/marginal:", sc[-1]["speedup_dot16_over_base"], sc[-1]["speedup_sw_over_base"], sc[-1]["dot16_marginal_over_sw"])
print("[fig19] fits_4kb:", [(r["dim"], r["working_set_bytes"], r["fits_4kb_dcache"]) for r in sc])
print("[fig19] CPI sw+dot16 d=32/64/256:", [r["sw_dot16"]["cpi"] for r in sc if r["dim"] in (32, 64, 256)],
      "MAC/cyc d=16/64/256:", [r["sw_dot16"]["macs_per_cycle"] for r in sc if r["dim"] in (16, 64, 256)])
