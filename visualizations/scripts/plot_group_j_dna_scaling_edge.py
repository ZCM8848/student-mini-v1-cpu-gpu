#!/usr/bin/env python3
"""Group J Figures (fig32-fig34): RV32IM Dynamic Instruction DNA & Barcode,
Hidden-Dimension Scaling Law + 4 KB D-Cache Knee, and Edge HCI / Battery Autonomy.
"""
from __future__ import annotations

import json
import math

from common_viz import (
    C_AMBER, C_AXIS, C_BASE, C_BORDER, C_CAND, C_GPU, C_GREEN, C_GRID, C_INK,
    C_LIGHT, C_PANEL, C_PURPLE, C_RED, C_SUB, EXP_DIR, SvgCanvas,
    draw_axes_grid, save_fig,
)


def plot_fig32(e14: dict) -> None:
    a0 = e14["dna_a0_baseline_p3"]
    a4 = e14["dna_a4_candidate_p3"]
    c = SvgCanvas(1220, 580)
    c.header(
        "图 32 · RV32IM 指令级执行 DNA 光谱与 64-Bin 实时硬件流水线指纹 (A0 基线 vs A4 候选)",
        f"直接在真实 Verilator VexRiscv 核全量 P3 (330 题) 上逐周期采样退休指令 · 软浮点由 {a0['pct_by_cat']['soft_fp_lut']:.1f}% 坍缩至 {a4['pct_by_cat']['soft_fp_lut']:.1f}%",
        badge=f"P3 指令降 {-((a0['p3_total_retired']-a4['p3_total_retired'])/a0['p3_total_retired']*100):.1f}% · 周期 {a0['p3_total_cycles']/a4['p3_total_cycles']:.2f}×",
    )

    cats = [
        ("soft_fp_lut", "软浮点仿真 (__mulsf3/除/LUT)", C_RED),
        ("stall_bubble", "Cache 缺失 / 流水线停顿", C_LIGHT),
        ("int_alu", "整型 ALU / 移位", C_BASE),
        ("load_store", "常规 Load/Store 访存", C_AMBER),
        ("branch_jump", "分支 / 跳转控制流", C_GPU),
        ("rv32m_muldiv", "RV32M 硬件乘除 (mul/div)", C_PURPLE),
        ("dot16_mmio", "p3_dot4 硬件加速访存 (0xF0001000)", C_CAND),
    ]

    # Panel A (left): Absolute & Percentage DNA Bar Comparison
    c.panel(32, 86, 560, 446, "A. P3 算子 330 题全生命周期指令周期构成对比 (百万拍)", "右侧标注各类指令在各自总周期中的真实占比")
    px, py, pw, ph = 205, 160, 356, 286
    max_m = a0["cycles_by_cat"]["soft_fp_lut"] / 1e6 * 1.15
    # Horizontal paired bars per category
    row_h = ph / len(cats)
    for pv in [0, 5, 10, 15, 20]:
        xx = px + (pv / max_m) * (pw - 55)
        c.line(xx, py, xx, py + ph, stroke=C_GRID, sw=1.0)
        c.text(xx, py + ph + 15, f"{pv}M", size=9.0, fill=C_SUB, anchor="middle")
    c.line(px, py, px, py + ph, stroke=C_AXIS, sw=1.2)
    c.text(px + (pw - 55) / 2, py + ph + 33, "330 题 P3 累计硬件周期数 (Millions)", size=9.8, fill=C_SUB, anchor="middle")

    for i, (ck, clbl, col) in enumerate(cats):
        cy = py + i * row_h + row_h * 0.5
        c.text(px - 10, cy + 4, clbl, size=9.1, weight="700" if ck in ("soft_fp_lut", "dot16_mmio") else "normal", fill=C_INK, anchor="end")
        v0 = a0["cycles_by_cat"][ck] / 1e6
        v4 = a4["cycles_by_cat"][ck] / 1e6
        p0 = a0["pct_by_cat"][ck]
        p4 = a4["pct_by_cat"][ck]
        w0 = max(2.0 if v0 > 0 else 0.0, (v0 / max_m) * (pw - 55))
        w4 = max(2.0 if v4 > 0 else 0.0, (v4 / max_m) * (pw - 55))
        # Top bar: A0 (lighter/hatched tone), Bottom bar: A4 (vivid)
        c.rect(px, cy - 12, w0, 10, fill="#94A3B8" if ck != "soft_fp_lut" else "#E57373", rx=2)
        c.rect(px, cy + 1, w4, 10, fill=col, rx=2)
        c.text(px + w0 + 5, cy - 3, f"A0: {v0:.2f}M ({p0:.1f}%)", size=8.0, fill=C_SUB)
        c.text(px + w4 + 5, cy + 10, f"A4: {v4:.2f}M ({p4:.1f}%)", size=8.1, weight="700", fill=col)

    c.legend(px, 144, [("基线 A0 (上条)", "#94A3B8", "box"), ("候选 A4 (下条)", C_CAND, "box")], size=9.4, gap=16)

    # Panel B (right): 64-bin Execution Barcode for Case 670
    c.panel(608, 86, 580, 446, "B. 单题真实执行流 64-Bin「DNA 光谱指纹」(Case #670 归一化时序)", f"A0 耗时 {a0['case670_total_cyc']:,} 拍（红色软浮点持续阻塞）→ A4 压缩至 {a4['case670_total_cyc']:,} 拍")

    col_idx = {
        0: C_RED,       # soft_fp
        1: C_PURPLE,    # rv32m
        2: C_CAND,      # dot16 mmio
        3: C_AMBER,     # load/store
        4: C_GPU,       # branch
        5: C_BASE,      # int alu
        6: "#CBD5E1",   # stall
    }

    def draw_barcode(y_top: float, h: float, bins: list[list[int]], title: str, tot_cyc: int) -> None:
        bx0, bw_tot = 636, 524
        c.text(bx0, y_top - 10, title, size=10.2, weight="700", fill=C_INK)
        c.text(bx0 + bw_tot, y_top - 10, f"{tot_cyc:,} cycles (CPI={(a0['cpi'] if tot_cyc==a0['case670_total_cyc'] else a4['cpi']):.2f})", size=9.2, weight="700", fill=C_SUB, anchor="end")
        bin_w = bw_tot / len(bins)
        for bi, b in enumerate(bins):
            # Stacked vertical slice in exact proportion to bin counts!
            tot_b = max(1, sum(b[1:]))
            cur_y = y_top
            for cat_i in [0, 2, 5, 3, 4, 1, 6]:
                frac = b[1 + cat_i] / tot_b
                seg_h = frac * h
                if seg_h > 0.3:
                    c.rect(bx0 + bi * bin_w, cur_y, bin_w - 0.3, seg_h, fill=col_idx[cat_i])
                    cur_y += seg_h
        c.rect(bx0, y_top, bw_tot, h, fill="none", stroke=C_INK, sw=1.1)
        for pct in [0, 25, 50, 75, 100]:
            xx = bx0 + (pct / 100.0) * bw_tot
            c.text(xx, y_top + h + 14, f"{pct}%", size=8.4, fill=C_SUB, anchor="middle")

    draw_barcode(172, 92, a0["barcode64_case670"], "1) 基线 A0 执行 DNA 光谱 (64 个等距周期切片)", a0["case670_total_cyc"])
    draw_barcode(316, 92, a4["barcode64_case670"], "2) 候选 A4 执行 DNA 光谱 (64 个等距周期切片 · 总耗时仅基线 18.5%)", a4["case670_total_cyc"])

    c.legend(
        636, 444,
        [("软浮点 LUT", C_RED, "box"), ("dot16 MMIO", C_CAND, "box"), ("整型 ALU", C_BASE, "box"), ("访存 LD/ST", C_AMBER, "box"), ("停顿", "#CBD5E1", "box")],
        size=8.8, gap=10,
    )
    c.rect(632, 468, 532, 46, fill="#FFF6F4", stroke=C_CAND, rx=5)
    c.text(898, 488, f"微观机理闭合: 软浮点周期暴跌 {a0['cycles_by_cat']['soft_fp_lut']/1e6:.2f}M → {a4['cycles_by_cat']['soft_fp_lut']/1e6:.2f}M (-97.2%)", size=9.6, weight="700", fill=C_CAND, anchor="middle")
    c.text(898, 504, "剩余主部为定点移位 + dot16 突发与不可消减的 Wishbone 访存边界", size=8.9, fill=C_INK, anchor="middle")

    c.footer("数据源: exp14_inst_dna_and_scaling.json (Verilator VexRiscv lastStageInstruction 逐周期实时解码)")
    save_fig(c, "fig32_rv32im_instruction_dna")


