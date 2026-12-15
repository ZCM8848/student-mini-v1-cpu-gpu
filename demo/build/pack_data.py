#!/usr/bin/env python3
"""Build every data pack the demo needs. Reads the repo READ-ONLY; writes only demo/build/data/."""
import base64, json, math, pathlib, re, struct, subprocess
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
VIS = ROOT / "visualizations" / "experiments"
OUT = pathlib.Path(__file__).resolve().parent / "data"
OUT.mkdir(parents=True, exist_ok=True)


def b64(b):
    return base64.b64encode(bytes(b)).decode()


def u8(a):
    return b64(np.asarray(a, np.uint8).tobytes())


def u16(a):
    return b64(np.asarray(a, np.uint16).tobytes())


def i16(a):
    return b64(np.asarray(a, np.int16).tobytes())


def u32(a):
    return b64(np.asarray(a, np.uint32).tobytes())


def q8(v, log=True, vmax=None, vmin=None):
    v = np.asarray(v, np.float32)
    mx = float(vmax if vmax is not None else max(v.max(), 1e-9))
    mn = float(vmin or 0.0)
    if log:
        t = np.log1p(np.maximum(v - mn, 0)) / math.log1p(max(mx - mn, 1e-9))
    else:
        t = np.maximum(v - mn, 0) / max(mx - mn, 1e-9)
    return np.clip(np.round(t * 255), 0, 255).astype(np.uint8), mx


def jdump(name, obj):
    p = OUT / name
    p.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{name:20s} {p.stat().st_size/1024:8.1f} KB")


# ---------------------------------------------------------------- die / grids / pins
sta = json.load(open(VIS / "exp5_physical_sta.json"))
exp10 = json.load(open(VIS / "exp10_power_grid_irdrop.json"))
exp13 = json.load(open(VIS / "exp13_power_density_thermal.json"))
pins12 = json.load(open(VIS / "exp12_pin_compat_and_wafer_econ.json"))["pin_compatibility"]["pins"]
z5 = np.load(VIS / "exp5_def_geometry.npz")

MACRO_KIND = {"vortex_sp_32x1024_w4": 0, "vortex_sp_64x128_w8": 1, "vortex_sp_32x256_w1": 2,
              "vortex_dp_80x64_w4": 3}


def macro_kind(cell):
    if "rom" in cell:
        return 4
    return MACRO_KIND.get(cell, 5)


def pin_dir(d):
    return 1 if str(d).upper().startswith("OUT") else 0


def parse_gpu_pins():
    """Parse only the PINS block of the 1.4 GB DEF by streaming from its start offset."""
    path = ROOT / "deliverables/gpu-signoff/build/gpu_vortex_pincmp.def"
    pins = []
    block = None
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        in_pins = False
        for line in f:
            if line.startswith("PINS "):
                in_pins = True
                continue
            if not in_pins:
                continue
            if line.startswith("END PINS"):
                break
            m = re.match(r"^\s+- (\S+)", line)
            if m:
                if block:
                    pins.append(block)
                block = {"n": m.group(1), "dir": "INOUT", "use": "SIGNAL", "layer": "", "xy": None}
                continue
            if block is None:
                continue
            md = re.search(r"DIRECTION (\w+)", line)
            if md:
                block["dir"] = md.group(1)
            mu = re.search(r"USE (\w+)", line)
            if mu:
                block["use"] = mu.group(1)
            ml = re.search(r"LAYER (\w+)", line)
            if ml and not block["layer"]:
                block["layer"] = ml.group(1)
            mp = re.search(r"\+ (?:PLACED|FIXED) \( (-?\d+) (-?\d+) \)", line)
            if mp:
                block["xy"] = (int(mp.group(1)) / 1000.0, int(mp.group(2)) / 1000.0)
    if block:
        pins.append(block)
    out = []
    for p in pins:
        if p["use"] != "SIGNAL" or not p["xy"]:
            continue
        x, y = p["xy"]
        if 0 <= x <= 7400 and 0 <= y <= 7400:
            out.append([round(x, 1), round(y, 1), pin_dir(p["dir"]), {"met1": 0, "met2": 1, "met3": 2, "met4": 3, "met5": 4}.get(p["layer"], 1)])
    return out


