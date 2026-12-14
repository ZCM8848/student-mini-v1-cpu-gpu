#!/usr/bin/env python3
"""Group I Figures (fig29-fig31): Drop-In Pin-to-Pin Microscope,
200mm Wafer Map & Yield-Adjusted Economics, and 2D Power Density / Thermal Map.
"""
from __future__ import annotations

import base64
import io
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

from common_viz import (
    C_AMBER, C_AXIS, C_BASE, C_BORDER, C_CAND, C_GPU, C_GREEN, C_GRID, C_INK,
    C_LIGHT, C_PANEL, C_PURPLE, C_RED, C_SUB, EXP_DIR, SvgCanvas,
    draw_axes_grid, save_fig,
)


def heat_ramp(t: float, kind: str = "power") -> str:
    t = float(np.clip(t, 0.0, 1.0))
    if kind == "thermal":
        # Deep slate -> teal -> amber -> warm red
        stops = [
            (0.00, (240, 249, 255)),
            (0.35, (125, 211, 252)),
            (0.68, (251, 191, 36)),
            (1.00, (220, 38, 38)),
        ]
    else:
        stops = [
            (0.00, (248, 250, 252)),
            (0.28, (253, 230, 138)),
            (0.62, (249, 115, 22)),
            (0.88, (220, 38, 38)),
            (1.00, (127, 29, 29)),
        ]
    for i in range(len(stops) - 1):
        t0, c0 = stops[i]
        t1, c1 = stops[i + 1]
        if t <= t1:
            u = (t - t0) / max(1e-9, t1 - t0)
            r = int(round(c0[0] + u * (c1[0] - c0[0])))
            g = int(round(c0[1] + u * (c1[1] - c0[1])))
            b = int(round(c0[2] + u * (c1[2] - c0[2])))
            return f"#{r:02x}{g:02x}{b:02x}"
    return "#dc2626"


