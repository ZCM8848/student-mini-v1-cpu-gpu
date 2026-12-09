#!/usr/bin/env python3
"""Prepare unified inc4 checkpoint from DRC=0 5_7_inc3_m1.odb (ANT=317):
  1) ALL 317 remaining layer-aware antenna fixes (bare met3/met4 -> 1 diode_2;
     met1/met2 or >2300 or dioded or clock -> safe outer UPSIZE or local buf_8/12/16/clkbuf_16 SHIELD,
     midpoint split for already-big buffers / >10k, plus 1 diode_2 on bare >1200 shields!)
  2) Surgical real-SPEF Setup Repeater + Upsize ECO (~17 buf_16 + 4 upsizes) targeting ALL 4
     real-SPEF setup bottlenecks (data_out_r[170], _266433_/_266418_ rst_ni, bank[1] slice[1,3,5,6,7] din0)
  3) Surgical real-SPEF Hold Delay ECO (16 delay cells on all real-SPEF hold < +0.17ns endpoints)
  4) Clean full signal dbWire & guide wipe for single-pass met1-met4 GRT + 48t DRT."""
import os, re, time
from collections import defaultdict, Counter
import odb

IN_ODB = os.environ["IN_ODB"]
IN_ANT = os.environ["IN_ANT"]
OUT_ODB = os.environ["OUT_ODB"]

t0 = time.time()
db = odb.dbDatabase.create()
odb.read_db(db, IN_ODB)
block = db.getChip().getBlock()
dbu = block.getDbUnitsPerMicron()

vdd = block.findNet("VDD")
vss = block.findNet("VSS")
m_dio  = db.findMaster("sky130_fd_sc_hd__diode_2")
m_b8   = db.findMaster("sky130_fd_sc_hd__buf_8")
m_b12  = db.findMaster("sky130_fd_sc_hd__buf_12")
m_b16  = db.findMaster("sky130_fd_sc_hd__buf_16")
m_cb16 = db.findMaster("sky130_fd_sc_hd__clkbuf_16")
m_h35  = db.findMaster("sky130_fd_sc_hd__dlymetal6s2s_1")
m_h55  = db.findMaster("sky130_fd_sc_hd__dlygate4sd3_1")

CX0, CX1 = int(900 * dbu), int(2900 * dbu)
CY0, CY1 = int(650 * dbu), int(1250 * dbu)
def in_corr(x, y):
    return CX0 <= x <= CX1 and CY0 <= y <= CY1
def bbox_crosses_corr(xs, ys):
    if not xs: return False
    return not (max(xs) < CX0 or min(xs) > CX1 or max(ys) < CY0 or min(ys) > CY1)

def connect_pg(inst):
    for it in inst.getITerms():
        st = it.getMTerm().getSigType()
        if st == "POWER": it.connect(vdd)
        elif st == "GROUND": it.connect(vss)

def find_inst_flex(name):
    i = block.findInst(name)
    if i is not None: return i
    esc = name.replace("[", r"\[").replace("]", r"\]")
    return block.findInst(esc)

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

# Index rows and existing cell/blockage occupancy for zero-overlap local placement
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
new_occ = defaultdict(list)

def overlaps_any(iv_list, a, b):
    lo, hi = 0, len(iv_list)
    while lo < hi:
        mid = (lo + hi) // 2
        if iv_list[mid][1] <= a: lo = mid + 1
        else: hi = mid
    return lo < len(iv_list) and iv_list[lo][0] < b

def find_site(tx, ty, width, max_dist_um=40.0):
    max_dist_dbu = int(max_dist_um * dbu)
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
                        dist = abs(cx - tx) + dy
                        if dist < best_dist:
                            best_dist = dist; best = (cx, ry, rori); found = True
                    if found: break
    return best

