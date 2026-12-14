#!/usr/bin/env python3
"""Experiment 3: Profiling hotspots (CPU & GPU), A0-A4 ablation + Amdahl synergy,
CPI & bus-traffic decomposition, OLS analytical cycle model (on final CPU Gate data),
and Roofline compute-vs-memory intensity analysis."""
from __future__ import annotations

import json
import math
import zlib
from collections import defaultdict
from pathlib import Path

import numpy as np

from common_viz import DELIV_ROOT, EXP_DIR

CPU_RES = DELIV_ROOT / "p3-optimize/cpu_evidence/results"
GPU_RES = DELIV_ROOT / "gpu-signoff/gpu_evidence/results"
VECTORS_PATH = DELIV_ROOT / "p3-optimize/rtl/overlay/vectors.jsonl"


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


def compute_op_macs(case_obj: dict) -> tuple[str, int, int]:
    """Compute theoretical INT8 MAC ops & tensor footprint bytes from case shape."""
    c = case_obj["case"]
    op = c["operator"]
    sh = c.get("shape", {})
    if op == "p1":
        q = int(sh.get("query", 1))
        L = int(sh.get("length", 1))
        k = int(sh.get("topk", 1))
        # Sparse attn: Q*K dot products (dim=64 typical? check inputs len) + V gather
        inp = case_obj.get("inputs", {})
        dim = len(inp["query"][0]) if inp.get("query") else 16
        ops = max(1, q * L * dim * 2 + q * k * dim * 2)
        bytes_ideal = max(16, (q * dim + L * dim * 2) * 2)
    elif op == "p2":
        inp = case_obj.get("inputs", {})
        q = int(sh.get("query", len(inp.get("query", []))))
        L = int(sh.get("length", len(inp.get("key", []))))
        dim = len(inp["query"][0]) if inp.get("query") else 16
        ops = max(1, q * L * dim * 4)
        bytes_ideal = max(16, (q * dim + L * dim * 2) * 2)
    else:
        inp = case_obj.get("inputs", {})
        # p3: MoE FFN dot products
        tokens = int(sh.get("tokens", len(inp.get("x", [])) or 1))
        hidden = int(sh.get("hidden", len(inp["x"][0]) if inp.get("x") else 16))
        inter = int(sh.get("intermediate", sh.get("ffn_dim", hidden * 2)))
        topk = int(sh.get("topk", sh.get("active_experts", 2)))
        ops = max(1, tokens * topk * hidden * inter * 4)
        bytes_ideal = max(32, (tokens * hidden + topk * hidden * inter * 2))
    return op, ops, bytes_ideal


def fit_ols_per_operator(vecs_lines: list[dict], recs: dict[int, dict]) -> dict:
    """80/20 deterministic CRC32 holdout OLS cycle predictor: cyc ~ b0 + b1*N_instr + b2*N_bus."""
    res = {}
    for op in ("p1", "p2", "p3"):
        train_X, train_y = [], []
        test_X, test_y = [], []
        for idx, v in enumerate(vecs_lines):
            if v["case"]["operator"] != op:
                continue
            r = recs[idx]
            bus_bytes = r.get("ibus_bytes", 0) + r.get("dbus_bytes", 0)
            row = [1.0, float(r["instructions"]), float(bus_bytes)]
            y = float(r["cycles"])
            h = zlib.crc32(f"{op}:{idx}".encode()) % 5
            if h == 0:
                test_X.append(row)
                test_y.append(y)
            else:
                train_X.append(row)
                train_y.append(y)
        Xtr = np.asarray(train_X, dtype=float)
        ytr = np.asarray(train_y, dtype=float)
        Xte = np.asarray(test_X, dtype=float)
        yte = np.asarray(test_y, dtype=float)
        beta, _, _, _ = np.linalg.lstsq(Xtr, ytr, rcond=None)
        pred_te = Xte @ beta
        rel_err = np.abs(pred_te - yte) / np.maximum(yte, 1.0)
        ss_res = float(np.sum((yte - pred_te) ** 2))
        ss_tot = float(np.sum((yte - np.mean(yte)) ** 2))
        r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 1.0
        # Also standardized sensitivity (beta * std(X) / std(y))
        std_y = float(np.std(ytr)) or 1.0
        std_instr = float(np.std(Xtr[:, 1]))
        std_bus = float(np.std(Xtr[:, 2]))
        res[op] = {
            "train_count": len(train_y),
            "test_count": len(test_y),
            "beta_intercept": round(float(beta[0]), 4),
            "beta_per_instr": round(float(beta[1]), 6),
            "beta_per_bus_byte": round(float(beta[2]), 6),
            "std_coeff_instr": round(float(beta[1] * std_instr / std_y), 4),
            "std_coeff_bus": round(float(beta[2] * std_bus / std_y), 4),
            "holdout_mape_pct": round(float(np.mean(rel_err) * 100.0), 4),
            "holdout_median_ape_pct": round(float(np.median(rel_err) * 100.0), 4),
            "holdout_r2": round(r2, 6),
        }
    return res


