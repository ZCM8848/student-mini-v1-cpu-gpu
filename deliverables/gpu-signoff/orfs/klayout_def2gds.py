#!/usr/bin/env python3
"""KLayout DEF+LEF+GDS full-chip merge for GPU vortex_physical_top."""
import os
import pya

def_path = os.environ["DEF_PATH"]
lef_files = [x for x in os.environ["LEF_FILES"].split(",") if x]
out_gds = os.environ["OUT_GDS"]
extra_gds = [g for g in os.environ.get("EXTRA_GDS", "").split(",") if g]
top_name = os.environ.get("TOP_CELL", "vortex_physical_top")

ly = pya.Layout()
ly.dbu = 0.001

for g in extra_gds:
    print(f"Reading GDS: {g}", flush=True)
    ly.read(g)

load_opts = pya.LoadLayoutOptions()
lefdef = load_opts.lefdef_config
lefdef.lef_files = lef_files
try:
    lefdef.macro_resolution_mode = 1
except Exception as exc:
    print("macro_resolution_mode note:", exc, flush=True)

print(f"Reading DEF: {def_path}", flush=True)
ly.read(def_path, load_opts)

top = ly.cell(top_name)
if top is None:
    tops = [c for c in ly.each_cell() if c.is_top()]
    named = [c for c in tops if c.name == top_name]
    top = named[0] if named else (tops[0] if tops else None)

print(f"Top cell: {top.name if top else 'NOT FOUND'}  Total cells: {ly.cells()}", flush=True)
opts_w = pya.SaveLayoutOptions()
opts_w.gds2_max_vertex_count = 200
ly.write(out_gds, opts_w)
print(f"Wrote GDS: {out_gds} ({os.path.getsize(out_gds):,} bytes)", flush=True)
