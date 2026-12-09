#!/usr/bin/env python3
"""Insert 100% DRC-clean physical metal-layer antenna jumpers (met1->met2, met2->met3, met3->met4)
directly into already-routed DRC=0 dbWires via dbWireDecoder/dbWireEncoder.
- Exact SKY130HD directional via-enclosure pads & exact DRC spacing halos
- Atomic T-junction sub-span splitting + multi-cut support per segment (topological cutset around every pin)
- Zero new cells, zero global_route, zero corridor wire ripup, zero timing impact!
Always verified afterwards by OpenROAD check_antennas + detailed_route DRC check."""
import os, re, time
from collections import defaultdict, deque
import odb

IN_ODB  = os.environ["IN_ODB"]
IN_ANT  = os.environ["IN_ANT"]
OUT_ODB = os.environ["OUT_ODB"]
ALLOW_TIER2 = os.environ.get("ALLOW_TIER2", "0") == "1"

t0 = time.time()
db = odb.dbDatabase.create()
odb.read_db(db, IN_ODB)
block = db.getChip().getBlock()
tech  = db.getTech()
dbu   = block.getDbUnitsPerMicron()

# Exact SKY130HD rules & directional via boxes:
#   M1M2_PR   (horiz met1): met1 ±160x130, met2 ±130x160, via  ±75
#   M1M2_PR_R (vert  met1): met1 ±130x160, met2 ±160x130, via  ±75
#   M2M3_PR_R (horiz met2): met2 ±185x140, met3 ±165x165, via2 ±100
#   M2M3_PR   (vert  met2): met2 ±140x185, met3 ±165x165, via2 ±100
#   M3M4_PR   (horiz met3): met3 ±190x160, met4 ±165x165, via3 ±100
#   M3M4_PR_R (vert  met3): met3 ±160x190, met4 ±165x165, via3 ±100
# Exact SKY130HD min spacing: met1=140, via=170, met2=140, via2=200, met3=300, via3=200, met4=300
# Exact SKY130HD min area:    met1=83000, met2=67600, met3=240000, met4=240000
L_CFG = {
    "met1": dict(
        lo="met1", up="met2", via_l="via",
        via_h=tech.findVia("M1M2_PR"),   lo_hx=160, lo_hy=130, hi_hx=130, hi_hy=160,
        via_v=tech.findVia("M1M2_PR_R"), lo_vx=130, lo_vy=160, hi_vx=160, hi_vy=130,
        cut_h=75,  sp_lo=145, sp_via=175, sp_up=145, gap=600, min_stub=500, step=170,
    ),
    "met2": dict(
        lo="met2", up="met3", via_l="via2",
        via_h=tech.findVia("M2M3_PR_R"), lo_hx=185, lo_hy=140, hi_hx=165, hi_hy=165,
        via_v=tech.findVia("M2M3_PR"),   lo_vx=140, lo_vy=185, hi_vx=165, hi_vy=165,
        cut_h=100, sp_lo=145, sp_via=205, sp_up=305, gap=720, min_stub=540, step=170,
    ),
    "met3": dict(
        lo="met3", up="met4", via_l="via3",
        via_h=tech.findVia("M3M4_PR"),   lo_hx=190, lo_hy=160, hi_hx=165, hi_hy=165,
        via_v=tech.findVia("M3M4_PR_R"), lo_vx=160, lo_vy=190, hi_vx=165, hi_vy=165,
        cut_h=100, sp_lo=305, sp_via=205, sp_up=305, gap=720, min_stub=700, step=170,
    ),
}
L_CFG_T2 = {
    "met1": dict(
        lo="met1", up="met2", via_l="via",
        via_h=tech.findVia("M1M2_PR"),   lo_hx=160, lo_hy=130, hi_hx=130, hi_hy=160,
        via_v=tech.findVia("M1M2_PR_R"), lo_vx=130, lo_vy=160, hi_vx=160, hi_vy=130,
        cut_h=75,  sp_lo=140, sp_via=170, sp_up=140, gap=560, min_stub=480, step=50,
    ),
    "met2": dict(
        lo="met2", up="met3", via_l="via2",
        via_h=tech.findVia("M2M3_PR_R"), lo_hx=185, lo_hy=140, hi_hx=165, hi_hy=165,
        via_v=tech.findVia("M2M3_PR"),   lo_vx=140, lo_vy=185, hi_vx=165, hi_vy=165,
        cut_h=100, sp_lo=140, sp_via=200, sp_up=300, gap=700, min_stub=510, step=50,
    ),
    "met3": dict(
        lo="met3", up="met4", via_l="via3",
        via_h=tech.findVia("M3M4_PR"),   lo_hx=190, lo_hy=160, hi_hx=165, hi_hy=165,
        via_v=tech.findVia("M3M4_PR_R"), lo_vx=160, lo_vy=190, hi_vx=165, hi_vy=165,
        cut_h=100, sp_lo=300, sp_via=200, sp_up=300, gap=700, min_stub=685, step=50,
    ),
}
L_ORDER = {"li1": 0, "mcon": 0, "met1": 1, "via": 1, "met2": 2, "via2": 2, "met3": 3, "via3": 3, "met4": 4}

