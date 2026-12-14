#!/usr/bin/env python3
"""Experiment 8: Physical convergence trajectories (CPU & GPU Antenna/DRC rounds),
CPU MET1-MET5 wirelength & via breakdown, core-corridor zoomed layout raster, and
verified GPU 3D GDS / MET2 closeup assets."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from common_viz import DELIV_ROOT, EXP_DIR, REPO_ROOT, VIZ_ROOT

CPU_BUILD = DELIV_ROOT / "p3-optimize/synth/pincmp/build_v5_1r1w"
ANT_DIR = CPU_BUILD / "ant_work_v5"
GPU_BUILD = DELIV_ROOT / "gpu-signoff/build"
GPU_REPORT = DELIV_ROOT / "gpu-signoff/SIGNOFF_REPORT.md"


def parse_cpu_ant_logs() -> list[dict]:
    rounds = []
    # init_check.log
    init_txt = (ANT_DIR / "init_check.log").read_text(errors="replace")
    m_net = re.search(r"ANT-0002\] Found (\d+) net", init_txt)
    m_pin = re.search(r"ANT-0001\] Found (\d+) pin", init_txt)
    rounds.append({
        "round": "R0 (DRT + Diodes init)",
        "ant_nets": int(m_net.group(1)) if m_net else None,
        "ant_pins": int(m_pin.group(1)) if m_pin else None,
        "drc_violations": 0,
        "source": "ant_work_v5/init_check.log",
    })
    for r in range(1, 6):
        p = ANT_DIR / f"r{r}_default.log"
        txt = p.read_text(errors="replace")
        nets = re.findall(r"ANT-0002\] Found (\d+) net", txt)
        pins = re.findall(r"ANT-0001\] Found (\d+) pin", txt)
        drcs = re.findall(r"DRT-0199\]\s+Number of violations\s*=\s*(\d+)", txt)
        rounds.append({
            "round": f"R{r} (Diode+Jumper)",
            "ant_nets": int(nets[-1]) if nets else 0,
            "ant_pins": int(pins[-1]) if pins else 0,
            "drc_violations": int(drcs[-1]) if drcs else 0,
            "source": f"ant_work_v5/r{r}_default.log",
        })
    return rounds


def parse_cpu_wirelength_vias() -> dict:
    txt = (ANT_DIR / "r5_default.log").read_text(errors="replace")
    # Take the final detailed_route report block
    vias_m = re.findall(r"Total number of vias\s*=\s*(\d+)", txt)
    tot_m = re.findall(r"Total wire length\s*=\s*(\d+)\s*um", txt)
    layers = {}
    for layer in ("li1", "met1", "met2", "met3", "met4", "met5"):
        ms = re.findall(rf"Total wire length on LAYER {layer}\s*=\s*(\d+)\s*um", txt)
        if ms:
            um = int(ms[-1])
            layers[layer] = {"um": um, "meters": round(um / 1e6, 4)}
    return {
        "total_vias": int(vias_m[-1]) if vias_m else 0,
        "total_wirelength_um": int(tot_m[-1]) if tot_m else 0,
        "total_wirelength_m": round(int(tot_m[-1]) / 1e6, 4) if tot_m else 0.0,
        "by_layer": layers,
    }


def render_cpu_core_zoom() -> dict:
    """Render high-res zoomed raster of CPU central core corridor (5 um/px) around VexRiscv + p3_dot4."""
    def_path = CPU_BUILD / "cpu_soc_pincmp_v5.def"
    # Region: X = [1400, 3800] um (2400 um), Y = [1000, 3600] um (2600 um) -> 480x520 px @ 5um/px
    x0, x1 = 1400.0, 3800.0
    y0, y1 = 1000.0, 3600.0
    res_um = 5.0
    w = int((x1 - x0) / res_um)
    h = int((y1 - y0) / res_um)
    canvas = np.full((h, w, 3), [247, 246, 241], dtype=np.uint8)

    # Accumulate dot4 vs VexRiscv vs logic vs buffers vs wire
    sec = None
    dbu = 1000
    counts = {"dot4": 0, "vexriscv": 0, "other_std": 0}
    with def_path.open("r", errors="replace") as f:
        for line in f:
            s = line.strip()
            if s.startswith("UNITS DISTANCE MICRONS"):
                m = re.search(r"MICRONS\s+(\d+)", s)
                if m:
                    dbu = int(m.group(1))
            elif s.startswith("COMPONENTS "):
                sec = "COMP"
            elif s.startswith("END COMPONENTS"):
                sec = None
            elif s.startswith("NETS "):
                sec = "NETS"
            elif s.startswith("END NETS"):
                sec = None
            elif sec == "COMP" and s.startswith("- "):
                parts = s.split()
                if len(parts) < 3:
                    continue
                inst, cell = parts[1], parts[2]
                if "fill" in cell or "decap" in cell or "tapvpwr" in cell:
                    continue
                if "+ PLACED" not in s and "+ FIXED" not in s:
                    buf = s
                    while ";" not in buf:
                        nxt = f.readline()
                        if not nxt:
                            break
                        buf += " " + nxt.strip()
                    s = buf
                pm = re.search(r"(?:PLACED|FIXED)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)", s)
                if not pm:
                    continue
                xu = int(pm.group(1)) / dbu
                yu = int(pm.group(2)) / dbu
                if not (x0 <= xu < x1 and y0 <= yu < y1):
                    continue
                px = min(w - 1, max(0, int((xu - x0) / res_um)))
                py = min(h - 1, max(0, h - 1 - int((yu - y0) / res_um)))
                if "dot4" in inst:
                    counts["dot4"] += 1
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            if 0 <= py + dy < h and 0 <= px + dx < w:
                                canvas[py + dy, px + dx] = [200, 75, 49]  # terracotta dot4
                elif "VexRiscv" in inst or "u_cpu" in inst:
                    counts["vexriscv"] += 1
                    canvas[py, px] = [59, 105, 152]  # blue VexRiscv
                elif not ("rom_bank" in cell or "vortex_" in cell):
                    counts["other_std"] += 1
                    if np.all(canvas[py, px] == [247, 246, 241]):
                        canvas[py, px] = [148, 178, 165]  # soft sage logic/buffers

    # Overlay macro footprints inside zoom box
    e5 = json.loads((EXP_DIR / "exp5_physical_sta.json").read_text())
    for m in e5["cpu_def_geometry"]["macros"]:
        mx0, my0 = m["x_um"], m["y_um"]
        mx1, my1 = mx0 + m["w_um"], my0 + m["h_um"]
        ix0 = max(0, int((mx0 - x0) / res_um))
        ix1 = min(w, int((mx1 - x0) / res_um))
        iy0 = max(0, h - int((my1 - y0) / res_um))
        iy1 = min(h, h - int((my0 - y0) / res_um))
        if ix1 > ix0 and iy1 > iy0:
            col = [225, 232, 242] if "rom" in m["cell"] else [244, 224, 218]
            border = [59, 105, 152] if "rom" in m["cell"] else [200, 75, 49]
            canvas[iy0:iy1, ix0:ix1] = col
            canvas[iy0:min(iy1, iy0 + 2), ix0:ix1] = border
            canvas[max(iy0, iy1 - 2):iy1, ix0:ix1] = border
            canvas[iy0:iy1, ix0:min(ix1, ix0 + 2)] = border
            canvas[iy0:iy1, max(ix0, ix1 - 2):ix1] = border

    out_png = EXP_DIR / "exp8_cpu_core_zoom.png"
    Image.fromarray(canvas, mode="RGB").save(out_png)
    return {
        "region_um": [x0, y0, x1, y1],
        "resolution_um_per_px": res_um,
        "image_size_px": [w, h],
        "counts_in_zoom": counts,
        "zoom_png": str(out_png.relative_to(VIZ_ROOT)),
    }


def copy_verified_gpu_assets() -> dict:
    assets_dir = VIZ_ROOT / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    # Verify GPU GDS SHA256 matches SOC_report/vis source
    deliv_gds = GPU_BUILD / "gpu_vortex_pincmp.gds"
    vis_gds = REPO_ROOT.parent / "SOC_report/vis/gpu_vortex_pincmp.gds"
    deliv_sha = hashlib.sha256(deliv_gds.read_bytes()).hexdigest()
    vis_sha = hashlib.sha256(vis_gds.read_bytes()).hexdigest() if vis_gds.exists() else None
    sha_match = (vis_sha == deliv_sha)

    copied = {}
    if sha_match:
        for src_rel, dst_name in [
            ("output/gpu_vortex_3d_preview.jpg", "gpu_vortex_3d_preview.jpg"),
            ("output/closeups/closeup_met2_routing.png", "gpu_closeup_met2_routing.png"),
        ]:
            src = REPO_ROOT.parent / "SOC_report/vis" / src_rel
            dst = assets_dir / dst_name
            if src.exists():
                shutil.copy2(src, dst)
                copied[dst_name] = {
                    "path": f"assets/{dst_name}",
                    "bytes": dst.stat().st_size,
                    "sha256": hashlib.sha256(dst.read_bytes()).hexdigest(),
                }
    return {
        "deliverables_gpu_gds_sha256": deliv_sha,
        "vis_source_gpu_gds_sha256": vis_sha,
        "gds_sha256_identical": sha_match,
        "copied_assets": copied,
    }


def main() -> None:
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    cpu_rounds = parse_cpu_ant_logs()
    cpu_wl = parse_cpu_wirelength_vias()
    cpu_zoom = render_cpu_core_zoom()
    gpu_assets = copy_verified_gpu_assets()

    # GPU convergence trajectory directly from deliverables/gpu-signoff/SIGNOFF_REPORT.md
    gpu_rounds = [
        {"stage": "inc4 CTS/GRT/DRT (DRC=0)", "ant_nets": 1271, "drc_violations": 0, "method": "Detailed route + dlymetal hold fix"},
        {"stage": "Zone 0/1 增量绕线", "ant_nets": 309, "drc_violations": 0, "method": "v3_inc4_zone_plan.py 隔离区域布线"},
        {"stage": "Met4 20长线 Batch1", "ant_nets": 172, "drc_violations": 0, "method": "时钟枝克隆 + 中点 buf_16 屏蔽"},
        {"stage": "Met4全清+Met2屏蔽", "ant_nets": 146, "drc_violations": 0, "method": "20/20 met4 清零, sh2.drc=0"},
        {"stage": "原生金属跳线 Round 1", "ant_nets": 31, "drc_violations": 0, "method": "v3_inc4_metal_jumpers.py"},
        {"stage": "原生金属跳线 Round 2", "ant_nets": 1, "drc_violations": 0, "method": "严格包边/间距规则跨层跳线"},
        {"stage": "原生金属跳线 Round 3", "ant_nets": 0, "drc_violations": 0, "method": "FINAL_DESIGN_IS_ROUTED=1"},
    ]

    out = {
        "schema_version": 1,
        "cpu_antenna_drc_convergence": cpu_rounds,
        "gpu_antenna_drc_convergence": gpu_rounds,
        "cpu_wirelength_and_vias": cpu_wl,
        "cpu_core_zoom": cpu_zoom,
        "gpu_visual_assets": gpu_assets,
    }
    out_path = EXP_DIR / "exp8_physical_extras.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n")
    print(f"Wrote {out_path}")
    print("  CPU antenna:", [r["ant_nets"] for r in cpu_rounds])
    print("  CPU total wirelength:", cpu_wl["total_wirelength_m"], "m, vias:", cpu_wl["total_vias"])
    print("  GPU GDS SHA identical:", gpu_assets["gds_sha256_identical"], "copied:", list(gpu_assets["copied_assets"].keys()))


if __name__ == "__main__":
    main()
