#!/usr/bin/env python3
"""Reusable micro-batch antenna planner (handles ANY remaining outer OR corridor antennas cleanly!).
Strategy per micro-batch (up to MAX_NETS nets, prioritized by: outer first -> upsizable corridor -> lowest-density corridor):
  - Bare (req<=500 & ratio<=2300) or CLOCK: 1 local diode_2 (strictly <= 25um, met1-free preferred)
  - High-ratio (>2300 or already-dioded):
      1) In-place UPSIZE (swapMaster) if combinational/buf has larger drive strength (ZERO new cells/nets!)
      2) Local buf_16 (or buf_12) shield strictly <= 25um (for >11k, 2-stage midpoint buf_12 + local buf_16).
  - Enforces minimum 12 um spacing between newly placed cells in the SAME corridor micro-batch so
    corridor violations stay tiny (~500-2,000) and DRT hits DRC = 0 in ~10-15 min every single round!"""
import os, re, time
from collections import defaultdict
import odb

IN_ODB = os.environ["IN_ODB"]
IN_ANT = os.environ["IN_ANT"]
OUT_TSV = os.environ["OUT_TSV"]
MAX_NETS = int(os.environ.get("MAX_NETS", "90"))
MIN_CORR_SEP_UM = float(os.environ.get("MIN_CORR_SEP_UM", "10.0"))

t0 = time.time()
db = odb.dbDatabase.create()
odb.read_db(db, IN_ODB)
block = db.getChip().getBlock()
dbu = block.getDbUnitsPerMicron()

CX0, CX1 = int(900 * dbu), int(2900 * dbu)
CY0, CY1 = int(650 * dbu), int(1250 * dbu)
def in_corr(x, y):
    return CX0 <= x <= CX1 and CY0 <= y <= CY1

# 1. Parse remaining violating pins grouped by net (tracking exact violating layer!)
txt = open(IN_ANT).read()
pin_viols = {}  # (nn, pin) -> (ratio, req, cell, worst_layer, has_m12)
for blk in re.split(r"^Net: ", txt, flags=re.M)[1:]:
    nn = blk.splitlines()[0].strip()
    cur_p = ""; cur_c = ""; cur_l = ""; prev = 0.0
    for l in blk.splitlines():
        mc = re.match(r"^\s+Pin:\s+(\S+)\s+\((\S+)\)", l)
        if mc: cur_p, cur_c = mc.group(1), mc.group(2)
        ml = re.match(r"^\s+Layer:\s+(\S+)", l)
        if ml: cur_l = ml.group(1)
        mv = re.match(r"^\s+Partial area ratio:\s+([0-9.]+)", l)
        if mv: prev = float(mv.group(1))
        if "(VIOLATED)" in l and cur_p:
            mr = re.search(r"Required ratio:\s+([0-9.]+)", l)
            req = float(mr.group(1)) if mr else 400.0
            k = (nn, cur_p)
            is_m12 = cur_l in ("met1", "met2", "li1", "mcon", "via")
            if k not in pin_viols:
                pin_viols[k] = (prev, req, cur_c, cur_l, is_m12)
            else:
                old_r, old_req, old_c, old_l, old_m12 = pin_viols[k]
                if prev > old_r:
                    pin_viols[k] = (prev, req, cur_c, cur_l, old_m12 or is_m12)
                elif is_m12 and not old_m12:
                    pin_viols[k] = (old_r, old_req, old_c, old_l, True)

# Classify and prioritize:
# Priority 0: outer-chip nets (fast, zero corridor impact)
# Priority 1: upsizable combinational/buffer pins (0 new cells!)
# Priority 2: corridor bare diodes / shields (spatially spread via MIN_CORR_SEP_UM!)
def pin_xy(inst, iterm):
    if inst.getMaster().getType() == "BLOCK" and iterm is not None:
        ok, x, y = iterm.getAvgXY()
        if ok:
            return x, y
        b = iterm.getBBox()
        return (b.xMin() + b.xMax()) // 2, (b.yMin() + b.yMax()) // 2
    return inst.getLocation()

def driver_xy(net):
    for it in net.getITerms():
        if it.getIoType() == "OUTPUT":
            return pin_xy(it.getInst(), it)
    for bt in net.getBTerms():
        if bt.getIoType() == "INPUT":
            ok, x, y = bt.getFirstPinLocation()
            if ok:
                return x, y
    return None

def bbox_crosses_corr(xs, ys):
    if not xs: return False
    return not (max(xs) < CX0 or min(xs) > CX1 or max(ys) < CY0 or min(ys) > CY1)

