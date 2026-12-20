#!/usr/bin/env python3
"""Generate congestion-free, wide-channel 37-macro floorplan (signoff_v3) for 7400x7400 um GPU die."""
import os
import json, re
from pathlib import Path

ORFS_DIR = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[3])).resolve() / "deliverables/gpu-signoff/orfs"
OLD_TCL = ORFS_DIR / "macro_placement.tcl"
OUT_TCL = ORFS_DIR / "macro_placement_v3.tcl"
OUT_JSON = ORFS_DIR / "macro_placement_v3.json"

# Extract exact logical macro names from existing macro_placement.tcl
txt = OLD_TCL.read_text()
names = re.findall(r'place_macro -macro_name \[student_mini_macro_instance \{([^}]+)\}\]', txt)
assert len(names) == 37, f"Expected 37 macros, found {len(names)}"

SIZES = {
    "vortex_sp_64x128_w8":  (543.900, 394.210),
    "vortex_sp_32x256_w1":  (491.180, 383.405),
    "vortex_dp_80x64_w4":   (616.180, 272.690),
    "vortex_sp_32x1024_w4": (700.260, 661.190),
}

def master_of(name):
    for k in SIZES:
        if k in name:
            return k
    raise ValueError(f"Unknown master for {name}")

# Grid quantum: X = k * 15.64 (34 * 0.46 um site), Y = m * 62.56 (23 * 2.72 um row)
def qx(k): return round(k * 15.64, 3)
def qy(m): return round(m * 62.56, 3)

placements = []
for name in names:
    m_dc = re.search(r'dcache.*g_banks\[(\d+)\].*g_data_slice\[(\d+)\]', name)
    m_ic = re.search(r'icache.*g_data_slice\[(\d+)\]', name)
    m_tg = re.search(r'icache.*tag_store', name)
    m_lm = re.search(r'local_mem\.g_data_store\[(\d+)\]', name)
    master = master_of(name)
    w, h = SIZES[master]
    if m_dc:
        bank, sl = int(m_dc.group(1)), int(m_dc.group(2))
        x = qx(90 + sl * 47)      # 1407.60 + sl * 735.08 -> 191.18 um horizontal gap between slices!
        if bank == 0:
            y = qy(4)             # 250.24 -> spans [250.24 .. 644.45], 240 um bottom margin
            orient = "MX"         # din0/wmask0 face UP into 481.6 um central dcache channel
        else:
            y = qy(18)            # 1126.08 -> spans [1126.08 .. 1520.29], 481.63 um gap from bank 0!
            orient = "R0"         # din0/wmask0 face DOWN into 481.6 um channel, dout1 face UP into 3860 um core
    elif m_ic:
        sl = int(m_ic.group(1))
        col = sl % 8
        row = sl // 8             # row 0: slices 0..7 (top), row 1: slices 8..15 (below)
        x = qx(12 + col * 40)     # 187.68 + col * 625.60 -> 134.42 um gap between slices
        if row == 0:
            y = qy(108)           # 6756.48 -> spans [6756.48 .. 7139.885], 250.1 um top margin
            orient = "R0"
        else:
            y = qy(96)            # 6005.76 -> spans [6005.76 .. 6389.165], 367.32 um channel between rows!
            orient = "MX"
    elif m_tg:
        x = qx(12)                # 187.68
        y = qy(86)                # 5380.16 -> spans [5380.16 .. 5652.85], 352.9 um below icache row 1
        orient = "R0"
    elif m_lm:
        idx = int(m_lm.group(1))
        col = idx % 2
        row = idx // 2            # row 0: top, row 1: bottom
        x = qx(350 if col == 0 else 412)  # 5474.00 (416 um right of icache), 6443.68 (269.4 um gap, 246 um right margin)
        if row == 0:
            y = qy(104)           # 6506.24 -> spans [6506.24 .. 7167.43], 222.6 um top margin
            orient = "R0"
        else:
            y = qy(87)            # 5442.72 -> spans [5442.72 .. 6103.91], 402.33 um channel between rows!
            orient = "MX"
    else:
        raise ValueError(f"Unclassified macro: {name}")
    placements.append({
        "name": name, "master": master, "x": x, "y": y,
        "w": w, "h": h, "x1": round(x + w, 3), "y1": round(y + h, 3), "orient": orient
    })

# Verify core bounds, zero overlaps, channel widths, and LEFT pin corridor
CORE = (10.0, 10.0, 7390.0, 7390.0)
min_edge = 1e9
for p in placements:
    assert p["x"] >= CORE[0] + 100 and p["y"] >= CORE[1] + 100, f"Too close to bottom/left: {p}"
    assert p["x1"] <= CORE[2] - 100 and p["y1"] <= CORE[3] - 100, f"Too close to top/right: {p}"
    min_edge = min(min_edge, p["x"] - CORE[0], p["y"] - CORE[1], CORE[2] - p["x1"], CORE[3] - p["y1"])
    # Check LEFT pin corridor x=[0..1350], y=[500..2600] is 100% macro-free
    assert not (p["x"] < 1350 and p["y"] < 2600 and p["y1"] > 500), f"Invades LEFT pin corridor: {p}"

min_gap = 1e9
for i in range(len(placements)):
    a = placements[i]
    for j in range(i + 1, len(placements)):
        b = placements[j]
        dx = max(0.0, max(a["x"] - b["x1"], b["x"] - a["x1"]))
        dy = max(0.0, max(a["y"] - b["y1"], b["y"] - a["y1"]))
        assert dx > 0 or dy > 0, f"OVERLAP: {a['name']} vs {b['name']}"
        gap = max(dx, dy)
        min_gap = min(min_gap, gap)

print(f"Verified 37 macros: 0 overlaps, min_pairwise_gap={min_gap:.2f} um, min_core_edge={min_edge:.2f} um")

# Emit Tcl preserving exact normalization helper
header = txt.split("# 37-macro")[0]
lines = [
    header.rstrip(),
    "# signoff_v3 wide-channel 37-macro placement for flat vortex_physical_top (7400 x 7400 um).",
    f"# Grid-aligned (k*15.64, m*62.56); min_gap={min_gap:.2f} um; dcache bank0-bank1 gap=481.63 um, slice gap=191.18 um.",
]
for p in placements:
    lines.append(
        f"place_macro -macro_name [student_mini_macro_instance {{{p['name']}}}] "
        f"-location {{{p['x']:.3f} {p['y']:.3f}}} -orientation {p['orient']} -exact"
    )
OUT_TCL.write_text("\n".join(lines) + "\n")
OUT_JSON.write_text(json.dumps(placements, indent=2) + "\n")
print(f"Wrote {OUT_TCL} and {OUT_JSON}")
