#!/usr/bin/env python3
"""Prepare top-level assembly config for the 4-quadrant GPU with exact 2,366 baseline pins."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

BASE = Path("/mnt/hotmodels/SOC/deliverables/gpu-hier-signoff")
SRC_ROOT = Path("/mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/sources")
sys.path.insert(0, str(SRC_ROOT / "scripts"))
from prepare_student_mini_gpu_top import direct_chip_feedthroughs  # noqa: E402

TOP_MET5_OFFSET = 2.04
NAMES = ("LL", "LR", "UL", "UR")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blocks", type=Path, required=True)
    parser.add_argument("--block-runs", type=Path, nargs=4, required=True)
    parser.add_argument("--baseline-pins", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--io-latency", type=float, default=4.5)
    parser.add_argument("--num-cores", type=int, default=16)
    args = parser.parse_args()

    summary = json.loads((args.blocks / "summary.json").read_text())
    baseline_pins = json.loads(args.baseline_pins.read_text())["pins"]
    text = (args.blocks / "top.v").read_text()
    top = summary["top"]
    m = re.search(r"^module " + re.escape(top) + r"\b.*?^endmodule", text, re.S | re.M)
    assert m, f"No module {top} in {args.blocks / 'top.v'}"

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    top_text = m.group(0)
    insts = [summary["blocks"][n]["module"] + "_inst" for n in NAMES]
    netlists = [Path(json.loads(r.read_text())["result_directory"]) / "6_final.v" for r in args.block_runs]
    top_text, rewired = direct_chip_feedthroughs(top_text, insts, netlists)
    (out / "feedthrough_rewiring.json").write_text(json.dumps(rewired, indent=2) + "\n")
    (out / "top.v").write_text(top_text + "\n")

    lefs, libs, place = [], [], ["# Hardened quadrant blocks at their quadrant origins."]
    for q in range(4):
        module = summary["blocks"][NAMES[q]]["module"]
        done = json.loads(args.block_runs[q].read_text())
        if done.get("status") != "PLATFORM_PHYSICAL_ROUTE_STAGE_PASS" or "abstract" not in done:
            raise ValueError(f"block {NAMES[q]} has no passing hardened run: {args.block_runs[q]}")
        if done.get("max_routing_layer") != "met4":
            raise ValueError(f"block {NAMES[q]} was not restricted to met4 signal routing")
        lef, lib = Path(done["abstract"]["lef"]), Path(done["abstract"]["lib"])
        assert lef.is_file() and lib.is_file()
        text_lef, n = re.subn(r"\n    LAYER met5 ;\n     RECT [^\n]*;", "", lef.read_text(), count=1)
        if n != 1 or "LAYER met5" not in text_lef.split("  OBS")[0]:
            raise ValueError(f"block {NAMES[q]}: unexpected abstract met5 layout in {lef}")
        (out / lef.name).write_text(text_lef)
        lefs.append(str(out / lef.name))
        libs.append(str(lib))
        x, y = summary["blocks"][NAMES[q]]["origin"]
        place.append(f"place_macro -macro_name {{{module}_inst}} -location {{{x:.3f} {y:.3f}}} -orientation R0 -exact")
    place.append("cut_rows -halo_width_x 2 -halo_width_y 2")
    (out / "macro-placement.tcl").write_text("\n".join(place) + "\n", newline="\n")

    # Exact 2,366 baseline pins
    io = [
        "# Exact baseline GPU chip boundary pin placement (2,366 signal pins).",
        "set gpu_hier_top_pins [dict create]",
    ]
    for name in sorted(baseline_pins):
        p = baseline_pins[name]
        io.append(f"dict set gpu_hier_top_pins {{{name}}} {{{p['layer']} {p['x_um']:.3f} {p['y_um']:.3f} {p['width_um']:.1f} {p['height_um']:.1f}}}")
    io += [
        "set placed 0",
        "foreach bt [[ord::get_db_block] getBTerms] {",
        "  set key [$bt getName]",
        "  if {![dict exists $gpu_hier_top_pins $key]} { error \"Top BTerm missing from baseline_pins: $key\" }",
        "  lassign [dict get $gpu_hier_top_pins $key] layer x y sx sy",
        "  place_pin -pin_name $key -layer $layer -location [list $x $y] -pin_size [list $sx $sy]",
        "  incr placed",
        "}",
        'puts "GPU_HIER_TOP_PINS_PLACED $placed of [dict size $gpu_hier_top_pins]"',
        'if {$placed != [dict size $gpu_hier_top_pins]} { error "Top pins not all matched" }',
    ]
    (out / "io.tcl").write_text("\n".join(io) + "\n", newline="\n")

    sdc = (SRC_ROOT / "integration/student-mini/gpu_constraint.sdc").read_text()
    sdc = re.sub(r"set_clock_latency \S+ \[get_clocks io_clock\]", f"set_clock_latency {args.io_latency} [get_clocks io_clock]", sdc)
    (out / "constraint.sdc").write_text(sdc, newline="\n")

    die = summary["die"]
    (out / "config.mk").write_text("\n".join([
        "export PLATFORM = sky130hd",
        f"export WORK_HOME = {BASE / 'work/orfs_work'}",
        f"export DESIGN_NAME = {top}",
        f"export SYNTH_NETLIST_FILES = {out / 'top.v'}",
        f"export VERILOG_FILES = {out / 'top.v'}",
        f"export SDC_FILE = {out / 'constraint.sdc'}",
        f"export DIE_AREA = 0 0 {die:g} {die:g}",
        f"export CORE_AREA = 10 10 {die - 10:g} {die - 10:g}",
        f"export MACRO_PLACEMENT_TCL = {out / 'macro-placement.tcl'}",
        f"export ADDITIONAL_LEFS = {' '.join(lefs)}",
        f"export ADDITIONAL_LIBS = {' '.join(libs)}",
        f"export IO_CONSTRAINTS = {out / 'io.tcl'}",
        f"export PDN_TCL = {SRC_ROOT / 'integration/student-mini/gpu_top_pdn.tcl'}",
        f"export POST_PDN_TCL = {SRC_ROOT / 'integration/student-mini/gpu_top_pdn_bridge.tcl'}",
        f"export STUDENT_MINI_TOP_MET5_OFFSET = {TOP_MET5_OFFSET:.2f}",
        "export PLACE_DENSITY = 0.30",
        "export DONT_BUFFER_PORTS = 1",
        f"export PRE_RESIZE_TCL = {SRC_ROOT / 'integration/student-mini/gpu_top_skip_empty_metrics.tcl'}",
        f"export PRE_DETAIL_PLACE_TCL = {SRC_ROOT / 'integration/student-mini/gpu_top_skip_empty_metrics.tcl'}",
        "export GLOBAL_ROUTE_ARGS = -congestion_report_iter_step 5 -allow_congestion",
        f"export PRE_GLOBAL_ROUTE_TCL = {SRC_ROOT / 'integration/student-mini/grt_allow_congestion.tcl'}",
        "export CTS_ARGS = -sink_clustering_enable -repair_clock_nets -sink_clustering_size 1 -sink_clustering_max_diameter 50 "
        "-macro_clustering_size 1 -macro_clustering_max_diameter 50 -distance_between_buffers 300 -balance_levels",
        f"export POST_CTS_TCL = {SRC_ROOT / 'integration/student-mini/gpu_top_clock_pin_buffers.tcl'}",
        f"export NUM_CORES = {args.num_cores}",
        "export SKIP_ANTENNA_REPAIR_POST_DRT = 1",
        "export OPENROAD_EXE = /home/soclab/.local/OpenROAD/bin/openroad",
        "export YOSYS_EXE = /home/soclab/tools/oss-cad-suite/bin/yosys",
        "export GDS_FINAL_FILE =",
    ]) + "\n", newline="\n")

    print(json.dumps(dict(
        out=str(out), top=top, chip_pins=len(baseline_pins),
        rewired_feedthroughs=len(rewired),
        sha256=hashlib.sha256((out / "config.mk").read_bytes()).hexdigest(),
    ), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
