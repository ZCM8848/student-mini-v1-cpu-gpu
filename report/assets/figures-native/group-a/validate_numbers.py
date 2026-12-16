#!/usr/bin/env python3
"""Numeric validation for native group-a figures (figures 1, 2, 3, 22).

Reads only the project's source JSON/JSONL files.  Prints the key values that the
figures encode so they can be checked against the manifest and the report text.
"""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
EXP = ROOT / "visualizations" / "experiments"
RES = ROOT / "deliverables/p3-optimize/cpu_evidence/results"


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def load_jsonl(p):
    out = {}
    bad = 0
    for line in Path(p).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            bad += 1
            continue
        try:
            x = json.loads(line)
        except Exception:
            bad += 1
            continue
        if "ordinal" in x:
            out[x["ordinal"]] = x
    return out, bad


print("== Figure 1: exp5_physical_sta.json ==")
e5 = load(EXP / "exp5_physical_sta.json")
cp, gp = e5["cpu_physical_summary"], e5["gpu_physical_summary"]
cpu_die, gpu_die = cp["die_area_um2"] / 1e6, gp["die_area_mm2"]
cpu_placed, gpu_placed = cp["physical_metrics"]["design_area_um2"] / 1e6, gp["design_area_um2"] / 1e6
cpu_macro = sum(m["area_um2"] for m in e5["cpu_def_geometry"]["macros"]) / 1e6
gpu_macro = sum(m["area_um2"] for m in e5["gpu_def_geometry"]["macros"]) / 1e6
print(f"die CPU {cpu_die:.2f} mm2, GPU {gpu_die:.2f} mm2, ratio {gpu_die / cpu_die:.3f}")
print(f"placed CPU {cpu_placed:.4f} mm2 ({cpu_placed / cpu_die * 100:.1f}%), GPU {gpu_placed:.4f} mm2 ({gpu_placed / gpu_die * 100:.1f}%)")
print(f"macro CPU {cpu_macro:.4f} mm2 = {cpu_macro / cpu_placed * 100:.2f}% of placed; GPU {gpu_macro:.4f} mm2 = {gpu_macro / gpu_placed * 100:.2f}% of placed")
print(f"other placed CPU {cpu_placed - cpu_macro:.4f}, GPU {gpu_placed - gpu_macro:.4f}; unfilled CPU {cpu_die - cpu_placed:.4f}, GPU {gpu_die - gpu_placed:.4f}")
for name, geo in (("CPU", "cpu_def_geometry"), ("GPU", "gpu_def_geometry")):
    from collections import defaultdict
    a, c = defaultdict(float), defaultdict(int)
    for m in e5[geo]["macros"]:
        key = "ROM" if "rom" in m["cell"] else m["cell"]
        a[key] += m["area_um2"] / 1e6
        c[key] += 1
    print(name, {k: f"{a[k]:.4f} mm2 x{c[k]}" for k in sorted(a)})
e11 = load(EXP / "exp11_cpu_gds_and_area.json")
print("exp11 cross-check:", e11["summary_totals_um2"])

print("\n== Figure 2: quadrants ==")
e1 = load(EXP / "exp1_ops_stats.json")
br, bg = e1["cpu_rtl_vs_base"], e1["cpu_gate_vs_base"]
for g in ("p1", "p2", "p3", "all"):
    print(g, "base RTL", br[g]["base_total_cycles"], "base Gate", bg[g]["base_total_cycles"],
          "| cand RTL", br[g]["cand_total_cycles"], "cand Gate", bg[g]["cand_total_cycles"],
          f"| base overhead {(bg[g]['base_total_cycles'] / br[g]['base_total_cycles'] - 1) * 100:+.2f}%",
          f"cand overhead {(bg[g]['cand_total_cycles'] / br[g]['cand_total_cycles'] - 1) * 100:+.3f}%")
e2 = load(EXP / "exp2_nano_llm.json")
for k in ("cpu_base_rtl", "cpu_base_gate", "cpu_cand_rtl", "cpu_cand_gate"):
    print("nano", k, e2["modes"][k]["total_cycles"])
sm = load(RES / "summary.json")["soc_4grid"]
print("summary.json 4-grid totals:",
      {k: sm[k]["ops_all_cycles_sum"] for k in ("baseline_rtl", "baseline_gate", "candidate_rtl", "candidate_gate")})

