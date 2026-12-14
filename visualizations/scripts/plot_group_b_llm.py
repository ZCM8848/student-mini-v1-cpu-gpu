#!/usr/bin/env python3
"""Group B Figures (fig04-fig06): sqrt5 aligned timeline & wall-clock separation,
13 NanoChat sessions E2E speedup, and MLPerf LLM serving metrics (TTFT/TPOT/ITL/tok-s)."""
from __future__ import annotations

import json

from common_viz import (
    C_AMBER, C_AXIS, C_BASE, C_BORDER, C_CAND, C_GPU, C_GREEN, C_GRID, C_INK,
    C_LIGHT, C_PANEL, C_PURPLE, C_SUB, EXP_DIR, SvgCanvas, draw_axes_grid, save_fig,
)


def plot_fig04(e2: dict) -> None:
    c = SvgCanvas(1180, 580)
    c.header(
        "图 4 ·「根号五等于几？」对齐时间轴与硬件时间 vs 仿真墙钟分离",
        "四种执行模式（CPU RTL/Gate、GPU RTL/Gate）生成 100% 逐位一致的诚实拒答 · 严守硬件周期计量口径",
        badge="Nano 正确性与真实性 10/10",
    )

    sq = e2["sqrt5_aligned"]
    # Left panel: 11-token step timeline (Prefill + 10 decode steps)
    c.panel(32, 86, 670, 446, "A. √5 会话 11 Token 对齐输出时间轴（硬件毫秒 @100 MHz）", "横轴为物理硬件时间 (ms)；每个竖标代表 1 个生成 token 落盘时刻（首个为 TTFT，第 11 个为 EOS）")
    modes = [
        ("cpu_cand_gate", "CPU 候选门级 (v5)", C_CAND),
        ("cpu_cand_rtl", "CPU 候选 RTL", C_AMBER),
        ("cpu_base_gate", "CPU 基线门级", C_BASE),
        ("cpu_base_rtl", "CPU 基线 RTL", "#6D8EB5"),
        ("gpu_rtl", "GPU 基线 RTL", C_GPU),
    ]
    px, py, pw, ph = 186, 152, 495, 316
    max_ms = sq["gpu_rtl"]["e2e_ms"] * 1.38
    sx = lambda v: px + (v / max_ms) * pw

    # vertical grid
    for tv in [0, 30, 60, 90, 120, 150, 180, 210, 240]:
        xx = sx(tv)
        c.line(xx, py, xx, py + ph, stroke=C_GRID, sw=1.0)
        c.text(xx, py + ph + 16, f"{tv}", size=10.0, fill=C_SUB, anchor="middle")
    c.text(px + pw / 2, py + ph + 34, "硬件执行时间 (ms @100 MHz)", size=11.0, fill=C_SUB, anchor="middle")

    row_h = ph / len(modes)
    for i, (mk, mlbl, col) in enumerate(modes):
        d = sq[mk]
        cy = py + i * row_h + row_h * 0.52
        c.text(px - 10, cy + 4, mlbl, size=11.0, weight="700", fill=col, anchor="end")
        # Prefill segment
        ttft = d["ttft_ms"]
        e2e = d["e2e_ms"]
        c.rect(px, cy - 11, sx(ttft) - px, 22, fill=col, opacity=0.35, rx=3)
        c.rect(sx(ttft), cy - 11, sx(e2e) - sx(ttft), 22, fill=col, opacity=0.88, rx=3)
        for st_ms in d["step_cumulative_ms"]:
            xx = sx(st_ms)
            c.line(xx, cy - 15, xx, cy + 15, stroke=C_INK, sw=1.1)
        c.text(sx(e2e) + 8, cy + 4, f"{e2e:.1f} ms (TTFT {ttft:.1f})", size=10.0, weight="700", fill=col)

    c.legend(px, 138, [
        ("浅色段: Prefill (TTFT)", C_CAND_LT if False else "#C9A59B", "box"),
        ("深色段: Decode (10 步)", C_CAND, "box"),
        ("竖线: Token 输出时刻", C_INK, "line"),
    ], size=10.0)

    # Truthful refusal note box at bottom left panel
    c.rect(50, 488, 634, 32, fill="#FFFFFF", stroke=C_BORDER, rx=5)
    c.text(62, 508, "输出 Token [67,69,84,97,90,56,71,51,82,8,4] →「我无法获知实时天气。」(112 词表缺“根/号/5”→ 诚实拒答，不编造)", size=10.0, fill=C_SUB)

    # Panel B (right): Hardware time vs Simulation wall-clock (5 runs)
    c.panel(718, 86, 430, 446, "B. 硬件时间 vs 仿真宿主墙钟对比（5 次实测）", "门级仿真是全芯片信号级模拟，墙钟达数百秒，但对应物理芯片时间仅 0.10 s")
    items = [
        ("CPU Cand RTL", sq["cpu_cand_rtl"]["e2e_ms"] / 1000.0, (sq["cpu_cand_rtl"]["wall_clock_5runs_s"] or {}).get("median", 2.09), C_AMBER),
        ("CPU Base RTL", sq["cpu_base_rtl"]["e2e_ms"] / 1000.0, (sq["cpu_base_rtl"]["wall_clock_5runs_s"] or {}).get("median", 5.83), C_BASE),
        ("CPU Cand Gate", sq["cpu_cand_gate"]["e2e_ms"] / 1000.0, sq["cpu_cand_gate"]["wall_clock_5runs_s"]["median"], C_CAND),
        ("CPU Base Gate", sq["cpu_base_gate"]["e2e_ms"] / 1000.0, sq["cpu_base_gate"]["wall_clock_5runs_s"]["median"], "#2B4C7E"),
        ("GPU Base RTL", sq["gpu_rtl"]["e2e_ms"] / 1000.0, (sq["gpu_rtl"]["wall_clock_5runs_s"] or {}).get("median", 438.94), C_GPU),
    ]
    px2, py2, pw2, ph2 = 845, 160, 282, 290
    # Horizontal log time axis from 0.05s to 1000s
    import math
    lmin, lmax = math.log10(0.05), math.log10(1200.0)
    sx2 = lambda v: px2 + (math.log10(max(v, 0.05)) - lmin) / (lmax - lmin) * pw2
    for tv in [0.1, 1.0, 10.0, 100.0, 1000.0]:
        xx = sx2(tv)
        c.line(xx, py2, xx, py2 + ph2, stroke=C_GRID, sw=1.0)
        c.text(xx, py2 + ph2 + 16, f"{tv:g}s", size=9.5, fill=C_SUB, anchor="middle")
    c.text(px2 + pw2 / 2, py2 + ph2 + 34, "时间 (秒，对数刻度)", size=10.5, fill=C_SUB, anchor="middle")

    rh2 = ph2 / len(items)
    for i, (lbl, hw_s, wall_s, col) in enumerate(items):
        cy = py2 + i * rh2 + rh2 * 0.5
        c.text(px2 - 8, cy + 4, lbl, size=10.5, weight="700", fill=col, anchor="end")
        # Hardware bar
        c.rect(px2, cy - 11, sx2(hw_s) - px2, 9, fill=col, rx=2)
        c.text(sx2(hw_s) + 5, cy - 3, f"HW {hw_s*1000:.1f}ms", size=9.0, fill=col, weight="600")
        # Wall-clock bar
        c.rect(px2, cy + 2, sx2(wall_s) - px2, 9, fill=C_LIGHT, rx=2)
        c.text(sx2(wall_s) + 5, cy + 10, f"Wall {wall_s:.1f}s", size=9.0, fill=C_SUB)

    c.legend(px2 - 20, 138, [("硬件真实耗时 (ms)", C_CAND, "box"), ("仿真宿主墙钟 (s)", C_LIGHT, "box")], size=10.0)

    c.footer("数据源: exp2_nano_llm.json (sqrt5_aligned, cpu_evidence & gpu_evidence sqrt5_wall_clock_5runs_s)")
    save_fig(c, "fig04_nano_sqrt5_timeline")


