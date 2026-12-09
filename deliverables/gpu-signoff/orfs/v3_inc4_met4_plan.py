#!/usr/bin/env python3
"""Generate surgical Stage-1 met4-elimination + net4680 ECO plan TSV from 5_8_inc4_q6.odb.
BATCH=1: clknet_leaf_21_clk_i clone + 2 upsizes + 8 medium met4 shields + net4680 shield (12 nets).
BATCH=2: 9 long met4 nets (driver upsize buf_4->buf_16 + midpoint buf_16 + input-side diode_2 strictly outside hot_strip).
TSV opcodes:
  CLONE_CLK  src_inst  new_name  new_net  cx  cy  cori  move_pins_csv
  UPSIZE     inst_name master_name
  SHIELD_M4  net_name  bname     dname    bx  by  bori  dx  dy  dori  move_pins_csv
"""
import os, time
from collections import defaultdict
import odb

IN_ODB  = os.environ["IN_ODB"]
OUT_TSV = os.environ["OUT_TSV"]
BATCH   = os.environ["BATCH"]

t0 = time.time()
db = odb.dbDatabase.create()
odb.read_db(db, IN_ODB)
block = db.getChip().getBlock()
dbu = block.getDbUnitsPerMicron()

# Forbid placing ANY new cell inside hot_strip [1200..2700, 900..1160] or within 10um of any macro
HX0, HX1, HY0, HY1 = int(1200 * dbu), int(2700 * dbu), int(900 * dbu), int(1160 * dbu)
HALO_BLK = int(10 * dbu)

rows_by_y = defaultdict(list)
for row in block.getRows():
    bb = row.getBBox()
    rows_by_y[bb.yMin()].append((bb.xMin(), bb.xMax(), row.getOrient(), row.getSpacing() or 460))
for ry in rows_by_y:
    rows_by_y[ry].sort()
row_ys = sorted(rows_by_y.keys())
y_base = row_ys[0]; row_h = 2720

def merge_iv(iv):
    if not iv: return []
    iv.sort(); res = [list(iv[0])]
    for a, b in iv[1:]:
        if a <= res[-1][1]:
            if b > res[-1][1]: res[-1][1] = b
        else:
            res.append([a, b])
    return res

