#!/usr/bin/env python3
"""Fast (~15s) legal, cell-free, AND li1/mcon/met1-wire-free site planner for the ~825 non-clock
high-ratio (already-dioded or ratio>2300) pins on DRC=0 5_5_inc2_routed.odb."""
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

# 1. Parse high-ratio violating pins
txt = open(IN_ANT).read()
hi_pins = {}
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
            if req > 500.0 or prev > 2300.0:
                k = (nn, cur_pin)
                if k not in hi_pins or prev > hi_pins[k]:
                    hi_pins[k] = prev

print(f"Parsed {len(hi_pins)} high-ratio pins ({time.time()-t0:.1f}s)", flush=True)

# 2. Index ALL fragmented row segments by y coordinate (macros split rows horizontally!)
rows_by_y = defaultdict(list)
for row in block.getRows():
    bb = row.getBBox()
    y = bb.yMin()
    step = row.getSpacing()
    if step <= 0: step = 460
    rows_by_y[y].append((bb.xMin(), bb.xMax(), row.getOrient(), step))
for ry in rows_by_y:
    rows_by_y[ry].sort()
row_ys = sorted(rows_by_y.keys())
y_base = row_ys[0]
row_h = 2720

def merge_intervals(iv):
    if not iv: return []
    iv.sort()
    res = [list(iv[0])]
    for a, b in iv[1:]:
        if a <= res[-1][1]:
            if b > res[-1][1]: res[-1][1] = b
        else:
            res.append([a, b])
    return res

