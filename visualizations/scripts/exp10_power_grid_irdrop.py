#!/usr/bin/env python3
"""Experiment 10: OpenROAD PDNSim Static IR-Drop & Electromigration Analysis
on post_signoff_v5.odb + cpu_soc_pincmp_v5.spef (C4/Full Grid vs 8-Pad Perimeter Wirebond).
"""
from __future__ import annotations

import csv
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np

from common_viz import EXP_DIR, REPO_ROOT

SCRIPT_DIR = Path(__file__).resolve().parent
DIE_W_UM = 5200.0
DIE_H_UM = 4600.0
TILE_UM = 50.0
NX = int(DIE_W_UM / TILE_UM)  # 104
NY = int(DIE_H_UM / TILE_UM)  # 92

# 8 perimeter wirebond pads aligned onto real VDD met5 stripe centers (see ODB met5 pitch 27.2 um)
WIREBOND_8PADS_UM = [
    (1300.0, 49.0, 120.0),
    (3900.0, 49.0, 120.0),
    (1300.0, 4564.2, 120.0),
    (3900.0, 4564.2, 120.0),
    (50.0, 1137.0, 120.0),
    (50.0, 3449.0, 120.0),
    (5150.0, 1137.0, 120.0),
    (5150.0, 3449.0, 120.0),
]


def parse_pdnsim_log(log_text: str) -> dict:
    sections = {}
    chunks = re.split(r"===\s*(CASE\d+_\w+)\s*===", log_text)
    for i in range(1, len(chunks), 2):
        cname = chunks[i]
        body = chunks[i + 1]
        rec = {"raw_excerpt": [ln.strip() for ln in body.splitlines() if ln.strip() and not ln.strip().startswith("#")]}

        def grab(pat: str, cast=float):
            m = re.search(pat, body)
            return cast(m.group(1)) if m else None

        rec["all_shapes_connected"] = "All shapes on net" in body and "are connected." in body
        rec["total_power_w"] = grab(r"Total power\s*:\s*([0-9.eE+-]+)\s*W")
        rec["supply_voltage_v"] = grab(r"Supply voltage\s*:\s*([0-9.eE+-]+)\s*V")
        rec["worstcase_voltage_v"] = grab(r"Worstcase voltage\s*:\s*([0-9.eE+-]+)\s*V")
        rec["average_voltage_v"] = grab(r"Average voltage\s*:\s*([0-9.eE+-]+)\s*V")
        rec["avg_ir_drop_v"] = grab(r"Average IR drop\s*:\s*([0-9.eE+-]+)\s*V")
        rec["worst_ir_drop_v"] = grab(r"Worstcase IR drop\s*:\s*([0-9.eE+-]+)\s*V")
        rec["pct_drop"] = grab(r"Percentage drop\s*:\s*([0-9.eE+-]+)\s*%")
        rec["max_current_a"] = grab(r"Maximum current\s*:\s*([0-9.eE+-]+)\s*A")
        rec["avg_current_a"] = grab(r"Average current\s*:\s*([0-9.eE+-]+)\s*A")
        rec["num_resistors"] = grab(r"Number of resistors\s*:\s*(\d+)", int)
        sections[cname] = rec
    return sections