def cpi_decomp(a0: dict, a4: dict) -> dict:
    """Exact additive cycle-delta identity: dC = (I1 - I0)*CPI0 + I1*(CPI1 - CPI0)."""
    c0, i0 = a0["total_cycles"], a0["total_instructions"]
    c1, i1 = a4["total_cycles"], a4["total_instructions"]
    cpi0, cpi1 = c0 / i0, c1 / i1
    dc = c1 - c0
    instr_term = (i1 - i0) * cpi0
    cpi_term = i1 * (cpi1 - cpi0)
    b0 = a0["ibus_bytes"] + a0["dbus_bytes"]
    b1 = a4["ibus_bytes"] + a4["dbus_bytes"]
    return {
        "a0_cycles": c0,
        "a4_cycles": c1,
        "a0_instructions": i0,
        "a4_instructions": i1,
        "a0_cpi": round(cpi0, 4),
        "a4_cpi": round(cpi1, 4),
        "a0_bus_bytes": b0,
        "a4_bus_bytes": b1,
        "bus_reduction_pct": round((1.0 - b1 / b0) * 100.0, 2),
        "delta_cycles": dc,
        "instr_reduction_cycles": round(instr_term, 1),
        "cpi_improvement_cycles": round(cpi_term, 1),
        "instr_share_pct": round(instr_term / dc * 100.0, 2),
        "cpi_share_pct": round(cpi_term / dc * 100.0, 2),
    }