def die_pack():
    cpu = sta["cpu_def_geometry"]
    gpu = sta["gpu_def_geometry"]
    cpu_sum = sta["cpu_physical_summary"]
    gpu_sum = sta["gpu_physical_summary"]
    std_c, std_cmax = q8(z5["cpu_std_grid"], True)
    wir_c, wir_cmax = q8(z5["cpu_wire_grid"], True)
    std_g, std_gmax = q8(z5["gpu_std_grid"], True)
    wir_g, wir_gmax = q8(z5["gpu_wire_grid"], True)
    cpu_pins = [[round(p["x_um"], 1), round(p["y_um"], 1), pin_dir(p["direction"]),
                 {"met1": 0, "met2": 1, "met3": 2, "met4": 3}.get(p["layer"], 1)] for p in pins12]
    gpu_pins = parse_gpu_pins()
    data = {
        "cpu": {
            "die_um": [5200, 4600], "die_mm2": 23.92, "design_um2": 9019202, "util": 38,
            "std": 67302, "macros": 37, "sram": 12, "rom": 25, "vias": 562107,
            "wire_m": {"met1": 3.1708, "met2": 2.766, "met3": 0.5225, "met4": 0.2855, "met5": 0.0063},
            "wire_total_m": 6.7511,
            "wns": 0.3122, "hold": 0.3219, "drc": 0, "ant": 0, "false_path": 0,
            "macros_list": [[round(m["x_um"], 1), round(m["y_um"], 1), round(m["w_um"], 1), round(m["h_um"], 1),
                             macro_kind(m["cell"])] for m in cpu["macros"]],
            "pins": cpu_pins,
            "grid": {"nx": cpu["nx"], "ny": cpu["ny"], "std": u8(std_c), "std_max": std_cmax,
                     "wire": u8(wir_c), "wire_max": wir_cmax},
            "temp": None,
        },
        "gpu": {
            "die_um": [7400, 7400], "die_mm2": 54.76, "design_um2": 16286673, "util": 30,
            "std": 426928, "macros": 37, "sram": 37, "rom": 0, "vias": 4225563,
            "wire_m": {"met1": 21.267, "met2": 19.297, "met3": 6.522, "met4": 2.693, "met5": 0.0},
            "wire_total_m": 49.856,
            "wns": 0.0459, "hold": 0.0623, "drc": 0, "ant": 0, "false_path": 0,
            "macros_list": [[round(m["x_um"], 1), round(m["y_um"], 1), round(m["w_um"], 1), round(m["h_um"], 1),
                             macro_kind(m["cell"])] for m in gpu["macros"]],
            "pins": gpu_pins,
            "grid": {"nx": gpu["nx"], "ny": gpu["ny"], "std": u8(std_g), "std_max": std_gmax,
                     "wire": u8(wir_g), "wire_max": wir_gmax},
            "temp": None,
        },
    }
    # thermal & IR grids are on the CPU die footprint (92x104)
    z13 = np.load(VIS / "exp13_power_thermal_grids.npz")
    tp, tmax = q8(z13["temp_c"], log=False, vmin=float(z13["temp_c"].min()), vmax=float(z13["temp_c"].max()))
    pw, pmax = q8(z13["power_density_mw_mm2"], log=True)
    z10 = np.load(VIS / "exp10_irdrop_grids.npz")
    vwb, vwbmax = q8(z10["vdd_wb_drop_mv"], log=False, vmax=23.36)
    vem, vemmax = q8(z10["vdd_wb_em_ua"], log=True)
    data["cpu"]["temp"] = {"t": u8(tp), "tmax": float(z13["temp_c"].max()), "tmin": float(z13["temp_c"].min()),
                           "p": u8(pw), "pmax": pmax, "ir": u8(vwb), "irmax": vwbmax,
                           "em": u8(vem), "emmax": vemmax}
    data["thermal"] = {"tmax": exp13["thermal_model_qfn48"]["t_max_c"],
                       "tavg": exp13["thermal_model_qfn48"]["t_avg_c"],
                       "tamb": exp13["thermal_model_qfn48"]["t_amb_c"],
                       "dT": exp13["thermal_model_qfn48"]["delta_t_max_c"],
                       "density_cpu": exp13["cpu_die_avg_power_density_mw_mm2"],
                       "density_gpu": exp13["gpu_die_avg_power_density_mw_mm2"],
                       "ir_c4_max": exp10["vdd_c4_full_grid"]["max_mv"],
                       "ir_wb_max": exp10["vdd_wirebond_8pad_stress"]["max_mv"],
                       "ir_limit": exp10["signoff_5pct_limit_mv"],
                       "em_peak": exp10["vdd_wirebond_8pad_stress"]["em"].get("peak_ua", 2535.0)}
    data["meta"] = {"gpu_pin_count": len(gpu_pins), "cpu_pin_count": len(cpu_pins)}
    jdump("die.json", data)


