#!/usr/bin/env python3
"""Group D Figures (fig10-fig12): Power breakdown (Vectorless & 30-SAIF), Energy=Power*Time & Tokens/Joule,
and ISSCC PPA Pareto frontier (EDP/ADP/EDAP, tok/s/W, tok/s/mm2)."""
from __future__ import annotations

import json
import math

from common_viz import (
    C_AMBER, C_AXIS, C_BASE, C_BORDER, C_CAND, C_GPU, C_GREEN, C_GRID, C_INK,
    C_LIGHT, C_PANEL, C_PURPLE, C_SUB, EXP_DIR, SvgCanvas, draw_axes_grid, save_fig,
)


def plot_fig10(e4: dict) -> None:
    c = SvgCanvas(1180, 560)
    c.header(
        "图 10 · 同口径功耗对照（Vectorless 与 30-SAIF 门级动态/静态功耗拆解）",
        "严守 Vectorless-vs-Vectorless 与 SAIF-vs-SAIF 同口径对照 · 门级 SAIF 翻转覆盖率达 98.34%（CPU）/ 100%（GPU）",
        badge="Rubric 副作用与功耗核算",
    )

    vc = e4["vectorless_comparison"]
    sc = e4["saif_comparison"]
    wins = e4["cpu_30_windows"]

    # Panel A (left): Apples-to-apples Power bars (CPU Vectorless Base/Cand, CPU SAIF Base/Cand, plus GPU callout)
    c.panel(32, 86, 540, 428, "A. CPU 同口径功率对比及各电路组构成 (mW @100 MHz)", "时钟树重构与 1R1W SRAM 阵列使静态/时钟功率增加 +6.5% (SAIF)，但换来时间大降")
    px, py, pw, ph = 98, 152, 452, 286
    sy, _ = draw_axes_grid(c, px, py, pw, ph, 0.0, 230.0, ylabel="全芯片总功耗 (mW)", ytick_fmt=lambda v: f"{int(v)}", y_ticks=[0, 50, 100, 150, 200])

    # 4 bars: Base VEC, Cand VEC, Base SAIF (frozen), Cand SAIF (mean 30)
    grp_cols = {"Clock": C_AMBER, "Sequential": C_BASE, "Combinational": C_CAND, "Macro": C_PURPLE}
    bars_a = [
        ("基线 Vectorless\n(同口径无激励)", vc["cpu_base"]["total_mw"], {k: vc["cpu_base"]["groups_mw"][k]["total"] for k in ("Clock", "Sequential", "Combinational", "Macro")}, C_BASE),
        ("候选 Vectorless\n(+16.0%)", vc["cpu_cand"]["total_mw"], vc["cpu_cand"]["groups_mw"], C_CAND),
        ("基线 SAIF\n(frozen 均值)", sc["cpu_base_saif_mean_mw"], None, "#607D8B"),
        ("候选 30-SAIF\n(+7.8% 同口径)", sc["cpu_cand_30_saif_mean_mw"], wins[0]["groups_mw"], C_CAND),
    ]
    bw = 56
    for i, (lbl, tot, grps, fallback_col) in enumerate(bars_a):
        cx = px + 60 + i * 110
        bx = cx - bw / 2
        if grps:
            cur = 0.0
            for gk in ("Macro", "Combinational", "Sequential", "Clock"):
                val = grps.get(gk, 0.0)
                c.rect(bx, sy(cur + val), bw, sy(cur) - sy(cur + val), fill=grp_cols[gk], opacity=0.9)
                cur += val
        else:
            c.rect(bx, sy(tot), bw, sy(0) - sy(tot), fill=fallback_col, opacity=0.88, rx=3)
        c.text(cx, sy(tot) - 7, f"{tot:.1f}", size=11.0, weight="700", fill=C_INK, anchor="middle")
        c.text(cx, py + ph + 16, lbl.split("\n")[0], size=9.8, weight="700", fill=C_INK, anchor="middle")
        c.text(cx, py + ph + 30, lbl.split("\n")[1], size=9.0, fill=C_SUB, anchor="middle")

    c.legend(px, 138, [("Clock", C_AMBER, "box"), ("Sequential", C_BASE, "box"), ("Combinational", C_CAND, "box"), ("Macro Leak", C_PURPLE, "box")], size=9.8, gap=14)
    c.rect(px, 488, pw, 22, fill="#FFFFFF", stroke=C_BORDER, rx=4)
    c.text(px + pw / 2, 503, f"另：GPU 整芯片 (7.4×7.4mm) Vectorless = {vc['gpu_signoff']['total_mw']:.1f} mW · 30-SAIF 均值 = {sc['gpu_30_saif_mean_mw']:.1f} mW", size=9.6, weight="600", fill=C_GPU, anchor="middle")

    # Panel B (right): 30 SAIF Workload Windows across P1/P2/P3 (CPU Cand + GPU)
    c.panel(588, 86, 560, 428, "B. 30 个门级 0-mismatch SAIF 工作负载窗口功率分布", "CPU 候选核 (192–202 mW) 在 P3 密集 MAC 激活时功率升至 201.4 mW；GPU 稳定在 1305.0 mW")

    # Top subplot: CPU 30 windows
    px2, py2, pw2, ph2 = 656, 150, 470, 140
    sy2, _ = draw_axes_grid(c, px2, py2, pw2, ph2, 175.0, 208.0, ylabel="CPU (mW)", ytick_fmt=lambda v: f"{int(v)}", y_ticks=[180, 190, 200])
    # Baseline frozen SAIF P3 dashed reference
    c.line(px2, sy2(sc["cpu_base_frozen_baselines_csv"]["p3"]), px2 + pw2, sy2(sc["cpu_base_frozen_baselines_csv"]["p3"]), stroke=C_BASE, sw=1.3, dash="4,3")
    c.rect(px2 + 8, sy2(206.5), 160, 18, fill="#FFFFFF", stroke=C_BASE, sw=0.8, rx=3)
    c.text(px2 + 14, sy2(206.5) + 12.5, "基线 P3 SAIF 线: 184.0 mW", size=9.0, fill=C_BASE, weight="700")
    bw2 = 10.5
    op_cols = {"p1": C_BASE, "p2": C_PURPLE, "p3": C_CAND}
    for i, w in enumerate(wins):
        bx = px2 + 10 + i * 15.2
        col = op_cols[w["operator"]]
        c.rect(bx, sy2(w["total_mw"]), bw2, sy2(175.0) - sy2(w["total_mw"]), fill=col, opacity=0.9, rx=1.5)
    c.text(px2 + 80, py2 + ph2 + 14, "P1 (1–10): 192.9 mW", size=9.5, fill=C_BASE, weight="700", anchor="middle")
    c.text(px2 + 235, py2 + ph2 + 14, "P2 (11–20): 193.5 mW", size=9.5, fill=C_PURPLE, weight="700", anchor="middle")
    c.text(px2 + 390, py2 + ph2 + 14, "P3 (21–30): 201.4 mW", size=9.5, fill=C_CAND, weight="700", anchor="middle")

    # Bottom subplot: GPU 30 windows (1304.8..1305.1 mW)
    px3, py3, pw3, ph3 = 656, 338, 470, 126
    sy3, _ = draw_axes_grid(c, px3, py3, pw3, ph3, 1295.0, 1315.0, ylabel="GPU (mW)", ytick_fmt=lambda v: f"{int(v)}", y_ticks=[1295, 1300, 1305, 1310, 1315])
    gwins = e4["gpu_30_windows"]
    for i, w in enumerate(gwins):
        bx = px3 + 10 + i * 15.2
        c.rect(bx, sy3(w["total_mw"]), bw2, sy3(1295.0) - sy3(w["total_mw"]), fill=C_GPU, opacity=0.85, rx=1.5)
    c.text(px3 + pw3 / 2, py3 + ph3 + 16, "GPU 30× SAIF（0-mismatch, 100% 引脚覆盖率）：均值 1304.98 mW (范围 1304.84–1305.08)", size=9.5, fill=C_GPU, weight="700", anchor="middle")

    c.footer("数据源: exp4_ppa_energy.json (cpu_power.json, gpu_workload.json & 冻结 source baselines.csv)")
    save_fig(c, "fig10_power_30saif_breakdown")


