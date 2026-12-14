#!/usr/bin/env python3
"""Shared SVG + HiDPI PNG visualization helpers (zero matplotlib dependency).

Uses Noto Sans CJK SC + DejaVu Sans for crisp Chinese/English technical typography,
colorblind-safe Okabe-Ito-inspired palette, and Rsvg + Cairo for crisp raster PNG export.
"""
from __future__ import annotations

import html
import math
from pathlib import Path
from typing import Iterable, Sequence

import cairo
import gi

gi.require_version("Rsvg", "2.0")
from gi.repository import Rsvg

# Publication palette (colorblind-safe, high contrast on white/ivory paper)
C_BG = "#FFFFFF"
C_PANEL = "#FAF9F5"
C_PANEL_ALT = "#F3F0E8"
C_BORDER = "#DFD9CC"
C_AXIS = "#9B9488"
C_GRID = "#EBE7DF"
C_INK = "#1E1D1A"
C_SUB = "#5F5B53"
C_LIGHT = "#8C867C"

C_BASE = "#3B6998"       # Slate Blue  -> Baseline CPU
C_BASE_LT = "#7DA3C9"
C_CAND = "#C84B31"       # Terracotta  -> Candidate CPU (signoff_v5_1r1w)
C_CAND_LT = "#E8927E"
C_GPU = "#1E847F"        # Emerald Teal -> GPU (vortex_physical_top)
C_GPU_LT = "#6DBBB7"
C_AMBER = "#D4882A"      # Amber -> Highlight / Caution
C_PURPLE = "#7851A9"     # Violet -> Synergy / P2 / Hold
C_GREEN = "#2E7D32"      # Pass Green
C_RED = "#B3261E"        # Violation / Alert

FONT_SANS = "'Noto Sans CJK SC', 'Noto Sans CJK HK', 'DejaVu Sans', sans-serif"
FONT_MONO = "'Noto Sans Mono CJK SC', 'DejaVu Sans Mono', monospace"

REPO_ROOT = Path(__file__).resolve().parents[2]
VIZ_ROOT = REPO_ROOT / "visualizations"
EXP_DIR = VIZ_ROOT / "experiments"
FIG_DIR = VIZ_ROOT / "figures"
DELIV_ROOT = REPO_ROOT / "deliverables"
SOURCE_ROOT = REPO_ROOT / "source"


def esc(s: object) -> str:
    return html.escape(str(s), quote=True)


def fmt_num(v: float, d: int = 2) -> str:
    if abs(v) >= 1e6:
        return f"{v / 1e6:.{d}f}M"
    if abs(v) >= 1e3 and d == 0:
        return f"{int(round(v)):,}"
    return f"{v:.{d}f}"


def nice_bounds(vmin: float, vmax: float, pad_hi: float = 1.12, force_zero: bool = True) -> tuple[float, float]:
    lo = 0.0 if force_zero and vmin >= 0 else vmin
    hi = vmax * pad_hi if vmax > lo else lo + 1.0
    if hi <= lo:
        hi = lo + 1.0
    return lo, hi


def nice_ticks(lo: float, hi: float, target: int = 5) -> list[float]:
    span = hi - lo
    if span <= 0:
        return [lo]
    raw_step = span / max(1, target)
    mag = 10 ** math.floor(math.log10(raw_step))
    norm = raw_step / mag
    if norm <= 1.0:
        step = 1.0 * mag
    elif norm <= 2.0:
        step = 2.0 * mag
    elif norm <= 2.5:
        step = 2.5 * mag
    elif norm <= 5.0:
        step = 5.0 * mag
    else:
        step = 10.0 * mag
    start = math.ceil(lo / step - 1e-9) * step
    ticks = []
    v = start
    while v <= hi + step * 1e-9:
        ticks.append(round(v, 10))
        v += step
    return ticks


