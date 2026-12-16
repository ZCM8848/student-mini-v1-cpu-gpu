#!/usr/bin/env python3
"""Cross-checks for group-b figures. Read-only; prints key values from source JSON."""
from __future__ import annotations

import hashlib
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
EXP = ROOT / "visualizations" / "experiments"
GPU = ROOT / "deliverables" / "gpu-p3-optimize" / "results" / "optimized" / "rtl" / "gpu.json"


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def geomean(vals):
    return math.exp(sum(math.log(v) for v in vals) / len(vals))


def boot(vals, n=2000, seed=42):
    rng = random.Random(seed)
    logs = [math.log(v) for v in vals]
    m = len(logs)
    out = []
    for _ in range(n):
        s = 0.0
        for _ in range(m):
            s += logs[rng.randrange(m)]
        out.append(math.exp(s / m))
    out.sort()
    return out[int(0.025 * n)], out[int(0.975 * n)]


def main():
    e1 = load(EXP / "exp1_ops_stats.json")
    e3 = load(EXP / "exp3_arch_ablation.json")
    e6 = load(EXP / "exp6_factorial_2x3.json")
    gpu = load(GPU)
    csum = load(ROOT / "report" / "data" / "cpu_summary.json")
    gsum = load(ROOT / "report" / "data" / "gpu_summary.json")

    # source copies used by the report are identical
    for name in ("exp1_ops_stats.json", "exp3_arch_ablation.json", "exp6_factorial_2x3.json"):
        a = hashlib.sha256((EXP / name).read_bytes()).hexdigest()
        b = hashlib.sha256((ROOT / "report" / "data" / name).read_bytes()).hexdigest()
        print(f"hash {name}: report/data == visualizations/experiments: {a == b}")

    # ---- Fig 7/8/9: CPU gate + GPU optimized per-record ----------------
    cpu = e1["per_record"]
    gr = gpu["records"]
    assert len(cpu) == 1000 and len(gr) == 1000
    cg = e1["cpu_gate_vs_base"]
    print("\n[fig7] CPU gate geomean/CI (stored vs recomputed):")
    for k in ("p1", "p2", "p3", "all"):
        vals = [r["gate_speedup"] for r in cpu if k == "all" or r["operator"] == k]
        lo, hi = boot(vals)
        print(f"  {k}: {cg[k]['geomean_speedup']:.6f} vs {geomean(vals):.6f}; "
              f"stored CI {cg[k]['bootstrap95_ci']} vs recomputed [{lo:.6f}, {hi:.6f}]")
    print("[fig7] GPU optimized geomean/CI (recomputed from per-record):")
    gdefs = [("p1", lambda r: r["operator"] == "p1"),
             ("p2", lambda r: r["operator"] == "p2"),
             ("p3", lambda r: r["operator"] == "p3"),
             ("p3_ok", lambda r: r["operator"] == "p3" and r["actual_status"] == "OK"),
             ("all", lambda r: True)]
    for key, filt in gdefs:
        vals = [r["speedup"] for r in gr if filt(r)]
        lo, hi = boot(vals)
        print(f"  {key}: n={len(vals)} gm={geomean(vals):.6f} CI=[{lo:.6f}, {hi:.6f}]")
    ca = cg["all"]
    print(f"[fig7] CPU total {ca['base_total_cycles']:,} -> {ca['cand_total_cycles']:,} = {ca['total_cycle_speedup']:.4f}x")
    print(f"[fig7] GPU total {gpu['total_cycles_base']:,} -> {gpu['total_cycles_opt']:,} = {gpu['total_speedup_ratio']:.4f}x")
    assert abs(gpu["overall_geomean_speedup"] - 1.2357642191000442) < 1e-12
    assert abs(gsum["test_1000"]["overall_geomean_speedup"] - gpu["overall_geomean_speedup"]) < 1e-12

    # ---- Fig 8 tail claims ---------------------------------------------
    print("\n[fig8] tails:")
    for name, vals in (("CPU gate", [r["gate_speedup"] for r in cpu]),
                       ("GPU opt", [r["speedup"] for r in gr])):
        slower = sum(1 for v in vals if v < 1.0)
        mx = max(1.0 / v for v in vals)
        mn = min(vals)
        inband = sum(1 for v in vals if 1.0 <= v <= 2.4)
        above = sum(1 for v in vals if v > 2.4)
        print(f"  {name}: slower={slower}, max slowdown +{(mx - 1) * 100:.2f}%, min={mn:.4f}, "
              f"in[1.0,2.4]={inband}, >2.4={above}, <0.95={sum(1 for v in vals if v < 0.95)}")
    # caption check for the current report wording
    print("  current report caption claims '绝大部分题落在 1.0–2.4×': "
          f"CPU in-band {sum(1 for r in cpu if 1.0 <= r['gate_speedup'] <= 2.4)}/1000, "
          f"GPU in-band {sum(1 for r in gr if 1.0 <= r['speedup'] <= 2.4)}/1000 "
          f"(GPU below 1.0: {sum(1 for r in gr if r['speedup'] < 1.0)}/1000)")

    # ---- Fig 5: ablation ----------------------------------------------
    cfg = e3["ablation"]["configs"]
    amd = e3["ablation"]["amdahl_analysis"]["p3_ok_250"]
    print("\n[fig5] ablation configs:")
    for k in ("A0", "A1", "A2", "A3", "A4"):
        print(f"  {k}: total={cfg[k]['total_cycles']:,} geomean={cfg[k]['geomean_speedup_vs_a0']:.4f} "
              f"p3_ok={cfg[k]['by_operator']['p3']['speedup_ok_vs_a0']:.4f}")
    print(f"  P3-OK cycles: A0={amd['A0_cycles']:,} A2={amd['A2_m2s_dot16_cycles']:,} "
          f"A3={amd['A3_sw_only_cycles']:,} A4={amd['A4_full_cand_cycles']:,}; naive={amd['naive_multiplicative_estimate_A2_x_A3']}")
    naive = amd["naive_multiplicative_estimate_A2_x_A3"]
    a4 = cfg["A4"]["by_operator"]["p3"]["speedup_ok_vs_a0"]
    a2 = cfg["A2"]["by_operator"]["p3"]["speedup_ok_vs_a0"]
    a3 = cfg["A3"]["by_operator"]["p3"]["speedup_ok_vs_a0"]
    print(f"  A4/naive-1 = +{(a4 / naive - 1) * 100:.1f}%; hardware-package marginal A0->A2 +{(a2 - 1) * 100:.1f}%, "
          f"A3->A4 +{(a4 / a3 - 1) * 100:.1f}%")
    assert abs((a4 / naive - 1) * 100 - 60.9) < 0.05

    # ---- Fig 9: categories + protocol ---------------------------------
    print("\n[fig9] categories (CPU gate gm, CI; GPU opt gm; GPU CI; passes):")
    for ck in ("basic_01_12", "numeric_13_24", "layout_invalid_25_30", "protocol_recovery_31_34"):
        st = cg[ck]
        gvals = [r["speedup"] for r in gr if r["category"] == ck]
        print(f"  {ck}: n={st['count']} CPU {st['geomean_speedup']:.4f} CI {st['bootstrap95_ci']} | "
              f"GPU {gpu['categories'][ck]['geomean_speedup']:.4f} CI {tuple(round(x, 4) for x in boot(gvals))} | "
              f"GPU passed {gpu['categories'][ck]['passed']}/{gpu['categories'][ck]['count']}")
    pr, pg = e1["cpu_protocol_mini_31_32_33"]["rtl"], e1["cpu_protocol_mini_31_32_33"]["gate"]
    gp = gsum["protocol_qualification"]
    print(f"  protocol: CPU RTL {pr['passed']}/{pr['total']}, CPU Gate {pg['passed']}/{pg['total']}, "
          f"GPU {gp['passed']}/{gp['total']}; stalled RTL/Gate {pr['total_stalled_cycles']:,}/{pg['total_stalled_cycles']:,}; "
          f"violations {pr['total_stability_violations']}/{pg['total_stability_violations']}/{gp['total_stability_violations']}")
    print(f"  cpu_summary candidate_gate ops_passed={csum['soc_4grid']['candidate_gate']['ops_passed']}/{csum['soc_4grid']['candidate_gate']['ops_total']}")
    for key in ("MINI-31", "MINI-32", "MINI-33"):
        print(f"  {key}: RTL {pr['by_case_type'][key]['passed']}/{pr['by_case_type'][key]['total']}, "
              f"Gate {pg['by_case_type'][key]['passed']}/{pg['by_case_type'][key]['total']}, "
              f"GPU {gp['by_case_type'][key]['passed']}/{gp['by_case_type'][key]['total']}")

    # ---- Fig 17: factorial --------------------------------------------
    print("\n[fig17] corners:")
    for ek, d in e6["per_corner"].items():
        print(f"  {ek} {d['label']}: total={d['total_cycles']:,} total_x={d['speedup_total_vs_a0']:.4f} "
              f"geomean_x={d['geomean_vs_a0']:.4f} mismatches={d['bit_mismatches_vs_a0']} reg>5%={d['reg_gt_5pct_count']}")
    print("  corners_present:", e6["corners_present"], "| all mismatches zero:",
          all(d["bit_mismatches_vs_a0"] == 0 for d in e6["per_corner"].values()))
    print("  yates all1000:", {k: v["pct_of_a0"] for k, v in e6["yates_effects_all1000"].items()})
    print("  yates p3:", {k: v["pct_of_a0"] for k, v in e6["yates_effects_p3"].items()})


if __name__ == "__main__":
    main()