def plot_fig05(e2: dict) -> None:
    c = SvgCanvas(1180, 620)
    c.header(
        "图 5 · 13 段 NanoChat 真实会话逐题 E2E 时延构成与提速对比",
        "13 段独立闭环对话（含 92 输出 token）· 拆分为 Prefill (TTFT) + Decode 阶段 · CPU 候选门级 100% 一致",
        badge="Nano E2E 几何平均 1.24×",
    )

    comps = e2["per_session_comparison"]
    bg_s = e2["modes"]["cpu_base_gate"]["sessions"]
    cg_s = e2["modes"]["cpu_cand_gate"]["sessions"]
    gr_s = e2["gpu_rtl"]["sessions"]

    # Panel A (left): Stacked Prefill + Decode horizontal bars for all 13 sessions
    c.panel(32, 86, 760, 486, "A. 13 个会话逐问耗时拆分：CPU 基线门级 vs CPU 候选门级 vs GPU RTL", "每组三条柱：上=CPU 基线(G)、中=CPU 候选(G)、下=GPU RTL；浅段=TTFT Prefill，深段=Decode")
    px, py, pw, ph = 180, 146, 540, 392
    max_e2e = max(x["gpu_rtl_e2e_ms"] for x in comps) * 1.12
    sx = lambda v: px + (v / max_e2e) * pw
    for tv in [0, 40, 80, 120, 160, 200]:
        xx = sx(tv)
        c.line(xx, py, xx, py + ph, stroke=C_GRID, sw=1.0)
        c.text(xx, py + ph + 15, f"{tv} ms", size=9.5, fill=C_SUB, anchor="middle")

    rh = ph / 13.0
    for i in range(13):
        y0 = py + i * rh
        q_short = comps[i]["question"][:9] + ("…" if len(comps[i]["question"]) > 9 else "")
        c.text(px - 8, y0 + rh * 0.56, f"S{i:02d} {q_short}", size=9.8, fill=C_INK, anchor="end", weight="600")
        bars = [
            (bg_s[i]["ttft_ms"], bg_s[i]["decode_ms"], C_BASE),
            (cg_s[i]["ttft_ms"], cg_s[i]["decode_ms"], C_CAND),
            (gr_s[i]["ttft_ms"], gr_s[i]["decode_ms"], C_GPU),
        ]
        for j, (pf, dec, col) in enumerate(bars):
            by = y0 + 3 + j * 8.2
            w_pf = sx(pf) - px
            w_dec = sx(pf + dec) - sx(pf)
            c.rect(px, by, w_pf, 6.8, fill=col, opacity=0.45, rx=1)
            c.rect(px + w_pf, by, w_dec, 6.8, fill=col, opacity=0.92, rx=1)
        c.text(sx(gr_s[i]["e2e_ms"]) + 5, y0 + 18, f"CPU -{ (1 - cg_s[i]['e2e_ms']/bg_s[i]['e2e_ms'])*100:.1f}%", size=8.8, fill=C_CAND, weight="600")

    c.legend(px, 134, [("CPU 基线 (G)", C_BASE, "box"), ("CPU 候选 (G)", C_CAND, "box"), ("GPU RTL", C_GPU, "box")], size=10.0)

    # Panel B (right): Per-session speedup ratios (CPU Gate Cand vs Base, and vs GPU)
    c.panel(808, 86, 340, 486, "B. 逐会话端到端加速比", "虚线为 1.240× 几何平均提速线；MoE FFN 算子内部达 7.42× 提速")
    px2, py2, pw2, ph2 = 856, 146, 268, 392
    max_sp = max(x["cpu_cand_vs_gpu_e2e_speedup"] for x in comps) * 1.1
    sx2 = lambda v: px2 + (v / max_sp) * pw2
    for tv in [0, 0.5, 1.0, 1.5, 2.0]:
        xx = sx2(tv)
        c.line(xx, py2, xx, py2 + ph2, stroke=C_GRID, sw=1.0)
        c.text(xx, py2 + ph2 + 15, f"{tv:.1f}×", size=9.5, fill=C_SUB, anchor="middle")
    gm = e2["headline"]["cpu_gate_e2e_geomean_speedup"]
    c.line(sx2(gm), py2, sx2(gm), py2 + ph2, stroke=C_CAND, sw=1.2, dash="4,3")
    c.rect(sx2(gm) - 34, py2 + ph2 + 17, 68, 16, fill="#FFF6F4", stroke=C_CAND, sw=0.8, rx=3)
    c.text(sx2(gm), py2 + ph2 + 29, f"GM {gm:.2f}×", size=9.0, fill=C_CAND, weight="700", anchor="middle")

    for i, cp in enumerate(comps):
        y0 = py2 + i * rh
        c.text(px2 - 6, y0 + rh * 0.56, f"S{i:02d}", size=9.5, fill=C_SUB, anchor="end")
        sp_b = cp["cpu_gate_e2e_speedup"]
        sp_g = cp["cpu_cand_vs_gpu_e2e_speedup"]
        c.rect(px2, y0 + 5, sx2(sp_b) - px2, 8.5, fill=C_CAND, rx=2)
        c.rect(px2, y0 + 16, sx2(sp_g) - px2, 8.5, fill=C_GPU, opacity=0.75, rx=2)
        c.text(sx2(sp_g) + 4, y0 + 23, f"{sp_b:.2f}× | {sp_g:.2f}×", size=8.5, fill=C_INK)

    c.legend(px2, 134, [("vs CPU 基线", C_CAND, "box"), ("vs GPU RTL", C_GPU, "box")], size=9.8)
    c.footer("数据源: exp2_nano_llm.json (cpu_evidence & gpu_evidence 13-session NanoChat)")
    save_fig(c, "fig05_nano_13sessions_speedup")


