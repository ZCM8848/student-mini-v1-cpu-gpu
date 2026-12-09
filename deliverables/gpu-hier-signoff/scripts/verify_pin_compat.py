#!/usr/bin/env python3
"""Verify drop-in die-size & exact pin-compatibility of routed GPU DEF against baseline GPU DEF."""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path
import re

BASELINE = Path("/mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/physical/gpu/top/6_final.def.gz")


def parse_def(path: Path) -> tuple[tuple[int, int, int, int], dict, set[str]]:
    text = gzip.open(path, "rt").read() if str(path).endswith(".gz") else path.read_text()
    dm = re.search(r"^DIEAREA\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*;", text, re.M)
    assert dm, f"DIEAREA missing in {path}"
    die = tuple(map(int, dm.groups()))
    pm = re.search(r"^PINS\s+(\d+)\s*;(.*?)^END PINS", text, re.M | re.S)
    assert pm, f"PINS missing in {path}"
    sig, pwr = {}, set()
    for mm in re.finditer(
        r"^\s*-\s+(\S+)\s+\+\s+NET\s+\S+(?:\s+\+\s+SPECIAL)?\s+\+\s+DIRECTION\s+(\w+)\s+\+\s+USE\s+(\w+)(.*?);\s*$",
        pm.group(2), re.M | re.S,
    ):
        name, direction, use, rest = mm.groups()
        if use in ("POWER", "GROUND"):
            pwr.add(name)
            continue
        lm = re.search(r"\+\s+LAYER\s+(\w+)", rest)
        loc_m = re.search(r"\+\s+(?:PLACED|FIXED|COVER)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)", rest)
        if lm and loc_m and use == "SIGNAL":
            sig[name] = dict(
                layer=lm.group(1),
                x=int(loc_m.group(1)) / 1000.0,
                y=int(loc_m.group(2)) / 1000.0,
                direction=direction,
            )
    return die, sig, pwr


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--tol-um", type=float, default=0.0)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    base_die, base_sig, base_pwr = parse_def(BASELINE)
    tgt_die, tgt_sig, tgt_pwr = parse_def(args.target)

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
        if dx > args.tol_um or dy > args.tol_um or b["layer"] != p["layer"] or b["direction"] != p["direction"]:
            mismatches.append(dict(name=name, base=b, target=p, dx=dx, dy=dy))

    die_ok = base_die == tgt_die
    pwr_ok = base_pwr.issubset(tgt_pwr)
    ok = die_ok and not missing and not extra and not mismatches and pwr_ok
    report = {
        "status": "PHYSICALLY_PIN_COMPATIBLE_PASS" if ok else "MISMATCH_FAIL",
        "baseline_def": str(BASELINE),
        "target_def": str(args.target.resolve()),
        "die_match": die_ok,
        "baseline_die_dbu": list(base_die),
        "target_die_dbu": list(tgt_die),
        "baseline_signal_pins": len(base_sig),
        "target_signal_pins": len(tgt_sig),
        "missing": len(missing),
        "extra": len(extra),
        "mismatches": len(mismatches),
        "max_delta_um": round(max_delta, 4),
        "tolerance_um": args.tol_um,
        "power_ok": pwr_ok,
        "target_power_pins": sorted(tgt_pwr),
        "mismatch_examples": mismatches[:5],
    }
    if args.out:
        args.out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
