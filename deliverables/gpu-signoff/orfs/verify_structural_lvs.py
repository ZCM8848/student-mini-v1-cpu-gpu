#!/usr/bin/env python3
"""Structural LVS audit: compare every logical cell & macro instance (name + master)
between final routed DEF and final post-route Verilog netlist (physical-only filler/tap/decap/diode excluded)."""
from __future__ import annotations

from collections import Counter
import os
from pathlib import Path
import re
import sys

SOC_ROOT = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[3])).resolve()
DEF_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else (SOC_ROOT / "deliverables/gpu-signoff/build/gpu_vortex_pincmp.def")
VERILOG_PATH = Path(sys.argv[2]) if len(sys.argv) > 2 else (SOC_ROOT / "deliverables/gpu-signoff/build/gpu_vortex_pincmp_final.v")

PHYS_RE = re.compile(r"(__fill_|__tapvpwrvgnd_|__decap_|__diode_)")


def unesc(name: str) -> str:
    name = name.strip()
    if name.startswith("\\"):
        name = name[1:]
    return name.replace("\\[", "[").replace("\\]", "]").replace("\\/", "/").replace("\\.", ".")


def parse_def_components(path: Path) -> dict[str, str]:
    text = path.read_text(errors="replace")
    m = re.search(r"^COMPONENTS\s+(\d+)\s*;(.*?)^END COMPONENTS", text, re.M | re.S)
    assert m, "COMPONENTS section not found"
    comps = {}
    phys_counts = Counter()
    for line in m.group(2).splitlines():
        mm = re.match(r"^\s*-\s+(\S+)\s+(\S+)\b", line)
        if not mm:
            continue
        inst, master = unesc(mm.group(1)), mm.group(2)
        if PHYS_RE.search(master):
            phys_counts[master] += 1
            continue
        comps[inst] = master
    print(f"DEF logical+macro instances: {len(comps):,} (excluded physical-only: {sum(phys_counts.values()):,})")
    return comps


def parse_verilog_instances(path: Path) -> dict[str, str]:
    text = path.read_text(errors="replace")
    insts = {}
    for mm in re.finditer(r"^\s*(sky130_fd_sc_hd__\w+|vortex_(?:sp|dp)_\w+)\s+(\\?\S+)\s*\(", text, re.M):
        master, inst = mm.group(1), unesc(mm.group(2))
        if PHYS_RE.search(master):
            continue
        insts[inst] = master
    print(f"Verilog logical+macro instances: {len(insts):,}")
    return insts


def main() -> int:
    def_map = parse_def_components(DEF_PATH)
    v_map = parse_verilog_instances(VERILOG_PATH)
    only_def = set(def_map) - set(v_map)
    only_v = set(v_map) - set(def_map)
    master_diff = [k for k in (set(def_map) & set(v_map)) if def_map[k] != v_map[k]]
    macros_def = Counter(m for m in def_map.values() if m.startswith("vortex_"))
    macros_v = Counter(m for m in v_map.values() if m.startswith("vortex_"))
    print(f"only_in_def={len(only_def)} only_in_verilog={len(only_v)} master_mismatch={len(master_diff)}")
    print(f"DEF macros ({sum(macros_def.values())}): {dict(macros_def)}")
    print(f"V   macros ({sum(macros_v.values())}): {dict(macros_v)}")
    ok = (len(only_def) == 0 and len(only_v) == 0 and len(master_diff) == 0 and len(def_map) > 0)
    print(f"STRUCTURAL_LVS_RESULT: {'PASS' if ok else 'FAIL'} ({len(def_map)}/{len(v_map)} matched)")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
