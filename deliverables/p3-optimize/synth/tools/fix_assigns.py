#!/usr/bin/env python3
"""Convert simple continuous assigns (assign X = ~Y; / A & B / etc.) in a yosys
gate netlist to sky130 cell instances (OpenROAD read_verilog rejects expr assigns)."""
import re, sys
from pathlib import Path

NET = Path(sys.argv[1])
text = NET.read_text()
counter = [0]

def unary(m):
    counter[0] += 1
    dst, src = m.group(1), m.group(2)
    return f"  sky130_fd_sc_hd__inv_1 _pp_{counter[0]}_ ( .A({src}), .Y({dst}) );"

def binary(m):
    counter[0] += 1
    dst, a, op, b = m.group(1), m.group(2), m.group(3), m.group(4)
    cell = {'&':'sky130_fd_sc_hd__and2_1','|':'sky130_fd_sc_hd__or2_1','^':'sky130_fd_sc_hd__xor2_1'}[op]
    return f"  {cell} _pp_{counter[0]}_ ( .A({a}), .B({b}), .Y({dst}) );"

text = re.sub(r'^\s*assign\s+(\S+)\s*=\s*~(\S+)\s*;', unary, text, flags=re.M)
text = re.sub(r'^\s*assign\s+(\S+)\s*=\s*(\S+)\s*([&|^])\s*(\S+)\s*;', binary, text, flags=re.M)

# ternary mux: assign X = S ? A : B ;
def ternary(m):
    counter[0] += 1
    dst, s, a, b = m.group(1), m.group(2), m.group(3), m.group(4)
    return f"  sky130_fd_sc_hd__mux2_1 _pp_{counter[0]}_ ( .S({s}), .A({a}), .B({b}), .X({dst}) );"
text = re.sub(r'^\s*assign\s+(\S+)\s*=\s*(\S+)\s*\?\s*(\S+)\s*:\s*(\S+)\s*;', ternary, text, flags=re.M)

NET.write_text(text)
print(f"converted {counter[0]} assigns to cell instances")
