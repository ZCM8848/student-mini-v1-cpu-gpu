#!/usr/bin/env python3
"""Remove sky130 fill cells from a routed DEF before importing it into Innovus.

The OpenROAD 6_final.def contains ~2.0M fill components.  They are physical
only and are not in the 57k-cell functional netlist, so Innovus defIn can be
much faster (and avoids extra-component warnings) without them.  Tap cells are
kept.  The DEF component count header is recomputed.
"""
import os
import sys

PROJ = os.environ.get("PROJ", "/home/stu3/Desktop/student-mini-v1-cpu-gpu")
BASE = os.path.join(PROJ, "build/innovus/baseline")
SRC = os.path.join(BASE, "6_final.def")
DST = os.path.join(BASE, "6_final_nofill.def")


def is_fill(line: str) -> bool:
    parts = line.lstrip().split()
    return len(parts) >= 3 and parts[0] == "-" and parts[2].startswith("sky130_fd_sc_hd__fill_")


def main() -> int:
    if not os.path.exists(SRC):
        print("missing", SRC, file=sys.stderr)
        return 1
    # Pass 1: count components that will remain.
    total = kept = 0
    in_comp = False
    with open(SRC, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith("COMPONENTS "):
                in_comp = True
                continue
            if in_comp and line.startswith("END COMPONENTS"):
                break
            if in_comp and line.lstrip().startswith("- "):
                total += 1
                if not is_fill(line):
                    kept += 1
    print("components: total=%d kept=%d dropped=%d" % (total, kept, total - kept))

    # Pass 2: write with the corrected header, skipping fill components and
    # their continuation lines.
    in_comp = False
    skip = False
    with open(SRC, "r", encoding="utf-8", errors="replace") as fin, \
         open(DST, "w", encoding="utf-8", newline="") as fout:
        for line in fin:
            if not in_comp and line.startswith("COMPONENTS "):
                in_comp = True
                fout.write("COMPONENTS %d ;\n" % kept)
                continue
            if in_comp:
                if line.startswith("END COMPONENTS"):
                    in_comp = False
                    skip = False
                    fout.write(line)
                    continue
                if line.lstrip().startswith("- "):
                    skip = is_fill(line)
                    if not skip:
                        fout.write(line)
                    continue
                if skip:
                    continue
            fout.write(line)
    print("wrote", DST, os.path.getsize(DST), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
