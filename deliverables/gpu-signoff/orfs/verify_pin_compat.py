#!/usr/bin/env python3
"""Verify physical pin-compatibility of freshly re-signed-off GPU DEF against baseline GPU top DEF.
Every one of the 2,366 signal pins must match (name + layer + PLACED coordinate within 1 um).
"""
from __future__ import annotations

import gzip
import os
from pathlib import Path
import re
import sys

SOC_ROOT = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[3])).resolve()
BASELINE = SOC_ROOT / "source/student-mini-v1-cpu-gpu/physical/gpu/top/6_final.def.gz"
TARGET = Path(sys.argv[1]) if len(sys.argv) > 1 else (SOC_ROOT / "deliverables/gpu-signoff/build/gpu_vortex_pincmp.def")
TOL_UM = 1.0


def parse_pins(path: Path) -> tuple[dict, set[str]]:
    text = gzip.open(path, "rt").read() if str(path).endswith(".gz") else path.read_text()
    m = re.search(r"^PINS\s+(\d+)\s*;(.*?)^END PINS", text, re.M | re.S)
    if not m:
        return {}, set()
    body = m.group(2)
    sig, pwr = {}, set()
    for mm in re.finditer(
        r"^\s*-\s+(\S+)\s+\+\s+NET\s+\S+(?:\s+\+\s+SPECIAL)?\s+\+\s+DIRECTION\s+(\w+)\s+\+\s+USE\s+(\w+)(.*?);\s*$",
        body, re.M | re.S,
    ):
        name, direction, use, rest = mm.group(1), mm.group(2), mm.group(3), mm.group(4)
        if use in ("POWER", "GROUND"):
            pwr.add(name)
            continue
        lm = re.search(r"\+\s+LAYER\s+(\w+)", rest)
        pm = re.search(r"\+\s+(?:PLACED|FIXED|COVER)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)", rest)
        if lm and pm and use == "SIGNAL":
            sig[name] = dict(layer=lm.group(1), x=int(pm.group(1)) / 1000.0, y=int(pm.group(2)) / 1000.0, direction=direction)
    return sig, pwr


def main() -> int:
    base_sig, base_pwr = parse_pins(BASELINE)
    tgt_sig, tgt_pwr = parse_pins(TARGET)
    print(f"baseline signal pins: {len(base_sig)}  power pins: {sorted(base_pwr)}")
    print(f"target   signal pins: {len(tgt_sig)}  power pins: {sorted(tgt_pwr)}")

    missing = [n for n in base_sig if n not in tgt_sig]
    extra = [n for n in tgt_sig if n not in base_sig]
    mismatches = []
    max_delta = 0.0
    for name, b in base_sig.items():
        if name not in tgt_sig:
            continue
        p = tgt_sig[name]
        dx = abs(b["x"] - p["x"])
        dy = abs(b["y"] - p["y"])
        max_delta = max(max_delta, dx, dy)
        if dx > TOL_UM or dy > TOL_UM or b["layer"] != p["layer"]:
            mismatches.append((name, b, p, dx, dy))

    pwr_ok = base_pwr.issubset(tgt_pwr)
    print(f"\n=== GPU PIN-COMPATIBILITY REPORT (tol={TOL_UM} um) ===")
    print(f"missing: {len(missing)}  extra: {len(extra)}  mismatches: {len(mismatches)}  max_delta_um: {max_delta:.4f}  power_ok: {pwr_ok}")
    for name, b, p, dx, dy in mismatches[:5]:
        print(f"  MISMATCH {name}: base({b['layer']},{b['x']},{b['y']}) vs tgt({p['layer']},{p['x']},{p['y']}) dx={dx:.3f} dy={dy:.3f}")
    ok = (not missing and not extra and not mismatches and pwr_ok)
    print(f"RESULT: {'PHYSICALLY PIN-COMPATIBLE PASS' if ok else 'MISMATCH FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
