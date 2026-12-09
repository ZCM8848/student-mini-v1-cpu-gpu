#!/usr/bin/env python3
"""Generate quadrant-clustered, track-aligned 37-macro placement for flat 7400x7400 um die."""
from __future__ import annotations

import json
from pathlib import Path
import re

BASE = Path("/mnt/hotmodels/SOC/deliverables/gpu-hier-signoff")
MANIFEST = BASE / "rtl/rtl_export_manifest.json"
STAGED_MANIFEST = BASE / "openram/staged_manifest.json"
OUT_TCL = BASE / "flat/macro_placement.tcl"
OUT_JSON = BASE / "flat/macro_placement.json"

QUADS = {
    0: (15.64, 15.64),
    1: (3753.60, 15.64),
    2: (15.64, 3753.60),
    3: (3753.60, 3753.60),
}
QUAD_SIZE = 3628.48


def natural_slice_key(name: str) -> int:
    m = re.search(r"g_(?:data_slice|data_store)\[(\d+)\]", name)
    return int(m.group(1)) if m else 0


def main() -> int:
    rtl_m = json.loads(MANIFEST.read_text())
    staged_m = json.loads(STAGED_MANIFEST.read_text())
    sizes = {m["macro_name"]: tuple(m["size_um"]) for m in staged_m["macros"]}

    insts = rtl_m["macro_instances"]
    dcache_b0 = sorted(
        [r["instance"] for r in insts if r["master"] == "vortex_sp_64x128_w8" and "g_banks[0]" in r["instance"]],
        key=natural_slice_key,
    )
    dcache_b1 = sorted(
        [r["instance"] for r in insts if r["master"] == "vortex_sp_64x128_w8" and "g_banks[1]" in r["instance"]],
        key=natural_slice_key,
    )
    icache = sorted(
        [r["instance"] for r in insts if r["master"] == "vortex_sp_32x256_w1"],
        key=natural_slice_key,
    )
    itags = [r["instance"] for r in insts if r["master"] == "vortex_dp_80x64_w4"]
    lmem = sorted(
        [r["instance"] for r in insts if r["master"] == "vortex_sp_32x1024_w4"],
        key=natural_slice_key,
    )

    assert len(dcache_b0) == 8 and len(dcache_b1) == 8
    assert len(icache) == 16 and len(itags) == 1 and len(lmem) == 4

    placements = []

    def add(q: int, name: str, master: str, x: float, y: float, orient: str) -> None:
        bx0, by0 = QUADS[q]
        w, h = sizes[master]
        lx = round(x - bx0, 3)
        ly = round(y - by0, 3)
        assert 20.0 <= lx and lx + w <= QUAD_SIZE - 20.0, f"{name} local x out of quad {q}: {lx}..{lx+w}"
        assert 20.0 <= ly and ly + h <= QUAD_SIZE - 20.0, f"{name} local y out of quad {q}: {ly}..{ly+h}"
        placements.append((q, name, master, round(x, 3), round(y, 3), lx, ly, orient))

    # q0_LL: 8x dcache bank 0 (R0 top-edge pins face open core)
    for idx in range(6):
        add(0, dcache_b0[idx], "vortex_sp_64x128_w8", 60.250 + idx * 594.320, 110.040, "R0")
    add(0, dcache_b0[6], "vortex_sp_64x128_w8", 60.250, 2362.200, "R0")
    add(0, dcache_b0[7], "vortex_sp_64x128_w8", 60.250, 2815.760, "R0")

    # q1_LR: 8x dcache bank 1 (R0 top-edge pins face open core)
    for idx in range(6):
        add(1, dcache_b1[idx], "vortex_sp_64x128_w8", 3816.130 + idx * 594.320, 110.040, "R0")
    add(1, dcache_b1[6], "vortex_sp_64x128_w8", 6787.730, 563.600, "R0")
    add(1, dcache_b1[7], "vortex_sp_64x128_w8", 6787.730, 1017.160, "R0")

    # q2_UL: 16x icache data (R0/MX pin-facing channels) + 1x icache tag
    for row, (y_flat, orient) in enumerate((
        (5098.080, "R0"),
        (5753.600, "MX"),
        (6259.520, "R0"),
        (6915.040, "MX"),
    )):
        for col in range(4):
            add(2, icache[row * 4 + col], "vortex_sp_32x256_w1", 60.250 + col * 547.400, y_flat, orient)
    add(2, itags[0], "vortex_dp_80x64_w4", 2249.850, 5753.600, "R0")

    # q3_UR: 4x local_mem (MX bottom-edge pins face open core)
    for idx in range(4):
        add(3, lmem[idx], "vortex_sp_32x1024_w4", 3816.130 + idx * 750.720, 6634.200, "MX")

    assert len(placements) == 37

    # Pairwise >= 50 um spacing & overlap check
    for i in range(len(placements)):
        _, ni, mi, xi, yi, _, _, _ = placements[i]
        wi, hi = sizes[mi]
        for j in range(i + 1, len(placements)):
            _, nj, mj, xj, yj, _, _, _ = placements[j]
            wj, hj = sizes[mj]
            if (xi - 50.0) < (xj + wj) and xj < (xi + wi + 50.0) and (yi - 50.0) < (yj + hj) and yj < (yi + hi + 50.0):
                raise AssertionError(f"Macro spacing < 50um: {ni} ({xi},{yi},{wi},{hi}) vs {nj} ({xj},{yj},{wj},{hj})")

    lines = [
        "# Quadrant-clustered, track-aligned 37-macro placement for flat 7400x7400 um die.",
        "set student_mini_macro_names [dict create]",
        "foreach inst [[ord::get_db_block] getInsts] {",
        "  if {[[$inst getMaster] getType] ne \"BLOCK\"} { continue }",
        "  set actual [$inst getName]",
        "  regsub -all {\\\\([\\[\\]])} $actual {\\1} logical",
        "  if {[dict exists $student_mini_macro_names $logical]} {",
        "    error \"Ambiguous normalized macro name: $logical\"",
        "  }",
        "  dict set student_mini_macro_names $logical $actual",
        "}",
        "proc student_mini_macro_instance {logical} {",
        "  global student_mini_macro_names",
        "  if {![dict exists $student_mini_macro_names $logical]} {",
        "    error \"Missing actual macro instance: $logical\"",
        "  }",
        "  return [dict get $student_mini_macro_names $logical]",
        "}",
        "if {[dict size $student_mini_macro_names] != 37} {",
        "  error \"Expected 37 macros, found [dict size $student_mini_macro_names]\"",
        "}",
    ]
    for _, name, _, x, y, _, _, orient in placements:
        lines.append(f"place_macro -macro_name [student_mini_macro_instance {{{name}}}] -location {{{x:.3f} {y:.3f}}} -orientation {orient} -exact")
    lines.append("cut_rows -halo_width_x 35 -halo_width_y 61")

    OUT_TCL.write_text("\n".join(lines) + "\n")
    OUT_JSON.write_text(json.dumps({
        "die_um": [7400.0, 7400.0],
        "count": len(placements),
        "placements": [
            {"quadrant": q, "instance": n, "master": m, "x_um": x, "y_um": y, "local_x_um": lx, "local_y_um": ly, "orient": o}
            for q, n, m, x, y, lx, ly, o in placements
        ],
    }, indent=2) + "\n")
    print(f"Wrote {OUT_TCL} ({len(placements)} macros verified, >=50 um clearance)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