# ---------------------------------------------------------------- STA
def sta_pack():
    c = sta["cpu_sta_tt"]
    path = c["critical_path"]["stages"]
    data = {
        "cpu": {"setup": [round(v, 4) for v in c["setup_slacks_ns"]],
                "hold": [round(v, 4) for v in c["hold_slacks_ns"]],
                "setup_wns": c["setup_wns_ns"], "hold_wns": c["hold_wns_ns"],
                "path": [[round(s["incr_ns"], 3), round(s["cum_ns"], 3), s["kind"], s["cell"]] for s in path],
                "summary": c["critical_path"]["summary"],
                "corners": sta["cpu_multicorner_partial"]["corners"]},
        "gpu": {"setup_wns": 0.0459, "hold_wns": 0.0623},
        "corners_note": sta["cpu_multicorner_partial"]["note"],
    }
    jdump("sta.json", data)


# ---------------------------------------------------------------- trace
def trace_pack():
    lines = (ROOT / "port-trace.txt").read_text(encoding="utf-8").splitlines()
    sig = []
    for ln in lines:
        m = re.match(r"^L ([CIO]) (\S+) (\d+)$", ln)
        if m:
            sig.append({"dir": m.group(1), "name": m.group(2), "w": int(m.group(3))})
    # clock is not carried in the vectors; everything else is concatenated MSB-first
    ins = [s for s in sig if s["dir"] == "I"]
    outs = [s for s in sig if s["dir"] == "O"]
    order = {"I": ins, "O": outs}
    width = {"I": sum(s["w"] for s in ins), "O": sum(s["w"] for s in outs)}
    prev = {"I": 0, "O": 0}
    recs = []
    ev = []
    for ln in lines:
        m = re.match(r"^([IO]) (\d+) ([0-9a-fA-F]+)$", ln)
        if not m:
            continue
        d, cyc, hx = m.group(1), int(m.group(2)), m.group(3)
        v = int(hx, 16)
        nbits = width[d]
        # pad to declared width (hex drops leading zeros)
        pv = prev[d]
        changed = 0
        flips = 0
        off = 0
        for i, s in enumerate(order[d]):
            w = s["w"]
            mask = (1 << w) - 1
            a = (pv >> (nbits - off - w)) & mask
            b = (v >> (nbits - off - w)) & mask
            if a != b:
                changed |= 1 << sig.index(s)
                flips += bin(a ^ b).count("1")
            off += w
        prev[d] = v
        recs.append((cyc, changed | (0x80000000 if d == "O" else 0), min(flips, 255)))
        ev.append((cyc, d, changed, flips))
    buf = bytearray()
    for cyc, mask, fl in recs:
        buf += struct.pack("<IIB", cyc, mask, fl)
    wave = json.load(open(VIS / "exp7_waveform_traces.json"))
    data = {
        "signals": [{"n": s["name"].replace("build_soc_coursesimsoc_", ""), "w": s["w"], "d": s["dir"],
                     "g": group_of(s["name"])} for s in sig],
        "records": b64(buf),
        "n": len(recs), "cycles": max(r[0] for r in recs), "inputs": sum(1 for r in ev if r[1] == "I"),
        "outputs": sum(1 for r in ev if r[1] == "O"),
        "wave": {"wishbone": wave["dot4_wishbone_burst"],
                 "uart": wave["mini32_uart_backpressure"],
                 "reset": wave["mini33_async_reset_recovery"]},
    }
    jdump("trace.json", data)


