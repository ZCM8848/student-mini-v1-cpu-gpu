#!/usr/bin/env python3
"""Prepare a synthesis copy of the LiteX SoC RTL.

The generated SoC contains one simulation-only initial block:

    initial begin
        $readmemh("sim_mem.init", mem);
    end

DC does not accept $readmemh in synthesizable RTL, so this script removes
initial blocks that contain $readmemh and leaves everything else byte-for-byte
identical.  The original file is never modified.
"""
import os
import re
import sys

PROJ = os.environ.get("PROJ", "/home/stu3/Desktop/student-mini-v1-cpu-gpu")
SRC = os.path.join(PROJ, "deliverables/p3-optimize/synth/orfs_designs/sky130hd/cpu_soc/src")
OUT = os.path.join(PROJ, "build/innovus/rtl")

def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    for name in ("soc_macro.v", "VexRiscv_macro.v", "p3_dot4.v",
                 "vortex_sp_wrapper.v", "bb_macros.v"):
        with open(os.path.join(SRC, name), "r", encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()
        out = []
        removed = 0
        in_init = False
        for idx, line in enumerate(lines):
            if not in_init and re.match(r"\s*initial\b", line):
                # Only remove blocks that reference $readmem; keep other initial
                # blocks (there are none in this design, but be conservative).
                probe = "".join(lines[idx:idx + 12])
                if "$readmem" in probe:
                    in_init = True
                    removed += 1
                    out.append("// [synth] simulation-only initial/$readmem block removed\n")
                    continue
            if in_init:
                if re.match(r"\s*end\b", line):
                    in_init = False
                continue
            out.append(line)
        text = "".join(out)
        if name == "soc_macro.v":
            # data_mem_quad* drive the 10-bit macro address with a 9-bit wire.
            # Zero-extend explicitly so DC sees consistent port widths.
            text = text.replace(
                "(build_soc_coursesimsoc_data_port_adr)",
                "({1'b0, build_soc_coursesimsoc_data_port_adr})")
        dst = os.path.join(OUT, name)
        with open(dst, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        print("%-24s -> %s (%d initial block(s) removed)" % (name, dst, removed))
    return 0

if __name__ == "__main__":
    sys.exit(main())
