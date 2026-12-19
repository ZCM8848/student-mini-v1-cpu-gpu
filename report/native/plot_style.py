#!/usr/bin/env python3
"""Shared style for the report's native figures.

Usage:
    from plot_style import apply_style, C, GRID, INK, save
    apply_style()
"""
from __future__ import annotations
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

import os

FONT_DIR = "C:/Windows/Fonts"
FONT_FAMILY = "Microsoft YaHei"
if os.path.isdir(FONT_DIR) and os.path.exists(FONT_DIR + "/msyh.ttc"):
    for _f in ("msyh.ttc", "msyhbd.ttc"):
        if os.path.exists(FONT_DIR + "/" + _f):
            font_manager.fontManager.addfont(FONT_DIR + "/" + _f)
else:
    FONT_FAMILY = "Noto Sans CJK SC"
    for _f in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
               "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"):
        if os.path.exists(_f):
            try:
                font_manager.fontManager.addfont(_f)
            except Exception:
                pass

# Core palette, consistent with the hand-drawn silicon plates.
C = {
    "cpu_base": "#9EA2A8",     # warm slate
    "cpu_opt":  "#B45638",     # terracotta
    "cpu_lt":   "#D7B5A4",
    "gpu_base": "#8FC3BD",     # pale teal
    "gpu_opt":  "#1E6F66",     # deep teal
    "gpu_lt":   "#C6E3DF",
    "amber":    "#C79743",
    "amber_lt": "#F1E3C8",
    "green":    "#3E7D55",
    "red":      "#A83A2C",
    "ink":      "#1F1D19",
    "sub":      "#5E594F",
    "light":    "#8E8779",
    "grid":     "#E4DFD3",
    "border":   "#D3CBBB",
    "panel":    "#FCFAF4",
    "white":    "#FFFFFF",
}
GRID = C["grid"]
INK = C["ink"]
SUB = C["sub"]
LIGHT = C["light"]


def apply_style(base: float = 9.0):
    """Set a consistent, report-readable sans style. Do not call plt.title() in figures."""
    plt.rcParams.update({
        "font.family": FONT_FAMILY,
        "font.sans-serif": [FONT_FAMILY, "Noto Sans CJK SC", "Noto Sans CJK JP", "Droid Sans Fallback", "DejaVu Sans"],
        "font.size": base,
        "axes.titlesize": base + 1.0,
        "axes.labelsize": base + 0.5,
        "xtick.labelsize": base - 0.5,
        "ytick.labelsize": base - 0.5,
        "legend.fontsize": base - 0.5,
        "figure.titlesize": base + 1.0,
        "axes.edgecolor": C["border"],
        "axes.labelcolor": C["ink"],
        "axes.linewidth": 0.7,
        "axes.unicode_minus": False,
        "text.color": C["ink"],
        "xtick.color": C["sub"],
        "ytick.color": C["sub"],
        "grid.color": C["grid"],
        "grid.linewidth": 0.7,
        "grid.alpha": 1.0,
        "figure.facecolor": C["white"],
        "axes.facecolor": C["white"],
        "savefig.facecolor": C["white"],
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.04,
        "legend.frameon": False,
        "legend.handlelength": 1.4,
        "legend.columnspacing": 1.2,
        "legend.handletextpad": 0.6,
        "lines.linewidth": 1.6,
        "lines.markersize": 4,
        "patch.linewidth": 0.0,
        "pdf.fonttype": 42,
    })


def style_axes(ax, grid: str = "y", spines: str = "open"):
    """Clean, low-ink axes. grid in {'y','x','both','none'}."""
    if grid == "y":
        ax.yaxis.grid(True)
    elif grid == "x":
        ax.xaxis.grid(True)
    elif grid == "both":
        ax.grid(True)
    else:
        ax.grid(False)
    ax.set_axisbelow(True)
    if spines == "open":
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    elif spines == "all":
        for s in ax.spines.values():
            s.set_visible(True)
            s.set_color(C["border"])
    ax.tick_params(axis="both", length=2.5, width=0.6, pad=2.5)
    return ax


def save(fig, path: str):
    import os
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    fig.savefig(path, dpi=300, bbox_inches="tight", pad_inches=0.04, facecolor="white")
    plt.close(fig)


def panel_label(fig, ax, label, dx: float = -0.01, dy: float = 1.04):
    """Place a small uniform panel label (a), (b), ... outside the axes."""
    ax.text(dx, dy, label, transform=ax.transAxes, ha="right", va="bottom",
            fontsize=9.0, color=C["sub"], fontweight="bold")
