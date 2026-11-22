import pya
import os

def_path = os.environ['DEF_PATH']
lef_files = os.environ['LEF_FILES'].split(',')
out_gds = os.environ['OUT_GDS']
extra_gds = [g for g in os.environ.get('EXTRA_GDS', '').split(',') if g]

ly = pya.Layout()
ly.dbu = 0.001

# read GDS libraries FIRST (real geometry; LEF abstracts only fill gaps)
for g in extra_gds:
    print(f"reading GDS {g}")
    ly.read(g)

load_opts = pya.LoadLayoutOptions()
lefdef = load_opts.lefdef_config
lefdef.lef_files = lef_files
try:
    lefdef.macro_resolution_mode = 1
except Exception as e:
    print("macro_resolution_mode not settable:", e)
print(f"reading DEF {def_path}")
ly.read(def_path, load_opts)

top_name = os.environ['TOP_CELL']
top = ly.cell(top_name)
if top is None:
    # fall back: top cell that has no parents
    tops = [c for c in ly.each_cell() if c.is_top()]
    named = [c for c in tops if c.name == top_name]
    top = named[0] if named else (tops[0] if tops else None)
print("top cell:", top.name if top else "NOT FOUND")
print("cells:", ly.cells())

opts_w = pya.SaveLayoutOptions()
opts_w.gds2_max_vertex_count = 200
ly.write(out_gds, opts_w)
print("wrote", out_gds)
