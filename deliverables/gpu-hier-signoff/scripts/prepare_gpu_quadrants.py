#!/usr/bin/env python3
"""Prepare four-quadrant GPU blocks with exact baseline pin compatibility and cell conservation."""
from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import math
from pathlib import Path
import re

BASE = Path("/mnt/hotmodels/SOC/deliverables/gpu-hier-signoff")
SRC_ROOT = Path("/mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/sources")
STAGED = BASE / "openram/staged"
MACROS = (
    "vortex_dp_80x64_w4",
    "vortex_sp_32x256_w1",
    "vortex_sp_64x128_w8",
    "vortex_sp_32x1024_w4",
)

QUANTUM = 15.64
NAMES = ("LL", "LR", "UL", "UR")
MET5_PITCH = 27.2
TOP_MET5_PHASE = 26.52


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snap_up(v: float) -> float:
    return -(-v // QUANTUM) * QUANTUM


def snap_down(v: float) -> float:
    return (v // QUANTUM) * QUANTUM


def met5_offset(block_y0: float) -> float:
    return round((TOP_MET5_PHASE + 2.72 - block_y0) % MET5_PITCH, 3)


def split_modules(text: str) -> dict[str, str]:
    mods = {}
    for m in re.finditer(r"^module (\S+?)\s*\((.*?)^endmodule", text, re.S | re.M):
        mods[m.group(1)] = m.group(0)
    return mods


def dedupe_ports(module_text: str) -> tuple[str, list[str]]:
    head, rest = module_text.split(";", 1)
    name, plist = head.split("(", 1)
    seen, ports = set(), []
    for p in plist.rstrip(") \n").split(","):
        p = p.strip()
        if p and p not in seen:
            seen.add(p)
            ports.append(p)
    directions, out, conflicts = {}, [], []
    for line in rest.split("\n"):
        m = re.match(r"^\s*(input|output|inout)\s*(\[\d+:\d+\])?\s*([^;\s]+)\s*;\s*$", line)
        if m:
            key = m.group(3)
            if key in directions:
                if directions[key] != m.group(1):
                    conflicts.append(key)
                continue
            directions[key] = m.group(1)
        out.append(line)
    text = name + "(" + ",\n    ".join(x + " " if x.startswith("\\") else x for x in ports) + ");" + "\n".join(out)
    return text, conflicts


def sanitize_ports(mods: dict[str, str]) -> dict[str, str]:
    pat = re.compile(r"\\(part_\S+)(?=\s)")
    names, words = set(), set()
    for t in mods.values():
        names.update(pat.findall(t))
        words.update(re.findall(r"\b[A-Za-z_][A-Za-z0-9_$]*\b", t))
    mapping, used = {}, set(words)
    for n in sorted(names):
        s = base = re.sub(r"[^A-Za-z0-9_]", "_", n)
        k = 1
        while s in used:
            s, k = f"{base}_{k}", k + 1
        used.add(s)
        mapping[n] = s
    for k, t in mods.items():
        mods[k] = pat.sub(lambda m: mapping[m.group(1)], t)
    return {v: k for k, v in mapping.items()}


def port_list(module_text: str):
    ports = []
    for m in re.finditer(r"^\s*(input|output|inout)\s*(?:\[(\d+):(\d+)\])?\s*([^;]+);", module_text, re.M):
        for name in m.group(4).split(","):
            name = name.strip()
            if name:
                ports.append((name, m.group(1), int(m.group(2)) if m.group(2) else None, int(m.group(3)) if m.group(3) else None))
    return ports


def legalize(wanted: list[float], lo: float, hi: float, pitch: float, forbidden: list[tuple[float, float]]) -> list[float]:
    slots = []
    k = int(-(-lo // pitch))
    while k * pitch <= hi:
        v = k * pitch
        if not any(a <= v <= b for a, b in forbidden):
            slots.append(v)
        k += 1
    order = sorted(range(len(wanted)), key=lambda i: wanted[i])
    if len(order) > len(slots):
        raise ValueError(f"{len(order)} pins do not fit {len(slots)} slots")
    result = [0.0] * len(wanted)
    pos = 0
    picks = []
    for rank, i in enumerate(order):
        j = max(pos, bisect.bisect_left(slots, wanted[i]))
        j = min(j, len(slots) - (len(order) - rank))
        picks.append(j)
        pos = j + 1
    for rank, i in enumerate(order):
        result[i] = slots[picks[rank]]
    return result


def inside(point: tuple[float, float], box: tuple[float, float, float, float], tol: float) -> bool:
    x, y = point
    return box[0] - tol <= x <= box[2] + tol and box[1] - tol <= y <= box[3] + tol


def logic_cells(text: str) -> set[str]:
    found = re.findall(r"^\s*(sky130_fd_sc_hd__\S+|vortex_\S+)\s+(\S+)\s*\(", text, re.M)
    return {inst.replace("\\", "") for master, inst in found if not re.search(r"tapvpwrvgnd|fill|decap", master)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--partition", type=Path, required=True)
    parser.add_argument("--flat-netlist", type=Path, required=True)
    parser.add_argument("--baseline-pins", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--die", type=float, default=7400.0)
    parser.add_argument("--channel", type=float, default=100.0)
    parser.add_argument("--inset", type=float, default=15.64)
    parser.add_argument("--period", type=float, default=10.0)
    parser.add_argument("--io-latency", type=float, default=2.5)
    parser.add_argument("--pin-pitch", type=float, nargs=2, default=(1.36, 0.92))
    parser.add_argument("--channel-delay", type=float, default=0.15)
    parser.add_argument("--flat-budgets", type=float, default=2.7)
    parser.add_argument("--keepout", type=float, default=40.0)
    parser.add_argument("--keepout-reach", type=float, default=250.0)
    parser.add_argument("--setup-margin", type=float, default=0.2)
    parser.add_argument("--hold-margin", type=float, default=0.0)
    parser.add_argument("--rc-scale", type=float, default=None)
    parser.add_argument("--num-cores", type=int, default=16)
    parser.add_argument("--timing-gpl-blocks", nargs="*", default=["LR", "UL"], choices=NAMES)
    parser.add_argument("--pull-flops", action="append", default=["UL:*icache*core_rsp_queue*data_out_r*"])
    args = parser.parse_args()

    part = args.partition.resolve()
    baseline_pins = json.loads(args.baseline_pins.read_text())["pins"]
    text = (part / "quad.v").read_text()
    mods = split_modules(text)
    top_name = next(n for n in mods if not n.endswith(tuple(f"_q{q}" for q in range(4))))
    conflicts = {}
    for n in list(mods):
        if n != top_name:
            mods[n], bad = dedupe_ports(mods[n])
            conflicts[n] = bad
    if any(conflicts.values()):
        raise ValueError("ports with conflicting directions: " + json.dumps({k: v[:5] for k, v in conflicts.items() if v}))
    original_port = sanitize_ports(mods)

    d, half = args.die, args.channel / 2
    c = d / 2
    x0 = [snap_up(args.inset), snap_up(c + half)]
    x1 = [snap_down(c - half), snap_down(d - args.inset)]
    y0, y1 = x0, x1
    boxes = {
        0: (x0[0], y0[0], x1[0], y1[0]),
        1: (x0[1], y0[0], x1[1], y1[0]),
        2: (x0[0], y0[1], x1[0], y1[1]),
        3: (x0[1], y0[1], x1[1], y1[1]),
    }

    nets = {}
    for line in (part / "nets.tsv").read_text().splitlines():
        f = line.split("\t")
        parts = {}
        for item in f[5:]:
            q, n, x, y = item.split(":")
            parts[int(q)] = (int(n), float(x), float(y))
        nets[f[0].replace("\\", "")] = dict(driver=int(f[1]), arrival=float(f[2]), slack=float(f[3]), chip_ports=int(f[4]), parts=parts)

    chip = {}
    for line in (part / "ports.tsv").read_text().splitlines():
        name, io, a, b, cc, dd = line.split("\t")
        chip[name.replace("\\", "")] = (io, (float(a) + float(cc)) / 2, (float(b) + float(dd)) / 2)

    macros = [l.split("\t") for l in (part / "macros.tsv").read_text().splitlines() if l.strip()]
    assert len(macros) == 37, f"Expected 37 macros in macros.tsv, got {len(macros)}"

    staged_lefs = " ".join(str(STAGED / m / f"{m}.lef") for m in MACROS)
    staged_libs = " ".join(str(STAGED / m / f"{m}_TT_1p8V_25C.lib") for m in MACROS)
    keep = [
        "export PLATFORM = sky130hd",
        f"export PRE_PDN_TCL = {SRC_ROOT / 'ppa/openram/connect_openram_power.tcl'}",
        f"export ADDITIONAL_LEFS = {staged_lefs}",
        f"export ADDITIONAL_LIBS = {staged_libs}",
    ]

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    summary = {}
    dense_edges = []
    sizes = {
        "vortex_dp_80x64_w4": (616.18, 272.69),
        "vortex_sp_32x1024_w4": (700.26, 661.19),
        "vortex_sp_32x256_w1": (491.18, 383.405),
        "vortex_sp_64x128_w8": (543.9, 394.21),
    }

    for q in range(4):
        mod = f"{top_name}_part{q}_q" if f"{top_name}_part{q}_q" in mods else next(n for n in mods if n.endswith(f"_q{q}") or n.endswith(f"part{q}_q"))
        bx0, by0, bx1, by1 = boxes[q]
        w, h = bx1 - bx0, by1 - by0
        right_side, upper_side = q in (1, 3), q in (2, 3)
        vert_edge_x = 0.0 if right_side else w
        horz_edge_y = 0.0 if upper_side else h
        bdir = out / f"q{q}_{NAMES[q]}"
        bdir.mkdir(exist_ok=True)
        (bdir / "block.v").write_text(mods[mod] + "\n")

        mine = [m for m in macros if int(m[2]) == q]
        forbid_v, forbid_h, unmatched = [], [], []
        lines = ["# Macro placement relative to the block origin."]
        for name, master, _, mx, my, orient in mine:
            lx, ly = float(mx) - bx0, float(my) - by0
            lines.append(f"place_macro -macro_name {{{name}}} -location {{{lx:.3f} {ly:.3f}}} -orientation {orient} -exact")

        rects = [(float(mx) - bx0, float(my) - by0, *sizes[master]) for _, master, _, mx, my, _ in mine]
        halo_x = 25.0
        for ax, ay, aw, ah in rects:
            for bx, by, bw, bh in rects:
                gap = bx - (ax + aw)
                if 2 * halo_x < gap < 110 and min(ay + ah, by + bh) > max(ay, by):
                    halo_x = math.ceil(gap / 2 + 1)
        for ax, ay, aw, ah in rects:
            for gap in (ax - 10, (w - 10) - (ax + aw)):
                if halo_x < gap < halo_x + 15:
                    halo_x = math.ceil(gap + 1)
        lines.append(f"cut_rows -halo_width_x {halo_x:g} -halo_width_y 61")

        for name, master, _, mx, my, orient in mine:
            mw, mh = sizes[master]
            lx, ly = float(mx) - bx0, float(my) - by0
            if min(abs(lx - (0.0 if right_side else w)), abs(lx + mw - (0.0 if right_side else w))) < args.keepout_reach:
                forbid_v.append((ly - args.keepout, ly + mh + args.keepout))
            if min(abs(ly - (0.0 if upper_side else h)), abs(ly + mh - (0.0 if upper_side else h))) < args.keepout_reach:
                forbid_h.append((lx - args.keepout, lx + mw + args.keepout))
        (bdir / "macro-placement.tcl").write_text("\n".join(lines) + "\n", newline="\n")

        ports = port_list(mods[mod])
        vert, horz, outer, sdc, budget_ports = [], [], [], [], []
        for name, direction, msb, lsb in ports:
            escaped = name.startswith("\\")
            raw = name.lstrip("\\")
            if msb is None:
                bits = [(raw, raw.replace("[", "\\[").replace("]", "\\]") if escaped else raw)]
            else:
                bits = [(f"{raw}[{i}]", f"{raw}[{i}]") for i in range(min(msb, lsb), max(msb, lsb) + 1)]
            for bit, sdc_name in bits:
                flat_name = original_port.get(bit, bit)
                net_name = flat_name[len("part_"):] if flat_name.startswith("part_") else flat_name
                info = nets.get(net_name)
                if bit in chip and info is not None and q in info["parts"] and inside(chip[bit][1:], boxes[q], 40):
                    # Exact pin-compatibility override: use baseline_pins[bit] y_um directly!
                    bp = baseline_pins[bit]
                    outer.append((bit, bp["y_um"] - by0, bp["y_um"]))
                elif bit in ("clk_i", "rst_ni") or info is None:
                    if info is None and bit not in chip:
                        unmatched.append(bit)
                    horz.append((bit, (w - 30.0) if not right_side else 30.0, True))
                else:
                    own = info["parts"].get(q, (0, bx0 + w / 2, by0 + h / 2))
                    others = [v for k, v in info["parts"].items() if k != q]
                    ox = sum(v[1] for v in others) / max(len(others), 1)
                    oy = sum(v[2] for v in others) / max(len(others), 1)
                    cross_x = any((k % 2) != (q % 2) for k in info["parts"] if k != q)
                    cross_y = any((k // 2) != (q // 2) for k in info["parts"] if k != q)
                    if cross_x and (not cross_y or abs(c - own[1]) <= abs(c - own[2])):
                        vert.append((bit, (own[2] + oy) / 2 - by0, False))
                    else:
                        horz.append((bit, (own[1] + ox) / 2 - bx0, False))
                if info is not None and info["driver"] >= 0 and bit not in chip and info["slack"] < 1e29:
                    x = round(max(info["arrival"], 0.0) + args.flat_budgets + max(info["slack"], 0.0) / 2, 3)
                    if info["driver"] == q:
                        sdc.append(f"set_output_delay {args.period - x:.3f} -clock core_clock [get_ports {{{sdc_name}}}]")
                    else:
                        sdc.append(f"set_input_delay {x + args.channel_delay:.3f} -clock core_clock [get_ports {{{sdc_name}}}]")
                    budget_ports.append(dict(port=sdc_name, net=net_name, side="out" if info["driver"] == q else "in", x=x))

        margin = 70.0
        try:
            pv = legalize([v[1] for v in vert], margin, h - margin, args.pin_pitch[0], forbid_v)
        except ValueError:
            pv = legalize([v[1] for v in vert], margin, h - margin, args.pin_pitch[0] / 2, forbid_v)
            dense_edges.append(f"{NAMES[q]}:vertical")
        horz_layer = "met2"
        try:
            ph = legalize([v[1] for v in horz], margin, w - margin, args.pin_pitch[1], forbid_h)
        except ValueError:
            ph = legalize([v[1] for v in horz], margin, w - margin, args.pin_pitch[1] / 2, forbid_h)
            horz_layer = None
            dense_edges.append(f"{NAMES[q]}:horizontal")

        io = [
            "# Fixed block pins (channel edges; chip ports match exact baseline y coordinates).",
            "set student_mini_pins [dict create]",
        ]
        for (bit, _, _), y in zip(vert, pv):
            io.append(f"dict set student_mini_pins {{{bit}}} {{met3 {vert_edge_x:.3f} {y:.3f} 1.0 0.3}}")
        for (bit, _, _), x in zip(horz, ph):
            layer = horz_layer or ("met2" if round(x / (args.pin_pitch[1] / 2)) % 2 == 0 else "met4")
            io.append(f"dict set student_mini_pins {{{bit}}} {{{layer} {x:.3f} {horz_edge_y:.3f} 0.3 1.0}}")
        chip_x = 0.0 if outer and chip[outer[0][0]][1] < d / 2 else w
        for bit, ly, _ in outer:
            io.append(f"dict set student_mini_pins {{{bit}}} {{met3 {chip_x:.3f} {ly:.3f} 1.0 0.3}}")
        (bdir / "chip_pins.json").write_text(json.dumps(
            [dict(port=bit, x=round(bx0 + chip_x, 3), y=round(abs_y, 3), die_x=0.0 if chip_x == 0.0 else d)
             for bit, _, abs_y in outer]
        ) + "\n")

        io += [
            "set student_mini_placed 0",
            "foreach bt [[ord::get_db_block] getBTerms] {",
            "  set key [regsub -all {\\\\} [$bt getName] {}]",
            "  if {![dict exists $student_mini_pins $key]} { continue }",
            "  lassign [dict get $student_mini_pins $key] layer x y sx sy",
            "  place_pin -pin_name [$bt getName] -layer $layer -location [list $x $y] -pin_size [list $sx $sy]",
            "  incr student_mini_placed",
            "}",
            'puts "STUDENT_MINI_PINS_PLACED $student_mini_placed of [dict size $student_mini_pins]"',
            'if {$student_mini_placed != [dict size $student_mini_pins]} { error "block pins not all matched" }',
        ]
        (bdir / "io.tcl").write_text("\n".join(io) + "\n", newline="\n")

        sdc_text = [
            "# Block budgets from flat STA (100 MHz, zero false paths).",
            f"create_clock -name core_clock -period {args.period:.3f} [get_ports clk_i]",
            f"create_clock -name io_clock -period {args.period:.3f}",
            f"set_clock_latency {args.io_latency:.3f} [get_clocks io_clock]",
        ]
        for b, _, _ in outer:
            kind = chip.get(b, ("",))[0]
            if kind == "INPUT" and b != "clk_i":
                sdc_text.append(f"set_input_delay 0.5 -clock io_clock [get_ports {{{b}}}]")
            elif kind == "OUTPUT":
                sdc_text.append(f"set_output_delay 0.5 -clock io_clock [get_ports {{{b}}}]")
        (bdir / "constraint.sdc").write_text("\n".join(sdc_text + sdc) + "\n", newline="\n")
        (bdir / "budgets.json").write_text(json.dumps(budget_ports) + "\n")

        (bdir / "config.mk").write_text("\n".join([
            "export PLATFORM = sky130hd",
            f"export WORK_HOME = {BASE / 'work/orfs_work'}",
            f"export DESIGN_NAME = {mod}",
            f"export PRE_PDN_TCL = {SRC_ROOT / 'ppa/openram/connect_openram_power.tcl'}",
            f"export SYNTH_NETLIST_FILES = {bdir / 'block.v'}",
            f"export VERILOG_FILES = {bdir / 'block.v'}",
            f"export SDC_FILE = {bdir / 'constraint.sdc'}",
            f"export DIE_AREA = 0 0 {w:.2f} {h:.2f}",
            f"export CORE_AREA = 10 10 {w - 10:.2f} {h - 10:.2f}",
            f"export MACRO_PLACEMENT_TCL = {bdir / 'macro-placement.tcl'}",
            f"export IO_CONSTRAINTS = {bdir / 'io.tcl'}",
            "export PLACE_DENSITY = 0.30",
            "export SKIP_INCREMENTAL_REPAIR = 0",
            "export SKIP_CTS_REPAIR_TIMING = 0",
            f"export SETUP_SLACK_MARGIN = {args.setup_margin:g}",
            *(["export HOLD_SLACK_MARGIN = {0:g}".format(args.hold_margin)] if args.hold_margin > 0 else []),
            "export CAP_MARGIN = 20",
            "export SLEW_MARGIN = 20",
            *(["export GLOBAL_PLACEMENT_ARGS = -timing_driven_net_weight_max 10 -timing_driven_nets_percentage 20"
               " -timing_driven_net_reweight_overflow {79 64 49 35 20}"] if NAMES[q] in args.timing_gpl_blocks else []),
            f"export PDN_TCL = {SRC_ROOT / 'integration/student-mini/gpu_block_pdn.tcl'}",
            f"export STUDENT_MINI_BLOCK_MET5_OFFSET = {met5_offset(by0):.2f}",
            "export MAX_ROUTING_LAYER = met4",
            "export GLOBAL_ROUTE_ARGS = -congestion_report_iter_step 5 -allow_congestion",
            *(
                [
                    f"export PRE_GLOBAL_ROUTE_TCL = {BASE / 'scripts/pre_global_route_calibrated.tcl'}",
                    *(f"export PRE_{step}_TCL = {SRC_ROOT / 'integration/student-mini/rc_calibrated.tcl'}"
                      for step in ("GLOBAL_PLACE", "RESIZE", "CTS")),
                    f"export STUDENT_MINI_RC_SCALE = {args.rc_scale:g}",
                ]
                if args.rc_scale is not None
                else [f"export PRE_GLOBAL_ROUTE_TCL = {SRC_ROOT / 'integration/student-mini/grt_allow_congestion.tcl'}"]
            ),
            *[line for spec in args.pull_flops if spec.split(":", 1)[0] == NAMES[q] for line in (
                f"export POST_GLOBAL_PLACE_TCL = {SRC_ROOT / 'integration/student-mini/gpu_block_pull_flops.tcl'}",
                "export STUDENT_MINI_PULL_PATTERN = " + " ".join(spec.split(":", 1)[1].split(",")),
            )],
            f"export NUM_CORES = {args.num_cores}",
            "export SKIP_ANTENNA_REPAIR_POST_DRT = 1",
            "export OPENROAD_EXE = /home/soclab/.local/OpenROAD/bin/openroad",
            "export YOSYS_EXE = /home/soclab/tools/oss-cad-suite/bin/yosys",
            "export GDS_FINAL_FILE =",
            *keep,
        ]) + "\n", newline="\n")

        summary[NAMES[q]] = dict(
            module=mod, origin=[bx0, by0], size=[w, h], macros=len(mine),
            unmatched_ports=len(unmatched), vertical_edge_pins=len(vert),
            horizontal_edge_pins=len(horz), chip_edge_pins=len(outer),
            budgets=len(sdc),
            cells=len(re.findall(r"^\s*sky130_fd_sc_hd__\S+\s", mods[mod], re.M)),
        )

    (out / "top.v").write_text(mods[top_name] + "\n")
    (out / "common.mk").write_text("\n".join(keep) + "\n")
    (out / "summary.json").write_text(json.dumps(dict(top=top_name, die=d, channel=args.channel, boxes=boxes, blocks=summary), indent=2) + "\n")

    # Strict logic-cell conservation verification against flat 3_place.v
    flat_cells = logic_cells(args.flat_netlist.read_text())
    split_cells = set()
    per_block_cells = {}
    for q in range(4):
        bname = f"q{q}_{NAMES[q]}"
        found = logic_cells((out / bname / "block.v").read_text())
        overlap = split_cells & found
        if overlap:
            raise ValueError(f"Cells duplicated across partitions: {sorted(overlap)[:5]}")
        split_cells |= found
        per_block_cells[bname] = len(found)
    if split_cells != flat_cells:
        raise ValueError(
            f"Cell conservation FAILED! missing={sorted(flat_cells - split_cells)[:5]}, "
            f"extra={sorted(split_cells - flat_cells)[:5]}"
        )

    completion = {
        "status": "GPU_PARTITION_STAGE_PASS",
        "flat_logic_cells": len(flat_cells),
        "blocks": per_block_cells,
        "total_macros": len(macros),
        "one_track_pin_edges": dense_edges,
        "artifacts": {str(p.relative_to(out)): sha256(p) for p in sorted(out.rglob("*")) if p.is_file()},
        "reason": "Four partitions hold exactly the flat logic cells (0 lost, 0 duplicated); exact baseline chip pins preserved.",
    }
    (out / "completion.json").write_text(json.dumps(completion, indent=2) + "\n")
    print(json.dumps({"status": "GPU_PARTITION_STAGE_PASS", "flat_logic_cells": len(flat_cells), "blocks": per_block_cells, "one_track_pin_edges": dense_edges}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
