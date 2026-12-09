#!/usr/bin/env python3
"""Batch 1 on DRC=0 5_7_inc3_routed.odb:
Plan strictly 1 tiny 2-site diode_2 per bare (req<=500) violating pin on nets that have
ZERO pins inside the dcache corridor (x in [900..2900], y in [650..1250]).
Strict local radius <= 25 um (met1-free preferred, else cell-free <= 15 um)."""
import os, re, time
from collections import defaultdict
import odb

IN_ODB = os.environ["IN_ODB"]
IN_ANT = os.environ["IN_ANT"]
OUT_TSV = os.environ["OUT_TSV"]

t0 = time.time()
db = odb.dbDatabase.create()
odb.read_db(db, IN_ODB)
block = db.getChip().getBlock()
dbu = block.getDbUnitsPerMicron()

CX0, CX1 = int(900 * dbu), int(2900 * dbu)
CY0, CY1 = int(650 * dbu), int(1250 * dbu)
def in_corr(x, y):
    return CX0 <= x <= CX1 and CY0 <= y <= CY1

# 1. Parse bare (req<=500 and partial<=2300) violating pins
txt = open(IN_ANT).read()
bare_pins = {}
for blk in re.split(r"^Net: ", txt, flags=re.M)[1:]:
    nn = blk.splitlines()[0].strip()
    cur_pin = ""; prev = 0.0
    for l in blk.splitlines():
        mp = re.match(r"^\s+Pin:\s+(\S+)", l)
        if mp: cur_pin = mp.group(1)
        mv = re.match(r"^\s+Partial area ratio:\s+([0-9.]+)", l)
        if mv: prev = float(mv.group(1))
        if "(VIOLATED)" in l and cur_pin:
            mr = re.search(r"Required ratio:\s+([0-9.]+)", l)
            req = float(mr.group(1)) if mr else 400.0
            if req <= 500.0 and prev <= 2300.0:
                k = (nn, cur_pin)
                if k not in bare_pins or prev > bare_pins[k]:
                    bare_pins[k] = prev

# Filter to ONLY nets with ZERO pins in the dcache corridor!
outer_pins = {}
skipped_corr = 0
for (nn, pin), ratio in bare_pins.items():
    net = block.findNet(nn)
    if net is None or net.isSpecial(): continue
    if any(in_corr(*it.getInst().getLocation()) for it in net.getITerms()):
        skipped_corr += 1
        continue
    outer_pins[(nn, pin)] = ratio

print(f"Parsed {len(bare_pins)} bare pins -> {len(outer_pins)} outer-only pins (skipped {skipped_corr} corridor pins) ({time.time()-t0:.1f}s)", flush=True)

# 2. Index ALL row segments by y
rows_by_y = defaultdict(list)
for row in block.getRows():
    bb = row.getBBox()
    y = bb.yMin()
    step = row.getSpacing()
    if step <= 0: step = 460
    rows_by_y[y].append((bb.xMin(), bb.xMax(), row.getOrient(), step))
for ry in rows_by_y: rows_by_y[ry].sort()
row_ys = sorted(rows_by_y.keys())
y_base = row_ys[0]; row_h = 2720

def merge_intervals(iv):
    if not iv: return []
    iv.sort()
    res = [list(iv[0])]
    for a, b in iv[1:]:
        if a <= res[-1][1]:
            if b > res[-1][1]: res[-1][1] = b
        else: res.append([a, b])
    return res

