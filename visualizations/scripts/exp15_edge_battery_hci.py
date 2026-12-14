#!/usr/bin/env python3
"""Experiment 15: Edge AI Productization Translation — HCI Response Thresholds
and Wearable/Coin-Cell Battery Autonomy Projections (CR2032 / 300mAh / 500mAh).
"""
from __future__ import annotations

import json

from common_viz import EXP_DIR


def main() -> None:
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    e2 = json.loads((EXP_DIR / "exp2_nano_llm.json").read_text())
    e4 = json.loads((EXP_DIR / "exp4_ppa_energy.json").read_text())

    # Jakob Nielsen 100 ms "instantaneous feel" threshold + human reading speeds
    hci_instant_ms = 100.0
    read_normal_tok_s = 7.0
    read_fast_tok_s = 18.0

    platforms_e2 = {
        "cpu_base_gate": e2["modes"]["cpu_base_gate"],
        "cpu_cand_gate": e2["modes"]["cpu_cand_gate"],
        "gpu_signoff": e2["gpu_rtl"],
    }
    fom = {
        "cpu_base_gate": e4["fom_nano_13"]["cpu_base_gate"],
        "cpu_cand_gate": e4["fom_nano_13"]["cpu_cand_gate"],
        "gpu_signoff": e4["fom_nano_13"]["gpu_signoff"],
    }

    hci = {}
    for pk, md in platforms_e2.items():
        ttft_p50 = md["ttft_ms_dist"]["p50"]
        ttft_p95 = md["ttft_ms_dist"]["p95"]
        ttft_max = md["ttft_ms_dist"]["max"]
        e2e_p50 = md["e2e_ms_dist"]["p50"]
        e2e_max = md["e2e_ms_dist"]["max"]
        out_tok_s = md["overall_output_tok_per_s_with_eos"]
        dec_tok_s = md["decode_tok_s_dist"]["p50"]
        hci[pk] = {
            "ttft_p50_ms": ttft_p50,
            "ttft_p95_ms": ttft_p95,
            "ttft_max_ms": ttft_max,
            "e2e_p50_ms": e2e_p50,
            "e2e_max_ms": e2e_max,
            "e2e_within_100ms_sessions": sum(1 for s in md["sessions"] if s["e2e_ms"] <= hci_instant_ms),
            "ttft_within_100ms_sessions": sum(1 for s in md["sessions"] if s["ttft_ms"] <= hci_instant_ms),
            "output_tok_s": out_tok_s,
            "decode_p50_tok_s": dec_tok_s,
            "x_faster_than_normal_read": round(out_tok_s / read_normal_tok_s, 2),
            "x_faster_than_fast_read": round(out_tok_s / read_fast_tok_s, 2),
            "ttft_margin_vs_100ms_x": round(hci_instant_ms / ttft_p50, 2),
        }

    # Battery packs (85% PMIC/DC-DC efficiency; active SAIF session energy + Vectorless leakage standby floor)
    dcdc_eff = 0.85
    # From exp4 vectorless breakdown leakage floor (~0.11 mW for CPU, ~0.85 mW scaled for GPU)
    leak_cpu_base_mw = e4["vectorless_comparison"]["cpu_base"]["groups_mw"]["Total"]["leakage"]
    leak_cpu_cand_mw = e4["vectorless_comparison"]["cpu_cand"]["leakage_mw"]
    leak_gpu_mw = e4["vectorless_comparison"]["gpu_signoff"]["leakage_mw"]

    standby_mw = {
        "cpu_base_gate": leak_cpu_base_mw,
        "cpu_cand_gate": leak_cpu_cand_mw,
        "gpu_signoff": leak_gpu_mw,
    }

    batteries = [
        {"id": "cr2032", "name": "CR2032 纽扣电池 (220 mAh @ 3.0 V)", "energy_j": 0.220 * 3.0 * 3600.0},
        {"id": "watch_300", "name": "智能手表电池 (300 mAh @ 3.7 V)", "energy_j": 0.300 * 3.7 * 3600.0},
        {"id": "wearable_500", "name": "穿戴终端电池 (500 mAh @ 3.7 V)", "energy_j": 0.500 * 3.7 * 3600.0},
    ]

    autonomy = {}
    for bat in batteries:
        usable_j = bat["energy_j"] * dcdc_eff
        per_plat = {}
        for pk in ("cpu_base_gate", "cpu_cand_gate", "gpu_signoff"):
            # Mean 1-session energy (mJ) = total 13-session energy / 13
            mean_query_mj = fom[pk]["energy_mj"] / 13.0
            mean_query_ms = fom[pk]["e2e_ms"] / 13.0
            mean_query_j = mean_query_mj * 1e-3
            total_queries = usable_j / mean_query_j
            cont_hours = total_queries * (mean_query_ms * 1e-3) / 3600.0

            # Intermittent IoT duty cycle: 10 queries/hour (every 360 s), rest in sleep @ leakage floor
            avg_pwr_iot_w = (10.0 * mean_query_j + (3600.0 - 10.0 * mean_query_ms * 1e-3) * (standby_mw[pk] * 1e-3)) / 3600.0
            iot_days = (usable_j / avg_pwr_iot_w) / 86400.0

            per_plat[pk] = {
                "mean_query_mj": round(mean_query_mj, 3),
                "total_queries": round(total_queries, 0),
                "total_k_queries": round(total_queries / 1000.0, 2),
                "continuous_inference_hours": round(cont_hours, 2),
                "iot_10q_per_hr_days": round(iot_days, 2),
            }
        autonomy[bat["id"]] = {**bat, "usable_j_at_85pct_dcdc": round(usable_j, 1), "platforms": per_plat}

    out = {
        "schema_version": 1,
        "hci_thresholds": {"instant_ms": hci_instant_ms, "normal_read_tok_s": read_normal_tok_s, "fast_read_tok_s": read_fast_tok_s},
        "hci_metrics": hci,
        "battery_model": {
            "dcdc_efficiency": dcdc_eff,
            "standby_leakage_mw": standby_mw,
            "autonomy": autonomy,
            "honest_boundary": (
                "Battery runtime scales measured 30-SAIF active energy (mean 13.22 mJ/query CPU v5 vs 158.81 mJ GPU) "
                "with assumed 85% DC-DC efficiency and zero-clock leakage retention standby (excluding off-chip DRAM refresh/IO)."
            ),
        },
    }
    out_p = EXP_DIR / "exp15_edge_battery_hci.json"
    out_p.write_text(json.dumps(out, indent=2) + "\n")
    print(f"Wrote {out_p}")
    c500 = autonomy["wearable_500"]["platforms"]["cpu_cand_gate"]
    g500 = autonomy["wearable_500"]["platforms"]["gpu_signoff"]
    print(
        f"  HCI CPU v5: TTFT p50={hci['cpu_cand_gate']['ttft_p50_ms']:.1f}ms ({hci['cpu_cand_gate']['ttft_margin_vs_100ms_x']}x <100ms), "
        f"{hci['cpu_cand_gate']['output_tok_s']:.1f} tok/s ({hci['cpu_cand_gate']['x_faster_than_fast_read']}x fast read)"
    )
    print(
        f"  500mAh Autonomy: CPU v5={c500['total_k_queries']}k queries ({c500['iot_10q_per_hr_days']}d @10q/h) vs "
        f"GPU={g500['total_k_queries']}k queries ({g500['iot_10q_per_hr_days']}d @10q/h)"
    )


if __name__ == "__main__":
    main()