def group_of(name):
    n = name.lower()
    if "sys_clk" in n: return "CLK"
    if "reset" in n: return "RST"
    if "rddata" in n: return "DFI RD"
    if "wrdata" in n: return "DFI WR"
    if "address" in n or "bank" in n: return "DFI ADDR"
    if "act_n" in n or "cas_n" in n or "ras_n" in n or "cs_n" in n or "we_n" in n or "cke" in n or "odt" in n: return "DFI CMD"
    if "serial" in n: return "UART"
    return "TRACE"


# ---------------------------------------------------------------- antenna / power
def ant_pack():
    e8 = json.load(open(VIS / "exp8_physical_extras.json"))
    jdump("ant.json", {
        "cpu": e8["cpu_antenna_drc_convergence"],
        "gpu": e8["gpu_antenna_drc_convergence"],
        "wire": e8["cpu_wirelength_and_vias"],
        "note": "违例数量来自真实日志；演示中的落点按真实版图密度采样，仅作示意。",
    })


def power_pack():
    e4 = json.load(open(VIS / "exp4_ppa_energy.json"))
    data = {
        "cpu_windows": [{"op": w["operator"], "seed": w["seed"], "mw": w["total_mw"],
                         "uj": w["energy_uj"], "cyc": w.get("cycles")} for w in e4["cpu_30_windows"]],
        "gpu_windows": [{"op": w["operator"], "case": w["case_id"], "mw": w["total_mw"],
                         "dyn": w.get("dynamic_mw"), "leak": w.get("leakage_mw")} for w in e4["gpu_30_windows"]],
        "saif": e4["saif_comparison"],
        "fom": e4["fom_sqrt5"],
        "vectorless": e4["vectorless_comparison"],
        "nano": e4["fom_nano_13"],
        "modules": exp13["module_power_saif_scaled_mw"],
        "honest": exp13["honest_boundary"],
    }
    jdump("power.json", data)


# ---------------------------------------------------------------- ops / nano
def ops_pack():
    e1 = json.load(open(VIS / "exp1_ops_stats.json"))
    pr = e1["per_record"]
    keys = ["base_rtl_cyc", "cand_rtl_cyc", "base_gate_cyc", "cand_gate_cyc"]
    arrs = {k: [int(r[k]) for r in pr] for k in keys}
    opcode = {"p1": 0, "p2": 1, "p3": 2}
    cats = ["basic_01_12", "numeric_13_24", "layout_invalid_25_30", "protocol_recovery_31_34"]
    e6 = json.load(open(VIS / "exp6_factorial_2x3.json"))
    e14 = json.load(open(VIS / "exp14_inst_dna_and_scaling.json"))
    data = {
        "cycles": {k: u32(v) for k, v in arrs.items()},
        "n": len(pr),
        "op": u8([opcode.get(r["operator"], 0) for r in pr]),
        "cat": u8([cats.index(r["category"]) for r in pr]),
        "speedup": i16([round(r["gate_speedup"] * 1000) for r in pr]),
        "agg": {"cpu_gate": e1["cpu_gate_vs_base"], "cpu_rtl": e1["cpu_rtl_vs_base"],
                "gpu": e1["gpu_baseline_rtl"], "mini": e1["cpu_protocol_mini_31_32_33"],
                "parity": e1["gate_vs_rtl_parity"]},
        "factorial": [{"label": v["label"], "desc": v["description"], "total": v["total_cycles"],
                       "p3": v["p3_total_cycles"], "geo": v["geomean_vs_a0"],
                       "p3geo": v["p3_geomean_vs_a0"], "mism": v["bit_mismatches_vs_a0"],
                       "f": [v["f1_m2s_bypass"], v["f2_dot16"], v["f3_sw_s1_s7"]]}
                      for v in e6["per_corner"].values()],
        "dna": {"cats": e14["dna_categories"],
                "a0": e14["dna_a0_baseline_p3"]["pct_by_cat"],
                "a4": e14["dna_a4_candidate_p3"]["pct_by_cat"],
                "barcode0": e14["dna_a0_baseline_p3"]["barcode64_case670"],
                "barcode4": e14["dna_a4_candidate_p3"]["barcode64_case670"],
                "scaling": e14["scaling_law"]},
    }
    jdump("ops.json", data)


