#!/usr/bin/env python3
"""Verify physical pin-compatibility: compare pincmp output DEF pin locations
against baseline 6_final.def.gz. Every signal pin must match (name + layer +
PLACED coordinate within 1 µm tolerance).
"""
import os
import gzip, re, json, sys, pathlib

SOC_ROOT = pathlib.Path(os.environ.get('SOC_ROOT', pathlib.Path(__file__).resolve().parents[4])).resolve()
BASELINE = SOC_ROOT / 'source/student-mini-v1-cpu-gpu/physical/cpu/top/6_final.def.gz'
PINCMP   = SOC_ROOT / 'deliverables/p3-optimize/synth/pincmp/build/cpu_soc_pincmp.def'
TOL_UM   = 1.0  # tolerance in µm (pin snapping may shift slightly)

def parse_pins(path):
    if str(path).endswith('.gz'):
        text = gzip.open(path, 'rt').read()
    else:
        text = path.read_text()
    m = re.search(r'^PINS\s+(\d+)\s*;(.*?)^END PINS', text, re.M | re.S)
    if not m: return {}
    body = m.group(2)
    pins = {}
    for mm in re.finditer(
        r'^\s*-\s+(\S+)\s+\+\s+NET\s+\S+(?:\s+\+\s+SPECIAL)?\s+\+\s+DIRECTION\s+(\w+)\s+\+\s+USE\s+(\w+)(.*?);\s*$',
        body, re.M | re.S):
        name, direction, use, rest = mm.group(1), mm.group(2), mm.group(3), mm.group(4)
        lm = re.search(r'\+\s+LAYER\s+(\w+)', rest)
        pm = re.search(r'\+\s+(?:PLACED|FIXED|COVER)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)', rest)
        if lm and pm and use == 'SIGNAL':
            pins[name] = dict(layer=lm.group(1),
                              x=int(pm.group(1))/1000.0, y=int(pm.group(2))/1000.0,
                              direction=direction)
    return pins

base = parse_pins(BASELINE)
print(f'baseline signal pins: {len(base)}')

if not PINCMP.exists():
    print(f'ERROR: pincmp DEF not found at {PINCMP}')
    sys.exit(1)

pincmp = parse_pins(PINCMP)
print(f'pincmp   signal pins: {len(pincmp)}')

# compare
missing = [n for n in base if n not in pincmp]
extra   = [n for n in pincmp if n not in base]
mismatches = []
for name in base:
    if name not in pincmp: continue
    b, p = base[name], pincmp[name]
    dx = abs(b['x'] - p['x'])
    dy = abs(b['y'] - p['y'])
    if dx > TOL_UM or dy > TOL_UM or b['layer'] != p['layer']:
        mismatches.append((name, b, p, dx, dy))

print(f'\n=== PIN-COMPATIBILITY REPORT (tol={TOL_UM} µm) ===')
print(f'missing in pincmp: {len(missing)}')
print(f'extra in pincmp:   {len(extra)}')
print(f'coordinate/layer mismatches: {len(mismatches)}')
if missing: print(f'  MISSING: {missing[:5]}...')
if extra:   print(f'  EXTRA:   {extra[:5]}...')
if mismatches:
    print(f'  MISMATCHES (first 5):')
    for name,b,p,dx,dy in mismatches[:5]:
        print(f'    {name}: base({b["layer"]},{b["x"]},{b["y"]}) pincmp({p["layer"]},{p["x"]},{p["y"]}) dx={dx:.3f} dy={dy:.3f}')

ok = (len(missing)==0 and len(extra)==0 and len(mismatches)==0)
print(f'\nRESULT: {"PHYSICALLY PIN-COMPATIBLE ✓" if ok else "MISMATCH ✗"}')
sys.exit(0 if ok else 1)
