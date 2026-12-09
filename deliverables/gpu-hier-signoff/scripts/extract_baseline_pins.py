#!/usr/bin/env python3
"""Extract exact die area and all 2,366 signal pins from baseline GPU DEF."""
from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path
import re

BASE_DEF = Path("/mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/physical/gpu/top/6_final.def.gz")
OUT_DIR = Path("/mnt/hotmodels/SOC/deliverables/gpu-hier-signoff/flat")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    raw = gzip.open(BASE_DEF, "rt").read()
    die_m = re.search(r"^DIEAREA\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*;", raw, re.M)
    assert die_m and tuple(map(int, die_m.groups())) == (0, 0, 7400000, 7400000), f"Unexpected DIEAREA: {die_m}"

    pm = re.search(r"^PINS\s+(\d+)\s*;(.*?)^END PINS", raw, re.M | re.S)
    assert pm, "PINS section not found"

    pins = {}
    for mm in re.finditer(
        r"^\s*-\s+(\S+)\s+\+\s+NET\s+\S+(?:\s+\+\s+SPECIAL)?\s+\+\s+DIRECTION\s+(\w+)\s+\+\s+USE\s+(\w+)(.*?);\s*$",
        pm.group(2), re.M | re.S,
    ):
        name, direction, use, rest = mm.groups()
        if use != "SIGNAL":
            continue
        lm = re.search(r"\+\s+LAYER\s+(\w+)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)", rest)
        loc_m = re.search(r"\+\s+(?:PLACED|FIXED|COVER)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)", rest)
        assert lm and loc_m, f"Malformed pin {name}"
        layer = lm.group(1)
        x_um = int(loc_m.group(1)) / 1000.0
        y_um = int(loc_m.group(2)) / 1000.0
        assert layer == "met3" and x_um == 0.0, f"Unexpected pin {name}: layer={layer} x={x_um}"
        pins[name] = {
            "direction": direction,
            "layer": layer,
            "x_um": x_um,
            "y_um": y_um,
            "width_um": 1.0,
            "height_um": 0.3,
        }

    assert len(pins) == 2366, f"Expected 2366 signal pins, got {len(pins)}"

    meta = {
        "source_def": str(BASE_DEF),
        "source_def_gz_sha256": hashlib.sha256(BASE_DEF.read_bytes()).hexdigest(),
        "die_area_dbu": [0, 0, 7400000, 7400000],
        "die_area_um": [0.0, 0.0, 7400.0, 7400.0],
        "signal_pin_count": len(pins),
        "pins": pins,
    }
    (OUT_DIR / "baseline_pins.json").write_text(json.dumps(meta, indent=2) + "\n")

    lines = [
        "# Exact baseline GPU chip boundary pin placement (2,366 signal pins at x=0.000 on met3).",
        "set gpu_hier_pins [dict create]",
    ]
    for name in sorted(pins):
        p = pins[name]
        lines.append(f"dict set gpu_hier_pins {{{name}}} {{{p['layer']} {p['x_um']:.3f} {p['y_um']:.3f} {p['width_um']:.1f} {p['height_um']:.1f}}}")
    lines += [
        "set gpu_hier_placed 0",
        "foreach bt [[ord::get_db_block] getBTerms] {",
        "  set key [$bt getName]",
        "  if {![dict exists $gpu_hier_pins $key]} { error \"Unexpected top BTerm not in baseline_pins: $key\" }",
        "  lassign [dict get $gpu_hier_pins $key] layer x y sx sy",
        "  place_pin -pin_name $key -layer $layer -location [list $x $y] -pin_size [list $sx $sy]",
        "  incr gpu_hier_placed",
        "}",
        "puts \"GPU_HIER_PINS_PLACED $gpu_hier_placed of [dict size $gpu_hier_pins]\"",
        "if {$gpu_hier_placed != [dict size $gpu_hier_pins]} { error \"Not all baseline pins placed!\" }",
    ]
    (OUT_DIR / "pin_placement.tcl").write_text("\n".join(lines) + "\n")
    print(f"Extracted {len(pins)} baseline signal pins -> flat/baseline_pins.json & flat/pin_placement.tcl")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