def nano_pack():
    e2 = json.load(open(VIS / "exp2_nano_llm.json"))
    jdump("nano.json", {
        "headline": e2["headline"],
        "sessions": e2["per_session_comparison"],
        "sqrt5": e2["sqrt5_aligned"],
        "gpu_gate": e2["gpu_gate_13_parity"],
        "gpu_rtl": {k: e2["gpu_rtl"][k] for k in ["sessions_total", "token_mismatches", "bit_identical",
                                                  "total_cycles", "total_e2e_ms", "overall_output_tok_per_s_with_eos"]},
        "modes": e2["modes"],
    })


# ---------------------------------------------------------------- git
def git_pack():
    root = str(ROOT)
    fmt = "%H%x1f%P%x1f%ct%x1f%cI%x1f%s"
    raw = subprocess.run(["git", "-C", root, "log", "--all", "--date-order", f"--pretty=format:{fmt}"],
                         capture_output=True, text=True, encoding="utf-8").stdout
    commits = {}
    for ln in raw.splitlines():
        if not ln.strip():
            continue
        h, parents, ct, iso, subj = ln.split("\x1f")
        commits[h] = {"h": h, "p": [p for p in parents.split() if p], "t": int(ct), "iso": iso, "s": subj}
    # decoration -> refs per commit
    dec = subprocess.run(["git", "-C", root, "log", "--all", "--date-order", "--decorate=short", "--pretty=format:%H%x1f%D"],
                         capture_output=True, text=True, encoding="utf-8").stdout
    for ln in dec.splitlines():
        if "\x1f" not in ln:
            continue
        h, d = ln.split("\x1f", 1)
        if h in commits:
            commits[h]["refs"] = [x.strip() for x in d.split(",") if x.strip() and not x.strip().startswith("HEAD")]
    refs = subprocess.run(["git", "-C", root, "for-each-ref", "--format=%(refname:short) %(objectname)"],
                          capture_output=True, text=True, encoding="utf-8").stdout
    heads = {}
    for ln in refs.splitlines():
        parts = ln.split()
        if len(parts) == 2:
            heads[parts[0]] = parts[1]
    # keep only commits reachable from real branches (drop stash/WIP pseudo-commits)
    allowed = set()
    for name in ["main", "origin/review/v12-p3-innovus", "vortex-nano-rtlsim", "backup-restructured",
                 "origin/vortex-nano-rtlsim", "origin/main"]:
        if name in heads:
            out = subprocess.run(["git", "-C", root, "rev-list", heads[name]], capture_output=True, text=True,
                                 encoding="utf-8").stdout
            allowed |= set(out.split())
    commits = {h: c for h, c in commits.items() if h in allowed}
    for c in commits.values():
        c["p"] = [p for p in c["p"] if p in commits]
    # --- graph lanes: main first-parent spine = 0, merge side-branches get their own lanes
    lane_of = {}

    def walk(h, lane):
        while h and h in commits and h not in lane_of:
            lane_of[h] = lane
            ps = commits[h]["p"]
            h = ps[0] if ps else None

    if "main" in heads:
        walk(heads["main"], 0)
    spare = [1, -1, 2, -2, 3]
    for c in sorted(commits.values(), key=lambda x: -x["t"]):
        if len(c["p"]) > 1:
            for p in c["p"][1:]:
                if p in commits and p not in lane_of:
                    walk(p, spare.pop(0) if spare else 4)
    for name in ["origin/review/v12-p3-innovus", "vortex-nano-rtlsim", "backup-restructured",
                 "origin/vortex-nano-rtlsim", "origin/main"]:
        if name in heads and heads[name] not in lane_of:
            walk(heads[name], spare.pop(0) if spare else 4)
    for h, c in commits.items():
        c["lane"] = lane_of.get(h, 4)
    # churn (insertions + deletions) per commit
    num = subprocess.run(["git", "-C", root, "log", "--all", "--numstat", "--format=C%x1f%H"],
                         capture_output=True, text=True, encoding="utf-8").stdout
    cur = None
    churn = {}
    for ln in num.splitlines():
        if ln.startswith("C\x1f"):
            cur = ln[2:]
            churn.setdefault(cur, 0)
        elif cur and "\t" in ln:
            p = ln.split("\t")
            if p[0].isdigit():
                churn[cur] += int(p[0])
            if p[1].isdigit():
                churn[cur] += int(p[1])
    for h, c in commits.items():
        c["churn"] = churn.get(h, 0)
    ts = sorted(c["t"] for c in commits.values())
    data = {"commits": list(commits.values()), "n": len(commits), "first": ts[0], "last": ts[-1],
            "branches": [{"n": "main", "lane": 0}, {"n": "review/v12", "lane": 1},
                         {"n": "vortex-nano", "lane": -1}, {"n": "backup", "lane": 2}],
            "repo": {"commits": len(commits), "span_days": round((ts[-1] - ts[0]) / 86400, 1)}}
    jdump("git.json", data)


