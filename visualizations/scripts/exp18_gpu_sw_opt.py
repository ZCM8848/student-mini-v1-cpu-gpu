#!/usr/bin/env python3
"""Experiment 18: GPU P3 Pure-Software Optimization, Ablation & Dual-Platform Scorecard.

Extracts all verified metrics from:
  - deliverables/gpu-p3-optimize/results/summary.json
  - deliverables/gpu-p3-optimize/results/optimized/rtl/gpu.json
  - deliverables/gpu-p3-optimize/results/optimized/ablation/gpu_ablation.json
  - deliverables/gpu-signoff/gpu_evidence/results/summary.json
  - deliverables/commercial-crossval/pt_gpu_multicorner/*/global.rpt
  - deliverables/commercial-crossval/pt_gpu_power/power_vectorless.rpt
  - visualizations/experiments/exp{1,2,4}_*.json (for dual-platform comparison)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from common_viz import DELIV_ROOT, EXP_DIR

GPU_OPT_SUMMARY = DELIV_ROOT / "gpu-p3-optimize/results/summary.json"
CPU_OPT_SUMMARY = DELIV_ROOT / "p3-optimize/cpu_evidence/results/summary.json"
GPU_OPT_RTL_FULL = DELIV_ROOT / "gpu-p3-optimize/results/optimized/rtl/gpu.json"
GPU_OPT_ABLATION = DELIV_ROOT / "gpu-p3-optimize/results/optimized/ablation/gpu_ablation.json"
GPU_BASE_SUMMARY = DELIV_ROOT / "gpu-signoff/gpu_evidence/results/summary.json"
PT_GPU_MC_DIR = DELIV_ROOT / "commercial-crossval/pt_gpu_multicorner"
PT_GPU_VEC_RPT = DELIV_ROOT / "commercial-crossval/pt_gpu_power/power_vectorless.rpt"


def _parse_pt_global(rpt_path: Path) -> dict:
    txt = rpt_path.read_text(encoding="utf-8")
    out = {}
    for sec, key in [("Setup violations", "setup"), ("Hold violations", "hold")]:
        idx = txt.find(sec)
        if idx == -1:
            out[key] = {"wns_ns": 0.0, "tns_ns": 0.0, "num": 0, "met": True}
            continue
        sub = txt[idx : idx + 420]
        wns = float(re.search(r"WNS\s+([-\d.]+)", sub).group(1))
        tns = float(re.search(r"TNS\s+([-\d.]+)", sub).group(1))
        num = int(re.search(r"NUM\s+(\d+)", sub).group(1))
        out[key] = {"wns_ns": wns, "tns_ns": tns, "num": num, "met": False}
    return out


def main() -> None:
    g_sum = json.loads(GPU_OPT_SUMMARY.read_text(encoding="utf-8"))
    c_sum = json.loads(CPU_OPT_SUMMARY.read_text(encoding="utf-8"))
    g_rtl = json.loads(GPU_OPT_RTL_FULL.read_text(encoding="utf-8"))
    g_abl = json.loads(GPU_OPT_ABLATION.read_text(encoding="utf-8"))
    g_base = json.loads(GPU_BASE_SUMMARY.read_text(encoding="utf-8"))
    exp1 = json.loads((EXP_DIR / "exp1_ops_stats.json").read_text(encoding="utf-8"))
    exp2 = json.loads((EXP_DIR / "exp2_nano_llm.json").read_text(encoding="utf-8"))
    exp4 = json.loads((EXP_DIR / "exp4_ppa_energy.json").read_text(encoding="utf-8"))

    # 1. GPU 1000-op breakdown across categories and operators
    op_rows = []
    for k, label in [("p1", "P1 VectorAdd"), ("p2", "P2 RMSNorm+MatMul"), ("p3_ok", "P3 Valid (250)"), ("p3", "P3 All (330)"), ("all", "All 1,000 Ops")]:
        g = g_rtl["groups"][k]
        op_rows.append({
            "key": k,
            "label": label,
            "count": g["count"],
            "base_cycles": g["baseline_cycles_sum"],
            "opt_cycles": g["cycles_sum"],
            "geomean_speedup": round(g["geomean_speedup"], 4),
            "total_cycle_speedup": round(g["total_speedup_ratio"], 4),
            "cycle_reduction_pct": round((1.0 - g["cycles_sum"] / g["baseline_cycles_sum"]) * 100.0, 2),
        })

    # Compute P3 invalid/fault (330 - 250 = 80) for clean separation alongside p3_ok
    p3_all = g_rtl["groups"]["p3"]
    p3_ok = g_rtl["groups"]["p3_ok"]
    p3_fault_base = p3_all["baseline_cycles_sum"] - p3_ok["baseline_cycles_sum"]
    p3_fault_opt = p3_all["cycles_sum"] - p3_ok["cycles_sum"]
    op_rows.insert(3, {
        "key": "p3_fault",
        "label": "P3 Invalid/Fault (80)",
        "count": p3_all["count"] - p3_ok["count"],
        "base_cycles": p3_fault_base,
        "opt_cycles": p3_fault_opt,
        "geomean_speedup": round(p3_fault_base / p3_fault_opt, 4),
        "total_cycle_speedup": round(p3_fault_base / p3_fault_opt, 4),
        "cycle_reduction_pct": round((1.0 - p3_fault_opt / p3_fault_base) * 100.0, 2),
    })

    cat_rows = []
    for k, label in [
        ("basic_01_12", "Basic (01-12)"),
        ("numeric_13_24", "Numeric (13-24)"),
        ("layout_invalid_25_30", "Invalid/Fault (25-30)"),
        ("protocol_recovery_31_34", "Protocol Recov (31-34)"),
    ]:
        c = g_rtl["categories"][k]
        cat_rows.append({
            "key": k,
            "label": label,
            "count": c["count"],
            "base_cycles": c["baseline_cycles_sum"],
            "opt_cycles": c["cycles_sum"],
            "geomean_speedup": round(c["geomean_speedup"], 4),
            "total_cycle_speedup": round(c["total_speedup_ratio"], 4),
        })

    # 2. 9-variant ablation & leave-one-out
    abl_order = [
        ("A0_baseline", "A0 Baseline"),
        ("A1_q22", "A1 +Q22"),
        ("A2_q22_q5", "A2 +Q22+Q5"),
        ("A3_q22_q5_silu", "A3 +Q22+Q5+SiLU"),
        ("A4_full", "A4 Full (+Dot16)"),
        ("L1_drop_q22", "L1 Drop Q22"),
        ("L2_drop_q5", "L2 Drop Q5"),
        ("L3_drop_silu", "L3 Drop SiLU"),
        ("L4_drop_dot16", "L4 Drop Dot16"),
    ]
    abl_rows = []
    for vk, vlabel in abl_order:
        v = g_abl["variants"][vk]
        abl_rows.append({
            "key": vk,
            "label": vlabel,
            "description": v["description"],
            "p3_cycles": v["total_cycles"],
            "p3_ok_cycles": v["p3_ok_cycles"],
            "p3_instructions": v["total_instructions"],
            "p3_all_geomean": round(v["p3_all_geomean_speedup_vs_a0"], 4),
            "p3_ok_geomean": round(v["p3_ok_geomean_speedup_vs_a0"], 4),
            "slowdown_if_dropped_pct": round(v["slowdown_pct_when_dropped_vs_a4"], 2),
        })

    # 3. NanoChat 13-prompt E2E + sqrt5 + energy
    g_base_agg = g_base["nano_13_rtl"]["aggregate"]
    g_base_sq5 = g_base["nano_13_rtl"]["sqrt5_session"]
    g_opt_n13 = g_sum["nano_13"]
    g_opt_sq5 = g_opt_n13["sqrt5"]
    g_phys = g_sum["physical_and_power"]

    base_13_energy_mj = round(g_base_agg["total_e2e_ms"] * g_phys["baseline_30_saif_mean_mw"] / 1000.0, 2)
    opt_13_energy_mj = round(g_phys["all_13_sessions_energy_mj"], 2)

    nano_comp = {
        "gpu_base": {
            "total_cycles": g_base_agg["total_cycles"],
            "total_e2e_ms": round(g_base_agg["total_e2e_ms"], 2),
            "ttft_avg_ms": round(g_base_agg["ttft_avg_ms"], 3),
            "tpot_avg_ms": round(g_base_agg["tpot_avg_ms"], 3),
            "saif30_mw": round(g_phys["baseline_30_saif_mean_mw"], 2),
            "all13_energy_mj": base_13_energy_mj,
            "sqrt5_e2e_ms": round(g_base_sq5["e2e_ms"], 2),
            "sqrt5_ttft_ms": round(g_base_sq5["ttft_ms"], 2),
            "sqrt5_tpot_ms": round(g_base_sq5["tpot_ms"], 2),
            "sqrt5_energy_mj": round(g_phys["baseline_sqrt5_energy_mj"], 2),
        },
        "gpu_opt": {
            "total_cycles": g_opt_n13["optimized_total_cycles"],
            "total_e2e_ms": round(g_opt_n13["optimized_total_cycles"] / 1e5, 2),
            "ttft_avg_ms": round(g_opt_n13["ttft_avg_ms"], 3),
            "tpot_avg_ms": round(g_opt_n13["tpot_avg_ms"], 3),
            "e2e_geomean_speedup": round(g_opt_n13["e2e_speedup_geomean"], 4),
            "e2e_total_speedup": round(g_opt_n13["e2e_speedup_total"], 4),
            "ttft_speedup_geomean": round(g_opt_n13["ttft_speedup_geomean"], 4),
            "tpot_speedup_geomean": round(g_opt_n13["tpot_speedup_geomean"], 4),
            "saif30_mw": round(g_phys["optimized_30_saif_mean_mw"], 2),
            "all13_energy_mj": opt_13_energy_mj,
            "all13_energy_delta_pct": round((opt_13_energy_mj - base_13_energy_mj) / base_13_energy_mj * 100.0, 2),
            "sqrt5_e2e_ms": round(g_opt_sq5["e2e_ms"], 2),
            "sqrt5_ttft_ms": round(g_opt_sq5["ttft_ms"], 2),
            "sqrt5_tpot_ms": round(g_opt_sq5["tpot_ms"], 2),
            "sqrt5_energy_mj": round(g_phys["optimized_sqrt5_energy_mj"], 2),
            "sqrt5_energy_delta_pct": round(g_phys["sqrt5_energy_delta_pct"], 2),
        },
    }

    # 4. GPU Commercial PrimeTime 3-corner PVT + PX Vectorless
    pt_corners = {}
    for cdir, clbl in [("tt_025C_1v80", "TT 25C 1.80V"), ("ff_n40C_1v95", "FF -40C 1.95V"), ("ss_100C_1v60", "SS 100C 1.60V")]:
        pt_corners[cdir] = {"label": clbl, **_parse_pt_global(PT_GPU_MC_DIR / cdir / "global.rpt")}

    pt_vec_txt = PT_GPU_VEC_RPT.read_text(encoding="utf-8")
    m_pt = re.search(r"vortex_physical_top\s+([\d.]+)\s+([\d.]+)\s+([\deE.-]+)\s+([\d.]+)", pt_vec_txt)
    pt_power_vec = {
        "internal_w": float(m_pt.group(1)),
        "switching_w": float(m_pt.group(2)),
        "leakage_w": float(m_pt.group(3)),
        "total_w": float(m_pt.group(4)),
    }

    # 5. Dual-Platform A+D Checklist Scorecard
    cpu_gate_all = exp1["cpu_gate_vs_base"]["all"]
    cpu_gate_p3 = exp1["cpu_gate_vs_base"]["p3"]
    dual_scorecard = {
        "cpu_hw_plus_sw": {
            "correctness_1000": "1000/1000 RTL+Gate (0 mismatches)",
            "protocol_mini31_32_33": (
                f"{c_sum['protocol_qualification']['rtl']['passed']}/90 RTL + "
                f"{c_sum['protocol_qualification']['gate']['passed']}/90 Gate PASS"
            ),
            "op_geomean_speedup": round(cpu_gate_all["geomean_speedup"], 4),
            "p3_geomean_speedup": round(cpu_gate_p3["geomean_speedup"], 4),
            "nano_13_e2e_geomean": round(exp2["headline"]["cpu_gate_e2e_geomean_speedup"], 4),
            "nano_13_energy_mj": round(exp4["fom_nano_13"]["cpu_cand_gate"]["energy_mj"], 2),
            "saif30_power_mw": round(exp4["saif_comparison"]["cpu_cand_30_saif_mean_mw"], 2),
            "die_area_mm2": 23.92,
            "hw_re_signoff": "Closed v5_1r1w (WNS +0.312/+0.322 ns)",
        },
        "gpu_sw_only": {
            "correctness_1000": f"{g_sum['test_1000']['rtl_passed']}/1000 RTL+Gate (0 mismatches)",
            "protocol_mini31_32_33": f"{g_sum['protocol_qualification']['passed']}/90 PASS (MINI-31/32/33)",
            "op_geomean_speedup": round(g_sum["test_1000"]["overall_geomean_speedup"], 4),
            "p3_ok_geomean_speedup": round(g_sum["test_1000"]["by_operator"]["p3_ok"]["geomean_speedup"], 4),
            "nano_13_e2e_geomean": round(g_opt_n13["e2e_speedup_geomean"], 4),
            "nano_13_energy_mj": opt_13_energy_mj,
            "saif30_power_mw": round(g_phys["optimized_30_saif_mean_mw"], 2),
            "die_area_mm2": g_phys["die_area_mm2"],
            "hw_re_signoff": "Unmodified signoff_v3 (SW opt only)",
            "rubric_auto_gpu_score": f"{g_sum['rubric_auto_gpu']['optimization_gpu_max_10']['subtotal']}/10",
        },
    }

    out = {
        "schema_version": 1,
        "op_and_group_breakdown": op_rows,
        "category_breakdown": cat_rows,
        "ablation_p3_330": abl_rows,
        "nano_comparison": nano_comp,
        "traffic_summary": g_sum["test_1000"]["traffic_summary"],
        "gpu_pt_multicorner": pt_corners,
        "gpu_pt_vectorless_power": pt_power_vec,
        "dual_platform_scorecard": dual_scorecard,
    }

    EXP_DIR.mkdir(parents=True, exist_ok=True)
    out_p = EXP_DIR / "exp18_gpu_sw_opt.json"
    out_p.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out_p}")
    print(f"  1000 ops geomean={g_sum['test_1000']['overall_geomean_speedup']:.4f}x, p3_ok={g_sum['test_1000']['by_operator']['p3_ok']['geomean_speedup']:.4f}x, tot={g_sum['test_1000']['total_speedup_ratio']:.4f}x")
    print(f"  Nano 13 geomean={g_opt_n13['e2e_speedup_geomean']:.4f}x, E2E={nano_comp['gpu_base']['total_e2e_ms']}->{nano_comp['gpu_opt']['total_e2e_ms']}ms, energy={base_13_energy_mj}->{opt_13_energy_mj}mJ ({nano_comp['gpu_opt']['all13_energy_delta_pct']:+.2f}%)")
    print(f"  sqrt5 energy={nano_comp['gpu_base']['sqrt5_energy_mj']}->{nano_comp['gpu_opt']['sqrt5_energy_mj']}mJ ({nano_comp['gpu_opt']['sqrt5_energy_delta_pct']:+.2f}%), power={g_phys['optimized_30_saif_mean_mw']:.2f}mW")
    print(f"  PT 3-corner: TT=({pt_corners['tt_025C_1v80']['setup']['wns_ns']}/{pt_corners['tt_025C_1v80']['hold']['wns_ns']}), FF=(MET/{pt_corners['ff_n40C_1v95']['hold']['wns_ns']}), SS=({pt_corners['ss_100C_1v60']['setup']['wns_ns']}/{pt_corners['ss_100C_1v60']['hold']['wns_ns']}), PT Vec={pt_power_vec['total_w']:.3f}W")


if __name__ == "__main__":
    main()