def plot_fig11(e4: dict) -> None:
    c = SvgCanvas(1180, 560)
    c.header(
        "图 11 · 能耗账本（Energy = Power × Time）：单次算子能耗与 LLM 每 Token 能耗",
        "虽然候选核 SAIF 平均瞬时功率略升 +7.8%（P3 +9.4%），但时间缩短 85.6%，使每次 P3 能耗暴降 84.2%",
        badge="SAIF-vs-SAIF 同口径能效",
    )

    po = e4["per_operator_energy"]
    f13 = e4["fom_nano_13"]
    fs5 = e4["fom_sqrt5"]

    # Panel A (left): Per-operator mean energy (uJ) for CPU Base vs Cand + GPU ratio
    c.panel(32, 86, 560, 428, "A. 单次算子平均能耗对比 (µJ，门级 SAIF × 1000 题均耗时)", "CPU 候选 P3 单次能耗由 195.9 µJ 降至 30.9 µJ (-84.2%)；P1/P2 功耗微升但能耗仅持平或微增")
    px, py, pw, ph = 98, 152, 472, 286
    sy, _ = draw_axes_grid(c, px, py, pw, ph, 1.0, 6000.0, ylabel="单次算子能耗 (µJ, 对数)", ytick_fmt=lambda v: f"{v:g}", log_y=True, y_ticks=[1, 10, 100, 1000, 5000])

    bw = 32
    for i, (op, lbl) in enumerate([("p1", "P1\n稀疏注意力"), ("p2", "P2\n分段注意力"), ("p3", "P3\nMoE FFN")]):
        cx = px + 84 + i * 152
        d = po[op]
        vals = [
            (d["cpu_base"]["energy_uj"], C_BASE, ""),
            (d["cpu_cand"]["energy_uj"], C_CAND, f"{d['cpu_cand']['energy_delta_pct']:+.1f}%"),
            (d["gpu_signoff"]["energy_uj"], C_GPU, ""),
        ]
        for j, (v, col, tag) in enumerate(vals):
            bx = cx + (j - 1) * (bw + 5) - bw / 2
            c.rect(bx, sy(v), bw, py + ph - sy(v), fill=col, rx=3, opacity=0.92)
            vtxt = f"{v:.1f}" if v < 100 else f"{v:.0f}"
            c.text(bx + bw / 2, sy(v) - 6, vtxt, size=9.2, weight="700", fill=col, anchor="middle")
            if tag:
                c.text(bx + bw / 2, sy(v) - 18, tag, size=8.8, weight="700", fill=C_GREEN if "-" in tag else C_AMBER, anchor="middle")
        c.text(cx, py + ph + 16, lbl.split("\n")[0], size=11.0, weight="700", fill=C_INK, anchor="middle")
        c.text(cx, py + ph + 30, lbl.split("\n")[1], size=9.5, fill=C_SUB, anchor="middle")

    c.legend(px, 138, [("CPU 基线 (SAIF)", C_BASE, "box"), ("CPU 候选 (SAIF)", C_CAND, "box"), ("GPU 签核 (SAIF)", C_GPU, "box")], size=10.0)

    # Panel B (right): NanoChat mJ/token & Tokens/Joule (13-session & sqrt5)
    c.panel(608, 86, 540, 428, "B. NanoChat 每输出 Token 能耗 (mJ/tok) 与能效 (tok/J)", "对比 13 会话总量与 √5 典型问答：CPU 候选仅耗 1.87 mJ/tok（能效 535.5 tok/J），较 GPU 省 91.7% 能量")
    px2, py2, pw2, ph2 = 678, 152, 444, 286
    sy2, _ = draw_axes_grid(c, px2, py2, pw2, ph2, 0.5, 45.0, ylabel="每 Token 能耗 (mJ/tok, 对数)", ytick_fmt=lambda v: f"{v:g}", log_y=True, y_ticks=[0.5, 1, 2, 5, 10, 20, 40])

    ngroups = [
        ("13-Sess\n含 EOS (92t)", f13["cpu_base_gate"]["mj_per_tok_with_eos"], f13["cpu_cand_gate"]["mj_per_tok_with_eos"], f13["gpu_signoff"]["mj_per_tok_with_eos"]),
        ("13-Sess\n去 EOS (79t)", f13["cpu_base_gate"]["mj_per_tok_without_eos"], f13["cpu_cand_gate"]["mj_per_tok_without_eos"], f13["gpu_signoff"]["mj_per_tok_without_eos"]),
        ("√5 问答\n含 EOS (11t)", fs5["cpu_base_gate"]["mj_per_tok_with_eos"], fs5["cpu_cand_gate"]["mj_per_tok_with_eos"], fs5["gpu_signoff"]["mj_per_tok_with_eos"]),
        ("√5 问答\n去 EOS (10t)", fs5["cpu_base_gate"]["mj_per_tok_without_eos"], fs5["cpu_cand_gate"]["mj_per_tok_without_eos"], fs5["gpu_signoff"]["mj_per_tok_without_eos"]),
    ]
    bw2 = 24
    for i, (lbl, vb, vc, vg) in enumerate(ngroups):
        cx = px2 + 56 + i * 110
        for j, (v, col) in enumerate([(vb, C_BASE), (vc, C_CAND), (vg, C_GPU)]):
            bx = cx + (j - 1) * (bw2 + 4) - bw2 / 2
            c.rect(bx, sy2(v), bw2, py2 + ph2 - sy2(v), fill=col, rx=3, opacity=0.92)
            c.text(bx + bw2 / 2, sy2(v) - 6, f"{v:.2f}" if v < 10 else f"{v:.1f}", size=9.0, weight="700", fill=col, anchor="middle")
        c.text(cx, py2 + ph2 + 16, lbl.split("\n")[0], size=10.0, weight="700", fill=C_INK, anchor="middle")
        c.text(cx, py2 + ph2 + 30, lbl.split("\n")[1], size=9.0, fill=C_SUB, anchor="middle")

    c.rect(px2, 488, pw2, 22, fill="#FFFFFF", stroke=C_BORDER, rx=4)
    c.text(px2 + pw2 / 2, 503, f"13 会话总能量: CPU 基线 {f13['cpu_base_gate']['energy_mj']:.1f} mJ → CPU 候选 {f13['cpu_cand_gate']['energy_mj']:.1f} mJ (-12.5%) · GPU {f13['gpu_signoff']['energy_mj']:.1f} mJ", size=9.6, weight="600", fill=C_CAND, anchor="middle")
    c.legend(px2, 138, [("CPU 基线", C_BASE, "box"), ("CPU 候选 v5", C_CAND, "box"), ("GPU 签核", C_GPU, "box")], size=10.0)

    c.footer("数据源: exp4_ppa_energy.json (1000 题均值 & 13 会话 NanoChat SAIF-vs-SAIF)")
    save_fig(c, "fig11_energy_per_op_and_token")