def grid_from_voltage_csv(csv_path: Path, ref_v: float, is_ground: bool = False) -> tuple[np.ndarray, dict]:
    """Tile worst IR-drop / ground bounce (mV) onto 104x92 (50 um) grid."""
    grid_max = np.zeros((NY, NX), dtype=np.float32)
    counts = np.zeros((NY, NX), dtype=np.int32)
    worst_pt = {"mv": -1.0, "x_um": 0.0, "y_um": 0.0, "inst": "", "layer": ""}
    all_vals = []

    with csv_path.open("r", newline="", errors="replace") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        for row in reader:
            if len(row) < 6:
                continue
            try:
                x = float(row[3])
                y = float(row[4])
                v = float(row[5])
            except ValueError:
                continue
            drop_mv = (v - ref_v) * 1000.0 if is_ground else (ref_v - v) * 1000.0
            drop_mv = max(0.0, drop_mv)
            all_vals.append(drop_mv)
            ix = min(NX - 1, max(0, int(x / TILE_UM)))
            iy = min(NY - 1, max(0, int(y / TILE_UM)))
            counts[iy, ix] += 1
            if drop_mv > grid_max[iy, ix]:
                grid_max[iy, ix] = drop_mv
            if drop_mv > worst_pt["mv"]:
                worst_pt = {"mv": round(drop_mv, 4), "x_um": round(x, 2), "y_um": round(y, 2), "inst": row[0], "layer": row[2]}

    arr = np.asarray(all_vals, dtype=float)
    stats = {
        "nodes": int(arr.size),
        "avg_mv": round(float(arr.mean()), 4),
        "p95_mv": round(float(np.percentile(arr, 95)), 4),
        "p99_mv": round(float(np.percentile(arr, 99)), 4),
        "max_mv": round(float(arr.max()), 4),
        "worst_hotspot": worst_pt,
    }
    return grid_max, stats


def grid_from_em_csv(csv_path: Path) -> tuple[np.ndarray, dict]:
    """Tile max resistor branch current (uA) onto 104x92 (50 um) grid."""
    grid_max = np.zeros((NY, NX), dtype=np.float32)
    max_ua = 0.0
    max_loc = (0.0, 0.0)
    total = 0
    over_50ua = 0

    with csv_path.open("r", newline="", errors="replace") as f:
        reader = csv.reader(f)
        first = next(reader, None) or []
        hdr = [h.strip().lower() for h in first]
        # Detect whether first line is header or numeric data
        has_hdr = any(any(c.isalpha() for c in cell) for cell in first)
        i_idx, x_idx, y_idx = None, None, None
        if has_hdr:
            i_idx = next((k for k, h in enumerate(hdr) if "curr" in h or h in ("i", "j", "em")), None)
            x_idx = next((k for k, h in enumerate(hdr) if "node0 x" in h or h.startswith("x") or " x" in h), None)
            y_idx = next((k for k, h in enumerate(hdr) if "node0 y" in h or h.startswith("y") or " y" in h), None)

        def process_row(row: list[str], ii: int, xi: int, yi: int) -> None:
            nonlocal total, over_50ua, max_ua, max_loc
            try:
                ua = abs(float(row[ii])) * 1e6
                x = float(row[xi])
                y = float(row[yi])
            except (ValueError, IndexError):
                return
            total += 1
            if ua > 50.0:
                over_50ua += 1
            ix = min(NX - 1, max(0, int(x / TILE_UM)))
            iy = min(NY - 1, max(0, int(y / TILE_UM)))
            if ua > grid_max[iy, ix]:
                grid_max[iy, ix] = ua
            if ua > max_ua:
                max_ua = ua
                max_loc = (round(x, 2), round(y, 2))

        if i_idx is None or x_idx is None or y_idx is None:
            # Inspect sample numeric row to auto-detect (current, x, y) columns:
            sample = first if not has_hdr else (next(reader, None) or [])
            nums = []
            for k, v in enumerate(sample):
                try:
                    nums.append((k, float(v)))
                except ValueError:
                    pass
            # OpenROAD em_outfile typically: Current, X1, Y1, X2, Y2 or Current, Resist, X, Y
            # Current magnitude is < 0.05 A; coordinates are >= 0 and <= 5200
            cand_coords = [k for k, val in nums if 0.5 <= val <= 5200.0]
            cand_cur = [k for k, val in nums if 0.0 <= abs(val) < 0.05]
            i_idx = cand_cur[0] if cand_cur else 0
            x_idx = cand_coords[0] if len(cand_coords) >= 1 else 2
            y_idx = cand_coords[1] if len(cand_coords) >= 2 else 3
            if not has_hdr and first:
                process_row(first, i_idx, x_idx, y_idx)
            elif has_hdr and sample:
                process_row(sample, i_idx, x_idx, y_idx)

        for row in reader:
            process_row(row, i_idx, x_idx, y_idx)

    return grid_max, {
        "resistor_branches": total,
        "max_current_ua": round(max_ua, 3),
        "max_loc_um": list(max_loc),
        "branches_over_50ua": over_50ua,
        "em_csv_first_row": first,
    }