print("\n== Figure 2 parity check (candidate Gate vs RTL, per question) ==")
pr = e1["per_record"]
neq = [r for r in pr if r["cand_gate_cyc"] != r["cand_rtl_cyc"]]
print("exp1 per_record: differing questions", len(neq), "/", len(pr),
      "total diff", sum(r["cand_gate_cyc"] - r["cand_rtl_cyc"] for r in pr))
byop = {}
for r in pr:
    b = byop.setdefault(r["operator"], [0, 0, 0])
    b[0] += 1
    if r["cand_gate_cyc"] != r["cand_rtl_cyc"]:
        b[1] += 1
    b[2] += r["cand_gate_cyc"] - r["cand_rtl_cyc"]
print("exp1 per_record by operator [n, differing, cycle diff]:", byop)
q = {}
for k, p in (("br", "baseline/rtl/base_rtl_ops_all.jsonl"), ("bg", "baseline/gate/base_gate_ops_all.jsonl"),
             ("cr", "candidate/rtl/cand_rtl_ops_all.jsonl"), ("cg", "candidate/gate/cand_gate_ops_all.jsonl")):
    q[k], bad = load_jsonl(RES / p)
    print(k, "records", len(q[k]), "sum cycles", sum(v["cycles"] for v in q[k].values()), "bad lines", bad)
print("raw JSONL: cand gate!=rtl", sum(1 for o in q["cr"] if q["cr"][o]["cycles"] != q["cg"][o]["cycles"]),
      "sum diff", sum(q["cg"][o]["cycles"] - q["cr"][o]["cycles"] for o in q["cr"]),
      "instruction diffs", sum(1 for o in q["cr"] if q["cr"][o]["instructions"] != q["cg"][o]["instructions"]),
      "bit diffs", sum(1 for o in q["cr"] if q["cr"][o]["bits"] != q["cg"][o]["bits"]))
print("raw JSONL: base gate>rtl", sum(1 for o in q["br"] if q["bg"][o]["cycles"] > q["br"][o]["cycles"]),
      "sum diff", sum(q["bg"][o]["cycles"] - q["br"][o]["cycles"] for o in q["br"]))

print("\n== Figure 3: exp7_waveform_traces.json ==")
e7 = load(EXP / "exp7_waveform_traces.json")
d4, m32, m33 = e7["dot4_wishbone_burst"], e7["mini32_uart_backpressure"], e7["mini33_async_reset_recovery"]
print("dot4 n", len(d4), "read cycles", [(x["cyc"], x["adr"], x["miso_i32"], x["tag"]) for x in d4 if x["tag"].startswith("RD")])
print("dot4 ack==cyc_stb all:", all(x["ack"] == x["cyc_stb"] for x in d4))
print("mini32 n", len(m32), "cycles", m32[0]["cyc"], m32[-1]["cyc"], "ready=0 cycles", sum(1 for x in m32 if x["ready"] == 0),
      "data set", sorted({hex(x["data"]) for x in m32}), "last ready=0", max(x["cyc"] for x in m32 if x["ready"] == 0),
      "first ready=1", min(x["cyc"] for x in m32 if x["ready"] == 1))
print("mini33 n", len(m33), "cycles", m33[0]["cyc"], m33[-1]["cyc"], "reset=1 cycles", sum(1 for x in m33 if x["reset"] == 1),
      "reset span", min(x["cyc"] for x in m33 if x["reset"] == 1), max(x["cyc"] for x in m33 if x["reset"] == 1),
      "valid=1 cycles", [x["cyc"] for x in m33 if x["valid"] == 1], "data spans",
      sorted({(hex(x["data"]),) for x in m33}))

print("\n== Figure 22: candidates.json ==")
c = load(RES / "candidates.json")
for e in c["entries"]:
    print({k: e.get(k) for k in ("id", "status", "parent", "cycles_1000_ops", "geomean_speedup_vs_a0",
                                 "reg_gt_5pct_count", "max_ratio_vs_a0")})
    if "promotion_gates" in e:
        print("  promotion_gates", sum(1 for v in e["promotion_gates"].values() if v), "/", len(e["promotion_gates"]))
