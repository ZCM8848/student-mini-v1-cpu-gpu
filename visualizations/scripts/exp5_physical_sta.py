#!/usr/bin/env python3
"""Experiment 5: OpenROAD post-route STA slack/critical-path + multi-corner Fmax sensitivity,
combined with streaming DEF geometry extraction for both CPU (4.2x4.2mm) and GPU (7.4x7.4mm)."""
from __future__ import annotations

import concurrent.futures
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np

from common_viz import DELIV_ROOT, EXP_DIR, REPO_ROOT

CPU_BUILD = DELIV_ROOT / "p3-optimize/synth/pincmp/build_v5_1r1w"
GPU_BUILD = DELIV_ROOT / "gpu-signoff/build"
SCRIPT_DIR = Path(__file__).resolve().parent


def find_openroad() -> str:
    env = os.environ.get("OPENROAD_BIN")
    if env and Path(env).exists():
        return env
    pref = Path("/home/soclab/.local/OpenROAD/bin/openroad")
    if pref.exists():
        return str(pref)
    w = shutil.which("openroad")
    if w:
        return w
    raise FileNotFoundError("openroad binary not found")


def parse_def_fast(def_path: Path, tile_um: float) -> dict:
    """Stream-parse DIEAREA, macro bboxes, stdcell tile density, and routing density from DEF."""
    die_bbox = None
    dbu = 1000
    nx = ny = 0
    std_grid = None
    wire_grid = None
    macros = []
    macro_counts = {}
    std_total = 0
    filler_total = 0
    tap_total = 0
    diode_total = 0
    wire_m_by_layer = {}

    sec = None
    with def_path.open("r", errors="replace") as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            if s.startswith("UNITS DISTANCE MICRONS"):
                m = re.search(r"MICRONS\s+(\d+)", s)
                if m:
                    dbu = int(m.group(1))
            elif s.startswith("DIEAREA"):
                nums = [int(x) for x in re.findall(r"-?\d+", s)]
                if len(nums) >= 4:
                    die_bbox = [nums[0] / dbu, nums[1] / dbu, nums[2] / dbu, nums[3] / dbu]
                    nx = int(np.ceil((die_bbox[2] - die_bbox[0]) / tile_um))
                    ny = int(np.ceil((die_bbox[3] - die_bbox[1]) / tile_um))
                    std_grid = np.zeros((ny, nx), dtype=np.float32)
                    wire_grid = np.zeros((ny, nx), dtype=np.float32)
            elif s.startswith("COMPONENTS "):
                sec = "COMP"
            elif s.startswith("END COMPONENTS"):
                sec = None
            elif s.startswith("NETS ") or s.startswith("SPECIALNETS "):
                sec = "NETS"
            elif s.startswith("END NETS") or s.startswith("END SPECIALNETS"):
                sec = None
            elif sec == "COMP" and s.startswith("- "):
                parts = s.split()
                if len(parts) < 3:
                    continue
                inst, cell = parts[1], parts[2]
                is_macro = ("rom_bank" in cell or "vortex_" in cell) and not cell.startswith("sky130_")
                is_filler = "fill" in cell or "decap" in cell
                is_tap = "tapvpwrvgnd" in cell
                is_diode = "diode" in cell
                if is_filler:
                    filler_total += 1
                    continue
                if is_tap:
                    tap_total += 1
                elif is_diode:
                    diode_total += 1
                else:
                    std_total += 1

                # Parse position ( x y ) ORIENT if on same line or next lines
                if "+ PLACED" not in s and "+ FIXED" not in s:
                    # read continuation until semicolon
                    buf = s
                    while ";" not in buf:
                        nxt = f.readline()
                        if not nxt:
                            break
                        buf += " " + nxt.strip()
                    s_full = buf
                else:
                    s_full = s
                pm = re.search(r"(?:PLACED|FIXED)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\w+)", s_full)
                if pm and std_grid is not None:
                    xu = int(pm.group(1)) / dbu
                    yu = int(pm.group(2)) / dbu
                    orient = pm.group(3)
                    if is_macro:
                        macros.append({"inst": inst, "cell": cell, "x_um": xu, "y_um": yu, "orient": orient})
                        macro_counts[cell] = macro_counts.get(cell, 0) + 1
                    else:
                        ix = min(nx - 1, max(0, int(xu // tile_um)))
                        iy = min(ny - 1, max(0, int(yu // tile_um)))
                        std_grid[iy, ix] += 1.0
            elif sec == "NETS" and ("ROUTED met" in s or "NEW met" in s):
                # Format: + ROUTED met2 ( x1 y1 ) ( x2 * ) or similar
                m = re.search(r"(?:ROUTED|NEW)\s+(met\d)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\(\s*(-?\d+|\*)\s+(-?\d+|\*)", s)
                if m and wire_grid is not None:
                    layer = m.group(1)
                    x1 = int(m.group(2)) / dbu
                    y1 = int(m.group(3)) / dbu
                    x2 = x1 if m.group(4) == "*" else int(m.group(4)) / dbu
                    y2 = y1 if m.group(5) == "*" else int(m.group(5)) / dbu
                    seg_len = abs(x2 - x1) + abs(y2 - y1)
                    wire_m_by_layer[layer] = wire_m_by_layer.get(layer, 0.0) + seg_len / 1e6
                    mx = 0.5 * (x1 + x2)
                    my = 0.5 * (y1 + y2)
                    ix = min(nx - 1, max(0, int(mx // tile_um)))
                    iy = min(ny - 1, max(0, int(my // tile_um)))
                    wire_grid[iy, ix] += seg_len

    return {
        "die_bbox_um": die_bbox,
        "tile_um": tile_um,
        "nx": nx,
        "ny": ny,
        "std_nonfiller_count": std_total,
        "filler_count": filler_total,
        "tap_count": tap_total,
        "diode_count": diode_total,
        "macro_counts": macro_counts,
        "macros": macros,
        "wire_m_by_layer_top_segments": {k: round(v, 3) for k, v in sorted(wire_m_by_layer.items())},
        "std_grid": std_grid,
        "wire_grid": wire_grid,
    }


def enrich_macro_sizes(cpu_macros: list[dict], gpu_macros: list[dict]) -> None:
    """Attach physical macro widths/heights from OpenRAM/ROM LEFs if present."""
    lef_dirs = [
        REPO_ROOT / "deliverables/p3-optimize/synth/macros/rom_banks",
        REPO_ROOT / "deliverables/gpu-signoff/openram/staged",
    ]
    sizes = {}
    for d in lef_dirs:
        if not d.exists():
            continue
        for p in d.rglob("*.lef"):
            txt = p.read_text(errors="replace")
            for m in re.finditer(r"MACRO\s+(\S+).*?SIZE\s+([\d.]+)\s+BY\s+([\d.]+)", txt, re.S):
                sizes[m.group(1)] = (float(m.group(2)), float(m.group(3)))

    def apply_sz(mlist: list[dict]) -> None:
        for m in mlist:
            w, h = sizes.get(m["cell"], (400.0, 400.0))
            if m["orient"] in ("E", "W", "FE", "FW"):
                w, h = h, w
            m["w_um"] = round(w, 2)
            m["h_um"] = round(h, 2)
            m["area_um2"] = round(w * h, 1)

    apply_sz(cpu_macros)
    apply_sz(gpu_macros)


def parse_end_report(rpt_path: Path) -> list[dict]:
    rows = []
    for ln in rpt_path.read_text(errors="replace").splitlines():
        m = re.match(r"^\s*(\S+)\s+\([^)]+\)\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\s+\((\w+)\)", ln)
        if m:
            rows.append({
                "endpoint": m.group(1),
                "required_ns": float(m.group(2)),
                "actual_ns": float(m.group(3)),
                "slack_ns": float(m.group(4)),
                "status": m.group(5),
            })
    return rows


def parse_critical_path_stages(rpt_path: Path) -> dict:
    """Extract top-1 core_clock critical path stage breakdown: clock, logic, buffer, net/wire."""
    txt = rpt_path.read_text(errors="replace")
    lines = txt.splitlines()
    first_block = []
    seen_header = False
    for ln in lines:
        if ln.startswith("Startpoint:"):
            if seen_header:
                break
            seen_header = True
        if seen_header:
            first_block.append(ln)

    stages = []
    section = "launch_clk"
    summary = {
        "launch_clock_ns": 0.0,
        "clk_to_q_ns": 0.0,
        "logic_cell_ns": 0.0,
        "buffer_cell_ns": 0.0,
        "wire_net_ns": 0.0,
        "data_path_total_ns": 0.0,
        "stage_lines": 0,
    }
    in_data_arrival = False
    for ln in first_block:
        if "data arrival time" in ln:
            m = re.match(r"^\s*([\d.-]+)\s+data arrival time", ln)
            if m:
                summary["data_arrival_ns"] = float(m.group(1))
            break
        # Output pin line has Fanout Cap Slew Delay Time ^ pin (cell) OR input pin line has Slew Delay Time ^ pin (cell)
        m_cell = re.match(r"^\s*(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+[v^]\s+(\S+)\s+\(([^)]+)\)", ln)
        m_net = re.match(r"^\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+[v^]\s+(\S+)\s+\(([^)]+)\)", ln)
        if m_cell:
            incr = float(m_cell.group(4))
            cum = float(m_cell.group(5))
            pin = m_cell.group(6)
            cell = m_cell.group(7)
            if not in_data_arrival:
                if "dfxtp" in cell or "dfrtp" in cell or "edfxtp" in cell:
                    in_data_arrival = True
                    summary["launch_clock_ns"] = round(cum - incr, 4)
                    summary["clk_to_q_ns"] = round(incr, 4)
                    kind = "clk_to_q"
                else:
                    kind = "launch_clk"
            else:
                if "buf" in cell or "inv" in cell or "dly" in cell:
                    summary["buffer_cell_ns"] += incr
                    kind = "buffer_cell"
                else:
                    summary["logic_cell_ns"] += incr
                    kind = "logic_cell"
            stages.append({"kind": kind, "incr_ns": incr, "cum_ns": cum, "pin": pin, "cell": cell})
        elif m_net:
            incr = float(m_net.group(2))
            cum = float(m_net.group(3))
            pin = m_net.group(4)
            cell = m_net.group(5)
            if in_data_arrival:
                summary["wire_net_ns"] += incr
                stages.append({"kind": "wire_net", "incr_ns": incr, "cum_ns": cum, "pin": pin, "cell": cell})

    for k in ("logic_cell_ns", "buffer_cell_ns", "wire_net_ns"):
        summary[k] = round(summary[k], 4)
    summary["data_path_total_ns"] = round(summary["clk_to_q_ns"] + summary["logic_cell_ns"] + summary["buffer_cell_ns"] + summary["wire_net_ns"], 4)
    summary["stage_lines"] = len(stages)
    return {
        "summary": summary,
        "raw_report_excerpt": "\n".join(first_block[:80]),
        "stages": stages,
    }


def main() -> None:
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    openroad = find_openroad()
    tcl_path = SCRIPT_DIR / "exp5_sta_corners.tcl"
    env = dict(os.environ)
    env["SOC_ROOT"] = str(REPO_ROOT)

    print(f"Running OpenROAD STA + corners via {openroad}...")
    env1 = dict(env, STA_MODE="part1")
    res = subprocess.run([openroad, "-no_splash", "-exit", str(tcl_path)], env=env1, capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stdout[-1500:])
        print(res.stderr[-1500:])
        raise RuntimeError(f"OpenROAD Part1 STA failed with exit code {res.returncode}")

    corner_specs = [
        ("tt_025C_1v80", "sky130_fd_sc_hd__tt_025C_1v80.lib"),
        ("tt_100C_1v80", "sky130_fd_sc_hd__tt_100C_1v80.lib"),
        ("ss_100C_1v60", "sky130_fd_sc_hd__ss_100C_1v60.lib"),
        ("ss_n40C_1v60", "sky130_fd_sc_hd__ss_n40C_1v60.lib"),
        ("ff_n40C_1v76", "sky130_fd_sc_hd__ff_n40C_1v76.lib"),
        ("ff_100C_1v95", "sky130_fd_sc_hd__ff_100C_1v95.lib"),
    ]

    def run_corner(spec: tuple[str, str]) -> dict:
        cname, clib = spec
        ec = dict(env, STA_MODE="corner", STA_CORNER_NAME=cname, STA_CORNER_LIB=clib)
        rc = subprocess.run([openroad, "-no_splash", "-exit", str(tcl_path)], env=ec, capture_output=True, text=True)
        if rc.returncode != 0:
            raise RuntimeError(f"Corner {cname} failed: {rc.stderr[-600:]}")
        m = re.search(r"CORNER_RESULT\s+(\S+)\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)", rc.stdout)
        if not m:
            raise RuntimeError(f"Missing CORNER_RESULT for {cname}: {rc.stdout[-600:]}")
        sw, st, hw, ht, fmax = (float(m.group(i)) for i in range(2, 7))
        return {
            "corner": cname,
            "setup_wns_ns": round(sw, 4),
            "setup_tns_ns": round(st, 4),
            "hold_wns_ns": round(hw, 4),
            "hold_tns_ns": round(ht, 4),
            "fmax_mhz": round(fmax, 2),
            "meets_100mhz": sw >= 0.0 and hw >= 0.0,
        }

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        corners = list(pool.map(run_corner, corner_specs))

    setup_rows = parse_end_report(EXP_DIR / "_cpu_setup_end.rpt")
    hold_rows = parse_end_report(EXP_DIR / "_cpu_hold_end.rpt")
    setup_slacks = [r["slack_ns"] for r in setup_rows]
    hold_slacks = [r["slack_ns"] for r in hold_rows]

    crit_path = parse_critical_path_stages(EXP_DIR / "_cpu_crit_core.rpt")

    # Stream-parse DEFs (CPU 50um tiles, GPU 100um tiles)
    print("Parsing cpu_soc_pincmp_v5.def...")
    cpu_def = parse_def_fast(CPU_BUILD / "cpu_soc_pincmp_v5.def", tile_um=50.0)
    print("Parsing gpu_vortex_pincmp.def...")
    gpu_def = parse_def_fast(GPU_BUILD / "gpu_vortex_pincmp.def", tile_um=100.0)
    enrich_macro_sizes(cpu_def["macros"], gpu_def["macros"])

    # Save dense grids to NPZ
    npz_path = EXP_DIR / "exp5_def_geometry.npz"
    np.savez_compressed(
        npz_path,
        cpu_std_grid=cpu_def.pop("std_grid"),
        cpu_wire_grid=cpu_def.pop("wire_grid"),
        gpu_std_grid=gpu_def.pop("std_grid"),
        gpu_wire_grid=gpu_def.pop("wire_grid"),
    )

    cpu_phys = json.loads((DELIV_ROOT / "p3-optimize/cpu_evidence/results/candidate/physical/cpu.json").read_text())
    gpu_phys = json.loads((DELIV_ROOT / "gpu-signoff/gpu_evidence/results/baseline/physical/gpu.json").read_text())

    # Cleanup scratch txt files inside experiments
    for tmp in ["_cpu_setup_slacks.txt", "_cpu_hold_slacks.txt", "_cpu_corners.txt", "_cpu_crit_paths.rpt", "_cpu_setup_core.txt", "_cpu_hold_core.txt", "_cpu_crit_core.rpt", "_cpu_setup_end.rpt", "_cpu_hold_end.rpt"]:
        p = EXP_DIR / tmp
        if p.exists():
            p.unlink()

    out = {
        "schema_version": 1,
        "cpu_sta_tt": {
            "setup_top500_count": len(setup_slacks),
            "setup_slacks_ns": [round(x, 4) for x in setup_slacks],
            "hold_top500_count": len(hold_slacks),
            "hold_slacks_ns": [round(x, 4) for x in hold_slacks],
            "setup_wns_ns": round(min(setup_slacks), 4) if setup_slacks else None,
            "hold_wns_ns": round(min(hold_slacks), 4) if hold_slacks else None,
            "critical_path": crit_path,
        },
        "cpu_multicorner_partial": {
            "note": "Stdcell liberty swept across TT/SS/FF corners; SRAM & ROM hard macro liberties held at TT_1p8V_25C (partial-corner analysis).",
            "corners": corners,
        },
        "cpu_def_geometry": cpu_def,
        "gpu_def_geometry": gpu_def,
        "cpu_physical_summary": cpu_phys,
        "gpu_physical_summary": gpu_phys,
    }
    out_path = EXP_DIR / "exp5_physical_sta.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n")
    print(f"Wrote {out_path} & {npz_path}")
    print("  Corners:")
    for c in corners:
        print(f"    {c['corner']}: setup={c['setup_wns_ns']} ns, hold={c['hold_wns_ns']} ns, Fmax={c['fmax_mhz']} MHz")
    print(f"  CPU macros={len(cpu_def['macros'])}, GPU macros={len(gpu_def['macros'])}")


if __name__ == "__main__":
    main()
