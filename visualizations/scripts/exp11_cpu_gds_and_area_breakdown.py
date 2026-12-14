#!/usr/bin/env python3
"""Experiment 11: Real KLayout CPU v5 GDS layout rendering + exact ODB physical
module/class area breakdown + standalone Yosys SKY130HD area of p3_dot4.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from common_viz import DELIV_ROOT, EXP_DIR, REPO_ROOT, VIZ_ROOT

SCRIPT_DIR = Path(__file__).resolve().parent
P3_DOT4_RTL = DELIV_ROOT / "p3-optimize/synth/p3_dot4.v"
DEFAULT_YOSYS = "/home/soclab/tools/oss-cad-suite/bin/yosys"
DEFAULT_SKY130_LIB = (
    "/home/soclab/pdk/volare/sky130/versions/c6d73a35f524070e85faff4a6a9eef49553ebc2b/"
    "sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
)


def run_odb_area_breakdown(work_dir: Path) -> dict:
    openroad = os.environ.get("OPENROAD_BIN")
    if not openroad:
        cand = "/home/soclab/.local/OpenROAD/bin/openroad"
        openroad = cand if Path(cand).exists() else (shutil.which("openroad") or "openroad")

    tsv = work_dir / "odb_area.tsv"
    env = dict(os.environ, SOC_ROOT=str(REPO_ROOT), OUT_TSV=str(tsv))
    subprocess.run(
        [openroad, "-no_splash", "-exit", str(SCRIPT_DIR / "exp11_odb_area.tcl")],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )

    die_um = [5200.0, 4600.0]
    cats = {}
    dot4_center = [2880.0, 1280.0]
    for ln in tsv.read_text().splitlines():
        parts = ln.split("\t")
        if parts[0] == "DIE":
            die_um = [round(float(parts[1]), 2), round(float(parts[2]), 2)]
        elif parts[0] == "CAT":
            cats[parts[1]] = {"count": int(parts[2]), "area_um2": round(float(parts[3]), 2)}
        elif parts[0] == "DOT4_CENTER":
            dot4_center = [float(parts[2]), float(parts[3])]
    return {"die_um": die_um, "categories": cats, "dot4_center_um": dot4_center}


def run_p3_dot4_yosys_area(work_dir: Path) -> dict:
    yosys_bin = os.environ.get("YOSYS_BIN") or (DEFAULT_YOSYS if Path(DEFAULT_YOSYS).exists() else shutil.which("yosys"))
    lib_path = Path(os.environ.get("SKY130_LIB", DEFAULT_SKY130_LIB))
    ys = work_dir / "p3_dot4_stat.ys"
    ys.write_text(
        f"read_verilog {P3_DOT4_RTL}\n"
        f"synth -top p3_dot4\n"
        f"dfflibmap -liberty {lib_path}\n"
        f"abc -liberty {lib_path} -script +strash;ifraig;map;topo;upsize;dnsize\n"
        f"opt_clean -purge\n"
        f"stat -liberty {lib_path}\n"
    )
    proc = subprocess.run([yosys_bin, "-s", str(ys)], check=True, capture_output=True, text=True)
    txt = proc.stdout + "\n" + proc.stderr
    cell_rows = re.findall(r"^\s*(\d+)\s+[0-9.E+-]+\s+sky130_fd_sc_hd__", txt, re.M)
    cell_count = sum(int(x) for x in cell_rows)
    m_area = re.search(r"Chip area for module '\\p3_dot4':\s+([0-9.]+)", txt)
    m_seq = re.search(r"of which used for sequential elements:\s+([0-9.]+)", txt)
    return {
        "cell_count": cell_count,
        "total_area_um2": round(float(m_area.group(1)), 2) if m_area else 0.0,
        "seq_area_um2": round(float(m_seq.group(1)), 2) if m_seq else 0.0,
        "flow": "Yosys SKY130HD TT (dfflibmap + abc)",
    }


def run_klayout_renders(dot4_center_um: list[float]) -> tuple[str, str]:
    assets_dir = VIZ_ROOT / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    out_full = assets_dir / "cpu_v5_klayout_full_die.png"
    out_zoom = assets_dir / "cpu_v5_klayout_core_closeup.png"

    klayout_bin = os.environ.get("KLAYOUT_BIN") or shutil.which("klayout") or "klayout"
    env = dict(
        os.environ,
        QT_QPA_PLATFORM="offscreen",
        SOC_ROOT=str(REPO_ROOT),
        OUT_FULL_PNG=str(out_full),
        OUT_ZOOM_PNG=str(out_zoom),
        DOT4_CX_UM=f"{dot4_center_um[0]:.2f}",
        DOT4_CY_UM=f"{dot4_center_um[1]:.2f}",
    )
    subprocess.run(
        [klayout_bin, "-z", "-r", str(SCRIPT_DIR / "exp11_klayout_render.py")],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    return "assets/cpu_v5_klayout_full_die.png", "assets/cpu_v5_klayout_core_closeup.png"


def main() -> None:
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    work = Path("/tmp/viz_exp11")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)

    print("1/3 Measuring exact ODB area breakdown on post_signoff_v5.odb...")
    odb = run_odb_area_breakdown(work)
    cats = odb["categories"]

    print("2/3 Measuring exact standalone p3_dot4 SKY130HD gate area via Yosys...")
    dot4_synth = run_p3_dot4_yosys_area(work)

    print("3/3 Rendering real KLayout CPU v5 full-die & core close-up PNGs...")
    full_rel, zoom_rel = run_klayout_renders(odb["dot4_center_um"])

    die_area_um2 = odb["die_um"][0] * odb["die_um"][1]
    macro_cats = ("sram_macros_12", "rom_macros_25")
    phys_only_cats = ("physical_decap_tap", "physical_fillers")
    active_std_cats = [k for k in cats if k not in macro_cats and k not in phys_only_cats]

    macro_area_um2 = round(sum(cats[k]["area_um2"] for k in macro_cats if k in cats), 2)
    active_std_area_um2 = round(sum(cats[k]["area_um2"] for k in active_std_cats), 2)
    phys_only_area_um2 = round(sum(cats[k]["area_um2"] for k in phys_only_cats if k in cats), 2)

    dot4_area = dot4_synth["total_area_um2"]
    dot4_synth["pct_of_die_area"] = round(dot4_area / die_area_um2 * 100.0, 3)
    dot4_synth["pct_of_active_std_area"] = round(dot4_area / max(1.0, active_std_area_um2) * 100.0, 2)
    dot4_synth["comb_area_um2"] = round(dot4_area - dot4_synth["seq_area_um2"], 2)

    out = {
        "schema_version": 1,
        "die_um": odb["die_um"],
        "die_area_um2": round(die_area_um2, 2),
        "die_area_mm2": round(die_area_um2 / 1e6, 4),
        "summary_totals_um2": {
            "macros_37_um2": macro_area_um2,
            "active_std_cells_um2": active_std_area_um2,
            "decap_tap_filler_um2": phys_only_area_um2,
            "macros_pct_of_die": round(macro_area_um2 / die_area_um2 * 100.0, 2),
            "active_std_pct_of_die": round(active_std_area_um2 / die_area_um2 * 100.0, 2),
        },
        "odb_categories": cats,
        "p3_dot4_standalone_sky130_area": dot4_synth,
        "dot4_cluster_center_um": odb["dot4_center_um"],
        "klayout_renders": {
            "full_die_png": full_rel,
            "core_closeup_png": zoom_rel,
            "closeup_window_um": [140.0, 140.0],
        },
        "area_accounting_note": (
            "Post-route ODB flattened combinational cells into _NNNN_ nets across hierarchy; "
            "all active standard cells, CTS buffers, antenna diodes, hold buffers, 12 SRAM + 25 ROM macros, "
            "and decap/fillers are exact from post_signoff_v5.odb, while full p3_dot4 gate area (256 FFs + "
            "16-MAC tree) is measured via Yosys SKY130HD TT stat -liberty."
        ),
    }
    out_p = EXP_DIR / "exp11_cpu_gds_and_area.json"
    out_p.write_text(json.dumps(out, indent=2) + "\n")
    shutil.rmtree(work, ignore_errors=True)
    print(f"Wrote {out_p}")
    print(
        f"  Active Std={active_std_area_um2/1e6:.3f} mm2 ({out['summary_totals_um2']['active_std_pct_of_die']}% die) | "
        f"Macros={macro_area_um2/1e6:.3f} mm2 | p3_dot4={dot4_area/1e3:.1f}k um2 ({dot4_synth['pct_of_die_area']}% die, {dot4_synth['pct_of_active_std_area']}% active std)"
    )


if __name__ == "__main__":
    main()