# 3. O(1)-per-instance row occupancy from ALL instances & placement blockages
occ = defaultdict(list)
for inst in block.getInsts():
    bb = inst.getBBox()
    x0, y0, x1, y1 = bb.xMin(), bb.yMin(), bb.xMax(), bb.yMax()
    i0 = max(0, (y0 - y_base) // row_h)
    i1 = min(len(row_ys) - 1, (y1 - 1 - y_base) // row_h)
    for idx in range(i0, i1 + 1):
        occ[row_ys[idx]].append((x0, x1))

for blkg in block.getBlockages():
    bb = blkg.getBBox()
    x0, y0, x1, y1 = bb.xMin(), bb.yMin(), bb.xMax(), bb.yMax()
    i0 = max(0, (y0 - y_base) // row_h)
    i1 = min(len(row_ys) - 1, (y1 - 1 - y_base) // row_h)
    for idx in range(i0, i1 + 1):
        occ[row_ys[idx]].append((x0, x1))

occ_merged = {ry: merge_intervals(iv) for ry, iv in occ.items()}
print(f"Indexed {len(occ_merged)} rows of cell/blockage occupancy ({time.time()-t0:.1f}s)", flush=True)

# 4. Scan li1/mcon/met1 wire shapes using proven dbWirePathItr
m1_occ = defaultdict(list)
halo = 350
check_layers = {"li1", "mcon", "met1"}
pitr = odb.dbWirePathItr()
path = odb.dbWirePath()
ps = odb.dbWirePathShape()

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
            for idx in range(i0, i1 + 1):
                m1_occ[row_ys[idx]].append((x0, x1))

m1_merged = {ry: merge_intervals(iv) for ry, iv in m1_occ.items()}
print(f"Indexed li1/mcon/met1 wires across {len(m1_merged)} rows ({time.time()-t0:.1f}s)", flush=True)

m_buf12 = db.findMaster("sky130_fd_sc_hd__buf_12")
m_buf16 = db.findMaster("sky130_fd_sc_hd__buf_16")
w_buf12 = m_buf12.getWidth()
w_buf16 = m_buf16.getWidth()
new_occ = defaultdict(list)

def overlaps_any(iv_list, a, b):
    lo, hi = 0, len(iv_list)
    while lo < hi:
        mid = (lo + hi) // 2
        if iv_list[mid][1] <= a: lo = mid + 1
        else: hi = mid
    return lo < len(iv_list) and iv_list[lo][0] < b

def find_clean_site(tx, ty, width, require_m1_free=True):
    y0_idx = max(0, min(len(row_ys) - 1, (ty - y_base) // row_h))
    best = None
    best_dist = 10**18
    for dr in range(30):
        if best is not None and dr * row_h >= best_dist:
            break
        cand_rows = [y0_idx] if dr == 0 else [y0_idx + dr, y0_idx - dr]
        for ridx in cand_rows:
            if ridx < 0 or ridx >= len(row_ys): continue
            ry = row_ys[ridx]
            dy = abs(ry - ty)
            if dy >= best_dist: continue
            iv_c = occ_merged.get(ry, [])
            iv_m = m1_merged.get(ry, []) if require_m1_free else []
            iv_n = new_occ[ry]
            for rx0, rx1, rori, step in rows_by_y[ry]:
                if rx1 - rx0 < width: continue
                if tx < rx0 and (rx0 - tx) + dy >= best_dist: continue
                if tx > rx1 - width and (tx - (rx1 - width)) + dy >= best_dist: continue
                sx_base = rx0 + ((max(rx0, min(rx1 - width, tx)) - rx0) // step) * step
                for dx_sites in range(0, 120):
                    dx_val = dx_sites * step
                    if dx_val + dy >= best_dist: break
                    cands = [sx_base] if dx_sites == 0 else [sx_base + dx_val, sx_base - dx_val]
                    found_in_seg = False
                    for cx in cands:
                        if cx < rx0 or cx + width > rx1: continue
                        if overlaps_any(iv_c, cx, cx + width): continue
                        if any(a < cx + width and b > cx for a, b in iv_n): continue
                        if require_m1_free and overlaps_any(iv_m, cx, cx + width): continue
                        dist = abs(cx - tx) + dy
                        if dist < best_dist:
                            best_dist = dist
                            best = (cx, ry, rori)
                            found_in_seg = True
                    if found_in_seg: break
    return best

planned = []
skipped_clk = 0; skipped_mac = 0; fallback_m1 = 0; failed = 0
for (nn, pin), ratio in sorted(hi_pins.items(), key=lambda kv: -kv[1]):
    net = block.findNet(nn)
    if net is None or net.isSpecial() or net.getSigType() == "CLOCK":
        skipped_clk += 1
        continue
    slash = pin.rfind("/")
    if slash < 0: continue
    iname, pname = pin[:slash], pin[slash+1:]
    inst = block.findInst(iname)
    if inst is None or inst.getMaster().getType() == "BLOCK":
        skipped_mac += 1
        continue
    it = inst.findITerm(pname)
    if it is None or it.getNet() != net: continue

    lx, ly = inst.getLocation()
    if ratio > 5000.0:
        mname, w = "sky130_fd_sc_hd__buf_16", w_buf16
    else:
        mname, w = "sky130_fd_sc_hd__buf_12", w_buf12

    site = find_clean_site(lx, ly, w, require_m1_free=True)
    if site is None:
        site = find_clean_site(lx, ly, w, require_m1_free=False)
        fallback_m1 += 1
    if site is None:
        failed += 1
        continue
    cx, cy, cori = site
    new_occ[cy].append((cx, cx + w))
    dist_um = (abs(cx - lx) + abs(cy - ly)) / float(dbu)
    planned.append((nn, pin, mname, cx, cy, cori, ratio, dist_um))

with open(OUT_TSV, "w") as f:
    for row in planned:
        f.write(f"{row[0]}\t{row[1]}\t{row[2]}\t{row[3]}\t{row[4]}\t{row[5]}\t{row[6]:.1f}\t{row[7]:.1f}\n")

max_d = max((r[7] for r in planned), default=0.0)
avg_d = sum(r[7] for r in planned) / max(1, len(planned))
print(f"SHIELD_PLAN_DONE: planned={len(planned)} skipped_clk={skipped_clk} skipped_mac={skipped_mac} fallback_m1={fallback_m1} failed={failed} avg_dist={avg_d:.1f}um max_dist={max_d:.1f}um ({time.time()-t0:.1f}s)", flush=True)
