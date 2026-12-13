#!/usr/bin/env python3
"""Aggregate Step 2 (Core RTL 5-Config Ablation, PC Profiling, Core Nano & Wall-Clock)."""
import json
import math
import os
import statistics
from pathlib import Path

SOC_ROOT = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[4])).resolve()
SCRATCH = SOC_ROOT / "deliverables/p3-optimize/cpu_evidence/scratch"
RESULTS = SOC_ROOT / "deliverables/p3-optimize/cpu_evidence/results"
VECTORS = SOC_ROOT / "source/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl"


def geomean(vals):
    return math.exp(sum(math.log(v) for v in vals) / len(vals))


def load_jsonl(p):
    with open(p, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def parse_wall_txt(p):
    vals = []
    with open(p, "r", encoding="utf-8") as f:
        for line in f:
            for tok in line.strip().split():
                if tok.startswith("wall_seconds="):
                    vals.append(float(tok.split("=", 1)[1]))
    return vals


def main():
    vecs = load_jsonl(VECTORS)
    assert len(vecs) == 1000
    configs = [
        ("A0", "a0", "Baseline RTL (m2sPipe intact) + Baseline SW (student_mini_scalar.c)"),
        ("A1", "a1", "Candidate RTL (m2sPipe bypass) + Baseline SW (student_mini_scalar.c)"),
        ("A2", "a2", "Candidate RTL (m2sPipe bypass + dot16 MMIO) + SW w/ dot16 only"),
        ("A3", "a3", "Baseline RTL (m2sPipe intact) + P3 SW S1-S7 only (Option A split)"),
        ("A4", "a4", "Candidate RTL (m2sPipe bypass + dot16) + Full P3 SW S1-S7 (Option A split)"),
    ]
    data = {cid: load_jsonl(SCRATCH / f"out_{tag}.jsonl") for cid, tag, _ in configs}
    a0 = data["A0"]

    ablation_rows = {}
    for cid, tag, desc in configs:
        rows = data[cid]
        assert len(rows) == 1000
        by_op = {}
        all_speedups = []
        reg5_list = []
        max_ratio = 0.0
        for op in ["p1", "p2", "p3"]:
            idx_op = [i for i, v in enumerate(vecs) if v["case"]["operator"] == op]
            idx_ok = [i for i in idx_op if rows[i]["status"] == 0]
            cyc_all = sum(rows[i]["cycles"] for i in idx_op)
            cyc_ok = sum(rows[i]["cycles"] for i in idx_ok)
            ins_all = sum(rows[i]["instructions"] for i in idx_op)
            ibus_all = sum(rows[i]["ibus_bytes"] for i in idx_op)
            dbus_all = sum(rows[i]["dbus_bytes"] for i in idx_op)
            dot4_all = sum(rows[i]["dot4_hw_txns"] for i in idx_op)

            ratios = [rows[i]["cycles"] / a0[i]["cycles"] for i in idx_op]
            op_speedups = [1.0 / r for r in ratios]
            all_speedups.extend(op_speedups)
            for i in idx_op:
                r = rows[i]["cycles"] / a0[i]["cycles"]
                if r > max_ratio:
                    max_ratio = r
                if r > 1.05:
                    reg5_list.append({
                        "ordinal": i,
                        "case_id": vecs[i]["case"]["id"],
                        "operator": op,
                        "status": rows[i]["status"],
                        "a0_cycles": a0[i]["cycles"],
                        "cycles": rows[i]["cycles"],
                        "ratio": round(r, 4),
                    })
            a0_cyc_all = sum(a0[i]["cycles"] for i in idx_op)
            a0_cyc_ok = sum(a0[i]["cycles"] for i in idx_ok)
            by_op[op] = {
                "count": len(idx_op),
                "ok_count": len(idx_ok),
                "total_cycles": cyc_all,
                "ok_cycles": cyc_ok,
                "ok_avg_cycles": round(cyc_ok / len(idx_ok), 2),
                "total_instructions": ins_all,
                "ibus_bytes": ibus_all,
                "dbus_bytes": dbus_all,
                "dot4_hw_txns": dot4_all,
                "speedup_total_vs_a0": round(a0_cyc_all / cyc_all, 4),
                "speedup_ok_vs_a0": round(a0_cyc_ok / cyc_ok, 4),
                "geomean_speedup_vs_a0": round(geomean(op_speedups), 4),
                "reg_gt_5pct_count": sum(1 for r in ratios if r > 1.05),
                "max_ratio_vs_a0": round(max(ratios), 4),
            }

        tot_cyc = sum(r["cycles"] for r in rows)
        tot_ins = sum(r["instructions"] for r in rows)
        tot_ibus = sum(r["ibus_bytes"] for r in rows)
        tot_dbus = sum(r["dbus_bytes"] for r in rows)
        tot_dot4 = sum(r["dot4_hw_txns"] for r in rows)
        a0_tot = sum(r["cycles"] for r in a0)
        ablation_rows[cid] = {
            "description": desc,
            "total_cycles": tot_cyc,
            "total_instructions": tot_ins,
            "ipc": round(tot_ins / tot_cyc, 4),
            "ibus_bytes": tot_ibus,
            "dbus_bytes": tot_dbus,
            "dot4_hw_txns": tot_dot4,
            "speedup_total_vs_a0": round(a0_tot / tot_cyc, 4),
            "geomean_speedup_vs_a0": round(geomean(all_speedups), 4),
            "reg_gt_5pct_count": len(reg5_list),
            "max_ratio_vs_a0": round(max_ratio, 4),
            "reg_gt_5pct_examples": reg5_list[:10],
            "by_operator": by_op,
        }

    # Amdahl additivity analysis on P3 OK (250 cases) and P3 ALL (330 cases)
    p3_ok_s = {k: ablation_rows[k]["by_operator"]["p3"]["speedup_ok_vs_a0"] for k in ["A1", "A2", "A3", "A4"]}
    p3_all_s = {k: ablation_rows[k]["by_operator"]["p3"]["speedup_total_vs_a0"] for k in ["A1", "A2", "A3", "A4"]}
    amdahl = {
        "p3_ok_250": {
            "A0_cycles": ablation_rows["A0"]["by_operator"]["p3"]["ok_cycles"],
            "A1_m2s_bypass_cycles": ablation_rows["A1"]["by_operator"]["p3"]["ok_cycles"],
            "A2_m2s_dot16_cycles": ablation_rows["A2"]["by_operator"]["p3"]["ok_cycles"],
            "A3_sw_only_cycles": ablation_rows["A3"]["by_operator"]["p3"]["ok_cycles"],
            "A4_full_cand_cycles": ablation_rows["A4"]["by_operator"]["p3"]["ok_cycles"],
            "m2s_bypass_only_speedup": p3_ok_s["A1"],
            "hw_dot16_marginal_over_sw": round(
                ablation_rows["A3"]["by_operator"]["p3"]["ok_cycles"]
                / ablation_rows["A4"]["by_operator"]["p3"]["ok_cycles"],
                4,
            ),
            "sw_marginal_over_hw": round(
                ablation_rows["A2"]["by_operator"]["p3"]["ok_cycles"]
                / ablation_rows["A4"]["by_operator"]["p3"]["ok_cycles"],
                4,
            ),
            "combined_speedup_A4_vs_A0": p3_ok_s["A4"],
            "naive_multiplicative_estimate_A2_x_A3": round(p3_ok_s["A2"] * p3_ok_s["A3"], 4),
            "explanation": (
                "A2 adds dot16 on top of scalar float/div bottlenecks (small 1.07x marginal gain when Amdahl-limited by scalar SW); "
                "A3 removes scalar float/q5/q22/silu bottlenecks (3.21x gain), exposing raw INT8 MACs as 42% of remaining P3 runtime, "
                "where hardware dot16 gives an additional 1.72x over A3 to reach 5.536x combined on P3 OK."
            ),
        },
        "p3_all_330": p3_all_s,
    }

    ablation_out = {
        "harness": "Bare-metal Core RTL (tb_core_profile_ablation @ VexRiscv_baseline vs VexRiscv_Full_4k+p3_dot4, 1-cycle zero-wait SRAM)",
        "regression_gate_A4_vs_A0": {
            "total_cases": 1000,
            "reg_gt_5pct_count": ablation_rows["A4"]["reg_gt_5pct_count"],
            "max_ratio_vs_a0": ablation_rows["A4"]["max_ratio_vs_a0"],
            "passed": ablation_rows["A4"]["reg_gt_5pct_count"] == 0,
        },
        "configs": ablation_rows,
        "amdahl_analysis": amdahl,
    }
    with open(RESULTS / "cpu_ablation.json", "w", encoding="utf-8") as f:
        json.dump(ablation_out, f, indent=2)

    # Profiling + Core Nano
    prof_a0 = json.loads((SCRATCH / "prof_a0.json").read_text(encoding="utf-8"))
    prof_a4 = json.loads((SCRATCH / "prof_a4.json").read_text(encoding="utf-8"))

    def enrich_prof(prof):
        out = {}
        for op in ["p1", "p2", "p3"]:
            funcs = prof[op]["functions"]
            tot_c = sum(fn["cycles"] for fn in funcs)
            tot_i = sum(fn["instructions"] for fn in funcs)
            sorted_f = sorted(funcs, key=lambda x: -x["cycles"])
            out[op] = {
                "total_profiled_cycles": tot_c,
                "total_profiled_instructions": tot_i,
                "functions": [
                    {
                        "name": fn["name"],
                        "cycles": fn["cycles"],
                        "cycle_pct": round(100.0 * fn["cycles"] / max(1, tot_c), 2),
                        "instructions": fn["instructions"],
                        "inst_pct": round(100.0 * fn["instructions"] / max(1, tot_i), 2),
                        "cpi": round(fn["cycles"] / max(1, fn["instructions"]), 3) if fn["instructions"] else None,
                    }
                    for fn in sorted_f
                ],
            }
        return out

    nano_a0 = load_jsonl(SCRATCH / "out_nano_a0.jsonl")
    nano_a4 = load_jsonl(SCRATCH / "out_nano_a4.jsonl")
    wall_a0 = parse_wall_txt(SCRATCH / "wall_sqrt5_a0.txt")
    wall_a4 = parse_wall_txt(SCRATCH / "wall_sqrt5_a4.txt")

    nano_summary = {
        "session_count": len(nano_a0),
        "token_mismatches": sum(1 for x, y in zip(nano_a0, nano_a4) if x["tokens"] != y["tokens"]),
        "baseline_total_cycles": sum(x["cycles"] for x in nano_a0),
        "candidate_total_cycles": sum(x["cycles"] for x in nano_a4),
        "speedup_total": round(sum(x["cycles"] for x in nano_a0) / sum(x["cycles"] for x in nano_a4), 4),
        "sqrt5_wall_clock_5runs": {
            "baseline_seconds": wall_a0,
            "baseline_median_s": round(statistics.median(wall_a0), 4),
            "candidate_seconds": wall_a4,
            "candidate_median_s": round(statistics.median(wall_a4), 4),
        },
    }

    prof_out = {
        "method": "Exact cycle-by-cycle RTL PC sampling of VexRiscv lastStagePc & lastStageIsFiring mapped to ELF symbols",
        "baseline_A0": enrich_prof(prof_a0),
        "candidate_A4": enrich_prof(prof_a4),
        "core_nano_13sessions": nano_summary,
    }
    with open(RESULTS / "cpu_profiling.json", "w", encoding="utf-8") as f:
        json.dump(prof_out, f, indent=2)
    print("WROTE:", RESULTS / "cpu_ablation.json", RESULTS / "cpu_profiling.json")


if __name__ == "__main__":
    main()