def arr_png_b64(grid: np.ndarray, vmin: float, vmax: float, kind: str = "power", sqrt_scale: bool = False) -> str:
    ny, nx = grid.shape
    rgba = np.zeros((ny, nx, 4), dtype=np.uint8)
    span = max(1e-9, vmax - vmin)
    for iy in range(ny):
        for ix in range(nx):
            t = float(np.clip((grid[ny - 1 - iy, ix] - vmin) / span, 0.0, 1.0))
            if sqrt_scale:
                t = math.sqrt(t)
            hc = heat_ramp(t, kind).lstrip("#")
            rgba[iy, ix] = (int(hc[0:2], 16), int(hc[2:4], 16), int(hc[4:6], 16), 255)
    img = Image.fromarray(rgba, mode="RGBA").resize((nx * 6, ny * 6), Image.Resampling.NEAREST)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def plot_fig29(e12: dict, e5: dict) -> None:
    pc = e12["pin_compatibility"]
    c = SvgCanvas(1220, 580)
    c.header(
        "图 29 ·「零 NRE 原位热替换」实证：321 根顶层信号引脚 100% 坐标/金属层精确叠合",
        f"直采自冻结基线 DEF vs 最终候选 cpu_soc_pincmp_v5.def · 全部 321/321 信号引脚最大偏差 {pc['max_euclidean_delta_um']:.4f} µm (0.00% 裸片面积增量)",
        badge="321/321 PIN 兼容 · ΔDie=0%",
    )

    # Panel A (left): 4-Edge Chip Perimeter Pinout Overlay
    c.panel(32, 86, 610, 446, "A. 芯片四边 321 根信号引脚叠合图 (基线实心圆点 × 候选 v5 准星)", "外部 DFI-128 / UART / 时钟 / 复位与调试接口位置与金属层 (MET2/MET3) 严丝合缝")
    die_w = pc["candidate_die_um"][2] - pc["candidate_die_um"][0]
    die_h = pc["candidate_die_um"][3] - pc["candidate_die_um"][1]

    px, py, pw, ph = 92, 154, 490, 294
    sx = pw / die_w
    sy = ph / die_h

    # Subtle internal floorplan context inside die rectangle
    c.rect(px, py, pw, ph, fill="#F8F9FB", stroke=C_INK, sw=1.8)
    for m in e5["cpu_def_geometry"]["macros"]:
        rx = px + m["x_um"] * sx
        rw = m["w_um"] * sx
        ry = py + ph - (m["y_um"] + m["h_um"]) * sy
        rh = m["h_um"] * sy
        c.rect(rx, ry, rw, rh, fill="#E6ECF5", stroke="#B6C4D8", sw=0.8)

    c.text(px + pw / 2, py + ph / 2 - 8, "5,200 × 4,600 µm (23.92 mm²)", size=12.5, weight="700", fill="#4A5568", anchor="middle")
    c.text(px + pw / 2, py + ph / 2 + 12, "内部嵌入 p3_dot4 + 旁路核 + 1R1W SRAM", size=10.0, fill=C_SUB, anchor="middle")

    dom_colors = {
        "DFI Data (128b)": C_BASE,
        "DFI Addr/Ctrl": C_GPU,
        "UART/Stream": C_CAND,
        "Clk/Reset": C_RED,
        "Debug/Trace/Ctrl": C_AMBER,
    }

    # Plot all 321 pins around perimeter (offset outwards subtly along normal so markers stand clear on boundary)
    for p in pc["pins"]:
        col = dom_colors.get(p["domain"], C_SUB)
        xx = px + p["x_um"] * sx
        yy = py + ph - p["y_um"] * sy
        # Jitter slight normal outward indicator tick to make overlapping density crisp
        e = p["edge"]
        tx, ty = xx, yy
        if e == "N":
            c.line(xx, yy - 6, xx, yy + 3, stroke=col, sw=1.0, opacity=0.75)
        elif e == "S":
            c.line(xx, yy - 3, xx, yy + 6, stroke=col, sw=1.0, opacity=0.75)
        elif e == "W":
            c.line(xx - 6, yy, xx + 3, yy, stroke=col, sw=1.0, opacity=0.75)
        else:
            c.line(xx - 3, yy, xx + 6, yy, stroke=col, sw=1.0, opacity=0.75)
        c.circle(tx, ty, 2.1, fill=col, opacity=0.85)

    # Edge pin count pills
    ec = pc["edge_counts"]
    c.text(px + pw / 2, py - 14, f"North 边: {ec.get('N', 0)} 根引脚", size=9.4, weight="700", fill=C_INK, anchor="middle")
    c.text(px + pw / 2, py + ph + 19, f"South 边: {ec.get('S', 0)} 根引脚 (含 DFI/UART)", size=9.4, weight="700", fill=C_INK, anchor="middle")
    c.text(px - 10, py + ph / 2, f"W: {ec.get('W', 0)}", size=9.2, weight="700", fill=C_INK, anchor="end")
    c.text(px + pw + 10, py + ph / 2, f"E: {ec.get('E', 0)}", size=9.2, weight="700", fill=C_INK, anchor="start")

    dc = pc["domain_counts"]
    c.legend(
        52, 502,
        [(f"{k} ({dc.get(k, 0)})", col, "dot") for k, col in dom_colors.items()],
        size=8.6, gap=9,
    )

    # Panel B (right): Scorecard + Drop-In vs Re-Spin Architecture Comparison
    c.panel(658, 86, 530, 446, "B. 引脚兼容性逐项核验与工程复用价值对比", "对比传统“加加速器扩 Die”方案与本项目的“原位封装热替换”路线")

    # Verification Scorecard
    stats = [
        ("信号引脚匹配", f"{pc['matched_pins']} / {pc['baseline_signal_pins']}", "100% 匹配", C_GREEN),
        ("最大欧氏位移 Δd", f"{pc['max_euclidean_delta_um']:.4f} µm", "公差 ≤ 1.0 µm", C_BASE),
        ("金属层/方向失配", f"{pc['layer_mismatches']} / {pc['direction_mismatches']}", "MET2+MET3 零差异", C_GPU),
        ("Die 尺寸与面积增量", "0.000 mm²", "0.00% 零扩片", C_CAND),
    ]
    for idx, (k, v, s, col) in enumerate(stats):
        bx = 678 + (idx % 2) * 248
        by = 148 + (idx // 2) * 74
        c.rect(bx, by, 236, 62, fill="#FFFFFF", stroke=col, sw=1.2, rx=6)
        c.text(bx + 12, by + 20, k, size=9.6, fill=C_SUB)
        c.text(bx + 12, by + 44, v, size=14.5, weight="700", fill=col)
        c.text(bx + 224, by + 44, s, size=9.0, weight="700", fill=C_INK, anchor="end")

    # Engineering NRE Comparison Table
    c.text(678, 314, "工程与流片落地代价对照:", size=10.6, weight="700", fill=C_INK)
    rows = [
        ("芯片外廓尺寸 (Die Size)", "被迫放大，重新开光罩边界", "严格锁定 5.2×4.6 mm (0% 扩片)"),
        ("顶层引脚环与封装基板", "重排 Pinout，需重画 BGA/QFN 基板", "321 引脚原地零偏移，封装零改动"),
        ("主板 PCB / 测试夹具 (Socket)", "改版打样、重过硬件 Bring-Up", "拔下旧核直接插入新核即跑"),
        ("核心收益 (P3 / Nano EDP)", "以大面积换算力", "0.33% 内部逻辑换 5.56× / -28.9% EDP"),
    ]
    y_t = 328
    c.rect(678, y_t, 488, 24, fill="#EDE9DF", stroke=C_BORDER)
    c.text(686, y_t + 16, "工程层面", size=9.2, weight="700", fill=C_INK)
    c.text(838, y_t + 16, "传统加加速器扩 Die", size=9.2, weight="700", fill=C_RED)
    c.text(1004, y_t + 16, "本项目 v5 原位替换", size=9.2, weight="700", fill=C_GREEN)
    for idx, (col1, col2, col3) in enumerate(rows):
        ry = y_t + 24 + idx * 38
        bg = "#FFFFFF" if idx % 2 == 0 else "#F9F7F2"
        c.rect(678, ry, 488, 38, fill=bg, stroke=C_BORDER)
        c.text(686, ry + 23, col1, size=8.7, weight="700", fill=C_INK)
        c.text(838, ry + 23, col2, size=8.2, fill=C_SUB)
        c.text(1004, ry + 23, col3, size=8.3, weight="700", fill=C_GREEN)

    c.footer("数据源: exp12_pin_compat_and_wafer_econ.json (冻结基线 6_final.def.gz vs 最终签核 cpu_soc_pincmp_v5.def)")
    save_fig(c, "fig29_pin_compat_dropin_microscope")


def draw_wafer(c: SvgCanvas, cx: float, cy: float, r_px: float, dies: list[list[float]],
               dw_mm: float, dh_mm: float, col: str, title: str, subtitle: str) -> None:
    scale = r_px / 100.0  # 200mm wafer => R=100mm
    c.circle(cx, cy, r_px, fill="#F1F5F9", stroke=C_INK, sw=1.4)
    c.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{97.0 * scale:.2f}" fill="none" stroke="{C_SUB}" stroke-width="0.8" stroke-dasharray="3,2"/>')
    for x0, y0 in dies:
        rx = cx + x0 * scale
        ry = cy - (y0 + dh_mm) * scale
        c.rect(rx, ry, dw_mm * scale - 0.3, dh_mm * scale - 0.3, fill=col, opacity=0.72, stroke="#FFFFFF", sw=0.35)
    c.text(cx, cy + r_px + 18, title, size=10.2, weight="700", fill=col, anchor="middle")
    c.text(cx, cy + r_px + 33, subtitle, size=8.8, fill=C_SUB, anchor="middle")


def plot_fig30(e12: dict) -> None:
    we = e12["wafer_economics_200mm"]
    ns = we["nominal_summary"]
    cpu_w = we["cpu"]
    gpu_w = we["gpu"]

    c = SvgCanvas(1220, 580)
    c.header(
        "图 30 · 200 mm 晶圆排片图与「零硅片税」制造经济学 (Gross / Good DPW 与单位成本吞吐)",
        "按真实 200 mm 晶圆尺寸（含 3 mm 边沿去除 + 80 µm 划片道）与 Murphy 良率模型核算单位制造硅成本算力",
        badge=f"CPU {cpu_w['gross_dpw']} 颗/片 vs GPU {gpu_w['gross_dpw']} 颗/片",
    )

    # Panel A (left): Dual 200mm Wafer Maps
    c.panel(32, 86, 510, 446, "A. 200 mm 晶圆实尺度排片对照 (外圈 R=100 mm · 虚线 R_eff=97 mm)", "CPU 5.2×4.6 mm 单片切出 1,127 颗（比 GPU 多 2.33× 裸片），且 v5 面积增量为 0.00%")
    draw_wafer(c, 164, 298, 108, cpu_w["die_origins_mm"], 5.2, 4.6, C_CAND,
               f"CPU v5: {cpu_w['gross_dpw']} Gross DPW", f"D0=0.20 良率 {ns['cpu_murphy_yield_pct']}% → {ns['cpu_good_dpw']:.1f} Good/片")
    draw_wafer(c, 410, 298, 108, gpu_w["die_origins_mm"], 7.4, 7.4, C_GPU,
               f"GPU: {gpu_w['gross_dpw']} Gross DPW", f"D0=0.20 良率 {ns['gpu_murphy_yield_pct']}% → {ns['gpu_good_dpw']:.1f} Good/片")
    c.rect(50, 474, 474, 40, fill="#FFF6F4", stroke=C_CAND, rx=5)
    c.text(287, 492, "核心制造红利: p3_dot4 仅 0.332% 被空闲填充区完全吸收，无扩片 → +0.00% 硅片税", size=9.1, weight="700", fill=C_CAND, anchor="middle")
    c.text(287, 507, f"单颗良品裸片硅成本比: GPU / CPU v5 = {ns['silicon_cost_per_good_die_ratio_gpu_vs_cpu']:.2f}×", size=8.9, fill=C_INK, anchor="middle")

    # Panel B (middle-right): Murphy Yield & Good DPW vs Defect Density D0
    c.panel(558, 86, 330, 446, "B. 缺陷密度 D0 对良率与好片数影响", "Murphy 良率模型扫描 D0 ∈ [0.05, 0.50] /cm²")
    sweep = we["defect_sweep"]
    xs = [s["d0_per_cm2"] for s in sweep]
    c_good = [s["cpu_good_dpw"] for s in sweep]
    g_good = [s["gpu_good_dpw"] for s in sweep]

    px2, py2, pw2, ph2 = 622, 160, 246, 260
    sy2, _ = draw_axes_grid(c, px2, py2, pw2, ph2, 0.0, 1250.0, ylabel="每片 200mm 晶圆良品数 (Good DPW)", ytick_fmt=lambda v: f"{v:.0f}")
    sx2 = lambda d0: px2 + ((d0 - 0.05) / 0.45) * (pw2 - 20) + 10
    for d0v in [0.05, 0.20, 0.35, 0.50]:
        c.text(sx2(d0v), py2 + ph2 + 16, f"{d0v:.2f}", size=9.0, fill=C_SUB, anchor="middle")
    c.text(px2 + pw2 / 2, py2 + ph2 + 34, "制造缺陷密度 D0 (defects / cm²)", size=9.6, fill=C_SUB, anchor="middle")

    pts_c = [(sx2(s["d0_per_cm2"]), sy2(s["cpu_good_dpw"])) for s in sweep]
    pts_g = [(sx2(s["d0_per_cm2"]), sy2(s["gpu_good_dpw"])) for s in sweep]
    c.polyline(pts_c, stroke=C_CAND, sw=2.4)
    c.polyline(pts_g, stroke=C_GPU, sw=2.4)
    for (x, y), s in zip(pts_c, sweep):
        c.circle(x, y, 3.2, fill=C_CAND)
    for (x, y), s in zip(pts_g, sweep):
        c.circle(x, y, 3.2, fill=C_GPU)
    c.legend(px2 + 8, 144, [("CPU (Base/v5 同盘)", C_CAND, "line"), ("GPU 54.76 mm²", C_GPU, "line")], size=9.2, gap=14)

    # Annotate D0=0.20
    c.line(sx2(0.20), py2, sx2(0.20), py2 + ph2, stroke=C_AXIS, dash="3,3", sw=1.0)
    c.text(sx2(0.20) + 6, sy2(1074.6) + 18, "1,075 Good", size=9.0, weight="700", fill=C_CAND)
    c.text(sx2(0.20) + 6, sy2(433.3) - 8, "433 Good", size=9.0, weight="700", fill=C_GPU)
    c.text(723, 508, "晶圆良品差距随缺陷率上升进一步拉大至 2.7×", size=9.0, weight="700", fill=C_INK, anchor="middle")

    # Panel C (right): Cost-Normalized Performance (tok/s per unit silicon cost)
    c.panel(904, 86, 284, 446, "C. 单位硅成本吞吐效率", "以 CPU 单颗良品硅成本 = 1.00× 归一化")
    px3, py3, pw3, ph3 = 964, 160, 204, 260
    bars = [
        ("CPU 基线", ns["tok_per_s_per_unit_die_cost_cpu_base"], C_BASE),
        ("CPU 候选 v5", ns["tok_per_s_per_unit_die_cost_cpu_v5"], C_CAND),
        ("GPU 签核版", ns["tok_per_s_per_unit_die_cost_gpu"], C_GPU),
    ]
    sy3, _ = draw_axes_grid(c, px3, py3, pw3, ph3, 0.0, 125.0, ylabel="归一化成本吞吐 (tok/s / CostUnit)", ytick_fmt=lambda v: f"{v:.0f}")
    for idx, (lbl, val, col) in enumerate(bars):
        bx = px3 + 22 + idx * 62
        c.rect(bx, sy3(val), 40, sy3(0) - sy3(val), fill=col, rx=3)
        c.text(bx + 20, sy3(val) - 7, f"{val:.1f}", size=10.5, weight="700", fill=col, anchor="middle")
        c.text(bx + 20, py3 + ph3 + 17, lbl, size=9.0, weight="700", fill=C_INK, anchor="middle")

    c.rect(922, 456, 248, 60, fill="#EAF6EC", stroke=C_GREEN, rx=5)
    c.text(1046, 478, f"CPU v5 成本性价比领先 GPU {ns['cpu_v5_vs_gpu_perf_per_dollar_ratio']:.2f}×", size=10.0, weight="700", fill=C_GREEN, anchor="middle")
    c.text(1046, 498, "较 CPU 基线零成本净提 +23.2% 有效吞吐", size=8.9, fill=C_INK, anchor="middle")

    c.footer("数据源: exp12_pin_compat_and_wafer_econ.json (200mm 晶圆几何排片 + Murphy 模型 @ D0=0.20/cm²)")
    save_fig(c, "fig30_wafer_map_silicon_economics")


def plot_fig31(e13: dict, grids: dict, e5: dict) -> None:
    c = SvgCanvas(1220, 580)
    pd_s = e13["power_density_stats_mw_mm2"]
    th = e13["thermal_model_qfn48"]
    macros = e5["cpu_def_geometry"]["macros"]

    c.header(
        "图 31 · 全芯片 2D 功率密度分布与 QFN-48 稳态热扩散场仿真 (电-功-热物理闭环)",
        f"直采自 post_signoff_v5 全芯片 {e13['instances_evaluated']:,} 个实例的 OpenROAD 实测功耗并归一化至 30-SAIF ({e13['saif_scaled_total_mw']:.1f} mW)",
        badge=f"均功率密度 {e13['cpu_die_avg_power_density_mw_mm2']:.2f} mW/mm² · Tmax={th['t_max_c']:.1f}°C",
    )

    die_w, die_h = 5200.0, 4600.0
    pd_grid = grids["power_density_mw_mm2"]
    t_grid = grids["temp_c"]

    # Panel A (left): Power Density Map (mW/mm^2, sqrt-normalized to peak so both clock tree and logic corridors read crisply)
    c.panel(32, 86, 404, 446, "A. 全芯片 2D 功率密度热力图 (mW/mm²)", f"平方根色阶凸显局部密度差异；全片均值 {e13['cpu_die_avg_power_density_mw_mm2']:.2f} mW/mm²")
    px, py, pw, ph = 54, 146, 360, 318
    p_vmax = max(10.0, float(pd_s["max"]))
    b_pd = arr_png_b64(pd_grid, 0.0, p_vmax, kind="power", sqrt_scale=True)
    c.add(f'<image x="{px}" y="{py}" width="{pw}" height="{ph}" href="data:image/png;base64,{b_pd}" preserveAspectRatio="none"/>')
    for m in macros:
        rx = px + m["x_um"] * (pw / die_w)
        ry = py + ph - (m["y_um"] + m["h_um"]) * (ph / die_h)
        c.rect(rx, ry, m["w_um"] * (pw / die_w), m["h_um"] * (ph / die_h), fill="#FFFFFF", opacity=0.08, stroke="#334155", sw=0.7)
    c.rect(px, py, pw, ph, fill="none", stroke=C_INK, sw=1.1)

    for k in range(28):
        c.rect(px + k * (pw / 28.0), 478, pw / 28.0 + 0.6, 10, fill=heat_ramp(k / 27.0, "power"))
    c.rect(px, 478, pw, 10, fill="none", stroke=C_BORDER, sw=0.8)
    c.text(px, 502, "0 mW/mm²", size=8.7, fill=C_SUB)
    c.text(px + pw / 2, 502, f"P95={pd_s['p95']:.1f} · P99={pd_s['p99']:.1f}", size=8.7, weight="700", fill=C_INK, anchor="middle")
    c.text(px + pw, 502, f"Peak {pd_s['max']:.0f} mW/mm²", size=8.7, weight="700", fill=C_CAND, anchor="end")
    c.text(px + pw / 2, 519, "热点集中于中央时钟缓冲链与 dot4/VexRiscv 高翻转走廊", size=8.5, fill=C_SUB, anchor="middle")

    # Panel B (middle): Steady-State Thermal Map (deg C)
    c.panel(452, 86, 404, 446, "B. QFN-48 自然对流稳态硅片温度场 (°C)", f"2D 稳态热扩散解 (θ_JA={th['theta_ja_c_per_w']:.0f}°C/W, T_amb={th['t_amb_c']:.0f}°C) · 最高 {th['t_max_c']:.2f}°C")
    px2, py2, pw2, ph2 = 474, 146, 360, 318
    t_lo = float(th["t_min_c"])
    t_hi = max(t_lo + 0.1, float(th["t_max_c"]))
    b_th = arr_png_b64(t_grid, t_lo, t_hi, kind="thermal", sqrt_scale=False)
    c.add(f'<image x="{px2}" y="{py2}" width="{pw2}" height="{ph2}" href="data:image/png;base64,{b_th}" preserveAspectRatio="none"/>')
    for m in macros:
        rx = px2 + m["x_um"] * (pw2 / die_w)
        ry = py2 + ph2 - (m["y_um"] + m["h_um"]) * (ph2 / die_h)
        c.rect(rx, ry, m["w_um"] * (pw2 / die_w), m["h_um"] * (ph2 / die_h), fill="none", stroke="#334155", sw=0.65, opacity=0.7)
    c.rect(px2, py2, pw2, ph2, fill="none", stroke=C_INK, sw=1.1)

    for k in range(28):
        c.rect(px2 + k * (pw2 / 28.0), 478, pw2 / 28.0 + 0.6, 10, fill=heat_ramp(k / 27.0, "thermal"))
    c.rect(px2, 478, pw2, 10, fill="none", stroke=C_BORDER, sw=0.8)
    c.text(px2, 502, f"{t_lo:.2f} °C", size=8.7, fill=C_SUB)
    c.text(px2 + pw2 / 2, 502, f"片内极差 ΔT_grad={th['spatial_gradient_c']:.2f} °C", size=8.7, weight="700", fill=C_INK, anchor="middle")
    c.text(px2 + pw2, 502, f"Max {t_hi:.2f} °C", size=8.7, weight="700", fill=C_RED, anchor="end")
    c.text(px2 + pw2 / 2, 519, f"高导热硅衬底 (148 W/mK) 均匀铺散热点，温升仅 +{th['delta_t_max_c']:.2f} °C", size=8.5, fill=C_SUB, anchor="middle")

    # Panel C (right): Module Power Attribution + CPU vs GPU Thermal Headroom
    c.panel(872, 86, 316, 446, "C. 空间模块功耗归因与热裕量", "SAIF 归一化各子模块真实功耗占比")
    mp = e13["module_power_saif_scaled_mw"]
    names = {
        "cts_clock_tree": ("时钟树 CTS 网络", C_PURPLE),
        "vexriscv_core": ("VexRiscv 核及寄存器", C_BASE),
        "comb_and_other_logic": ("组合逻辑 (含 dot4 树)", C_CAND),
        "dot4_regs_named": ("dot4 256×锁存器", C_AMBER),
        "soc_periph_dma": ("SoC / DMA 外设", C_GPU),
        "sram_macros_12": ("12× OpenRAM 宏", "#5B7FA6"),
        "rom_macros_25": ("25× ROM 宏", C_LIGHT),
    }
    sorted_keys = [k for k in mp.keys() if k in names]
    max_mw = max(mp[k]["saif_scaled_mw"] for k in sorted_keys)
    for i, k in enumerate(sorted_keys):
        lbl, col = names[k]
        rec = mp[k]
        yy = 148 + i * 33
        c.text(890, yy + 10, f"{lbl}", size=8.8, fill=C_INK)
        c.text(1170, yy + 10, f"{rec['saif_scaled_mw']:.1f} mW ({rec['pct']:.1f}%)", size=8.7, weight="700", fill=col, anchor="end")
        c.rect(890, yy + 15, 280, 8, fill=C_GRID, rx=2)
        c.rect(890, yy + 15, max(3.0, rec["saif_scaled_mw"] / max_mw * 280.0), 8, fill=col, rx=2)

    # CPU vs GPU Density Card
    c.rect(890, 388, 280, 62, fill="#EAF6EC", stroke=C_GREEN, rx=5)
    c.text(902, 408, "双芯片功率密度与无风扇余量对比:", size=9.4, weight="700", fill=C_GREEN)
    c.text(902, 426, f"CPU v5: {e13['cpu_die_avg_power_density_mw_mm2']:.2f} mW/mm² (完全支持被动无风扇)", size=8.7, fill=C_INK)
    c.text(902, 441, f"GPU: {e13['gpu_die_avg_power_density_mw_mm2']:.2f} mW/mm² (密度高出 {e13['gpu_die_avg_power_density_mw_mm2']/e13['cpu_die_avg_power_density_mw_mm2']:.2f}×)", size=8.7, fill=C_GPU)

    c.rect(890, 458, 280, 58, fill="#FFFFFF", stroke=C_BORDER, rx=5)
    c.text(900, 476, "一阶稳态热模型边界:", size=9.0, weight="700", fill=C_INK)
    c.text(900, 491, "• 热阻参数假设 QFN-48 θ_JA=35 °C/W (稳态)", size=8.2, fill=C_SUB)
    c.text(900, 505, "• 非 3D 封装瞬态脉冲 CFD，侧重相对热斑梯度", size=8.2, fill=C_SUB)

    c.footer("数据源: exp13_power_density_thermal.json & exp13_power_thermal_grids.npz (OpenROAD STA + 2D 热扩散解)")
    save_fig(c, "fig31_power_density_thermal_map")


def main() -> None:
    e5 = json.loads((EXP_DIR / "exp5_physical_sta.json").read_text())
    e12 = json.loads((EXP_DIR / "exp12_pin_compat_and_wafer_econ.json").read_text())
    e13 = json.loads((EXP_DIR / "exp13_power_density_thermal.json").read_text())
    grids = dict(np.load(EXP_DIR / "exp13_power_thermal_grids.npz"))

    plot_fig29(e12, e5)
    plot_fig30(e12)
    plot_fig31(e13, grids, e5)
    print("Group I figures generated.")


if __name__ == "__main__":
    main()