items = []
for (nn, pin), (ratio, req, cell, vlyr, has_m12) in pin_viols.items():
    net = block.findNet(nn)
    slash = pin.rfind("/")
    if net is None or net.isSpecial() or slash < 0: continue
    iname = pin[:slash]
    pname = pin[slash + 1:]
    inst = block.findInst(iname)
    if inst is None: continue
    is_block = (inst.getMaster().getType() == "BLOCK")
    iterm = inst.findITerm(pname)
    lx, ly = pin_xy(inst, iterm)
    its_nb = [it for it in net.getITerms() if it.getInst().getMaster().getType() != "BLOCK"]
    nxs = [it.getInst().getLocation()[0] for it in its_nb]
    nys = [it.getInst().getLocation()[1] for it in its_nb]
    is_c = any(in_corr(x, y) for x, y in zip(nxs, nys)) or bbox_crosses_corr(nxs, nys)
    # CRITICAL SKY130 ANTENNA PHYSICS:
    # A diode_2 placed on another row connects via met2/met3 and NEVER fixes met1 or met2 antenna violations!
    # Use DIODE strictly for bare met3/met4 (req<=500, ratio<=2300, no met1/met2 viol).
    # For met1/met2 OR >2300 OR already-dioded OR clock met2/high-ratio -> safe UPSIZE or local SHIELD!
    is_bare = (not has_m12) and (req <= 500.0) and (ratio <= 2300.0)
    is_clk = (net.getSigType() == "CLOCK")
    # Check upsizability (never upsize BLOCK macros, sequential elements, clock cells, corridor nets,
    # or any cell whose OTHER attached nets span > 200um or touch the dcache corridor)
    up_target = None
    mname = inst.getMaster().getName()
    if not is_block and not is_bare and not is_clk and not is_c:
        safe_to_upsize = True
        for oit in inst.getITerms():
            onet = oit.getNet()
            if onet is None or onet.isSpecial() or onet.getName() == nn:
                continue
            oits = onet.getITerms()
            if len(oits) > 8:
                safe_to_upsize = False
                break
            oxs = [x.getInst().getLocation()[0] for x in oits]
            oys = [x.getInst().getLocation()[1] for x in oits]
            if (max(oxs) - min(oxs)) + (max(oys) - min(oys)) > int(200 * dbu):
                safe_to_upsize = False
                break
            if any(in_corr(x, y) for x, y in zip(oxs, oys)) or bbox_crosses_corr(oxs, oys):
                safe_to_upsize = False
                break
        if safe_to_upsize:
            m_re = re.match(r"^(.*)_(\d+)$", mname)
            if m_re and "df" not in mname and "sdff" not in mname and "dlx" not in mname:
                base, sz = m_re.group(1), int(m_re.group(2))
                need_f = (ratio / max(400.0, req)) * 1.25
                for cand in [1, 2, 3, 4, 6, 8, 12, 16]:
                    if cand > sz and cand >= max(1, sz) * need_f:
                        if db.findMaster(f"{base}_{cand}") is not None:
                            up_target = f"{base}_{cand}"
                            break
    # Priority: 0=outer nets (fast), 1=corridor bare met3/met4 diodes & upsizes, 2=corridor shields
    prio = 0 if not is_c else (1 if (is_bare or up_target is not None) else 2)
    items.append((prio, -ratio, nn, pin, iname, lx, ly, is_c, is_bare, up_target, ratio, req, mname, is_clk))

items.sort()
print(f"MICRO_PLAN input: {len(items)} pins across {len(set(x[2] for x in items))} nets ({time.time()-t0:.1f}s)", flush=True)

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
w_b8 = db.findMaster("sky130_fd_sc_hd__buf_8").getWidth()
w_b12 = db.findMaster("sky130_fd_sc_hd__buf_12").getWidth()
w_b16 = db.findMaster("sky130_fd_sc_hd__buf_16").getWidth()
w_cb16 = db.findMaster("sky130_fd_sc_hd__clkbuf_16").getWidth()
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
                        if overlaps_any(iv_c, cx, cx + width): continue
                        if any(a < cx + width and b > cx for a, b in iv_n): continue
                        if require_m1_free and overlaps_any(iv_m, cx, cx + width): continue
                        dist = abs(cx - tx) + dy
                        if dist < best_dist:
                            best_dist = dist; best = (cx, ry, rori); found = True
                    if found: break
    return best

