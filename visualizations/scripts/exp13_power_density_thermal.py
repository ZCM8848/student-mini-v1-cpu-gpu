#!/usr/bin/env python3
"""Experiment 13: Per-Instance 2D Power Density (mW/mm^2) & Steady-State Silicon
Substrate Thermal Map via 2D Heat Diffusion PDE (cosine eigenmodes).
"""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path

import numpy as np

from common_viz import EXP_DIR, REPO_ROOT

SCRIPT_DIR = Path(__file__).resolve().parent
DIE_W_UM = 5200.0
DIE_H_UM = 4600.0
TILE_UM = 50.0
NX = int(DIE_W_UM / TILE_UM)  # 104
NY = int(DIE_H_UM / TILE_UM)  # 92


def dct2_type2_orthonormal(a: np.ndarray) -> np.ndarray:
    """Fast exact 2D DCT-II via real FFT/matrix multiplication (NY=92, NX=104)."""
    ny, nx = a.shape
    ky = np.arange(ny)[:, None]
    iy = np.arange(ny)[None, :]
    cy = np.cos(math.pi * ky * (iy + 0.5) / ny) * math.sqrt(2.0 / ny)
    cy[0, :] = math.sqrt(1.0 / ny)

    kx = np.arange(nx)[:, None]
    ix = np.arange(nx)[None, :]
    cx = np.cos(math.pi * kx * (ix + 0.5) / nx) * math.sqrt(2.0 / nx)
    cx[0, :] = math.sqrt(1.0 / nx)
    return cy @ a @ cx.T


def idct2_type2_orthonormal(b: np.ndarray) -> np.ndarray:
    ny, nx = b.shape
    ky = np.arange(ny)[:, None]
    iy = np.arange(ny)[None, :]
    cy = np.cos(math.pi * ky * (iy + 0.5) / ny) * math.sqrt(2.0 / ny)
    cy[0, :] = math.sqrt(1.0 / ny)

    kx = np.arange(nx)[:, None]
    ix = np.arange(nx)[None, :]
    cx = np.cos(math.pi * kx * (ix + 0.5) / nx) * math.sqrt(2.0 / nx)
    cx[0, :] = math.sqrt(1.0 / nx)
    return cy.T @ b @ cx


def solve_2d_steady_thermal(power_density_w_m2: np.ndarray, k_si: float = 148.0, t_si_m: float = 300e-6,
                            theta_ja_c_per_w: float = 35.0, t_amb_c: float = 25.0) -> np.ndarray:
    """Solve -k_Si * t_Si * grad^2(dT) + g_pkg * dT = q''(x, y) on 5.2 x 4.6 mm die
    with Neumann adiabatic sidewalls and uniform package thermal conductance g_pkg = 1/(theta_JA * A_die).
    """
    die_w_m = DIE_W_UM * 1e-6
    die_h_m = DIE_H_UM * 1e-6
    a_die_m2 = die_w_m * die_h_m
    g_pkg = 1.0 / (theta_ja_c_per_w * a_die_m2)

    q_hat = dct2_type2_orthonormal(power_density_w_m2)
    ky = np.arange(NY)[:, None] * math.pi / die_h_m
    kx = np.arange(NX)[None, :] * math.pi / die_w_m
    lam = k_si * t_si_m * (kx * kx + ky * ky) + g_pkg
    dt_hat = q_hat / lam
    return t_amb_c + idct2_type2_orthonormal(dt_hat)


def categorize_inst(iname: str, mname: str) -> str:
    if mname.startswith("vortex_sp_"):
        return "sram_macros_12"
    if mname.startswith("student_mini_cpu_rom_"):
        return "rom_macros_25"
    if "clk" in iname.lower() or "__clk" in mname:
        return "cts_clock_tree"
    if "dot4_inst" in iname:
        return "dot4_regs_named"
    if iname.startswith(("VexRiscv", "tag", "storage")):
        return "vexriscv_core"
    if iname.startswith(("accelerator_shell", "litex_", "student_mini_", "build", "rom", "sram", "data", "bank")):
        return "soc_periph_dma"
    return "comb_and_other_logic"


