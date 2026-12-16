#!/usr/bin/env python3
"""Numeric checks for report figures 6, 10, 11, 12, 13.

Reads only project data, prints PASS/FAIL for the key claims used in the
figures and captions. Does not write anything.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
EXP = ROOT / "visualizations" / "experiments"
DELIV = ROOT / "deliverables"


def load(name):
    return json.loads((EXP / name).read_text(encoding="utf-8"))


def gm(xs):
    return math.exp(sum(math.log(x) for x in xs) / len(xs))


def close(a, b, tol=5e-4):
    return abs(a - b) <= tol


checks = []


def check(label, cond, detail=""):
    checks.append((label, bool(cond), detail))


# ---- Figure 6 / exp18 -----------------------------------------------------
e18 = load("exp18_gpu_sw_opt.json")
ops = {r["key"]: r for r in e18["op_and_group_breakdown"]}
check("fig6 1000-op geomean = 1.2358x", close(ops["all"]["geomean_speedup"], 1.2358, 5e-5), str(ops["all"]["geomean_speedup"]))
check("fig6 P3-valid geomean = 2.39x", close(ops["p3_ok"]["geomean_speedup"], 2.39, 5e-5), str(ops["p3_ok"]["geomean_speedup"]))
abl = {r["key"]: r for r in e18["ablation_p3_330"]}
a4_cyc = abl["A4_full"]["p3_cycles"]
a3_cyc = abl["A3_q22_q5_silu"]["p3_cycles"]
check("fig6 L1 (drop Q22) P3-330 cycles +57.09% vs A4",
      close((abl["L1_drop_q22"]["p3_cycles"] / a4_cyc - 1) * 100, abl["L1_drop_q22"]["slowdown_if_dropped_pct"], 0.01) and
      close(abl["L1_drop_q22"]["slowdown_if_dropped_pct"], 57.09, 5e-3), str(abl["L1_drop_q22"]["slowdown_if_dropped_pct"]))
check("fig6 L2 (drop Q5) P3-330 cycles +69.06% vs A4",
      close((abl["L2_drop_q5"]["p3_cycles"] / a4_cyc - 1) * 100, abl["L2_drop_q5"]["slowdown_if_dropped_pct"], 0.01) and
      close(abl["L2_drop_q5"]["slowdown_if_dropped_pct"], 69.06, 5e-3), str(abl["L2_drop_q5"]["slowdown_if_dropped_pct"]))
check("fig6 A4 (S4) P3-330 cycles +0.48% vs A3", close((a4_cyc / a3_cyc - 1) * 100, 0.48, 0.01), f"{(a4_cyc / a3_cyc - 1) * 100:.3f}%")
nb, no = e18["nano_comparison"]["gpu_base"], e18["nano_comparison"]["gpu_opt"]
check("fig6 NanoChat E2E geomean 1.3228x", close(no["e2e_geomean_speedup"], 1.3228, 1e-4), str(no["e2e_geomean_speedup"]))
check("fig6 13-session total time 1582.07 -> 1204.57 ms", close(nb["total_e2e_ms"], 1582.07, 0.01) and close(no["total_e2e_ms"], 1204.57, 0.01))
check("fig6 13-session energy -23.83%", close(no["all13_energy_delta_pct"], -23.83, 0.02), str(no["all13_energy_delta_pct"]))
check("fig6 sqrt5 energy -22.49%", close(no["sqrt5_energy_delta_pct"], -22.49, 0.02), str(no["sqrt5_energy_delta_pct"]))
check("fig6 30-SAIF mean 1304.98 -> 1305.52 mW (+0.04%)",
      close(nb["saif30_mw"], 1304.98, 0.01) and close(no["saif30_mw"], 1305.52, 0.01) and
      close((no["saif30_mw"] / nb["saif30_mw"] - 1) * 100, 0.04, 0.005),
      f"{nb['saif30_mw']:.2f} -> {no['saif30_mw']:.2f} ({((no['saif30_mw'] / nb['saif30_mw'] - 1) * 100):.3f}%)")
check("fig6 0 hardware change / 54.76 mm2", e18["dual_platform_scorecard"]["gpu_sw_only"]["die_area_mm2"] == 54.76)

# ---- Figure 10 / exp2 ----------------------------------------------------
e2 = load("exp2_nano_llm.json")
comps = e2["per_session_comparison"]
bg, cg = e2["modes"]["cpu_base_gate"], e2["modes"]["cpu_cand_gate"]
check("fig10 CPU 13-session total 1080.18 -> 876.82 ms",
      close(bg["total_e2e_ms"], 1080.18, 0.01) and close(cg["total_e2e_ms"], 876.82, 0.01),
      f"{bg['total_e2e_ms']:.2f} -> {cg['total_e2e_ms']:.2f}")
gm_cpu = gm([c["cpu_gate_e2e_speedup"] for c in comps])
check("fig10 CPU E2E geomean 1.2398x", close(gm_cpu, 1.239809, 1e-5), f"{gm_cpu:.6f}")
red = [(1 - c["cpu_cand_gate_e2e_ms"] / c["cpu_base_gate_e2e_ms"]) * 100 for c in comps]
check("fig10 per-session time reduction 17.4-21.1%", close(min(red), 17.39, 0.02) and close(max(red), 21.05, 0.02),
      f"{min(red):.2f}% .. {max(red):.2f}%")
check("fig10 13 sessions 92/79 tokens", sum(c["out_tok_with_eos"] for c in comps) == 92 and sum(c["out_tok_without_eos"] for c in comps) == 79)
check("fig10 CPU cand / GPU baseline GM 1.814x",
      close(gm([c["cpu_cand_vs_gpu_e2e_speedup"] for c in comps]), 1.81416, 1e-4),
      f"{gm([c['cpu_cand_vs_gpu_e2e_speedup'] for c in comps]):.4f}")

# ---- Figure 11 / exp2 ----------------------------------------------------
check("fig11 TTFT p50 (cand) = 23.30 ms", close(cg["ttft_ms_dist"]["p50"], 23.30, 0.005), str(cg["ttft_ms_dist"]["p50"]))
check("fig11 TPOT p50 (cand) = 6.43 ms", close(cg["tpot_ms_dist"]["p50"], 6.43, 0.005), str(cg["tpot_ms_dist"]["p50"]))
check("fig11 ITL p95 (cand) = 7.94 ms", close(cg["itl_ms_dist"]["p95"], 7.94, 0.005), str(cg["itl_ms_dist"]["p95"]))
check("fig11 output tok/s 85.2 -> 104.9 (with EOS)",
      close(bg["overall_output_tok_per_s_with_eos"], 85.17, 0.01) and close(cg["overall_output_tok_per_s_with_eos"], 104.92, 0.01),
      f"{bg['overall_output_tok_per_s_with_eos']:.2f} -> {cg['overall_output_tok_per_s_with_eos']:.2f}")
check("fig11 E2E without EOS (cand) = 90.1 tok/s", close(cg["overall_output_tok_per_s_without_eos"], 90.10, 0.02), str(cg["overall_output_tok_per_s_without_eos"]))

# ---- Figure 12 / exp2 + deliverables ------------------------------------
sq = e2["sqrt5_aligned"]
check("fig12 CPU cand gate 11 tokens, 100.54 ms", len(sq["cpu_cand_gate"]["step_cumulative_ms"]) == 11 and close(sq["cpu_cand_gate"]["e2e_ms"], 100.5416, 1e-4), str(sq["cpu_cand_gate"]["e2e_ms"]))
wall = sq["cpu_cand_gate"]["wall_clock_5runs_s"]["median"]
ratio = wall / (sq["cpu_cand_gate"]["e2e_ms"] / 1000.0)
check("fig12 CPU cand gate wall median 390.04 s; ratio ~3879x",
      close(wall, 390.041291, 1e-4) and close(ratio, 3879.4, 1.0), f"{wall:.5f} s, {ratio:.1f}x")
gsum = json.loads((DELIV / "gpu-p3-optimize" / "results" / "summary.json").read_text(encoding="utf-8"))
g5 = gsum["nano_13"]["sqrt5"]
check("fig12 GPU optimized sqrt5 144.02 ms / 231.94 s",
      close(g5["e2e_ms"], 144.02, 0.01) and close(g5["wall_clock_runs_s"]["median"], 231.939, 1e-4),
      f"{g5['e2e_ms']:.3f} ms / {g5['wall_clock_runs_s']['median']:.3f} s")
check("fig12 four consistent outcomes: CPU cand gate = CPU cand RTL = 100.5 ms", close(sq["cpu_cand_rtl"]["e2e_ms"], 100.5262, 1e-3))

# ---- Figure 13 / exp4 + exp17 + exp18 -----------------------------------
e4 = load("exp4_ppa_energy.json")
e17 = load("exp17_hand_model_vs_sim.json")
sc = e4["saif_comparison"]
pw = e17["b1_3_power_acv2f"]
cpu_s = pw["cpu_openroad_30saif_mw"]
check("fig13 CPU 30-SAIF internal 141.97 / switching 53.39 / total 195.93",
      close(cpu_s["internal"], 141.97, 0.005) and close(cpu_s["switching"], 53.39, 0.005) and close(cpu_s["total"], 195.93, 0.005),
      f"{cpu_s['internal']} / {cpu_s['switching']} / {cpu_s['total']}")
check("fig13 internal share 72.5%", close(cpu_s["internal"] / cpu_s["total"] * 100, 72.5, 0.05),
      f"{cpu_s['internal'] / cpu_s['total'] * 100:.2f}%")
check("fig13 hand alphaCV2f 63.77 mW, +19.44% vs switching",
      close(pw["cpu_hand_total_sw_mw"], 63.77, 0.005) and close(pw["cpu_sw_err_pct"], 19.44, 0.01),
      f"{pw['cpu_hand_total_sw_mw']} mW, +{pw['cpu_sw_err_pct']}%")
check("fig13 CPU 30-SAIF 181.70 -> 195.93 mW (+7.8%)",
      close(sc["cpu_base_saif_mean_mw"], 181.70, 0.005) and close(sc["cpu_cand_30_saif_mean_mw"], 195.93, 0.005) and
      close((sc["cpu_cand_30_saif_mean_mw"] / sc["cpu_base_saif_mean_mw"] - 1) * 100, 7.8, 0.05),
      f"{sc['cpu_base_saif_mean_mw']} -> {sc['cpu_cand_30_saif_mean_mw']}")
check("fig13 CPU/GPU 30-SAIF component sum vs total (rounding difference)",
      abs(cpu_s["internal"] + cpu_s["switching"] + cpu_s["leakage"] - cpu_s["total"]) < 0.2,
      f"{cpu_s['internal'] + cpu_s['switching'] + cpu_s['leakage']:.3f} vs {cpu_s['total']:.3f}")
check("fig13 30-window ranges present",
      sc["cpu_cand_30_saif_range_mw"] == [192.0, 202.0] and close(sc["gpu_30_saif_range_mw"][0], 1304.839, 0.001) and close(sc["gpu_30_saif_range_mw"][1], 1305.082, 0.001),
      str(sc["cpu_cand_30_saif_range_mw"]) + " / " + str(sc["gpu_30_saif_range_mw"]))

# ---- image / output checks ----------------------------------------------
from PIL import Image
for name in ("fig06.png", "fig10.png", "fig11.png", "fig12.png", "fig13.png"):
    p = HERE / name
    im = Image.open(p)
    w_in = im.size[0] / 300.0
    dpi = im.info.get("dpi", (0, 0))[0]
    check(f"{name} 300 dpi, width ~165 mm ({w_in:.3f} in)", close(dpi, 300, 0.01) and 6.3 <= w_in <= 6.5,
          f"{im.size}, dpi={dpi:.1f}")

failed = [c for c in checks if not c[1]]
for label, ok, detail in checks:
    print(("PASS" if ok else "FAIL"), "-", label, ("[" + detail + "]") if detail else "")
print(f"\n{len(checks) - len(failed)}/{len(checks)} checks passed")
if failed:
    raise SystemExit(1)
