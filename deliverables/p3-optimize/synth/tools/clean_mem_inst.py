#!/usr/bin/env python3
"""Clean yosys memory-wrapper instances so OpenROAD read_verilog accepts them.
Only removes the #( .INIT(32768'bxxx) ) parameter blocks (huge memory init,
not needed for physical). Keeps \\-escaped identifiers (valid Verilog, needed
for names with brackets/dots from SpinalHDL)."""
import re, sys
from pathlib import Path

NET = Path(sys.argv[1])
t = NET.read_text()

# remove #( .INIT(32768'bxxxx...) ) parameter blocks (multi-line)
t = re.sub(r'#\s*\(\s*\n\s*\.INIT\([0-9]+\'b[xz01]+\)\s*\n\s*\)', '', t)

NET.write_text(t)
print("removed INIT parameter blocks from memory wrapper instances")
