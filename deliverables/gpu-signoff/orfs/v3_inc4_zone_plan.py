#!/usr/bin/env python3
"""Zone-isolated, layer-aware antenna + DRC + hold-margin planner on timing-closed 5_8_inc4_routed.odb.
Processes ONE zone per round (never mixing hot_strip with outer!):
  Zone 0 (outer):     NOT in wide corridor (x in [900..2900], y in [650..1250]) -> up to MAX_OUTER (480) nets/round
  Zone 1 (warm_corr): in wide corridor, NOT in hot_strip (x in [1200..2700], y in [900..1160]) -> up to MAX_WARM (50), sep=15um
  Zone 2 (hot_strip): in hot_strip -> up to MAX_HOT (16), sep=40um (1 net per ~100um tile!)
Optional Round-1 extras (DO_INIT_FIX=1):
  - Waypoint buf_12 detours in wide open x=2040..2080 channel for the 3 macro-crossing DRC shorts + diode on INC1_sh_n_242
  - 6 local dlymetal6s2s_1 hold-margin boosters for real-SPEF hold < +0.10ns endpoints."""
import os, re, time
from collections import defaultdict
import odb

IN_ODB = os.environ["IN_ODB"]
IN_ANT = os.environ["IN_ANT"]
OUT_TSV = os.environ["OUT_TSV"]
OUT_META = os.environ["OUT_META"]
DO_INIT_FIX = os.environ.get("DO_INIT_FIX", "0") == "1"
SCALE = float(os.environ.get("BATCH_SCALE", "1.0"))

MAX_OUTER = max(40, int(480 * SCALE))
MAX_WARM  = max(8,  int(24 * SCALE))
MAX_HOT   = max(5,  int(14 * SCALE))
MAX_DEFER = max(1,  int(3 * SCALE))
SEP_WARM  = float(os.environ.get("SEP_WARM", "25.0"))
SEP_HOT   = float(os.environ.get("SEP_HOT", "45.0"))
DEFER_FILE = os.environ.get("DEFER_FILE", "")
deferred_set = set()
if DEFER_FILE and os.path.exists(DEFER_FILE):
    deferred_set = {l.strip() for l in open(DEFER_FILE) if l.strip()}

t0 = time.time()
db = odb.dbDatabase.create()
odb.read_db(db, IN_ODB)
block = db.getChip().getBlock()
dbu = block.getDbUnitsPerMicron()

CX0, CX1, CY0, CY1 = int(900 * dbu), int(2900 * dbu), int(650 * dbu), int(1250 * dbu)
HX0, HX1, HY0, HY1 = int(1200 * dbu), int(2700 * dbu), int(900 * dbu), int(1160 * dbu)

def in_box(x, y, x0, x1, y0, y1): return x0 <= x <= x1 and y0 <= y <= y1
def bbox_crosses(xs, ys, x0, x1, y0, y1):
    if not xs: return False
    return not (max(xs) < x0 or min(xs) > x1 or max(ys) < y0 or min(ys) > y1)

def find_inst_flex(name):
    i = block.findInst(name)
    if i is not None: return i
    return block.findInst(name.replace("[", r"\[").replace("]", r"\]"))

def pin_xy(inst, iterm):
    if inst.getMaster().getType() == "BLOCK" and iterm is not None:
        ok, x, y = iterm.getAvgXY()
        if ok: return x, y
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
            if ok: return x, y
    return None

# 1. Index rows, cell occupancy, and met1 wires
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
new_occ = defaultdict(list)

w_dio  = db.findMaster("sky130_fd_sc_hd__diode_2").getWidth()
w_b8   = db.findMaster("sky130_fd_sc_hd__buf_8").getWidth()
w_b12  = db.findMaster("sky130_fd_sc_hd__buf_12").getWidth()
w_b16  = db.findMaster("sky130_fd_sc_hd__buf_16").getWidth()
w_cb16 = db.findMaster("sky130_fd_sc_hd__clkbuf_16").getWidth()
w_h35  = db.findMaster("sky130_fd_sc_hd__dlymetal6s2s_1").getWidth()

def overlaps_any(iv_list, a, b):
    lo, hi = 0, len(iv_list)
    while lo < hi:
        mid = (lo + hi) // 2
        if iv_list[mid][1] <= a: lo = mid + 1
        else: hi = mid
    return lo < len(iv_list) and iv_list[lo][0] < b

