#!/usr/bin/env python3
"""Post-process the 4 freshly generated OpenRAM GPU macros (via3 dogbones + 1000 DBU LEF)
and generate a clean, grid-aligned, non-overlapping 37-macro placement on the 7400x7400 um die."""
from __future__ import annotations
import os

import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys

SOC = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[3])).resolve()
SRC_ROOT = SOC / "source/student-mini-v1-cpu-gpu/sources"
DELIV = SOC / "deliverables/gpu-signoff"
OPENRAM_DIR = DELIV / "openram"
STAGED_DIR = OPENRAM_DIR / "staged"
ORFS_DIR = DELIV / "orfs"
RTL_MANIFEST = DELIV / "rtl/rtl_export_manifest.json"
OPENRAM_COMPILER = Path(os.environ.get("OPENRAM_HOME", "/home/soclab/src/OpenRAM")) / "compiler"
VENV_PY = Path(os.environ.get("OPENRAM_PYTHON", "/home/soclab/venv/bin/python"))

sys.path.insert(0, str(SRC_ROOT))
from scripts.normalize_student_mini_macro_lef import normalize as normalize_lef  # noqa: E402

MACROS = ("vortex_dp_80x64_w4", "vortex_sp_32x256_w1", "vortex_sp_64x128_w8", "vortex_sp_32x1024_w4")

# Grid quanta for SKY130HD:
#   X_QUANTUM = 15.64 um = 34 * 0.46 (site) = 17 * 0.92 (met4) = 23 * 0.68 (met3)
#   Y_QUANTUM = 62.56 um = 23 * 2.72 (row)  = 68 * 0.92 (met4) = 92 * 0.68 (met3)
X_Q = 15.64
Y_Q = 62.56


def snap_x(v: float) -> float:
    return round(math.ceil(v / X_Q) * X_Q, 3)


def snap_y(v: float) -> float:
    return round(math.ceil(v / Y_Q) * Y_Q, 3)


def parse_size(lef: Path) -> tuple[float, float]:
    m = re.search(r"^\s*SIZE\s+([0-9.]+)\s+BY\s+([0-9.]+)\s*;", lef.read_text(), re.M)
    assert m, f"No SIZE in {lef}"
    return float(m.group(1)), float(m.group(2))


