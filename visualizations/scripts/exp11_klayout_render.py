"""KLayout headless renderer for final CPU v5 (cpu_soc_pincmp_v5.def + SKY130 std-cell GDS & LEFs)
with curated dark-silicon layer colors (suppressing blinding white instance boxes/labels).
"""
import os
from pathlib import Path
import pya

soc_root = Path(os.environ["SOC_ROOT"]).resolve()
deliv = soc_root / "deliverables/p3-optimize/synth"
orfs_plat = Path(os.environ.get("ORFS_PLAT_DIR", "/home/soclab/src/orfs-clean-aabf2a/flow/platforms/sky130hd"))
pdk_gds_path = Path(os.environ.get("SKY130_STD_GDS", "/home/soclab/pdk/sky130A/libs.ref/sky130_fd_sc_hd/gds/sky130_fd_sc_hd.gds"))
sram_lef = soc_root / "deliverables/gpu-signoff/openram/vortex_sp_32x1024_w4/vortex_sp_32x1024_w4.lef"

def_path = deliv / "pincmp/build_v5_1r1w/cpu_soc_pincmp_v5.def"
lefs = [
    str(orfs_plat / "lef/sky130_fd_sc_hd.tlef"),
    str(orfs_plat / "lef/sky130_fd_sc_hd_merged.lef"),
    str(sram_lef if sram_lef.exists() else deliv / "macros/sram_sky130.lef"),
] + [str(deliv / f"macros/rom_banks/student_mini_cpu_rom_bank_{i:02d}.lef") for i in range(25)]

ly = pya.Layout()
ly.dbu = 0.001

if pdk_gds_path.exists():
    ly.read(str(pdk_gds_path))

opts = pya.LoadLayoutOptions()
opts.lefdef_config.lef_files = lefs
try:
    opts.lefdef_config.macro_resolution_mode = 1
except Exception:
    pass
ly.read(str(def_path), opts)

top_name = "cpu_student_mini_physical_top_asic"
top = ly.cell(top_name)
if top is None:
    tops = [c for c in ly.each_cell() if c.is_top()]
    top = tops[0]

view = pya.LayoutView()
view.show_layout(ly, False)
view.active_cellview().cell = top
view.add_missing_layers()
view.set_config("background-color", "#0b1018")
view.set_config("grid-visible", "false")
view.set_config("text-visible", "false")
view.set_config("inst-color", "#141f30")
view.set_config("min-inst-label-size", "99999")
view.set_config("drawing-workers", "8")
view.max_hier()

# Curated dark-silicon routing palette (non-additive transparent=False avoids white overexposure)
LAYER_PALETTE = {
    "met1": (0x1D4ED8, 0x3B82F6, 5, 1, False),
    "met2": (0x7C3AED, 0xA78BFA, 5, 1, False),
    "met3": (0x0891B2, 0x22D3EE, 5, 1, False),
    "met4": (0xD97706, 0xF59E0B, 5, 1, False),
    "met5": (0xE11D48, 0xFB7185, 9, 1, False),
    "obs": (0x121C2D, 0x475569, 2, 1, False),
}

styled = []
for lp in view.each_layer():
    lname = (lp.source_name or "").lower()
    sl = lp.source_layer
    dt = lp.source_datatype
    key = None
    if any(k in lname for k in ("label", "txt", "text", "pin", "net", "prb", "outline", "nwell", "pwell", "psdm", "nsdm", "areaid", "tap", "npc", "via", "mcon", "diff", "poly", "li1")):
        key = None
    elif "obs" in lname:
        key = "obs"
    elif (sl == 68 and dt == 20) or "met1" in lname:
        key = "met1"
    elif (sl == 69 and dt == 20) or "met2" in lname:
        key = "met2"
    elif (sl == 70 and dt == 20) or "met3" in lname:
        key = "met3"
    elif (sl == 71 and dt == 20) or "met4" in lname:
        key = "met4"
    elif (sl == 72 and dt == 20) or "met5" in lname:
        key = "met5"

    if key is None:
        lp.visible = False
    else:
        fill_c, frame_c, dither_p, width_p, transp = LAYER_PALETTE[key]
        lp.visible = True
        lp.fill_color = fill_c
        lp.frame_color = frame_c
        lp.dither_pattern = dither_p
        lp.width = width_p
        lp.transparent = transp
        styled.append(f"{lname or f'{sl}/{dt}'}->{key}")

view.update_content()

out_full = Path(os.environ["OUT_FULL_PNG"])
out_zoom = Path(os.environ["OUT_ZOOM_PNG"])
out_full.parent.mkdir(parents=True, exist_ok=True)

# Full-die 5200 x 4600 um view: hide dense met1 std-cell rails so met2-met5 routing corridors pop over dark silicon
met1_layers = []
for lp in view.each_layer():
    lname = (lp.source_name or "").lower()
    if ((lp.source_layer == 68 and lp.source_datatype == 20) or "met1" in lname) and "obs" not in lname:
        met1_layers.append(lp)
        lp.visible = False
view.update_content()
view.zoom_box(pya.DBox(-60.0, -60.0, 5260.0, 4660.0))
view.save_image(str(out_full), 1560, 1380)

# Restore met1 for 140 x 140 um core close-up (shows crisp std-cell rails + met1-met5 tracks)
for lp in met1_layers:
    lp.visible = True
view.update_content()

# Core compute corridor 140 x 140 um close-up around dot4_inst cluster center
cx = float(os.environ.get("DOT4_CX_UM", "3164.8"))
cy = float(os.environ.get("DOT4_CY_UM", "1398.4"))
half = 70.0
view.zoom_box(pya.DBox(cx - half, cy - half, cx + half, cy + half))
view.save_image(str(out_zoom), 1200, 1200)

print(f"KLAYOUT_RENDER_OK top={top.name} styled={len(styled)} cx={cx:.1f} cy={cy:.1f}")
