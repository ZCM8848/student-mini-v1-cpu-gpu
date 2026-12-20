#!/usr/bin/env python3
"""Extract exact 2,366 external signal pin locations from baseline GPU top 6_final.def.gz
and emit ORFS IO_CONSTRAINTS (pin_placement.tcl) with exact coordinates and pin sizes."""
from __future__ import annotations

import os

import gzip
import json
from pathlib import Path
import re

SOC_ROOT = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[3])).resolve()
BASE_DEF = SOC_ROOT / "source/student-mini-v1-cpu-gpu/physical/gpu/top/6_final.def.gz"
OUT_DIR = SOC_ROOT / "deliverables/gpu-signoff/orfs"
OUT_TCL = OUT_DIR / "pin_placement.tcl"
OUT_JSON = OUT_DIR / "pin_locations.json"


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    text = gzip.open(BASE_DEF, "rt").read()
    die_m = re.search(r"^DIEAREA\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*;", text, re.M)
    die = [int(x) for x in die_m.groups()]
    pins_sec = re.search(r"^PINS\s+(\d+)\s*;(.*?)^END PINS", text, re.M | re.S)
    assert pins_sec
    total = int(pins_sec.group(1))
    body = pins_sec.group(2)

    pins = []
    for m in re.finditer(
        r"^\s*-\s+(\S+)\s+\+\s+NET\s+\S+(?:\s+\+\s+SPECIAL)?\s+\+\s+DIRECTION\s+(\w+)\s+\+\s+USE\s+(\w+)(.*?);\s*$",
        body, re.M | re.S,
    ):
        name, direction, use, rest = m.group(1), m.group(2), m.group(3), m.group(4)
        lm = re.search(r"\+\s+LAYER\s+(\w+)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)", rest)
        pm = re.search(r"\+\s+(?:PLACED|FIXED|COVER)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)", rest)
        if not lm or not pm:
            pins.append(dict(name=name, direction=direction, use=use, layer=None, x=None, y=None))
            continue
        layer = lm.group(1)
        x1, y1, x2, y2 = [int(v) for v in lm.groups()[1:]]
        px, py = int(pm.group(1)), int(pm.group(2))
        pins.append(dict(
            name=name, direction=direction, use=use, layer=layer,
            x=round(px / 1000.0, 3), y=round(py / 1000.0, 3),
            w=round((x2 - x1) / 1000.0, 3), h=round((y2 - y1) / 1000.0, 3),
        ))

    signal = [p for p in pins if p["use"] == "SIGNAL" and p["x"] is not None]
    power = [p for p in pins if p["use"] in ("POWER", "GROUND")]
    print(f"DIEAREA (um): {[d/1000.0 for d in die]}  PINS total={total} signal={len(signal)} power={len(power)}")

    OUT_JSON.write_text(json.dumps(dict(
        die_um=[d / 1000.0 for d in die],
        signal_pins=signal,
        power_pins=power,
    ), indent=2) + "\n")

    with OUT_TCL.open("w") as f:
        f.write(f"# Exact baseline GPU chip boundary pin placement ({len(signal)} signal pins).\n")
        f.write("set gpu_signoff_pins [dict create]\n")
        for p in signal:
            # Keep LEFT-edge pin metal fully inside die [0, 7400] (box [0, sx] touching x=0, zero GRT-0036)
            # while remaining within 0.5 um <= 1.0 um tolerance of baseline DEF pin origin.
            px_in = p["w"] / 2.0 if p["x"] == 0.0 else p["x"]
            sx = round(round(px_in / 0.005) * 0.005, 3)
            sy = round(round(p["y"] / 0.005) * 0.005, 3)
            f.write(f'dict set gpu_signoff_pins {{{p["name"]}}} {{{p["layer"]} {sx:.3f} {sy:.3f} {p["w"]:.3f} {p["h"]:.3f}}}\n')
        f.write("""set placed 0
foreach bt [[ord::get_db_block] getBTerms] {
  set key [regsub -all {\\\\} [$bt getName] {}]
  if {![dict exists $gpu_signoff_pins $key]} { continue }
  lassign [dict get $gpu_signoff_pins $key] layer x y sx sy
  place_pin -pin_name [$bt getName] -layer $layer -location [list $x $y] -pin_size [list $sx $sy]
  incr placed
}
puts "GPU_SIGNOFF_PINS_PLACED $placed of [dict size $gpu_signoff_pins]"
if {$placed != [dict size $gpu_signoff_pins]} { error "GPU chip pins not all matched ($placed vs [dict size $gpu_signoff_pins])" }
""")
    print(f"Wrote {OUT_TCL} ({len(signal)} pins)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