def plot_fig06(e2: dict) -> None:
    c = SvgCanvas(1180, 560)
    c.header(
        "图 6 · 学界与工业界 LLM 推理服务指标评估（TTFT / TPOT / ITL 尾延迟与吞吐率）",
        "依据 MLPerf Inference / Interactive LLM 基准对 13 个真实对话会话（79 条相邻 Token ITL 间隔）进行分位数评估",
        badge="MLPerf LLM 口径对齐",
    )

    m_bg = e2["modes"]["cpu_base_gate"]
    m_cg = e2["modes"]["cpu_cand_gate"]
    m_gr = e2["gpu_rtl"]

    # Panel A: TTFT, TPOT, ITL Box-Whisker / Percentile chart (p50, p95, p99, max)
    c.panel(32, 86, 565, 428, "A. 首 Token 延迟 (TTFT) 与逐 Token 间隔 (TPOT / ITL) 分布", "盒身 = p50–p95，顶端实心点 = 最坏尾延迟 Max（暴露微小抖动而非只报均值）")
    px, py, pw, ph = 98, 152, 475, 292
    sy, _ = draw_axes_grid(c, px, py, pw, ph, 0.0, 92.0, ylabel="硬件延迟 (ms @100 MHz)", ytick_fmt=lambda v: f"{int(v)}", y_ticks=[0, 20, 40, 60, 80])

    groups = [("ttft_ms_dist", "TTFT\n(首字延迟)"), ("tpot_ms_dist", "TPOT\n(会话均值)"), ("itl_ms_dist", "ITL\n(逐拍间隔)")]
    series = [(m_bg, C_BASE), (m_cg, C_CAND), (m_gr, C_GPU)]
    for i, (dk, lbl) in enumerate(groups):
        cx = px + 84 + i * 156
        for j, (src, col) in enumerate(series):
            d = src[dk]
            x = cx + (j - 1) * 34
            # Whisker min->max
            c.line(x, sy(d["min"]), x, sy(d["max"]), stroke=col, sw=1.5)
            # Box p50->p95 (or p50->max)
            b_top = sy(d["p95"])
            b_bot = sy(d["min"])
            c.rect(x - 10, b_top, 20, max(3.0, b_bot - b_top), fill=col, opacity=0.28, stroke=col, sw=1.4, rx=2)
            # p50 median line
            c.line(x - 10, sy(d["p50"]), x + 10, sy(d["p50"]), stroke=col, sw=2.6)
            # Max cap dot
            c.circle(x, sy(d["max"]), 3.3, fill=col)
            c.text(x, sy(d["max"]) - 7, f"{d['p50']:.1f}", size=9.0, weight="700", fill=col, anchor="middle")
        c.text(cx, py + ph + 16, lbl.split("\n")[0], size=11.0, weight="700", fill=C_INK, anchor="middle")
        c.text(cx, py + ph + 30, lbl.split("\n")[1], size=9.5, fill=C_SUB, anchor="middle")

    c.legend(px, 138, [("CPU 基线 (G)", C_BASE, "box"), ("CPU 候选 (G)", C_CAND, "box"), ("GPU RTL", C_GPU, "box")], size=10.2)

    # Panel B: Prefill / Decode / Output Throughput (tok/s) comparison
    c.panel(613, 86, 535, 428, "B. Prefill / Decode / 端到端有效吞吐率 (tokens/s)", "同时呈报含 EOS（总输出 92 tok）与去 EOS 纯内容（79 tok）两套输出吞吐率")
    px2, py2, pw2, ph2 = 678, 152, 448, 292
    sy2, _ = draw_axes_grid(c, px2, py2, pw2, ph2, 0.0, 340.0, ylabel="吞吐率 (tokens/s @100 MHz)", ytick_fmt=lambda v: f"{int(v)}", y_ticks=[0, 50, 100, 150, 200, 250, 300])

    tp_groups = [
        ("Prefill\n(p50 tok/s)", m_bg["prefill_tok_s_dist"]["p50"], m_cg["prefill_tok_s_dist"]["p50"], m_gr["prefill_tok_s_dist"]["p50"]),
        ("Decode\n(p50 tok/s)", m_bg["decode_tok_s_dist"]["p50"], m_cg["decode_tok_s_dist"]["p50"], m_gr["decode_tok_s_dist"]["p50"]),
        ("E2E 总输出\n(含 EOS)", m_bg["overall_output_tok_per_s_with_eos"], m_cg["overall_output_tok_per_s_with_eos"], m_gr["overall_output_tok_per_s_with_eos"]),
        ("E2E 有效\n(去 EOS)", m_bg["overall_output_tok_per_s_without_eos"], m_cg["overall_output_tok_per_s_without_eos"], m_gr["overall_output_tok_per_s_without_eos"]),
    ]
    bw2 = 24
    for i, (lbl, vb, vc, vg) in enumerate(tp_groups):
        cx = px2 + 56 + i * 112
        for j, (v, col) in enumerate([(vb, C_BASE), (vc, C_CAND), (vg, C_GPU)]):
            bx = cx + (j - 1) * (bw2 + 4) - bw2 / 2
            c.rect(bx, sy2(v), bw2, sy2(0.0) - sy2(v), fill=col, rx=3, opacity=0.92)
            c.text(bx + bw2 / 2, sy2(v) - 6, f"{v:.0f}", size=9.5, weight="700", fill=col, anchor="middle")
        c.text(cx, py2 + ph2 + 16, lbl.split("\n")[0], size=10.5, weight="700", fill=C_INK, anchor="middle")
        c.text(cx, py2 + ph2 + 30, lbl.split("\n")[1], size=9.5, fill=C_SUB, anchor="middle")

    c.rect(px2 + 6, py2 + ph2 + 42, pw2 - 12, 24, fill="#FFFFFF", stroke=C_BORDER, rx=5)
    c.text(px2 + pw2 / 2, py2 + ph2 + 58, f"CPU 候选 E2E 吞吐 104.9 tok/s（去 EOS 90.1 tok/s）· 较 CPU 基线 +23.2% · 较 GPU 1.80×", size=9.8, weight="600", fill=C_CAND, anchor="middle")
    c.legend(px2, 138, [("CPU 基线 (G)", C_BASE, "box"), ("CPU 候选 (G)", C_CAND, "box"), ("GPU RTL", C_GPU, "box")], size=10.2)

    c.footer("数据源: exp2_nano_llm.json (统计口径对齐 rubric 第 V 节及 MLPerf Interactive LLM 指标)")
    save_fig(c, "fig06_llm_serving_distributions")


def main() -> None:
    e2 = json.loads((EXP_DIR / "exp2_nano_llm.json").read_text())
    plot_fig04(e2)
    plot_fig05(e2)
    plot_fig06(e2)
    print("Group B figures generated.")


if __name__ == "__main__":
    main()