def main() -> None:
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    work = Path("/tmp/viz_exp10")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)

    # Write OpenROAD PDNSim vsrc file (4 values required per line: x,y,size,voltage)
    vsrc_p = work / "vdd_wirebond_8pad.vsrc"
    vsrc_p.write_text("\n".join(f"{x:.1f},{y:.1f},{sz:.1f},1.8" for x, y, sz in WIREBOND_8PADS_UM) + "\n")

    openroad = os.environ.get("OPENROAD_BIN")
    if not openroad:
        cand = "/home/soclab/.local/OpenROAD/bin/openroad"
        openroad = cand if Path(cand).exists() else (shutil.which("openroad") or "openroad")

    env = dict(os.environ, SOC_ROOT=str(REPO_ROOT), OUT_DIR=str(work))
    print("Running OpenROAD PDNSim (VDD full, VDD 8-pad wirebond stress, VSS full)...")
    proc = subprocess.run(
        [openroad, "-no_splash", "-exit", str(SCRIPT_DIR / "exp10_irdrop.tcl")],
        env=env,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        print("STDOUT tail:\n" + "\n".join(proc.stdout.splitlines()[-40:]))
        print("STDERR tail:\n" + "\n".join(proc.stderr.splitlines()[-40:]))
        raise subprocess.CalledProcessError(proc.returncode, proc.args)
    full_log = proc.stdout + "\n" + proc.stderr
    sections = parse_pdnsim_log(full_log)

    vdd_c4_grid, vdd_c4_stats = grid_from_voltage_csv(work / "vdd_c4.csv", 1.8, is_ground=False)
    vdd_wb_grid, vdd_wb_stats = grid_from_voltage_csv(work / "vdd_wb.csv", 1.8, is_ground=False)
    vss_c4_grid, vss_c4_stats = grid_from_voltage_csv(work / "vss_c4.csv", 0.0, is_ground=True)
    em_wb_grid, em_wb_stats = grid_from_em_csv(work / "vdd_wb_em.csv")

    npz_path = EXP_DIR / "exp10_irdrop_grids.npz"
    np.savez_compressed(
        npz_path,
        vdd_c4_drop_mv=vdd_c4_grid,
        vdd_wb_drop_mv=vdd_wb_grid,
        vss_c4_bounce_mv=vss_c4_grid,
        vdd_wb_em_ua=em_wb_grid,
    )

    out = {
        "schema_version": 1,
        "design": "cpu_student_mini_physical_top_asic (post_signoff_v5)",
        "die_um": [DIE_W_UM, DIE_H_UM],
        "tile_um": TILE_UM,
        "nominal_vdd_v": 1.8,
        "signoff_5pct_limit_mv": 90.0,
        "wirebond_8pads_um": WIREBOND_8PADS_UM,
        "pdnsim_reports": sections,
        "vdd_c4_full_grid": vdd_c4_stats,
        "vdd_wirebond_8pad_stress": {**vdd_wb_stats, "em": em_wb_stats},
        "vss_c4_full_grid": vss_c4_stats,
        "honest_boundary": (
            "Static vectorless OpenROAD PDNSim (post-route ODB + OpenRCX SPEF) at 1.8V TT; "
            "dynamic transient di/dt (L*di/dt package inductance) and switching-activity dynamic IR drop are not modeled."
        ),
    }
    json_path = EXP_DIR / "exp10_power_grid_irdrop.json"
    json_path.write_text(json.dumps(out, indent=2) + "\n")

    shutil.rmtree(work, ignore_errors=True)
    print(f"Wrote {json_path} and {npz_path}")
    print(
        f"  VDD C4 worst={vdd_c4_stats['max_mv']} mV | "
        f"VDD 8-Pad Wirebond worst={vdd_wb_stats['max_mv']} mV (avg={vdd_wb_stats['avg_mv']} mV) | "
        f"VSS worst={vss_c4_stats['max_mv']} mV | EM max={em_wb_stats['max_current_ua']} uA"
    )


if __name__ == "__main__":
    main()
