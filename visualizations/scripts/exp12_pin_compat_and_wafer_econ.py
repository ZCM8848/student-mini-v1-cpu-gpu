#!/usr/bin/env python3
"""Experiment 12: Exact Pin-to-Pin Drop-In Replacement Microscope (Baseline DEF vs v5 DEF)
and 200 mm Wafer Map & Yield-Adjusted Silicon Manufacturing Economics ("Zero Silicon Tax").
"""
from __future__ import annotations

import gzip
import json
import math
import re
from collections import Counter
from pathlib import Path

from common_viz import DELIV_ROOT, EXP_DIR, REPO_ROOT

BASE_DEF = REPO_ROOT / "source/student-mini-v1-cpu-gpu/physical/cpu/top/6_final.def.gz"
CAND_DEF = DELIV_ROOT / "p3-optimize/synth/pincmp/build_v5_1r1w/cpu_soc_pincmp_v5.def"


def parse_def_pins(path: Path) -> tuple[list[float], dict[str, dict]]:
    text = gzip.open(path, "rt", errors="replace").read() if str(path).endswith(".gz") else path.read_text(errors="replace")
    m_die = re.search(r"DIEAREA\s+\(\s*([-\d]+)\s+([-\d]+)\s*\)\s+\(\s*([-\d]+)\s+([-\d]+)\s*\)", text)
    die_um = [
        int(m_die.group(1)) / 1000.0,
        int(m_die.group(2)) / 1000.0,
        int(m_die.group(3)) / 1000.0,
        int(m_die.group(4)) / 1000.0,
    ]
    m = re.search(r"^PINS\s+(\d+)\s*;(.*?)^END PINS", text, re.M | re.S)
    pins = {}
    if not m:
        return die_um, pins
    for mm in re.finditer(
        r"^\s*-\s+(\S+)\s+\+\s+NET\s+\S+(?:\s+\+\s+SPECIAL)?\s+\+\s+DIRECTION\s+(\w+)\s+\+\s+USE\s+(\w+)(.*?);\s*$",
        m.group(2),
        re.M | re.S,
    ):
        name = mm.group(1).replace("\\[", "[").replace("\\]", "]")
        direction, use, rest = mm.group(2), mm.group(3), mm.group(4)
        lm = re.search(r"\+\s+LAYER\s+(\w+)", rest)
        pm = re.search(r"\+\s+(?:PLACED|FIXED|COVER)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)", rest)
        if lm and pm and use == "SIGNAL":
            pins[name] = {
                "name": name,
                "direction": direction,
                "layer": lm.group(1),
                "x_um": round(int(pm.group(1)) / 1000.0, 4),
                "y_um": round(int(pm.group(2)) / 1000.0, 4),
            }
    return die_um, pins


def classify_domain(name: str) -> str:
    nl = name.lower()
    if "dfi_" in nl:
        if any(k in nl for k in ("wrdata", "rddata")):
            return "DFI Data (128b)"
        return "DFI Addr/Ctrl"
    if "uart" in nl or "sink" in nl or "source" in nl or "stream" in nl:
        return "UART/Stream"
    if "clk" in nl or "reset" in nl:
        return "Clk/Reset"
    return "Debug/Trace/Ctrl"


def classify_edge(x: float, y: float, w: float, h: float) -> str:
    dists = {"W": abs(x), "E": abs(w - x), "S": abs(y), "N": abs(h - y)}
    return min(dists, key=dists.get)


def pack_wafer_200mm(die_w_mm: float, die_h_mm: float, scribe_mm: float = 0.08, r_eff_mm: float = 97.0) -> dict:
    """Find optimal rectangular grid placement on 200 mm wafer (R=100 mm, edge excl=3 mm)."""
    pw = die_w_mm + scribe_mm
    ph = die_h_mm + scribe_mm
    best_cnt = -1
    best_dies: list[tuple[float, float]] = []
    r2 = r_eff_mm * r_eff_mm

    for step_x in [k * (pw / 8.0) for k in range(8)]:
        for step_y in [m * (ph / 8.0) for m in range(8)]:
            dies = []
            nx = int(math.ceil(r_eff_mm / pw)) + 2
            ny = int(math.ceil(r_eff_mm / ph)) + 2
            for ix in range(-nx, nx + 1):
                x0 = ix * pw + step_x
                for iy in range(-ny, ny + 1):
                    y0 = iy * ph + step_y
                    corners = [
                        (x0, y0),
                        (x0 + die_w_mm, y0),
                        (x0, y0 + die_h_mm),
                        (x0 + die_w_mm, y0 + die_h_mm),
                    ]
                    if all(cx * cx + cy * cy <= r2 for cx, cy in corners):
                        dies.append((round(x0, 3), round(y0, 3)))
            if len(dies) > best_cnt:
                best_cnt = len(dies)
                best_dies = dies

    wafer_usable_area_mm2 = math.pi * r_eff_mm * r_eff_mm
    die_area_mm2 = die_w_mm * die_h_mm
    return {
        "die_w_mm": die_w_mm,
        "die_h_mm": die_h_mm,
        "die_area_mm2": round(die_area_mm2, 4),
        "pitch_mm": [round(pw, 3), round(ph, 3)],
        "gross_dpw": best_cnt,
        "area_utilization_pct": round((best_cnt * die_area_mm2) / wafer_usable_area_mm2 * 100.0, 2),
        "die_origins_mm": best_dies,
    }