class SvgCanvas:
    def __init__(self, width: int, height: int, bg: str = C_BG):
        self.w = width
        self.h = height
        self.bg = bg
        self.defs: list[str] = [
            f'<style>text {{ font-family: {FONT_SANS}; fill: {C_INK}; }}</style>',
            '<marker id="arrow-dark" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#44413B"/></marker>',
            f'<marker id="arrow-cand" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="{C_CAND}"/></marker>',
            f'<marker id="arrow-base" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="{C_BASE}"/></marker>',
        ]
        self.body: list[str] = []
        self._clip_id = 0

    def add_def(self, s: str) -> None:
        self.defs.append(s)

    def add_clip(self, x: float, y: float, w: float, h: float) -> str:
        self._clip_id += 1
        cid = f"clip_{self._clip_id}"
        self.defs.append(f'<clipPath id="{cid}"><rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}"/></clipPath>')
        return cid

    def add(self, s: str) -> None:
        self.body.append(s)

    def rect(self, x: float, y: float, w: float, h: float, fill: str = "none", stroke: str = "none",
             sw: float = 1.0, rx: float = 0.0, opacity: float = 1.0, dash: str = "") -> None:
        d = f' stroke-dasharray="{dash}"' if dash else ""
        op = f' opacity="{opacity:.3f}"' if opacity < 0.999 else ""
        r = f' rx="{rx:.1f}"' if rx > 0 else ""
        self.body.append(
            f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(0.0, w):.2f}" height="{max(0.0, h):.2f}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw:.2f}"{r}{op}{d}/>'
        )

    def line(self, x1: float, y1: float, x2: float, y2: float, stroke: str = C_AXIS,
             sw: float = 1.0, dash: str = "", opacity: float = 1.0, marker_end: str = "") -> None:
        d = f' stroke-dasharray="{dash}"' if dash else ""
        op = f' opacity="{opacity:.3f}"' if opacity < 0.999 else ""
        me = f' marker-end="url(#{marker_end})"' if marker_end else ""
        self.body.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{stroke}" stroke-width="{sw:.2f}"{d}{op}{me}/>'
        )

    def polyline(self, pts: Sequence[tuple[float, float]], stroke: str = C_CAND, sw: float = 2.0,
                 fill: str = "none", dash: str = "", opacity: float = 1.0) -> None:
        pstr = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        d = f' stroke-dasharray="{dash}"' if dash else ""
        op = f' opacity="{opacity:.3f}"' if opacity < 0.999 else ""
        self.body.append(
            f'<polyline points="{pstr}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:.2f}" '
            f'stroke-linejoin="round" stroke-linecap="round"{d}{op}/>'
        )

    def polygon(self, pts: Sequence[tuple[float, float]], fill: str = C_CAND, stroke: str = "none",
                sw: float = 1.0, opacity: float = 1.0) -> None:
        pstr = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        op = f' opacity="{opacity:.3f}"' if opacity < 0.999 else ""
        self.body.append(
            f'<polygon points="{pstr}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:.2f}"{op}/>'
        )

    def circle(self, cx: float, cy: float, r: float, fill: str = C_CAND, stroke: str = "none",
               sw: float = 1.0, opacity: float = 1.0) -> None:
        op = f' opacity="{opacity:.3f}"' if opacity < 0.999 else ""
        self.body.append(
            f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:.2f}"{op}/>'
        )

    def text(self, x: float, y: float, txt: object, size: float = 12.0, fill: str = C_INK,
             anchor: str = "start", weight: str = "normal", mono: bool = False,
             rotate: float | None = None, opacity: float = 1.0) -> None:
        ff = f' font-family="{FONT_MONO}"' if mono else ""
        fw = f' font-weight="{weight}"' if weight != "normal" else ""
        rot = f' transform="rotate({rotate:.2f} {x:.2f} {y:.2f})"' if rotate is not None else ""
        op = f' opacity="{opacity:.3f}"' if opacity < 0.999 else ""
        self.body.append(
            f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size:.1f}" fill="{fill}" '
            f'text-anchor="{anchor}"{fw}{ff}{rot}{op}>{esc(txt)}</text>'
        )

    def header(self, title: str, subtitle: str, badge: str = "") -> None:
        self.rect(0, 0, self.w, self.h, fill=self.bg)
        self.rect(0, 0, self.w, 6, fill=C_CAND)
        self.text(32, 34, title, size=19, weight="700", fill=C_INK)
        self.text(32, 56, subtitle, size=12, fill=C_SUB)
        if badge:
            bw = max(120, len(badge) * 8 + 26)
            self.rect(self.w - 32 - bw, 18, bw, 26, fill=C_PANEL_ALT, stroke=C_BORDER, rx=13)
            self.text(self.w - 32 - bw / 2, 35, badge, size=11, weight="600", fill=C_SUB, anchor="middle")
        self.line(32, 68, self.w - 32, 68, stroke=C_BORDER, sw=1.0)

    def footer(self, source_note: str) -> None:
        self.line(32, self.h - 32, self.w - 32, self.h - 32, stroke=C_GRID, sw=1.0)
        self.text(32, self.h - 14, source_note, size=10.0, fill=C_LIGHT)
        self.text(self.w - 32, self.h - 14, "SKY130HD · 100 MHz Signoff Evaluation", size=10.0, fill=C_LIGHT, anchor="end")

    def panel(self, x: float, y: float, w: float, h: float, title: str = "", subtitle: str = "") -> None:
        self.rect(x, y, w, h, fill=C_PANEL, stroke=C_BORDER, sw=1.0, rx=8)
        if title:
            self.text(x + 14, y + 22, title, size=13.5, weight="700", fill=C_INK)
        if subtitle:
            self.text(x + 14, y + 38, subtitle, size=10.5, fill=C_SUB)

    def legend(self, x: float, y: float, items: Sequence[tuple[str, str, str]], horizontal: bool = True,
               size: float = 11.0, gap: float = 18.0) -> None:
        """items: list of (label, color, kind) where kind in {'box','line','dot','dash'}."""
        cx = x
        cy = y
        for label, col, kind in items:
            if kind == "line":
                self.line(cx, cy - 4, cx + 18, cy - 4, stroke=col, sw=2.4)
            elif kind == "dash":
                self.line(cx, cy - 4, cx + 18, cy - 4, stroke=col, sw=2.0, dash="4,3")
            elif kind == "dot":
                self.circle(cx + 8, cy - 4, 4.5, fill=col)
            else:
                self.rect(cx, cy - 10, 12, 12, fill=col, rx=2)
            tx = cx + (23 if kind in ("line", "dash") else 17)
            self.text(tx, cy, label, size=size, fill=C_SUB)
            approx_w = sum(11.0 if ord(ch) > 127 else 6.6 for ch in label) * (size / 11.0)
            if horizontal:
                cx = tx + approx_w + gap
            else:
                cy += size + 7

    def render(self) -> str:
        defs_s = "\n  ".join(self.defs)
        body_s = "\n  ".join(self.body)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}">\n'
            f'  <defs>\n  {defs_s}\n  </defs>\n'
            f'  {body_s}\n'
            f'</svg>\n'
        )