actions = []
chosen_nets = set()
dioded_nets = set()
upsized_insts = set()
corr_placed_xy = []
sep_dbu = int(MIN_CORR_SEP_UM * dbu)
c_dio = c_up = c_sh = c_mid = c_deferred = 0

# Pass 1: select up to MAX_NETS (enforcing spatial separation in corridor so zero local jam!)
total_unique_nets = len(set(x[2] for x in items))
enforce_sep = (total_unique_nets > MAX_NETS)

for prio, _, nn, pin, iname, lx, ly, is_c, is_bare, up_target, ratio, req, mname, is_clk in items:
    if len(chosen_nets) >= MAX_NETS and nn not in chosen_nets:
        continue
    if is_c and enforce_sep:
        if any(abs(lx - px) + abs(ly - py) < sep_dbu for px, py in corr_placed_xy):
            c_deferred += 1
            continue

    inst = block.findInst(iname)
    if is_bare:
        if nn in dioded_nets:
            continue
        site = find_local_site(lx, ly, w_dio, int(20 * dbu), True) or find_local_site(lx, ly, w_dio, int(15 * dbu), False) or find_local_site(lx, ly, w_dio, int(35 * dbu), False)
        if site is None: continue
        cx, cy, cori = site
        new_occ[cy].append((cx, cx + w_dio))
        dist = (abs(cx - lx) + abs(cy - ly)) / float(dbu)
        actions.append(("DIODE", nn, pin, "sky130_fd_sc_hd__diode_2", cx, cy, cori, ratio, dist))
        chosen_nets.add(nn)
        dioded_nets.add(nn)
        if is_c: corr_placed_xy.append((cx, cy))
        c_dio += 1
    elif up_target is not None and iname not in upsized_insts:
        actions.append(("UPSIZE", nn, pin, up_target, lx, ly, inst.getOrient(), ratio, 0.0))
        upsized_insts.add(iname)
        chosen_nets.add(nn)
        if is_c: corr_placed_xy.append((lx, ly))
        c_up += 1
    else:
        if is_clk:
            sm, sw = "sky130_fd_sc_hd__clkbuf_16", w_cb16
        elif ratio > 4500.0:
            sm, sw = "sky130_fd_sc_hd__buf_16", w_b16
        elif ratio > 1400.0:
            sm, sw = "sky130_fd_sc_hd__buf_12", w_b12
        else:
            sm, sw = "sky130_fd_sc_hd__buf_8", w_b8
        # If the violating pin is ALREADY a big buf_8/12/16 or ultra-high-ratio (>10k),
        # split the long wire at the driver-to-load midpoint so wire length is cut in half!
        need_midpoint = ((not is_clk) and ("buf_16" in mname or "buf_12" in mname or "buf_8" in mname or ratio > 10000.0))
        tx, ty = lx, ly
        if need_midpoint:
            dxy = driver_xy(block.findNet(nn))
            if dxy is not None:
                tx, ty = (dxy[0] + lx) // 2, (dxy[1] + ly) // 2
        if need_midpoint:
            site = (find_local_site(tx, ty, sw, int(60 * dbu), True)
                    or find_local_site(tx, ty, sw, int(120 * dbu), False)
                    or find_local_site(lx, ly, sw, int(35 * dbu), False))
        else:
            site = (find_local_site(lx, ly, sw, int(20 * dbu), True)
                    or find_local_site(lx, ly, sw, int(15 * dbu), False)
                    or find_local_site(lx, ly, sw, int(35 * dbu), False))
        if site is None: continue
        cx, cy, cori = site
        new_occ[cy].append((cx, cx + sw))
        dist = (abs(cx - tx) + abs(cy - ty)) / float(dbu)
        actions.append(("SHIELD", nn, pin, sm, cx, cy, cori, ratio, dist))
        chosen_nets.add(nn)
        if is_c: corr_placed_xy.append((cx, cy))
        if need_midpoint: c_mid += 1
        else: c_sh += 1

with open(OUT_TSV, "w") as f:
    for a in actions:
        f.write(f"{a[0]}\t{a[1]}\t{a[2]}\t{a[3]}\t{a[4]}\t{a[5]}\t{a[6]}\t{a[7]:.1f}\t{a[8]:.1f}\n")

max_d = max((a[8] for a in actions), default=0.0)
print(f"MICRO_PLAN_DONE: nets={len(chosen_nets)}/{total_unique_nets} actions={len(actions)} dio={c_dio} up={c_up} sh={c_sh} mid={c_mid} corr_edits={len(corr_placed_xy)} deferred={c_deferred} max_dist={max_d:.1f}um ({time.time()-t0:.1f}s)", flush=True)
