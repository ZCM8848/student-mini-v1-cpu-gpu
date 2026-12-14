#!/usr/bin/env python3
"""Experiment 1: 1000-case operator statistics, paired bootstrap CI, category matrix, RTL/Gate parity,
CPU-vs-GPU latency/traffic, and MINI-31/32/33 protocol/reset qualification."""
from __future__ import annotations

import json
import math
import random
from collections import defaultdict
from pathlib import Path

from common_viz import DELIV_ROOT, EXP_DIR

VECTORS_PATH = DELIV_ROOT / "p3-optimize/rtl/overlay/vectors.jsonl"
CPU_RES = DELIV_ROOT / "p3-optimize/cpu_evidence/results"
GPU_RTL_JSON = DELIV_ROOT / "gpu-signoff/gpu_evidence/results/baseline/rtl/gpu.json"


def category_of(case_id: str) -> str:
    num = int(case_id.split("-")[2])
    if 1 <= num <= 12:
        return "basic_01_12"
    if 13 <= num <= 24:
        return "numeric_13_24"
    if 25 <= num <= 30:
        return "layout_invalid_25_30"
    return "protocol_recovery_31_34"


def load_vectors() -> dict[int, dict]:
    out = {}
    for idx, line in enumerate(VECTORS_PATH.read_text().splitlines()):
        if not line.strip():
            continue
        obj = json.loads(line)
        case = obj["case"]
        out[idx] = {
            "ordinal": idx,
            "case_id": case["id"],
            "operator": case["operator"],
            "scenario": case.get("scenario", ""),
            "category": category_of(case["id"]),
            "seed": obj.get("seed", 0),
        }
    return out


def load_ops_jsonl(path: Path) -> dict[int, dict]:
    out = {}
    for line in path.read_text().splitlines():
        s = line.strip()
        if not s or not s.startswith("{"):
            continue
        obj = json.loads(s)
        if "ordinal" in obj:
            out[int(obj["ordinal"])] = obj
    return out


def geomean(vals: list[float]) -> float:
    return math.exp(sum(math.log(max(v, 1e-12)) for v in vals) / len(vals))


def quantile(sorted_vals: list[float], q: float) -> float:
    n = len(sorted_vals)
    if n == 0:
        return 0.0
    if n == 1:
        return sorted_vals[0]
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = min(n - 1, lo + 1)
    frac = pos - lo
    return sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac


def bootstrap_geomean(ratios: list[float], n_boot: int = 2000, seed: int = 42) -> tuple[float, float, float]:
    rng = random.Random(seed)
    logs = [math.log(max(r, 1e-12)) for r in ratios]
    n = len(logs)
    gm = math.exp(sum(logs) / n)
    boots = []
    for _ in range(n_boot):
        s = 0.0
        for _ in range(n):
            s += logs[rng.randrange(n)]
        boots.append(math.exp(s / n))
    boots.sort()
    return gm, quantile(boots, 0.025), quantile(boots, 0.975)


def two_sided_sign_p(ratios: list[float]) -> tuple[int, int, int, float]:
    n_gt = sum(1 for r in ratios if r > 1.0 + 1e-9)
    n_lt = sum(1 for r in ratios if r < 1.0 - 1e-9)
    n_eq = len(ratios) - n_gt - n_lt
    n = n_gt + n_lt
    if n == 0:
        return n_gt, n_lt, n_eq, 1.0
    k = min(n_gt, n_lt)
    # Normal approx with continuity correction, exact sum for n <= 1000 via log-space
    if n <= 1000:
        log2 = math.log(2.0) * n
        lg_n1 = math.lgamma(n + 1)
        p_tail = 0.0
        for i in range(k + 1):
            p_tail += math.exp(lg_n1 - math.lgamma(i + 1) - math.lgamma(n - i + 1) - log2)
        return n_gt, n_lt, n_eq, min(1.0, 2.0 * p_tail)
    z = (abs(n_gt - n / 2.0) - 0.5) / (0.5 * math.sqrt(n))
    return n_gt, n_lt, n_eq, math.erfc(z / math.sqrt(2.0))


def stats_block(base_recs: dict[int, dict], cand_recs: dict[int, dict], ordinals: list[int]) -> dict:
    ratios = [base_recs[i]["cycles"] / cand_recs[i]["cycles"] for i in ordinals]
    b_cyc = [base_recs[i]["cycles"] for i in ordinals]
    c_cyc = [cand_recs[i]["cycles"] for i in ordinals]
    gm, ci_lo, ci_hi = bootstrap_geomean(ratios)
    s_sorted = sorted(ratios)
    n_gt, n_lt, n_eq, pval = two_sided_sign_p(ratios)
    regs = [
        {
            "ordinal": i,
            "ratio_base_over_cand": round(base_recs[i]["cycles"] / cand_recs[i]["cycles"], 4),
            "slowdown_ratio_cand_over_base": round(cand_recs[i]["cycles"] / base_recs[i]["cycles"], 4),
            "base_cycles": base_recs[i]["cycles"],
            "cand_cycles": cand_recs[i]["cycles"],
            "status": cand_recs[i].get("status", -1),
        }
        for i in ordinals
        if cand_recs[i]["cycles"] / base_recs[i]["cycles"] > 1.05
    ]
    return {
        "count": len(ordinals),
        "base_total_cycles": sum(b_cyc),
        "cand_total_cycles": sum(c_cyc),
        "total_cycle_speedup": round(sum(b_cyc) / sum(c_cyc), 6),
        "geomean_speedup": round(gm, 6),
        "bootstrap95_ci": [round(ci_lo, 6), round(ci_hi, 6)],
        "quantiles": {
            "min": round(s_sorted[0], 4),
            "p5": round(quantile(s_sorted, 0.05), 4),
            "p25": round(quantile(s_sorted, 0.25), 4),
            "p50": round(quantile(s_sorted, 0.50), 4),
            "p75": round(quantile(s_sorted, 0.75), 4),
            "p95": round(quantile(s_sorted, 0.95), 4),
            "max": round(s_sorted[-1], 4),
        },
        "sign_test": {"improved": n_gt, "regressed": n_lt, "tied": n_eq, "p_value": pval},
        "regression_gt5pct": regs,
    }


