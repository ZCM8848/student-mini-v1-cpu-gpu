#!/usr/bin/env python3
"""Experiment 4: Apples-to-apples Power, Per-Op/Token Energy, EDP, ADP, EDAP,
tok/s/W, tok/s/mm2, and ISSCC PPA Pareto trade-off evaluation."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from common_viz import DELIV_ROOT, EXP_DIR, SOURCE_ROOT

CPU_RES = DELIV_ROOT / "p3-optimize/cpu_evidence/results"
GPU_RES = DELIV_ROOT / "gpu-signoff/gpu_evidence/results"
BASELINES_CSV = SOURCE_ROOT / "student-mini-v1-cpu-gpu/data/summary/baselines.csv"


def load_baselines_csv() -> dict[tuple[str, str], dict]:
    out = {}
    with BASELINES_CSV.open() as f:
        for row in csv.DictReader(f):
            pw = float(row["power"].split()[0])
            out[(row["platform"], row["operator"])] = {
                "mean_cycles": float(row["mean_cycles"]),
                "power_mw": pw,
                "records": int(row["records"]),
            }
    return out


def compute_fom(name: str, power_mw: float, area_mm2: float, e2e_ms: float, out_tok_w: int, out_tok_wo: int) -> dict:
    energy_mj = power_mw * e2e_ms / 1000.0
    tps_w = out_tok_w / (e2e_ms / 1000.0)
    tps_wo = out_tok_wo / (e2e_ms / 1000.0)
    edp_mj_ms = energy_mj * e2e_ms
    adp_mm2_ms = area_mm2 * e2e_ms
    edap = energy_mj * e2e_ms * area_mm2
    return {
        "label": name,
        "power_mw": round(power_mw, 3),
        "area_mm2": round(area_mm2, 4),
        "e2e_ms": round(e2e_ms, 4),
        "energy_mj": round(energy_mj, 4),
        "mj_per_tok_with_eos": round(energy_mj / out_tok_w, 4),
        "mj_per_tok_without_eos": round(energy_mj / out_tok_wo, 4),
        "tok_per_joule_with_eos": round(out_tok_w / (energy_mj / 1000.0), 2),
        "tok_per_joule_without_eos": round(out_tok_wo / (energy_mj / 1000.0), 2),
        "output_tok_per_s": round(tps_w, 3),
        "tok_per_s_per_w": round(tps_w / (power_mw / 1000.0), 2),
        "tok_per_s_per_mm2": round(tps_w / area_mm2, 4),
        "edp_mj_ms": round(edp_mj_ms, 2),
        "adp_mm2_ms": round(adp_mm2_ms, 2),
        "edap_mj_ms_mm2": round(edap, 1),
    }


def main() -> None:
    cpow = json.loads((CPU_RES / "candidate/power/cpu_power.json").read_text())
    cphys = json.loads((CPU_RES / "candidate/physical/cpu.json").read_text())
    cn_base = json.loads((CPU_RES / "baseline/gate/cpu_nano.json").read_text())
    cn_cand = json.loads((CPU_RES / "candidate/gate/cpu_nano.json").read_text())
    cb_gate = json.loads((CPU_RES / "baseline/gate/cpu.json").read_text())
    cc_gate = json.loads((CPU_RES / "candidate/gate/cpu.json").read_text())

    gvec = json.loads((GPU_RES / "baseline/power/gpu_vectorless.json").read_text())
    gwork = json.loads((GPU_RES / "baseline/power/gpu_workload.json").read_text())
    gphys = json.loads((GPU_RES / "baseline/physical/gpu.json").read_text())
    gn_rtl = json.loads((GPU_RES / "baseline/rtl/gpu_nano.json").read_text())

    bcsv = load_baselines_csv()
    cpu_base_saif_by_op = {op: bcsv[("cpu", op)]["power_mw"] for op in ("p1", "p2", "p3")}
    cpu_base_saif_mean = sum(cpu_base_saif_by_op.values()) / 3.0

    cw = cpow["candidate_workload_saif30"]
    cpu_cand_saif_by_op = {op: cw["by_operator"][op]["mean_mw"] for op in ("p1", "p2", "p3")}
    cpu_cand_saif_mean = cw["workload_30_saif_mean_mw"]

    cpu_die_mm2 = cphys["die_area_um2"] / 1e6
    gpu_die_mm2 = gphys["die_area_mm2"]

    # 1. Per-operator energy on final 1000-case gate runs (mean cycle * SAIF power @100 MHz)
    per_op_energy = {}
    for op in ("p1", "p2", "p3"):
        b_cyc_avg = cb_gate["groups"][op]["cycles_avg"]
        c_cyc_avg = cc_gate["groups"][op]["cycles_avg"]
        b_time_ms = b_cyc_avg / 1e5
        c_time_ms = c_cyc_avg / 1e5
        b_pw = cpu_base_saif_by_op[op]
        c_pw = cpu_cand_saif_by_op[op]
        b_uj = b_pw * b_time_ms
        c_uj = c_pw * c_time_ms
        g_e = gwork["full_1000_per_op_energy"][op]
        per_op_energy[op] = {
            "cpu_base": {
                "mean_cycles": round(b_cyc_avg, 2),
                "time_ms": round(b_time_ms, 4),
                "saif_power_mw": b_pw,
                "energy_uj": round(b_uj, 3),
                "edp_uj_ms": round(b_uj * b_time_ms, 3),
            },
            "cpu_cand": {
                "mean_cycles": round(c_cyc_avg, 2),
                "time_ms": round(c_time_ms, 4),
                "saif_power_mw": c_pw,
                "energy_uj": round(c_uj, 3),
                "edp_uj_ms": round(c_uj * c_time_ms, 3),
                "power_delta_pct": round((c_pw / b_pw - 1.0) * 100.0, 2),
                "energy_delta_pct": round((c_uj / b_uj - 1.0) * 100.0, 2),
                "edp_delta_pct": round(((c_uj * c_time_ms) / (b_uj * b_time_ms) - 1.0) * 100.0, 2),
            },
            "gpu_signoff": {
                "mean_cycles": round(g_e["mean_cycles_1000case"], 2),
                "time_ms": round(g_e["mean_time_ms_100mhz"], 4),
                "saif_power_mw": round(g_e["mean_power_mw"], 3),
                "energy_uj": round(g_e["mean_energy_mj_per_op"] * 1000.0, 2),
            },
        }

    # 2. Nano 13-session & sqrt5 FOMs (SAIF-vs-SAIF)
    b_agg = cn_base["aggregate"]
    c_agg = cn_cand["aggregate"]
    g_agg = gn_rtl["aggregate"]

    fom_nano_13 = {
        "cpu_base_gate": compute_fom(
            "CPU Baseline (Gate + Frozen SAIF)",
            cpu_base_saif_mean, cpu_die_mm2, b_agg["total_e2e_ms"],
            b_agg["total_gen_tokens_with_eos"], b_agg["total_gen_tokens_without_eos"],
        ),
        "cpu_cand_gate": compute_fom(
            "CPU Candidate v5 (Gate + 30-SAIF)",
            cpu_cand_saif_mean, cpu_die_mm2, c_agg["total_e2e_ms"],
            c_agg["total_gen_tokens_with_eos"], c_agg["total_gen_tokens_without_eos"],
        ),
        "gpu_signoff": compute_fom(
            "GPU Signoff (RTL + 30-SAIF)",
            gwork["overall_mean_total_mw"], gpu_die_mm2, g_agg["total_e2e_ms"],
            g_agg["total_gen_tokens_with_eos"], g_agg["total_gen_tokens_without_eos"],
        ),
    }

    s12_b = cn_base["sessions"][12]
    s12_c = cn_cand["sessions"][12]
    s12_g = gn_rtl["sessions"][12]
    fom_sqrt5 = {
        "cpu_base_gate": compute_fom("CPU Baseline sqrt5", cpu_base_saif_mean, cpu_die_mm2, s12_b["e2e_ms"], 11, 10),
        "cpu_cand_gate": compute_fom("CPU Candidate v5 sqrt5", cpu_cand_saif_mean, cpu_die_mm2, s12_c["e2e_ms"], 11, 10),
        "gpu_signoff": compute_fom("GPU Signoff sqrt5", gwork["overall_mean_total_mw"], gpu_die_mm2, s12_g["e2e_ms"], 11, 10),
    }

    # 3. 30-SAIF window details
    cpu_windows = [
        {
            "window": w["window"],
            "operator": w["operator"],
            "seed": w["seed"],
            "cycles": w["cycles"],
            "total_mw": w["total_mw"],
            "energy_uj": w["energy_uj"],
            "groups_mw": {k: w["power_mw"][k]["total"] for k in ("Sequential", "Combinational", "Clock", "Macro")},
            "annotation_cov_pct": w["annotation_coverage_percent"],
        }
        for w in cpow["windows"]
    ]
    gpu_windows = [
        {
            "workload_id": r.get("ordinal", idx),
            "case_id": r.get("case_id", ""),
            "operator": r["operator"],
            "total_mw": round(r["total_mw"], 3),
            "dynamic_mw": round(r["dynamic_mw"], 3),
            "leakage_mw": round(r["leakage_mw"], 4),
            "annotation_cov_pct": r["annotation_percent"],
        }
        for idx, r in enumerate(gwork["records"])
    ]

    out = {
        "schema_version": 1,
        "vectorless_comparison": {
            "cpu_base": cpow["baseline_vectorless"],
            "cpu_cand": {
                "total_mw": cpow["candidate_vectorless"]["total_mw"],
                "dynamic_mw": cpow["candidate_vectorless"]["dynamic_mw"],
                "leakage_mw": cpow["candidate_vectorless"]["leakage_mw"],
                "groups_mw": {k: cpow["candidate_vectorless"]["groups"][k]["total"] for k in cpow["candidate_vectorless"]["groups"]},
            },
            "gpu_signoff": {
                "total_mw": round(gvec["total_mw"], 3),
                "dynamic_mw": round(gvec["dynamic_mw"], 3),
                "leakage_mw": round(gvec["leakage_mw"], 4),
                "groups_mw": {k: round(gvec["groups"][k]["total"], 3) for k in gvec["groups"]},
            },
        },
        "saif_comparison": {
            "cpu_base_frozen_baselines_csv": cpu_base_saif_by_op,
            "cpu_base_saif_mean_mw": round(cpu_base_saif_mean, 3),
            "cpu_cand_30_saif_by_op": cw["by_operator"],
            "cpu_cand_30_saif_mean_mw": cpu_cand_saif_mean,
            "cpu_cand_30_saif_range_mw": cw["workload_30_saif_range_mw"],
            "gpu_30_saif_mean_mw": round(gwork["overall_mean_total_mw"], 3),
            "gpu_30_saif_range_mw": [round(gwork["overall_min_total_mw"], 3), round(gwork["overall_max_total_mw"], 3)],
        },
        "per_operator_energy": per_op_energy,
        "fom_nano_13": fom_nano_13,
        "fom_sqrt5": fom_sqrt5,
        "cpu_30_windows": cpu_windows,
        "gpu_30_windows": gpu_windows,
    }
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    out_path = EXP_DIR / "exp4_ppa_energy.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n")
    print(f"Wrote {out_path}")
    for k, v in fom_nano_13.items():
        print(f"  13-sess {k}: E={v['energy_mj']} mJ, EDP={v['edp_mj_ms']} mJ*ms, {v['tok_per_joule_with_eos']} tok/J, {v['tok_per_s_per_w']} tok/s/W")


if __name__ == "__main__":
    main()
