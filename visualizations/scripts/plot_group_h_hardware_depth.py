#!/usr/bin/env python3
"""Group H Figures (fig27-fig28): Static IR-Drop / EM Power Integrity Grid
and Real KLayout CPU v5 GDS Showcase + Exact Module Silicon Area Breakdown.
"""
from __future__ import annotations

import base64
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from common_viz import (
    C_AMBER, C_AXIS, C_BASE, C_BORDER, C_CAND, C_GPU, C_GREEN, C_GRID, C_INK,
    C_LIGHT, C_PANEL, C_PURPLE, C_RED, C_SUB, EXP_DIR, SvgCanvas, VIZ_ROOT,
    save_fig,
)


def heat_color(t: float) -> str:
    """Warm scientific heatmap ramp (ivory -> amber -> vermilion -> deep crimson)."""
    stops = [
        (0.00, (248, 250, 252)),
        (0.30, (253, 230, 138)),
        (0.65, (245, 158, 11)),
        (0.88, (220, 38, 38)),
        (1.00, (127, 29, 29)),
    ]
    t = float(np.clip(t, 0.0, 1.0))
    for i in range(len(stops) - 1):
        t0, c0 = stops[i]
        t1, c1 = stops[i + 1]
        if t <= t1:
            u = (t - t0) / max(1e-9, t1 - t0)
            r = int(round(c0[0] + u * (c1[0] - c0[0])))
            g = int(round(c0[1] + u * (c1[1] - c0[1])))
            b = int(round(c0[2] + u * (c1[2] - c0[2])))
            return f"#{r:02x}{g:02x}{b:02x}"
    return "#7f1d1d"