def find_local_site(tx, ty, width, max_dist_dbu, require_m1_free=True, forbid_corr=False):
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
                        if forbid_corr and in_box(cx, ry, CX0, CX1, CY0, CY1): continue
                        if overlaps_any(iv_c, cx, cx + width): continue
                        if any(a < cx + width and b > cx for a, b in iv_n): continue
                        if require_m1_free and overlaps_any(iv_m, cx, cx + width): continue
                        dist = abs(cx - tx) + dy
                        if dist < best_dist:
                            best_dist = dist; best = (cx, ry, rori); found = True
                    if found: break
    return best

def reserve_site(tx, ty, width, forbid_corr=False, r1=20, r2=15, r3=40):
    site = (find_local_site(tx, ty, width, int(r1 * dbu), True, forbid_corr)
            or find_local_site(tx, ty, width, int(r2 * dbu), False, forbid_corr)
            or find_local_site(tx, ty, width, int(r3 * dbu), False, forbid_corr)
            or find_local_site(tx, ty, width, int(150 * dbu), False, False)
            or find_local_site(tx, ty, width, int(500 * dbu), False, False))
    if site is not None:
        new_occ[site[1]].append((site[0], site[0] + width))
    return site

# 2. Parse IN_ANT
txt = open(IN_ANT).read()
pin_viols = {}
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
                or_, oq, oc, ol, om = pin_viols[k]
                if prev > or_: pin_viols[k] = (prev, req, cur_c, cur_l, om or is_m12)
                elif is_m12 and not om: pin_viols[k] = (or_, oq, oc, ol, True)

# Classify into 4 zones (0=outer, 1=warm_corr, 2=hot_strip, 3=quarantined/deferred solved 1..3 at a time last!)
zones = {0: [], 1: [], 2: [], 3: []}
for (nn, pin), (ratio, req, cell, vlyr, has_m12) in pin_viols.items():
    net = block.findNet(nn)
    slash = pin.rfind("/")
    if net is None or net.isSpecial() or slash < 0: continue
    iname, pname = pin[:slash], pin[slash+1:]
    inst = block.findInst(iname)
    if inst is None: continue
    iterm = inst.findITerm(pname)
    if iterm is None or iterm.getNet() != net: continue
    lx, ly = pin_xy(inst, iterm)
    its_nb = [it for it in net.getITerms() if it.getInst().getMaster().getType() != "BLOCK"]
    nxs = [it.getInst().getLocation()[0] for it in its_nb]
    nys = [it.getInst().getLocation()[1] for it in its_nb]
    if nn in deferred_set:
        z = 3
    elif any(in_box(x, y, HX0, HX1, HY0, HY1) for x, y in zip(nxs, nys)) or bbox_crosses(nxs, nys, HX0, HX1, HY0, HY1):
        z = 2
    elif any(in_box(x, y, CX0, CX1, CY0, CY1) for x, y in zip(nxs, nys)) or bbox_crosses(nxs, nys, CX0, CX1, CY0, CY1):
        z = 1
    else:
        z = 0
    is_block = (inst.getMaster().getType() == "BLOCK")
    is_clk = (net.getSigType() == "CLOCK")
    is_bare = (not has_m12) and (req <= 500.0) and (ratio <= 2300.0)
    mname = inst.getMaster().getName()
    # Safe pure-outer upsize ONLY in Zone 0 when all other nets are short & outer!
    up_target = None
    if z == 0 and not is_block and not is_bare and not is_clk:
        safe_up = True
        for oit in inst.getITerms():
            onet = oit.getNet()
            if onet is None or onet.isSpecial() or onet.getName() == nn: continue
            oits = onet.getITerms()
            if len(oits) > 8: safe_up = False; break
            oxs = [x.getInst().getLocation()[0] for x in oits]
            oys = [x.getInst().getLocation()[1] for x in oits]
            if (max(oxs)-min(oxs)) + (max(oys)-min(oys)) > int(200*dbu) or bbox_crosses(oxs, oys, CX0, CX1, CY0, CY1):
                safe_up = False; break
        if safe_up:
            m_re = re.match(r"^(.*)_(\d+)$", mname)
            if m_re and "df" not in mname and "sdff" not in mname and "dlx" not in mname:
                base, sz = m_re.group(1), int(m_re.group(2))
                need_f = (ratio / max(400.0, req)) * 1.25
                for cand in [1, 2, 3, 4, 6, 8, 12, 16]:
                    if cand > sz and cand >= max(1, sz) * need_f and db.findMaster(f"{base}_{cand}") is not None:
                        up_target = f"{base}_{cand}"; break
    # Within a zone, prioritize bare diodes / upsizes before shields
    subp = 0 if is_bare else (1 if up_target else 2)
    zones[z].append((subp, -ratio, nn, pin, iname, lx, ly, is_bare, up_target, ratio, req, mname, is_clk))

for z in (0, 1, 2, 3): zones[z].sort()

