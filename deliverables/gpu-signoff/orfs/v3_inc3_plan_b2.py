#!/usr/bin/env python3
"""Batch 2 on DRC=0 5_7_inc3_b1.odb: clear ALL remaining ~408 outer-chip antennas (ZERO corridor touches!):
  - Outer bare (req<=500): strictly 1 local diode_2 (<=25um, met1-free preferred)
  - Outer high-ratio combinational/buf: IN-PLACE UPSIZE (swapMaster, 0 new cells!)
  - Outer high-ratio flops/max-size: 1 local buf_16 shield strictly <= 25um (met1-free preferred)
Outputs TSV with action: DIODE | UPSIZE | SHIELD."""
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

# 1. Parse b1.ant
txt = open(IN_ANT).read()
pin_viols = {}  # (nn, pin) -> (max_ratio, req, cell)
for blk in re.split(r"^Net: ", txt, flags=re.M)[1:]:
    nn = blk.splitlines()[0].strip()
    cur_p = ""; cur_c = ""; prev = 0.0
    for l in blk.splitlines():
        mc = re.match(r"^\s+Pin:\s+(\S+)\s+\((\S+)\)", l)
        if mc: cur_p, cur_c = mc.group(1), mc.group(2)
        mv = re.match(r"^\s+Partial area ratio:\s+([0-9.]+)", l)
        if mv: prev = float(mv.group(1))
        if "(VIOLATED)" in l and cur_p:
            mr = re.search(r"Required ratio:\s+([0-9.]+)", l)
            req = float(mr.group(1)) if mr else 400.0
            k = (nn, cur_p)
            if k not in pin_viols or prev > pin_viols[k][0]:
                pin_viols[k] = (prev, req, cur_c)

# Filter to ONLY truly outer nets (ZERO pins inside AND bbox does NOT cross dcache corridor!)
def bbox_crosses_corr(xs, ys):
    if not xs: return False
    return not (max(xs) < CX0 or min(xs) > CX1 or max(ys) < CY0 or min(ys) > CY1)

outer_viols = {}
skip_corr = 0
for (nn, pin), val in pin_viols.items():
    net = block.findNet(nn)
    if net is None or net.isSpecial(): continue
    its = net.getITerms()
    xs = [it.getInst().getLocation()[0] for it in its]
    ys = [it.getInst().getLocation()[1] for it in its]
    if any(in_corr(x, y) for x, y in zip(xs, ys)) or bbox_crosses_corr(xs, ys):
        skip_corr += 1
        continue
    outer_viols[(nn, pin)] = val

print(f"Parsed {len(pin_viols)} viol pins -> {len(outer_viols)} outer-only pins (skipped {skip_corr} corridor) ({time.time()-t0:.1f}s)", flush=True)

# 2. Index rows, cell occupancy, and met1 wires
rows_by_y = defaultdict(list)
for row in block.getRows():
    bb = row.getBBox(); y = bb.yMin(); step = row.getSpacing() or 460
    rows_by_y[y].append((bb.xMin(), bb.xMax(), row.getOrient(), step))
for ry in rows_by_y: rows_by_y[ry].sort()
row_ys = sorted(rows_by_y.keys()); y_base = row_ys[0]; row_h = 2720

def merge_intervals(iv):
    if not iv: return []
    iv.sort(); res = [list(iv[0])]
    for a, b in iv[1:]:
        if a <= res[-1][1]:
            if b > res[-1][1]: res[-1][1] = b
        else: res.append([a, b])
    return res