def commercial_pack():
    e = json.load(open(VIS / "exp16_commercial_crossval.json"))
    sta = e["sta_comparison"]
    def trim(which):
        x = sta[which]
        keys = ["setup_wns_ns", "hold_wns_ns", "setup_tns", "hold_tns", "setup_tns_ns", "hold_tns_ns",
                "setup_viol_num", "hold_viol_num", "msg_counts", "elapsed_seconds", "cpu_seconds"]
        return {k: x[k] for k in keys if k in x}
    data = {
        "sta": {
            "cpu_open": trim("cpu_opensta"), "cpu_pt": trim("cpu_primetime"),
            "gpu_open": trim("gpu_opensta"), "gpu_pt": trim("gpu_primetime"),
            "cpu_delta": sta["cpu_delta_pt_minus_opensta_ns"],
            "gpu_delta": sta["gpu_delta_pt_minus_opensta_ns"],
            "matched_paths": sta["matched_paths"],
        },
        "formality": e["formal_equivalence"]["formality_cpu"],
        "conformal": e["formal_equivalence"]["conformal_cpu"],
        "simulation": e["simulation"],
        "curation": e["curation_notes"],
    }
    jdump("commercial.json", data)


def problem_cost_pack():
    e3 = json.load(open(VIS / "exp3_arch_ablation.json"))
    b = e3["cpu_profiling"]["baseline_A0"]["p3"]
    a = e3["cpu_profiling"]["candidate_A4"]["p3"]
    jdump("problem.json", {
        "hotspots": [{"name": f["name"], "pct": f["cycle_pct"], "cycles": f["cycles"]} for f in b["functions"][:11]],
        "candidate": [{"name": f["name"], "pct": f["cycle_pct"], "cycles": f["cycles"]} for f in a["functions"][:8]],
        "profiled": {"a0_p3_cycles": b["total_profiled_cycles"], "a4_p3_cycles": a["total_profiled_cycles"]},
        "ibus_bytes": {"a0": 17608184, "a4": 1083488, "reduction_pct": 93.85},
        "p3_gate": {"base_cycles": 35130459, "cand_cycles": 5064757, "total_ratio": 6.94,
                    "geomean": 5.558, "all_geomean": 1.8515},
        "nano": {"e2e_geomean": 1.2398, "e2e_total": 1.2319, "moe_ffn": 7.4195, "sqrt5_ms": 100.54},
        "dot4": {"area_um2": 79516.3, "gates": 13892, "die_pct": 0.332, "logic_pct": 8.02},
    })
    e12 = json.load(open(VIS / "exp12_pin_compat_and_wafer_econ.json"))
    e15 = json.load(open(VIS / "exp15_edge_battery_hci.json"))
    pc = e12["pin_compatibility"]
    jdump("cost.json", {
        "wafer": e12["wafer_economics_200mm"]["nominal_summary"],
        "sweep": [{"d0": x["d0_per_cm2"], "cpu": x["cpu_murphy_yield_pct"], "gpu": x["gpu_murphy_yield_pct"]}
                  for x in e12["wafer_economics_200mm"]["defect_sweep"]],
        "wafer_spec": {"diameter_mm": 200.0, "edge_mm": 3.0, "scribe_mm": 0.08, "d0": 0.2},
        "pins": {k: pc[k] for k in ["baseline_signal_pins", "candidate_signal_pins", "matched_pins",
                                    "missing_pins", "extra_pins", "max_euclidean_delta_um",
                                    "layer_mismatches", "die_area_delta_pct"] if k in pc},
        "hci": e15["hci_metrics"], "battery": e15["battery_model"]["autonomy"],
    })