occ = defaultdict(list)
for inst in block.getInsts():
    bb = inst.getBBox()
    pad = HALO_BLK if inst.getMaster().getType() == "BLOCK" else 0
    x0, y0, x1, y1 = bb.xMin() - pad, bb.yMin() - pad, bb.xMax() + pad, bb.yMax() + pad
    i0 = max(0, (y0 - y_base) // row_h); i1 = min(len(row_ys) - 1, (y1 - 1 - y_base) // row_h)
    for idx in range(i0, i1 + 1):
        occ[row_ys[idx]].append((x0, x1))
for blkg in block.getBlockages():
    bb = blkg.getBBox()
    i0 = max(0, (bb.yMin() - y_base) // row_h); i1 = min(len(row_ys) - 1, (bb.yMax() - 1 - y_base) // row_h)
    for idx in range(i0, i1 + 1):
        occ[row_ys[idx]].append((bb.xMin(), bb.xMax()))
occ_merged = {ry: merge_iv(iv) for ry, iv in occ.items()}
new_occ = defaultdict(list)

w_dio  = db.findMaster("sky130_fd_sc_hd__diode_2").getWidth()
w_b16  = db.findMaster("sky130_fd_sc_hd__buf_16").getWidth()
w_cb16 = db.findMaster("sky130_fd_sc_hd__clkbuf_16").getWidth()

def overlaps(iv_list, a, b):
    lo, hi = 0, len(iv_list)
    while lo < hi:
        mid = (lo + hi) // 2
        if iv_list[mid][1] <= a: lo = mid + 1
        else: hi = mid
    return lo < len(iv_list) and iv_list[lo][0] < b

def alloc_site(tx_um, ty_um, width, max_dist_um=180.0, forbid_hot=True):
    tx, ty = int(tx_um * dbu), int(ty_um * dbu)
    max_d = int(max_dist_um * dbu)
    y0_idx = max(0, min(len(row_ys) - 1, (ty - y_base) // row_h))
    max_dr = max(1, max_d // row_h + 1)
    best = None; best_d = max_d + 1
    for dr in range(max_dr + 1):
        if dr * row_h >= best_d: break
        crows = [y0_idx] if dr == 0 else [y0_idx + dr, y0_idx - dr]
        for ridx in crows:
            if ridx < 0 or ridx >= len(row_ys): continue
            ry = row_ys[ridx]; dy = abs(ry - ty)
            if dy >= best_d: continue
            iv_c = occ_merged.get(ry, [])
            iv_n = new_occ[ry]
            for rx0, rx1, rori, step in rows_by_y[ry]:
                if rx1 - rx0 < width: continue
                if tx < rx0 and (rx0 - tx) + dy >= best_d: continue
                if tx > rx1 - width and (tx - (rx1 - width)) + dy >= best_d: continue
                sx_base = rx0 + ((max(rx0, min(rx1 - width, tx)) - rx0) // step) * step
                for dx_s in range(0, (best_d - dy) // step + 1):
                    dx = dx_s * step
                    if dx + dy >= best_d: break
                    for cx in ([sx_base] if dx_s == 0 else [sx_base + dx, sx_base - dx]):
                        if cx < rx0 or cx + width > rx1: continue
                        if forbid_hot and (HX0 <= cx <= HX1 and HY0 <= ry <= HY1): continue
                        if overlaps(iv_c, cx, cx + width): continue
                        if any(a < cx + width and b > cx for a, b in iv_n): continue
                        best = (cx, ry, rori); best_d = dx + dy
                        break
                    if best is not None and dx_s == 0: break
    if best is None:
        raise RuntimeError(f"No free site near ({tx_um},{ty_um}) width={width}")
    new_occ[best[1]].append((best[0], best[0] + width))
    return best

def all_non_output_pins(net_name, keep_diodes=False):
    n = block.findNet(net_name)
    assert n is not None, f"Net not found: {net_name}"
    pins = []
    for it in n.getITerms():
        if it.isOutputSignal(): continue
        m = it.getInst().getMaster().getName()
        if keep_diodes and "diode" in m: continue
        pins.append(f"{it.getInst().getName()}/{it.getMTerm().getName()}")
    return pins

rows_out = []

if BATCH == "1":
    # 1. clknet_leaf_21_clk_i clone
    cx, cy, cori = alloc_site(2038.0, 885.0, w_cb16, forbid_hot=True)
    clk_move = ",".join(["i2s4_mclk_b24/A", "inc3_bare_d1465/DIODE"])
    rows_out.append(f"CLONE_CLK\tclkbuf_leaf_21_clk_i\tm4_clk_clone_21\tclknet_leaf_21_clone\t{cx}\t{cy}\t{cori}\t{clk_move}")

    # 2-3. Two zero-cell outer upsizes
    rows_out.append("UPSIZE\tplace103649\tsky130_fd_sc_hd__buf_16")
    rows_out.append("UPSIZE\tplace103602\tsky130_fd_sc_hd__buf_16")

    # 4-11. Eight medium met4 shields (strictly outside hot_strip) + 12. net4680 (east outer)
    shield_specs = [
        ("_040574_", 1415.0, 865.0, False, None),
        ("_043410_", 2170.0, 1210.0, False, None),
        ("_043478_", 2090.0, 1210.0, True,  None),
        ("_043546_", 2095.0, 1210.0, True,  None),
        (r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.cache_mem_bus_if\[0\].req_data\[431\]", 1390.0, 860.0, False, None),
        (r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.cache_mem_bus_if\[0\].req_data\[455\]", 1270.0, 1235.0, False, None),
        (r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_mem_rsp_queue\[0\].mem_rsp_queue.data_out\[214\]", 2088.0, 1215.0, False, None),
        (r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_mem_rsp_queue\[0\].mem_rsp_queue.data_out\[63\]",  2200.0, 1215.0, False, None),
        ("net4680",  2976.0, 1116.0, False, ["load_slew4680/A", "ant_d_7370/DIODE"]),
    ]
    for idx, (nn, tx, ty, keep_dio, explicit_pins) in enumerate(shield_specs, 1):
        bx, by, bori = alloc_site(tx, ty, w_b16, forbid_hot=True)
        dx, dy, dori = alloc_site(bx / dbu, by / dbu, w_dio, forbid_hot=True)
        pins = explicit_pins if explicit_pins is not None else all_non_output_pins(nn, keep_diodes=keep_dio)
        rows_out.append(f"SHIELD_M4\t{nn}\tm4b1_sh_{idx}\tm4b1_d_{idx}\t{bx}\t{by}\t{bori}\t{dx}\t{dy}\t{dori}\t{','.join(pins)}")

elif BATCH == "2":
    b2_specs = [
        ("net105825", "place105826", False, 2440.0, 1550.0),
        ("net105798", "place105799", True,  2350.0, 1550.0),
        ("net100508", "place100509", False, 2730.0, 1260.0),
        ("net118516", "place118517", True,  2730.0,  975.0),
        ("net118645", "place118646", True,  2730.0, 1030.0),
        ("net119333", "place119334", True,  1620.0,  860.0),
        ("net104893", "place104894", True,  1720.0,  865.0),
        ("net94336",  "place94337",  True,  1890.0,  865.0),
        ("net94337",  "place94338",  True,  1890.0,  835.0),
    ]
    for idx, (nn, drv_inst, do_up, tx, ty) in enumerate(b2_specs, 1):
        if do_up:
            rows_out.append(f"UPSIZE\t{drv_inst}\tsky130_fd_sc_hd__buf_16")
        bx, by, bori = alloc_site(tx, ty, w_b16, forbid_hot=True)
        dx, dy, dori = alloc_site(bx / dbu, by / dbu, w_dio, forbid_hot=True)
        pins = all_non_output_pins(nn, keep_diodes=False)
        rows_out.append(f"SHIELD_M4\t{nn}\tm4b2_sh_{idx}\tm4b2_d_{idx}\t{bx}\t{by}\t{bori}\t{dx}\t{dy}\t{dori}\t{','.join(pins)}")
else:
    raise ValueError(f"Unknown BATCH={BATCH}")

with open(OUT_TSV, "w") as f:
    for r in rows_out:
        f.write(r + "\n")
print(f"MET4_PLAN batch={BATCH}: {len(rows_out)} ops -> {OUT_TSV} ({time.time()-t0:.1f}s)")