# Pick the FIRST non-empty zone
active_z = next((z for z in (0, 1, 2, 3) if zones[z]), None)
actions = []
c_drc = c_hold = c_dio = c_up = c_sh = c_mid = c_sd = 0

# Optional Round 1: fix ONLY the 4 DRC shorts + 6 tight hold pins (super fast ~6 min DRC=0 checkpoint!)
INIT_ONLY = os.environ.get("INIT_ONLY", "0") == "1"
if INIT_ONLY:
    active_z = 1  # use met3/met4=0.0 for clean corridor-edge detours
if DO_INIT_FIX:
    # 3 macro-crossing DRC shorts -> waypoint buf_12 in wide open x=2040..2080, y=1320 channel
    detours = [
        ("ant_sh_n_763",   "ant_sh_762/A",   2040, 1320),
        ("INC1_sh_n_4646", "INC1_sh_4645/A", 2060, 1320),
        ("net92844",       "ALL_SOUTH",      2080, 1320),
    ]
    for nn, target_pin, wx_um, wy_um in detours:
        site = reserve_site(int(wx_um * dbu), int(wy_um * dbu), w_b12, False, 30, 30, 60)
        if site is not None:
            actions.append(("DETOUR", nn, target_pin, "sky130_fd_sc_hd__buf_12", site[0], site[1], site[2], 0.0, 0.0))
            dsite = reserve_site(site[0], site[1], w_dio, False, 15, 15, 30)
            if dsite is not None:
                actions.append(("DIODE", nn, target_pin, "sky130_fd_sc_hd__diode_2", dsite[0], dsite[1], dsite[2], 0.0, 0.0))
            c_drc += 1
    # 4th DRC short: nudge INC1_sh_n_242 by adding 1 local diode_2 on it so incremental GRT re-routes it cleanly!
    n242 = block.findNet("INC1_sh_n_242")
    if n242 is not None:
        dsite = reserve_site(int(2130 * dbu), int(1126 * dbu), w_dio, False, 20, 20, 40)
        if dsite is not None:
            actions.append(("DIODE", "INC1_sh_n_242", "drcfix", "sky130_fd_sc_hd__diode_2", dsite[0], dsite[1], dsite[2], 0.0, 0.0))
            c_drc += 1

    # 6 tightest real-SPEF hold endpoints (< +0.10ns, all setup >= +3.2ns!)
    hold_pins = [
        r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.reg_s0.g_pipe.genblk1.g_partial_reset.pipe_free\[17\]$_DFFE_PN_/D",
        r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.cache_mshr.mshr_store.g_no_asic.g_sync.genblk1.g_auto.g_write_first.g_no_wren.ram\[13\]\[29\]$_DFFE_PP_/D",
        r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.mem_req_queue.g_depth_n.g_out_reg.data_out_r\[205\]$_DFFE_PP_/D",
        r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.mem_req_queue.g_depth_n.g_out_reg.data_out_r\[201\]$_DFFE_PP_/D",
        r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.reg_s0.g_pipe.genblk1.g_partial_reset.pipe_free\[54\]$_DFFE_PN_/D",
        r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.mem_req_queue.g_depth_n.g_out_reg.data_out_r\[204\]$_DFFE_PP_/D",
    ]
    for hpin in hold_pins:
        iname, pname = hpin.rsplit("/", 1)
        inst = find_inst_flex(iname)
        if inst is None: continue
        it = inst.findITerm(pname)
        if it is None or it.getNet() is None: continue
        lx, ly = inst.getLocation()
        site = reserve_site(lx, ly, w_h35, False, 20, 15, 35)
        if site is not None:
            actions.append(("SHIELD", it.getNet().getName(), f"{inst.getName()}/{pname}", "sky130_fd_sc_hd__dlymetal6s2s_1", site[0], site[1], site[2], 0.0, (abs(site[0]-lx)+abs(site[1]-ly))/float(dbu)))
            c_hold += 1

chosen_nets = set()
dioded_nets = set()
upsized_insts = set()
placed_xy = []