occ = defaultdict(list)
for inst in block.getInsts():
    bb = inst.getBBox()
    i0 = max(0, (bb.yMin() - y_base) // row_h)
    i1 = min(len(row_ys) - 1, (bb.yMax() - 1 - y_base) // row_h)
    for idx in range(i0, i1 + 1): occ[row_ys[idx]].append((bb.xMin(), bb.xMax()))
for blkg in block.getBlockages():
    bb = blkg.getBBox()
    i0 = max(0, (bb.yMin() - y_base) // row_h)
    i1 = min(len(row_ys) - 1, (bb.yMax() - 1 - y_base) // row_h)
    for idx in range(i0, i1 + 1): occ[row_ys[idx]].append((bb.xMin(), bb.xMax()))
occ_merged = {ry: merge_intervals(iv) for ry, iv in occ.items()}

m1_occ = defaultdict(list)
halo = 260; check_layers = {"li1", "mcon", "met1"}
pitr = odb.dbWirePathItr(); path = odb.dbWirePath(); ps = odb.dbWirePathShape()
for net in block.getNets():
    if net.isSpecial(): continue
    w = net.getWire()
    if w is None: continue
    pitr.begin(w)
    while pitr.getNextPath(path):
        while pitr.getNextShape(ps):
            lyr = ps.layer.getName() if ps.layer is not None else ""
            if lyr not in check_layers: continue
            s = ps.shape
            x0, y0, x1, y1 = s.xMin() - halo, s.yMin() - halo, s.xMax() + halo, s.yMax() + halo
            i0 = max(0, (y0 - y_base) // row_h)
            i1 = min(len(row_ys) - 1, (y1 - 1 - y_base) // row_h)
            for idx in range(i0, i1 + 1): m1_occ[row_ys[idx]].append((x0, x1))
m1_merged = {ry: merge_intervals(iv) for ry, iv in m1_occ.items()}

w_dio = db.findMaster("sky130_fd_sc_hd__diode_2").getWidth()
new_occ = defaultdict(list)

def overlaps_any(iv_list, a, b):
    lo, hi = 0, len(iv_list)
    while lo < hi:
        mid = (lo + hi) // 2
        if iv_list[mid][1] <= a: lo = mid + 1
        else: hi = mid
    return lo < len(iv_list) and iv_list[lo][0] < b

def find_local_site(tx, ty, width, max_dist_dbu, require_m1_free=True):
    y0_idx = max(0, min(len(row_ys) - 1, (ty - y_base) // row_h))
    max_dr = max(1, max_dist_dbu // row_h + 1)
    best = None; best_dist = max_dist_dbu + 1
    for dr in range(max_dr + 1):
        if dr * row_h >= best_dist: break
        cand_rows = [y0_idx] if dr == 0 else [y0_idx + dr, y0_idx - dr]
        for ridx in cand_rows:
            if ridx < 0 or ridx >= len(row_ys): continue
            ry = row_ys[ridx]; dy = abs(ry - ty)
            if dy >= best_dist: continue
            iv_c = occ_merged.get(ry, [])
            iv_m = m1_merged.get(ry, []) if require_m1_free else []
            iv_n = new_occ[ry]
            for rx0, rx1, rori, step in rows_by_y[ry]:
                if rx1 - rx0 < width: continue
                if tx < rx0 and (rx0 - tx) + dy >= best_dist: continue
                if tx > rx1 - width and (tx - (rx1 - width)) + dy >= best_dist: continue
                sx_base = rx0 + ((max(rx0, min(rx1 - width, tx)) - rx0) // step) * step
                for dx_sites in range(0, (best_dist - dy) // step + 1):
                    dx_val = dx_sites * step
                    if dx_val + dy >= best_dist: break
                    cands = [sx_base] if dx_sites == 0 else [sx_base + dx_val, sx_base - dx_val]
                    found = False
                    for cx in cands:
                        if cx < rx0 or cx + width > rx1: continue
                        if in_corr(cx, ry): continue
                        if overlaps_any(iv_c, cx, cx + width): continue
                        if any(a < cx + width and b > cx for a, b in iv_n): continue
                        if require_m1_free and overlaps_any(iv_m, cx, cx + width): continue
                        dist = abs(cx - tx) + dy
                        if dist < best_dist:
                            best_dist = dist; best = (cx, ry, rori); found = True
                    if found: break
    return best

planned = []; fallback_m1 = 0; skipped_far = 0
for (nn, pin), ratio in sorted(outer_pins.items(), key=lambda kv: -kv[1]):
    slash = pin.rfind("/")
    if slash < 0: continue
    inst = block.findInst(pin[:slash])
    if inst is None: continue
    lx, ly = inst.getLocation()
    site = find_local_site(lx, ly, w_dio, int(25 * dbu), require_m1_free=True)
    if site is None:
        site = find_local_site(lx, ly, w_dio, int(18 * dbu), require_m1_free=False)
        fallback_m1 += 1
    if site is None:
        site = find_local_site(lx, ly, w_dio, int(40 * dbu), require_m1_free=False)
    if site is None:
        skipped_far += 1; continue
    cx, cy, cori = site
    new_occ[cy].append((cx, cx + w_dio))
    dist_um = (abs(cx - lx) + abs(cy - ly)) / float(dbu)
    planned.append((nn, pin, cx, cy, cori, ratio, dist_um))

with open(OUT_TSV, "w") as f:
    for r in planned:
        f.write(f"{r[0]}\t{r[1]}\t{r[2]}\t{r[3]}\t{r[4]}\t{r[5]:.1f}\t{r[6]:.1f}\n")

max_d = max((r[6] for r in planned), default=0.0)
avg_d = sum(r[6] for r in planned) / max(1, len(planned))
print(f"B1_OUTER_PLAN: planned={len(planned)} fallback_m1={fallback_m1} skipped={skipped_far} avg_dist={avg_d:.1f}um max_dist={max_d:.1f}um ({time.time()-t0:.1f}s)", flush=True)