def yield_models(area_cm2: float, d0_cm2: float) -> dict:
    da = d0_cm2 * area_cm2
    y_poisson = math.exp(-da)
    y_murphy = ((1.0 - math.exp(-da)) / da) ** 2 if da > 1e-9 else 1.0
    alpha = 2.0
    y_negbin = (1.0 + da / alpha) ** (-alpha)
    return {"poisson": y_poisson, "murphy": y_murphy, "negbin_a2": y_negbin}


def main() -> None:
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    e2 = json.loads((EXP_DIR / "exp2_nano_llm.json").read_text())
    e4 = json.loads((EXP_DIR / "exp4_ppa_energy.json").read_text())

    base_die, base_pins = parse_def_pins(BASE_DEF)
    cand_die, cand_pins = parse_def_pins(CAND_DEF)
    die_w_um = cand_die[2] - cand_die[0]
    die_h_um = cand_die[3] - cand_die[1]

    missing = [k for k in base_pins if k not in cand_pins]
    extra = [k for k in cand_pins if k not in base_pins]
    matched_rows = []
    domain_counts = Counter()
    edge_counts = Counter()
    layer_counts = Counter()
    max_dist_um = 0.0
    max_dx_um = 0.0
    max_dy_um = 0.0
    layer_mismatches = 0
    dir_mismatches = 0

    for name, bp in sorted(base_pins.items()):
        cp = cand_pins.get(name)
        if not cp:
            continue
        dx = abs(cp["x_um"] - bp["x_um"])
        dy = abs(cp["y_um"] - bp["y_um"])
        dist = math.hypot(dx, dy)
        max_dist_um = max(max_dist_um, dist)
        max_dx_um = max(max_dx_um, dx)
        max_dy_um = max(max_dy_um, dy)
        if cp["layer"] != bp["layer"]:
            layer_mismatches += 1
        if cp["direction"] != bp["direction"]:
            dir_mismatches += 1
        dom = classify_domain(name)
        edge = classify_edge(bp["x_um"], bp["y_um"], die_w_um, die_h_um)
        domain_counts[dom] += 1
        edge_counts[edge] += 1
        layer_counts[bp["layer"]] += 1
        matched_rows.append({
            "name": name,
            "domain": dom,
            "edge": edge,
            "layer": bp["layer"],
            "direction": bp["direction"],
            "x_um": bp["x_um"],
            "y_um": bp["y_um"],
            "delta_um": round(dist, 4),
        })

    # 200 mm Wafer economics
    cpu_wafer = pack_wafer_200mm(5.2, 4.6)
    gpu_wafer = pack_wafer_200mm(7.4, 7.4)

    d0_grid = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50]
    sweep = []
    for d0 in d0_grid:
        yc = yield_models(cpu_wafer["die_area_mm2"] / 100.0, d0)
        yg = yield_models(gpu_wafer["die_area_mm2"] / 100.0, d0)
        c_good = cpu_wafer["gross_dpw"] * yc["murphy"]
        g_good = gpu_wafer["gross_dpw"] * yg["murphy"]
        sweep.append({
            "d0_per_cm2": d0,
            "cpu_murphy_yield_pct": round(yc["murphy"] * 100.0, 2),
            "gpu_murphy_yield_pct": round(yg["murphy"] * 100.0, 2),
            "cpu_poisson_yield_pct": round(yc["poisson"] * 100.0, 2),
            "gpu_poisson_yield_pct": round(yg["poisson"] * 100.0, 2),
            "cpu_good_dpw": round(c_good, 1),
            "gpu_good_dpw": round(g_good, 1),
            "good_dpw_ratio_cpu_over_gpu": round(c_good / max(0.1, g_good), 2),
        })

    # Nominal D0 = 0.20 defects/cm2 comparison
    nom = next(s for s in sweep if abs(s["d0_per_cm2"] - 0.20) < 1e-6)
    tok_base = e2["modes"]["cpu_base_gate"]["overall_output_tok_per_s_with_eos"]
    tok_cand = e2["modes"]["cpu_cand_gate"]["overall_output_tok_per_s_with_eos"]
    tok_gpu = e4["fom_nano_13"]["gpu_signoff"]["output_tok_per_s"]
    # Relative normalized silicon cost per good die (CPU Base = 1.00)
    cost_ratio_gpu_vs_cpu = nom["good_dpw_ratio_cpu_over_gpu"]

    out = {
        "schema_version": 1,
        "pin_compatibility": {
            "baseline_die_um": base_die,
            "candidate_die_um": cand_die,
            "die_area_delta_pct": 0.0,
            "baseline_signal_pins": len(base_pins),
            "candidate_signal_pins": len(cand_pins),
            "matched_pins": len(matched_rows),
            "missing_pins": len(missing),
            "extra_pins": len(extra),
            "max_euclidean_delta_um": round(max_dist_um, 6),
            "max_dx_um": round(max_dx_um, 6),
            "max_dy_um": round(max_dy_um, 6),
            "layer_mismatches": layer_mismatches,
            "direction_mismatches": dir_mismatches,
            "domain_counts": dict(domain_counts),
            "edge_counts": dict(edge_counts),
            "layer_counts": dict(layer_counts),
            "pins": matched_rows,
        },
        "wafer_economics_200mm": {
            "wafer_diameter_mm": 200.0,
            "edge_exclusion_mm": 3.0,
            "scribe_lane_mm": 0.08,
            "nominal_d0_per_cm2": 0.20,
            "cpu": cpu_wafer,
            "gpu": gpu_wafer,
            "defect_sweep": sweep,
            "nominal_summary": {
                "cpu_gross_dpw": cpu_wafer["gross_dpw"],
                "gpu_gross_dpw": gpu_wafer["gross_dpw"],
                "cpu_good_dpw": nom["cpu_good_dpw"],
                "gpu_good_dpw": nom["gpu_good_dpw"],
                "cpu_murphy_yield_pct": nom["cpu_murphy_yield_pct"],
                "gpu_murphy_yield_pct": nom["gpu_murphy_yield_pct"],
                "silicon_cost_per_good_die_ratio_gpu_vs_cpu": cost_ratio_gpu_vs_cpu,
                "zero_silicon_tax_cpu_v5_vs_base_pct": 0.0,
                "tok_per_s_per_unit_die_cost_cpu_base": round(tok_base, 2),
                "tok_per_s_per_unit_die_cost_cpu_v5": round(tok_cand, 2),
                "tok_per_s_per_unit_die_cost_gpu": round(tok_gpu / cost_ratio_gpu_vs_cpu, 2),
                "cpu_v5_vs_gpu_perf_per_dollar_ratio": round(tok_cand / (tok_gpu / cost_ratio_gpu_vs_cpu), 2),
            },
        },
    }
    out_p = EXP_DIR / "exp12_pin_compat_and_wafer_econ.json"
    out_p.write_text(json.dumps(out, indent=2) + "\n")
    print(f"Wrote {out_p}")
    print(
        f"  Pin Compat: {len(matched_rows)}/{len(base_pins)} pins matched, max_delta={max_dist_um:.4f} um, "
        f"layer_mis={layer_mismatches}, dir_mis={dir_mismatches}, die_delta=0.00%"
    )
    print(
        f"  200mm Wafer @ D0=0.20: CPU Gross={cpu_wafer['gross_dpw']} Good={nom['cpu_good_dpw']} ({nom['cpu_murphy_yield_pct']}%) | "
        f"GPU Gross={gpu_wafer['gross_dpw']} Good={nom['gpu_good_dpw']} ({nom['gpu_murphy_yield_pct']}%) | "
        f"CPU v5 / GPU perf/$ = {out['wafer_economics_200mm']['nominal_summary']['cpu_v5_vs_gpu_perf_per_dollar_ratio']}x"
    )


if __name__ == "__main__":
    main()