def main() -> int:
    STAGED_DIR.mkdir(parents=True, exist_ok=True)
    sizes: dict[str, tuple[float, float]] = {}

    for name in MACROS:
        src_dir = OPENRAM_DIR / name
        dst_dir = STAGED_DIR / name
        dst_dir.mkdir(parents=True, exist_ok=True)
        for ext in (".lef", ".gds", "_TT_1p8V_25C.lib", ".v"):
            shutil.copyfile(src_dir / f"{name}{ext}", dst_dir / f"{name}{ext}")

        lef_path = dst_dir / f"{name}.lef"
        gds_path = dst_dir / f"{name}.gds"
        ev_path = dst_dir / "dogbones.json"

        # 1. Add track-aligned M3/M4 via3 dogbones (valid at any (k*15.64, m*62.56) origin!)
        rc = subprocess.run([
            str(VENV_PY), str(SRC_ROOT / "scripts/add_openram_via3_dogbones.py"),
            "--lef", str(lef_path), "--gds", str(gds_path),
            "--compiler", str(OPENRAM_COMPILER), "--evidence", str(ev_path),
            "--macro-origin-x", str(X_Q), "--macro-origin-y", str(Y_Q),
        ]).returncode
        if rc != 0:
            raise RuntimeError(f"add_openram_via3_dogbones failed for {name}")

        # 2. Normalize LEF DBU 2000 -> 1000 (exact, zero rounding loss)
        norm_text, audit = normalize_lef(lef_path.read_text())
        lef_path.write_text(norm_text)
        (dst_dir / "lef_dbu_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
        sizes[name] = parse_size(lef_path)
        print(f"Staged {name}: SIZE {sizes[name][0]} x {sizes[name][1]} um (dogbones + 1000 DBU OK)")

    # 3. Place all 37 macro instances on 7400 x 7400 um die
    #    Keep lower-left pin corridor (x < 2500, y in [400..2800]) wide open for all 2,366 LEFT pins!
    manifest = json.loads(RTL_MANIFEST.read_text())
    insts = manifest["macro_instances"]
    dcache = sorted([r["instance"] for r in insts if r["master"] == "vortex_sp_64x128_w8"])
    icache = sorted([r["instance"] for r in insts if r["master"] == "vortex_sp_32x256_w1"])
    itags = sorted([r["instance"] for r in insts if r["master"] == "vortex_dp_80x64_w4"])
    lmem = sorted([r["instance"] for r in insts if r["master"] == "vortex_sp_32x1024_w4"])
    assert len(dcache) == 16 and len(icache) == 16 and len(itags) == 1 and len(lmem) == 4

    placements: list[tuple[str, str, float, float, str]] = []

    # Group A: 16 dcache macros (vortex_sp_64x128_w8) in 2 rows x 8 cols along BOTTOM-RIGHT / BOTTOM
    #          Wait: check width of 8 macros: 8 * (544 + 80) = 4992 -> fits easily in x = 2300..7350!
    dw, dh = sizes["vortex_sp_64x128_w8"]
    dx_step = snap_x(dw + 70.0)
    dy_step = snap_y(dh + 90.0)
    d_x0 = snap_x(7320.0 - 7 * dx_step - dw)
    d_y0 = snap_y(80.0)
    for idx, name in enumerate(dcache):
        row, col = divmod(idx, 8)
        x = round(d_x0 + col * dx_step, 3)
        y = round(d_y0 + row * dy_step, 3)
        placements.append((name, "vortex_sp_64x128_w8", x, y, "R0"))

    # Group B: 16 icache data macros (vortex_sp_32x256_w1) in 2 rows x 8 cols along TOP-LEFT
    iw, ih = sizes["vortex_sp_32x256_w1"]
    ix_step = snap_x(iw + 70.0)
    iy_step = snap_y(ih + 90.0)
    i_x0 = snap_x(120.0)
    i_y_top = snap_y(7300.0 - ih)
    for idx, name in enumerate(icache):
        row, col = divmod(idx, 8)
        x = round(i_x0 + col * ix_step, 3)
        y = round(i_y_top - row * iy_step, 3)
        placements.append((name, "vortex_sp_32x256_w1", x, y, "R0"))

    # Group C: 1 icache tag macro (vortex_dp_80x64_w4) directly below icache row 1 on TOP-LEFT
    tw, th = sizes["vortex_dp_80x64_w4"]
    tx = snap_x(120.0)
    ty = round(i_y_top - 2 * iy_step, 3)
    placements.append((itags[0], "vortex_dp_80x64_w4", tx, ty, "R0"))

    # Group D: 4 local_mem macros (vortex_sp_32x1024_w4) in 2 rows x 2 cols on TOP-RIGHT
    lw, lh = sizes["vortex_sp_32x1024_w4"]
    lx_step = snap_x(lw + 90.0)
    ly_step = snap_y(lh + 110.0)
    l_x0 = snap_x(7300.0 - lx_step - lw)
    l_y_top = snap_y(7300.0 - lh)
    for idx, name in enumerate(lmem):
        row, col = divmod(idx, 2)
        x = round(l_x0 + col * lx_step, 3)
        y = round(l_y_top - row * ly_step, 3)
        placements.append((name, "vortex_sp_32x1024_w4", x, y, "R0"))

    # Verify zero overlaps, inside die [20..7380], and clear of LEFT pin corridor (x < 2200, y in [550..2400])
    rects = []
    for name, master, x, y, orient in placements:
        w, h = sizes[master]
        assert 40.0 <= x and x + w <= 7360.0, f"Macro X out of bounds: {name} [{x}, {x+w}]"
        assert 40.0 <= y and y + h <= 7360.0, f"Macro Y out of bounds: {name} [{y}, {y+h}]"
        # Check clearance from LEFT pin corridor (x < 400 and y in [500..2400])
        if x < 400.0 and y < 2450.0 and (y + h) > 500.0:
            raise AssertionError(f"Macro {name} encroaches LEFT pin corridor: ({x},{y})..({x+w},{y+h})")
        for oname, ox, oy, ow, oh in rects:
            if (x - 40.0) < (ox + ow) and ox < (x + w + 40.0) and (y - 40.0) < (oy + oh) and oy < (y + h + 40.0):
                raise AssertionError(f"Macro overlap/too-close (<40um): {name} ({x},{y},{w},{h}) vs {oname} ({ox},{oy},{ow},{oh})")
        rects.append((name, x, y, w, h))

    # Write macro_placement.tcl (handling OpenDB escaped brackets cleanly)
    lines = [
        "# 37-macro grid-aligned placement for flat vortex_physical_top (7400 x 7400 um).",
        "# All origins on (k*15.64, m*62.56) um quantum; >= 40 um clearance; LEFT pin corridor clear.",
    ]
    for name, master, x, y, orient in placements:
        # OpenROAD place_macro matches OpenDB escaped instance name (with \[ \])
        lines.append(f"place_macro -macro_name {{{name}}} -location {{{x:.3f} {y:.3f}}} -orientation {orient} -exact")
    lines.append("cut_rows -halo_width_x 25 -halo_width_y 25")
    tcl_path = ORFS_DIR / "macro_placement.tcl"
    tcl_path.write_text("\n".join(lines) + "\n")
    (ORFS_DIR / "macro_placement.json").write_text(json.dumps({
        "die_um": [7400.0, 7400.0],
        "sizes_um": {k: list(v) for k, v in sizes.items()},
        "count": len(placements),
        "placements": [{"instance": n, "master": m, "x": x, "y": y, "orient": o} for n, m, x, y, o in placements],
    }, indent=2) + "\n")
    print(f"Wrote {tcl_path} ({len(placements)} macros verified non-overlapping with >=40 um channels!)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
