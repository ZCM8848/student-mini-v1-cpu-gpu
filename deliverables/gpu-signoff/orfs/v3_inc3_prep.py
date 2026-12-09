#!/usr/bin/env python3
"""Prepare clean, corridor-safe, timing-locked inc3 checkpoint from DRC=0 5_5_inc2_routed.odb:
  1) In-place upsize ~560 combinational/buffer high-ratio pins (ZERO new cells/nets!)
  2) Local buf_16 shield ONLY on remaining ~270 high-ratio flop/max-size pins
  3) Strictly 1 diode_2 on each of the 1,738 bare violating nets
  4) Corridor-safe outer single-diode protection for unprotected HPWL>=350um nets
     STRICTLY OUTSIDE dcache corridor (x in [900..2900], y in [650..1250]) — ZERO wall pushing!
  5) Surgical real-SPEF timing lock on the 17 setup (<+0.08ns) + 7 hold (<+0.12ns) flops
  6) Clean full dbWire & guide wipe for fresh single-pass met1-met4 GRT + 48t DRT."""
import os, re, time
from collections import Counter
import odb

IN_ODB = os.environ["IN_ODB"]
IN_ANT = os.environ["IN_ANT"]
OUT_ODB = os.environ["OUT_ODB"]
HPWL_OUTER_UM = float(os.environ.get("HPWL_OUTER_UM", "350.0"))

t0 = time.time()
db = odb.dbDatabase.create()
odb.read_db(db, IN_ODB)
block = db.getChip().getBlock()
dbu = block.getDbUnitsPerMicron()

vdd = block.findNet("VDD")
vss = block.findNet("VSS")
m_dio = db.findMaster("sky130_fd_sc_hd__diode_2")
m_buf12 = db.findMaster("sky130_fd_sc_hd__buf_12")
m_buf16 = db.findMaster("sky130_fd_sc_hd__buf_16")
m_dly25 = db.findMaster("sky130_fd_sc_hd__clkdlybuf4s25_1")
m_hbuf = db.findMaster("sky130_fd_sc_hd__dlymetal6s2s_1")

xmin_c, ymin_c = int(20 * dbu), int(20 * dbu)
xmax_c, ymax_c = int(7380 * dbu), int(7380 * dbu)
# dcache corridor guard box (NO speculative diodes added inside!)
CX0, CX1 = int(900 * dbu), int(2900 * dbu)
CY0, CY1 = int(650 * dbu), int(1250 * dbu)

def in_corridor(x, y):
    return CX0 <= x <= CX1 and CY0 <= y <= CY1

def connect_pg(inst):
    for it in inst.getITerms():
        st = it.getMTerm().getSigType()
        if st == "POWER": it.connect(vdd)
        elif st == "GROUND": it.connect(vss)

def clamp_xy(x, y):
    return max(xmin_c, min(xmax_c, x)), max(ymin_c, min(ymax_c, y))

# Lock existing PLACED instances FIRM so DPL only moves edited/new instances
for inst in block.getInsts():
    if inst.getPlacementStatus() == "PLACED":
        inst.setPlacementStatus("FIRM")

# 1. Parse drt_v3_inc2.ant into hi_pins vs bare_nets
txt = open(IN_ANT).read()
hi_pins = {}   # (nn, pin) -> (max_ratio, req)
bare_nets = {} # nn -> (pin, max_ratio)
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
                if k not in hi_pins or prev > hi_pins[k][0]:
                    hi_pins[k] = (prev, req)
            else:
                if nn not in bare_nets or prev > bare_nets[nn][1]:
                    bare_nets[nn] = (cur_pin, prev)

