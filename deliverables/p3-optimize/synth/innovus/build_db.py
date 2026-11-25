#!/usr/bin/env python3
"""Sanitize sky130 Liberty files and emit an lc_shell script to build .db files.

LC S-2021.06 rejects three Liberty attributes used by the sky130 libraries:
  related_ground_pin, related_power_pin, related_bias_pin
The attributes are not needed for synthesis/timing, so they are removed from
copies under build/innovus/lib_src.  The PDK and the project macro libraries
are never modified.
"""
import os
import re
import sys

PROJ = os.environ.get("PROJ", "/home/stu3/Desktop/student-mini-v1-cpu-gpu")
PDK = os.path.join(PROJ, "pdk/sky130A/libs.ref/sky130_fd_sc_hd/lib")
MAC = os.path.join(PROJ, "deliverables/p3-optimize/synth")
OUT = os.path.join(PROJ, "build/innovus")
LIB_SRC = os.path.join(OUT, "lib_src")
LIB_DB = os.path.join(OUT, "lib_db")
TCL = os.path.join(OUT, "build_db.tcl")

BAD = ("related_ground_pin", "related_power_pin", "related_bias_pin")
LIB_RE = re.compile(r'library\s*\(\s*"?([^")]+)"?\s*\)')


def sanitize(src: str, dst: str) -> str:
    with open(src, "r", encoding="utf-8", errors="replace") as fh:
        lines = fh.readlines()
    out = []
    removed = 0
    for line in lines:
        if line.lstrip().startswith(BAD):
            removed += 1
            continue
        out.append(line)
    with open(dst, "w", encoding="utf-8", newline="") as fh:
        fh.writelines(out)
    return removed


def library_name(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = LIB_RE.search(line)
            if m:
                return m.group(1)
    raise RuntimeError("no library() declaration in %s" % path)


def main() -> int:
    os.makedirs(LIB_SRC, exist_ok=True)
    os.makedirs(LIB_DB, exist_ok=True)
    libs = [os.path.join(PDK, "sky130_fd_sc_hd__tt_025C_1v80.lib"),
            os.path.join(MAC, "openram/output_vortex_sp_TT_1p8V_25C.lib")]
    libs += sorted(
        os.path.join(MAC, "macros/rom_banks", f)
        for f in os.listdir(os.path.join(MAC, "macros/rom_banks"))
        if f.endswith("_typ.lib"))
    entries = []
    for src in libs:
        base = os.path.basename(src)
        dst = os.path.join(LIB_SRC, base)
        removed = sanitize(src, dst)
        name = library_name(dst)
        db = os.path.join(LIB_DB, name + ".db")
        entries.append((dst, name, db))
        print("sanitize %-52s removed=%3d name=%s" % (base, removed, name))
    with open(TCL, "w", encoding="utf-8", newline="") as fh:
        for src, name, db in entries:
            fh.write("read_lib {%s}\n" % src)
            fh.write("write_lib {%s} -format db -output {%s}\n" % (name, db))
        fh.write("exit\n")
    print("wrote", TCL)
    return 0


if __name__ == "__main__":
    sys.exit(main())