# 1. Parse IN_ANT -> net -> list of (pin_name, viol_layer, ratio)
txt = open(IN_ANT).read()
targets = defaultdict(list)
for blk in re.split(r"^Net: ", txt, flags=re.M)[1:]:
    nn = blk.splitlines()[0].strip()
    cur_p = ""; cur_l = ""; prev = 0.0
    seen = set()
    for l in blk.splitlines():
        mp = re.match(r"^\s+Pin:\s+(\S+)\s+\((\S+)\)", l)
        if mp: cur_p = mp.group(1)
        ml = re.match(r"^\s+Layer:\s+(\S+)", l)
        if ml: cur_l = ml.group(1)
        mv = re.match(r"^\s+Partial area ratio:\s+([0-9.]+)", l)
        if mv: prev = float(mv.group(1))
        if "(VIOLATED)" in l and cur_p and cur_l in L_CFG:
            if (cur_p, cur_l) not in seen:
                seen.add((cur_p, cur_l))
                targets[nn].append((cur_p, cur_l, prev))

print(f"JUMPER_INIT: {len(targets)} nets with met1/met2/met3 violations ({time.time()-t0:.1f}s)", flush=True)
if not targets:
    odb.write_db(db, OUT_ODB)
    raise SystemExit(0)

# Compute exact ROI of target net wires (+30um) and tight met1 ROI
roi_x0, roi_y0, roi_x1, roi_y1 = 10**9, 10**9, -10**9, -10**9
m1_x0, m1_y0, m1_x1, m1_y1 = 10**9, 10**9, -10**9, -10**9
target_net_objs = {}
pitr0 = odb.dbWirePathItr(); path0 = odb.dbWirePath(); ps0 = odb.dbWirePathShape()
for nn, plist in targets.items():
    n = block.findNet(nn)
    if n is None or n.getWire() is None: continue
    target_net_objs[nn] = n
    has_m1 = any(vl == "met1" for _, vl, _ in plist)
    pitr0.begin(n.getWire())
    while pitr0.getNextPath(path0):
        while pitr0.getNextShape(ps0):
            s = ps0.shape
            roi_x0 = min(roi_x0, s.xMin()); roi_y0 = min(roi_y0, s.yMin())
            roi_x1 = max(roi_x1, s.xMax()); roi_y1 = max(roi_y1, s.yMax())
            if has_m1:
                m1_x0 = min(m1_x0, s.xMin()); m1_y0 = min(m1_y0, s.yMin())
                m1_x1 = max(m1_x1, s.xMax()); m1_y1 = max(m1_y1, s.yMax())
pad_roi = int(30 * dbu)
roi_x0 -= pad_roi; roi_y0 -= pad_roi; roi_x1 += pad_roi; roi_y1 += pad_roi
m1_pad = int(10 * dbu)
m1_x0 -= m1_pad; m1_y0 -= m1_pad; m1_x1 += m1_pad; m1_y1 += m1_pad
print(f"ROI: ({roi_x0/dbu:.0f},{roi_y0/dbu:.0f})-({roi_x1/dbu:.0f},{roi_y1/dbu:.0f})", flush=True)

# 2. Build 2D spatial obstacle grid (4um buckets)
CELL = 4000
obs = {l: defaultdict(list) for l in ("met1", "via", "met2", "via2", "met3", "via3", "met4")}

