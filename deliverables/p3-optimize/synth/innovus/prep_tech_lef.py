#!/usr/bin/env python3
"""Create an Innovus-compatible copy of the sky130 tech LEF.

The open_pdks tech LEF defines nwell/pwell immediately before the li1 routing
layer.  Innovus 21.10's LEF parser requires a cut layer after pwell and aborts
with IMPLF-121.  The layer is not used by any cell, so a zero-shape cut layer
is inserted after pwell in a build copy.  The PDK original is not modified.
"""
import os
import sys

PROJ = os.environ.get("PROJ", "/home/stu3/Desktop/student-mini-v1-cpu-gpu")
SRC = os.path.join(PROJ, "pdk/sky130A/libs.ref/sky130_fd_sc_hd/techlef/sky130_fd_sc_hd__nom.tlef")
DST = os.path.join(PROJ, "build/innovus/tech/sky130_fd_sc_hd__nom_innovus.tlef")

INSERT = """END pwell

LAYER pwell_cut
  TYPE CUT ;
  WIDTH 0.17 ;
  SPACING 0.19 ;
END pwell_cut
"""


def main() -> int:
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    with open(SRC, "r", encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    if "LAYER pwell_cut" in text:
        print("already patched:", DST)
        return 0
    if "END pwell" not in text:
        print("ERROR: END pwell not found", file=sys.stderr)
        return 1
    text = text.replace("END pwell", INSERT, 1)
    with open(DST, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    print("wrote", DST)
    return 0


if __name__ == "__main__":
    sys.exit(main())