def place_cell(master, name, tx, ty, max_um=50.0):
    w = master.getWidth()
    site = find_site(tx, ty, w, max_um) or find_site(tx, ty, w, 150.0) or find_site(tx, ty, w, 400.0)
    inst = odb.dbInst_create(block, master, name)
    connect_pg(inst)
    if site is not None:
        cx, cy, cori = site
        new_occ[cy].append((cx, cx + w))
        inst.setOrient(cori); inst.setLocation(cx, cy); inst.setPlacementStatus("FIRM")
    else:
        inst.setLocation(max(int(20*dbu), min(int(7380*dbu), tx)), max(int(20*dbu), min(int(7380*dbu), ty)))
        inst.setPlacementStatus("PLACED")
    return inst

# Lock existing PLACED instances FIRM so DPL never perturbs untouched placement
for inst in block.getInsts():
    if inst.getPlacementStatus() == "PLACED":
        inst.setPlacementStatus("FIRM")

# ==============================================================================
# STAGE 1: ALL 317 remaining layer-aware antenna fixes from work/v3_inc3_m1.ant
# ==============================================================================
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

c_dio = c_up = c_sh = c_mid = c_sh_dio = 0
dioded_nets = set()
upsized_insts = set()

for (nn, pin), (ratio, req, cell, vlyr, has_m12) in sorted(pin_viols.items(), key=lambda kv: -kv[1][0]):
    net = block.findNet(nn)
    slash = pin.rfind("/")
    if net is None or net.isSpecial() or slash < 0: continue
    iname, pname = pin[:slash], pin[slash+1:]
    inst = block.findInst(iname)
    if inst is None: continue
    iterm = inst.findITerm(pname)
    if iterm is None or iterm.getNet() != net: continue
    is_block = (inst.getMaster().getType() == "BLOCK")
    is_clk = (net.getSigType() == "CLOCK")
    lx, ly = pin_xy(inst, iterm)
    its_nb = [it for it in net.getITerms() if it.getInst().getMaster().getType() != "BLOCK"]
    nxs = [it.getInst().getLocation()[0] for it in its_nb]
    nys = [it.getInst().getLocation()[1] for it in its_nb]
    is_c = any(in_corr(x, y) for x, y in zip(nxs, nys)) or bbox_crosses_corr(nxs, nys)
    is_bare = (not has_m12) and (req <= 500.0) and (ratio <= 2300.0)

    if is_bare:
        if nn in dioded_nets: continue
        c_dio += 1
        d = place_cell(m_dio, f"i4a_d{c_dio}", lx, ly, 35.0)
        d.findITerm("DIODE").connect(net)
        dioded_nets.add(nn)
        continue

    # Try safe outer upsize
    did_up = False
    mname = inst.getMaster().getName()
    if not is_block and not is_clk and not is_c and iname not in upsized_insts:
        m_re = re.match(r"^(.*)_(\d+)$", mname)
        if m_re and "df" not in mname and "sdff" not in mname and "dlx" not in mname:
            base, sz = m_re.group(1), int(m_re.group(2))
            need_f = (ratio / max(400.0, req)) * 1.25
            for cand in [1, 2, 3, 4, 6, 8, 12, 16]:
                if cand > sz and cand >= max(1, sz) * need_f:
                    cm = db.findMaster(f"{base}_{cand}")
                    if cm is not None:
                        inst.setPlacementStatus("PLACED")
                        inst.swapMaster(cm)
                        upsized_insts.add(iname)
                        c_up += 1; did_up = True
                        break
    if did_up: continue

    # Shield (clkbuf_16 / buf_8 / buf_12 / buf_16; midpoint if already big buf or >10k)
    if is_clk:
        sm = m_cb16
    elif ratio > 4500.0:
        sm = m_b16
    elif ratio > 1400.0:
        sm = m_b12
    else:
        sm = m_b8

    need_mid = (not is_clk) and ("buf_16" in mname or "buf_12" in mname or "buf_8" in mname or ratio > 10000.0)
    tx, ty = lx, ly
    if need_mid:
        dxy = driver_xy(net)
        if dxy is not None:
            tx, ty = (dxy[0] + lx) // 2, (dxy[1] + ly) // 2

    c_sh += 1
    if need_mid: c_mid += 1
    b = place_cell(sm, f"i4a_sb{c_sh}", tx, ty, 80.0 if need_mid else 35.0)
    sn = odb.dbNet_create(block, f"i4a_sn{c_sh}")
    if is_clk: sn.setSigType("CLOCK")
    iterm.disconnect(); iterm.connect(sn)
    b.findITerm("X").connect(sn)
    b.findITerm("A").connect(net)

    # If the incoming net is bare (req<=500) and ratio>1200, ALSO drop 1 local diode_2 on net so buf/A gets req=2774!
    if req <= 500.0 and ratio > 1200.0 and nn not in dioded_nets:
        c_sh_dio += 1
        bx, by = b.getLocation()
        d = place_cell(m_dio, f"i4a_sd{c_sh_dio}", bx, by, 25.0)
        d.findITerm("DIODE").connect(net)
        dioded_nets.add(nn)