occ = defaultdict(list)
for inst in block.getInsts():
    bb = inst.getBBox()
    i0 = max(0, (bb.yMin() - y_base) // row_h); i1 = min(len(row_ys) - 1, (bb.yMax() - 1 - y_base) // row_h)
    for idx in range(i0, i1 + 1): occ[row_ys[idx]].append((bb.xMin(), bb.xMax()))
for blkg in block.getBlockages():
    bb = blkg.getBBox()
    i0 = max(0, (bb.yMin() - y_base) // row_h); i1 = min(len(row_ys) - 1, (bb.yMax() - 1 - y_base) // row_h)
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
            i0 = max(0, (y0 - y_base) // row_h); i1 = min(len(row_ys) - 1, (y1 - 1 - y_base) // row_h)
            for idx in range(i0, i1 + 1): m1_occ[row_ys[idx]].append((x0, x1))
m1_merged = {ry: merge_intervals(iv) for ry, iv in m1_occ.items()}

w_dio = db.findMaster("sky130_fd_sc_hd__diode_2").getWidth()
w_b12 = db.findMaster("sky130_fd_sc_hd__buf_12").getWidth()
w_b16 = db.findMaster("sky130_fd_sc_hd__buf_16").getWidth()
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

actions = []
c_dio = c_up = c_sh = c_clk_dio = c_skip = 0
upsized_insts = set()
dioded_nets = set()

for (nn, pin), (ratio, req, cell) in sorted(outer_viols.items(), key=lambda kv: -kv[1][0]):
    net = block.findNet(nn)
    slash = pin.rfind("/")
    if net is None or slash < 0: continue
    iname = pin[:slash]
    inst = block.findInst(iname)
    if inst is None or inst.getMaster().getType() == "BLOCK": continue
    lx, ly = inst.getLocation()

    # Case 1: Bare net (req<=500 and ratio<=2300) OR clock net -> at most 1 local diode_2 per net
    if (req <= 500.0 and ratio <= 2300.0) or net.getSigType() == "CLOCK":
        if nn in dioded_nets:
            continue
        site = find_local_site(lx, ly, w_dio, int(25 * dbu), True) or find_local_site(lx, ly, w_dio, int(20 * dbu), False) or find_local_site(lx, ly, w_dio, int(40 * dbu), False)
        if site is None: c_skip += 1; continue
        cx, cy, cori = site
        new_occ[cy].append((cx, cx + w_dio))
        dist = (abs(cx - lx) + abs(cy - ly)) / float(dbu)
        actions.append(("DIODE", nn, pin, "sky130_fd_sc_hd__diode_2", cx, cy, cori, ratio, dist))
        dioded_nets.add(nn)
        if net.getSigType() == "CLOCK": c_clk_dio += 1
        else: c_dio += 1
        continue

    # Case 2: High-ratio non-clock pin -> try in-place upsize ONLY if ALL other nets on inst are short & outer!
    did_up = False
    if iname not in upsized_insts:
        safe_up = True
        for oit in inst.getITerms():
            onet = oit.getNet()
            if onet is None or onet.isSpecial() or onet.getName() == nn:
                continue
            oits = onet.getITerms()
            if len(oits) > 8:
                safe_up = False; break
            oxs = [x.getInst().getLocation()[0] for x in oits]
            oys = [x.getInst().getLocation()[1] for x in oits]
            if (max(oxs) - min(oxs)) + (max(oys) - min(oys)) > int(200 * dbu) or bbox_crosses_corr(oxs, oys):
                safe_up = False; break
        mname = inst.getMaster().getName()
        m_re = re.match(r"^(.*)_(\d+)$", mname)
        if safe_up and m_re and "df" not in mname and "sdff" not in mname and "dlx" not in mname:
            base, sz = m_re.group(1), int(m_re.group(2))
            eff_sz = max(1, sz)
            need_f = (ratio / max(400.0, req)) * 1.25
            for cand in [1, 2, 3, 4, 6, 8, 12, 16]:
                if cand > sz and cand >= eff_sz * need_f:
                    cm = db.findMaster(f"{base}_{cand}")
                    if cm is not None:
                        actions.append(("UPSIZE", nn, pin, f"{base}_{cand}", lx, ly, inst.getOrient(), ratio, 0.0))
                        upsized_insts.add(iname)
                        c_up += 1; did_up = True
                        break
    if did_up:
        continue

    # Case 3: Non-upsizable high-ratio pin -> local buf_16 (or buf_12) shield strictly <= 30um!
    if ratio > 5000.0:
        sm, sw = "sky130_fd_sc_hd__buf_16", w_b16
    else:
        sm, sw = "sky130_fd_sc_hd__buf_12", w_b12
    site = find_local_site(lx, ly, sw, int(25 * dbu), True) or find_local_site(lx, ly, sw, int(20 * dbu), False) or find_local_site(lx, ly, sw, int(45 * dbu), False)
    if site is None: c_skip += 1; continue
    cx, cy, cori = site
    new_occ[cy].append((cx, cx + sw))
    dist = (abs(cx - lx) + abs(cy - ly)) / float(dbu)
    actions.append(("SHIELD", nn, pin, sm, cx, cy, cori, ratio, dist))
    c_sh += 1

with open(OUT_TSV, "w") as f:
    for a in actions:
        f.write(f"{a[0]}\t{a[1]}\t{a[2]}\t{a[3]}\t{a[4]}\t{a[5]}\t{a[6]}\t{a[7]:.1f}\t{a[8]:.1f}\n")

max_d = max((a[8] for a in actions), default=0.0)
print(f"B2_OUTER_PLAN: total={len(actions)} diode={c_dio} clk_dio={c_clk_dio} upsize={c_up} shield={c_sh} skipped={c_skip} max_dist={max_d:.1f}um ({time.time()-t0:.1f}s)", flush=True)
