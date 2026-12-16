#!/usr/bin/env python3
"""Native rebuild of report figures 5, 7, 8, 9, 17 (group-b).

Every value is read or recomputed from the project's source JSON/JSONL data;
no old figure bitmap is embedded, traced, cropped or recoloured.
Shared style: report/native/plot_style.py.
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "report" / ".figdeps"))
sys.path.insert(0, str(ROOT / "report" / "native"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import NullLocator

from plot_style import apply_style, C, style_axes, save, panel_label

EXP = ROOT / "visualizations" / "experiments"
GPU_OPT = ROOT / "deliverables" / "gpu-p3-optimize" / "results" / "optimized" / "rtl" / "gpu.json"
OUT = Path(__file__).resolve().parent
LBL = dict(facecolor="white", edgecolor="none", alpha=1.0, pad=0.7)


def load(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def geomean(vals) -> float:
    return math.exp(sum(math.log(v) for v in vals) / len(vals))


def bootstrap_ci(vals, n: int = 2000, seed: int = 42):
    """Paired percentile bootstrap of the geometric mean (same recipe as exp1)."""
    rng = random.Random(seed)
    logs = [math.log(v) for v in vals]
    m = len(logs)
    out = []
    for _ in range(n):
        s = 0.0
        for _ in range(m):
            s += logs[rng.randrange(m)]
        out.append(math.exp(s / m))
    out.sort()
    return out[int(0.025 * n)], out[int(0.975 * n)]


def panel_head(fig, ax, label: str, title: str) -> None:
    panel_label(fig, ax, label, dx=-0.02, dy=1.0)
    ax.set_title(title, loc="left", fontsize=9.5, pad=6, color=C["ink"])


def finish_ticks(ax, labelsize: float = 8.5) -> None:
    ax.tick_params(axis="both", labelsize=labelsize)


def tight_layout(fig, wspace: float = 0.08, hspace: float = 0.08) -> None:
    eng = fig.get_layout_engine()
    if eng is not None:
        eng.set(w_pad=0.04, h_pad=0.05, wspace=wspace, hspace=hspace)


# ---------------------------------------------------------------------------
# Figure 5  (old fig08_ablation_amdahl_synergy.png)  -- exp3 A0-A4 + Amdahl
# ---------------------------------------------------------------------------
def make_fig05() -> None:
    e3 = load(EXP / "exp3_arch_ablation.json")
    cfg = e3["ablation"]["configs"]
    amd = e3["ablation"]["amdahl_analysis"]["p3_ok_250"]
    keys = ["A0", "A1", "A2", "A3", "A4"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.45, 3.55), layout="constrained",
                                   gridspec_kw={"width_ratios": [1.2, 1.0]})
    tight_layout(fig, wspace=0.08)

    # (a) A0..A4 ladder: All-1000 geomean and P3-OK speedup
    bar_col = {"A0": C["light"], "A1": C["cpu_base"], "A2": C["amber"],
               "A3": C["cpu_base"], "A4": C["cpu_opt"]}
    ylabels = ["A0\n基线", "A1\n+m2s 旁路", "A2\n+m2s+dot16", "A3\n+软件 S1–S7", "A4\n全部三项"]
    ypos = np.arange(len(keys))[::-1]
    for i, k in enumerate(keys):
        gm = cfg[k]["geomean_speedup_vs_a0"]
        p3 = cfg[k]["by_operator"]["p3"]["speedup_ok_vs_a0"]
        col = bar_col[k]
        ax1.barh(ypos[i] + 0.19, gm, height=0.34, color=col, alpha=0.38, edgecolor=col,
                 linewidth=0.6, zorder=2)
        ax1.barh(ypos[i] - 0.19, p3, height=0.34, color=col, alpha=0.95, edgecolor="none", zorder=2)
        ax1.text(gm + 0.09, ypos[i] + 0.19, f"{gm:.2f}×", va="center", ha="left",
                 fontsize=8.0, color=C["sub"], bbox=LBL)
        ax1.text(p3 + 0.09, ypos[i] - 0.19, f"{p3:.2f}×", va="center", ha="left",
                 fontsize=8.5, fontweight="bold", color=C["ink"], bbox=LBL)
    ax1.set_yticks(ypos, ylabels, fontsize=8.5)
    ax1.set_ylim(-0.65, 4.75)
    ax1.set_xlim(0, 6.5)
    ax1.set_xticks([0, 1, 2, 3, 4, 5, 6])
    ax1.set_xlabel("相对 A0 加速比（×）")
    style_axes(ax1, grid="x")
    finish_ticks(ax1)
    ax1.tick_params(axis="y", length=0)
    h1 = Patch(facecolor=C["cpu_base"], alpha=0.38, edgecolor=C["cpu_base"], linewidth=0.6,
               label="All-1000 几何平均")
    h2 = Patch(facecolor=C["cpu_opt"], alpha=0.95, edgecolor=C["cpu_opt"],
               label="P3 正常 250 题")
    ax1.legend(handles=[h1, h2], loc="upper right", fontsize=8.0, handlelength=1.1,
               handletextpad=0.4, borderaxespad=0.2, labelspacing=0.25)
    panel_head(fig, ax1, "(a)", "五档消融阶梯（RTL，1000 题）")

    # (b) P3-OK (250 cases) cycles: naive product vs measured synergy
    a0 = amd["A0_cycles"]
    a2 = amd["A2_m2s_dot16_cycles"]
    a3 = amd["A3_sw_only_cycles"]
    a4 = amd["A4_full_cand_cycles"]
    naive = amd["naive_multiplicative_estimate_A2_x_A3"]
    s2 = cfg["A2"]["by_operator"]["p3"]["speedup_ok_vs_a0"]
    s3 = cfg["A3"]["by_operator"]["p3"]["speedup_ok_vs_a0"]
    s4 = cfg["A4"]["by_operator"]["p3"]["speedup_ok_vs_a0"]
    naive_cycles = a0 / naive
    labels = ["A0\n基线", "A2\n硬件", "A3\n仅软件", "朴素\nA2×A3", "A4\n实测"]
    vals = [a0, a2, a3, naive_cycles, a4]
    sps = [1.0, s2, s3, naive, s4]
    cols = [C["light"], C["amber"], C["cpu_base"], C["white"], C["cpu_opt"]]
    edges = [C["light"], C["amber"], C["cpu_base"], C["sub"], C["cpu_opt"]]
    xs = np.arange(5)
    vals_m = [v / 1e6 for v in vals]
    bars = ax2.bar(xs, vals_m, width=0.58, color=cols, edgecolor=edges, linewidth=1.0, zorder=2)
    bars[3].set_linestyle((0, (4, 2)))
    for x, v, sp in zip(xs, vals, sps):
        ax2.text(x, v / 1e6 + 1.0, f"{v / 1e6:.2f}M\n({sp:.2f}×)", ha="center", va="bottom",
                 fontsize=8.0, color=C["ink"], linespacing=1.05, bbox=LBL)
    ax2.set_xticks(xs, labels, fontsize=8.5)
    ax2.set_ylim(0, 30.5)
    ax2.set_yticks([0, 5, 10, 15, 20, 25])
    ax2.set_ylabel("P3 正常用例总周期（M Cycles）")
    style_axes(ax2, grid="y")
    finish_ticks(ax2)
    ax2.tick_params(axis="x", length=0)
    ax2.set_xlabel(f"朴素相乘 {naive:.2f}× → 实测 {s4:.2f}×（+{(s4 / naive - 1) * 100:.1f}%）\n"
                   f"硬件组合边际：A0→A2 +{(s2 - 1) * 100:.1f}%，A3→A4 +{(s4 / s3 - 1) * 100:.1f}%",
                   fontsize=8.0, linespacing=1.35)
    panel_head(fig, ax2, "(b)", "P3 协同：硬件在软件清除瓶颈后释放")

    save(fig, str(OUT / "fig05.png"))


# ---------------------------------------------------------------------------
# Figure 7  (old fig01_ops_geomean_ci.png) -- CPU/GPU operator geomeans + CI
# ---------------------------------------------------------------------------
def make_fig07() -> None:
    e1 = load(EXP / "exp1_ops_stats.json")
    gpu = load(GPU_OPT)
    cpu = e1["cpu_gate_vs_base"]
    cpu_all = cpu["all"]

    cdefs = [("p1", "P1\n330 题"), ("p2", "P2\n340 题"), ("p3", "P3\n330 题"),
             ("all", "All-1000\n1000 题")]
    gdefs = [
        ("p1", "P1\n330 题", lambda r: r["operator"] == "p1", "p1"),
        ("p2", "P2\n340 题", lambda r: r["operator"] == "p2", "p2"),
        ("p3", "P3 全部\n330 题", lambda r: r["operator"] == "p3", "p3"),
        ("p3_ok", "P3 正常\n250 题",
         lambda r: r["operator"] == "p3" and r["actual_status"] == "OK", "p3_ok"),
        ("all", "All-1000\n1000 题", lambda r: True, None),
    ]
    grecs = gpu["records"]
    gstats = []
    for key, lbl, filt, opkey in gdefs:
        vals = [r["speedup"] for r in grecs if filt(r)]
        gm = geomean(vals)
        stored = gpu["groups"]["all"]["geomean_speedup"] if opkey is None else gpu["by_operator"][opkey]["geomean_speedup"]
        assert abs(gm - stored) < 1e-9, (key, gm, stored)
        lo, hi = bootstrap_ci(vals)
        gstats.append((lbl, gm, lo, hi))

    fig = plt.figure(figsize=(6.45, 4.5), layout="constrained")
    gs = fig.add_gridspec(2, 2, height_ratios=[2.5, 1.0], hspace=0.12, wspace=0.10)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    ax3 = fig.add_subplot(gs[1, :])
    tight_layout(fig, wspace=0.10, hspace=0.10)

    # (a) CPU gate
    for i, (k, lbl) in enumerate(cdefs):
        gm = cpu[k]["geomean_speedup"]
        lo, hi = cpu[k]["bootstrap95_ci"]
        ax1.bar(i, gm, width=0.55, color=C["cpu_opt"], zorder=2)
        ax1.errorbar(i, gm, yerr=[[gm - lo], [hi - gm]], fmt="none", ecolor=C["ink"],
                     elinewidth=1.0, capsize=2.5, capthick=1.0, zorder=4)
        ax1.text(i, hi + 0.16, f"{gm:.2f}×", ha="center", va="bottom", fontsize=8.5,
                 fontweight="bold", color=C["ink"], bbox=LBL)
    ax1.axhline(1.0, color=C["light"], lw=0.9, ls=(0, (3, 3)), zorder=1)
    ax1.set_xticks(range(4), [lbl for _, lbl in cdefs], fontsize=8.5)
    ax1.set_ylim(0, 6.6)
    ax1.set_yticks([0, 1, 2, 3, 4, 5, 6])
    ax1.set_ylabel("加速比（基线 ÷ 优化，×）")
    style_axes(ax1, grid="y")
    finish_ticks(ax1)
    ax1.tick_params(axis="x", length=0)
    base_ref = Line2D([0], [0], color=C["light"], lw=1.0, ls=(0, (3, 3)), label="1.0× 基线")
    ax1.legend(handles=[base_ref], loc="upper left", fontsize=8.0, handlelength=1.4,
               handletextpad=0.4, borderaxespad=0.2)
    panel_head(fig, ax1, "(a)", "CPU 门级（v5）· 误差线为 95% CI")

    # (b) GPU optimized
    for i, (lbl, gm, lo, hi) in enumerate(gstats):
        ax2.bar(i, gm, width=0.55, color=C["gpu_opt"], zorder=2)
        ax2.errorbar(i, gm, yerr=[[gm - lo], [hi - gm]], fmt="none", ecolor=C["ink"],
                     elinewidth=1.0, capsize=2.5, capthick=1.0, zorder=4)
        ax2.text(i, hi + 0.07, f"{gm:.2f}×", ha="center", va="bottom", fontsize=8.5,
                 fontweight="bold", color=C["ink"], bbox=LBL)
    ax2.axhline(1.0, color=C["light"], lw=0.9, ls=(0, (3, 3)), zorder=1)
    ax2.set_xticks(range(5), [lbl for lbl, *_ in gstats], fontsize=8.5)
    ax2.set_ylim(0, 2.95)
    ax2.set_yticks([0, 0.5, 1.0, 1.5, 2.0, 2.5])
    style_axes(ax2, grid="y")
    finish_ticks(ax2)
    ax2.tick_params(axis="x", length=0)
    ax2.legend(handles=[base_ref], loc="upper left", fontsize=8.0, handlelength=1.4,
               handletextpad=0.4, borderaxespad=0.2)
    panel_head(fig, ax2, "(b)", "GPU 优化 · 误差线为 95% CI")

    # (c) total 1000-case hardware cycles, before vs after
    rows = [
        ("CPU 基线", cpu_all["base_total_cycles"], C["cpu_base"], f"{cpu_all['base_total_cycles'] / 1e6:.2f}M"),
        ("CPU 优化", cpu_all["cand_total_cycles"], C["cpu_opt"],
         f"{cpu_all['cand_total_cycles'] / 1e6:.2f}M（{cpu_all['total_cycle_speedup']:.2f}×）"),
        ("GPU 基线", gpu["total_cycles_base"], C["gpu_base"], f"{gpu['total_cycles_base'] / 1e6:.2f}M"),
        ("GPU 优化", gpu["total_cycles_opt"], C["gpu_opt"],
         f"{gpu['total_cycles_opt'] / 1e6:.2f}M（{gpu['total_speedup_ratio']:.2f}×）"),
    ]
    yr = np.arange(4)[::-1]
    for y, (lbl, val, col, txt) in zip(yr, rows):
        ax3.barh(y, val / 1e6, height=0.56, color=col, zorder=2)
        ax3.text(val / 1e6 + 2.5, y, txt, va="center", ha="left", fontsize=8.0,
                 color=C["ink"], fontweight="bold" if "优化" in lbl else "normal", bbox=LBL)
    ax3.set_yticks(yr, [r[0] for r in rows], fontsize=8.5)
    ax3.tick_params(axis="y", length=0)
    ax3.set_xlim(0, 235)
    ax3.set_xticks([0, 50, 100, 150, 200])
    ax3.set_ylim(-0.65, 3.65)
    ax3.set_xlabel("1000 题硬件总周期（M Cycles，@100 MHz）")
    style_axes(ax3, grid="x")
    finish_ticks(ax3)
    panel_head(fig, ax3, "(c)", "全集总周期：优化前后")

    save(fig, str(OUT / "fig07.png"))


# ---------------------------------------------------------------------------
# Figure 8  (old fig02_ops_1000_strip_cdf.png) -- 1000-case strips + ECDF
# ---------------------------------------------------------------------------
def make_fig08() -> None:
    e1 = load(EXP / "exp1_ops_stats.json")
    gpu = load(GPU_OPT)
    cpu_recs = e1["per_record"]
    gpu_recs = gpu["records"]

    fig = plt.figure(figsize=(6.45, 6.3), layout="constrained")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.05, 0.9], hspace=0.12, wspace=0.10)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    ax3 = fig.add_subplot(gs[1, :])
    tight_layout(fig, wspace=0.10, hspace=0.12)

    op_order = ["p1", "p2", "p3"]
    rng = random.Random(20261216)
    specs = [
        (ax1, cpu_recs, "gate_speedup", "CPU 门级", C["cpu_opt"], "(a)"),
        (ax2, gpu_recs, "speedup", "GPU 优化", C["gpu_opt"], "(b)"),
    ]
    yticks = [1.0, 1.5, 2.0, 3.0, 5.0, 8.0, 10.0]
    for ax, recs, key, plabel, p3col, lab in specs:
        opcol = {"p1": C["cpu_base"], "p2": C["amber"], "p3": p3col}
        for xi, op in enumerate(op_order):
            vals = [r[key] for r in recs if r["operator"] == op]
            xs = [xi + rng.uniform(-0.30, 0.30) for _ in vals]
            ax.scatter(xs, vals, s=4.0, color=opcol[op], alpha=0.62, linewidths=0, zorder=3,
                       label=f"{op.upper()}  {len(vals)} 题")
        nslower = sum(1 for r in recs if r[key] < 1.0)
        maxratio = max(1.0 / r[key] for r in recs)
        minsp = min(r[key] for r in recs)
        ax.axhline(1.0, color=C["light"], lw=0.9, ls=(0, (3, 3)), zorder=1)
        ax.set_yscale("log")
        ax.set_ylim(0.965, 11.5)
        ax.set_yticks(yticks, ["1×", "1.5×", "2×", "3×", "5×", "8×", "10×"])
        ax.yaxis.set_minor_locator(NullLocator())
        ax.set_xlim(-0.55, 2.55)
        ax.set_xticks(range(3), ["P1", "P2", "P3"], fontsize=8.5)
        ax.tick_params(axis="x", length=0)
        style_axes(ax, grid="y")
        ax.yaxis.grid(False, which="minor")
        finish_ticks(ax)
        if lab == "(a)":
            ax.set_ylabel("单题加速比（基线 ÷ 优化，对数）")
        handles = [Line2D([0], [0], marker="o", linestyle="none", markersize=4.2,
                          markerfacecolor=opcol[o], markeredgecolor="none",
                          label=f"{o.upper()}  {sum(1 for r in recs if r['operator'] == o)} 题")
                   for o in op_order]
        ax.legend(handles=handles, loc="upper left", fontsize=8.0, handletextpad=0.25,
                  columnspacing=0.8, labelspacing=0.25, borderaxespad=0.2,
                  title=f"{nslower}/1000 略低于 1.0×（最大 +{(maxratio - 1) * 100:.2f}%）",
                  title_fontsize=8.0, alignment="left")
        panel_head(fig, ax, lab, f"{plabel}：1000 题逐题加速比")

    # (c) ECDF: all cases and P3 only, both platforms
    def ecdf(vals):
        sv = sorted(vals)
        return sv, [(i + 1) / len(sv) * 100.0 for i in range(len(sv))]

    series = [
        ([r["gate_speedup"] for r in cpu_recs], C["cpu_opt"], "-", "CPU 全部 1000 题", 1.8),
        ([r["speedup"] for r in gpu_recs], C["gpu_opt"], "-", "GPU 全部 1000 题", 1.8),
        ([r["gate_speedup"] for r in cpu_recs if r["operator"] == "p3"], C["cpu_opt"],
         (0, (4, 2)), "CPU P3 330 题", 1.1),
        ([r["speedup"] for r in gpu_recs if r["operator"] == "p3"], C["gpu_opt"],
         (0, (4, 2)), "GPU P3 330 题", 1.1),
    ]
    for vals, col, ls, lbl, lw in series:
        xs, ys = ecdf(vals)
        ax3.plot(xs, ys, color=col, lw=lw, ls=ls, drawstyle="steps-post", label=lbl, zorder=3)
    ax3.axvline(1.0, color=C["light"], lw=0.9, ls=(0, (3, 3)), zorder=1)
    ax3.set_xscale("log")
    ax3.set_xlim(0.965, 11.5)
    ax3.set_xticks([1.0, 1.5, 2.0, 3.0, 5.0, 8.0, 10.0],
                   ["1×", "1.5×", "2×", "3×", "5×", "8×", "10×"])
    ax3.xaxis.set_minor_locator(NullLocator())
    ax3.xaxis.grid(False, which="minor")
    ax3.set_ylim(0, 102)
    ax3.set_yticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100"])
    ax3.set_xlabel("单题加速比（对数横轴）")
    ax3.set_ylabel("累积占比（%）")
    style_axes(ax3, grid="both")
    finish_ticks(ax3)
    ax3.legend(loc="lower right", ncol=2, fontsize=8.0, handlelength=1.6,
               columnspacing=1.0, handletextpad=0.4, labelspacing=0.25, borderaxespad=0.3)
    all_vals = [r["gate_speedup"] for r in cpu_recs] + [r["speedup"] for r in gpu_recs]
    ax3.text(0.01, 0.97, f"2000 个点中低于 0.95× 的用例：{sum(1 for v in all_vals if v < 0.95)} 个",
             transform=ax3.transAxes, ha="left", va="top", fontsize=8.0, color=C["sub"])
    panel_head(fig, ax3, "(c)", "经验累积分布：全部 1000 题（实线）与 P3 330 题（虚线）")

    save(fig, str(OUT / "fig08.png"))


# ---------------------------------------------------------------------------
# Figure 9  (old fig03_category_matrix_protocol.png) -- 4 categories + protocol
# ---------------------------------------------------------------------------
def make_fig09() -> None:
    e1 = load(EXP / "exp1_ops_stats.json")
    gpu = load(GPU_OPT)
    gsum = load(ROOT / "report" / "data" / "gpu_summary.json")
    csum = load(ROOT / "report" / "data" / "cpu_summary.json")
    cg = e1["cpu_gate_vs_base"]
    grecs = gpu["records"]

    cats = [
        ("basic_01_12", "基础功能\n01–12", 360),
        ("numeric_13_24", "数值边界\n13–24", 360),
        ("layout_invalid_25_30", "布局/非法\n25–30", 180),
        ("protocol_recovery_31_34", "协议/恢复\n31–34", 100),
    ]
    cpu_passed_total = csum["soc_4grid"]["candidate_gate"]["ops_passed"]
    assert cpu_passed_total == 1000 and sum(c[2] for c in cats) == 1000

    cstats = []  # (label, cpu_gm, cpu_lo, cpu_hi, gpu_gm, gpu_lo, gpu_hi, count)
    for ck, lbl, count in cats:
        st = cg[ck]
        cgm = st["geomean_speedup"]
        clo, chi = st["bootstrap95_ci"]
        gvals = [r["speedup"] for r in grecs if r["category"] == ck]
        ggm = gpu["categories"][ck]["geomean_speedup"]
        assert abs(geomean(gvals) - ggm) < 1e-9
        glo, ghi = bootstrap_ci(gvals)
        gpass = gpu["categories"][ck]["passed"]
        # CPU: 1000/1000 passed in cpu_summary, and the four categories partition the
        # 1000 cases, so each category has count/count passed on the CPU gate.
        assert gpass == count
        cstats.append((lbl, cgm, clo, chi, ggm, glo, ghi, count))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.45, 3.55), layout="constrained",
                                   gridspec_kw={"width_ratios": [1.3, 1.0]})
    tight_layout(fig, wspace=0.06)

    # (a) four categories: CPU gate vs GPU geomean speedup with CI
    xs = np.arange(4)
    bw = 0.30
    dx = 0.20
    for i, (lbl, cgm, clo, chi, ggm, glo, ghi, _) in enumerate(cstats):
        ax1.bar(i - dx, cgm, width=bw, color=C["cpu_opt"], zorder=2)
        ax1.errorbar(i - dx, cgm, yerr=[[cgm - clo], [chi - cgm]], fmt="none",
                     ecolor=C["ink"], elinewidth=1.0, capsize=2.2, capthick=1.0, zorder=4)
        ax1.text(i - dx, chi + 0.06, f"{cgm:.2f}×", ha="center", va="bottom",
                 fontsize=8.0, fontweight="bold", color=C["ink"], bbox=LBL)
        ax1.bar(i + dx, ggm, width=bw, color=C["gpu_opt"], zorder=2)
        ax1.errorbar(i + dx, ggm, yerr=[[ggm - glo], [ghi - ggm]], fmt="none",
                     ecolor=C["ink"], elinewidth=1.0, capsize=2.2, capthick=1.0, zorder=4)
        ax1.text(i + dx, ghi + 0.06, f"{ggm:.2f}×", ha="center", va="bottom",
                 fontsize=8.0, fontweight="bold", color=C["ink"], bbox=LBL)
    ax1.axhline(1.0, color=C["light"], lw=0.9, ls=(0, (3, 3)), zorder=1)
    ax1.set_xticks(xs, [c[0] for c in cstats], fontsize=8.5)
    ax1.tick_params(axis="x", length=0)
    ax1.set_ylim(0, 2.75)
    ax1.set_yticks([0, 0.5, 1.0, 1.5, 2.0, 2.5])
    ax1.set_ylabel("几何平均加速比（基线 ÷ 优化，×）")
    pass_txt = "、".join(f"{c[7]}/{c[7]}" for c in cstats)
    ax1.set_xlabel(f"通过（CPU 门级 / GPU）：{pass_txt}", fontsize=8.0)
    style_axes(ax1, grid="y")
    finish_ticks(ax1)
    handles = [Patch(facecolor=C["cpu_opt"], label="CPU 门级（v5）"),
               Patch(facecolor=C["gpu_opt"], label="GPU 优化")]
    ax1.legend(handles=handles, loc="upper left", ncol=2, fontsize=8.0, handlelength=1.1,
               handletextpad=0.4, columnspacing=1.0, borderaxespad=0.2)
    panel_head(fig, ax1, "(a)", "四类用例：通过数与几何平均")

    # (b) protocol qualification matrix: MINI-31/32/33 x CPU RTL / CPU Gate / GPU
    ax2.axis("off")
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    proto_r = e1["cpu_protocol_mini_31_32_33"]["rtl"]
    proto_g = e1["cpu_protocol_mini_31_32_33"]["gate"]
    gpu_proto = gsum["protocol_qualification"]
    assert (proto_r["total_stability_violations"] == 0 and
            proto_g["total_stability_violations"] == 0 and
            gpu_proto["total_stability_violations"] == 0)
    assert proto_r["total_stalled_cycles"] == proto_g["total_stalled_cycles"]

    rows = [
        ("MINI-31", "UART 反压", 0.68, "MINI-31"),
        ("MINI-32", "17 拍持压", 0.47, "MINI-32"),
        ("MINI-33", "异步复位", 0.26, "MINI-33"),
    ]
    colnames = ["CPU\nRTL", "CPU\nGate", "GPU\n优化"]
    xcol = [0.31, 0.54, 0.77]
    cw = 0.20
    ch = 0.145
    for j, name in enumerate(colnames):
        ax2.text(xcol[j] + cw / 2, 0.87, name, ha="center", va="center", fontsize=8.0,
                 color=C["ink"], fontweight="bold")
    for mid, desc, yc, key in rows:
        ax2.text(0.0, yc + 0.045, mid, ha="left", va="center", fontsize=8.5,
                 fontweight="bold", color=C["ink"])
        ax2.text(0.0, yc - 0.06, desc, ha="left", va="center", fontsize=8.0, color=C["sub"])
        vals = [
            (proto_r["by_case_type"][key]["passed"], proto_r["by_case_type"][key]["total"]),
            (proto_g["by_case_type"][key]["passed"], proto_g["by_case_type"][key]["total"]),
            (gpu_proto["by_case_type"][key]["passed"], gpu_proto["by_case_type"][key]["total"]),
        ]
        for j, (p, t) in enumerate(vals):
            ax2.add_patch(Rectangle((xcol[j], yc - ch / 2), cw, ch, facecolor=C["green"],
                                    alpha=0.13, edgecolor=C["green"], linewidth=0.6, zorder=2))
            ax2.text(xcol[j] + cw / 2, yc, f"{p}/{t}", ha="center", va="center", fontsize=8.5,
                     fontweight="bold", color=C["green"], zorder=3)
    # total row
    yc = 0.055
    ax2.text(0.0, yc, "合计", ha="left", va="center", fontsize=8.5, fontweight="bold", color=C["ink"])
    totals = [(proto_r["passed"], proto_r["total"]), (proto_g["passed"], proto_g["total"]),
              (gpu_proto["passed"], gpu_proto["total"])]
    for j, (p, t) in enumerate(totals):
        ax2.add_patch(Rectangle((xcol[j], yc - ch / 2), cw, ch, facecolor=C["green"],
                                alpha=0.25, edgecolor=C["green"], linewidth=0.6, zorder=2))
        ax2.text(xcol[j] + cw / 2, yc, f"{p}/{t}", ha="center", va="center", fontsize=8.5,
                 fontweight="bold", color=C["green"], zorder=3)
    ax2.text(0.31, -0.03,
             f"稳定性违例 0\nCPU RTL 与 Gate 停顿 {proto_r['total_stalled_cycles']:,} 拍一致",
             transform=ax2.transAxes, ha="left", va="top", fontsize=8.0, color=C["sub"],
             linespacing=1.35)
    panel_head(fig, ax2, "(b)", "协议与复位资格（每类 30 题）")

    save(fig, str(OUT / "fig09.png"))


# ---------------------------------------------------------------------------
# Figure 17  (old fig23_factorial_2x3_orthogonal.png) -- 2^3 factorial + Yates
# ---------------------------------------------------------------------------
def make_fig17() -> None:
    e6 = load(EXP / "exp6_factorial_2x3.json")
    pc = e6["per_corner"]
    ye = e6["yates_effects_all1000"]
    yp = e6["yates_effects_p3"]

    order = ["(0, 0, 0)", "(1, 0, 0)", "(0, 1, 0)", "(1, 1, 0)",
             "(0, 0, 1)", "(1, 0, 1)", "(0, 1, 1)", "(1, 1, 1)"]
    new_corners = {"(0, 1, 0)", "(1, 0, 1)", "(0, 1, 1)"}
    short = {
        "(0, 0, 0)": "A0\n000", "(1, 0, 0)": "A1\n100", "(0, 1, 0)": "C010*\n010",
        "(1, 1, 0)": "A2\n110", "(0, 0, 1)": "A3\n001", "(1, 0, 1)": "C101*\n101",
        "(0, 1, 1)": "C011*\n011", "(1, 1, 1)": "A4\n111",
    }

    fig = plt.figure(figsize=(6.45, 6.2), layout="constrained")
    gs = fig.add_gridspec(2, 1, height_ratios=[1.05, 1.0], hspace=0.14)
    ax1 = fig.add_subplot(gs[0])
    ax2 = fig.add_subplot(gs[1])
    tight_layout(fig, hspace=0.14)

    # (a) all 8 corners: geomean (light) and total-cycle (dark) speedup
    xs = np.arange(8)
    bw = 0.36
    cols = []
    for ek in order:
        if ek in new_corners:
            cols.append(C["gpu_opt"])
        elif ek == "(1, 1, 1)":
            cols.append(C["cpu_opt"])
        else:
            cols.append(C["cpu_base"])
    for i, ek in enumerate(order):
        d = pc[ek]
        gm = d["geomean_vs_a0"]
        tot = d["speedup_total_vs_a0"]
        col = cols[i]
        ax1.bar(i - bw / 2, gm, width=bw, color=col, alpha=0.38, edgecolor=col,
                linewidth=0.6, zorder=2)
        ax1.bar(i + bw / 2, tot, width=bw, color=col, alpha=0.95, edgecolor="none", zorder=2)
        ax1.text(i + bw / 2, tot + 0.055, f"{tot:.2f}", ha="center", va="bottom",
                 fontsize=8.0, fontweight="bold", color=C["ink"], bbox=LBL)
    ax1.set_xticks(xs, [short[ek] for ek in order], fontsize=8.5)
    ax1.tick_params(axis="x", length=0)
    ax1.set_ylim(0, 3.25)
    ax1.set_yticks([0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0])
    ax1.set_ylabel("相对 A0 加速比（×）")
    style_axes(ax1, grid="y")
    finish_ticks(ax1)
    handles = [
        Patch(facecolor=C["cpu_base"], label="既有梯级角 (A0–A4)"),
        Patch(facecolor=C["gpu_opt"], label="新补全角 (*)"),
        Patch(facecolor=C["cpu_opt"], label="最终体 A4"),
    ]
    ax1.legend(handles=handles, loc="upper left", ncol=3, fontsize=8.0,
               title="浅柱：All-1000 几何平均；深柱：总周期比", title_fontsize=8.0,
               handlelength=1.1, handletextpad=0.4, columnspacing=1.2,
               borderaxespad=0.2, labelspacing=0.25)
    panel_head(fig, ax1, "(a)", "全 8 个正交配置角（实跑 8/8，0/1000 失配）")

    # (b) Yates main and interaction effects (% of A0 total cycles, negative = savings)
    terms = ["F3_sw", "F2_dot16", "F2xF3", "F1_m2s", "F1xF2", "F1xF3", "F1xF2xF3"]
    labels = {
        "F3_sw": "F3 软件 S1–S7", "F2_dot16": "F2 dot16 硬件", "F2xF3": "F2×F3 交互",
        "F1_m2s": "F1 m2s 旁路", "F1xF2": "F1×F2 交互", "F1xF3": "F1×F3 交互",
        "F1xF2xF3": "F1×F2×F3 三阶",
    }
    ypos = np.arange(len(terms))[::-1]
    for y, tk in zip(ypos, terms):
        eff = ye[tk]["pct_of_a0"]
        pe = yp[tk]["pct_of_a0"]
        col = C["cpu_base"] if tk == "F3_sw" else (C["amber"] if tk == "F2_dot16" else
              (C["cpu_opt"] if tk == "F2xF3" else C["light"]))
        ax2.barh(y, eff, height=0.56, color=col, zorder=2)
        txt = f"{eff:.2f}%（P3 {pe:.2f}%）" if tk in ("F3_sw", "F2_dot16", "F2xF3") else f"{eff:.2f}%"
        if tk == "F3_sw":
            ax2.text(eff + 1.2, y, txt, ha="left", va="center", fontsize=8.5,
                     fontweight="bold", color="white", zorder=4)
        else:
            ax2.text(eff - 1.0, y, txt, ha="right", va="center", fontsize=8.0,
                     color=C["ink"], zorder=4, bbox=LBL)
    ax2.axvline(0, color=C["sub"], lw=0.8, zorder=3)
    ax2.set_yticks(ypos, [labels[t] for t in terms], fontsize=8.5)
    ax2.tick_params(axis="y", length=0)
    ax2.set_xlim(-62, 0)
    ax2.set_xticks([-60, -45, -30, -15, 0], ["−60%", "−45%", "−30%", "−15%", "0"])
    ax2.set_xlabel("Yates 效应（占 A0 总周期，%，负值 = 节省周期）")
    style_axes(ax2, grid="x")
    finish_ticks(ax2)
    panel_head(fig, ax2, "(b)", "Yates 分解：F3 主导，F2×F3 是唯一显著交互")

    save(fig, str(OUT / "fig17.png"))


def main() -> None:
    apply_style()
    make_fig05()
    make_fig07()
    make_fig08()
    make_fig09()
    make_fig17()
    print("group-b figures done")


if __name__ == "__main__":
    main()
