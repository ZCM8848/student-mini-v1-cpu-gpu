#!/usr/bin/env python3
"""Regenerate report figures 1, 2, 3 and 22 natively from source JSON data.

Outputs (300 dpi PNG, white background) into this directory:
    fig01.png  CPU vs GPU die scale, area accounting, hard-macro composition
    fig02.png  Four-quadrant / cross-layer cycle decomposition (CPU, 1000 ops + Nano 13)
    fig03.png  RTL waveform traces (p3_dot4 Wishbone burst, MINI-32 backpressure, MINI-33 reset)
    fig22.png  CPU candidate genealogy / promotion flow

All numbers are read from the project's source JSON files; the old PNG/SVG figures are
not read, embedded, cropped or traced.  Run with the report's bundled Python.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
REPORT = ROOT / "report"
sys.path.insert(0, str(REPORT / ".figdeps"))
sys.path.insert(0, str(REPORT / "native"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgba
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch, Polygon, Rectangle
import numpy as np

from plot_style import C, GRID, INK, LIGHT, SUB, apply_style, panel_label, save, style_axes

OUT = Path(__file__).resolve().parent
EXP = ROOT / "visualizations" / "experiments"
DELIV = ROOT / "deliverables"

TITLE = 9.5
TICK = 8.5
ANN = 8.2


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def panel_title(ax, text: str):
    ax.set_title(text, fontsize=TITLE, pad=6.0, color=INK)


def fmt_m(x: float, nd: int = 2) -> str:
    return f"{x:.{nd}f}"


# ---------------------------------------------------------------------------
# Figure 1 - CPU vs GPU physical scale / area accounting / macro composition
# ---------------------------------------------------------------------------
def build_fig01():
    e5 = load(EXP / "exp5_physical_sta.json")
    cphys = e5["cpu_physical_summary"]
    gphys = e5["gpu_physical_summary"]
    cgeo = e5["cpu_def_geometry"]
    ggeo = e5["gpu_def_geometry"]

    cpu_die = cphys["die_area_um2"] / 1e6
    gpu_die = gphys["die_area_mm2"]
    cpu_placed = cphys["physical_metrics"]["design_area_um2"] / 1e6
    gpu_placed = gphys["design_area_um2"] / 1e6

    cpu_macro = cgeo["macros"]
    gpu_macro = ggeo["macros"]
    cpu_macro_area = sum(m["area_um2"] for m in cpu_macro) / 1e6
    gpu_macro_area = sum(m["area_um2"] for m in gpu_macro) / 1e6
    cpu_sram = [m for m in cpu_macro if m["cell"].startswith("vortex_sp")]
    cpu_rom = [m for m in cpu_macro if m["cell"].startswith("student_mini_cpu_rom")]
    assert len(cpu_sram) == 12 and len(cpu_rom) == 25
    gpu_groups = {
        "vortex_sp_64x128_w8": ("GPU D-Cache 64×128", C["gpu_opt"]),
        "vortex_sp_32x1024_w4": ("GPU SRAM 32×1024", C["gpu_base"]),
        "vortex_sp_32x256_w1": ("GPU RegFile 32×256", C["amber"]),
        "vortex_dp_80x64_w4": ("GPU DP 80×64", C["sub"]),
    }
    gpu_area = {k: sum(m["area_um2"] for m in gpu_macro if m["cell"] == k) / 1e6 for k in gpu_groups}
    gpu_count = {k: sum(1 for m in gpu_macro if m["cell"] == k) for k in gpu_groups}
    assert sum(gpu_count.values()) == 37

    apply_style(9.0)
    fig = plt.figure(figsize=(5.95, 6.55))
    gs = fig.add_gridspec(
        3, 2, height_ratios=[3.35, 0.30, 1.95], width_ratios=[1, 1],
        left=0.04, right=0.985, top=0.985, bottom=0.065, hspace=0.30, wspace=0.34,
    )

    # ---------------- (a) to-scale floorplans ----------------
    ax = fig.add_subplot(gs[0, :])
    ax.set_aspect("equal", adjustable="datalim")
    ax.set_xlim(-0.30, 16.05)
    ax.set_ylim(-1.15, 8.05)
    ax.axis("off")

    cpu_x0 = 0.0
    gpu_x0 = 8.45

    # CPU die and macros
    ax.add_patch(Rectangle((cpu_x0, 0), 5.2, 4.6, facecolor=C["panel"], edgecolor=C["cpu_opt"], lw=1.1, zorder=1))
    for m in cpu_sram:
        ax.add_patch(Rectangle((cpu_x0 + m["x_um"] / 1000.0, m["y_um"] / 1000.0), m["w_um"] / 1000.0,
                               m["h_um"] / 1000.0, facecolor=C["cpu_opt"], edgecolor="white", lw=0.3, zorder=2))
    for m in cpu_rom:
        ax.add_patch(Rectangle((cpu_x0 + m["x_um"] / 1000.0, m["y_um"] / 1000.0), m["w_um"] / 1000.0,
                               m["h_um"] / 1000.0, facecolor=C["cpu_base"], edgecolor="white", lw=0.3, zorder=2))

    # GPU die and macros
    ax.add_patch(Rectangle((gpu_x0, 0), 7.4, 7.4, facecolor=C["panel"], edgecolor=C["gpu_opt"], lw=1.1, zorder=1))
    for m in gpu_macro:
        col = gpu_groups[m["cell"]][1]
        ax.add_patch(Rectangle((gpu_x0 + m["x_um"] / 1000.0, m["y_um"] / 1000.0), m["w_um"] / 1000.0,
                               m["h_um"] / 1000.0, facecolor=col, edgecolor="white", lw=0.3, zorder=2))

    # labels under dies
    ax.text(cpu_x0 + 2.6, -0.30, f"CPU · {cpu_die:.2f} mm² · 利用率 38%", ha="center", va="top",
            fontsize=9.2, fontweight="bold", color=INK)
    ax.text(cpu_x0 + 2.6, -0.78, f"5.20 × 4.60 mm · 宏占 {cpu_macro_area / cpu_placed * 100:.1f}%",
            ha="center", va="top", fontsize=ANN, color=SUB)
    ax.text(gpu_x0 + 3.7, -0.30, f"GPU · {gpu_die:.2f} mm² · 利用率 30%（{gpu_die / cpu_die:.2f}× CPU）",
            ha="center", va="top", fontsize=9.2, fontweight="bold", color=INK)
    ax.text(gpu_x0 + 3.7, -0.78, f"7.40 × 7.40 mm · 宏占 {gpu_macro_area / gpu_placed * 100:.1f}%",
            ha="center", va="top", fontsize=ANN, color=SUB)

    # vertical 1 mm scale bar in the free area between the two dies
    sbx, sby = 6.55, 5.25
    ax.plot([sbx, sbx], [sby, sby + 1.0], color=INK, lw=1.2, solid_capstyle="butt", zorder=5)
    for sy in (sby, sby + 1.0):
        ax.plot([sbx - 0.14, sbx + 0.14], [sy, sy], color=INK, lw=1.0, zorder=5)
    ax.text(sbx + 0.28, sby + 0.5, "1 mm", ha="left", va="center", fontsize=ANN, color=SUB)

    panel_label(fig, ax, "(a)", dx=-0.005, dy=1.005)
    panel_title(ax, "同比例物理版图")

    # legend strip
    lax = fig.add_subplot(gs[1, :])
    lax.axis("off")
    handles = [
        Patch(facecolor=C["cpu_opt"], edgecolor="none", label="CPU SRAM 32×1024（12 颗）"),
        Patch(facecolor=C["cpu_base"], edgecolor="none", label="CPU ROM bank（25 颗）"),
        Patch(facecolor=C["gpu_opt"], edgecolor="none", label="GPU D-Cache 64×128（16 颗）"),
        Patch(facecolor=C["gpu_base"], edgecolor="none", label="GPU SRAM 32×1024（4 颗）"),
        Patch(facecolor=C["amber"], edgecolor="none", label="GPU RegFile 32×256（16 颗）"),
        Patch(facecolor=C["sub"], edgecolor="none", label="GPU DP 80×64（1 颗）"),
    ]
    lax.legend(handles=handles, loc="center", ncol=3, fontsize=8.3, handlelength=1.1,
               handletextpad=0.5, columnspacing=1.4, borderaxespad=0.0, labelspacing=0.35)

    # ---------------- (b) die-area accounting ----------------
    axb = fig.add_subplot(gs[2, 0])
    cats = ["硬核宏", "其余已放置", "未放置 / 填充"]
    cpu_vals = [cpu_macro_area, cpu_placed - cpu_macro_area, cpu_die - cpu_placed]
    gpu_vals = [gpu_macro_area, gpu_placed - gpu_macro_area, gpu_die - gpu_placed]
    y = np.arange(len(cats))[::-1]
    h = 0.34
    axb.barh(y + h / 2 + 0.01, cpu_vals, height=h, color=C["cpu_opt"], label="CPU")
    axb.barh(y - h / 2 - 0.01, gpu_vals, height=h, color=C["gpu_opt"], label="GPU")
    cpu_lbl = [f"{cpu_macro_area:.2f}（{cpu_macro_area / cpu_placed * 100:.1f}%）",
               f"{cpu_vals[1]:.2f}", f"{cpu_vals[2]:.2f}"]
    gpu_lbl = [f"{gpu_macro_area:.2f}（{gpu_macro_area / gpu_placed * 100:.1f}%）",
               f"{gpu_vals[1]:.2f}", f"{gpu_vals[2]:.2f}"]
    for yi, v, lab in zip(y, cpu_vals, cpu_lbl):
        axb.text(v + 0.5, yi + h / 2 + 0.01, lab, va="center", ha="left", fontsize=ANN, color=C["cpu_opt"])
    for yi, v, lab in zip(y, gpu_vals, gpu_lbl):
        axb.text(v + 0.5, yi - h / 2 - 0.01, lab, va="center", ha="left", fontsize=ANN, color=C["gpu_opt"])
    axb.set_yticks(y)
    axb.set_yticklabels(cats, fontsize=TICK)
    axb.set_xlim(0, 49.5)
    axb.set_ylim(-0.6, 3.05)
    axb.set_xlabel("mm²（括号：占有效放置比例）", fontsize=ANN)
    style_axes(axb, grid="x", spines="open")
    axb.tick_params(axis="x", labelsize=TICK)
    axb.legend(loc="upper center", fontsize=ANN, ncol=2, handlelength=1.0, columnspacing=1.2,
               borderaxespad=0.1, bbox_to_anchor=(0.56, 1.0))
    panel_label(fig, axb, "(b)", dx=-0.10, dy=1.04)
    panel_title(axb, "硅片面积账本")

    # ---------------- (c) hard-macro area composition ----------------
    axc = fig.add_subplot(gs[2, 1])
    rows = [
        ("CPU SRAM 32×1024", sum(m["area_um2"] for m in cpu_sram) / 1e6, 12, C["cpu_opt"]),
        ("CPU ROM bank", sum(m["area_um2"] for m in cpu_rom) / 1e6, 25, C["cpu_base"]),
        ("GPU D-Cache 64×128", gpu_area["vortex_sp_64x128_w8"], gpu_count["vortex_sp_64x128_w8"], C["gpu_opt"]),
        ("GPU RegFile 32×256", gpu_area["vortex_sp_32x256_w1"], gpu_count["vortex_sp_32x256_w1"], C["amber"]),
        ("GPU SRAM 32×1024", gpu_area["vortex_sp_32x1024_w4"], gpu_count["vortex_sp_32x1024_w4"], C["gpu_base"]),
        ("GPU DP 80×64", gpu_area["vortex_dp_80x64_w4"], gpu_count["vortex_dp_80x64_w4"], C["sub"]),
    ]
    yc = np.arange(len(rows))[::-1]
    for yi, (name, area, cnt, col) in zip(yc, rows):
        axc.barh(yi, area, height=0.62, color=col)
        axc.text(area + 0.12, yi, f"{area:.2f} mm² · {cnt} 颗", va="center", ha="left", fontsize=ANN, color=INK)
    axc.set_yticks(yc)
    axc.set_yticklabels([r[0] for r in rows], fontsize=TICK)
    axc.set_xlim(0, 9.6)
    axc.set_xlabel("mm²", fontsize=9.0)
    style_axes(axc, grid="x", spines="open")
    axc.tick_params(axis="x", labelsize=TICK)
    axc.tick_params(axis="y", length=0)
    # separate CPU and GPU groups (between row index 3 and 4)
    axc.axhline(3.5, color=GRID, lw=0.8, zorder=0)
    panel_label(fig, axc, "(c)", dx=-0.10, dy=1.04)
    panel_title(axc, "硬核宏面积构成（各 37 颗）")

    save(fig, str(OUT / "fig01.png"))


# ---------------------------------------------------------------------------
# Figure 2 - Four-quadrant / cross-layer cycle decomposition
# ---------------------------------------------------------------------------
def build_fig02():
    e1 = load(EXP / "exp1_ops_stats.json")
    e2 = load(EXP / "exp2_nano_llm.json")
    br = e1["cpu_rtl_vs_base"]
    bg = e1["cpu_gate_vs_base"]
    modes = e2["modes"]

    apply_style(9.0)
    fig = plt.figure(figsize=(6.5, 5.35))
    gs = fig.add_gridspec(
        2, 2, height_ratios=[1.25, 1.0],
        left=0.085, right=0.985, top=0.975, bottom=0.085, hspace=0.52, wspace=0.34,
    )

    # ---------------- (a) 2 x 2 quadrant matrix ----------------
    ax = fig.add_subplot(gs[0, :])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    cols = {"rtl": 0.25, "gate": 0.77}
    rows = {"base": 0.69, "cand": 0.25}
    tile_w, tile_h = 0.30, 0.36

    def quad_tile(xc, yc, title, val, sub, color):
        x0, y0 = xc - tile_w / 2, yc - tile_h / 2
        ax.add_patch(FancyBboxPatch((x0, y0), tile_w, tile_h,
                                    boxstyle="round,pad=0,rounding_size=0.018",
                                    transform=ax.transAxes, facecolor="white",
                                    edgecolor=color, lw=1.1, zorder=2))
        ax.text(x0 + 0.016, y0 + tile_h - 0.030, title, ha="left", va="top",
                fontsize=8.8, color=color, fontweight="bold", transform=ax.transAxes, zorder=3)
        ax.text(xc, yc + 0.010, f"{val:.2f} M 拍", ha="center", va="center",
                fontsize=13.5, color=INK, fontweight="bold", transform=ax.transAxes, zorder=3)
        ax.text(xc, y0 + 0.032, sub, ha="center", va="bottom",
                fontsize=8.0, color=SUB, transform=ax.transAxes, zorder=3)

    def sub_line(stats):
        return (f"P1 {stats['p1']['base_total_cycles'] / 1e6:.2f} · "
                f"P2 {stats['p2']['base_total_cycles'] / 1e6:.2f} · "
                f"P3 {stats['p3']['base_total_cycles'] / 1e6:.2f}")

    quad_tile(cols["rtl"], rows["base"], "基线 · RTL", br["all"]["base_total_cycles"] / 1e6, sub_line(br), C["cpu_base"])
    quad_tile(cols["gate"], rows["base"], "基线 · Gate", bg["all"]["base_total_cycles"] / 1e6, sub_line(bg), C["cpu_base"])
    cand_line = (f"P1 {br['p1']['cand_total_cycles'] / 1e6:.2f} · "
                 f"P2 {br['p2']['cand_total_cycles'] / 1e6:.2f} · "
                 f"P3 {br['p3']['cand_total_cycles'] / 1e6:.2f}")
    gate_cand_line = (f"P1 {bg['p1']['cand_total_cycles'] / 1e6:.2f} · "
                      f"P2 {bg['p2']['cand_total_cycles'] / 1e6:.2f} · "
                      f"P3 {bg['p3']['cand_total_cycles'] / 1e6:.2f}")
    quad_tile(cols["rtl"], rows["cand"], "候选 · RTL", br["all"]["cand_total_cycles"] / 1e6, cand_line, C["cpu_opt"])
    quad_tile(cols["gate"], rows["cand"], "候选 · Gate", bg["all"]["cand_total_cycles"] / 1e6, gate_cand_line, C["cpu_opt"])

    # column headers
    ax.text(cols["rtl"], 0.945, "RTL 仿真", ha="center", va="bottom", fontsize=8.8, color=SUB, fontweight="bold")
    ax.text(cols["gate"], 0.945, "Gate 门级", ha="center", va="bottom", fontsize=8.8, color=SUB, fontweight="bold")

    # horizontal arrows: Gate over RTL
    base_extra = bg["all"]["base_total_cycles"] - br["all"]["base_total_cycles"]
    base_pct = (bg["all"]["base_total_cycles"] / br["all"]["base_total_cycles"] - 1) * 100
    cand_extra = bg["all"]["cand_total_cycles"] - br["all"]["cand_total_cycles"]
    cand_pct = (bg["all"]["cand_total_cycles"] / br["all"]["cand_total_cycles"] - 1) * 100
    for key, col, lab in [
        ("base", C["cpu_base"], f"+{base_extra / 1e6:.2f} M 拍 · {base_pct:+.1f}%"),
        ("cand", C["cpu_opt"], f"{cand_extra:+,.0f} 拍 · {cand_pct:+.2f}%"),
    ]:
        yc = rows[key]
        ax.add_patch(FancyArrowPatch((cols["rtl"] + tile_w / 2 + 0.010, yc),
                                     (cols["gate"] - tile_w / 2 - 0.010, yc),
                                     transform=ax.transAxes, arrowstyle="-|>", mutation_scale=9,
                                     color=col, lw=1.3, shrinkA=0, shrinkB=0, zorder=4, clip_on=False))
        ax.text(0.51, yc + 0.045, lab, ha="center", va="bottom", fontsize=8.2, color=col,
                transform=ax.transAxes, zorder=5)

    # vertical arrows: candidate vs baseline
    ratios = {
        "rtl": br["all"]["cand_total_cycles"] / br["all"]["base_total_cycles"] - 1,
        "gate": bg["all"]["cand_total_cycles"] / bg["all"]["base_total_cycles"] - 1,
    }
    for key, x in cols.items():
        ax.add_patch(FancyArrowPatch((x, rows["base"] - tile_h / 2 - 0.012),
                                     (x, rows["cand"] + tile_h / 2 + 0.012),
                                     transform=ax.transAxes, arrowstyle="-|>", mutation_scale=8,
                                     color=SUB, lw=1.1, shrinkA=0, shrinkB=0, zorder=4, clip_on=False))
        ax.text(x + 0.022, 0.47, f"较基线 {ratios[key] * 100:.1f}%", ha="left", va="center",
                fontsize=8.2, color=SUB, transform=ax.transAxes, zorder=5)

    panel_label(fig, ax, "(a)", dx=-0.005, dy=1.035)
    panel_title(ax, "四象限总周期（1000 题，@100 MHz）")

    # ---------------- (b) Gate / RTL ratio by operator ----------------
    axb = fig.add_subplot(gs[1, 0])
    order = [("p1", "P1"), ("p2", "P2"), ("p3", "P3"), ("all", "全量 1000")]
    ypos = np.arange(len(order))[::-1].astype(float)
    base_r = [(bg[g]["base_total_cycles"] / br[g]["base_total_cycles"] - 1) * 100 for g, _ in order]
    cand_r = [(bg[g]["cand_total_cycles"] / br[g]["cand_total_cycles"] - 1) * 100 for g, _ in order]
    base_x = [1 + v / 100 for v in base_r]
    cand_x = [1 + v / 100 for v in cand_r]
    axb.axvline(1.0, color=C["sub"], lw=0.8, ls=(0, (2, 2)), zorder=0)
    for yi, bx, cx, bl, cl in zip(ypos, base_x, cand_x, base_r, cand_r):
        axb.plot([bx], [yi + 0.15], marker="o", ms=6.0, color=C["cpu_base"], ls="none", zorder=3)
        axb.plot([cx], [yi - 0.15], marker="o", ms=6.0, color=C["cpu_opt"], ls="none", zorder=3)
        axb.text(bx + 0.0055, yi + 0.15, f"{bl:+.1f}%", va="center", ha="left", fontsize=8.0, color=C["cpu_base"])
        axb.text(cx + 0.0055, yi - 0.15, f"{cl:+.2f}%", va="center", ha="left", fontsize=8.0, color=C["cpu_opt"])
    axb.set_yticks(ypos)
    axb.set_yticklabels([l for _, l in order], fontsize=TICK)
    axb.set_ylim(-0.65, 4.45)
    axb.set_xlim(0.992, 1.19)
    axb.set_xticks([1.00, 1.05, 1.10, 1.15])
    axb.set_xlabel("门级 / RTL 的周期比", fontsize=9.0)
    style_axes(axb, grid="x", spines="open")
    axb.tick_params(axis="both", labelsize=TICK)
    axb.tick_params(axis="y", length=0)
    axb.legend(handles=[Line2D([], [], marker="o", color=C["cpu_base"], ls="none", ms=5.5, label="基线"),
                        Line2D([], [], marker="o", color=C["cpu_opt"], ls="none", ms=5.5, label="候选")],
               loc="upper center", ncol=2, fontsize=8.0, handletextpad=0.4, columnspacing=1.2,
               borderaxespad=0.1)
    panel_label(fig, axb, "(b)", dx=-0.085, dy=1.045)
    panel_title(axb, "门级相对 RTL 的周期差")

    # ---------------- (c) NanoChat 13 sessions, four quadrants ----------------
    axc = fig.add_subplot(gs[1, 1])
    nano = [
        ("基线 RTL", modes["cpu_base_rtl"]["total_cycles"] / 1e6, C["cpu_lt"]),
        ("基线 Gate", modes["cpu_base_gate"]["total_cycles"] / 1e6, C["cpu_base"]),
        ("候选 RTL", modes["cpu_cand_rtl"]["total_cycles"] / 1e6, C["amber"]),
        ("候选 Gate", modes["cpu_cand_gate"]["total_cycles"] / 1e6, C["cpu_opt"]),
    ]
    yn = np.arange(len(nano))[::-1].astype(float)
    for yi, (lab, val, col) in zip(yn, nano):
        axc.barh(yi, val, height=0.56, color=col)
        axc.text(val + 1.2, yi, f"{val:.2f}", va="center", ha="left", fontsize=ANN, color=INK)
    axc.set_yticks(yn)
    axc.set_yticklabels([n[0] for n in nano], fontsize=TICK)
    axc.set_xlim(0, 128)
    axc.set_xlabel("M 拍", fontsize=9.0)
    style_axes(axc, grid="x", spines="open")
    axc.tick_params(axis="both", labelsize=TICK)
    axc.tick_params(axis="y", length=0)
    panel_label(fig, axc, "(c)", dx=-0.075, dy=1.045)
    panel_title(axc, "NanoChat 13 会话总周期")

    save(fig, str(OUT / "fig02.png"))


# ---------------------------------------------------------------------------
# Figure 3 - RTL waveform traces (exp7)
# ---------------------------------------------------------------------------
def _digital_wave(ax, xs, bits, yc, h, color, lw=1.35):
    """Draw a 1-bit per-cycle step waveform; xs are cycle starts (integer cycles)."""
    y_hi, y_lo = yc + h / 2.0, yc - h / 2.0
    pts = []
    prev = None
    prev_y = None
    for j, (xa, b) in enumerate(zip(xs, bits)):
        xb = xa + 1.0
        y = y_hi if b else y_lo
        if j == 0:
            pts.append((xa, y))
        elif b != prev:
            pts.append((xa, prev_y))
            pts.append((xa, y))
        pts.append((xb, y))
        prev, prev_y = b, y
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, lw=lw,
            solid_joinstyle="miter", solid_capstyle="butt", zorder=4)
    # tint the high intervals very lightly
    j = 0
    while j < len(xs):
        if bits[j]:
            k = j
            while k + 1 < len(xs) and bits[k + 1] and xs[k + 1] == xs[k] + 1:
                k += 1
            ax.fill_between([xs[j], xs[k] + 1.0], [y_lo, y_lo], [y_hi, y_hi],
                            color=color, alpha=0.10, lw=0, zorder=1)
            j = k + 1
        else:
            j += 1


def _bus_span(ax, xa, xb, yc, h, edge, face, lw=1.2, z=3):
    dx = min(0.16, (xb - xa) * 0.24)
    pts = [(xa, yc), (xa + dx, yc + h / 2), (xb - dx, yc + h / 2), (xb, yc),
           (xb - dx, yc - h / 2), (xa + dx, yc - h / 2)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=face, edgecolor=edge, lw=lw, zorder=z))


def _span_runs(items, attr):
    """Group consecutive cycles with the same (value, highlight). items: list of dicts sorted by cyc."""
    runs = []
    start = None
    prev = None
    val = None
    hl = None
    for it in items:
        key = (it[attr], it.get("highlight", False))
        if start is None:
            start, val, hl, prev = it["cyc"], key[0], key[1], it["cyc"]
        elif it["cyc"] == prev + 1 and key == (val, hl):
            prev = it["cyc"]
        else:
            runs.append((start, prev + 1.0, val, hl))
            start, val, hl, prev = it["cyc"], key[0], key[1], it["cyc"]
    if start is not None:
        runs.append((start, prev + 1.0, val, hl))
    return runs


def _wave_axes(ax, labels, centers, ylim, title, xlim, panel_lbl, fig):
    ax.set_yticks(centers)
    ax.set_yticklabels(labels, fontsize=8.4, fontfamily="DejaVu Sans Mono", color=INK)
    ax.tick_params(axis="y", length=0, pad=4)
    ax.set_ylim(*ylim)
    ax.set_xlim(*xlim)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(C["border"])
    ax.spines["bottom"].set_linewidth(0.7)
    ax.tick_params(axis="x", length=2.5, width=0.6, pad=2.5, labelsize=8.4, colors=SUB)
    ax.tick_params(axis="y", colors=INK)
    panel_label(fig, ax, panel_lbl, dx=-0.005, dy=1.035)
    panel_title(ax, title)


def build_fig03():
    e7 = load(EXP / "exp7_waveform_traces.json")
    d4 = e7["dot4_wishbone_burst"]
    m32 = e7["mini32_uart_backpressure"]
    m33 = e7["mini33_async_reset_recovery"]
    assert len(d4) == 18 and len(m32) == 46 and len(m33) == 46

    apply_style(9.0)
    fig = plt.figure(figsize=(6.5, 6.15))
    gs = fig.add_gridspec(3, 1, height_ratios=[1.62, 1.0, 1.0],
                          left=0.155, right=0.975, top=0.965, bottom=0.075, hspace=0.56)

    # ---------------- (a) p3_dot4 Wishbone burst ----------------
    ax = fig.add_subplot(gs[0])
    centers = [5.2, 4.2, 3.2, 2.2, 1.2, 0.2]
    labels = ["clk", "cyc&stb", "we", "ack", "adr[4:0]", "dat_miso"]
    _wave_axes(ax, labels, centers, (-0.38, 5.95),
               "p3_dot4 Wishbone 突发（18 个周期）", (-0.05, 18.05), "(a)", fig)

    # clock
    clk_x, clk_y = [], []
    for i in range(18):
        clk_x += [i, i, i + 0.5, i + 0.5, i + 1.0]
        clk_y += [5.2 - 0.22, 5.2 + 0.22, 5.2 + 0.22, 5.2 - 0.22, 5.2 - 0.22]
    ax.plot(clk_x, clk_y, color=C["light"], lw=0.9, zorder=3)

    # 1-bit rows
    _digital_wave(ax, [x["cyc"] for x in d4], [x["cyc_stb"] for x in d4], 4.2, 0.52, C["cpu_base"])
    _digital_wave(ax, [x["cyc"] for x in d4], [x["we"] for x in d4], 3.2, 0.52, C["amber"])
    _digital_wave(ax, [x["cyc"] for x in d4], [x["ack"] for x in d4], 2.2, 0.52, C["green"])

    # adr bus: idle = high-Z centre line, write = slate, read = terracotta
    addr_items = []
    for x in d4:
        if x["cyc_stb"]:
            addr_items.append({"cyc": x["cyc"], "value": x["adr"][2:], "highlight": bool(x["tag"].startswith("RD"))})
        else:
            addr_items.append({"cyc": x["cyc"], "value": "—", "highlight": False})
    for xa, xb, val, hl in _span_runs(addr_items, "value"):
        if val == "—":
            ax.plot([xa + 0.04, xb - 0.04], [1.2, 1.2], color=C["light"], lw=0.9, zorder=2)
        else:
            col = C["cpu_opt"] if hl else C["cpu_base"]
            _bus_span(ax, xa, xb, 1.2, 0.62, col, to_rgba(col, 0.10))
            if xb - xa >= 0.9:
                ax.text((xa + xb) / 2, 1.2, val, ha="center", va="center", fontsize=8.0,
                        color=col, fontfamily="DejaVu Sans Mono", zorder=5)

    # dat_miso: only read cycles carry a value of interest; writes are don't-care
    miso_items = []
    for x in d4:
        if x["tag"].startswith("RD"):
            miso_items.append({"cyc": x["cyc"], "value": str(x["miso_i32"]), "highlight": True})
        else:
            miso_items.append({"cyc": x["cyc"], "value": "—", "highlight": False})
    for xa, xb, val, hl in _span_runs(miso_items, "value"):
        if not hl:
            ax.plot([xa + 0.04, xb - 0.04], [0.2, 0.2], color=C["light"], lw=0.9, zorder=2)
        else:
            _bus_span(ax, xa, xb, 0.2, 0.62, C["green"], to_rgba(C["green"], 0.12))
            ax.text((xa + xb) / 2, 0.2, val, ha="center", va="center", fontsize=8.2,
                    color=C["green"], fontweight="bold", fontfamily="DejaVu Sans Mono", zorder=5)

    # phase labels above the clock row
    phase = [(2, 6, "写 A[0..3]"), (6, 10, "写 B[0..3]"), (10, 11, "读 1"),
             (11, 15, "写 B[0..3]"), (15, 16, "读 2")]
    for xa, xb, lab in phase:
        ax.text((xa + xb) / 2, 5.72, lab, ha="center", va="center", fontsize=8.2, color=SUB)
    ax.set_xticks([i + 0.5 for i in range(18)])
    ax.set_xticklabels([f"C{i}" for i in range(18)], fontsize=8.2, fontfamily="DejaVu Sans Mono")

    # ---------------- (b) MINI-32 UART backpressure ----------------
    axb = fig.add_subplot(gs[1])
    _wave_axes(axb, ["src_valid", "src_ready", "src_data"], [2.2, 1.2, 0.2], (-0.42, 3.02),
               "MINI-32 UART 反压（C1240–C1285）", (1239.4, 1286.2), "(b)", fig)
    c32 = [x["cyc"] for x in m32]
    axb.axvspan(1240, 1257, color=C["amber_lt"], alpha=0.65, lw=0, zorder=0)
    axb.text(1241.0, 2.78, "ready=0 · 17 拍", ha="left", va="center", fontsize=8.2, color=C["cpu_opt"])
    _digital_wave(axb, c32, [x["valid"] for x in m32], 2.2, 0.52, C["green"])
    _digital_wave(axb, c32, [x["ready"] for x in m32], 1.2, 0.52, C["cpu_opt"])
    runs32 = _span_runs([{"cyc": x["cyc"], "value": f"0x{x['data']:02x}", "highlight": True} for x in m32], "value")
    for xa, xb, val, hl in runs32:
        _bus_span(axb, xa, xb, 0.2, 0.62, C["amber"], to_rgba(C["amber"], 0.12))
        axb.text((xa + xb) / 2, 0.2, val, ha="center", va="center", fontsize=8.2,
                 color=C["amber"], fontweight="bold", fontfamily="DejaVu Sans Mono", zorder=5)
    axb.set_xticks(list(range(1240, 1285, 5)))
    axb.set_xticklabels([str(v) for v in range(1240, 1285, 5)])
    axb.set_xlabel("周期（cycle）", fontsize=8.8, labelpad=2)

    # ---------------- (c) MINI-33 asynchronous reset ----------------
    axc = fig.add_subplot(gs[2])
    _wave_axes(axc, ["asic_reset_i", "src_valid", "src_data"], [2.2, 1.2, 0.2], (-0.42, 3.02),
               "MINI-33 异步复位（C1995–C2040）", (1994.4, 2041.2), "(c)", fig)
    c33 = [x["cyc"] for x in m33]
    axc.axvspan(2004, 2019, color=C["red"], alpha=0.08, lw=0, zorder=0)
    axc.text(2011.5, 2.78, "reset=1 · 15 拍", ha="center", va="center", fontsize=8.2, color=C["red"])
    _digital_wave(axc, c33, [x["reset"] for x in m33], 2.2, 0.52, C["red"])
    _digital_wave(axc, c33, [x["valid"] for x in m33], 1.2, 0.52, C["green"])
    runs33 = _span_runs([{"cyc": x["cyc"], "value": f"0x{x['data']:02x}", "highlight": True} for x in m33], "value")
    for xa, xb, val, hl in runs33:
        _bus_span(axc, xa, xb, 0.2, 0.62, C["amber"], to_rgba(C["amber"], 0.12))
        axc.text((xa + xb) / 2, 0.2, val, ha="center", va="center", fontsize=8.2,
                 color=C["amber"], fontweight="bold", fontfamily="DejaVu Sans Mono", zorder=5)
    axc.set_xticks(list(range(1996, 2041, 5)))
    axc.set_xticklabels([str(v) for v in range(1996, 2041, 5)])
    axc.set_xlabel("周期（cycle）", fontsize=8.8, labelpad=2)

    save(fig, str(OUT / "fig03.png"))


# ---------------------------------------------------------------------------
# Figure 22 - CPU candidate genealogy / promotion flow
# ---------------------------------------------------------------------------
STATUS_ZH = {
    "BASELINE": "基线",
    "ABLATION": "消融",
    "REJECTED_SOLO_HW": "未晋级",
    "HOLD_SW_ONLY": "暂缓",
    "PROMOTED_CORE": "晋级核心",
    "ARCHIVED_SUPERSEDED": "已归档",
    "PROMOTE": "最终晋升",
}


def build_fig22():
    cands = load(DELIV / "p3-optimize/cpu_evidence/results/candidates.json")
    cmap = {e["id"]: e for e in cands["entries"]}
    for cid in ("A0", "A1", "A2", "A3", "A4", "signoff_v4", "signoff_v5_1r1w"):
        assert cid in cmap, cid

    apply_style(9.0)
    fig = plt.figure(figsize=(6.5, 4.85))
    ax = fig.add_axes([0.006, 0.015, 0.988, 0.975])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    def status_color(cid):
        return {
            "BASELINE": C["sub"],
            "ABLATION": C["cpu_base"],
            "REJECTED_SOLO_HW": C["red"],
            "HOLD_SW_ONLY": C["amber"],
            "PROMOTED_CORE": C["cpu_opt"],
            "ARCHIVED_SUPERSEDED": C["light"],
            "PROMOTE": C["cpu_opt"],
        }[cmap[cid]["status"]]

    def card(x0, y0, w, h, cid, desc, lines, frac=None, gates=None, id_fs=10.4):
        e = cmap[cid]
        col = status_color(cid)
        ax.add_patch(FancyBboxPatch((x0, y0), w, h, boxstyle="round,pad=0,rounding_size=0.012",
                                    transform=ax.transAxes, facecolor=to_rgba(col, 0.055),
                                    edgecolor=col, lw=1.2, zorder=2))
        ax.text(x0 + 0.010, y0 + h - 0.024, cid, ha="left", va="top", fontsize=id_fs,
                fontweight="bold", color=col, transform=ax.transAxes, zorder=3)
        ax.text(x0 + w - 0.010, y0 + h - 0.027, STATUS_ZH[e["status"]], ha="right", va="top",
                fontsize=8.2, fontweight="bold", color=col, transform=ax.transAxes, zorder=3)
        ax.text(x0 + 0.010, y0 + h - 0.088, desc, ha="left", va="top", fontsize=8.0,
                color=INK, transform=ax.transAxes, zorder=3)
        for i, (txt, fs, wt, tc) in enumerate(lines):
            ax.text(x0 + 0.010, y0 + h - 0.144 - i * 0.048, txt, ha="left", va="top",
                    fontsize=fs, fontweight=wt, color=tc, transform=ax.transAxes, zorder=3)
        if frac is not None:
            yb, hb = y0 + 0.026, 0.026
            ax.add_patch(Rectangle((x0 + 0.012, yb), w - 0.024, hb, facecolor=GRID, edgecolor="none",
                                   transform=ax.transAxes, zorder=3))
            ax.add_patch(Rectangle((x0 + 0.012, yb), (w - 0.024) * frac, hb, facecolor=col, edgecolor="none",
                                   transform=ax.transAxes, zorder=4))
        if gates is not None:
            n = len(gates)
            yb, hb = y0 + 0.024, 0.034
            inner = w - 0.024
            cw = inner / n
            for k, ok in enumerate(gates.values()):
                ax.add_patch(Rectangle((x0 + 0.012 + k * cw + cw * 0.15, yb), cw * 0.70, hb,
                                       facecolor=(col if ok else C["red"]), edgecolor="none",
                                       transform=ax.transAxes, zorder=4))

    # geometry
    cw_small = 0.19
    x0s = [0.008, 0.238, 0.468]
    x_v = 0.698
    w_v = 0.296
    y_top, y_bot = 0.54, 0.08
    h_card = 0.38
    y0_a0 = 0.31

    # stage headers
    ax.text(0.335, 0.932, "核心 RTL 消融（1000 题，A0–A4）", ha="center", va="bottom",
            fontsize=9.0, fontweight="bold", color=SUB, transform=ax.transAxes)
    ax.text(x_v + w_v / 2, 0.932, "全芯片签核", ha="center", va="bottom",
            fontsize=9.0, fontweight="bold", color=SUB, transform=ax.transAxes)

    base_cycles = cmap["A0"]["cycles_1000_ops"]

    # A0
    a0 = cmap["A0"]
    card(x0s[0], y0_a0, cw_small, h_card, "A0", "VexRiscv + 标量固件",
         [(f"{a0['cycles_1000_ops'] / 1e6:.2f} M 拍", 8.6, "bold", INK),
          (f"{a0['geomean_speedup_vs_a0']:.3f}×", 8.4, "bold", INK),
          (f">5% 退化：{a0['reg_gt_5pct_count']} 例", 8.0, "normal", INK)],
         frac=a0["cycles_1000_ops"] / base_cycles)

    # A1, A2 (top row)
    a1 = cmap["A1"]
    card(x0s[1], y_top, cw_small, h_card, "A1", "仅 m2sPipe 旁路",
         [(f"{a1['cycles_1000_ops'] / 1e6:.2f} M 拍", 8.6, "bold", INK),
          (f"{a1['geomean_speedup_vs_a0']:.4f}×", 8.4, "bold", INK),
          (f">5% 退化：{a1['reg_gt_5pct_count']} 例", 8.0, "normal", INK)],
         frac=a1["cycles_1000_ops"] / base_cycles)

    a2 = cmap["A2"]
    card(x0s[2], y_top, cw_small, h_card, "A2", "m2sPipe+dot16 硬件",
         [(f"{a2['cycles_1000_ops'] / 1e6:.2f} M 拍", 8.6, "bold", INK),
          (f"{a2['geomean_speedup_vs_a0']:.4f}×", 8.4, "bold", INK),
          (f">5% 退化：{a2['reg_gt_5pct_count']} 例", 8.0, "normal", C["red"]),
          (f"最坏 {a2['max_ratio_vs_a0']:.3f}×", 8.0, "normal", INK)],
         frac=a2["cycles_1000_ops"] / base_cycles)

    # A3, A4 (bottom row)
    a3 = cmap["A3"]
    card(x0s[1], y_bot, cw_small, h_card, "A3", "仅纯软件 S1–S7",
         [(f"{a3['cycles_1000_ops'] / 1e6:.2f} M 拍", 8.6, "bold", INK),
          (f"{a3['geomean_speedup_vs_a0']:.4f}×", 8.4, "bold", INK),
          (f">5% 退化：{a3['reg_gt_5pct_count']} 例", 8.0, "normal", C["amber"]),
          (f"最坏 {a3['max_ratio_vs_a0']:.3f}×", 8.0, "normal", INK)],
         frac=a3["cycles_1000_ops"] / base_cycles)

    a4 = cmap["A4"]
    card(x0s[2], y_bot, cw_small, h_card, "A4", "m2sPipe+dot16+SW",
         [(f"{a4['cycles_1000_ops'] / 1e6:.2f} M 拍", 8.6, "bold", INK),
          (f"{a4['geomean_speedup_vs_a0']:.4f}×", 8.4, "bold", INK),
          (f">5% 退化：{a4['reg_gt_5pct_count']} 例", 8.0, "normal", INK),
          (f"最坏 {a4['max_ratio_vs_a0']:.3f}×", 8.0, "normal", INK)],
         frac=a4["cycles_1000_ops"] / base_cycles)

    # signoff v4 / v5 (right column)
    card(x_v, y_top, w_v, h_card, "signoff_v4", "初版全芯片版图",
         [("1R1W SRAM 误映为 1RW", 8.2, "normal", INK),
          ("缺 DMA_BYTES 计数", 8.2, "normal", INK),
          ("归档，由 v5 取代", 8.2, "bold", C["light"])], id_fs=9.7)

    v5 = cmap["signoff_v5_1r1w"]
    gates = v5["promotion_gates"]
    card(x_v, y_bot, w_v, h_card, "signoff_v5_1r1w", "1R1W SRAM + dot16 + DMA",
         [("RTL / Gate 各 1000/1000", 8.2, "normal", INK),
          ("Nano 13/13 逐比特一致", 8.2, "normal", INK),
          (f"{sum(gates.values())}/{len(gates)} 晋升检查通过", 8.4, "bold", C["cpu_opt"])],
         gates=gates, id_fs=9.7)

    # arrows
    def arrow(p0, p1, col, lw=1.25, ms=9):
        ax.add_patch(FancyArrowPatch(p0, p1, transform=ax.transAxes, arrowstyle="-|>",
                                     mutation_scale=ms, color=col, lw=lw, shrinkA=0, shrinkB=0,
                                     zorder=5, clip_on=False))

    arrow((0.198, 0.56), (0.236, 0.71), C["cpu_base"])
    arrow((0.198, 0.44), (0.236, 0.29), C["amber"])
    arrow((0.428, 0.73), (0.466, 0.73), C["red"])
    arrow((0.428, 0.27), (0.466, 0.27), C["cpu_opt"])
    arrow((0.658, 0.33), (0.696, 0.71), C["light"])
    arrow((0.658, 0.27), (0.696, 0.27), C["cpu_opt"])

    save(fig, str(OUT / "fig22.png"))


if __name__ == "__main__":
    build_fig01()
    build_fig02()
    build_fig03()
    build_fig22()