if active_z is not None and not INIT_ONLY:
    z_items = zones[active_z]
    z_unique = len(set(x[2] for x in z_items))
    max_n = MAX_OUTER if active_z == 0 else (MAX_WARM if active_z == 1 else (MAX_HOT if active_z == 2 else MAX_DEFER))
    sep_um = 0.0 if active_z in (0, 3) else (SEP_WARM if active_z == 1 else SEP_HOT)
    if z_unique <= max_n: sep_um = 0.0
    sep_dbu = int(sep_um * dbu)
    forbid_corr = (active_z == 0)

    for subp, _, nn, pin, iname, lx, ly, is_bare, up_target, ratio, req, mname, is_clk in z_items:
        if len(chosen_nets) >= max_n and nn not in chosen_nets: continue
        if sep_dbu > 0 and any(abs(lx - px) + abs(ly - py) < sep_dbu for px, py in placed_xy):
            continue
        inst = block.findInst(iname)
        if is_bare and active_z != 3:
            if nn in dioded_nets: continue
            site = reserve_site(lx, ly, w_dio, forbid_corr, 20, 15, 35)
            if site is None: continue
            dist = (abs(site[0] - lx) + abs(site[1] - ly)) / float(dbu)
            actions.append(("DIODE", nn, pin, "sky130_fd_sc_hd__diode_2", site[0], site[1], site[2], ratio, dist))
            chosen_nets.add(nn); dioded_nets.add(nn); placed_xy.append((site[0], site[1])); c_dio += 1
        elif up_target is not None and iname not in upsized_insts:
            actions.append(("UPSIZE", nn, pin, up_target, lx, ly, inst.getOrient(), ratio, 0.0))
            upsized_insts.add(iname); chosen_nets.add(nn); placed_xy.append((lx, ly)); c_up += 1
        else:
            if is_clk: sm, sw = "sky130_fd_sc_hd__clkbuf_16", w_cb16
            elif ratio > 4500.0: sm, sw = "sky130_fd_sc_hd__buf_16", w_b16
            elif ratio > 1400.0: sm, sw = "sky130_fd_sc_hd__buf_12", w_b12
            else: sm, sw = "sky130_fd_sc_hd__buf_8", w_b8
            # In Zone 3 (quarantined corner nets like net105825), force midpoint routing cleanly north of slice[1]!
            need_mid = (active_z == 3 and not is_clk) or ((not is_clk) and ("buf_16" in mname or "buf_12" in mname or "buf_8" in mname or ratio > 10000.0))
            tx, ty = lx, ly
            if need_mid:
                dxy = driver_xy(block.findNet(nn))
                if dxy is not None:
                    tx, ty = (dxy[0] + lx) // 2, (dxy[1] + ly) // 2
                    # If midpoint falls inside slice[1] macro (x in 2140..2690, y in 1120..1525), route NORTH at y=1550!
                    if 2130 * dbu <= tx <= 2700 * dbu and 1110 * dbu <= ty <= 1530 * dbu:
                        ty = int(1550 * dbu)
            site = reserve_site(tx, ty, sw, forbid_corr, 60 if need_mid else 20, 80 if need_mid else 15, 120 if need_mid else 35)
            if site is None: continue
            dist = (abs(site[0] - tx) + abs(site[1] - ty)) / float(dbu)
            actions.append(("SHIELD", nn, pin, sm, site[0], site[1], site[2], ratio, dist))
            chosen_nets.add(nn); placed_xy.append((site[0], site[1]))
            if need_mid: c_mid += 1
            else: c_sh += 1
            if req <= 500.0 and ratio > 1200.0 and nn not in dioded_nets:
                dsite = reserve_site(site[0], site[1], w_dio, forbid_corr, 15, 15, 30)
                if dsite is not None:
                    actions.append(("DIODE", nn, pin, "sky130_fd_sc_hd__diode_2", dsite[0], dsite[1], dsite[2], ratio, 0.0))
                    dioded_nets.add(nn); c_sd += 1

with open(OUT_TSV, "w") as f:
    for a in actions:
        f.write(f"{a[0]}\t{a[1]}\t{a[2]}\t{a[3]}\t{a[4]}\t{a[5]}\t{a[6]}\t{a[7]:.1f}\t{a[8]:.1f}\n")

with open(OUT_META, "w") as f:
    f.write(f"ACTIVE_ZONE={active_z if active_z is not None else -1}\n")
    f.write(f"Z0_LEFT={len(set(x[2] for x in zones[0]))}\n")
    f.write(f"Z1_LEFT={len(set(x[2] for x in zones[1]))}\n")
    f.write(f"Z2_LEFT={len(set(x[2] for x in zones[2]))}\n")
    f.write(f"Z3_LEFT={len(set(x[2] for x in zones[3]))}\n")

print(f"ZONE_PLAN z={active_z} (z0={len(set(x[2] for x in zones[0]))} z1={len(set(x[2] for x in zones[1]))} z2={len(set(x[2] for x in zones[2]))} z3={len(set(x[2] for x in zones[3]))}) chosen={len(chosen_nets)} drc={c_drc} hold={c_hold} dio={c_dio} up={c_up} sh={c_sh} mid={c_mid} sd={c_sd} ({time.time()-t0:.1f}s)", flush=True)