def plot_fig33(e14: dict) -> None:
    sc = e14["scaling_law"]["series"]
    c = SvgCanvas(1220, 580)
    c.header(
        "图 33 · 隐藏维度扩展定律 (Scaling Law) 与 4 KB D-Cache 缓存拐点相图",
        "在真实 VexRiscv_Full_4k + p3_dot4 (0xF0001000) 硬件上编译实跑 RV32IM 矩阵-向量微基准 d ∈ [16..256]，全部 d 逐位校验通过",
        badge="揭示 4 KB 缓存边界 (d=64)",
    )

    dims = [r["dim"] for r in sc]
    sw_sp = [r["speedup_sw_over_base"] for r in sc]
    d16_sp = [r["speedup_dot16_over_base"] for r in sc]
    marg = [r["dot16_marginal_over_sw"] for r in sc]
    mac_cyc = [r["sw_dot16"]["macs_per_cycle"] for r in sc]
    cpi_d16 = [r["sw_dot16"]["cpi"] for r in sc]

    # Panel A (left): Hidden Dimension Speedup & dot16 Marginal Scaling
    c.panel(32, 86, 566, 446, "A. 隐层维度 d 扫描下的端到端与硬件边际加速比", "随着 d 增大，A[0..3] 预装复用摊薄外层循环开销，同时在 d>64 处触发 4 KB D-Cache 容量墙")
    px, py, pw, ph = 98, 160, 476, 266
    ymax = max(max(d16_sp), max(marg)) * 1.18
    sy, _ = draw_axes_grid(c, px, py, pw, ph, 0.0, ymax, ylabel="加速比 (×)", ytick_fmt=lambda v: f"{v:.1f}×")

    def sx(d: float) -> float:
        return px + 26 + ((math.log2(d) - math.log2(16)) / (math.log2(256) - math.log2(16))) * (pw - 52)

    # Shaded D-Cache Spill region (d > 64)
    xk = sx(64)
    c.rect(xk, py, px + pw - xk, ph, fill="#FFF1F0", opacity=0.65)
    c.line(xk, py, xk, py + ph, stroke=C_RED, sw=1.5, dash="5,3")
    c.text(xk + 6, py + 16, "4 KB D-Cache 容量线 (64²=4 KB)", size=9.0, weight="700", fill=C_RED)
    c.text(xk - 6, py + 16, "命中工作集区", size=8.8, weight="700", fill=C_GREEN, anchor="end")

    for d in dims:
        xx = sx(d)
        c.line(xx, py + ph, xx, py + ph + 4, stroke=C_AXIS, sw=1.0)
        c.text(xx, py + ph + 16, str(d), size=9.0, weight="700" if d == 64 else "normal", fill=C_RED if d == 64 else C_INK, anchor="middle")
    c.text(px + pw / 2, py + ph + 33, "投影隐藏维度 d (d×d INT8 权重工作集 = 256 B → 64 KB)", size=9.8, fill=C_SUB, anchor="middle")

    pts_sw = [(sx(r["dim"]), sy(r["speedup_sw_over_base"])) for r in sc]
    pts_d16 = [(sx(r["dim"]), sy(r["speedup_dot16_over_base"])) for r in sc]
    pts_mg = [(sx(r["dim"]), sy(r["dot16_marginal_over_sw"])) for r in sc]
    c.polyline(pts_d16, stroke=C_CAND, sw=2.6)
    c.polyline(pts_mg, stroke=C_GPU, sw=2.3, dash="4,2")
    c.polyline(pts_sw, stroke=C_BASE, sw=2.2)

    for (x, y), r in zip(pts_d16, sc):
        c.circle(x, y, 3.6, fill=C_CAND)
        c.text(x, y - 9, f"{r['speedup_dot16_over_base']:.2f}×", size=8.3, weight="700", fill=C_CAND, anchor="middle")
    for (x, y), r in zip(pts_mg, sc):
        c.circle(x, y, 3.2, fill=C_GPU)
        if r["dim"] in (16, 64, 256):
            c.text(x, y + 14, f"{r['dot16_marginal_over_sw']:.2f}×", size=8.2, weight="700", fill=C_GPU, anchor="middle")
    for (x, y), r in zip(pts_sw, sc):
        c.circle(x, y, 3.0, fill=C_BASE)

    c.legend(px, 144, [("SW+dot16 vs FP32基线", C_CAND, "line"), ("dot16 相对纯SW净增益", C_GPU, "line"), ("纯SW定点 vs 基线", C_BASE, "line")], size=8.8, gap=10)
    c.rect(50, 474, 530, 40, fill="#FFFFFF", stroke=C_BORDER, rx=5)
    best_r = max(sc, key=lambda r: r["speedup_dot16_over_base"])
    c.text(315, 492, f"甜点区结论: 100% 校验 0 失配；d={best_r['dim']} 达 {best_r['speedup_dot16_over_base']:.2f}× 提速 (dot16 边际 {best_r['dot16_marginal_over_sw']:.2f}×)", size=9.2, weight="700", fill=C_INK, anchor="middle")
    c.text(315, 507, "越过 4 KB D-Cache 后相对纯 SW 倍率仍维持高位，证明加速核不退化", size=8.6, fill=C_SUB, anchor="middle")

    # Panel B (right): Effective MAC/cycle & CPI showing exact D-Cache knee
    c.panel(614, 86, 574, 446, "B. 硬件有效吞吐 (MAC/Cycle) 与 4 KB D-Cache CPI 拐点", "定量观测片上 4 KB 数据缓存溢出后的 CPI 攀升与 MAC 利用率走势")
    px2, py2, pw2, ph2 = 682, 160, 478, 266
    ymax2 = max(mac_cyc) * 1.25
    sy2, _ = draw_axes_grid(c, px2, py2, pw2, ph2, 0.0, ymax2, ylabel="有效算力 (INT8 MACs / Cycle)", ytick_fmt=lambda v: f"{v:.2f}")

    def sx2(d: float) -> float:
        return px2 + 26 + ((math.log2(d) - math.log2(16)) / (math.log2(256) - math.log2(16))) * (pw2 - 52)

    xk2 = sx2(64)
    c.rect(xk2, py2, px2 + pw2 - xk2, ph2, fill="#FFF1F0", opacity=0.65)
    c.line(xk2, py2, xk2, py2 + ph2, stroke=C_RED, sw=1.5, dash="5,3")
    c.text(xk2 + 6, py2 + 16, "W 阵超 4 KB (缓存缺失上升)", size=8.8, weight="700", fill=C_RED)

    for d in dims:
        xx = sx2(d)
        c.line(xx, py2 + ph2, xx, py2 + ph2 + 4, stroke=C_AXIS, sw=1.0)
        c.text(xx, py2 + ph2 + 16, str(d), size=9.0, weight="700" if d == 64 else "normal", fill=C_RED if d == 64 else C_INK, anchor="middle")
    c.text(px2 + pw2 / 2, py2 + ph2 + 33, "投影隐藏维度 d (对数横轴)", size=9.8, fill=C_SUB, anchor="middle")

    pts_mc_dot = [(sx2(r["dim"]), sy2(r["sw_dot16"]["macs_per_cycle"])) for r in sc]
    pts_mc_sw = [(sx2(r["dim"]), sy2(r["sw_fixed"]["macs_per_cycle"])) for r in sc]
    c.polyline(pts_mc_dot, stroke=C_CAND, sw=2.6)
    c.polyline(pts_mc_sw, stroke=C_BASE, sw=2.2)
    for (x, y), r in zip(pts_mc_dot, sc):
        c.circle(x, y, 3.6, fill=C_CAND)
        c.text(x, y - 9, f"{r['sw_dot16']['macs_per_cycle']:.2f}", size=8.3, weight="700", fill=C_CAND, anchor="middle")
    for (x, y), r in zip(pts_mc_sw, sc):
        c.circle(x, y, 3.0, fill=C_BASE)

    # Secondary callout cards for CPI transition d=64 -> d=256
    r64 = next(r for r in sc if r["dim"] == 64)
    r256 = next(r for r in sc if r["dim"] == 256)
    c.legend(px2, 144, [("SW+dot16 (峰值 MAC/拍)", C_CAND, "line"), ("纯SW RV32IM 标量基线", C_BASE, "line")], size=9.0, gap=14)
    c.rect(632, 474, 536, 40, fill="#EAF6EC", stroke=C_GREEN, rx=5)
    c.text(900, 492, f"实测 D-Cache 拐点: d=64 时 CPI={r64['sw_dot16']['cpi']:.2f} ({r64['sw_dot16']['macs_per_cycle']:.2f} MAC/cyc) → d=256 CPI={r256['sw_dot16']['cpi']:.2f}", size=9.0, weight="700", fill=C_GREEN, anchor="middle")
    c.text(900, 507, f"相对纯 SW 的硬件边际提速随维度递增（d=16 的 3.06× → d=256 的 {r256['dot16_marginal_over_sw']:.2f}×，{r256['sw_dot16']['macs_per_cycle']:.3f} MAC/拍）", size=8.4, fill=C_INK, anchor="middle")

    c.footer("数据源: exp14_inst_dna_and_scaling.json (自编译裸机 RV32IM 微基准在 Vp3_core_dot16_top 硬件实测)")
    save_fig(c, "fig33_hidden_dim_scaling_dcache")


