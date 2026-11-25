#!/usr/bin/env python3
"""Extract the clock/I-O part of the V12 SDC (before false_path/multicycle)."""
import os
import sys

HERE = os.path.dirname(__file__)
SRC = os.path.join(HERE, "input", "6_final_v12.sdc")
DST = os.path.join(HERE, "input", "6_final_base.sdc")


def main() -> int:
    with open(SRC, "r", encoding="utf-8", errors="replace") as fh:
        lines = fh.read().replace("\r\n", "\n").replace("\r", "\n").splitlines()
    out = []
    for line in lines:
        s = line.strip()
        if s.startswith("set_false_path") or s.startswith("set_multicycle_path"):
            break
        out.append(line)
    with open(DST, "w", encoding="utf-8", newline="") as fh:
        fh.write("\n".join(out) + "\n")
    print("wrote %s (%d lines)" % (DST, len(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