def models_and_gpu_opt_pack():
    e17 = json.load(open(VIS / "exp17_hand_model_vs_sim.json"))
    e18 = json.load(open(VIS / "exp18_gpu_sw_opt.json"))
    le = e17["b1_1_logical_effort"]
    el = e17["b1_2_elmore_wire"]
    pw = e17["b1_3_power_acv2f"]
    jdump("models_gpu.json", {
        "le": {
            "num_stages": le["num_stages"],
            "total_hand_le_gate_ns": le["total_hand_le_gate_ns"],
            "total_opensta_gate_ns": le["total_opensta_gate_ns"],
            "total_opensta_wire_ns": le["total_opensta_wire_ns"],
            "total_data_path_ns": le["total_data_path_ns"],
            "gate_sum_error_pct": le["gate_sum_error_pct"],
            "stage_mape_pct": le["stage_mape_pct"],
        },
        "elmore": {
            "spef_nets_total": el["spef_nets_total"],
            "mean_tau_err_pct": el["mean_tau_elmore_vs_sta_err_pct"],
            "mean_step50_err_pct": el["mean_step50_vs_sta_err_pct"],
            "mean_lumped_err_pct": el["mean_lumped_05rc_vs_sta_err_pct"],
        },
        "power_alpha": {
            "cpu_alpha_data": pw["cpu_saif_activity"]["alpha_data_pair_est"],
            "gpu_alpha_data": pw["gpu_saif_activity"]["alpha_full_cycle_pair"],
            "cpu_hand_sw_mw": pw["cpu_hand_total_sw_mw"],
            "gpu_hand_sw_mw": pw["gpu_hand_total_sw_mw"],
            "cpu_openroad_saif_sw_mw": pw["cpu_openroad_30saif_mw"]["switching"],
            "gpu_openroad_vec_sw_mw": pw["gpu_openroad_vectorless_mw"]["switching"],
        },
        "gpu_opt_ops": [r for r in e18["op_and_group_breakdown"] if r["key"] in ("all", "p3", "p3_ok")],
        "gpu_opt_nano": e18["nano_comparison"],
        "gpu_pt_multicorner": e18["gpu_pt_multicorner"],
        "scorecard": e18["dual_platform_scorecard"],
    })


if __name__ == "__main__":
    die_pack()
    sta_pack()
    trace_pack()
    ant_pack()
    power_pack()
    ops_pack()
    nano_pack()
    git_pack()
    commercial_pack()
    problem_cost_pack()
    models_and_gpu_opt_pack()