def add_box(lyr, x0, y0, x1, y1, tag):
    if lyr not in obs: return
    if x1 < roi_x0 or x0 > roi_x1 or y1 < roi_y0 or y0 > roi_y1: return
    g = obs[lyr]
    entry = (x0, y0, x1, y1, tag)
    for bx in range(x0 // CELL, x1 // CELL + 1):
        for by in range(y0 // CELL, y1 // CELL + 1):
            g[(bx, by)].append(entry)

def has_conflict(lyr, x0, y0, x1, y1, allow_tag=None):
    g = obs[lyr]
    for bx in range(x0 // CELL, x1 // CELL + 1):
        for by in range(y0 // CELL, y1 // CELL + 1):
            for ox0, oy0, ox1, oy1, tag in g.get((bx, by), ()):
                if tag == allow_tag: continue
                if ox0 < x1 and ox1 > x0 and oy0 < y1 and oy1 > y0:
                    return True
    return False

# 2a. All signal net wires & vias (+RECT patches!)
pitr = odb.dbWirePathItr(); path = odb.dbWirePath(); ps = odb.dbWirePathShape()
detour_pad = int(300 * dbu)
for net in block.getNets():
    if net.isSpecial(): continue
    w = net.getWire()
    if w is None: continue
    bb = net.getTermBBox()
    if bb.xMax() + detour_pad < roi_x0 or bb.xMin() - detour_pad > roi_x1 or \
       bb.yMax() + detour_pad < roi_y0 or bb.yMin() - detour_pad > roi_y1:
        continue
    nid = net.getId()
    pitr.begin(w)
    while pitr.getNextPath(path):
        while pitr.getNextShape(ps):
            s = ps.shape
            if s.isVia():
                tv = s.getTechVia()
                if tv is not None:
                    vx, vy = s.getViaXY()
                    for vb in tv.getBoxes():
                        ln = vb.getTechLayer().getName()
                        if ln in obs:
                            add_box(ln, vx + vb.xMin(), vy + vb.yMin(), vx + vb.xMax(), vy + vb.yMax(), nid)
            elif ps.layer is not None:
                ln = ps.layer.getName()
                if ln in obs:
                    add_box(ln, s.xMin(), s.yMin(), s.xMax(), s.yMax(), nid)

# 2b. Special nets (VDD/VSS)
for net in block.getNets():
    if not net.isSpecial(): continue
    for sw in net.getSWires():
        for bx in sw.getWires():
            if bx.isVia():
                tv = bx.getTechVia()
                if tv is not None:
                    vx, vy = bx.getViaXY()
                    for vb in tv.getBoxes():
                        ln = vb.getTechLayer().getName()
                        if ln in obs:
                            add_box(ln, vx + vb.xMin(), vy + vb.yMin(), vx + vb.xMax(), vy + vb.yMax(), -1)
            else:
                ly = bx.getTechLayer()
                if ly is not None and ly.getName() in obs:
                    add_box(ly.getName(), bx.xMin(), bx.yMin(), bx.xMax(), bx.yMax(), -1)

# 2c. Macro obstructions, macro pins, and stdcell met1 pins
def xform_box(bx0, by0, bx1, by1, orient, x0, y0, x1, y1):
    if orient == "R0":    return bx0 + x0, by0 + y0, bx0 + x1, by0 + y1
    if orient == "MY":    return bx1 - x1, by0 + y0, bx1 - x0, by0 + y1
    if orient == "MX":    return bx0 + x0, by1 - y1, bx0 + x1, by1 - y0
    if orient == "R180":  return bx1 - x1, by1 - y1, bx1 - x0, by1 - y0
    if orient == "R90":   return bx1 - y1, by0 + x0, bx1 - y0, by0 + x1
    if orient == "R270":  return bx0 + y0, by1 - x1, bx0 + y1, by1 - x0
    if orient == "MXR90": return bx0 + y0, by0 + x0, bx0 + y1, by0 + x1
    return bx1 - y1, by1 - x1, bx1 - y0, by1 - x0

master_blk_cache = {}
master_m1_cache = {}
for inst in block.getInsts():
    ibb = inst.getBBox()
    bx0, by0, bx1, by1 = ibb.xMin(), ibb.yMin(), ibb.xMax(), ibb.yMax()
    if bx1 < roi_x0 or bx0 > roi_x1 or by1 < roi_y0 or by0 > roi_y1:
        continue
    m = inst.getMaster()
    ori = inst.getOrient()
    if not isinstance(ori, str): ori = ori.getString()
    mid = m.getId()
    if m.getType() == "BLOCK":
        boxes = master_blk_cache.get(mid)
        if boxes is None:
            boxes = []
            for ob in m.getObstructions():
                ly = ob.getTechLayer()
                if ly is not None and ly.getName() in obs:
                    boxes.append((ly.getName(), ob.xMin(), ob.yMin(), ob.xMax(), ob.yMax()))
            for mt in m.getMTerms():
                for mp in mt.getMPins():
                    for g in mp.getGeometry():
                        ly = g.getTechLayer()
                        if ly is not None and ly.getName() in obs:
                            boxes.append((ly.getName(), g.xMin(), g.yMin(), g.xMax(), g.yMax()))
            master_blk_cache[mid] = boxes
        for ln, x0, y0, x1, y1 in boxes:
            tx0, ty0, tx1, ty1 = xform_box(bx0, by0, bx1, by1, ori, x0, y0, x1, y1)
            add_box(ln, tx0, ty0, tx1, ty1, -2)
    else:
        if bx1 < m1_x0 or bx0 > m1_x1 or by1 < m1_y0 or by0 > m1_y1:
            continue
        boxes = master_m1_cache.get(mid)
        if boxes is None:
            boxes = []
            for ob in m.getObstructions():
                ly = ob.getTechLayer()
                if ly is not None and ly.getName() == "met1":
                    boxes.append((ob.xMin(), ob.yMin(), ob.xMax(), ob.yMax()))
            for mt in m.getMTerms():
                for mp in mt.getMPins():
                    for g in mp.getGeometry():
                        ly = g.getTechLayer()
                        if ly is not None and ly.getName() == "met1":
                            boxes.append((g.xMin(), g.yMin(), g.xMax(), g.yMax()))
            master_m1_cache[mid] = boxes
        for x0, y0, x1, y1 in boxes:
            tx0, ty0, tx1, ty1 = xform_box(bx0, by0, bx1, by1, ori, x0, y0, x1, y1)
            add_box("met1", tx0, ty0, tx1, ty1, -3)

print(f"OBSTACLE_INDEX_BUILT ({time.time()-t0:.1f}s)", flush=True)

# 3. Decode dbWire cleanly (including exact RECT deltas via wire.getData(jid..jid+3)!)
def decode_wire(wire):
    dec = odb.dbWireDecoder()
    dec.begin(wire)
    paths = []
    cur = None
    has_unsupported = False
    while True:
        op = dec.next()
        if op == odb.dbWireDecoder.END_DECODE: break
        if op == odb.dbWireDecoder.PATH:
            cur = dict(layer=dec.getLayer(), wtype=dec.getWireType(), items=[])
            paths.append(cur)
        elif op == odb.dbWireDecoder.POINT:
            x, y = dec.getPoint()
            cur["items"].append(("PT", x, y))
        elif op == odb.dbWireDecoder.POINT_EXT:
            x, y, ext = dec.getPoint_ext()
            cur["items"].append(("PTE", x, y, ext))
        elif op == odb.dbWireDecoder.TECH_VIA:
            cur["items"].append(("TVIA", dec.getTechVia()))
        elif op == odb.dbWireDecoder.VIA:
            cur["items"].append(("VIA", dec.getVia()))
        elif op == odb.dbWireDecoder.RECT:
            jid = dec.getJunctionId()
            cur["items"].append(("RECT", wire.getData(jid), wire.getData(jid+1), wire.getData(jid+2), wire.getData(jid+3)))
        elif op in (odb.dbWireDecoder.ITERM, odb.dbWireDecoder.BTERM, odb.dbWireDecoder.RULE):
            pass
        else:
            has_unsupported = True
    return paths, has_unsupported

def extract_elements(paths):
    segs = []   # (pi, ii, layer_name, x0, y0, x1, y1)
    vias = []   # (x, y, bot_layer, top_layer)
    rects = []  # (layer_name, x0, y0, x1, y1)
    for pi, p in enumerate(paths):
        lyr = p["layer"]
        prev_xy = None
        for ii, it in enumerate(p["items"]):
            k = it[0]
            if k in ("PT", "PTE"):
                x, y = it[1], it[2]
                if prev_xy is not None and (x != prev_xy[0] or y != prev_xy[1]):
                    segs.append((pi, ii, lyr.getName(), prev_xy[0], prev_xy[1], x, y))
                prev_xy = (x, y)
            elif k in ("TVIA", "VIA"):
                v = it[1]
                bl, tl = v.getBottomLayer(), v.getTopLayer()
                if prev_xy is not None:
                    vias.append((prev_xy[0], prev_xy[1], bl.getName(), tl.getName()))
                lyr = tl if lyr == bl else bl
            elif k == "RECT" and prev_xy is not None:
                rects.append((lyr.getName(), prev_xy[0] + it[1], prev_xy[1] + it[2], prev_xy[0] + it[3], prev_xy[1] + it[4]))
    return segs, vias, rects

def check_jumper_window(cfg, is_horiz, pa_x, pa_y, pb_x, pb_y, nid, parent_box, own_segs_L, own_vias_L, own_rects_L, prev_cuts):
    lo = cfg["lo"]; up = cfg["up"]; vl = cfg["via_l"]
    cut_h = cfg["cut_h"]
    sp_lo = cfg["sp_lo"]; sp_via = cfg["sp_via"]; sp_up = cfg["sp_up"]
    if is_horiz:
        lo_x, lo_y = cfg["lo_hx"], cfg["lo_hy"]
        hi_x, hi_y = cfg["hi_hx"], cfg["hi_hy"]
    else:
        lo_x, lo_y = cfg["lo_vx"], cfg["lo_vy"]
        hi_x, hi_y = cfg["hi_vx"], cfg["hi_vy"]

    # 0) Must not overlap or leave a min-area-violating tiny island against any existing cut on the same segment!
    ms = cfg["min_stub"]
    for c_pax, c_pay, c_pbx, c_pby, _, _ in prev_cuts:
        if is_horiz:
            a1, b1 = min(pa_x, pb_x), max(pa_x, pb_x)
            a2, b2 = min(c_pax, c_pbx), max(c_pax, c_pbx)
            if not (b1 + ms <= a2 or b2 + ms <= a1):
                return False
        else:
            a1, b1 = min(pa_y, pb_y), max(pa_y, pb_y)
            a2, b2 = min(c_pay, c_pby), max(c_pay, c_pby)
            if not (b1 + ms <= a2 or b2 + ms <= a1):
                return False

    # 1) Upper metal bridge box + exact directional spacing halo (must not touch ANY net including self!)
    ux0 = min(pa_x, pb_x) - hi_x - sp_up
    uy0 = min(pa_y, pb_y) - hi_y - sp_up
    ux1 = max(pa_x, pb_x) + hi_x + sp_up
    uy1 = max(pa_y, pb_y) + hi_y + sp_up
    if has_conflict(up, ux0, uy0, ux1, uy1, allow_tag=None):
        return False

    # 2) Via cut boxes at pa and pb + exact spacing halo (must not touch ANY via including self!)
    for vx, vy in ((pa_x, pa_y), (pb_x, pb_y)):
        if has_conflict(vl, vx - cut_h - sp_via, vy - cut_h - sp_via, vx + cut_h + sp_via, vy + cut_h + sp_via, allow_tag=None):
            return False

    # 3) Lower metal via-enclosure pads at pa and pb (exact directional pads! Never collides with adjacent tracks!)
    for vx, vy in ((pa_x, pa_y), (pb_x, pb_y)):
        if has_conflict(lo, vx - lo_x - sp_lo, vy - lo_y - sp_lo, vx + lo_x + sp_lo, vy + lo_y + sp_lo, allow_tag=nid):
            return False

    # 4) Never violate same-net spacing OR cross ANY other segment, via, or RECT patch of the SAME net on lo!
    gx0 = min(pa_x, pb_x) - lo_x - sp_lo - 10
    gy0 = min(pa_y, pb_y) - lo_y - sp_lo - 10
    gx1 = max(pa_x, pb_x) + lo_x + sp_lo + 10
    gy1 = max(pa_y, pb_y) + lo_y + sp_lo + 10
    for ox0, oy0, ox1, oy1 in own_segs_L:
        if (ox0, oy0, ox1, oy1) == parent_box:
            continue
        if ox0 < gx1 and ox1 > gx0 and oy0 < gy1 and oy1 > gy0:
            return False
    for vx, vy in own_vias_L:
        if gx0 < vx + lo_x and vx - lo_x < gx1 and gy0 < vy + lo_y and vy - lo_y < gy1:
            return False
    for rx0, ry0, rx1, ry1 in own_rects_L:
        if rx0 < gx1 and rx1 > gx0 and ry0 < gy1 and ry1 > gy0:
            return False
    return True

def find_clean_cut_on_span(cfg, sx0, sy0, sx1, sy1, near_xy, nid, parent_box, own_segs_L, own_vias_L, own_rects_L, prev_cuts):
    """Find closest 100% obstacle-free cut [pa, pb] on unbranched atomic span (sx0,sy0)->(sx1,sy1) near near_xy."""
    gap = cfg["gap"]; ms = cfg["min_stub"]; step = cfg["step"]
    is_horiz = (sy0 == sy1)
    if is_horiz:
        a, b = (sx0, sx1) if sx0 < sx1 else (sx1, sx0)
        if b - a < gap + 2 * ms: return None
        cands = list(range(a + ms, b - ms - gap + 1, step))
        if near_xy is not None:
            cands.sort(key=lambda cx: abs((cx + gap // 2) - near_xy[0]))
        for cx in cands:
            pa_x, pb_x = cx, cx + gap
            if check_jumper_window(cfg, True, pa_x, sy0, pb_x, sy0, nid, parent_box, own_segs_L, own_vias_L, own_rects_L, prev_cuts):
                return (pa_x, sy0, pb_x, sy0)
    else:
        a, b = (sy0, sy1) if sy0 < sy1 else (sy1, sy0)
        if b - a < gap + 2 * ms: return None
        cands = list(range(a + ms, b - ms - gap + 1, step))
        if near_xy is not None:
            cands.sort(key=lambda cy: abs((cy + gap // 2) - near_xy[1]))
        for cy in cands:
            pa_y, pb_y = cy, cy + gap
            if check_jumper_window(cfg, False, sx0, pa_y, sx0, pb_y, nid, parent_box, own_segs_L, own_vias_L, own_rects_L, prev_cuts):
                return (sx0, pa_y, sx0, pb_y)
    return None

def get_pin_bbox(pin_str):
    slash = pin_str.rfind("/")
    if slash < 0: return None
    inst = block.findInst(pin_str[:slash])
    if inst is None:
        inst = block.findInst(pin_str[:slash].replace(r"\[", "[").replace(r"\]", "]"))
    if inst is None: return None
    it = inst.findITerm(pin_str[slash+1:])
    if it is None: return None
    bb = it.getBBox()
    return (bb.xMin(), bb.yMin(), bb.xMax(), bb.yMax())

def reserve_jumper(cfg, is_horiz, pa_x, pa_y, pb_x, pb_y, nid):
    if is_horiz:
        lo_x, lo_y = cfg["lo_hx"], cfg["lo_hy"]
        hi_x, hi_y = cfg["hi_hx"], cfg["hi_hy"]
    else:
        lo_x, lo_y = cfg["lo_vx"], cfg["lo_vy"]
        hi_x, hi_y = cfg["hi_vx"], cfg["hi_vy"]
    add_box(cfg["up"], min(pa_x, pb_x) - hi_x, min(pa_y, pb_y) - hi_y,
            max(pa_x, pb_x) + hi_x, max(pa_y, pb_y) + hi_y, nid)
    for vx, vy in ((pa_x, pa_y), (pb_x, pb_y)):
        add_box(cfg["via_l"], vx - cfg["cut_h"], vy - cfg["cut_h"], vx + cfg["cut_h"], vy + cfg["cut_h"], nid)
        add_box(cfg["lo"], vx - lo_x, vy - lo_y, vx + lo_x, vy + lo_y, nid)

# 4. Process every target net with met1/met2/met3 violations!
nets_modified = 0
total_jumpers = 0
skipped_unsupported = 0
missed_pins = 0

for nn, plist in targets.items():
    net = target_net_objs.get(nn)
    if net is None: continue
    wire = net.getWire()
    paths, unsup = decode_wire(wire)
    if unsup:
        skipped_unsupported += 1
        continue
    segs, vias, rects = extract_elements(paths)
    nid = net.getId()

    # Collect per-layer own geometry & junction points for atomic span splitting
    own_segs_by_lyr = defaultdict(list)
    own_vias_by_lyr = defaultdict(list)
    own_rects_by_lyr = defaultdict(list)
    pts_by_lyr = defaultdict(set)
    parent_seg_meta = {}  # (pi, ii) -> (x0, y0, x1, y1, parent_box)
    for idx, (pi, ii, lyr, x0, y0, x1, y1) in enumerate(segs):
        pbox = (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
        own_segs_by_lyr[lyr].append(pbox)
        pts_by_lyr[lyr].add((x0, y0)); pts_by_lyr[lyr].add((x1, y1))
        parent_seg_meta[(pi, ii)] = (x0, y0, x1, y1, pbox)
    for vx, vy, bl, tl in vias:
        own_vias_by_lyr[bl].append((vx, vy)); pts_by_lyr[bl].add((vx, vy))
        own_vias_by_lyr[tl].append((vx, vy)); pts_by_lyr[tl].add((vx, vy))
    for rl, rx0, ry0, rx1, ry1 in rects:
        own_rects_by_lyr[rl].append((min(rx0, rx1), min(ry0, ry1), max(rx0, rx1), max(ry0, ry1)))

    # Split every segment at all interior T-junction / via points -> atomic unbranched spans!
    # spans[span_id] = (pi, ii, lyr, sx0, sy0, sx1, sy1)
    spans = []
    adj = defaultdict(list)  # (lyr, x, y) -> [(nxt_node, span_id_or_-1)]
    for pi, ii, lyr, x0, y0, x1, y1 in segs:
        is_h = (y0 == y1)
        mx0, mx1 = min(x0, x1), max(x0, x1)
        my0, my1 = min(y0, y1), max(y0, y1)
        split_pts = [(x0, y0), (x1, y1)]
        for px, py in pts_by_lyr[lyr]:
            if (px, py) in ((x0, y0), (x1, y1)): continue
            if is_h and py == y0 and mx0 < px < mx1:
                split_pts.append((px, py))
            elif (not is_h) and px == x0 and my0 < py < my1:
                split_pts.append((px, py))
        if is_h:
            split_pts.sort(key=lambda pt: pt[0] if x0 < x1 else -pt[0])
        else:
            split_pts.sort(key=lambda pt: pt[1] if y0 < y1 else -pt[1])
        for a, b in zip(split_pts, split_pts[1:]):
            if a == b: continue
            sid = len(spans)
            spans.append((pi, ii, lyr, a[0], a[1], b[0], b[1]))
            u = (lyr, a[0], a[1]); v = (lyr, b[0], b[1])
            adj[u].append((v, sid)); adj[v].append((u, sid))
    for vx, vy, bl, tl in vias:
        adj[(bl, vx, vy)].append(((tl, vx, vy), -1))
        adj[(tl, vx, vy)].append(((bl, vx, vy), -1))

    # cuts_on_seg[(pi, ii)] = list of (pa_x, pa_y, pb_x, pb_y, vobj, cfg)
    cuts_on_seg = defaultdict(list)
    cut_span_ids = set()

    for pin_str, vlyr, ratio in plist:
        cfg = L_CFG[vlyr]
        pbb = get_pin_bbox(pin_str)
        if pbb is None: missed_pins += 1; continue
        pxc, pyc = (pbb[0] + pbb[2]) // 2, (pbb[1] + pbb[3]) // 2
        vmax = L_ORDER[vlyr]

        # Starting nodes on layers <= vlyr within 1.0um of pin bbox
        starts = []
        for node in adj:
            nlyr, nx, ny = node
            if L_ORDER.get(nlyr, 99) <= vmax:
                if pbb[0] - 1000 <= nx <= pbb[2] + 1000 and pbb[1] - 1000 <= ny <= pbb[3] + 1000:
                    starts.append(node)
        if not starts:
            vnodes = [nd for nd in adj if nd[0] == vlyr]
            if vnodes:
                starts = [min(vnodes, key=lambda nd: abs(nd[1]-pxc) + abs(nd[2]-pyc))]
        if not starts:
            missed_pins += 1; continue

        # BFS up to vlyr: try Tier-1 (and Tier-2 if ALLOW_TIER2) PER SPAN so a far Tier-1 slot never skips a close Tier-2 slot!
        cfg_tiers = [L_CFG[vlyr], L_CFG_T2[vlyr]] if ALLOW_TIER2 else [L_CFG[vlyr]]
        cuts_for_pin = 0
        vis = set(starts)
        q = deque(starts)
        while q:
            cur_nd = q.popleft()
            clyr, cx, cy = cur_nd
            for nxt_nd, sid in adj[cur_nd]:
                nlyr = nxt_nd[0]
                if L_ORDER.get(nlyr, 99) > vmax:
                    continue
                if sid >= 0 and clyr == vlyr and nlyr == vlyr:
                    if sid in cut_span_ids:
                        continue  # Already cut! Stop expanding across cut!
                    pi, ii, _, sx0, sy0, sx1, sy1 = spans[sid]
                    span_len = abs(sx1 - sx0) + abs(sy1 - sy0)
                    key = (pi, ii)
                    pbox = parent_seg_meta[key][4]
                    cut_done = False
                    for cfg in cfg_tiers:
                        if span_len < cfg["gap"] + 2 * cfg["min_stub"]:
                            continue
                        cut = find_clean_cut_on_span(
                            cfg, sx0, sy0, sx1, sy1, (cx, cy), nid, pbox,
                            own_segs_by_lyr[vlyr], own_vias_by_lyr[vlyr], own_rects_by_lyr[vlyr],
                            cuts_on_seg[key],
                        )
                        if cut is not None:
                            is_h = (sy0 == sy1)
                            vobj = cfg["via_h"] if is_h else cfg["via_v"]
                            cuts_on_seg[key].append((cut[0], cut[1], cut[2], cut[3], vobj, cfg))
                            cut_span_ids.add(sid)
                            reserve_jumper(cfg, is_h, cut[0], cut[1], cut[2], cut[3], nid)
                            cuts_for_pin += 1
                            cut_done = True
                            break
                    if cut_done:
                        continue  # Topological cut achieved on this branch!
                if nxt_nd not in vis:
                    vis.add(nxt_nd)
                    q.append(nxt_nd)

        if cuts_for_pin == 0:
            # Fallback: try cutting ANY long atomic span on vlyr closest to pin (Tier-1 then Tier-2 per span)!
            cand = [(sid, spans[sid]) for sid in range(len(spans)) if spans[sid][2] == vlyr and sid not in cut_span_ids]
            cand.sort(key=lambda t: abs((t[1][3]+t[1][5])//2 - pxc) + abs((t[1][4]+t[1][6])//2 - pyc))
            for sid, (pi, ii, _, sx0, sy0, sx1, sy1) in cand:
                key = (pi, ii)
                pbox = parent_seg_meta[key][4]
                for cfg in cfg_tiers:
                    cut = find_clean_cut_on_span(
                        cfg, sx0, sy0, sx1, sy1, (pxc, pyc), nid, pbox,
                        own_segs_by_lyr[vlyr], own_vias_by_lyr[vlyr], own_rects_by_lyr[vlyr],
                        cuts_on_seg[key],
                    )
                    if cut is not None:
                        is_h = (sy0 == sy1)
                        vobj = cfg["via_h"] if is_h else cfg["via_v"]
                        cuts_on_seg[key].append((cut[0], cut[1], cut[2], cut[3], vobj, cfg))
                        cut_span_ids.add(sid)
                        reserve_jumper(cfg, is_h, cut[0], cut[1], cut[2], cut[3], nid)
                        cuts_for_pin += 1
                        break
                if cuts_for_pin > 0:
                    break
        if cuts_for_pin == 0:
            missed_pins += 1

    if not cuts_on_seg:
        continue

    # Re-encode net's dbWire using TritonRoute-canonical separate PATH per segment & standalone PATH per via!
    enc = odb.dbWireEncoder()
    enc.begin(wire)
    n_j_net = 0
    for pi, p in enumerate(paths):
        wtype = p["wtype"]
        enc.newPath(p["layer"], wtype)
        for ii, it in enumerate(p["items"]):
            k = it[0]
            key = (pi, ii)
            if k in ("PT", "PTE") and key in cuts_on_seg:
                sx0, sy0, sx1, sy1, _ = parent_seg_meta[key]
                is_h = (sy0 == sy1)
                fwd = (sx0 < sx1) if is_h else (sy0 < sy1)
                # Orient each cut (pa -> pb) in traversal direction & sort from (sx0,sy0) toward (sx1,sy1)!
                ordered = []
                for pax, pay, pbx, pby, vobj, cfg in cuts_on_seg[key]:
                    if is_h:
                        lo_x, hi_x = min(pax, pbx), max(pax, pbx)
                        c = (lo_x, pay, hi_x, pby, vobj, cfg) if fwd else (hi_x, pay, lo_x, pby, vobj, cfg)
                        sort_k = lo_x if fwd else -hi_x
                    else:
                        lo_y, hi_y = min(pay, pby), max(pay, pby)
                        c = (pax, lo_y, pbx, hi_y, vobj, cfg) if fwd else (pax, hi_y, pbx, lo_y, vobj, cfg)
                        sort_k = lo_y if fwd else -hi_y
                    ordered.append((sort_k, c))
                ordered.sort(key=lambda t: t[0])
                for _, (pax, pay, pbx, pby, vobj, cfg) in ordered:
                    lo_ly = tech.findLayer(cfg["lo"])
                    up_ly = tech.findLayer(cfg["up"])
                    # 1) Finish current lo segment at (pax, pay)
                    enc.addPoint(pax, pay)
                    # 2) Standalone via at (pax, pay) on lo_ly
                    enc.newPath(lo_ly, wtype)
                    enc.addPoint(pax, pay)
                    enc.addTechVia(vobj)
                    # 3) Pure upper-layer bridge segment (pax, pay) -> (pbx, pby)
                    enc.newPath(up_ly, wtype)
                    enc.addPoint(pax, pay)
                    enc.addPoint(pbx, pby)
                    # 4) Standalone via at (pbx, pby) on lo_ly
                    enc.newPath(lo_ly, wtype)
                    enc.addPoint(pbx, pby)
                    enc.addTechVia(vobj)
                    # 5) Resume lo_ly path cleanly at (pbx, pby)
                    enc.newPath(lo_ly, wtype)
                    enc.addPoint(pbx, pby)
                    n_j_net += 1
                if k == "PT": enc.addPoint(it[1], it[2])
                else: enc.addPoint(it[1], it[2], it[3])
            elif k == "PT":
                enc.addPoint(it[1], it[2])
            elif k == "PTE":
                enc.addPoint(it[1], it[2], it[3])
            elif k == "TVIA":
                enc.addTechVia(it[1])
            elif k == "VIA":
                enc.addVia(it[1])
            elif k == "RECT":
                enc.addRect(it[1], it[2], it[3], it[4])
    enc.end()
    nets_modified += 1
    total_jumpers += n_j_net

odb.write_db(db, OUT_ODB)
print(f"JUMPER_DONE: nets_modified={nets_modified}/{len(targets)} total_jumpers={total_jumpers} missed_pins={missed_pins} unsup={skipped_unsupported} ({time.time()-t0:.1f}s)", flush=True)