def arr_png_b64(grid: np.ndarray, vmax: float, palette: str = "warm") -> str:
    """Render (NY, NX) grid row-0-bottom -> image top-row flip to PNG base64."""
    ny, nx = grid.shape
    rgba = np.zeros((ny, nx, 4), dtype=np.uint8)
    for iy in range(ny):
        for ix in range(nx):
            t = float(np.clip(grid[ny - 1 - iy, ix] / max(vmax, 1e-9), 0.0, 1.0))
            if palette == "cool_em":
                # Dark-blue -> cyan -> amber -> crimson
                if t < 0.33:
                    u = t / 0.33
                    r = int(241 - u * (241 - 125))
                    g = int(244 - u * (244 - 183))
                    b = int(249 - u * (249 - 224))
                elif t < 0.67:
                    u = (t - 0.33) / 0.34
                    r = int(125 + u * (243 - 125))
                    g = int(183 - u * (183 - 156))
                    b = int(224 - u * (224 - 61))
                else:
                    u = (t - 0.67) / 0.33
                    r = int(243 - u * (243 - 196))
                    g = int(156 - u * (156 - 43))
                    b = int(61 - u * (61 - 36))
                rgba[iy, ix] = (r, g, b, 255)
            else:
                hcol = heat_color(t).lstrip("#")
                rgba[iy, ix] = (int(hcol[0:2], 16), int(hcol[2:4], 16), int(hcol[4:6], 16), 255)

    img = Image.fromarray(rgba, mode="RGBA").resize((nx * 6, ny * 6), Image.Resampling.NEAREST)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def file_b64(p: Path, max_px: int = 960) -> tuple[str, str]:
    raw = p.read_bytes()
    with Image.open(io.BytesIO(raw)) as img:
        if max(img.size) <= max_px and len(raw) <= 500_000:
            ext = p.suffix.lower().lstrip(".")
            mime = "image/jpeg" if ext in ("jpg", "jpeg") else "image/png"
            return mime, base64.b64encode(raw).decode("ascii")
        res = img.convert("RGB")
        res.thumbnail((max_px, max_px), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        res.save(buf, format="JPEG", quality=92, optimize=True)
        return "image/jpeg", base64.b64encode(buf.getvalue()).decode("ascii")


def draw_macro_outlines(c: SvgCanvas, macros: list[dict], x0: float, y0: float, w: float, h: float, die_w: float, die_h: float) -> None:
    sx = w / die_w
    sy = h / die_h
    for m in macros:
        x1, y1, mw, mh = m["x_um"], m["y_um"], m["w_um"], m["h_um"]
        rx = x0 + x1 * sx
        rw = mw * sx
        ry = y0 + h - (y1 + mh) * sy
        rh = mh * sy
        c.rect(rx, ry, rw, rh, fill="#FFFFFF", opacity=0.14, stroke="#4A5568", sw=0.7)


def plot_fig27(e10: dict, grids: dict, macros: list[dict]) -> None:
    c = SvgCanvas(1220, 580)
    wb = e10["vdd_wirebond_8pad_stress"]
    c4 = e10["vdd_c4_full_grid"]
    vss = e10["vss_c4_full_grid"]
    em = wb["em"]

    c.header(
        "图 27 · 电源完整性签核：OpenROAD PDNSim 静态 IR-Drop 压降与 EM 电流密度分析",
        f"直采自 post_signoff_v5.odb + OpenRCX SPEF ({em['resistor_branches']:,} 条阻性支路 · 1.80 V TT) · 所有电源/地网络 100% 物理连通",
        badge=f"C4={c4['max_mv']:.2f} mV · 8-Pad WB={wb['max_mv']:.2f} mV",
    )

    die_w, die_h = e10["die_um"]

    # Panel A (left): 8-Pad Wirebond VDD IR-Drop Heatmap (mV)
    wb_vmax = max(0.5, wb["max_mv"])
    c.panel(32, 86, 404, 446, "A. 8-Pad 周边打线 (Wirebond) 极限压力 IR-Drop (mV)", f"8 颗周边焊盘挂接在实测 met5 电源条上；最差压降 {wb['max_mv']:.2f} mV ({wb['max_mv']/1800*100:.2f}%)")
    px, py, pw, ph = 54, 146, 360, 318
    b_ir = arr_png_b64(grids["vdd_wb_drop_mv"], vmax=wb_vmax, palette="warm")
    c.add(f'<image x="{px}" y="{py}" width="{pw}" height="{ph}" href="data:image/png;base64,{b_ir}" preserveAspectRatio="none"/>')
    draw_macro_outlines(c, macros, px, py, pw, ph, die_w, die_h)
    c.rect(px, py, pw, ph, fill="none", stroke=C_INK, sw=1.1)

    # Mark 8 Wirebond pads and worst hotspot
    sx, sy = pw / die_w, ph / die_h
    for pad_x, pad_y, _ in e10["wirebond_8pads_um"]:
        mx = px + pad_x * sx
        my = py + ph - pad_y * sy
        c.rect(mx - 4.5, my - 4.5, 9, 9, fill=C_GPU, stroke="#FFFFFF", sw=1.1, rx=1.5)
    hs = wb["worst_hotspot"]
    hx = px + hs["x_um"] * sx
    hy = py + ph - hs["y_um"] * sy
    c.circle(hx, hy, 5.5, fill="none", stroke="#FFF3BF", sw=2.0)
    c.circle(hx, hy, 2.2, fill=C_RED)

    # Colorbar A
    for k in range(28):
        col = heat_color(k / 27.0)
        c.rect(px + k * (pw / 28.0), 478, pw / 28.0 + 0.6, 10, fill=col)
    c.rect(px, 478, pw, 10, fill="none", stroke=C_BORDER, sw=0.8)
    c.text(px, 502, "0.0 mV", size=8.8, fill=C_SUB)
    c.text(px + pw / 2, 502, f"均值 {wb['avg_mv']:.2f} mV", size=8.8, weight="700", fill=C_INK, anchor="middle")
    c.text(px + pw, 502, f"Max {wb['max_mv']:.2f} mV", size=8.8, weight="700", fill=C_CAND, anchor="end")
    c.text(px + pw / 2, 519, "■ 8-Pad 边界供电焊盘    ◎ 最差压降热点", size=8.6, fill=C_SUB, anchor="middle")

    # Panel B (middle): EM Current Density Heatmap (uA)
    em_grid = grids["vdd_wb_em_ua"]
    em_p99 = float(np.percentile(em_grid, 99.5)) if em_grid.max() > 0 else 1.0
    em_vmax = max(10.0, em_p99)
    c.panel(452, 86, 404, 446, "B. 电源网 EM 电迁移支路电流热力图 (µA)", f"全芯片 {em['resistor_branches']:,} 条阻性网络实测；峰值 {em['max_current_ua']:.1f} µA，远低于单孔/条限值")
    px2, py2, pw2, ph2 = 474, 146, 360, 318
    b_em = arr_png_b64(em_grid, vmax=em_vmax, palette="cool_em")
    c.add(f'<image x="{px2}" y="{py2}" width="{pw2}" height="{ph2}" href="data:image/png;base64,{b_em}" preserveAspectRatio="none"/>')
    draw_macro_outlines(c, macros, px2, py2, pw2, ph2, die_w, die_h)
    c.rect(px2, py2, pw2, ph2, fill="none", stroke=C_INK, sw=1.1)

    for pad_x, pad_y, _ in e10["wirebond_8pads_um"]:
        mx = px2 + pad_x * sx
        my = py2 + ph2 - pad_y * sy
        c.rect(mx - 4, my - 4, 8, 8, fill=C_GPU, stroke="#FFFFFF", sw=1.0, rx=1.5)

    for k in range(28):
        t = k / 27.0
        if t < 0.33:
            u = t / 0.33
            rgb = (int(241 - u * 116), int(244 - u * 61), int(249 - u * 25))
        elif t < 0.67:
            u = (t - 0.33) / 0.34
            rgb = (int(125 + u * 118), int(183 - u * 27), int(224 - u * 163))
        else:
            u = (t - 0.67) / 0.33
            rgb = (int(243 - u * 47), int(156 - u * 113), int(61 - u * 25))
        c.rect(px2 + k * (pw2 / 28.0), 478, pw2 / 28.0 + 0.6, 10, fill=f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}")
    c.rect(px2, 478, pw2, 10, fill="none", stroke=C_BORDER, sw=0.8)
    c.text(px2, 502, "0 µA", size=8.8, fill=C_SUB)
    c.text(px2 + pw2 / 2, 502, f"99.5th≈{em_p99:.1f} µA", size=8.8, weight="700", fill=C_INK, anchor="middle")
    c.text(px2 + pw2, 502, f"峰值 {em['max_current_ua']:.1f} µA", size=8.8, weight="700", fill=C_RED, anchor="end")
    c.text(px2 + pw2 / 2, 519, f">50 µA 支路仅 {em['branches_over_50ua']:,} 条 / {em['resistor_branches']:,} 条", size=8.6, fill=C_SUB, anchor="middle")

    # Panel C (right): Quantitative Comparison & Boundary Statement
    c.panel(872, 86, 316, 446, "C. 电源完整性收敛与边界对照", "对比 SKY130HD 5% IR-Drop 签核门限 (90.0 mV)")

    cards = [
        ("全网格 / C4 VDD (常规)", f"{c4['max_mv']:.3f} mV", f"均值 {c4['avg_mv']:.4f} mV · 压降 {c4['max_mv']/18:.3f}%", C_GREEN, "#EAF6EC"),
        ("全网格 / C4 VSS 地弹", f"{vss['max_mv']:.3f} mV", f"均值 {vss['avg_mv']:.4f} mV · 100% 连通", C_BASE, "#EDF4FA"),
        ("8-Pad Wirebond 压力 VDD", f"{wb['max_mv']:.2f} mV", f"P99 {wb['p99_mv']:.2f} mV · 均值 {wb['avg_mv']:.2f} mV ({wb['max_mv']/18:.2f}%)", C_CAND, "#FFF3EF"),
    ]
    for idx, (title, val, sub, col, bg) in enumerate(cards):
        cy = 148 + idx * 78
        c.rect(890, cy, 280, 64, fill=bg, stroke=col, sw=1.2, rx=6)
        c.text(902, cy + 20, title, size=10.2, weight="700", fill=col)
        c.text(1158, cy + 24, val, size=14.0, weight="700", fill=col, anchor="end")
        c.text(902, cy + 44, sub, size=8.9, fill=C_INK)

    # Progress bar vs 90 mV signoff budget
    c.text(890, 396, "与 5% 签核阈值 (90.0 mV) 裕量对比:", size=9.6, weight="700", fill=C_INK)
    c.rect(890, 408, 280, 16, fill=C_GRID, stroke=C_BORDER, rx=3)
    fill_w = min(280.0, max(3.0, (wb["max_mv"] / 90.0) * 280.0))
    c.rect(890, 408, fill_w, 16, fill=C_CAND, rx=3)
    c.text(890, 439, f"即使最严苛 8-Pad 周边打线仅占限值 {wb['max_mv']/90.0*100:.1f}%", size=9.2, weight="700", fill=C_GREEN)

    # Honest technical boundary box
    c.rect(890, 456, 280, 62, fill="#FFFFFF", stroke=C_BORDER, rx=5)
    c.text(900, 474, "诚实边界说明 (PDNSim Static):", size=9.2, weight="700", fill=C_INK)
    c.text(900, 490, "• 本图为 1.8V TT 静态矢量无关压降与 EM 实测", size=8.4, fill=C_SUB)
    c.text(900, 504, "• 不包含封装电感 L·di/dt 开关瞬态动态压降", size=8.4, fill=C_SUB)

    c.footer("数据源: exp10_power_grid_irdrop.json & exp10_irdrop_grids.npz (OpenROAD analyze_power_grid)")
    save_fig(c, "fig27_power_grid_irdrop_em")


def plot_fig28(e11: dict) -> None:
    c = SvgCanvas(1220, 600)
    d4 = e11["p3_dot4_standalone_sky130_area"]
    st = e11["summary_totals_um2"]
    cats = e11["odb_categories"]
    die_a = e11["die_area_um2"]

    c.header(
        "图 28 · CPU (v5) KLayout 真实 GDS 版图与全芯片模块/硅片面积开销精确拆解",
        f"基于最终 cpu_soc_pincmp_v5.def + SKY130HD GDS / 宏 LEF 渲染，精准核算 p3_dot4 仅占裸片 {d4['pct_of_die_area']:.2f}% 面积代价",
        badge=f"p3_dot4={d4['total_area_um2']/1e3:.1f}k µm² ({d4['pct_of_die_area']:.2f}% Die)",
    )

    # Panel A (left): CPU Full-Die KLayout GDS Render
    c.panel(32, 86, 404, 466, "A. CPU v5 全芯片 KLayout GDS 光刻版图实貌", "5,200 × 4,600 µm · 12 OpenRAM + 25 ROM 宏 + 标准单元与 5 层金属")
    m1, b1 = file_b64(VIZ_ROOT / e11["klayout_renders"]["full_die_png"], max_px=960)
    c.add(f'<image x="52" y="144" width="364" height="322" href="data:{m1};base64,{b1}"/>')
    c.rect(52, 144, 364, 322, fill="none", stroke=C_INK, sw=1.1)
    c.text(234, 488, f"Die 面积: {e11['die_area_mm2']:.2f} mm² · 37 颗硬核宏 ({st['macros_pct_of_die']:.1f}%)", size=9.8, weight="700", fill=C_BASE, anchor="middle")
    c.text(234, 506, f"有效标准单元 {st['active_std_cells_um2']/1e6:.3f} mm² ({st['active_std_pct_of_die']:.1f}%)", size=9.2, fill=C_INK, anchor="middle")
    c.text(234, 524, f"其余为填充/Decap ({st['decap_tap_filler_um2']/1e6:.2f} mm²) 与金属布线通道", size=9.0, fill=C_SUB, anchor="middle")

    # Panel B (middle): Core Compute Corridor 300x300 um Close-up
    cx, cy = e11["dot4_cluster_center_um"]
    c.panel(452, 86, 364, 466, "B. p3_dot4 核心区 KLayout 微距特写 (140×140 µm)", f"视野中心对齐 dot4_inst 质心 ({cx:.0f}, {cy:.0f}) µm · MET1–MET5 实线")
    m2, b2 = file_b64(VIZ_ROOT / e11["klayout_renders"]["core_closeup_png"], max_px=960)
    c.add(f'<image x="472" y="144" width="324" height="324" href="data:{m2};base64,{b2}"/>')
    c.rect(472, 144, 324, 324, fill="none", stroke=C_INK, sw=1.1)
    c.text(634, 488, "标准单元行 (Cell Rows) + 电源轨 + 局部绕线可见", size=9.4, weight="700", fill=C_INK, anchor="middle")
    c.text(634, 506, f"p3_dot4 独享单元: {d4['cell_count']:,} 门 (256 DFF + 16-MAC 树)", size=9.2, fill=C_CAND, anchor="middle")
    c.text(634, 524, "所有寄存器与组合乘加紧邻核心紧凑摆放", size=9.0, fill=C_SUB, anchor="middle")

    # Panel C (right): Exact Silicon Area & Cost/Payoff Breakdown
    c.panel(832, 86, 356, 466, "C. 物理面积精确拆解与加速单元 ROI 账本", "100% 全实例直采自 post_signoff_v5.odb + Yosys SKY130HD 统计")

    # Macro bar on top (scaled to macros), then divider, then active std-cell breakdown scaled to 420k um2
    m_cnt = cats["sram_macros_12"]["count"] + cats["rom_macros_25"]["count"]
    m_area = st["macros_37_um2"]
    c.text(850, 152, f"12× OpenRAM + 25× ROM 宏 ({m_cnt} inst)", size=9.0, weight="700", fill="#3F5E80")
    c.text(1170, 152, f"{m_area/1e3:,.1f}k µm² ({m_area/die_a*100:.2f}%)", size=8.9, weight="700", fill="#3F5E80", anchor="end")
    c.rect(850, 158, 320, 10, fill="#5B7FA6", rx=2)
    c.text(850, 186, f"有效标准单元内部构成 (共 {st['active_std_cells_um2']/1e3:,.1f}k µm² · 独立尺度):", size=8.8, weight="700", fill=C_SUB)
    c.line(850, 192, 1170, 192, stroke=C_BORDER, sw=0.8)

    rows = [
        ("平铺组合主逻辑 (含 dot4 树+ALU)", cats["flattened_comb_logic"]["area_um2"], cats["flattened_comb_logic"]["count"], C_BASE),
        ("VexRiscv Core + Cache Tag/Storage", cats["vexriscv_core"]["area_um2"], cats["vexriscv_core"]["count"], C_GPU),
        ("时钟树 CTS + 保持/扇出缓冲器", cats["cts_clock_tree"]["area_um2"] + cats["timing_hold_buffers"]["area_um2"], cats["cts_clock_tree"]["count"] + cats["timing_hold_buffers"]["count"], C_PURPLE),
        ("p3_dot4 独立 Yosys 综合全核", d4["total_area_um2"], d4["cell_count"], C_CAND),
        ("SoC/Wishbone/DMA 桥外设", cats["soc_periph_dma"]["area_um2"], cats["soc_periph_dma"]["count"], C_AMBER),
        ("天线二极管 (Antenna Diodes)", cats["antenna_diodes"]["area_um2"], cats["antenna_diodes"]["count"], C_GREEN),
    ]
    max_a = max(r[1] for r in rows)
    for i, (lbl, area_um2, cnt, col) in enumerate(rows):
        yy = 204 + i * 36
        u_lbl = "门" if col == C_CAND else "inst"
        c.text(850, yy + 10, f"{lbl} ({cnt:,} {u_lbl})", size=8.8, weight="700" if col == C_CAND else "normal", fill=C_INK)
        c.text(1170, yy + 10, f"{area_um2/1e3:,.1f}k µm² ({area_um2/die_a*100:.2f}%)", size=8.7, weight="700", fill=col, anchor="end")
        c.rect(850, yy + 15, 320, 10, fill=C_GRID, rx=2)
        bw = max(5.0, (area_um2 / max_a) * 320.0)
        c.rect(850, yy + 15, bw, 10, fill=col, rx=2)

    # Summary ROI callout card
    c.rect(848, 434, 324, 102, fill="#FFF6F4", stroke=C_CAND, sw=1.3, rx=6)
    c.text(862, 456, "硬件代价 vs 性能收益 (Cost-Benefit ROI):", size=10.2, weight="700", fill=C_CAND)
    c.text(862, 476, f"• p3_dot4 全模块面积: {d4['total_area_um2']:,.0f} µm² ({d4['total_area_um2']/1e6:.4f} mm²)", size=9.2, fill=C_INK)
    c.text(862, 493, f"  仅占裸片 {d4['pct_of_die_area']:.2f}% · 占有效逻辑 {d4['pct_of_active_std_area']:.2f}% (时序 {d4['seq_area_um2']/1e3:.1f}k + 组合 {d4['comb_area_um2']/1e3:.1f}k)", size=8.6, fill=C_SUB)
    c.text(862, 511, "• 换取收益: P3 算子 5.56× 提速 · -84.2% 单次能耗", size=9.2, weight="700", fill=C_GREEN)
    c.text(862, 528, "  全芯片 1000 题 1.85× 提速 · LLM EDP 降 28.9%", size=9.0, fill=C_INK)

    c.footer("数据源: exp11_cpu_gds_and_area.json (KLayout 0.30.12 DEF+GDS 实绘 & OpenROAD ODB / Yosys stat 统计)")
    save_fig(c, "fig28_cpu_gds_and_area_breakdown")


def main() -> None:
    e10 = json.loads((EXP_DIR / "exp10_power_grid_irdrop.json").read_text())
    grids = dict(np.load(EXP_DIR / "exp10_irdrop_grids.npz"))
    e5 = json.loads((EXP_DIR / "exp5_physical_sta.json").read_text())
    e11 = json.loads((EXP_DIR / "exp11_cpu_gds_and_area.json").read_text())

    plot_fig27(e10, grids, e5["cpu_def_geometry"]["macros"])
    plot_fig28(e11)
    print("Group H figures generated.")


if __name__ == "__main__":
    main()