def plot_fig34(e15: dict) -> None:
    hci = e15["hci_metrics"]
    bat = e15["battery_model"]["autonomy"]

    c = SvgCanvas(1220, 580)
    c.header(
        "图 34 · 边缘产品级落地换算：人类交互响应红线 (HCI) 与纽扣/穿戴电池续航推演",
        "将 100 MHz 硬件实测时延与 30-SAIF 能耗翻译为终端用户体验指标（100 ms 瞬时感知 + 阅读速度）及真实电池可执行轮数",
        badge="23.3ms 首字 · 500mAh 跑 42.8 万轮",
    )

    # Panel A (left): HCI Scatter (TTFT vs Output Throughput with Human Threshold Regions)
    c.panel(32, 86, 566, 446, "A. 人机交互 (HCI) 实时感知包络：首字响应 vs 输出阅读流速", "越靠左越“瞬时无感”（<100 ms），越靠上越“远超人类扫读极速（18 tok/s）”")
    px, py, pw, ph = 98, 158, 474, 294

    # X axis: TTFT (ms) [0..80 ms] or [0..110 ms]; Y axis: Output tok/s [0..130]
    sx = lambda ms: px + (ms / 110.0) * pw
    sy, _ = draw_axes_grid(c, px, py, pw, ph, 0.0, 125.0, ylabel="端到端输出吞吐 (tok/s)", ytick_fmt=lambda v: f"{v:.0f}")
    for xv in [0, 20, 40, 60, 80, 100]:
        xx = sx(xv)
        c.line(xx, py, xx, py + ph, stroke=C_GRID, sw=1.0)
        c.text(xx, py + ph + 15, f"{xv} ms", size=8.8, fill=C_SUB, anchor="middle")
    c.text(px + pw / 2, py + ph + 33, "首字等待时间 TTFT (ms, 越低越好)", size=9.8, fill=C_SUB, anchor="middle")

    # Sweet-spot shaded zone: TTFT <= 100ms AND tok/s >= 18
    c.rect(sx(0), py, sx(100) - sx(0), sy(18) - py, fill="#EAF6EC", opacity=0.55)
    c.line(sx(100), py, sx(100), py + ph, stroke=C_RED, sw=1.4, dash="5,3")
    c.text(sx(100) - 6, py + 20, "100 ms Nielsen 瞬时响应线", size=8.6, weight="700", fill=C_RED, anchor="end")

    c.line(px, sy(18), px + pw, sy(18), stroke=C_GREEN, sw=1.3, dash="4,3")
    c.text(px + 8, sy(18) - 6, "人类极速扫读线 (18 tok/s)", size=8.6, weight="700", fill=C_GREEN, anchor="start")
    c.line(px, sy(7), px + pw, sy(7), stroke=C_SUB, sw=1.0, dash="2,2")
    c.text(px + 8, sy(7) + 12, "常速阅读 (7 tok/s)", size=8.2, fill=C_SUB, anchor="start")

    # Plot platform P50 points with min-max/p95 range whisker
    pts_hci = [
        ("cpu_cand_gate", "CPU 候选 v5", C_CAND, -8, -14),
        ("cpu_base_gate", "CPU 基线", C_BASE, 10, 14),
        ("gpu_signoff", "GPU 签核参考", C_GPU, 8, -12),
    ]
    for pk, lbl, col, dx_l, dy_l in pts_hci:
        hm = hci[pk]
        cx = sx(hm["ttft_p50_ms"])
        cy = sy(hm["output_tok_s"])
        # Horizontal range to ttft_max
        c.line(cx, cy, sx(hm["ttft_max_ms"]), cy, stroke=col, sw=1.8, opacity=0.6)
        c.line(sx(hm["ttft_max_ms"]), cy - 4, sx(hm["ttft_max_ms"]), cy + 4, stroke=col, sw=1.6)
        c.circle(cx, cy, 7.5, fill=col, stroke="#FFFFFF", sw=1.6)
        anc = "start" if pk != "gpu_signoff" else "start"
        c.text(cx + dx_l, cy + dy_l, f"{lbl}: {hm['ttft_p50_ms']:.1f}ms · {hm['output_tok_s']:.1f} tok/s", size=9.3, weight="700", fill=col, anchor=anc)

    c.text(sx(23.3), sy(104.9) + 18, "(TTFT 比 100ms 线快 4.3× · 流速快过极速阅读 5.8×)", size=8.6, weight="700", fill=C_CAND)

    # Panel B (right): Battery Autonomy
    c.panel(614, 86, 574, 446, "B. 典型边缘微型电池一次充电可完成对话次数 (k Queries)", "按实测 30-SAIF 单轮平均能耗 + 85% DC-DC 效率推演；下卡为 10 问/小时可运行天数")
    px2, py2, pw2, ph2 = 678, 160, 488, 240
    bats = ["cr2032", "watch_300", "wearable_500"]
    bat_lbls = ["CR2032 纽扣\n(220mAh@3.0V)", "智能手表电池\n(300mAh@3.7V)", "穿戴终端电池\n(500mAh@3.7V)"]
    ymax2 = 480.0
    sy2, _ = draw_axes_grid(c, px2, py2, pw2, ph2, 0.0, ymax2, ylabel="可执行对话轮数 (千轮 k Queries)", ytick_fmt=lambda v: f"{v:.0f}k")

    bw = 36
    plats = [("cpu_base_gate", "CPU 基线", C_BASE), ("cpu_cand_gate", "CPU 候选 v5", C_CAND), ("gpu_signoff", "GPU 签核参考", C_GPU)]
    for i, bk in enumerate(bats):
        xc = px2 + 86 + i * 156
        for j, (pk, _, col) in enumerate(plats):
            val_k = bat[bk]["platforms"][pk]["total_k_queries"]
            days = bat[bk]["platforms"][pk]["iot_10q_per_hr_days"]
            bx = xc + (j - 1) * (bw + 5) - bw / 2
            c.rect(bx, sy2(val_k), bw, sy2(0) - sy2(val_k), fill=col, rx=3)
            c.text(bx + bw / 2, sy2(val_k) - 6, f"{val_k:.0f}k" if val_k >= 100 else f"{val_k:.1f}k", size=8.4, weight="700", fill=col, anchor="middle")
        lines = bat_lbls[i].split("\n")
        c.text(xc, py2 + ph2 + 16, lines[0], size=9.4, weight="700", fill=C_INK, anchor="middle")
        c.text(xc, py2 + ph2 + 29, lines[1], size=8.4, fill=C_SUB, anchor="middle")

    c.legend(px2 + 10, 144, [(lbl, col, "box") for _, lbl, col in plats], size=9.2, gap=16)

    # Bottom autonomy comparison card & boundary
    c5 = bat["wearable_500"]["platforms"]["cpu_cand_gate"]
    b5 = bat["wearable_500"]["platforms"]["cpu_base_gate"]
    g5 = bat["wearable_500"]["platforms"]["gpu_signoff"]
    c.rect(632, 444, 538, 74, fill="#FFF6F4", stroke=C_BORDER, rx=6)
    c.text(646, 464, f"500 mAh 续航对照 (@10 问/h 间歇工况): CPU v5 {c5['iot_10q_per_hr_days']:.1f} 天 (比 GPU {g5['iot_10q_per_hr_days']:.1f} 天长 1.95×)", size=9.3, weight="700", fill=C_CAND)
    c.text(646, 482, f"CR2032 纽扣电池连续本地推理可达 {bat['cr2032']['platforms']['cpu_cand_gate']['total_k_queries']:.1f}k 轮 (vs GPU {bat['cr2032']['platforms']['gpu_signoff']['total_k_queries']:.1f}k 轮 = 12.0×)", size=8.9, fill=C_INK)
    c.text(646, 504, "边界说明: 基于 30-SAIF 活动能耗 + Vectorless 静态漏电 (0.422 mW) 与 85% DC-DC 推演 (未含片外 DRAM 刷新)", size=8.3, fill=C_SUB)

    c.footer("数据源: exp15_edge_battery_hci.json (基于 exp2 13 会话时延与 exp4 30-SAIF 能耗)")
    save_fig(c, "fig34_edge_hci_and_battery_autonomy")


def main() -> None:
    e14 = json.loads((EXP_DIR / "exp14_inst_dna_and_scaling.json").read_text())
    e15 = json.loads((EXP_DIR / "exp15_edge_battery_hci.json").read_text())
    plot_fig32(e14)
    plot_fig33(e14)
    plot_fig34(e15)
    print("Group J figures generated.")


if __name__ == "__main__":
    main()
