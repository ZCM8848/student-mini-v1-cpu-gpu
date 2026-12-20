#!/usr/bin/env python3
"""Extract exact pin locations from baseline 6_final.def.gz and generate
OpenROAD place_pin commands so the pincmp build is PHYSICALLY pin-compatible
(same 321 signal pin coordinates + same die area = same package footprint).

VDD/VSS (power/ground) are handled by PDN (pdn.tcl), not place_pin.
"""
import os
import gzip, re, json, pathlib

SOC_ROOT = pathlib.Path(os.environ.get('SOC_ROOT', pathlib.Path(__file__).resolve().parents[4])).resolve()
BASE_DEF = SOC_ROOT / 'source/student-mini-v1-cpu-gpu/physical/cpu/top/6_final.def.gz'
OUT_TCL  = SOC_ROOT / 'deliverables/p3-optimize/synth/pincmp/pin_placement.tcl'
OUT_JSON = SOC_ROOT / 'deliverables/p3-optimize/synth/pincmp/pin_locations.json'

text = gzip.open(BASE_DEF, 'rt').read()

# parse DIEAREA + COREAREA
die_m = re.search(r'^DIEAREA\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*;', text, re.M)
die = [int(x) for x in die_m.groups()] if die_m else None
core_m = re.search(r'^COREAREA\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*;', text, re.M)
core = [int(x) for x in core_m.groups()] if core_m else None

# parse PINS section
pins_section = re.search(r'^PINS\s+(\d+)\s*;(.*?)^END PINS', text, re.M | re.S)
assert pins_section, 'no PINS section'
total = int(pins_section.group(1))
body = pins_section.group(2)

# each pin block: "- name + NET ... + DIRECTION ... + USE ... [+ SPECIAL] ...
#   + PORT  + LAYER layer (x1 y1)(x2 y2)  + PLACED (px py) orient ;"
pins = []
for m in re.finditer(
    r'^\s*-\s+(\S+)\s+\+\s+NET\s+\S+(?:\s+\+\s+SPECIAL)?\s+\+\s+DIRECTION\s+(\w+)\s+\+\s+USE\s+(\w+)(.*?);\s*$',
    body, re.M | re.S):
    name, direction, use, rest = m.group(1), m.group(2), m.group(3), m.group(4)
    lm = re.search(r'\+\s+LAYER\s+(\w+)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)', rest)
    pm = re.search(r'\+\s+PLACED\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)', rest)
    if not lm or not pm:
        pins.append(dict(name=name, direction=direction, use=use, layer=None, x=None, y=None))
        continue
    layer = lm.group(1)
    x1,y1,x2,y2 = [int(v) for v in lm.groups()[1:]]
    px, py = int(pm.group(1)), int(pm.group(2))
    cx = px/1000.0  # DBU -> um (PLACED = absolute pin origin)
    cy = py/1000.0
    pins.append(dict(name=name, direction=direction, use=use, layer=layer,
                     x=round(cx,3), y=round(cy,3), w=round((x2-x1)/1000.0,3), h=round((y2-y1)/1000.0,3)))

signal = [p for p in pins if p['use']=='SIGNAL' and p['x'] is not None]
power  = [p for p in pins if p['use'] in ('POWER','GROUND')]

print(f'DIEAREA (um): {[d/1000.0 for d in die]}  = {die[2]/1000.0} x {die[3]/1000.0}')
print(f'PINS total={total}  parsed={len(pins)}  signal={len(signal)}  power={len(power)}')
if signal:
    print(f'sample: {signal[0]}')
    print(f'sample: {signal[-1]}')

# write JSON
OUT_JSON.write_text(json.dumps(dict(die_um=[d/1000.0 for d in die], core_um=([c/1000.0 for c in core] if core else None),
    signal_pins=signal, power_pins=[{k:v for k,v in p.items() if k!='w'} for p in power]), indent=2))

# write OpenROAD place_pin Tcl
with OUT_TCL.open('w') as f:
    f.write(f'# Pin placement: baseline coordinates snapped to manufacturing grid (5 DBU = 0.005 um).\n')
    f.write(f'# {len(signal)} signal pins. Pin size omitted (OpenROAD default on-grid shape).\n')
    f.write(f'# VDD/VSS handled by pdn.tcl. Max snap delta < 0.003 um (physically negligible).\n\n')
    for p in signal:
        # snap location to 0.005 um grid (5 DBU) to avoid DRT-0416 off-grid pin shape
        sx = round(p['x'] / 0.005) * 0.005
        sy = round(p['y'] / 0.005) * 0.005
        f.write(f'place_pin -pin_name {p["name"]} -layer {p["layer"]} -location {{{sx} {sy}}}\n')
    f.write(f'\nputs "PIN_PLACEMENT_DONE: {len(signal)} pins at baseline coordinates (grid-snapped)"\n')

print(f'\nwrote {OUT_TCL} ({len(signal)} place_pin commands)')
print(f'wrote {OUT_JSON}')
