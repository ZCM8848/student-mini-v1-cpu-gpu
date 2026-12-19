#!/usr/bin/env python3
"""Native regenerated figures 23-27 (report group-e).

All values are read from the project's JSON result files. No old PNG/SVG artwork
is read, cropped, traced, or embedded. Style comes from report/native/plot_style.py.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "report" / ".figdeps"))
sys.path.insert(0, str(ROOT / "report" / "native"))

import matplotlib.pyplot as plt                      # noqa: E402
from matplotlib.patches import Patch, Rectangle       # noqa: E402
from matplotlib.lines import Line2D                   # noqa: E402
from plot_style import apply_style, C, style_axes, save, panel_label  # noqa: E402

OUT = Path(__file__).resolve().parent
EXP = ROOT / "visualizations" / "experiments"

apply_style()
plt.rcParams.update({
    "axes.titlesize": 10.0,
    "axes.labelsize": 9.0,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "legend.fontsize": 8.5,
})


def load(name: str, base: Path = EXP) -> dict:
    return json.loads((base / f"{name}.json").read_text(encoding="utf-8"))


def panel(ax, title: str, letter: str) -> None:
    ax.set_title(title, loc="left", fontsize=10.0, color=C["ink"], pad=7)
    panel_label(ax.figure, ax, f"({letter})", dx=-0.02, dy=1.045)


def minus(s: str) -> str:
    return s.replace("-", "−")


def fmt_signed(v: float, nd: int = 1, unit: str = "%") -> str:
    sign = "+" if v >= 0 else "−"
    return f"{sign}{abs(v):.{nd}f}{unit}"


def fmt_num(v: float, nd: int = 1) -> str:
    if abs(v) >= 1000:
        return f"{v:,.0f}"
    if abs(v) >= 100:
        return f"{v:.{nd}f}"
    if abs(v) >= 10:
        return f"{v:.{nd}f}"
    return f"{v:.{max(nd, 2)}f}"


# ---------------------------------------------------------------------------
# Figure 23 - per-operator and per-token energy (exp4 + exp18)
# ---------------------------------------------------------------------------
def fig23() -> None:
    e4 = load("exp4_ppa_energy")
    e18 = load("exp18_gpu_sw_opt")
    po = e4["per_operator_energy"]
    f13 = e4["fom_nano_13"]
    f5 = e4["fom_sqrt5"]
    g_opt = e18["nano_comparison"]["gpu_opt"]

    fig = plt.figure(figsize=(6.5, 5.95))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.04], hspace=0.58, wspace=0.26)

    # (a) per-operator mean energy ------------------------------------------------
    ax = fig.add_subplot(gs[0, :])
    ops = [("p1", "P1 稀疏注意力"), ("p2", "P2 分段注意力"), ("p3", "P3 MoE FFN")]
    platforms = [
        ("CPU 基线", "cpu_base", "cpu_base"),
        ("CPU 候选 v5", "cpu_cand", "cpu_opt"),
        ("GPU 签核", "gpu_signoff", "gpu_opt"),
    ]
    x = np.arange(len(ops))
    width = 0.23
    low = 10.0
    for j, (lab, key, col) in enumerate(platforms):
        vals = np.array([po[op][key]["energy_uj"] for op, _ in ops])
        ax.bar(x + (j - 1) * 0.26, vals - low, bottom=low, width=width,
               color=C[col], edgecolor="white", linewidth=0.6, label=lab, zorder=2)
        for xi, v in zip(x + (j - 1) * 0.26, vals):
            ax.text(xi, v * 1.10, fmt_num(v), ha="center", va="bottom",
                    fontsize=8.0, color=C["ink"])
    ax.set_yscale("log")
    ax.set_ylim(low, 7000)
    ax.set_yticks([10, 30, 100, 300, 1000, 3000])
    ax.set_yticklabels(["10", "30", "100", "300", "1,000", "3,000"])
    ax.yaxis.set_minor_locator(plt.NullLocator())
    ax.set_ylabel("单次算子能耗（µJ，对数）")
    deltas = [po[op]["cpu_cand"]["energy_delta_pct"] for op, _ in ops]
    ax.set_xticks(x)
    ax.set_xticklabels([f"{lab}\nCPU 能量 {fmt_signed(d)}" for (_, lab), d in zip(ops, deltas)])
    ax.tick_params(axis="x", pad=4)
    style_axes(ax, grid="y")
    ax.set_xlim(-0.6, 2.6)
    ax.legend(loc="upper left", ncol=3, handlelength=1.2, columnspacing=1.0,
              handletextpad=0.5, borderaxespad=0.3)
    panel(ax, "单次算子平均能耗（30-SAIF × 1000 题均耗时）", "a")

    # (b)/(c) per-token energy split by session group ----------------------------
    def tokens(entry: dict, eos: bool) -> int:
        key = "mj_per_tok_with_eos" if eos else "mj_per_tok_without_eos"
        base = entry["cpu_base_gate"]
        return int(round(base["energy_mj"] / base[key]))

    series = [
        ("CPU 基线", "cpu_base"),
        ("CPU 候选 v5", "cpu_opt"),
        ("GPU 基线", "gpu_base"),
        ("GPU 优化", "gpu_opt"),
    ]
    offsets = [-0.40, -0.135, 0.135, 0.40]
    width = 0.17
    specs = [
        ("b", "NanoChat 13 段会话", f13),
        ("c", "NanoChat √5 问答", f5),
    ]
    b_handles = None
    for (letter, title, entry), cell in zip(specs, [gs[1, 0], gs[1, 1]]):
        ax = fig.add_subplot(cell)
        groups = [("含 EOS", True), ("去 EOS", False)]
        x = np.arange(len(groups))
        for gi, (glab, eos) in enumerate(groups):
            k = "mj_per_tok_with_eos" if eos else "mj_per_tok_without_eos"
            tok = tokens(entry, eos)
            cpu_b = entry["cpu_base_gate"][k]
            cpu_c = entry["cpu_cand_gate"][k]
            gpu_b = entry["gpu_signoff"][k]
            energy = g_opt["all13_energy_mj"] if entry is f13 else g_opt["sqrt5_energy_mj"]
            gpu_o = energy / tok
            vals = [cpu_b, cpu_c, gpu_b, gpu_o]
            for off, v, (lab, col) in zip(offsets, vals, series):
                ax.bar(gi + off, v, width=width, color=C[col], edgecolor="white",
                       linewidth=0.6, zorder=2, label=lab if gi == 0 else None)
                ax.text(gi + off, v + 0.40, f"{v:.2f}", ha="center", va="bottom",
                        fontsize=8.0, color=C["ink"])
            cpu_d = (cpu_c / cpu_b - 1) * 100
            gpu_d = (gpu_o / gpu_b - 1) * 100
            ax.text(gi, 33.2, f"CPU {fmt_signed(cpu_d)}", ha="center", va="bottom",
                    fontsize=8.0, color=C["cpu_opt"])
            ax.text(gi, 30.3, f"GPU {fmt_signed(gpu_d)}", ha="center", va="bottom",
                    fontsize=8.0, color=C["gpu_opt"])
        ax.set_ylim(0, 37.2)
        ax.set_yticks([0, 5, 10, 15, 20, 25, 30])
        if letter == "b":
            ax.set_ylabel("每输出 token 能量（mJ/tok）")
        else:
            ax.set_ylabel("")
        ax.set_xticks(x)
        ax.set_xticklabels([f"含 EOS\n{tokens(entry, True)} token", f"去 EOS\n{tokens(entry, False)} token"])
        style_axes(ax, grid="y")
        ax.set_xlim(-0.55, 1.55)
        if b_handles is None:
            b_handles = ax.get_legend_handles_labels()
        panel(ax, title, letter)
    fig.legend(*b_handles, loc="lower center", bbox_to_anchor=(0.5, 0.005), ncol=4,
               handlelength=1.2, columnspacing=1.3, handletextpad=0.5, borderaxespad=0.0)
    fig.subplots_adjust(bottom=0.13)
    save(fig, str(OUT / "fig23.png"))
    print("fig23 per-op:", {op: {k: po[op][k]["energy_uj"] for k in ("cpu_base", "cpu_cand", "gpu_signoff")} for op, _ in ops})
    print("fig23 token counts:", tokens(f13, True), tokens(f13, False), tokens(f5, True), tokens(f5, False))


# ---------------------------------------------------------------------------
# Figure 24 - post-RCX STA slack distribution, critical path, 100 MHz margins
# ---------------------------------------------------------------------------
def fig24() -> None:
    e5 = load("exp5_physical_sta")
    sta = e5["cpu_sta_tt"]
    setup = np.array(sta["setup_slacks_ns"])
    hold = np.array(sta["hold_slacks_ns"])
    cp = sta["critical_path"]["summary"]
    pm = e5["cpu_physical_summary"]["physical_metrics"]
    gpu = e5["gpu_physical_summary"]["sta_openroad_post_fill_rcx"]

    fig = plt.figure(figsize=(6.5, 5.30))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.78], hspace=0.58, wspace=0.32)

    # (a) slack histograms --------------------------------------------------------
    ax = fig.add_subplot(gs[0, 0])
    bins = np.arange(0.30, 0.901, 0.05)
    ax.hist(setup, bins=bins, color=C["cpu_opt"], edgecolor="white", linewidth=0.6,
            label="Setup", zorder=2)
    ax.hist(hold, bins=bins, color=C["cpu_base"], edgecolor="white", linewidth=0.6,
            label="Hold", zorder=3)
    ax.set_xlim(0.29, 0.90)
    ax.set_ylim(0, 950)
    ax.set_yticks([0, 200, 400, 600, 800])
    ax.set_xlabel("时序裕量 Slack（ns）")
    ax.set_ylabel("端点数（Top-1000）")
    ax.set_xticks([0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
    style_axes(ax, grid="y")
    ax.legend(loc="upper right", handlelength=1.2, borderaxespad=0.3)
    ax.text(0.02, 0.96,
            f"最差 Setup +{pm['setup_wns_ns']:.3f} ns\n最差 Hold +{pm['hold_wns_ns']:.3f} ns\nTNS = 0；全部 MET",
            transform=ax.transAxes, fontsize=8.0, color=C["sub"], ha="left", va="top",
            linespacing=1.25)
    panel(ax, "Top-1000 端点裕量分布（Post-RCX）", "a")

    # (b) 100 MHz WNS bars --------------------------------------------------------
    ax = fig.add_subplot(gs[0, 1])
    labels = ["CPU\nSetup", "CPU\nHold", "GPU\nSetup", "GPU\nHold"]
    vals = [pm["setup_wns_ns"], pm["hold_wns_ns"], gpu["setup_wns_ns"], gpu["hold_wns_ns"]]
    cols = [C["cpu_opt"], C["cpu_lt"], C["gpu_opt"], C["gpu_base"]]
    bars = ax.bar(np.arange(4), vals, width=0.56, color=cols, edgecolor="white",
                  linewidth=0.6, zorder=2)
    for xi, v in enumerate(vals):
        ax.text(xi, v + 0.006, f"+{v:.3f}", ha="center", va="bottom",
                fontsize=8.1, color=C["ink"])
    ax.set_ylim(0, 0.41)
    ax.set_yticks([0, 0.1, 0.2, 0.3, 0.4])
    ax.set_ylabel("WNS（ns）")
    ax.set_xticks(np.arange(4))
    ax.set_xticklabels(labels)
    style_axes(ax, grid="y")
    panel(ax, "100 MHz 签核裕量（OpenSTA，均 MET）", "b")

    # (c) critical path breakdown -------------------------------------------------
    ax = fig.add_subplot(gs[1, :])
    segments = [
        ("发射时钟树", cp["launch_clock_ns"], C["cpu_base"]),
        ("FF Clk→Q", cp["clk_to_q_ns"], C["amber"]),
        ("逻辑门", cp["logic_cell_ns"], C["cpu_opt"]),
        ("缓冲/驱动", cp["buffer_cell_ns"], C["gpu_base"]),
        ("RCX 金属线", cp["wire_net_ns"], C["gpu_opt"]),
    ]
    arrival = cp["data_arrival_ns"]
    seg_sum = sum(v for _, v, _ in segments)
    scale = arrival / seg_sum
    left = 0.0
    handles = []
    for lab, val, col in segments:
        w = val * scale
        ax.barh(0.0, w, left=left, height=0.42, color=col, edgecolor="white", linewidth=0.8, zorder=2)
        if w > 0.55:
            ax.text(left + w / 2, 0.0, f"{val:.2f}", ha="center", va="center",
                    fontsize=8.2, color="white", fontweight="bold")
        handles.append(Patch(facecolor=col, edgecolor="white", label=f"{lab} {val:.2f} ns"))
        left += w
    arrival_x = left
    slack = pm["setup_wns_ns"]
    required = arrival_x + slack
    ax.barh(0.0, slack, left=arrival_x, height=0.42, color=C["green"], edgecolor="white",
            linewidth=0.6, alpha=0.28, hatch="///", zorder=2)
    handles.append(Patch(facecolor=C["green"], alpha=0.28, hatch="///", edgecolor="white",
                         label=f"裕量 +{slack:.3f} ns"))
    ax.set_xlim(0, 13.4)
    ax.set_ylim(-0.45, 1.05)
    ax.set_yticks([])
    ax.set_xticks([0, 2, 4, 6, 8, 10, 12])
    ax.set_xlabel("时间（ns）")
    style_axes(ax, grid="x", spines="open")
    ax.spines["left"].set_visible(False)
    ax.axvline(required, color=C["red"], lw=0.8, ls=(0, (3, 2)), zorder=1)
    ax.axvline(arrival_x, color=C["ink"], lw=0.7, ls=(0, (1.5, 2)), zorder=1)
    ax.text(arrival_x / 2, 0.78,
            f"到达 {arrival:.2f} ns  ·  要求 {required:.2f} ns  ·  裕量 +{slack:.3f} ns"
            "（分段四舍五入合计 12.24 ns）",
            ha="center", va="center", fontsize=8.2, color=C["ink"])
    ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, -0.62), ncol=3,
              handlelength=1.2, columnspacing=1.3, handletextpad=0.5, borderaxespad=0.0)
    panel(ax, "最差 Setup 路径延迟构成（_73544_ → data_mem_quad3）", "c")
    save(fig, str(OUT / "fig24.png"))
    print("fig24 WNS:", vals, "cp:", cp, "arrival/required/slack:", arrival, required, slack)
    print("fig24 slack mins:", setup.min(), hold.min(), "counts", len(setup), len(hold))


# ---------------------------------------------------------------------------
# Figure 25 - commercial EDA cross-validation (exp16)
# ---------------------------------------------------------------------------
def fig25() -> None:
    e16 = load("exp16_commercial_crossval")
    sta = e16["sta_comparison"]
    co, cp_ = sta["cpu_opensta"], sta["cpu_primetime"]
    go, gp_ = sta["gpu_opensta"], sta["gpu_primetime"]
    fm = e16["formal_equivalence"]["formality_cpu"]
    cf = e16["formal_equivalence"]["conformal_cpu"]
    vr = e16["simulation"]["vcs_rtl_cpu_baseline"]
    matched = sta["matched_paths"]

    fig = plt.figure(figsize=(6.5, 6.55))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.92], hspace=0.58, wspace=0.36)

    # (a) dumbbell WNS comparison -------------------------------------------------
    ax = fig.add_subplot(gs[0, 0])
    rows = [
        ("CPU Setup", co["setup_wns_ns"], cp_["setup_wns_ns"], C["cpu_opt"]),
        ("CPU Hold", co["hold_wns_ns"], cp_["hold_wns_ns"], C["cpu_opt"]),
        ("GPU Setup", go["setup_wns_ns"], gp_["setup_wns_ns"], C["gpu_opt"]),
        ("GPU Hold", go["hold_wns_ns"], gp_["hold_wns_ns"], C["gpu_opt"]),
    ]
    ypositions = [3, 2, 1, 0]
    for y, (name, vo, vp, col) in zip(ypositions, rows):
        ax.plot([vo, vp], [y, y], color=col, lw=1.8, alpha=0.65, zorder=2)
        ax.scatter(vo, y, s=52, facecolors="white", edgecolors=col, linewidths=1.6, zorder=4)
        ax.scatter(vp, y, s=42, marker="s", facecolors=col, edgecolors="white",
                   linewidths=0.8, zorder=5)
        ax.text(vo, y + 0.24, fmt_signed(vo, 3, ""), ha="center", va="bottom",
                fontsize=8.0, color=col)
        ax.text(vp, y - 0.28, fmt_signed(vp, 3, ""), ha="center", va="top",
                fontsize=8.0, color=col)
    ax.axvspan(-0.28, 0, color=C["red"], alpha=0.05, zorder=0)
    ax.axvspan(0, 0.54, color=C["green"], alpha=0.04, zorder=0)
    ax.axvline(0, color=C["ink"], lw=0.8, zorder=1)
    ax.set_yticks(ypositions)
    ylabels = []
    for name, vo, vp, _ in rows:
        d = (vp - vo) * 1000.0
        ylabels.append(f"{name}\nPT−O {fmt_signed(d, 0, ' ps')}")
    ax.set_yticklabels(ylabels)
    ax.tick_params(axis="y", pad=2)
    ax.set_xlim(-0.27, 0.54)
    ax.set_ylim(-0.60, 3.45)
    ax.set_xticks([-0.2, 0.0, 0.2, 0.4])
    ax.set_xlabel("WNS（ns）")
    style_axes(ax, grid="x")
    leg = [Line2D([], [], marker="o", linestyle="none", markerfacecolor="white",
                  markeredgecolor=C["ink"], markeredgewidth=1.2, markersize=5.5,
                  label="OpenSTA"),
           Line2D([], [], marker="s", linestyle="none", markerfacecolor=C["ink"],
                  markeredgecolor="white", markersize=5.5, label="PrimeTime")]
    ax.legend(handles=leg, loc="lower right", handlelength=1.0, borderaxespad=0.3,
              labelspacing=0.3)
    panel(ax, "WNS：OpenSTA 与 PrimeTime", "a")

    # (b) matched-path scatter ----------------------------------------------------
    ax = fig.add_subplot(gs[0, 1])
    cat = {
        ("CPU", "setup"): ("CPU Setup", C["cpu_opt"], 30),
        ("CPU", "hold"): ("CPU Hold", C["amber"], 30),
        ("GPU", "setup"): ("GPU Setup", C["gpu_opt"], 26),
        ("GPU", "hold"): ("GPU Hold", C["gpu_base"], 26),
    }
    ax.add_patch(Rectangle((0, -0.22), 0.50, 0.22, facecolor=C["amber"], alpha=0.10,
                           edgecolor="none", zorder=0))
    counts = {}
    for key, (lab, col, size) in cat.items():
        pts = [m for m in matched if (m["chip"], m["type"]) == key]
        counts[lab] = len(pts)
        ax.scatter([m["opensta_ns"] for m in pts], [m["pt_ns"] for m in pts],
                   s=size, color=col, edgecolors="white", linewidths=0.5,
                   label=lab, alpha=0.95, zorder=3)
    ax.plot([-0.05, 0.50], [-0.05, 0.50], color=C["light"], lw=0.9, ls=(0, (4, 3)), zorder=1)
    ax.axhline(0, color=C["ink"], lw=0.7, zorder=1)
    ax.axvline(0, color=C["ink"], lw=0.7, zorder=1)
    ax.set_xlim(0, 0.50)
    ax.set_ylim(-0.22, 0.56)
    ax.set_xticks([0, 0.1, 0.2, 0.3, 0.4, 0.5])
    ax.set_yticks([-0.2, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5])
    ax.set_xlabel("OpenSTA Slack（ns）")
    ax.set_ylabel("PrimeTime Slack（ns）")
    style_axes(ax, grid="both")
    ax.text(0.345, -0.165, "OpenSTA 正 / PT 负", fontsize=8.0, color=C["sub"], ha="left", va="bottom")
    ax.text(0.115, 0.145, "y = x", fontsize=8.0, color=C["sub"], ha="left", va="bottom")
    ax.legend(loc="upper left", bbox_to_anchor=(0.01, 0.99), ncol=1, handlelength=1.0, columnspacing=0.9,
              handletextpad=0.4, labelspacing=0.22, borderaxespad=0.25, fontsize=7.5,
              frameon=True, facecolor="white", edgecolor="#E2D9C9", framealpha=0.94)
    panel(ax, "42 条同路径 Slack 散点", "b")

    # (c) formal LEC cards --------------------------------------------------------
    ax = fig.add_subplot(gs[1, 0])
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_title("CPU 门级形式等价（mapped vs final）", loc="left", fontsize=10.0,
                 color=C["ink"], pad=7)
    panel_label(ax.figure, ax, "(c)", dx=-0.02, dy=1.045)
    ax.text(0.02, 0.955, "引擎", fontsize=8.3, color=C["sub"], ha="left", va="top", fontweight="bold")
    ax.text(0.98, 0.955, "通过 / 等价点", fontsize=8.3, color=C["sub"], ha="right", va="top", fontweight="bold")
    ax.plot([0.01, 0.99], [0.90, 0.90], color=C["border"], lw=0.8)
    cards = [
        ("Formality", "S-2021.06", f"{fm['passing_total']:,}", C["cpu_opt"],
         "16,107 DFF + 970 bbpin + 180 port",
         "20+30 未过点均为 ROM PG 伪影（0 功能失败）"),
        ("Conformal", "LEC 20.20", f"{cf['equivalent_total']:,}", C["gpu_opt"],
         "16,110 DFF + 180 PO + 37 BBOX",
         "0 Non-eq；63 个不可达 DFF 对称未比"),
    ]
    for i, (tool, ver, total, col, comp, note) in enumerate(cards):
        top = 0.87 - i * 0.42
        ax.add_patch(Rectangle((0.01, top - 0.28), 0.028, 0.28, facecolor=col,
                               edgecolor="none", alpha=0.95))
        ax.text(0.065, top - 0.035, tool, fontsize=9.4, color=col, ha="left", va="top", fontweight="bold")
        ax.text(0.065, top - 0.105, ver, fontsize=8.0, color=C["sub"], ha="left", va="top")
        ax.text(0.98, top - 0.035, total, fontsize=13.0, color=C["ink"], ha="right", va="top", fontweight="bold")
        ax.text(0.065, top - 0.185, comp, fontsize=8.0, color=C["ink"], ha="left", va="top")
        ax.text(0.065, top - 0.250, note, fontsize=8.0, color=C["sub"], ha="left", va="top")
    ax.plot([0.01, 0.99], [0.445, 0.445], color=C["border"], lw=0.8)
    ax.plot([0.01, 0.99], [0.045, 0.045], color=C["border"], lw=0.8)

    # (d) other commercial checks and exclusions ---------------------------------
    ax = fig.add_subplot(gs[1, 1])
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_title("其他商业复核与排除项", loc="left", fontsize=10.0,
                 color=C["ink"], pad=7)
    panel_label(ax.figure, ax, "(d)", dx=-0.02, dy=1.045)
    rows_d = [
        ("VCS · CPU 基线 RTL", "√5 11/11 token 逐位一致", "11,080,339 周期", C["cpu_opt"]),
        ("VCS · GPU 门级 + PT SDF", "200 周期连通性；395 MB SDF", "非功能回归", C["gpu_opt"]),
        ("GPU 商业 LEC", "未完成", "（未达成有效比对）", C["amber"]),
        ("Innovus / Tempus", "剔除：缺 genus", "Innovus DRC 为 PG/LEF 伪影", C["sub"]),
    ]
    y0 = 0.955
    for i, (lab, line1, line2, col) in enumerate(rows_d):
        yy = y0 - i * 0.21
        ax.add_patch(Rectangle((0.01, yy - 0.155), 0.016, 0.155, facecolor=col,
                               edgecolor="none", alpha=0.95))
        ax.text(0.05, yy - 0.015, lab, fontsize=8.5, color=col, ha="left", va="top", fontweight="bold")
        ax.text(0.05, yy - 0.075, line1, fontsize=8.0, color=C["ink"], ha="left", va="top")
        ax.text(0.05, yy - 0.130, line2, fontsize=8.0, color=C["ink"], ha="left", va="top")
    ax.text(0.01, 0.135, "GPU PT Top-20：100% '&' RC 注解；",
            fontsize=8.0, color=C["sub"], ha="left", va="top")
    ax.text(0.01, 0.075, "CPU：局部 PARA-124。",
            fontsize=8.0, color=C["sub"], ha="left", va="top")

    save(fig, str(OUT / "fig25.png"))
    print("fig25 WNS:", rows)
    print("fig25 matched counts:", counts)


# ---------------------------------------------------------------------------
# Figure 26 - native die-area schematic + area breakdown (exp11 + exp5)
# ---------------------------------------------------------------------------
def fig26() -> None:
    e11 = load("exp11_cpu_gds_and_area")
    e5 = load("exp5_physical_sta")
    die_w, die_h = e11["die_um"]
    die_a = e11["die_area_um2"]
    st = e11["summary_totals_um2"]
    cats = e11["odb_categories"]
    d4 = e11["p3_dot4_standalone_sky130_area"]
    macros = e5["cpu_def_geometry"]["macros"]

    fig = plt.figure(figsize=(6.5, 5.85))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.06, 0.94], hspace=0.66, wspace=0.52,
                          width_ratios=[0.94, 1.06])

    # (a) native macro-layout schematic ------------------------------------------
    ax = fig.add_subplot(gs[0, 0])
    ax.add_patch(Rectangle((0, 0), die_w, die_h, facecolor=C["panel"],
                           edgecolor=C["ink"], linewidth=0.9, zorder=1))
    sram = [m for m in macros if "vortex_" in m["cell"]]
    rom = [m for m in macros if "rom" in m["cell"]]
    for m in rom:
        ax.add_patch(Rectangle((m["x_um"], m["y_um"]), m["w_um"], m["h_um"],
                               facecolor=C["amber_lt"], edgecolor=C["amber"],
                               linewidth=0.35, zorder=3))
    for m in sram:
        ax.add_patch(Rectangle((m["x_um"], m["y_um"]), m["w_um"], m["h_um"],
                               facecolor=C["cpu_base"], edgecolor="white",
                               linewidth=0.5, zorder=4))
    cx, cy = e11["dot4_cluster_center_um"]
    ax.scatter([cx], [cy], marker="*", s=95, color=C["cpu_opt"], edgecolor="white",
               linewidth=0.6, zorder=6)
    ax.annotate("p3_dot4 中心", xy=(cx, cy), xytext=(cx + 760, cy + 480),
                fontsize=7.6, color=C["cpu_opt"], ha="center", va="bottom",
                arrowprops=dict(arrowstyle="-", color=C["cpu_opt"], lw=0.7), zorder=7)
    ax.text(3650, 3050, "宏以外区域：\n逻辑 / 填充 / 布线", ha="center", va="center",
            fontsize=8.0, color=C["sub"], linespacing=1.25)
    ax.set_xlim(0, die_w)
    ax.set_ylim(0, die_h)
    ax.set_aspect("equal")
    ax.set_xticks([0, 1000, 2000, 3000, 4000, 5000])
    ax.set_xticklabels(["0", "1", "2", "3", "4", "5"])
    ax.set_yticks([0, 1000, 2000, 3000, 4000])
    ax.set_yticklabels(["0", "1", "2", "3", "4"])
    ax.set_xlabel("x（mm）")
    ax.set_ylabel("y（mm）")
    style_axes(ax, grid="none", spines="all")
    ax.tick_params(length=2.0, pad=2.0)
    handles_a = [
        Patch(facecolor=C["cpu_base"], edgecolor="white", label="SRAM 宏 ×12"),
        Patch(facecolor=C["amber_lt"], edgecolor=C["amber"], label="ROM 宏 ×25"),
    ]
    ax.legend(handles=handles_a, loc="upper center", bbox_to_anchor=(0.5, -0.20),
              ncol=2, handlelength=1.2, columnspacing=1.3, handletextpad=0.5,
              borderaxespad=0.0)
    panel(ax, "CPU Die 宏布局示意（5.20 × 4.60 mm）", "a")

    # (b) die area composition ---------------------------------------------------
    ax = fig.add_subplot(gs[0, 1])
    sram_a = st["macros_37_um2"] - cats["rom_macros_25"]["area_um2"]
    rom_a = cats["rom_macros_25"]["area_um2"]
    act_a = st["active_std_cells_um2"]
    filler_a = cats["physical_fillers"]["area_um2"]
    tap_a = cats["physical_decap_tap"]["area_um2"]
    other_a = die_a - (sram_a + rom_a + act_a + filler_a + tap_a)
    comp = [
        ("SRAM ×12", sram_a, C["cpu_base"]),
        ("ROM ×25", rom_a, C["amber_lt"]),
        ("有效标准单元", act_a, C["cpu_opt"]),
        ("Filler", filler_a, C["light"]),
        ("Tap", tap_a, C["amber"]),
        ("留白/布线", other_a, C["grid"]),
    ]
    ys = np.arange(len(comp))[::-1]
    for y, (lab, area_um2, col) in zip(ys, comp):
        mm2 = area_um2 / 1e6
        ax.barh(y, mm2, height=0.62, color=col, edgecolor="white", linewidth=0.6, zorder=2)
        ax.text(mm2 + 0.18, y, f"{mm2:.2f}（{area_um2/die_a*100:.1f}%）",
                va="center", ha="left", fontsize=8.0, color=C["ink"])
    ax.set_yticks(ys)
    ax.set_yticklabels([c[0] for c in comp])
    ax.set_xlim(0, 16.8)
    ax.set_xticks([0, 2, 4, 6, 8, 10, 12])
    ax.set_xlabel("面积（mm²）")
    ax.set_ylim(-0.7, len(comp) - 0.3)
    style_axes(ax, grid="x")
    ax.tick_params(axis="y", pad=2)
    panel(ax, "Die 面积构成（23.92 mm²）", "b")

    # (c) active std-cell breakdown + dot16 --------------------------------------
    ax = fig.add_subplot(gs[1, :])
    act = [
        ("平铺组合逻辑", cats["flattened_comb_logic"]["area_um2"], C["cpu_base"]),
        ("VexRiscv 核", cats["vexriscv_core"]["area_um2"], C["gpu_opt"]),
        ("CTS 时钟树", cats["cts_clock_tree"]["area_um2"], C["gpu_base"]),
        ("SoC / 外设 / DMA", cats["soc_periph_dma"]["area_um2"], C["amber"]),
        ("保持 / 时序缓冲", cats["timing_hold_buffers"]["area_um2"], C["amber_lt"]),
        ("天线二极管", cats["antenna_diodes"]["area_um2"], C["green"]),
        ("dot4 命名寄存器", cats["dot4_regs_named"]["area_um2"], C["cpu_lt"]),
    ]
    # ODB rows on y = 7..1, dot16 row on y = 0, with a dashed separator
    for y, (lab, area_um2, col) in zip(range(len(act), 0, -1), act):
        ax.barh(y, area_um2, height=0.60, color=col, edgecolor="white", linewidth=0.6, zorder=2)
        ax.text(area_um2 + 6000, y, f"{area_um2/1e3:.1f}k（{area_um2/act_a*100:.1f}%）",
                va="center", ha="left", fontsize=8.0, color=C["ink"])
    ax.barh(0, d4["total_area_um2"], height=0.60, color=C["cpu_opt"], edgecolor="white",
            linewidth=0.6, hatch="///", zorder=2)
    ax.text(d4["total_area_um2"] + 6000, 0,
            f"{d4['total_area_um2']/1e3:.1f}k（{d4['pct_of_active_std_area']:.2f}% 逻辑 / {d4['pct_of_die_area']:.3f}% 裸片）",
            va="center", ha="left", fontsize=8.0, color=C["cpu_opt"])
    ax.axhline(0.5, color=C["border"], lw=0.8, ls=(0, (3, 2)), zorder=1)
    ylabels = [a[0] for a in act] + ["p3_dot4 全核"]
    ax.set_yticks(list(range(len(act), -1, -1)))
    ax.set_yticklabels(ylabels)
    ax.set_xlim(0, 560000)
    ax.set_xticks([0, 100000, 200000, 300000, 400000, 500000])
    ax.set_xticklabels(["0", "100k", "200k", "300k", "400k", "500k"])
    ax.set_xlabel("面积（µm²）")
    ax.set_ylim(-0.7, len(act) + 0.2)
    style_axes(ax, grid="x")
    ax.tick_params(axis="y", pad=2)
    panel(ax, f"有效标准单元构成（{st['active_std_cells_um2']/1e6:.3f} mm²，ODB）与 dot16 面积（独立 Yosys）", "c")
    fig.subplots_adjust(left=0.19, right=0.94)

    save(fig, str(OUT / "fig26.png"))
    print("fig26 die shares:",
          {k: round(v / die_a * 100, 2) for k, v in
           zip(["sram", "rom", "act", "filler", "tap", "other"],
               [sram_a, rom_a, act_a, filler_a, tap_a, other_a])})
    print("fig26 active parts sum:", sum(a[1] for a in act), "active total:", act_a)
    print("fig26 dot4:", d4["total_area_um2"], d4["pct_of_active_std_area"], d4["pct_of_die_area"])


# ---------------------------------------------------------------------------
# Figure 27 - HCI response and battery autonomy (exp15)
# ---------------------------------------------------------------------------
def fig27() -> None:
    e15 = load("exp15_edge_battery_hci")
    hci = e15["hci_metrics"]
    th = e15["hci_thresholds"]
    bat = e15["battery_model"]["autonomy"]
    fig = plt.figure(figsize=(6.5, 4.85))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.04, 1.0], wspace=0.32)

    # (a) HCI scatter ------------------------------------------------------------
    ax = fig.add_subplot(gs[0, 0])
    xmax, ymax = 110.0, 125.0
    ax.add_patch(Rectangle((0, th["fast_read_tok_s"]), th["instant_ms"],
                           ymax - th["fast_read_tok_s"], facecolor=C["green"], alpha=0.06,
                           edgecolor="none", zorder=0))
    ax.axvline(th["instant_ms"], color=C["red"], lw=1.1, ls=(0, (5, 3)), zorder=1)
    ax.axhline(th["fast_read_tok_s"], color=C["green"], lw=1.0, ls=(0, (4, 3)), zorder=1)
    ax.axhline(th["normal_read_tok_s"], color=C["sub"], lw=0.8, ls=(0, (2, 2)), zorder=1)
    ax.text(th["instant_ms"] - 2, ymax - 3.5, "100 ms 瞬时响应线", ha="right", va="top",
            fontsize=8.0, color=C["red"])
    ax.text(2, th["fast_read_tok_s"] + 2.0, "快速阅读 18 tok/s", ha="left", va="bottom",
            fontsize=8.0, color=C["green"])
    ax.text(2, th["normal_read_tok_s"] + 2.0, "常速阅读 7 tok/s", ha="left", va="bottom",
            fontsize=8.0, color=C["sub"])

    pts = [
        ("cpu_cand_gate", "CPU 候选 v5", C["cpu_opt"], 26.0, 113.0),
        ("cpu_base_gate", "CPU 基线", C["cpu_base"], 2.0, 93.0),
        ("gpu_signoff", "GPU 签核", C["gpu_opt"], 24.0, 37.0),
    ]
    for pk, lab, col, lx, ly in pts:
        hm = hci[pk]
        ax.plot([hm["ttft_p50_ms"], hm["ttft_max_ms"]], [hm["output_tok_s"]] * 2,
                color=col, lw=1.1, alpha=0.55, zorder=2)
        ax.plot([hm["ttft_max_ms"]] * 2, [hm["output_tok_s"] - 2.6, hm["output_tok_s"] + 2.6],
                color=col, lw=1.1, alpha=0.55, zorder=2)
        ax.scatter(hm["ttft_p50_ms"], hm["output_tok_s"], s=46, color=col,
                   edgecolors="white", linewidths=0.8, zorder=4)
        ax.text(lx, ly, f"{lab}\n{hm['ttft_p50_ms']:.1f} ms · {hm['output_tok_s']:.1f} tok/s",
                ha="left", va="center", fontsize=8.1, color=col, linespacing=1.2)
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_yticks([0, 20, 40, 60, 80, 100, 120])
    ax.set_xlabel("首字延迟 TTFT（ms）\n点 p50 · 横线 max")
    ax.set_ylabel("端到端输出吞吐（tok/s）")
    style_axes(ax, grid="both")
    panel(ax, "HCI：TTFT 与输出吞吐", "a")

    # (b) battery autonomy --------------------------------------------------------
    ax = fig.add_subplot(gs[0, 1])
    bats = ["cr2032", "watch_300", "wearable_500"]
    bat_lbls = ["CR2032\n220 mAh", "手表\n300 mAh", "穿戴\n500 mAh"]
    plats = [("cpu_base_gate", "CPU 基线", C["cpu_base"]),
             ("cpu_cand_gate", "CPU 候选 v5", C["cpu_opt"]),
             ("gpu_signoff", "GPU 签核", C["gpu_opt"])]
    x = np.arange(len(bats))
    width = 0.23
    for j, (pk, lab, col) in enumerate(plats):
        vals = [bat[b]["platforms"][pk]["total_k_queries"] for b in bats]
        ax.bar(x + (j - 1) * 0.26, vals, width=width, color=col, edgecolor="white",
               linewidth=0.6, label=lab, zorder=2)
        for xi, v in zip(x + (j - 1) * 0.26, vals):
            ax.text(xi, v + 6, f"{v:.1f}", ha="center", va="bottom", fontsize=8.0,
                    color=C["ink"])
    ax.set_ylim(0, 560)
    ax.set_yticks([0, 100, 200, 300, 400, 500])
    ax.set_ylabel("可执行对话轮数（千轮）")
    ax.set_xticks(x)
    ax.set_xticklabels(bat_lbls)
    style_axes(ax, grid="y")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.005), ncol=3,
              handlelength=1.2, columnspacing=1.0, handletextpad=0.5, borderaxespad=0.0)
    ax.set_title("电池可执行轮数（连续活动，不含待机）", loc="left", fontsize=10.0,
                 color=C["ink"], pad=25)
    panel_label(ax.figure, ax, "(b)", dx=-0.02, dy=1.11)
    c5 = bat["wearable_500"]["platforms"]["cpu_cand_gate"]
    ax.text(0.015, 0.975, f"500 mAh · CPU 候选：{c5['total_k_queries']:.1f}k 轮（连续活动）\n≈ {c5['iot_10q_per_hr_days']:.1f} 天（10 问/小时，含 0.422 mW 待机；约 34.3k 问）",
            transform=ax.transAxes, ha="left", va="top", fontsize=8.0, color=C["sub"],
            linespacing=1.3)

    save(fig, str(OUT / "fig27.png"))
    print("fig27 hci:", {k: (hci[k]["ttft_p50_ms"], hci[k]["output_tok_s"], hci[k]["ttft_max_ms"]) for k in hci})
    print("fig27 battery:", {b: {pk: bat[b]["platforms"][pk]["total_k_queries"] for pk, _, _ in plats} for b in bats},
          "days500", c5["iot_10q_per_hr_days"])


def main() -> None:
    fig23()
    fig24()
    fig25()
    fig26()
    fig27()
    print("done")


if __name__ == "__main__":
    main()
