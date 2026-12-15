#!/usr/bin/env python3
"""Structural LVS audit for CPU signoff_v5_1r1w: compare every logical cell & macro
instance (name + master) between final routed DEF and final post-route Verilog netlist
(physical-only filler/tap/decap/diode/probe cells excluded).

Note: This verifies structural LVS (DEF <-> post-route Verilog instance/master parity),
matching the GPU signoff audit method; it is not a transistor-level Netgen/Calibre LVS.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import os
from pathlib import Path
import re
import sys

SOC_ROOT = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[4])).resolve()
DEF_PATH = (
    Path(sys.argv[1])
    if len(sys.argv) > 1
    else (SOC_ROOT / "deliverables/p3-optimize/synth/pincmp/build_v5_1r1w/cpu_soc_pincmp_v5.def")
)
VERILOG_PATH = (
    Path(sys.argv[2])
    if len(sys.argv) > 2
    else (SOC_ROOT / "deliverables/p3-optimize/synth/pincmp/build_v5_1r1w/cpu_soc_pincmp_v5_final.v")
)

PHYS_RE = re.compile(r"(__fill_|__tapvpwrvgnd_|__decap_|__diode_|__probec_)")
VERILOG_INST_RE = re.compile(
    r"^\s*(sky130_fd_sc_hd__\w+|vortex_(?:sp|dp)_\w+|student_mini_cpu_rom_bank_\w+)\s+(\\?\S+)\s*\(",
    re.M,
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def unesc(name: str) -> str:
    name = name.strip()
    if name.startswith("\\"):
        name = name[1:]
    return name.replace("\\[", "[").replace("\\]", "]").replace("\\/", "/").replace("\\.", ".")


def parse_def_components(path: Path) -> dict[str, str]:
    text = path.read_text(errors="replace")
    m = re.search(r"^COMPONENTS\s+(\d+)\s*;(.*?)^END COMPONENTS", text, re.M | re.S)
    assert m, "COMPONENTS section not found"
    comps: dict[str, str] = {}
    phys_counts: Counter[str] = Counter()
    for line in m.group(2).splitlines():
        mm = re.match(r"^\s*-\s+(\S+)\s+(\S+)\b", line)
        if not mm:
            continue
        inst, master = unesc(mm.group(1)), mm.group(2)
        if PHYS_RE.search(master):
            phys_counts[master] += 1
            continue
        comps[inst] = master
    print(
        f"DEF logical+macro instances: {len(comps):,} "
        f"(excluded physical-only: {sum(phys_counts.values()):,})"
    )
    return comps


def parse_verilog_instances(path: Path) -> dict[str, str]:
    text = path.read_text(errors="replace")
    insts: dict[str, str] = {}
    for mm in VERILOG_INST_RE.finditer(text):
        master, inst = mm.group(1), unesc(mm.group(2))
        if PHYS_RE.search(master):
            continue
        insts[inst] = master
    print(f"Verilog logical+macro instances: {len(insts):,}")
    return insts


def main() -> int:
    print("Structural LVS Audit (DEF <-> post-route Verilog instance/master parity; not transistor-level LVS)")
    print(f"DEF:     {DEF_PATH.name} sha256={sha256_file(DEF_PATH)}")
    print(f"Verilog: {VERILOG_PATH.name} sha256={sha256_file(VERILOG_PATH)}")

    def_map = parse_def_components(DEF_PATH)
    v_map = parse_verilog_instances(VERILOG_PATH)
    only_def = set(def_map) - set(v_map)
    only_v = set(v_map) - set(def_map)
    master_diff = [k for k in (set(def_map) & set(v_map)) if def_map[k] != v_map[k]]

    def macro_summary(mapping: dict[str, str]) -> tuple[int, int, int]:
        sram = sum(1 for m in mapping.values() if m.startswith("vortex_"))
        rom = sum(1 for m in mapping.values() if m.startswith("student_mini_cpu_rom_bank_"))
        return sram, rom, sram + rom

    d_sram, d_rom, d_tot = macro_summary(def_map)
    v_sram, v_rom, v_tot = macro_summary(v_map)
    print(f"only_in_def={len(only_def)} only_in_verilog={len(only_v)} master_mismatch={len(master_diff)}")
    print(f"DEF macros ({d_tot}): sram_1r1w={d_sram}, rom_banks={d_rom}")
    print(f"V   macros ({v_tot}): sram_1r1w={v_sram}, rom_banks={v_rom}")

    ok = len(only_def) == 0 and len(only_v) == 0 and len(master_diff) == 0 and len(def_map) > 0
    print(f"STRUCTURAL_LVS_RESULT: {'PASS' if ok else 'FAIL'} ({len(def_map)}/{len(v_map)} matched)")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