def plot_fig12(e4: dict) -> None:
    c = SvgCanvas(1180, 560)
    c.header(
        "图 12 · ISSCC / MLPerf 标准多目标 PPA Pareto 前沿与复合优值 (EDP / tok/s/W / tok/s/mm²)",
        "以延迟–能耗 Pareto 边界与单位功率/面积有效吞吐率综合评判 CPU 候选核收益与面积-功耗代偿",
        badge="ISSCC / EDAP 综合评价",
    )

    f13 = e4["fom_nano_13"]
    b = f13["cpu_base_gate"]
    cand = f13["cpu_cand_gate"]
    g = f13["gpu_signoff"]

    # Panel A (left): Latency vs Energy Pareto space (13-session Nano) with iso-EDP lines
    c.panel(32, 86, 550, 428, "A. 时延–能耗 Pareto 前沿（含等 EDP 曲线，越左下越优）", "CPU 候选核 (signoff_v5) 在时延与总能量二维空间严格 Pareto 支配基线与未优化 GPU")
    px, py, pw, ph = 100, 152, 460, 290
    lxmin, lxmax = math.log10(600.0), math.log10(2000.0)
    sx = lambda v: px + (math.log10(v) - lxmin) / (lxmax - lxmin) * pw
    sy, _ = draw_axes_grid(c, px, py, pw, ph, 120.0, 3200.0, ylabel="13 会话总能量 (mJ, log)", ytick_fmt=lambda v: f"{int(v)}", log_y=True, y_ticks=[150, 300, 600, 1200, 2400])
    for tv in [700, 900, 1200, 1600]:
        xx = sx(tv)
        c.line(xx, py, xx, py + ph, stroke=C_GRID, sw=1.0)
        c.text(xx, py + ph + 15, f"{tv} ms", size=9.5, fill=C_SUB, anchor="middle")
    c.text(px + pw / 2, py + ph + 33, "13 会话总硬件时间 (ms, log)", size=10.5, fill=C_SUB, anchor="middle")

    # Iso-EDP lines: E * T = const
    for edp_c, lbl_e in [(1.5e5, "EDP=150k"), (3.0e5, "300k"), (1.0e6, "1000k"), (3.0e6, "3000k")]:
        pts = []
        for t in [620, 900, 1300, 1950]:
            ev = edp_c / t
            if 125 <= ev <= 3100:
                pts.append((sx(t), sy(ev)))
        if len(pts) >= 2:
            c.polyline(pts, stroke="#D8D2C7", sw=1.1, dash="4,3")
            if edp_c == 1.5e5:
                c.text(pts[0][0] + 4, pts[0][1] - 5, lbl_e, size=8.5, fill=C_LIGHT, anchor="start")
            else:
                c.text(pts[-1][0] - 4, pts[-1][1] - 4, lbl_e, size=8.5, fill=C_LIGHT, anchor="end")

    # Arrow Base -> Cand
    c.line(sx(b["e2e_ms"]), sy(b["energy_mj"]), sx(cand["e2e_ms"]), sy(cand["energy_mj"]), stroke=C_CAND, sw=1.8, dash="4,2", marker_end="arrow-cand")

    for obj, col, label, sub_txt, dx, dy, anc in [
        (cand, C_CAND, "CPU 候选 v5", f"EDP {cand['edp_mj_ms']/1e3:.1f}k mJ·ms", -4, -30, "middle"),
        (b, C_BASE, "CPU 基线", f"EDP {b['edp_mj_ms']/1e3:.1f}k mJ·ms", 14, -4, "start"),
        (g, C_GPU, "GPU 签核 (未优化)", f"EDP {g['edp_mj_ms']/1e3:.0f}k mJ·ms", -12, 16, "end"),
    ]:
        xx, yy = sx(obj["e2e_ms"]), sy(obj["energy_mj"])
        c.circle(xx, yy, 8.5, fill=col, stroke="#FFFFFF", sw=1.8)
        c.text(xx + dx, yy + dy, label, size=11.0, weight="700", fill=col, anchor=anc)
        c.text(xx + dx, yy + dy + 14, sub_txt, size=9.5, fill=C_SUB, anchor=anc)

    c.rect(px, 488, pw, 22, fill="#EDF7ED", rx=4)
    c.text(px + pw / 2, 503, f"CPU 候选相对基线：EDP 降低 28.9% ({b['edp_mj_ms']/1e3:.1f}k → {cand['edp_mj_ms']/1e3:.1f}k) · EDAP 同步下降", size=9.8, weight="700", fill=C_GREEN, anchor="middle")

    # Panel B (right): Normalized Efficiency Metrics (tok/s/W, tok/s/mm2, inverse EDAP, P3 EDP)
    c.panel(598, 86, 550, 428, "B. 学界系统效率优值横向对比（越高越好）", "覆盖单位功耗吞吐 (tok/s/W)、面积密度吞吐 (tok/s/mm²) 与 P3 算子 EDP 改善倍数")

    metrics_b = [
        ("每瓦有效吞吐 (tok/s/W)", cand["tok_per_s_per_w"], b["tok_per_s_per_w"], g["tok_per_s_per_w"], "{:.1f}"),
        ("每 mm² 芯片面积吞吐 (tok/s/mm²)", cand["tok_per_s_per_mm2"], b["tok_per_s_per_mm2"], g["tok_per_s_per_mm2"], "{:.2f}"),
        ("能量效率 (Tokens / Joule)", cand["tok_per_joule_with_eos"], b["tok_per_joule_with_eos"], g["tok_per_joule_with_eos"], "{:.1f}"),
    ]
    for idx, (mtitle, vc, vb, vg, fmt_s) in enumerate(metrics_b):
        by = 148 + idx * 96
        c.text(620, by + 16, mtitle, size=11.5, weight="700", fill=C_INK)
        vmax = max(vc, vb, vg) * 1.18
        rows = [("CPU 候选 v5", vc, C_CAND), ("CPU 基线", vb, C_BASE), ("GPU 签核", vg, C_GPU)]
        for j, (rl, rv, col) in enumerate(rows):
            ry = by + 26 + j * 20
            c.text(726, ry + 11, rl, size=9.8, fill=col, weight="700", anchor="end")
            wbar = (rv / vmax) * 330
            c.rect(734, ry + 1, wbar, 14, fill=col, rx=3, opacity=0.92)
            c.text(740 + wbar, ry + 12, fmt_s.format(rv), size=9.8, weight="700", fill=col)

    # Bottom summary table of composite metrics
    c.rect(616, 444, 514, 60, fill="#FFFFFF", stroke=C_BORDER, rx=6)
    c.text(628, 463, f"核心硅片尺寸: CPU {cand['area_mm2']:.2f} mm² (5.2×4.6 mm) vs GPU {g['area_mm2']:.2f} mm² (7.4×7.4 mm)", size=10.0, weight="700", fill=C_INK)
    c.text(628, 481, f"P3 算子 EDP: {e4['per_operator_energy']['p3']['cpu_base']['edp_uj_ms']:.1f} → {e4['per_operator_energy']['p3']['cpu_cand']['edp_uj_ms']:.2f} µJ·ms (-97.7%, 44.0× 更优)", size=10.0, weight="700", fill=C_CAND)
    c.text(628, 497, f"13 会话 EDAP: CPU Cand {cand['edap_mj_ms_mm2']/1e6:.2f}M vs GPU {g['edap_mj_ms_mm2']/1e6:.1f}M mJ·ms·mm²", size=9.6, fill=C_SUB)

    c.footer("数据源: exp4_ppa_energy.json (fom_nano_13, per_operator_energy, physical die areas)")
    save_fig(c, "fig12_ppa_pareto_edp")


def main() -> None:
    e4 = json.loads((EXP_DIR / "exp4_ppa_energy.json").read_text())
    plot_fig10(e4)
    plot_fig11(e4)
    plot_fig12(e4)
    print("Group D figures generated.")


if __name__ == "__main__":
    main()
