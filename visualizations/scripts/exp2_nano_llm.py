#!/usr/bin/env python3
"""Experiment 2: 13-session NanoChat LLM serving metrics (TTFT/TPOT/ITL/tok-s),
sqrt5 aligned timeline, hardware-time vs simulation wall-clock separation, and Energy/Token."""
from __future__ import annotations

import json
import math
from pathlib import Path

from common_viz import DELIV_ROOT, EXP_DIR

CPU_RES = DELIV_ROOT / "p3-optimize/cpu_evidence/results"
GPU_RES = DELIV_ROOT / "gpu-signoff/gpu_evidence/results"


def quantile(vals: list[float], q: float) -> float:
    s = sorted(vals)
    if not s:
        return 0.0
    if len(s) == 1:
        return s[0]
    pos = q * (len(s) - 1)
    lo = int(math.floor(pos))
    hi = min(len(s) - 1, lo + 1)
    return s[lo] * (1.0 - (pos - lo)) + s[hi] * (pos - lo)


def summarize_dist(vals: list[float]) -> dict:
    return {
        "count": len(vals),
        "min": round(min(vals), 4),
        "p50": round(quantile(vals, 0.50), 4),
        "mean": round(sum(vals) / len(vals), 4),
        "p90": round(quantile(vals, 0.90), 4),
        "p95": round(quantile(vals, 0.95), 4),
        "p99": round(quantile(vals, 0.99), 4),
        "max": round(max(vals), 4),
    }


def extract_cpu_mode(path: Path) -> dict:
    d = json.loads(path.read_text())
    sessions = d["sessions"]
    ttfts = [s["ttft_ms"] for s in sessions]
    tpots = [s["tpot_ms"] for s in sessions]
    e2es = [s["e2e_ms"] for s in sessions]
    all_itls = [x for s in sessions for x in s["itl_ms"]]
    prefill_tps = [s["prefill_tok_per_s"] for s in sessions]
    decode_tps = [s["decode_tok_per_s"] for s in sessions]
    output_tps = [s["output_tok_per_s"] for s in sessions]

    agg = d["aggregate"]
    tot_in_w = sum(s["input_tokens_with_special"] for s in sessions)
    tot_in_wo = sum(s["input_tokens_without_special"] for s in sessions)
    tot_out_w = agg["total_gen_tokens_with_eos"]
    tot_out_wo = agg["total_gen_tokens_without_eos"]
    tot_e2e_s = agg["total_e2e_ms"] / 1000.0

    return {
        "sessions_total": d["sessions_total"],
        "token_mismatches": d["token_mismatches"],
        "bit_identical": d["bit_identical"],
        "total_cycles": agg["total_cycles"],
        "total_e2e_ms": round(agg["total_e2e_ms"], 4),
        "total_in_with_special": tot_in_w,
        "total_in_without_special": tot_in_wo,
        "total_out_with_eos": tot_out_w,
        "total_out_without_eos": tot_out_wo,
        "overall_output_tok_per_s_with_eos": round(tot_out_w / tot_e2e_s, 4),
        "overall_output_tok_per_s_without_eos": round(tot_out_wo / tot_e2e_s, 4),
        "ttft_ms_dist": summarize_dist(ttfts),
        "tpot_ms_dist": summarize_dist(tpots),
        "itl_ms_dist": summarize_dist(all_itls),
        "e2e_ms_dist": summarize_dist(e2es),
        "prefill_tok_s_dist": summarize_dist(prefill_tps),
        "decode_tok_s_dist": summarize_dist(decode_tps),
        "output_tok_s_dist": summarize_dist(output_tps),
        "sqrt5_wall_clock_5runs_s": d.get("sqrt5_wall_clock_5runs_s"),
        "sessions": [
            {
                "session": s["session"],
                "question": s["question"],
                "domain": s["domain"],
                "in_tok": s["input_tokens_with_special"],
                "out_tok_with_eos": s["output_tokens_with_eos"],
                "out_tok_without_eos": s["output_tokens_without_eos"],
                "cycles": s["cycles"],
                "e2e_ms": s["e2e_ms"],
                "ttft_ms": s["ttft_ms"],
                "tpot_ms": s["tpot_ms"],
                "decode_ms": round(s["e2e_ms"] - s["ttft_ms"], 4),
                "itl_ms": s["itl_ms"],
                "step_cumulative_cycles": s["step_cumulative_cycles"],
                "prefill_tok_per_s": s["prefill_tok_per_s"],
                "decode_tok_per_s": s["decode_tok_per_s"],
                "output_tok_per_s": s["output_tok_per_s"],
                "op_cycles": s.get("op_cycles", {}),
                "speedup_vs_baseline_e2e": s.get("speedup_vs_baseline_e2e"),
            }
            for s in sessions
        ],
    }