# Step A: Fix all high-ratio pins (in-place upsize first, else local buf_16 shield!)
upsized = 0; shielded = 0; sh_idx = 0
for (nn, pin), (ratio, req) in sorted(hi_pins.items(), key=lambda kv: -kv[1][0]):
    net = block.findNet(nn)
    if net is None or net.isSpecial() or net.getSigType() == "CLOCK": continue
    slash = pin.rfind("/")
    if slash < 0: continue
    iname, pname = pin[:slash], pin[slash+1:]
    inst = block.findInst(iname)
    if inst is None or inst.getMaster().getType() == "BLOCK": continue
    it = inst.findITerm(pname)
    if it is None or it.getNet() != net: continue

    mname = inst.getMaster().getName()
    did_up = False
    # Try in-place upsize if combinational/buffer cell has big enough drive strength
    m_re = re.match(r"^(.*)_(\d+)$", mname)
    if m_re and "df" not in mname and "sdff" not in mname and "dlx" not in mname:
        base, sz = m_re.group(1), int(m_re.group(2))
        eff_sz = max(1, sz)
        need_factor = (ratio / max(400.0, req)) * 1.25
        for cand in [1, 2, 3, 4, 6, 8, 12, 16]:
            if cand > sz and cand >= eff_sz * need_factor:
                cm = db.findMaster(f"{base}_{cand}")
                if cm is not None:
                    inst.setPlacementStatus("PLACED")
                    inst.swapMaster(cm)
                    upsized += 1
                    did_up = True
                    break
    if did_up:
        continue

    # Otherwise shield with local buf_16 (or 2-stage buf_12 + buf_16 if > 11000)
    lx, ly = inst.getLocation()
    # Find driver location for midpoint placement if > 11000
    dx, dy = lx, ly
    for nit in net.getITerms():
        if nit.isOutputSignal():
            dx, dy = nit.getInst().getLocation(); break
    nseg = 2 if ratio > 11000.0 else 1
    target_it = it
    for s in range(1, nseg + 1):
        sh_idx += 1
        bm = m_buf16 if s == 1 else m_buf12
        frac = 0.0 if s == 1 else 0.5
        bx, by = clamp_xy(int(lx + (dx - lx) * frac), int(ly + (dy - ly) * frac))
        b = odb.dbInst_create(block, bm, f"inc3_sh_b{sh_idx}")
        sn = odb.dbNet_create(block, f"inc3_sh_n{sh_idx}")
        connect_pg(b); b.setLocation(bx, by); b.setPlacementStatus("PLACED")
        target_it.disconnect(); target_it.connect(sn)
        b.findITerm("X").connect(sn)
        b.findITerm("A").connect(net)
        if s == 2:
            # Put 1 diode_2 on the split midpoint net
            d = odb.dbInst_create(block, m_dio, f"inc3_sh_d{sh_idx}")
            connect_pg(d); d.setLocation(bx, by); d.setPlacementStatus("PLACED")
            d.findITerm("DIODE").connect(sn)
        target_it = b.findITerm("A")
    shielded += 1

# Step B: Strictly 1 diode_2 on each of the 1,738 bare violating nets
bare_added = 0
for nn, (pin, ratio) in bare_nets.items():
    net = block.findNet(nn)
    if net is None or net.isSpecial(): continue
    slash = pin.rfind("/")
    if slash < 0: continue
    inst = block.findInst(pin[:slash])
    if inst is None: continue
    lx, ly = clamp_xy(*inst.getLocation())
    bare_added += 1
    d = odb.dbInst_create(block, m_dio, f"inc3_bare_d{bare_added}")
    connect_pg(d); d.setLocation(lx, ly); d.setPlacementStatus("PLACED")
    d.findITerm("DIODE").connect(net)

# Step C: Corridor-safe proactive single-diode protection for unprotected outer nets with HPWL >= HPWL_OUTER_UM
outer_added = 0; corr_upsized = 0; corr_skipped = 0
for net in block.getNets():
    if net.isSpecial() or net.getSigType() == "CLOCK": continue
    iters = net.getITerms(); bters = net.getBTerms()
    if len(iters) + len(bters) < 2: continue
    if any("diode" in it.getInst().getMaster().getName() for it in iters): continue
    drv_xy = None; sinks = []; xs = []; ys = []
    for it in iters:
        inst = it.getInst()
        x, y = inst.getLocation()
        xs.append(x); ys.append(y)
        if it.isOutputSignal(): drv_xy = (x, y)
        elif inst.getMaster().getType() == "CORE": sinks.append((x, y, inst))
    for bt in bters:
        b = bt.getBBox()
        cx, cy = (b.xMin() + b.xMax()) // 2, (b.yMin() + b.yMax()) // 2
        xs.append(cx); ys.append(cy)
        if bt.getIoType() == "INPUT" and drv_xy is None: drv_xy = (cx, cy)
    if not sinks: continue
    hpwl = ((max(xs) - min(xs)) + (max(ys) - min(ys))) / float(dbu)
    if hpwl < HPWL_OUTER_UM: continue
    if drv_xy is None: drv_xy = (sinks[0][0], sinks[0][1])
    dx0, dy0 = drv_xy
    # Look for farthest sink OUTSIDE dcache corridor
    outer_sinks = [(abs(x - dx0) + abs(y - dy0), x, y) for x, y, _ in sinks if not in_corridor(x, y)]
    if outer_sinks:
        outer_sinks.sort(reverse=True)
        _, sx, sy = outer_sinks[0]
        sx, sy = clamp_xy(sx, sy)
        outer_added += 1
        d = odb.dbInst_create(block, m_dio, f"inc3_out_d{outer_added}")
        connect_pg(d); d.setLocation(sx, sy); d.setPlacementStatus("PLACED")
        d.findITerm("DIODE").connect(net)
    elif not in_corridor(dx0, dy0):
        # Driver itself is outside corridor -> put diode at driver (protects met3/met4 trunk, 0 corridor cells!)
        sx, sy = clamp_xy(dx0, dy0)
        outer_added += 1
        d = odb.dbInst_create(block, m_dio, f"inc3_out_d{outer_added}")
        connect_pg(d); d.setLocation(sx, sy); d.setPlacementStatus("PLACED")
        d.findITerm("DIODE").connect(net)
    else:
        # Entire net is inside corridor -> zero diodes! Try in-place upsizing small _1 combinational sinks
        up_any = False
        for _, _, sinst in sinks:
            sm = sinst.getMaster().getName()
            m_re = re.match(r"^(.*)_(\d+)$", sm)
            if m_re and int(m_re.group(2)) <= 2 and "df" not in sm and "sdff" not in sm:
                base, sz = m_re.group(1), int(m_re.group(2))
                for cand in [4, 2]:
                    if cand > sz:
                        cm = db.findMaster(f"{base}_{cand}")
                        if cm is not None:
                            sinst.setPlacementStatus("PLACED")
                            sinst.swapMaster(cm)
                            corr_upsized += 1
                            up_any = True
                            break
        if not up_any:
            corr_skipped += 1