print(f"INC4_ANT: dio={c_dio} up={c_up} sh={c_sh} (mid={c_mid}) sh_dio={c_sh_dio} ({time.time()-t0:.1f}s)", flush=True)

# ==============================================================================
# STAGE 2: Surgical Real-SPEF Setup Repeater + Upsize ECO
# ==============================================================================
rep_idx = 0
def insert_repeaters(drv_name, sink_name_or_none, fracs, master=m_b16):
    global rep_idx
    dinst = find_inst_flex(drv_name)
    if dinst is None:
        print(f"  WARN missing drv {drv_name}"); return 0
    oit = next((it for it in dinst.getITerms() if it.isOutputSignal()), None)
    if oit is None or oit.getNet() is None:
        print(f"  WARN no out net {drv_name}"); return 0
    net = oit.getNet()
    if sink_name_or_none is not None:
        sinst = find_inst_flex(sink_name_or_none)
        if sinst is None:
            print(f"  WARN missing sink {sink_name_or_none}"); return 0
        sits = [it for it in net.getITerms() if it.getInst() == sinst and not it.isOutputSignal()]
        if not sits:
            # Sink may have been shielded in Stage 1 -> trace through i4a_sb*!
            print(f"  INFO sink {sink_name_or_none} not direct on {net.getName()}, checking direct sinks")
            sits = [it for it in net.getITerms() if not it.isOutputSignal() and "diode" not in it.getInst().getMaster().getName()]
    else:
        sits = [it for it in net.getITerms() if not it.isOutputSignal() and "diode" not in it.getInst().getMaster().getName()]
    if not sits:
        print(f"  WARN no sinks for {drv_name}"); return 0

    dx, dy = dinst.getLocation()
    # Target coords = average of selected sinks
    sx = sum(pin_xy(it.getInst(), it)[0] for it in sits) // len(sits)
    sy = sum(pin_xy(it.getInst(), it)[1] for it in sits) // len(sits)

    cur_net = net
    for fr in fracs:
        rep_idx += 1
        rx = int(dx + (sx - dx) * fr)
        ry = int(dy + (sy - dy) * fr)
        b = place_cell(master, f"i4t_rb{rep_idx}", rx, ry, 50.0)
        nn_new = odb.dbNet_create(block, f"i4t_rn{rep_idx}")
        b.findITerm("A").connect(cur_net)
        b.findITerm("X").connect(nn_new)
        # Protect every new repeater input with 1 diode_2 so ZERO new antennas!
        bx, by = b.getLocation()
        d = place_cell(m_dio, f"i4t_rd{rep_idx}", bx, by, 25.0)
        d.findITerm("DIODE").connect(cur_net)
        cur_net = nn_new
    for it in sits:
        it.disconnect()
        it.connect(cur_net)
    print(f"  REPEATERS {drv_name} -> {sink_name_or_none or 'ALL'} ({len(sits)} sinks) x{len(fracs)} dist={(abs(sx-dx)+abs(sy-dy))/dbu:.0f}um", flush=True)
    return len(fracs)