def draw_axes_grid(
    c: SvgCanvas,
    px: float,
    py: float,
    pw: float,
    ph: float,
    ymin: float,
    ymax: float,
    ylabel: str = "",
    ytick_fmt=None,
    log_y: bool = False,
    y_ticks: Sequence[float] | None = None,
) -> tuple[callable, list[float]]:
    if ytick_fmt is None:
        ytick_fmt = lambda v: f"{v:g}"

    if log_y:
        lmin, lmax = math.log10(ymin), math.log10(ymax)
        def sy(v: float) -> float:
            lv = math.log10(max(v, 1e-12))
            return py + ph - (lv - lmin) / (lmax - lmin) * ph
        if y_ticks is None:
            p0 = math.floor(lmin)
            p1 = math.ceil(lmax)
            ticks = []
            for p in range(p0, p1 + 1):
                for m in (1.0, 2.0, 5.0):
                    val = m * (10 ** p)
                    if ymin * 0.99 <= val <= ymax * 1.01:
                        ticks.append(val)
        else:
            ticks = list(y_ticks)
    else:
        def sy(v: float) -> float:
            return py + ph - (v - ymin) / max(1e-12, (ymax - ymin)) * ph
        ticks = list(y_ticks) if y_ticks is not None else nice_ticks(ymin, ymax, target=5)

    for tv in ticks:
        yy = sy(tv)
        if py - 2 <= yy <= py + ph + 2:
            c.line(px, yy, px + pw, yy, stroke=C_GRID, sw=1.0)
            c.text(px - 8, yy + 4, ytick_fmt(tv), size=10.5, fill=C_SUB, anchor="end")

    c.line(px, py, px, py + ph, stroke=C_AXIS, sw=1.2)
    c.line(px, py + ph, px + pw, py + ph, stroke=C_AXIS, sw=1.2)
    if ylabel:
        c.text(px - 44, py + ph / 2, ylabel, size=11.0, fill=C_SUB, anchor="middle", rotate=-90)
    return sy, ticks


def draw_errbar(c: SvgCanvas, x: float, y_lo: float, y_hi: float, stroke: str = C_INK, sw: float = 1.6, cap: float = 5.0) -> None:
    c.line(x, y_lo, x, y_hi, stroke=stroke, sw=sw)
    c.line(x - cap, y_lo, x + cap, y_lo, stroke=stroke, sw=sw)
    c.line(x - cap, y_hi, x + cap, y_hi, stroke=stroke, sw=sw)


def save_fig(canvas: SvgCanvas, stem: str | Path, scale: float = 2.5) -> tuple[Path, Path]:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    stem_p = Path(stem) if Path(stem).is_absolute() else (FIG_DIR / stem)
    svg_path = stem_p.with_suffix(".svg")
    png_path = stem_p.with_suffix(".png")
    svg_text = canvas.render()
    svg_bytes = svg_text.encode("utf-8")
    svg_path.write_bytes(svg_bytes)

    handle = Rsvg.Handle.new_from_data(svg_bytes)
    pw = int(round(canvas.w * scale))
    ph = int(round(canvas.h * scale))
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, pw, ph)
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(1.0, 1.0, 1.0)
    ctx.paint()
    ctx.scale(scale, scale)
    vp = Rsvg.Rectangle()
    vp.x = 0.0
    vp.y = 0.0
    vp.width = float(canvas.w)
    vp.height = float(canvas.h)
    handle.render_document(ctx, vp)
    surf.write_to_png(str(png_path))
    if not svg_path.exists() or svg_path.stat().st_size == 0:
        raise RuntimeError(f"Empty SVG: {svg_path}")
    if not png_path.exists() or png_path.stat().st_size == 0:
        raise RuntimeError(f"Empty PNG: {png_path}")
    return svg_path, png_path