# Step D: Surgical real-SPEF timing lock (17 setup <+0.08ns flops + 7 hold <+0.12ns flops)
setup_flops = [
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[0\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.buffer_r\[26\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.buffer_r\[47\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[0\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.buffer_r\[34\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.data_out_r\[47\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[0\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.data_out_r\[26\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[0\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.buffer_r\[24\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[0\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.data_out_r\[34\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[0\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.data_out_r\[25\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.data_out_r\[19\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[0\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.buffer_r\[25\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[0\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.data_out_r\[14\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[0\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.data_out_r\[24\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[0\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.buffer_r\[18\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.data_out_r\[25\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.data_out_r\[15\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.buffer_r\[25\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[0\].bank.mem_req_queue.g_depth_n.g_out_reg.data_out_r\[235\]$_DFFE_PP_",
]
hold_flops = [
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.reg_s0.g_pipe.genblk1.g_partial_reset.pipe_free\[17\]$_DFFE_PN_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.buffer_r\[49\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.reg_s0.g_pipe.genblk1.g_partial_reset.pipe_free\[36\]$_DFFE_PN_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.mem_req_queue.g_depth_n.g_out_reg.data_out_r\[201\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.mem_req_queue.g_depth_n.g_out_reg.data_out_r\[205\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.mem_req_queue.g_depth_n.g_out_reg.data_out_r\[204\]$_DFFE_PP_",
    r"core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.data_out_r\[49\]$_DFFE_PP_",
]

sk_cnt = 0
for fn in setup_flops:
    fi = block.findInst(fn)
    if fi is None: continue
    ck = fi.findITerm("CLK")
    if ck is None or ck.getNet() is None: continue
    oldc = ck.getNet()
    ix, iy = clamp_xy(*fi.getLocation())
    sk_cnt += 1
    b = odb.dbInst_create(block, m_dly25, f"inc3_sk_b{sk_cnt}")
    n = odb.dbNet_create(block, f"inc3_sk_n{sk_cnt}")
    n.setSigType("CLOCK")
    connect_pg(b); b.setLocation(ix, iy); b.setPlacementStatus("PLACED")
    b.findITerm("A").connect(oldc); b.findITerm("X").connect(n)
    ck.disconnect(); ck.connect(n)

hb_cnt = 0
for fn in hold_flops:
    fi = block.findInst(fn)
    if fi is None: continue
    dit = fi.findITerm("D")
    if dit is None or dit.getNet() is None: continue
    oldd = dit.getNet()
    ix, iy = clamp_xy(*fi.getLocation())
    hb_cnt += 1
    b = odb.dbInst_create(block, m_hbuf, f"inc3_hb_b{hb_cnt}")
    n = odb.dbNet_create(block, f"inc3_hb_n{hb_cnt}")
    connect_pg(b); b.setLocation(ix, iy); b.setPlacementStatus("PLACED")
    b.findITerm("A").connect(oldd); b.findITerm("X").connect(n)
    dit.disconnect(); dit.connect(n)

# Step E: Wipe all signal wires & guides cleanly
wiped = 0
for net in block.getNets():
    if net.isSpecial(): continue
    if net.isDoNotTouch(): net.setDoNotTouch(False)
    w = net.getWire()
    if w is not None:
        odb.dbWire_destroy(w)
        wiped += 1
    net.clearGuides()

bins = Counter(); tot_dio = 0; corr_dio = 0
for inst in block.getInsts():
    if "diode" in inst.getMaster().getName():
        tot_dio += 1
        x, y = inst.getLocation()
        bins[(int(x // (250 * dbu)), int(y // (250 * dbu)))] += 1
        if in_corridor(x, y): corr_dio += 1

print(f"INC3_PREP: upsized={upsized} shielded={shielded} bare_dio={bare_added} outer_dio={outer_added} corr_up={corr_upsized} corr_skip={corr_skipped} sk={sk_cnt} hb={hb_cnt}", flush=True)
print(f"INC3_STATS: total_diodes={tot_dio} corr_diodes={corr_dio} wiped_wires={wiped} top5_bins={bins.most_common(5)} ({time.time()-t0:.1f}s)", flush=True)
odb.write_db(db, OUT_ODB)
print(f"INC3_PREP_SAVED: {OUT_ODB} (total {time.time()-t0:.1f}s)", flush=True)