def main() -> None:
    cab = json.loads((CPU_RES / "cpu_ablation.json").read_text())
    cprof = json.loads((CPU_RES / "cpu_profiling.json").read_text())
    gprof = json.loads((GPU_RES / "baseline/profiling/gpu_profiling.json").read_text())
    gpu_rtl = json.loads((GPU_RES / "baseline/rtl/gpu.json").read_text())

    vecs_raw = [json.loads(ln) for ln in VECTORS_PATH.read_text().splitlines() if ln.strip()]
    c_gate = load_ops_jsonl(CPU_RES / "candidate/gate/cand_gate_ops_all.jsonl")
    b_gate = load_ops_jsonl(CPU_RES / "baseline/gate/base_gate_ops_all.jsonl")

    # 1. Analytical model on final signoff_v5 gate netlist
    ols_cand = fit_ols_per_operator(vecs_raw, c_gate)
    ols_base = fit_ols_per_operator(vecs_raw, b_gate)

    # 2. CPI & Bus decomposition (Core A0->A4 total + per-op)
    cfgs = cab["configs"]
    cpi_overall = cpi_decomp(cfgs["A0"], cfgs["A4"])
    cpi_per_op = {}
    for op in ("p1", "p2", "p3"):
        o0 = cfgs["A0"]["by_operator"][op]
        o4 = cfgs["A4"]["by_operator"][op]
        cpi_per_op[op] = cpi_decomp(o0, o4)

    # 3. Roofline model across CPU Base Gate, CPU Cand Gate, and GPU RTL
    op_work = defaultdict(lambda: {"ops": 0, "bytes": 0, "count": 0})
    for idx, v in enumerate(vecs_raw):
        op, ops, b_id = compute_op_macs(v)
        op_work[op]["ops"] += ops
        op_work[op]["bytes"] += b_id
        op_work[op]["count"] += 1

    roofline_pts = []
    for plat_label, recs_src in [("CPU Baseline (Gate)", b_gate), ("CPU Candidate v5 (Gate)", c_gate)]:
        for op in ("p1", "p2", "p3"):
            ords = [i for i, v in enumerate(vecs_raw) if v["case"]["operator"] == op]
            tot_cyc = sum(recs_src[i]["cycles"] for i in ords)
            tot_bus = sum(recs_src[i].get("ibus_bytes", 0) + recs_src[i].get("dbus_bytes", 0) for i in ords)
            ops_sum = op_work[op]["ops"]
            oi_ideal = ops_sum / op_work[op]["bytes"]
            oi_bus = ops_sum / max(1, tot_bus)
            ops_per_cyc = ops_sum / max(1, tot_cyc)
            gops = ops_per_cyc * 0.1  # @100 MHz
            roofline_pts.append({
                "platform": plat_label,
                "operator": op.upper(),
                "total_cycles": tot_cyc,
                "total_bus_bytes": tot_bus,
                "ideal_oi_ops_per_byte": round(oi_ideal, 3),
                "measured_oi_ops_per_bus_byte": round(oi_bus, 4),
                "ops_per_cycle": round(ops_per_cyc, 4),
                "gops_at_100mhz": round(gops, 5),
            })

    # Add GPU RTL Roofline points using gpu.json per-op totals
    for op in ("p1", "p2", "p3"):
        gg = gpu_rtl["groups"][op]
        ops_sum = op_work[op]["ops"]
        tot_cyc = gg["cycles_sum"]
        tot_mem = gg["cache_bytes_sum"] + gg["dma_bytes_sum"]
        ops_per_cyc = ops_sum / max(1, tot_cyc)
        roofline_pts.append({
            "platform": "GPU Baseline (RTL)",
            "operator": op.upper(),
            "total_cycles": tot_cyc,
            "total_bus_bytes": tot_mem,
            "ideal_oi_ops_per_byte": round(ops_sum / op_work[op]["bytes"], 3),
            "measured_oi_ops_per_bus_byte": round(ops_sum / max(1, tot_mem), 4),
            "ops_per_cycle": round(ops_per_cyc, 4),
            "gops_at_100mhz": round(ops_per_cyc * 0.1, 5),
        })

    out = {
        "schema_version": 1,
        "ablation": cab,
        "cpu_profiling": cprof,
        "gpu_profiling": {
            "method": gprof["method"],
            "by_operator": gprof["by_operator"],
            "rtl_1000_cycle_share": gprof["rtl_1000_cycle_share"],
        },
        "cpi_bus_decomposition": {"overall": cpi_overall, "by_operator": cpi_per_op},
        "analytical_cycle_model_gate": {"candidate": ols_cand, "baseline": ols_base},
        "roofline_points": roofline_pts,
        "roofline_ceilings_100mhz": {
            "cpu_scalar_peak_ops_per_cyc": 1.0,
            "cpu_dot16_peak_ops_per_cyc": 16.0,
            "cpu_sdram_bus_bw_gb_s": 0.4,
            "gpu_simt_8t_peak_ops_per_cyc": 8.0,
        },
    }
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    out_path = EXP_DIR / "exp3_arch_ablation.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n")
    print(f"Wrote {out_path}")
    print("  CPI overall:", cpi_overall["instr_share_pct"], "% instr,", cpi_overall["cpi_share_pct"], "% CPI, bus -", cpi_overall["bus_reduction_pct"], "%")
    print("  OLS Cand MAPE (%):", {op: ols_cand[op]["holdout_mape_pct"] for op in ("p1", "p2", "p3")})


if __name__ == "__main__":
    main()