def main() -> None:
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    e4 = json.loads((EXP_DIR / "exp4_ppa_energy.json").read_text())
    saif_total_mw = e4["fom_nano_13"]["cpu_cand_gate"]["power_mw"]  # 195.933 mW
    gpu_saif_mw = e4["fom_nano_13"]["gpu_signoff"]["power_mw"]       # 1304.979 mW

    work = Path("/tmp/viz_exp13")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)
    tsv_path = work / "inst_power.tsv"

    openroad = os.environ.get("OPENROAD_BIN")
    if not openroad:
        cand = "/home/soclab/.local/OpenROAD/bin/openroad"
        openroad = cand if Path(cand).exists() else (shutil.which("openroad") or "openroad")

    env = dict(os.environ, SOC_ROOT=str(REPO_ROOT), OUT_TSV=str(tsv_path))
    print("Running OpenROAD sta::instance_power across all cells...")
    subprocess.run([openroad, "-no_splash", "-exit", str(SCRIPT_DIR / "exp13_inst_power.tcl")], env=env, check=True, capture_output=True, text=True)

    # Tile raw OpenROAD power onto 104 x 92 50-um grid (mW per tile)
    tile_mw_raw = np.zeros((NY, NX), dtype=np.float64)
    tile_area_mm2 = (TILE_UM * 1e-3) ** 2  # 0.0025 mm^2 per 50x50 um tile
    cat_mw = defaultdict(float)
    cat_cnt = defaultdict(int)
    raw_tot_mw = 0.0
    inst_count = 0

    with tsv_path.open("r", errors="replace") as f:
        next(f, None)
        for ln in f:
            parts = ln.rstrip("\n").split("\t")
            if len(parts) < 10:
                continue
            iname, mname = parts[0], parts[1]
            x1, y1, x2, y2 = float(parts[2]), float(parts[3]), float(parts[4]), float(parts[5])
            tot_mw = float(parts[9]) * 1000.0
            inst_count += 1
            raw_tot_mw += tot_mw
            cat = categorize_inst(iname, mname)
            cat_mw[cat] += tot_mw
            cat_cnt[cat] += 1

            ix0 = min(NX - 1, max(0, int(x1 / TILE_UM)))
            ix1 = min(NX - 1, max(0, int(max(x1, x2 - 1e-4) / TILE_UM)))
            iy0 = min(NY - 1, max(0, int(y1 / TILE_UM)))
            iy1 = min(NY - 1, max(0, int(max(y1, y2 - 1e-4) / TILE_UM)))
            ntiles = (ix1 - ix0 + 1) * (iy1 - iy0 + 1)
            tile_mw_raw[iy0:iy1 + 1, ix0:ix1 + 1] += tot_mw / ntiles

    # Scale spatial distribution so total die power equals 30-SAIF mean (195.933 mW)
    scale_to_saif = saif_total_mw / max(1e-9, raw_tot_mw)
    tile_mw_saif = tile_mw_raw * scale_to_saif
    pdens_mw_mm2 = tile_mw_saif / tile_area_mm2  # mW / mm^2  (equivalent to 1e3 W / m^2)
    q_w_m2 = pdens_mw_mm2 * 1000.0
    temp_c = solve_2d_steady_thermal(q_w_m2, k_si=148.0, t_si_m=300e-6, theta_ja_c_per_w=35.0, t_amb_c=25.0)

    die_area_mm2 = (DIE_W_UM * DIE_H_UM) / 1e6
    cpu_avg_pdens = saif_total_mw / die_area_mm2
    gpu_avg_pdens = gpu_saif_mw / 54.76

    # Top hotspot tile
    iy_max, ix_max = np.unravel_index(np.argmax(pdens_mw_mm2), pdens_mw_mm2.shape)
    iy_tmax, ix_tmax = np.unravel_index(np.argmax(temp_c), temp_c.shape)

    npz_path = EXP_DIR / "exp13_power_thermal_grids.npz"
    np.savez_compressed(
        npz_path,
        power_density_mw_mm2=pdens_mw_mm2.astype(np.float32),
        temp_c=temp_c.astype(np.float32),
    )

    out = {
        "schema_version": 1,
        "instances_evaluated": inst_count,
        "vectorless_raw_total_mw": round(raw_tot_mw, 3),
        "saif_scaled_total_mw": round(saif_total_mw, 3),
        "die_area_mm2": die_area_mm2,
        "cpu_die_avg_power_density_mw_mm2": round(cpu_avg_pdens, 3),
        "gpu_die_avg_power_density_mw_mm2": round(gpu_avg_pdens, 3),
        "power_density_stats_mw_mm2": {
            "p50": round(float(np.percentile(pdens_mw_mm2, 50)), 2),
            "p95": round(float(np.percentile(pdens_mw_mm2, 95)), 2),
            "p99": round(float(np.percentile(pdens_mw_mm2, 99)), 2),
            "max": round(float(pdens_mw_mm2.max()), 2),
            "peak_tile_center_um": [round((ix_max + 0.5) * TILE_UM, 1), round((iy_max + 0.5) * TILE_UM, 1)],
        },
        "thermal_model_qfn48": {
            "t_amb_c": 25.0,
            "theta_ja_c_per_w": 35.0,
            "k_si_w_per_mk": 148.0,
            "t_si_um": 300.0,
            "t_min_c": round(float(temp_c.min()), 2),
            "t_avg_c": round(float(temp_c.mean()), 2),
            "t_max_c": round(float(temp_c.max()), 2),
            "delta_t_max_c": round(float(temp_c.max() - 25.0), 2),
            "spatial_gradient_c": round(float(temp_c.max() - temp_c.min()), 3),
            "peak_temp_center_um": [round((ix_tmax + 0.5) * TILE_UM, 1), round((iy_tmax + 0.5) * TILE_UM, 1)],
        },
        "module_power_saif_scaled_mw": {
            k: {
                "count": int(cat_cnt[k]),
                "raw_mw": round(v, 3),
                "saif_scaled_mw": round(v * scale_to_saif, 3),
                "pct": round(v / max(1e-9, raw_tot_mw) * 100.0, 2),
            }
            for k, v in sorted(cat_mw.items(), key=lambda kv: -kv[1])
        },
        "honest_boundary": (
            "Per-cell spatial power extracted from OpenROAD ODB+SPEF STA at TT (1.8V), normalized to "
            "30-SAIF mean (195.93 mW); thermal map solves 1st-order 2D steady-state silicon diffusion "
            "under assumed QFN-48 natural-convection theta_JA = 35 C/W (not 3D package FEA or transient pulse heating)."
        ),
    }
    json_path = EXP_DIR / "exp13_power_density_thermal.json"
    json_path.write_text(json.dumps(out, indent=2) + "\n")
    shutil.rmtree(work, ignore_errors=True)
    print(f"Wrote {json_path} and {npz_path}")
    print(
        f"  Power Density: avg={cpu_avg_pdens:.2f} mW/mm2 (vs GPU {gpu_avg_pdens:.2f}), peak_tile={pdens_mw_mm2.max():.1f} mW/mm2 | "
        f"Thermal: T_avg={temp_c.mean():.2f}C, T_max={temp_c.max():.2f}C (dT_grad={temp_c.max()-temp_c.min():.2f}C)"
    )


if __name__ == "__main__":
    main()