# Upsize weak gates on bank[1] slice[1]/slice[5] critical paths
up_map = [
    ("place92907", "sky130_fd_sc_hd__buf_16"),
    ("place92906", "sky130_fd_sc_hd__buf_16"),
    ("_278577_",   "sky130_fd_sc_hd__nand2_4"),
    ("place91644", "sky130_fd_sc_hd__buf_16"),
]
t_up = 0
for iname, target in up_map:
    inst = find_inst_flex(iname)
    cm = db.findMaster(target)
    if inst is not None and cm is not None:
        inst.setPlacementStatus("PLACED")
        inst.swapMaster(cm)
        t_up += 1

t_rep = 0
# 1) Worst setup (-0.248ns): unbuffered 1.016 pF data_out_r[170] wire -> 2 buf_16 repeaters!
t_rep += insert_repeaters(
    "core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_mem_rsp_queue[0].mem_rsp_queue.genblk1.genblk1.g_ebN.fifo_queue.g_depth_n.g_out_reg.data_out_r[170]$_DFFE_PP_",
    "core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.mem_rsp_xbar.g_fallback.xbar_switch.g_multi_inputs.g_multiple_outputs.g_xbar_arbs[0].xbar_arb.g_input_select.g_arbiter.g_out_buf[0].out_buf.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.data_out_r[170]$_DFFE_PP_",
    [0.05, 0.50]
)
# 2) ALL 74 rst_ni -> core_rsp_queue paths (-0.176ns..+0.30ns): _266433_ (1.875ns!) & _266418_ (0.950ns!)
t_rep += insert_repeaters("_266433_", "place96564", [0.05, 0.50])
t_rep += insert_repeaters("_266418_", "place100703", [0.05, 0.50])
# 3) bank[1] slice[1,3,6,7,5] din0 high-cap nets (>1.0 pF each!)
t_rep += insert_repeaters("place92907", "place92906", [0.05, 0.50])
t_rep += insert_repeaters("i2sl_b50",   "_278886_",   [0.05, 0.50])
t_rep += insert_repeaters("i2sl_rb94",  "_278922_",   [0.05, 0.50])
t_rep += insert_repeaters("i2sl_rb54",  None,         [0.05, 0.50])
t_rep += insert_repeaters("_278458_",   "place91644", [0.05])

print(f"INC4_SETUP_ECO: upsized={t_up} repeaters={t_rep}", flush=True)