def main() -> None:
    vecs = load_vectors()
    assert len(vecs) == 1000

    b_rtl = load_ops_jsonl(CPU_RES / "baseline/rtl/base_rtl_ops_all.jsonl")
    c_rtl = load_ops_jsonl(CPU_RES / "candidate/rtl/cand_rtl_ops_all.jsonl")
    b_gate = load_ops_jsonl(CPU_RES / "baseline/gate/base_gate_ops_all.jsonl")
    c_gate = load_ops_jsonl(CPU_RES / "candidate/gate/cand_gate_ops_all.jsonl")

    all_ords = list(range(1000))
    by_op = {op: [i for i in all_ords if vecs[i]["operator"] == op] for op in ("p1", "p2", "p3")}
    by_cat = {
        cat: [i for i in all_ords if vecs[i]["category"] == cat]
        for cat in ("basic_01_12", "numeric_13_24", "layout_invalid_25_30", "protocol_recovery_31_34")
    }

    groups = {"all": all_ords, **by_op, **by_cat}
    gate_stats = {k: stats_block(b_gate, c_gate, ords) for k, ords in groups.items()}
    rtl_stats = {k: stats_block(b_rtl, c_rtl, ords) for k, ords in groups.items()}

    # Per-record scatter data (compact)
    per_record = []
    for i in all_ords:
        v = vecs[i]
        per_record.append({
            "ordinal": i,
            "case_id": v["case_id"],
            "operator": v["operator"],
            "category": v["category"],
            "status": c_gate[i].get("status", 0),
            "base_rtl_cyc": b_rtl[i]["cycles"],
            "cand_rtl_cyc": c_rtl[i]["cycles"],
            "rtl_speedup": round(b_rtl[i]["cycles"] / c_rtl[i]["cycles"], 4),
            "base_gate_cyc": b_gate[i]["cycles"],
            "cand_gate_cyc": c_gate[i]["cycles"],
            "gate_speedup": round(b_gate[i]["cycles"] / c_gate[i]["cycles"], 4),
        })

    # RTL vs Gate parity check on candidate & baseline
    cand_gate_rtl_ratios = [c_gate[i]["cycles"] / c_rtl[i]["cycles"] for i in all_ords]
    base_gate_rtl_ratios = [b_gate[i]["cycles"] / b_rtl[i]["cycles"] for i in all_ords]

    # GPU comparison from gpu.json
    gpu_raw = json.loads(GPU_RTL_JSON.read_text())
    gpu_summary = {
        "total_cases": gpu_raw["total_cases"],
        "passed": gpu_raw["passed"],
        "clock_hz": gpu_raw["clock_hz"],
        "groups": gpu_raw["groups"],
        "categories": gpu_raw["categories"],
    }

    # Protocol MINI-31/32/33
    proto_rtl = json.loads((CPU_RES / "candidate/rtl/cpu_protocol.json").read_text())
    proto_gate = json.loads((CPU_RES / "candidate/gate/cpu_protocol.json").read_text())

    out = {
        "schema_version": 1,
        "cpu_gate_vs_base": gate_stats,
        "cpu_rtl_vs_base": rtl_stats,
        "gate_vs_rtl_parity": {
            "candidate_gate_over_rtl_min": round(min(cand_gate_rtl_ratios), 4),
            "candidate_gate_over_rtl_median": round(quantile(sorted(cand_gate_rtl_ratios), 0.5), 4),
            "candidate_gate_over_rtl_max": round(max(cand_gate_rtl_ratios), 4),
            "baseline_gate_over_rtl_median": round(quantile(sorted(base_gate_rtl_ratios), 0.5), 4),
        },
        "gpu_baseline_rtl": gpu_summary,
        "cpu_protocol_mini_31_32_33": {
            "rtl": {k: v for k, v in proto_rtl.items() if k != "records"},
            "gate": {k: v for k, v in proto_gate.items() if k != "records"},
        },
        "per_record": per_record,
    }
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    out_path = EXP_DIR / "exp1_ops_stats.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n")
    print(f"Wrote {out_path}")
    for lvl, st in [("GATE", gate_stats), ("RTL ", rtl_stats)]:
        a = st["all"]
        p3 = st["p3"]
        print(f"  {lvl} All: geomean={a['geomean_speedup']:.4f}x CI={a['bootstrap95_ci']} p={a['sign_test']['p_value']:.2e} | P3={p3['geomean_speedup']:.4f}x CI={p3['bootstrap95_ci']}")


if __name__ == "__main__":
    main()
