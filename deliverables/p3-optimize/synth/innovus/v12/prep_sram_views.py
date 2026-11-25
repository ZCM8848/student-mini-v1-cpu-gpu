#!/usr/bin/env python3
"""Build Innovus-consistent SRAM LEF/Liberty copies for output_vortex_sp.

LEF has 33 data bits (din0[32]/dout0[32]) plus spare_wen0; Liberty models
din0[31:0]/dout0[31:0] and no spare_wen0.  The netlist uses 32 data bits and
does connect spare_wen0 (to a tie net), so:
  - remove the two unused 33rd-bit pin blocks from the LEF copy;
  - keep spare_wen0 in the LEF and add the matching input pin to the Liberty.
"""
import os
import re
import sys

HERE = os.path.dirname(__file__)
MAC = os.path.normpath(os.path.join(HERE, "..", ".."))
SRC_LEF = os.path.join(MAC, "openram", "output_vortex_sp.lef")
SRC_LIB = os.path.join(MAC, "openram", "output_vortex_sp_TT_1p8V_25C.lib")
DST_LEF = os.path.join(HERE, "tech", "output_vortex_sp_innovus.lef")
DST_LIB = os.path.join(HERE, "tech", "output_vortex_sp_innovus.lib")


def main() -> int:
    os.makedirs(os.path.dirname(DST_LEF), exist_ok=True)
    # --- LEF: drop the unused 33rd data-bit pins ---
    with open(SRC_LEF, "r", encoding="utf-8", errors="replace") as fh:
        lef = fh.read()
    for name in ("din0[32]", "dout0[32]"):
        pat = re.compile(
            r"(?ms)^[ \t]*PIN[ \t]+" + re.escape(name) + r"[^\n]*\n" +
            r".*?^[ \t]*END[ \t]+" + re.escape(name) + r"[^\n]*\n")
        lef, n = pat.subn("", lef)
        print("LEF %-10s removed=%d" % (name, n))
    with open(DST_LEF, "w", encoding="utf-8", newline="") as fh:
        fh.write(lef)

    # --- Liberty: add spare_wen0 as an unclocked input pin ---
    with open(SRC_LIB, "r", encoding="utf-8", errors="replace") as fh:
        lib = fh.read()
    if "pin (spare_wen0)" in lib:
        print("Liberty already has spare_wen0")
    else:
        needle = "    }\n}\n"
        pos = lib.rfind(needle)
        if pos < 0:
            print("ERROR: cannot find cell/library closing braces", file=sys.stderr)
            return 1
        insert = ("        pin (spare_wen0) {\n"
                  "            direction : input ;\n"
                  "        }\n"
                  "    }\n}\n")
        lib = lib[:pos] + insert
        print("Liberty inserted spare_wen0 input pin")
    with open(DST_LIB, "w", encoding="utf-8", newline="") as fh:
        fh.write(lib)
    print("wrote", DST_LEF)
    print("wrote", DST_LIB)
    return 0


if __name__ == "__main__":
    sys.exit(main())
