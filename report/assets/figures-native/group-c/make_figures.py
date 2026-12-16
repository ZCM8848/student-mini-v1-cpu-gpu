#!/usr/bin/env python3
"""Regenerate report figures 6, 10, 11, 12, 13 from source JSON/scripts.

Only reads project data; every figure is drawn from raw JSON values with
matplotlib using report/native/plot_style.py. Outputs go to this directory.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "report" / ".figdeps"))
sys.path.insert(0, str(ROOT / "report" / "native"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

from plot_style import apply_style, C, style_axes, save, panel_label

EXP = ROOT / "visualizations" / "experiments"
DELIV = ROOT / "deliverables"

apply_style(base=9.0)
plt.rcParams.update({
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "legend.fontsize": 8.5,
    "axes.labelsize": 9.0,
    "axes.titlesize": 9.0,
    "hatch.linewidth": 0.5,
})

TITLE = 9.0
TICK = 8.5
SMALL = 8.0


def load(name: str):
    return json.loads((EXP / name).read_text(encoding="utf-8"))


def load_abs(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def head(fig, ax, label: str, title: str, dy: float = 1.025, pad: float = 5.0):
    """Panel label outside the axes + short panel title."""
    panel_label(fig, ax, label, dx=-0.025, dy=dy)
    ax.set_title(title, loc="left", fontsize=TITLE, color=C["ink"], pad=pad)


def open_axes(ax, grid="y"):
    style_axes(ax, grid=grid)
    ax.tick_params(axis="both", labelsize=TICK)
    return ax


def lighten(color: str, amount: float) -> tuple:
    """Mix an sRGB hex colour with white; amount=0 keeps, 1 gives white."""
    c = matplotlib.colors.to_rgb(color)
    return tuple(1 - (1 - v) * (1 - amount) for v in c)


# --------------------------------------------------------------------------
# Figure 6: GPU P3 pure-software optimization, 1000-op breakdown, ablation
# --------------------------------------------------------------------------
def fig06():
    e18 = load("exp18_gpu_sw_opt.json")
    gpu_sum = load_abs(DELIV / "gpu-p3-optimize" / "results" / "summary.json")

    fig = plt.figure(figsize=(6.5, 6.35))
    gs = fig.add_gridspec(2, 2, left=0.22, right=0.985, top=0.945, bottom=0.065,
                          hspace=0.50, wspace=0.38, width_ratios=[1.0, 1.0],
                          height_ratios=[1.0, 1.0])

    # (a) 1000-op cycle compression ----------------------------------------
    ax = fig.add_subplot(gs[0, 0])
    ops_all = {r["key"]: r for r in e18["op_and_group_breakdown"]}
    keys = ["p1", "p2", "p3_ok", "p3_fault", "all"]
    names = ["P1 VectorAdd", "P2 RMSNorm+MatMul", "P3 正常", "P3 异常", "全部 1000"]
    counts = [ops_all[k]["count"] for k in keys]
    ylabels = []
    for nm, k, n in zip(names, keys, counts):
        sp = ops_all[k]["geomean_speedup"]
        sp_txt = f"{sp:.4f}×" if k in ("p3_ok", "all") else f"{sp:.2f}×"
        ylabels.append(f"{nm}\nn={n} · {sp_txt}")
    base = np.array([ops_all[k]["base_cycles"] / 1e6 for k in keys])
    opt = np.array([ops_all[k]["opt_cycles"] / 1e6 for k in keys])
    y = np.arange(len(keys))
    h = 0.34
    ax.barh(y - h / 2, base, height=h, color=C["gpu_base"], label="GPU 基线")
    ax.barh(y + h / 2, opt, height=h, color=C["gpu_opt"], label="GPU 优化")
    ax.set_yticks(y, ylabels)
    ax.invert_yaxis()
    ax.set_xlim(0, 210)
    ax.set_xticks([0, 50, 100, 150, 200])
    ax.set_xlabel("总周期（百万周期）")
    for yi, v in zip(y, base):
        ax.text(v + 1.5, yi - h / 2, f"{v:.1f}", va="center", ha="left", fontsize=SMALL, color=C["sub"])
    for yi, v in zip(y, opt):
        ax.text(v + 1.5, yi + h / 2, f"{v:.1f}", va="center", ha="left", fontsize=SMALL,
                color=C["gpu_opt"], fontweight="bold")
    open_axes(ax, "x")
    ax.legend(loc="upper right", ncol=1, handlelength=1.2, borderaxespad=0.3,
              labelspacing=0.3, fontsize=8.5)
    head(fig, ax, "(a)", "GPU 1000 算子：周期与几何平均加速")

    # (b) 9-variant P3 ablation -------------------------------------------
    ax = fig.add_subplot(gs[0, 1])
    abl = e18["ablation_p3_330"]
    name_map = {
        "A0_baseline": "A0 基线",
        "A1_q22": "A1 +Q22",
        "A2_q22_q5": "A2 +Q5",
        "A3_q22_q5_silu": "A3 +SiLU",
        "A4_full": "A4 完整（含 S4）",
        "L1_drop_q22": "L1 去 Q22",
        "L2_drop_q5": "L2 去 Q5",
        "L3_drop_silu": "L3 去 SiLU",
        "L4_drop_dot16": "L4 去 dot16",
    }
    labels = [name_map[a["key"]] for a in abl]
    cyc = np.array([a["p3_cycles"] / 1e6 for a in abl])
    y = np.arange(len(abl))
    colors = []
    for a in abl:
        if a["key"] == "A0_baseline":
            colors.append(C["cpu_base"])
        elif a["key"].startswith("L"):
            colors.append(C["amber"])
        else:
            colors.append(C["gpu_opt"])
    ax.barh(y, cyc, height=0.62, color=colors)
    a4_cyc = cyc[4]
    ax.axvline(a4_cyc, color=C["sub"], lw=0.8, ls=(0, (3, 2)), zorder=0)
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 160)
    ax.set_xticks([0, 50, 100, 150])
    ax.set_xlabel("P3 330 题总周期（百万周期）")
    a3_cyc = cyc[3]
    s4_slowdown = (a4_cyc / a3_cyc - 1) * 100.0
    for yi, a in enumerate(abl):
        val_txt = f"{cyc[yi]:.1f}"
        bold = False
        if a["key"] == "A4_full":
            val_txt += f"（较 A3 +{s4_slowdown:.2f}%）"
            bold = True
        elif a["key"] in ("L1_drop_q22", "L2_drop_q5"):
            val_txt += f"（较 A4 +{a['slowdown_if_dropped_pct']:.1f}%）"
            bold = True
        elif a["key"] == "L4_drop_dot16":
            val_txt += f"（较 A4 {a['slowdown_if_dropped_pct']:+.2f}%）"
        ax.text(cyc[yi] + 1.2, yi, val_txt, va="center", ha="left", fontsize=SMALL,
                color=C["ink"] if bold else C["sub"], fontweight="bold" if bold else "normal")
    open_axes(ax, "x")
    head(fig, ax, "(b)", f"GPU P3 消融：{len(abl)} 个变体")

    # (c) NanoChat latency -------------------------------------------------
    ax = fig.add_subplot(gs[1, 0])
    nb, no = e18["nano_comparison"]["gpu_base"], e18["nano_comparison"]["gpu_opt"]
    n13_b, n13_o = nb["total_e2e_ms"] / 13.0, no["total_e2e_ms"] / 13.0
    metrics = [
        ("13 段均值", n13_b, n13_o, f"{n13_b / n13_o:.2f}×"),
        ("√5 端到端", nb["sqrt5_e2e_ms"], no["sqrt5_e2e_ms"], f"{nb['sqrt5_e2e_ms'] / no['sqrt5_e2e_ms']:.2f}×"),
        ("TTFT 均值", nb["ttft_avg_ms"], no["ttft_avg_ms"], f"{no['ttft_speedup_geomean']:.2f}×"),
        ("TPOT 均值", nb["tpot_avg_ms"], no["tpot_avg_ms"], f"{no['tpot_speedup_geomean']:.2f}×"),
    ]
    y = np.arange(len(metrics))
    h = 0.34
    ax.barh(y - h / 2, [m[1] for m in metrics], height=h, color=C["gpu_base"], label="GPU 基线")
    ax.barh(y + h / 2, [m[2] for m in metrics], height=h, color=C["gpu_opt"], label="GPU 优化")
    ax.set_yticks(y, [f"{m[0]}\n{m[3]}" for m in metrics])
    ax.invert_yaxis()
    ax.set_xlim(0, 230)
    ax.set_xticks([0, 50, 100, 150, 200])
    ax.set_xlabel("硬件延迟（ms @ 100 MHz）")
    for yi, m in zip(y, metrics):
        ax.text(m[1] + 2, yi - h / 2, f"{m[1]:.1f}", va="center", ha="left", fontsize=SMALL, color=C["sub"])
        ax.text(m[2] + 2, yi + h / 2, f"{m[2]:.1f}", va="center", ha="left", fontsize=SMALL,
                color=C["gpu_opt"], fontweight="bold")
    open_axes(ax, "x")
    ax.text(0.975, 0.06, f"13 段 E2E 几何平均 {no['e2e_geomean_speedup']:.4f}×", transform=ax.transAxes,
            ha="right", va="bottom", fontsize=SMALL, color=C["gpu_opt"], fontweight="bold")
    head(fig, ax, "(c)", "GPU NanoChat：延迟")

    # (d) energy at constant 30-SAIF power ---------------------------------
    ax = fig.add_subplot(gs[1, 1])
    e_metrics = [
        ("13 段总能耗", nb["all13_energy_mj"], no["all13_energy_mj"], f"{no['all13_energy_delta_pct']:.1f}%".replace("-", "−")),
        ("√5 能耗", nb["sqrt5_energy_mj"], no["sqrt5_energy_mj"], f"{no['sqrt5_energy_delta_pct']:.1f}%".replace("-", "−")),
    ]
    y = np.arange(len(e_metrics))
    ax.barh(y - h / 2, [m[1] for m in e_metrics], height=h, color=C["gpu_base"], label="GPU 基线")
    ax.barh(y + h / 2, [m[2] for m in e_metrics], height=h, color=C["gpu_opt"], label="GPU 优化")
    ax.set_yticks(y, [f"{m[0]}\n{m[3]}" for m in e_metrics])
    ax.invert_yaxis()
    ax.set_xlim(0, 2850)
    ax.set_xticks([0, 500, 1000, 1500, 2000, 2500])
    ax.set_xlabel("能量（mJ）")
    for yi, m in zip(y, e_metrics):
        ax.text(m[1] + 35, yi - h / 2, f"{m[1]:.1f}", va="center", ha="left", fontsize=SMALL, color=C["sub"])
        ax.text(m[2] + 35, yi + h / 2, f"{m[2]:.1f}", va="center", ha="left", fontsize=SMALL,
                color=C["gpu_opt"], fontweight="bold")
    open_axes(ax, "x")
    power_delta = (no["saif30_mw"] - nb["saif30_mw"]) / nb["saif30_mw"] * 100.0
    ax.text(0.975, 0.44,
            f"30-SAIF 均值 {nb['saif30_mw']:.2f} → {no['saif30_mw']:.2f} mW（+{power_delta:.2f}%）\n"
            f"网表未改动（{e18['dual_platform_scorecard']['gpu_sw_only']['die_area_mm2']} mm²）",
            transform=ax.transAxes, ha="right", va="center", fontsize=SMALL, color=C["sub"], linespacing=1.35)
    head(fig, ax, "(d)", "GPU NanoChat：能耗")

    save(fig, str(HERE / "fig06.png"))


# --------------------------------------------------------------------------
# Figure 10: 13 NanoChat sessions, E2E speedups
# --------------------------------------------------------------------------
def fig10():
    e2 = load("exp2_nano_llm.json")
    comps = e2["per_session_comparison"]
    bg = e2["modes"]["cpu_base_gate"]["sessions"]
    cg = e2["modes"]["cpu_cand_gate"]["sessions"]
    n = len(comps)

    fig = plt.figure(figsize=(6.5, 5.55))
    gs = fig.add_gridspec(1, 2, left=0.205, right=0.985, top=0.93, bottom=0.215,
                          wspace=0.30, width_ratios=[1.62, 1.0])
    # (a) stacked TTFT + decode bars ---------------------------------------
    ax = fig.add_subplot(gs[0, 0])
    y = np.arange(n)
    hb = 0.34
    for yi in y:
        # CPU base gate
        t = bg[yi]["ttft_ms"]
        d = bg[yi]["decode_ms"]
        ax.barh(yi - hb / 2, t, height=hb, color=lighten(C["cpu_base"], 0.48))
        ax.barh(yi - hb / 2, d, left=t, height=hb, color=C["cpu_base"])
        # CPU candidate gate
        t = cg[yi]["ttft_ms"]
        d = cg[yi]["decode_ms"]
        ax.barh(yi + hb / 2, t, height=hb, color=lighten(C["cpu_opt"], 0.48))
        ax.barh(yi + hb / 2, d, left=t, height=hb, color=C["cpu_opt"])
        red = (1 - cg[yi]["e2e_ms"] / bg[yi]["e2e_ms"]) * 100
        ax.text(cg[yi]["e2e_ms"] + 1.8, yi + hb / 2, f"{cg[yi]['e2e_ms']:.1f} ms（−{red:.1f}%）",
                va="center", ha="left", fontsize=SMALL, color=C["cpu_opt"], fontweight="bold")
    ylabels = [f"S{cp['session']:02d}  {cp['question']}" for cp in comps]
    ax.set_yticks(y, ylabels)
    ax.invert_yaxis()
    ax.set_xlim(0, 245)
    ax.set_xticks([0, 40, 80, 120, 160, 200])
    ax.set_xlabel("端到端时延（ms @ 100 MHz）")
    ax.tick_params(axis="y", pad=3)
    open_axes(ax, "x")
    handles = [
        Patch(facecolor=lighten(C["cpu_base"], 0.48), label="CPU 基线 · Prefill"),
        Patch(facecolor=C["cpu_base"], label="CPU 基线 · Decode"),
        Patch(facecolor=lighten(C["cpu_opt"], 0.48), label="CPU 候选 · Prefill"),
        Patch(facecolor=C["cpu_opt"], label="CPU 候选 · Decode"),
    ]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.155), ncol=2,
              fontsize=8.2, handlelength=1.1, columnspacing=0.8, handletextpad=0.5,
              borderaxespad=0.0, labelspacing=0.3)
    tot_base = sum(cp["cpu_base_gate_e2e_ms"] for cp in comps)
    tot_cand = sum(cp["cpu_cand_gate_e2e_ms"] for cp in comps)
    gm_cpu_ann = e2["headline"]["cpu_gate_e2e_geomean_speedup"]
    ax.text(0.985, 0.985, f"合计 {tot_base:.2f} → {tot_cand:.2f} ms\n几何平均 {gm_cpu_ann:.4f}×",
            transform=ax.transAxes, ha="right", va="top", fontsize=8, color=C["cpu_opt"],
            fontweight="bold", linespacing=1.35)
    head(fig, ax, "(a)", "CPU 门级逐会话时延：Prefill + Decode")

    # (b) per-session speedups --------------------------------------------
    ax = fig.add_subplot(gs[0, 1])
    sp_cpu = [cp["cpu_gate_e2e_speedup"] for cp in comps]
    sp_gpu = [cp["cpu_cand_vs_gpu_e2e_speedup"] for cp in comps]
    hb = 0.34
    ax.barh(y - hb / 2, sp_cpu, height=hb, color=C["cpu_opt"])
    ax.barh(y + hb / 2, sp_gpu, height=hb, color=C["gpu_opt"])
    gm_cpu = e2["headline"]["cpu_gate_e2e_geomean_speedup"]
    gm_gpu = math.exp(sum(math.log(v) for v in sp_gpu) / len(sp_gpu))
    ax.axvline(gm_cpu, color=C["cpu_opt"], lw=0.9, ls=(0, (3, 2)))
    ax.axvline(gm_gpu, color=C["gpu_opt"], lw=0.9, ls=(0, (3, 2)))
    for yi in y:
        ax.text(sp_cpu[yi] + 0.012, yi - hb / 2, f"{sp_cpu[yi]:.2f}×", va="center", ha="left",
                fontsize=SMALL, color=C["cpu_opt"])
        ax.text(sp_gpu[yi] + 0.012, yi + hb / 2, f"{sp_gpu[yi]:.2f}×", va="center", ha="left",
                fontsize=SMALL, color=C["gpu_opt"])
    ax.set_yticks(y, [])
    ax.invert_yaxis()
    ax.set_xlim(1.0, 2.18)
    ax.set_xticks([1.0, 1.2, 1.4, 1.6, 1.8, 2.0])
    ax.set_xlabel("加速比（×）")
    open_axes(ax, "x")
    ax.text(gm_cpu, 0.985, f"GM {gm_cpu:.2f}×", transform=ax.get_xaxis_transform(),
            ha="center", va="top", fontsize=8, color=C["cpu_opt"])
    ax.text(gm_gpu, 0.985, f"GM {gm_gpu:.2f}×", transform=ax.get_xaxis_transform(),
            ha="center", va="top", fontsize=8, color=C["gpu_opt"])
    ax.legend(handles=[Patch(color=C["cpu_opt"], label="CPU 候选 / CPU 基线"),
                       Patch(color=C["gpu_opt"], label="CPU 候选 / GPU 基线")],
              loc="upper center", bbox_to_anchor=(0.5, -0.155), ncol=1, fontsize=8.2,
              handlelength=1.1, borderaxespad=0.0, labelspacing=0.35)
    head(fig, ax, "(b)", "逐会话端到端加速比")

    save(fig, str(HERE / "fig10.png"))


# --------------------------------------------------------------------------
# Figure 11: LLM serving latency distributions and throughput
# --------------------------------------------------------------------------
def fig11():
    e2 = load("exp2_nano_llm.json")
    m_bg = e2["modes"]["cpu_base_gate"]
    m_cg = e2["modes"]["cpu_cand_gate"]
    m_gr = e2["gpu_rtl"]
    series = [
        ("CPU 基线", m_bg, C["cpu_base"]),
        ("CPU 候选", m_cg, C["cpu_opt"]),
        ("GPU RTL", m_gr, C["gpu_base"]),
    ]

    fig = plt.figure(figsize=(6.87, 5.5))
    gs = fig.add_gridspec(2, 2, left=0.115, right=0.975, top=0.865, bottom=0.115,
                          hspace=0.48, wspace=0.30, height_ratios=[1.0, 1.0])
    fig.legend(handles=[Patch(color=s[2], label=s[0]) for s in series],
               loc="upper center", bbox_to_anchor=(0.5, 0.995), ncol=3,
               fontsize=9, handlelength=1.25, columnspacing=2.0, frameon=False)
    metrics = [
        ("ttft_ms_dist", "(a)", "TTFT：首 token 延迟", "延迟（ms）", 80, [0, 20, 40, 60, 80], 1),
        ("tpot_ms_dist", "(b)", "TPOT：每 token 平均间隔", "延迟（ms）", 15.5, [0, 5, 10, 15], 2),
        ("itl_ms_dist", "(c)", "ITL：相邻 token 间隔", "延迟（ms）", 15.5, [0, 5, 10, 15], 2),
    ]
    xs = np.arange(3)
    for idx, (dk, lab, title, ylabel, ymax, yticks, fmt_dec) in enumerate(metrics):
        ax = fig.add_subplot(gs[idx // 2, idx % 2])
        vals = [s[1][dk] for s in series]
        p50 = np.array([v["p50"] for v in vals])
        p95 = np.array([v["p95"] for v in vals])
        for i, s in enumerate(series):
            col = s[2]
            ax.bar(i, p50[i], width=0.6, color=col)
            ax.errorbar(i, p50[i], yerr=[[0], [p95[i] - p50[i]]], fmt="none",
                        ecolor=C["ink"] if col != C["gpu_base"] else C["sub"],
                        elinewidth=1.0, capsize=3.0, capthick=1.0, zorder=4)
            tcol = "white" if col == C["cpu_opt"] else C["ink"]
            inside = p50[i] > ymax * 0.12
            ax.text(i, p50[i] * 0.5 if inside else p50[i] + ymax * 0.05,
                    f"{p50[i]:.{fmt_dec}f}", ha="center",
                    va="center" if inside else "bottom",
                    fontsize=SMALL, color=tcol if inside else C["ink"], fontweight="bold")
            ax.text(i, p95[i] + ymax * 0.025, f"{p95[i]:.{fmt_dec}f}", ha="center", va="bottom",
                    fontsize=8, color=C["sub"])
        ax.set_xlim(-0.55, 2.55)
        ax.set_ylim(0, ymax)
        ax.set_xticks(xs, ["CPU 基线", "CPU 候选", "GPU RTL"])
        ax.set_yticks(yticks)
        ax.set_ylabel(ylabel)
        open_axes(ax, "y")
        head(fig, ax, lab, title, dy=1.03, pad=5.0)
        if idx == 0:
            ax.text(0.02, 0.975, "柱：p50　须：p95", transform=ax.transAxes, ha="left", va="top",
                    fontsize=8, color=C["sub"])

    # (d) throughput (horizontal grouped bars) -----------------------------
    ax = fig.add_subplot(gs[1, 1])
    groups = [
        ("Prefill\np50", "prefill_tok_s_dist", 0),
        ("Decode\np50", "decode_tok_s_dist", 0),
        ("E2E\n含 EOS", "overall_output_tok_per_s_with_eos", 1),
        ("E2E\n去 EOS", "overall_output_tok_per_s_without_eos", 1),
    ]
    gy = np.arange(len(groups))
    bh = 0.24
    for i, s in enumerate(series):
        vals = []
        for gname, dk, dec in groups:
            raw = s[1][dk]
            vals.append(raw["p50"] if isinstance(raw, dict) else raw)
        ax.barh(gy + (i - 1) * bh, vals, height=bh, color=s[2])
        for yv, v, (_, _, dec) in zip(gy, vals, groups):
            ax.text(v + 6, yv + (i - 1) * bh, f"{v:.{dec}f}", va="center", ha="left",
                    fontsize=8, color=C["ink"])
    ax.set_yticks(gy, [g[0] for g in groups])
    ax.invert_yaxis()
    ax.set_xlim(0, 390)
    ax.set_xticks([0, 100, 200, 300])
    ax.set_xlabel("吞吐率（tokens/s）")
    open_axes(ax, "x")
    head(fig, ax, "(d)", "吞吐率：Prefill / Decode / E2E", dy=1.03, pad=5.0)

    save(fig, str(HERE / "fig11.png"))


# --------------------------------------------------------------------------
# Figure 12: sqrt5 timeline and hardware time vs simulation wall clock
# --------------------------------------------------------------------------
def fig12():
    e2 = load("exp2_nano_llm.json")
    gpu_sum = load_abs(DELIV / "gpu-p3-optimize" / "results" / "summary.json")
    sq = e2["sqrt5_aligned"]
    g5 = gpu_sum["nano_13"]["sqrt5"]

    rows = [
        ("CPU 候选门级", sq["cpu_cand_gate"], C["cpu_opt"], True, sq["cpu_cand_gate"]["wall_clock_5runs_s"]["median"]),
        ("CPU 候选 RTL", sq["cpu_cand_rtl"], C["cpu_opt"], True, sq["cpu_cand_rtl"]["wall_clock_5runs_s"]["median"]),
        ("CPU 基线门级", sq["cpu_base_gate"], C["cpu_base"], True, sq["cpu_base_gate"]["wall_clock_5runs_s"]["median"]),
        ("CPU 基线 RTL", sq["cpu_base_rtl"], C["cpu_base"], True, sq["cpu_base_rtl"]["wall_clock_5runs_s"]["median"]),
        ("GPU 优化 RTL", {"e2e_ms": g5["e2e_ms"], "ttft_ms": g5["ttft_ms"], "step_cumulative_ms": None},
         C["gpu_opt"], False, g5["wall_clock_runs_s"]["median"]),
        ("GPU 基线 RTL", sq["gpu_rtl"], C["gpu_base"], True, sq["gpu_rtl"]["wall_clock_5runs_s"]["median"]),
    ]

    fig = plt.figure(figsize=(6.5, 4.35))
    gs = fig.add_gridspec(1, 2, left=0.155, right=0.985, top=0.90, bottom=0.155,
                          wspace=0.28, width_ratios=[1.55, 1.0])

    # (a) token-level timeline --------------------------------------------
    ax = fig.add_subplot(gs[0, 0])
    y = np.arange(len(rows))
    hb = 0.5
    for yi, (name, d, col, has_steps, wall_s) in enumerate(rows):
        t = d["ttft_ms"]
        e2e = d["e2e_ms"]
        ax.barh(yi, t, height=hb, color=lighten(col, 0.45))
        ax.barh(yi, e2e - t, left=t, height=hb, color=col)
        if has_steps:
            for st in d["step_cumulative_ms"]:
                ax.plot([st, st], [yi - hb / 2, yi + hb / 2], color=C["ink"], lw=0.65, zorder=5)
        ax.text(e2e + 3.0, yi, f"{e2e:.1f} ms", va="center", ha="left", fontsize=8.5,
                color=C["ink"], fontweight="bold")
    ylabels_a = [r[0] if r[3] else f"{r[0]}\n（仅分段）" for r in rows]
    ax.set_yticks(y, ylabels_a)
    ax.invert_yaxis()
    ax.set_xlim(0, 265)
    ax.set_xticks([0, 50, 100, 150, 200, 250])
    ax.set_xlabel("芯片时间（ms @ 100 MHz）")
    open_axes(ax, "x")
    handles = [Patch(facecolor=lighten(C["cpu_base"], 0.55), label="Prefill（TTFT）"),
               Patch(facecolor=C["cpu_base"], label="Decode（10 步）"),
               Line2D([0], [0], color=C["ink"], lw=1.0, label="token 输出时刻")]
    ax.legend(handles=handles, loc="upper right", ncol=1, fontsize=8.2, handlelength=1.3,
              borderaxespad=0.3, labelspacing=0.25, framealpha=0.95, facecolor="white",
              edgecolor="none")
    n_out_tokens = len(sq["cpu_cand_gate"]["step_cumulative_ms"])
    head(fig, ax, "(a)", f"√5 输出时间轴（{n_out_tokens} 个 token）")

    # (b) hardware time vs wall clock -------------------------------------
    ax = fig.add_subplot(gs[0, 1])
    lmin, lmax = math.log10(0.06), math.log10(900.0)
    for yi, (name, d, col, has_steps, wall_s) in enumerate(rows):
        hw_s = d["e2e_ms"] / 1000.0
        ax.plot([hw_s, wall_s], [yi, yi], color=C["light"], lw=0.9, zorder=1)
        ax.plot([hw_s], [yi], "o", color=col, markersize=4.6, zorder=3)
        ax.plot([wall_s], [yi], "o", markerfacecolor="white", markeredgecolor=C["sub"], markersize=4.2,
                markeredgewidth=0.9, zorder=3)
        ax.text(hw_s * 1.18, yi - 0.27, f"{hw_s * 1000:.1f} ms", ha="left", va="bottom",
                fontsize=8, color=col if col != C["gpu_base"] else C["sub"])
        ax.text(wall_s, yi - 0.27, f"{wall_s:.1f} s", ha="center", va="bottom",
                fontsize=8, color=C["sub"])
    ax.set_xscale("log")
    ax.set_xlim(0.06, 900)
    ax.set_yticks(y, [])
    ax.invert_yaxis()
    ax.set_ylim(len(rows) - 0.4, -0.75)
    ax.set_xticks([0.1, 1, 10, 100], ["0.1", "1", "10", "100"])
    ax.set_xlabel("时间（秒，对数刻度）")
    open_axes(ax, "x")
    ax.set_yticks(y, [])
    # separation annotation on CPU candidate gate row
    hw_gate = sq["cpu_cand_gate"]["e2e_ms"] / 1000.0
    wall_gate = sq["cpu_cand_gate"]["wall_clock_5runs_s"]["median"]
    ratio_gate = wall_gate / hw_gate
    ax.text(3.0, 0.17, f"≈{round(ratio_gate, -1):,.0f}×", ha="center", va="center",
            fontsize=8, color=C["cpu_opt"], fontweight="bold")
    ax.legend(handles=[Line2D([0], [0], marker="o", color="none", markerfacecolor=C["cpu_opt"],
                              markeredgecolor="none", markersize=4.8, label="芯片时间"),
                       Line2D([0], [0], marker="o", color="none", markerfacecolor="white",
                              markeredgecolor=C["sub"], markersize=4.4, label="墙钟（5 次中位）")],
              loc="upper center", bbox_to_anchor=(0.5, -0.19), ncol=2, fontsize=8.2,
              handlelength=0.8, columnspacing=1.4, borderaxespad=0.0, frameon=False)
    head(fig, ax, "(b)", "芯片时间 vs 仿真墙钟")

    save(fig, str(HERE / "fig12.png"))


# --------------------------------------------------------------------------
# Figure 13: CPU and GPU 30-SAIF power breakdown
# --------------------------------------------------------------------------
def fig13():
    e4 = load("exp4_ppa_energy.json")
    e17 = load("exp17_hand_model_vs_sim.json")
    e18 = load("exp18_gpu_sw_opt.json")
    sc = e4["saif_comparison"]
    pw = e17["b1_3_power_acv2f"]
    cpu_c = pw["cpu_openroad_30saif_mw"]
    nb, no = e18["nano_comparison"]["gpu_base"], e18["nano_comparison"]["gpu_opt"]

    fig = plt.figure(figsize=(6.5, 3.95))
    gs = fig.add_gridspec(1, 2, left=0.20, right=0.99, top=0.885, bottom=0.165,
                          wspace=0.28, width_ratios=[1.36, 1.05])

    # (a) CPU candidate 30-SAIF composition + hand model -------------------
    ax = fig.add_subplot(gs[0, 0])
    y = np.array([1.0, 0.0])
    hb = 0.46
    internal = cpu_c["internal"]
    switching = cpu_c["switching"]
    leakage = cpu_c["leakage"]
    total = cpu_c["total"]
    ax.barh(y[0], internal, height=hb, color=C["cpu_opt"])
    ax.barh(y[0], switching, left=internal, height=hb, color=C["amber"])
    ax.barh(y[0], total - internal - switching, left=internal + switching, height=hb, color=C["light"])
    hand = pw["cpu_hand_total_sw_mw"]
    ax.barh(y[1], hand, height=hb, color=C["amber"])
    # labels above the main bar
    ax.text(internal / 2, y[0] + hb / 2 + 0.07, f"Cell Internal\n{internal:.2f} mW（{internal / total * 100:.1f}%）",
            ha="center", va="bottom", fontsize=8, color=C["ink"], linespacing=1.25)
    ax.text(internal + switching / 2 + 0.02, y[0] + hb / 2 + 0.07, f"Switching\n{switching:.2f} mW",
            ha="center", va="bottom", fontsize=8, color=C["ink"], linespacing=1.25)
    # totals at bar ends
    ax.text(total + 3, y[0], f"{total:.2f} mW", ha="left", va="center", fontsize=8.5,
            color=C["ink"], fontweight="bold")
    ax.text(hand + 3, y[1], f"{hand:.2f} mW", ha="left", va="center", fontsize=8.5,
            color=C["ink"], fontweight="bold")
    ax.text(hand + 8, y[1] + hb / 2 + 0.09, f"较 Switching +{pw['cpu_sw_err_pct']:.1f}%", ha="left",
            va="bottom", fontsize=8, color=C["amber"], fontweight="bold")
    ax.set_yticks(y, [f"30-SAIF 实测\n（含漏电 {leakage:.2f} mW）", "αCV²f 手算\n（仅外部开关）"])
    ax.set_xlim(0, 265)
    ax.set_ylim(-0.7, 1.85)
    ax.set_xticks([0, 50, 100, 150, 200, 250])
    ax.set_xlabel("功耗（mW @ 100 MHz）")
    open_axes(ax, "x")
    head(fig, ax, "(a)", "CPU 候选 30-SAIF：功耗构成与手算对照", dy=1.045)

    # (b) same-basis 30-SAIF means across variants -------------------------
    ax = fig.add_subplot(gs[0, 1])
    names = ["CPU\n基线", "CPU\n候选", "GPU\n基线", "GPU\n优化"]
    vals = [sc["cpu_base_saif_mean_mw"], sc["cpu_cand_30_saif_mean_mw"],
            nb["saif30_mw"], no["saif30_mw"]]
    cols = [C["cpu_base"], C["cpu_opt"], C["gpu_base"], C["gpu_opt"]]
    x = np.arange(4)
    ax.bar(x, vals, width=0.62, color=cols)
    ax.set_xticks(x, names)
    ax.set_ylim(0, 2050)
    ax.set_yticks([0, 500, 1000, 1500, 2000])
    ax.set_ylabel("30-SAIF 平均功耗（mW）")
    for xi, v in zip(x, vals):
        ax.text(xi, v + 30, f"{v:.2f}", ha="center", va="bottom", fontsize=8, color=C["ink"],
                fontweight="bold")
    ax.text(1, vals[1] + 230, f"+{(vals[1] / vals[0] - 1) * 100:.1f}%", ha="center", va="bottom",
            fontsize=8.5, color=C["cpu_opt"], fontweight="bold")
    ax.text(3, vals[3] + 190, f"+{(vals[3] / vals[2] - 1) * 100:.2f}%", ha="center", va="bottom",
            fontsize=8.5, color=C["gpu_opt"], fontweight="bold")
    open_axes(ax, "y")
    ax.text(0.025, 0.985,
            f"30 窗口范围\nCPU 候选 {sc['cpu_cand_30_saif_range_mw'][0]:.0f}–{sc['cpu_cand_30_saif_range_mw'][1]:.0f} mW\n"
            f"GPU 基线 {sc['gpu_30_saif_range_mw'][0]:.2f}–{sc['gpu_30_saif_range_mw'][1]:.2f} mW",
            transform=ax.transAxes, ha="left", va="top", fontsize=8, color=C["sub"], linespacing=1.35)
    head(fig, ax, "(b)", "30-SAIF 平均功耗（同口径）", dy=1.045)

    save(fig, str(HERE / "fig13.png"))


if __name__ == "__main__":
    fig06()
    fig10()
    fig11()
    fig12()
    fig13()
    print("done")