# ==============================================================================
# STAGE 3: Surgical Real-SPEF Hold Delay ECO (all hold < +0.17ns, all setup >= +3.2ns!)
# ==============================================================================
hold_targets = [
    # (inst_name, pin_name, master)
    ("core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[1].bank.cache_data.g_data_slice[3].data_store.g_asic.sp_ram_asic.genblk1.genblk1.genblk1.g_vortex_sp_64x128_w8.u_macro", "addr0[2]", m_h55),
    ("core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[1].bank.cache_data.g_data_slice[3].data_store.g_asic.sp_ram_asic.genblk1.genblk1.genblk1.g_vortex_sp_64x128_w8.u_macro", "din0[57]", m_h55),
    ("core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[1].bank.cache_data.g_data_slice[3].data_store.g_asic.sp_ram_asic.genblk1.genblk1.genblk1.g_vortex_sp_64x128_w8.u_macro", "addr0[6]", m_h35),
    ("core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[1].bank.cache_data.g_data_slice[3].data_store.g_asic.sp_ram_asic.genblk1.genblk1.genblk1.g_vortex_sp_64x128_w8.u_macro", "addr0[4]", m_h35),
    ("core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[1].bank.cache_data.g_data_slice[7].data_store.g_asic.sp_ram_asic.genblk1.genblk1.genblk1.g_vortex_sp_64x128_w8.u_macro", "addr0[0]", m_h35),
    ("core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[1].bank.mem_req_queue.g_depth_n.g_out_reg.data_out_r[201]$_DFFE_PP_", "D", m_h35),
    ("core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[1].bank.mem_req_queue.g_depth_n.g_out_reg.data_out_r[204]$_DFFE_PP_", "D", m_h35),
    ("core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[1].bank.mem_req_queue.g_depth_n.g_out_reg.data_out_r[205]$_DFFE_PP_", "D", m_h35),
    ("core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[1].bank.reg_s0.g_pipe.genblk1.g_partial_reset.pipe_free[17]$_DFFE_PN_", "D", m_h35),
    ("core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[1].bank.reg_s0.g_pipe.genblk1.g_partial_reset.pipe_free[54]$_DFFE_PN_", "D", m_h35),
    ("core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_mem_rsp_queue[0].mem_rsp_queue.genblk1.genblk1.g_ebN.fifo_queue.g_depth_n.dp_ram.g_no_asic.g_sync.genblk1.g_auto.g_write_first.g_no_wren.ram[3][196]$_DFFE_PP_", "D", m_h35),
    ("core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_mem_rsp_queue[0].mem_rsp_queue.genblk1.genblk1.g_ebN.fifo_queue.g_depth_n.dp_ram.g_no_asic.g_sync.genblk1.g_auto.g_write_first.g_no_wren.ram[2][196]$_DFFE_PP_", "D", m_h35),
    ("core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_mem_rsp_queue[0].mem_rsp_queue.genblk1.genblk1.g_ebN.fifo_queue.g_depth_n.dp_ram.g_no_asic.g_sync.genblk1.g_auto.g_write_first.g_no_wren.ram[1][196]$_DFFE_PP_", "D", m_h35),
    ("core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_mem_rsp_queue[0].mem_rsp_queue.genblk1.genblk1.g_ebN.fifo_queue.g_depth_n.g_out_reg.data_out_r[248]$_DFFE_PP_", "D", m_h35),
    ("core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_mem_rsp_queue[0].mem_rsp_queue.genblk1.genblk1.g_ebN.fifo_queue.g_depth_n.g_out_reg.data_out_r[426]$_DFFE_PP_", "D", m_h35),
    ("core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_mem_rsp_queue[0].mem_rsp_queue.genblk1.genblk1.g_ebN.fifo_queue.g_depth_n.g_out_reg.data_out_r[185]$_DFFE_PP_", "D", m_h35),
]
hb_cnt = 0
for iname, pname, hm in hold_targets:
    inst = find_inst_flex(iname)
    if inst is None:
        print(f"  WARN hold inst missing: {iname}"); continue
    it = inst.findITerm(pname)
    if it is None or it.getNet() is None:
        print(f"  WARN hold pin missing: {iname}/{pname}"); continue
    old_net = it.getNet()
    tx, ty = pin_xy(inst, it)
    hb_cnt += 1
    b = place_cell(hm, f"i4h_b{hb_cnt}", tx, ty, 35.0)
    hn = odb.dbNet_create(block, f"i4h_n{hb_cnt}")
    b.findITerm("A").connect(old_net)
    b.findITerm("X").connect(hn)
    it.disconnect(); it.connect(hn)
    # Protect hold buffer input with 1 diode_2 in case old_net was long!
    bx, by = b.getLocation()
    d = place_cell(m_dio, f"i4h_d{hb_cnt}", bx, by, 25.0)
    d.findITerm("DIODE").connect(old_net)

print(f"INC4_HOLD_ECO: added={hb_cnt}", flush=True)

# ==============================================================================
# STAGE 4: Clean full signal dbWire & guide wipe for single-pass met1-met4 GRT
# ==============================================================================
wiped = 0
for net in block.getNets():
    if net.isSpecial(): continue
    if net.isDoNotTouch(): net.setDoNotTouch(False)
    w = net.getWire()
    if w is not None:
        odb.dbWire_destroy(w)
        wiped += 1
    net.clearGuides()

odb.write_db(db, OUT_ODB)
print(f"INC4_PREP_SAVED: {OUT_ODB} wiped_wires={wiped} ({time.time()-t0:.1f}s)", flush=True)
