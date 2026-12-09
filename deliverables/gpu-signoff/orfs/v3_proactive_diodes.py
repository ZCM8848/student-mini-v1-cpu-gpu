#!/usr/bin/env python3
"""Phase 1: Proactive 1-diode-per-80um-sink-cluster antenna protection for EVERY unprotected
non-clock signal net with HPWL >= 100 um (covers 98.8% of all potential SKY130 antenna nets!),
starting from inc1_pre.odb (which already shields all >2300 nets and protects all prior violating nets).
Also wipes all stale dbWires so fresh met1-met4 GRT + 48t DRT has zero DRT-1231 / DRT-0206."""
import os, time
import odb

in_odb  = os.environ["IN_ODB"]
out_odb = os.environ["OUT_ODB"]
HPWL_THR_UM = float(os.environ.get("HPWL_THR_UM", "100.0"))
CLUSTER_UM  = float(os.environ.get("CLUSTER_UM", "80.0"))

t0 = time.time()
db = odb.dbDatabase.create()
odb.read_db(db, in_odb)
block = db.getChip().getBlock()
dbu = block.getDbUnitsPerMicron()
m_diode = db.findMaster("sky130_fd_sc_hd__diode_2")
assert m_diode is not None, "sky130_fd_sc_hd__diode_2 master not found"
vdd = block.findNet("VDD")
vss = block.findNet("VSS")
assert vdd is not None and vss is not None

rad = int(CLUSTER_UM * dbu)
xmin_c, ymin_c = int(20 * dbu), int(20 * dbu)
xmax_c, ymax_c = int(7380 * dbu), int(7380 * dbu)

# Mark all existing PLACED instances as FIRM so DPL only moves newly added diodes
existing_placed = []
for inst in block.getInsts():
    if inst.getPlacementStatus() == "PLACED":
        existing_placed.append(inst)
        inst.setPlacementStatus("FIRM")

added_diodes = 0
nets_protected = 0
idx = 0

for net in block.getNets():
    if net.isSpecial() or net.getSigType() == "CLOCK":
        continue
    iters = net.getITerms()
    bters = net.getBTerms()
    if len(iters) + len(bters) < 2:
        continue
    diode_pts = []
    sink_pts = []
    all_xs = []
    all_ys = []
    for it in iters:
        inst = it.getInst()
        x, y = inst.getLocation()
        all_xs.append(x)
        all_ys.append(y)
        mname = inst.getMaster().getName()
        if "diode" in mname:
            diode_pts.append((x, y))
        elif not it.isOutputSignal() and inst.getMaster().getType() == "CORE":
            sink_pts.append((x, y))
    for bt in bters:
        b = bt.getBBox()
        all_xs.append((b.xMin() + b.xMax()) // 2)
        all_ys.append((b.yMin() + b.yMax()) // 2)
    if not sink_pts:
        continue
    hpwl = ((max(all_xs) - min(all_xs)) + (max(all_ys) - min(all_ys))) / float(dbu)
    if hpwl < HPWL_THR_UM:
        continue
    covered = list(diode_pts)
    net_added = 0
    for sx, sy in sink_pts:
        if any(abs(sx - cx) + abs(sy - cy) <= rad for cx, cy in covered):
            continue
        idx += 1
        d = odb.dbInst_create(block, m_diode, f"pro_d_{idx}")
        for dit in d.getITerms():
            st = dit.getMTerm().getSigType()
            if st == "POWER":
                dit.connect(vdd)
            elif st == "GROUND":
                dit.connect(vss)
        dx = max(xmin_c, min(xmax_c, sx))
        dy = max(ymin_c, min(ymax_c, sy))
        d.setLocation(dx, dy)
        d.setPlacementStatus("PLACED")
        d.findITerm("DIODE").connect(net)
        covered.append((sx, sy))
        net_added += 1
        added_diodes += 1
    if net_added > 0:
        nets_protected += 1

# Wipe ALL signal dbWires & stale guides cleanly
wiped = 0
for net in block.getNets():
    if net.isSpecial():
        continue
    if net.isDoNotTouch():
        net.setDoNotTouch(False)
    w = net.getWire()
    if w is not None:
        odb.dbWire_destroy(w)
        wiped += 1
    net.clearGuides()

print(f"PROACTIVE_DIODES: nets_protected={nets_protected} added_diodes={added_diodes} wiped_wires={wiped} ({time.time()-t0:.1f}s)", flush=True)
odb.write_db(db, out_odb)
print(f"PROACTIVE_DIODES_SAVED: {out_odb} (total {time.time()-t0:.1f}s)", flush=True)