def main() -> None:
    modes = {
        "cpu_base_rtl": extract_cpu_mode(CPU_RES / "baseline/rtl/cpu_nano.json"),
        "cpu_cand_rtl": extract_cpu_mode(CPU_RES / "candidate/rtl/cpu_nano.json"),
        "cpu_base_gate": extract_cpu_mode(CPU_RES / "baseline/gate/cpu_nano.json"),
        "cpu_cand_gate": extract_cpu_mode(CPU_RES / "candidate/gate/cpu_nano.json"),
    }

    # GPU RTL nano
    gn = json.loads((GPU_RES / "baseline/rtl/gpu_nano.json").read_text())
    gn_sess = gn["sessions"]
    g_agg = gn["aggregate"]
    g_e2e_s = g_agg["total_e2e_ms"] / 1000.0
    gpu_rtl = {
        "sessions_total": gn["sessions_total"],
        "token_mismatches": gn["token_mismatches"],
        "bit_identical": gn["bit_identical"],
        "total_cycles": g_agg["total_cycles"],
        "total_e2e_ms": round(g_agg["total_e2e_ms"], 4),
        "total_out_with_eos": g_agg["total_gen_tokens_with_eos"],
        "total_out_without_eos": g_agg["total_gen_tokens_without_eos"],
        "overall_output_tok_per_s_with_eos": round(g_agg["total_gen_tokens_with_eos"] / g_e2e_s, 4),
        "overall_output_tok_per_s_without_eos": round(g_agg["total_gen_tokens_without_eos"] / g_e2e_s, 4),
        "ttft_ms_dist": summarize_dist([s["ttft_ms"] for s in gn_sess]),
        "tpot_ms_dist": summarize_dist([s["tpot_ms"] for s in gn_sess]),
        "itl_ms_dist": summarize_dist([x for s in gn_sess for x in s["itl_ms"]]),
        "e2e_ms_dist": summarize_dist([s["e2e_ms"] for s in gn_sess]),
        "prefill_tok_s_dist": summarize_dist([s["prefill_tok_per_s"] for s in gn_sess]),
        "decode_tok_s_dist": summarize_dist([s["decode_tok_per_s"] for s in gn_sess]),
        "output_tok_s_dist": summarize_dist([s["output_tok_per_s"] for s in gn_sess]),
        "sqrt5_wall_clock_5runs_s": gn.get("sqrt5_wall_clock_5runs_s"),
        "sessions": [
            {
                "session": s["session"],
                "question": s["question"],
                "domain": s["domain"],
                "in_tok": s["input_tokens_with_special"],
                "out_tok_with_eos": s["output_tokens_with_eos"],
                "out_tok_without_eos": s["output_tokens_without_eos"],
                "cycles": s["cycles"],
                "e2e_ms": s["e2e_ms"],
                "ttft_ms": s["ttft_ms"],
                "tpot_ms": s["tpot_ms"],
                "decode_ms": round(s["e2e_ms"] - s["ttft_ms"], 4),
                "itl_ms": s["itl_ms"],
                "step_cumulative_cycles": s["step_cumulative_cycles"],
                "prefill_tok_per_s": s["prefill_tok_per_s"],
                "decode_tok_per_s": s["decode_tok_per_s"],
                "output_tok_per_s": s["output_tok_per_s"],
                "wall_clock_s": s.get("wall_clock_s"),
            }
            for s in gn_sess
        ],
    }

    # GPU Gate 13-session parity + sqrt5 gate summary
    gn13_gate = json.loads((GPU_RES / "baseline/gate/gpu_nano_13.json").read_text())
    gsqrt5_gate = json.loads((GPU_RES / "baseline/gate/gpu_nano_sqrt5.json").read_text())

    # sqrt5 aligned 11 tokens (session 12)
    sqrt5 = {}
    for k, m in [*modes.items(), ("gpu_rtl", gpu_rtl)]:
        s12 = m["sessions"][12]
        assert "根号5" in s12["question"], s12["question"]
        sqrt5[k] = {
            "cycles": s12["cycles"],
            "e2e_ms": s12["e2e_ms"],
            "ttft_ms": s12["ttft_ms"],
            "tpot_ms": s12["tpot_ms"],
            "decode_ms": s12["decode_ms"],
            "step_cumulative_ms": [round(c / 1e5, 4) for c in s12["step_cumulative_cycles"]],
            "itl_ms": s12["itl_ms"],
            "output_tok_per_s": s12["output_tok_per_s"],
            "wall_clock_5runs_s": m["sqrt5_wall_clock_5runs_s"],
        }

    # Energy per token from power logs
    cpow = json.loads((CPU_RES / "candidate/power/cpu_power.json").read_text())
    gpow = json.loads((GPU_RES / "baseline/power/gpu_workload.json").read_text())
    cand_saif_mw = cpow["candidate_workload_saif30"]["workload_30_saif_mean_mw"]
    gpu_saif_mw = gpow["overall_mean_total_mw"]

    # Attach CPU Gate Base vs Cand per-session speedups
    per_session_cmp = []
    for idx in range(13):
        bg = modes["cpu_base_gate"]["sessions"][idx]
        cg = modes["cpu_cand_gate"]["sessions"][idx]
        gr = gpu_rtl["sessions"][idx]
        per_session_cmp.append({
            "session": idx,
            "question": cg["question"],
            "domain": cg["domain"],
            "out_tok_with_eos": cg["out_tok_with_eos"],
            "out_tok_without_eos": cg["out_tok_without_eos"],
            "cpu_base_gate_e2e_ms": bg["e2e_ms"],
            "cpu_cand_gate_e2e_ms": cg["e2e_ms"],
            "gpu_rtl_e2e_ms": gr["e2e_ms"],
            "cpu_gate_e2e_speedup": round(bg["e2e_ms"] / cg["e2e_ms"], 4),
            "cpu_gate_ttft_speedup": round(bg["ttft_ms"] / cg["ttft_ms"], 4),
            "cpu_gate_tpot_speedup": round(bg["tpot_ms"] / cg["tpot_ms"], 4),
            "cpu_cand_vs_gpu_e2e_speedup": round(gr["e2e_ms"] / cg["e2e_ms"], 4),
            "cpu_cand_energy_mj": round(cg["e2e_ms"] * cand_saif_mw / 1000.0, 4),
            "cpu_cand_mj_per_tok_with_eos": round((cg["e2e_ms"] * cand_saif_mw / 1000.0) / cg["out_tok_with_eos"], 4),
            "gpu_energy_mj": round(gr["e2e_ms"] * gpu_saif_mw / 1000.0, 4),
            "gpu_mj_per_tok_with_eos": round((gr["e2e_ms"] * gpu_saif_mw / 1000.0) / gr["out_tok_with_eos"], 4),
        })

    geomean_e2e = math.exp(sum(math.log(x["cpu_gate_e2e_speedup"]) for x in per_session_cmp) / 13.0)
    out = {
        "schema_version": 1,
        "modes": modes,
        "gpu_rtl": gpu_rtl,
        "gpu_gate_13_parity": {
            "sessions_total": gn13_gate["sessions_total"],
            "all_pass": gn13_gate["all_pass"],
            "total_gate_checked_cycles": gn13_gate["total_gate_checked_cycles"],
            "total_gate_mismatched_cycles": gn13_gate["total_gate_mismatched_cycles"],
            "sqrt5_gate": {k: gsqrt5_gate.get(k) for k in ("decoded_answer", "token_parity_all_4_modes", "netlist_sha256", "rtl_trace_info")},
        },
        "sqrt5_aligned": sqrt5,
        "per_session_comparison": per_session_cmp,
        "headline": {
            "cpu_gate_e2e_geomean_speedup": round(geomean_e2e, 6),
            "cpu_gate_e2e_total_speedup": round(modes["cpu_base_gate"]["total_e2e_ms"] / modes["cpu_cand_gate"]["total_e2e_ms"], 6),
            "cpu_cand_vs_gpu_total_e2e_speedup": round(gpu_rtl["total_e2e_ms"] / modes["cpu_cand_gate"]["total_e2e_ms"], 4),
            "cpu_cand_saif_mean_mw": cand_saif_mw,
            "gpu_saif_mean_mw": gpu_saif_mw,
            "cpu_cand_total_energy_13_mj": round(modes["cpu_cand_gate"]["total_e2e_ms"] * cand_saif_mw / 1000.0, 4),
            "gpu_total_energy_13_mj": round(gpu_rtl["total_e2e_ms"] * gpu_saif_mw / 1000.0, 4),
        },
    }
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    out_path = EXP_DIR / "exp2_nano_llm.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n")
    print(f"Wrote {out_path}")
    print(f"  CPU Gate Nano: total={modes['cpu_cand_gate']['total_e2e_ms']} ms (vs Base {modes['cpu_base_gate']['total_e2e_ms']} ms, geomean={geomean_e2e:.4f}x)")
    print(f"  CPU TTFT p50={modes['cpu_cand_gate']['ttft_ms_dist']['p50']} ms | TPOT p50={modes['cpu_cand_gate']['tpot_ms_dist']['p50']} ms | ITL p95={modes['cpu_cand_gate']['itl_ms_dist']['p95']} ms")
    print(f"  GPU RTL Nano: total={gpu_rtl['total_e2e_ms']} ms | TTFT p50={gpu_rtl['ttft_ms_dist']['p50']} ms | TPOT p50={gpu_rtl['tpot_ms_dist']['p50']} ms")


if __name__ == "__main__":
    main()
