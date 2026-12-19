#!/usr/bin/env python3
"""Native rebuild of report figures 14, 15, 16, 18, 19 (group-d).

All values are read from the project's experiment JSON files; no old figure
bitmap is used. Shared style: report/native/plot_style.py.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "report" / ".figdeps"))
sys.path.insert(0, str(ROOT / "report" / "native"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import NullLocator

from plot_style import apply_style, C, style_axes, save, panel_label

EXP = ROOT / "visualizations" / "experiments"
OUT = Path(__file__).resolve().parent


def load(name: str) -> dict:
    return json.loads((EXP / name).read_text())


def panel_title(ax, text: str) -> None:
    ax.set_title(text, loc="left", fontsize=9.5, pad=7, color=C["ink"])


def finish_ticks(ax, labelsize: float = 8.5) -> None:
    ax.tick_params(axis="both", labelsize=labelsize)


def fmt_minus(v: float, nd: int = 3) -> str:
    s = f"{v:+.{nd}f}"
    return s.replace("-", "−")


# ---------------------------------------------------------------------------
# Figure 14  (old fig36_hand_models_vs_eda.png)
# ---------------------------------------------------------------------------
def make_fig14() -> None:
    e17 = load("exp17_hand_model_vs_sim.json")
    le = e17["b1_1_logical_effort"]
    elm = e17["b1_2_elmore_wire"]
    pwr = e17["b1_3_power_acv2f"]
    tim = e17["b3_1_timing_equations"]

    fig, axs = plt.subplots(2, 2, figsize=(6.5, 6.7), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.04, h_pad=0.05, wspace=0.11, hspace=0.06)

    # -- (a) Logical Effort: per-stage hand vs OpenSTA parity -----------------
    ax = axs[0, 0]
    st = le["stages"]
    xh = np.array([s["opensta_gate_ns"] for s in st])
    yh = np.array([s["hand_le_ns"] for s in st])
    ax.plot([0, 2.05], [0, 2.05], color=C["light"], lw=1.0, ls=(0, (4, 3)), zorder=1)
    ax.scatter(xh, yh, s=24, color=C["cpu_opt"], edgecolors="white", linewidths=0.5, zorder=3)
    st10 = st[9]
    st27 = st[26]
    ax.scatter([st10["opensta_gate_ns"]], [st10["hand_le_ns"]], s=78,
               facecolor=C["amber"], edgecolors=C["ink"], linewidths=0.6, zorder=5)
    ax.scatter([st27["opensta_gate_ns"]], [st27["hand_le_ns"]], s=56,
               facecolor=C["amber"], edgecolors=C["ink"], linewidths=0.6, zorder=5)
    ax.annotate("第 10 级 mux4_2\n1.92 vs 0.71 ns",
                xy=(st10["opensta_gate_ns"], st10["hand_le_ns"]),
                xytext=(1.30, 0.92), fontsize=8.0, color=C["ink"], ha="left", va="center",
                arrowprops=dict(arrowstyle="-", color=C["sub"], lw=0.7, shrinkA=0, shrinkB=3))
    ax.text(st27["opensta_gate_ns"] + 0.04, st27["hand_le_ns"] - 0.03, "27",
            fontsize=8.0, color=C["sub"], ha="left", va="top")
    ax.text(0.98, 0.04,
            "35 级合计 9.408 vs 8.206 ns\n（+14.6%）；逐级 MAPE 43.7%",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=8.0, color=C["sub"])
    ax.text(1.62, 1.80, "y = x", fontsize=8.0, color=C["light"], ha="right", va="bottom")
    ax.set_xlim(0, 2.05)
    ax.set_ylim(0, 2.05)
    ax.set_xticks([0, 0.5, 1.0, 1.5, 2.0])
    ax.set_yticks([0, 0.5, 1.0, 1.5, 2.0])
    ax.set_xlabel("OpenSTA 门延迟（ns）")
    ax.set_ylabel("手算门延迟（ns）")
    style_axes(ax, grid="both")
    finish_ticks(ax)
    panel_title(ax, "逻辑努力：35 级手算 vs OpenSTA")
    panel_label(fig, ax, "(a)", dx=-0.045, dy=1.0)

    # -- (b) Elmore: 5 real nets, 4 estimates ---------------------------------
    ax = axs[0, 1]
    nets = elm["nets"]
    ypos = np.arange(len(nets))[::-1]
    methods = [
        ("elmore_tau_ns", C["cpu_opt"], "o", "Elmore τ_D", 6.2),
        ("elmore_50pct_step_ns", C["gpu_opt"], "^", "0.693τ_D", 6.0),
        ("lumped_05rc_ns", C["amber"], "s", "0.5RC", 5.6),
        ("opensta_wire_ns", C["ink"], "|", "OpenSTA", 11.0),
    ]
    for yi, n in zip(ypos, nets):
        vals = [n[k] for k, *_ in methods]
        ax.plot([min(vals), max(vals)], [yi, yi], color=C["border"], lw=1.2, zorder=1)
    for key, col, mk, lab, ms in methods:
        ax.plot([n[key] for n in nets], ypos, linestyle="none", marker=mk, markersize=ms,
                color=col, markeredgecolor="white" if mk != "|" else col,
                markeredgewidth=0.5 if mk != "|" else 1.5, label=lab, zorder=3)
    ax.set_yticks(ypos, [n["label"].split(" -> ")[0] for n in nets], fontsize=8.5)
    ax.set_xlim(0, 0.305)
    ax.set_ylim(-0.65, len(nets) - 0.35)
    ax.set_xticks([0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30])
    ax.set_xlabel("互连延迟（ns）")
    style_axes(ax, grid="x")
    finish_ticks(ax)
    ax.tick_params(axis="y", length=0)
    ax.legend(loc="lower right", ncol=2, fontsize=8.0, handletextpad=0.3,
              columnspacing=0.8, borderaxespad=0.2, labelspacing=0.25)
    panel_title(ax, "Elmore：5 条实测线网")
    panel_label(fig, ax, "(b)", dx=-0.045, dy=1.0)

    # -- (c) Power: alpha*C*V^2*f vs EDA switching/internal -------------------
    ax = axs[1, 0]
    cpu_saif = pwr["cpu_openroad_30saif_mw"]
    gpu_vec = pwr["gpu_openroad_vectorless_mw"]
    bars = [
        ("CPU\n手算", [pwr["cpu_hand_total_sw_mw"], 0.0, 0.0]),
        ("CPU\n30-SAIF", [cpu_saif["switching"], cpu_saif["internal"], cpu_saif["leakage"]]),
        ("GPU\n手算", [pwr["gpu_hand_total_sw_mw"], 0.0, 0.0]),
        ("GPU\nOR 无向量", [gpu_vec["switching"], gpu_vec["internal"], gpu_vec["leakage"]]),
    ]
    xs = np.arange(len(bars))
    cols = [C["cpu_opt"], C["cpu_lt"], C["amber"]]
    bottom = np.zeros(len(bars))
    for j, col in enumerate(cols):
        vals = np.array([b[1][j] for b in bars])
        ax.bar(xs, vals, bottom=bottom, width=0.58, color=col, edgecolor="white", linewidth=0.5)
        bottom += vals
    for x, b, tot in zip(xs, bars, bottom):
        ax.text(x, tot + 28, f"{tot:.1f}", ha="center", va="bottom", fontsize=8.5, color=C["ink"], fontweight="bold")
    for x, b in zip(xs, bars):
        if b[1][1] > 0:
            ax.text(x, b[1][0] + b[1][1] / 2, f"{b[1][1] / sum(b[1]) * 100:.1f}%",
                    ha="center", va="center", fontsize=8.5, color=C["ink"], fontweight="bold")
    ax.set_xticks(xs, [b[0] for b in bars], fontsize=8.5)
    ax.set_ylim(0, 1550)
    ax.set_yticks([0, 400, 800, 1200])
    ax.set_ylabel("功耗（mW）")
    style_axes(ax, grid="y")
    finish_ticks(ax)
    handles = [Patch(facecolor=C["cpu_opt"], label="Switching（手算仅此项）"),
               Patch(facecolor=C["cpu_lt"], label="Internal（单元内部）"),
               Patch(facecolor=C["amber"], label="Leakage（漏电）")]
    ax.legend(handles=handles, loc="upper left", fontsize=8.0, handlelength=1.0,
              handletextpad=0.4, borderaxespad=0.2, labelspacing=0.25)
    panel_title(ax, "功耗：αCV²f 手算 vs EDA 拆分")
    panel_label(fig, ax, "(c)", dx=-0.045, dy=1.0)

    # -- (d) Timing slack: OpenSTA and PrimeTime TT --------------------------
    ax = axs[1, 1]
    cs = tim["cpu_setup_opensta"]
    ch = tim["cpu_hold_opensta"]
    gs_o = tim["gpu_setup_opensta_wns_ns"]
    gh_o = tim["gpu_hold_opensta_wns_ns"]
    gs_p = tim["gpu_setup_pt_tt"]["slack_ns"]
    gh_p = tim["gpu_hold_pt_tt"]["slack_ns"]
    rows = [("CPU Setup", cs["slack_ns"]), ("CPU Hold", ch["slack_ns"]),
            ("GPU Setup", gs_o), ("GPU Hold", gh_o)]
    yp = np.arange(len(rows))[::-1]
    ax.axvline(0, color=C["sub"], lw=0.9, zorder=1)
    ax.plot([r[1] for r in rows], yp, linestyle="none", marker="o", markersize=6.2,
            color=C["gpu_opt"], markeredgecolor="white", markeredgewidth=0.5, label="OpenSTA", zorder=4)
    ax.plot([gs_p, gh_p], [yp[2], yp[3]], linestyle="none", marker="D", markersize=5.6,
            color=C["amber"], markeredgecolor="white", markeredgewidth=0.5, label="PrimeTime", zorder=5)
    for (name, v), y in zip(rows, yp):
        ax.text(v + 0.017, y + 0.20, f"{v:+.3f}", fontsize=8.0, color=C["gpu_opt"], ha="left", va="bottom")
    for v, y in ((gs_p, yp[2]), (gh_p, yp[3])):
        ax.text(v - 0.017, y - 0.24, f"{v:+.3f}", fontsize=8.0, color=C["amber"], ha="right", va="top")
    ax.set_yticks(yp, [r[0] for r in rows], fontsize=8.5)
    ax.set_xlim(-0.27, 0.40)
    ax.set_ylim(-0.65, len(rows) - 0.35)
    ax.set_xticks([-0.2, 0, 0.2, 0.4])
    ax.set_xlabel("Setup / Hold 裕量（ns）")
    style_axes(ax, grid="x")
    finish_ticks(ax)
    ax.tick_params(axis="y", length=0)
    ax.legend(loc="upper left", fontsize=8.0, handletextpad=0.4, borderaxespad=0.2, labelspacing=0.25)
    panel_title(ax, "时序裕量：OpenSTA 与 PrimeTime TT")
    panel_label(fig, ax, "(d)", dx=-0.045, dy=1.0)

    save(fig, str(OUT / "fig14.png"))


# ---------------------------------------------------------------------------
# Figure 15  (old fig32_rv32im_instruction_dna.png)
# ---------------------------------------------------------------------------
DNA_CATS = [
    ("soft_fp_lut", "软浮点 LUT", C["red"]),
    ("stall_bubble", "流水线停顿/缓存缺失", C["light"]),
    ("int_alu", "整型 ALU/移位", C["cpu_base"]),
    ("load_store", "Load/Store", C["amber"]),
    ("branch_jump", "分支/跳转", C["gpu_opt"]),
    ("rv32m_muldiv", "mul/div", C["gpu_base"]),
    ("dot16_mmio", "dot16 MMIO", C["cpu_opt"]),
]
DNA_LABEL_COL = {
    "soft_fp_lut": "white", "stall_bubble": C["ink"], "int_alu": "white",
    "load_store": C["ink"], "branch_jump": "white", "rv32m_muldiv": C["ink"],
    "dot16_mmio": "white",
}


def make_fig15() -> None:
    e14 = load("exp14_inst_dna_and_scaling.json")
    a0 = e14["dna_a0_baseline_p3"]
    a4 = e14["dna_a4_candidate_p3"]

    fig = plt.figure(figsize=(6.5, 5.1), layout="constrained")
    gs = fig.add_gridspec(3, 1, height_ratios=[1.0, 1.2, 1.2], hspace=0.05)
    fig.get_layout_engine().set(w_pad=0.04, h_pad=0.04)

    # -- (a) P3 total cycle composition, 330 cases ----------------------------
    axa = fig.add_subplot(gs[0])
    for yi, d in ((1, a0), (0, a4)):
        left = 0.0
        for key, _lab, col in DNA_CATS:
            val = d["pct_by_cat"][key]
            if val <= 0:
                continue
            axa.barh(yi, val, left=left, height=0.55, color=col, edgecolor="white", linewidth=0.6)
            if val >= 7.0:
                axa.text(left + val / 2, yi, f"{val:.1f}%", ha="center", va="center",
                         fontsize=8.0, color=DNA_LABEL_COL[key], fontweight="bold")
            left += val
    axa.set_yticks([1, 0], ["A0 基线\n25.28M 拍", "A4 候选\n5.00M 拍"], fontsize=8.5)
    axa.set_xlim(0, 100)
    axa.set_ylim(-0.55, 1.55)
    axa.set_xticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100%"])
    axa.set_xlabel("占 P3 总周期比例（%）")
    style_axes(axa, grid="x")
    finish_ticks(axa)
    axa.tick_params(axis="y", length=0)
    panel_title(axa, "330 题 P3 周期构成")
    panel_label(fig, axa, "(a)", dx=-0.045, dy=1.0)

    # -- (b) Case #670, 64 equal-cycle slices --------------------------------
    labels = [lab for _k, lab, _c in DNA_CATS]
    colors = [col for _k, _lab, col in DNA_CATS]
    keys = [k for k, _lab, _c in DNA_CATS]
    for ri, (d, ttl) in enumerate(((a0, "Case #670：A0 基线 104,242 拍"), (a4, "A4 候选 19,261 拍"))):
        ax = fig.add_subplot(gs[1 + ri])
        bins = np.array(d["barcode64_case670"], dtype=float)
        counts = bins[:, 1:]
        tot = counts.sum(axis=1, keepdims=True)
        shares = counts / tot * 100.0
        x = np.arange(1, 65)
        bottom = np.zeros(64)
        for j, key in enumerate(keys):
            ax.bar(x, shares[:, j], bottom=bottom, width=1.0, color=colors[j], linewidth=0)
            bottom += shares[:, j]
        ax.set_xlim(0.5, 64.5)
        ax.set_ylim(0, 100)
        ax.set_yticks([0, 50, 100])
        ax.set_ylabel("占比（%）", fontsize=9.5)
        if ri == 1:
            ax.set_xticks([0.5, 16.5, 32.5, 48.5, 64.5], ["0", "25", "50", "75", "100%"])
            ax.set_xlabel("执行进度（64 个等周期切片，%）")
        else:
            ax.set_xticks([])
            ax.tick_params(axis="x", length=0)
        style_axes(ax, grid="y")
        finish_ticks(ax)
        ax.set_title(ttl, loc="left", fontsize=9.5, pad=5, color=C["ink"])
        if ri == 0:
            panel_label(fig, ax, "(b)", dx=-0.045, dy=1.0)

    handles = [Patch(facecolor=col, label=lab) for _k, lab, col in DNA_CATS]
    fig.legend(handles=handles, loc="outside lower center", ncol=4, fontsize=8.0,
               handlelength=1.0, handletextpad=0.4, columnspacing=1.0, labelspacing=0.35)
    save(fig, str(OUT / "fig15.png"))


# ---------------------------------------------------------------------------
# Figure 16  (old fig09_cpi_traffic_roofline.png)
# ---------------------------------------------------------------------------
def make_fig16() -> None:
    e3 = load("exp3_arch_ablation.json")
    dec = e3["cpi_bus_decomposition"]
    ov = dec["overall"]
    p3 = dec["by_operator"]["p3"]
    ols = e3["analytical_cycle_model_gate"]["candidate"]
    rpts = e3["roofline_points"]
    ceil = e3["roofline_ceilings_100mhz"]

    fig = plt.figure(figsize=(6.5, 6.3), layout="constrained")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.42])
    fig.get_layout_engine().set(w_pad=0.04, h_pad=0.05, wspace=0.06, hspace=0.06)

    # -- (a) Attribution of cycle reduction + bus-byte reduction --------------
    ax = fig.add_subplot(gs[0, 0])
    vals = [ov["instr_share_pct"], ov["cpi_share_pct"], ov["bus_reduction_pct"], p3["bus_reduction_pct"]]
    xl = ["指令数\n降幅占比", "CPI\n降幅占比", "I+D 总线\n字节降幅", "P3 总线\n字节降幅"]
    xs = np.arange(4)
    ax.bar(xs, vals, width=0.58, color=C["cpu_opt"], edgecolor="white", linewidth=0.5)
    for x, v in zip(xs, vals):
        ax.text(x, v + 2.0, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.5, color=C["ink"], fontweight="bold")
    ax.set_xticks(xs, xl, fontsize=8.5)
    ax.set_ylim(0, 108)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_ylabel("比例（%）")
    style_axes(ax, grid="y")
    finish_ticks(ax)
    panel_title(ax, "A0→A4：周期与总线降幅")
    panel_label(fig, ax, "(a)", dx=-0.045, dy=1.0)

    # -- (b) OLS 80/20 holdout MAPE ------------------------------------------
    ax = fig.add_subplot(gs[0, 1])
    ops = ["p1", "p2", "p3"]
    mape = [ols[o]["holdout_mape_pct"] for o in ops]
    r2 = [ols[o]["holdout_r2"] for o in ops]
    xs = np.arange(3)
    ax.bar(xs, mape, width=0.52, color=C["cpu_opt"], edgecolor="white", linewidth=0.5)
    for x, v in zip(xs, mape):
        ax.text(x, v + 0.10, f"{v:.2f}%", ha="center", va="bottom", fontsize=8.5, color=C["ink"], fontweight="bold")
    ax.set_xticks(xs, [f"{o.upper()}\nR²={r:.4f}" for o, r in zip(ops, r2)], fontsize=8.5)
    ax.set_ylim(0, 3.9)
    ax.set_yticks([0, 1, 2, 3])
    ax.set_ylabel("80/20 留出 MAPE（%）")
    style_axes(ax, grid="y")
    finish_ticks(ax)
    panel_title(ax, "OLS 留出预测误差")
    panel_label(fig, ax, "(b)", dx=-0.045, dy=1.0)

    # -- (c) Roofline --------------------------------------------------------
    ax = fig.add_subplot(gs[1, :])
    ax.set_xscale("log")
    ax.set_yscale("log")
    # bus ceiling: 4 bytes/cycle
    xb = np.array([0.0035, 1.0])
    ax.plot(xb, 4.0 * xb, color=C["sub"], lw=1.0, ls=(0, (5, 3)), zorder=1)
    ax.axhline(ceil["cpu_scalar_peak_ops_per_cyc"], color=C["cpu_base"], lw=1.0, ls=(0, (3, 3)), zorder=1)
    ax.axhline(ceil["cpu_dot16_peak_ops_per_cyc"], color=C["cpu_opt"], lw=1.2, zorder=1)
    ax.text(0.93, 17.5, "dot16 峰值 16", ha="right", va="bottom", fontsize=8.0, color=C["cpu_opt"])
    ax.text(0.93, 1.12, "标量 1", ha="right", va="bottom", fontsize=8.0, color=C["sub"])
    ax.text(0.42, 4.30, "总线带宽 4 B/拍", ha="left", va="bottom", fontsize=8.0, color=C["sub"], rotation=0)

    plat_style = {
        "CPU Baseline (Gate)": (C["cpu_base"], "CPU 基线"),
        "CPU Candidate v5 (Gate)": (C["cpu_opt"], "CPU 候选 v5"),
        "GPU Baseline (RTL)": (C["gpu_opt"], "GPU 基线"),
    }
    pts = {}
    for pt in rpts:
        col, lab = plat_style[pt["platform"]]
        x, y = pt["measured_oi_ops_per_bus_byte"], pt["ops_per_cycle"]
        is_p3 = pt["operator"] == "P3"
        ax.scatter([x], [y], s=42 if is_p3 else 20, color=col, edgecolors="white" if is_p3 else "none",
                   linewidths=0.6, zorder=4 if is_p3 else 3)
        pts[(pt["platform"], pt["operator"])] = (x, y)
    # labels for P3 only (P1/P2 are the small dots)
    ax.annotate("P3", xy=pts[("CPU Baseline (Gate)", "P3")], xytext=(-12, 6), textcoords="offset points",
                fontsize=8.5, color=C["cpu_base"], fontweight="bold", ha="right")
    ax.annotate("P3", xy=pts[("CPU Candidate v5 (Gate)", "P3")], xytext=(-8, 9), textcoords="offset points",
                fontsize=8.5, color=C["cpu_opt"], fontweight="bold", ha="right")
    ax.annotate("P3", xy=pts[("GPU Baseline (RTL)", "P3")], xytext=(-8, -11), textcoords="offset points",
                fontsize=8.5, color=C["gpu_opt"], fontweight="bold", ha="right")
    ax.annotate("", xy=pts[("CPU Candidate v5 (Gate)", "P3")], xytext=pts[("CPU Baseline (Gate)", "P3")],
                arrowprops=dict(arrowstyle="-|>", color=C["cpu_opt"], lw=1.3, shrinkA=4, shrinkB=5,
                                mutation_scale=10), zorder=2)
    b = pts[("CPU Baseline (Gate)", "P3")]
    c = pts[("CPU Candidate v5 (Gate)", "P3")]
    ax.text(0.150, 0.0115,
            f"P3 基线→候选\n吞吐 ×{c[1] / b[1]:.1f}，算术强度 ×{c[0] / b[0]:.1f}",
            fontsize=8.5, color=C["cpu_opt"], ha="left", va="center")
    # legend (platforms + small dot note)
    handles = [plt.Line2D([], [], marker="o", linestyle="none", markersize=5.5, markerfacecolor=col,
                          markeredgecolor="white", label=lab) for col, lab in plat_style.values()]
    handles.append(plt.Line2D([], [], marker="o", linestyle="none", markersize=3.2,
                              markerfacecolor=C["sub"], label="小点：P1/P2"))
    ax.legend(handles=handles, loc="lower right", ncol=2, fontsize=8.0, handletextpad=0.4,
              columnspacing=1.0, borderaxespad=0.3, labelspacing=0.25)
    ax.set_xlim(0.003, 1.0)
    ax.set_ylim(0.001, 30.0)
    ax.set_xticks([0.003, 0.01, 0.03, 0.1, 0.3, 1.0], ["0.003", "0.01", "0.03", "0.1", "0.3", "1"])
    ax.set_yticks([0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1, 3, 10],
                  ["0.001", "0.003", "0.01", "0.03", "0.1", "0.3", "1", "3", "10"])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set_xlabel("实测总线算术强度（Ops / 总线字节，对数）")
    ax.set_ylabel("有效吞吐（Ops / 拍，对数）")
    style_axes(ax, grid="both")
    finish_ticks(ax)
    panel_title(ax, "Roofline：算术强度与有效吞吐")
    panel_label(fig, ax, "(c)", dx=-0.03, dy=1.0)

    save(fig, str(OUT / "fig16.png"))


# ---------------------------------------------------------------------------
# Figure 18  (old fig26_sdf_timing_verification.png)
# ---------------------------------------------------------------------------
def make_fig18() -> None:
    e9 = load("exp9_sdf_timing_sim.json")
    fs = e9["full_chip_sdf"]
    cs = e9["postroute_dot4_cone_sim"]
    iop, ic = fs["iopath"], fs["interconnect"]

    fig, axs = plt.subplots(1, 2, figsize=(6.5, 3.55), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.04, h_pad=0.04, wspace=0.07)

    # -- (a) full-chip SDF delay histograms -----------------------------------
    ax = axs[0]
    edges = np.array(iop["hist_edges_ns"])
    centers = (edges[:-1] + edges[1:]) / 2
    w = (edges[1] - edges[0]) * 0.40
    p_i = np.array(iop["hist_counts"]) / sum(iop["hist_counts"]) * 100
    p_c = np.array(ic["hist_counts"]) / sum(ic["hist_counts"]) * 100
    ax.bar(centers - w / 2, p_i, width=w, color=C["cpu_base"],
           label=f"单元 IOPATH（{iop['count']:,}）")
    ax.bar(centers + w / 2, p_c, width=w, color=C["cpu_opt"],
           label=f"RC 线网（{ic['count']:,}）")
    ax.set_yscale("log")
    ax.set_ylim(0.0008, 250)
    ax.set_yticks([0.001, 0.01, 0.1, 1, 10, 100], ["0.001%", "0.01%", "0.1%", "1%", "10%", "100%"])
    ax.set_xlim(0, 0.6)
    ax.set_xticks([0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
    ax.set_xlabel("单段延迟（ns；0.60 ns 截断）")
    ax.set_ylabel("弧段数量占比（%，对数）")
    style_axes(ax, grid="y")
    finish_ticks(ax)
    ax.legend(loc="upper right", fontsize=8.0, handletextpad=0.4, borderaxespad=0.2, labelspacing=0.25)
    panel_title(ax, f"全芯片 SDF 延迟分布（{fs['sdf_cell_blocks']:,} 单元）")
    panel_label(fig, ax, "(a)", dx=-0.055, dy=1.0)

    # -- (b) 200-vector SDF-annotated p3_dot4 gate sim ------------------------
    ax = axs[1]
    sd = cs["settling_delay_ns"]
    delays = np.array(sd["all_delays_ns"])
    x = np.arange(len(delays))
    ax.scatter(x, delays, s=16, color=C["gpu_opt"], alpha=0.85, edgecolors="none", zorder=3)
    ax.axhline(cs["target_period_ns"], color=C["red"], lw=1.1, ls=(0, (5, 3)), zorder=1)
    ax.axhline(sd["max"], color=C["amber"], lw=1.0, ls=(0, (2, 2)), zorder=1)
    ax.text(198, cs["target_period_ns"] + 0.35, "100 MHz 上限 10.0 ns",
            ha="right", va="bottom", fontsize=8.0, color=C["red"])
    ax.text(2, sd["max"] + 0.45, f"max {sd['max']:.3f} ns（裕量 {cs['target_period_ns'] - sd['max']:.3f} ns）",
            ha="left", va="bottom", fontsize=8.0, color=C["sub"])
    ax.text(2, 11.45, "200/200 一致；0 X/Z 传播", ha="left", va="top", fontsize=8.5, color=C["ink"], fontweight="bold")
    ax.set_xlim(-4, 203)
    ax.set_ylim(0, 12.0)
    ax.set_xticks([0, 50, 100, 150, 200])
    ax.set_yticks([0, 2, 4, 6, 8, 10])
    ax.set_xlabel("测试向量序号（0–199）")
    ax.set_ylabel("输出稳定时间（ns）")
    style_axes(ax, grid="y")
    finish_ticks(ax)
    panel_title(ax, f"p3_dot4 SDF 反标（{cs['extracted_cells']:,} 单元）")
    panel_label(fig, ax, "(b)", dx=-0.055, dy=1.0)

    save(fig, str(OUT / "fig18.png"))


# ---------------------------------------------------------------------------
# Figure 19  (old fig33_hidden_dim_scaling_dcache.png)
# ---------------------------------------------------------------------------
def make_fig19() -> None:
    e14 = load("exp14_inst_dna_and_scaling.json")
    sc = e14["scaling_law"]["series"]
    knee = e14["scaling_law"]["dcache_knee_dim"]
    dims = np.array([r["dim"] for r in sc])

    fig, axs = plt.subplots(1, 2, figsize=(6.5, 3.55), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.04, h_pad=0.04, wspace=0.07)

    # -- (a) speedups vs hidden dimension ------------------------------------
    ax = axs[0]
    ax.set_xscale("log", base=2)
    ax.axvspan(knee, 300, color=C["amber_lt"], alpha=0.55, zorder=0, lw=0)
    ax.axvline(knee, color=C["red"], lw=1.0, ls=(0, (4, 3)), zorder=1)
    series = [
        ("speedup_dot16_over_base", C["cpu_opt"], "o", "SW+dot16 vs FP32"),
        ("dot16_marginal_over_sw", C["gpu_opt"], "s", "dot16 相对纯 SW"),
        ("speedup_sw_over_base", C["cpu_base"], "^", "纯 SW vs FP32"),
    ]
    for key, col, mk, lab in series:
        vals = np.array([r[key] for r in sc])
        ax.plot(dims, vals, color=col, lw=1.6, marker=mk, markersize=3.8,
                markeredgecolor="white", markeredgewidth=0.4, label=lab, zorder=3)
    dmap = {r["dim"]: r for r in sc}
    ax.text(16 * 1.06, dmap[16]["speedup_dot16_over_base"] + 0.40, "9.51", fontsize=8.0, color=C["cpu_opt"], ha="left")
    ax.text(256 * 0.94, dmap[256]["speedup_dot16_over_base"] + 0.40, "4.94", fontsize=8.0, color=C["cpu_opt"], ha="right")
    ax.text(16 * 1.06, dmap[16]["dot16_marginal_over_sw"] - 0.85, "3.06", fontsize=8.0, color=C["gpu_opt"], ha="left")
    ax.text(256 * 0.94, dmap[256]["dot16_marginal_over_sw"] - 0.62, "4.32", fontsize=8.0, color=C["gpu_opt"], ha="right")
    ax.text(knee * 1.12, 0.42, "4 KiB D-Cache 溢出区", fontsize=8.0, color=C["red"], ha="left", va="bottom")
    ax.set_xlim(14, 300)
    ax.set_ylim(0, 10.8)
    ax.set_xticks([16, 32, 64, 128, 256], ["16", "32", "64", "128", "256"])
    ax.set_xticks([48, 96, 192], minor=True)
    ax.set_yticks([0, 2, 4, 6, 8, 10])
    ax.set_xlabel("隐藏维度 d（对数轴）")
    ax.set_ylabel("加速比（×）")
    style_axes(ax, grid="y")
    finish_ticks(ax)
    ax.legend(loc="upper right", fontsize=8.0, handlelength=1.4, borderaxespad=0.15, labelspacing=0.25)
    panel_title(ax, "隐藏维度 d 扫描：加速比")
    panel_label(fig, ax, "(a)", dx=-0.06, dy=1.0)

    # -- (b) effective MAC/cycle + CPI knee annotation ------------------------
    ax = axs[1]
    ax.set_xscale("log", base=2)
    ax.axvspan(knee, 300, color=C["amber_lt"], alpha=0.55, zorder=0, lw=0)
    ax.axvline(knee, color=C["red"], lw=1.0, ls=(0, (4, 3)), zorder=1)
    mac = np.array([r["sw_dot16"]["macs_per_cycle"] for r in sc])
    mac_sw = np.array([r["sw_fixed"]["macs_per_cycle"] for r in sc])
    ax.plot(dims, mac, color=C["cpu_opt"], lw=1.6, marker="o", markersize=3.8,
            markeredgecolor="white", markeredgewidth=0.4, label="SW+dot16", zorder=3)
    ax.plot(dims, mac_sw, color=C["cpu_base"], lw=1.6, marker="^", markersize=3.8,
            markeredgecolor="white", markeredgewidth=0.4, label="纯 SW", zorder=3)
    ax.text(16 * 1.04, mac[0] - 0.022, f"{mac[0]:.3f}", fontsize=7.8, color=C["cpu_opt"], ha="left", va="top")
    mk = {r["dim"]: r for r in sc}
    ax.text(64 * 0.90, mk[64]["sw_dot16"]["macs_per_cycle"] + 0.018, f"{mk[64]['sw_dot16']['macs_per_cycle']:.3f}",
            fontsize=7.8, color=C["cpu_opt"], ha="right", va="bottom")
    ax.text(256 * 0.94, mac[-1] + 0.016, f"{mac[-1]:.3f}", fontsize=7.8, color=C["cpu_opt"], ha="right", va="bottom")
    ax.text(256 * 0.94, mac_sw[-1] + 0.016, f"{mac_sw[-1]:.3f}", fontsize=7.8, color=C["cpu_base"], ha="right", va="bottom")
    c32, c64, c256 = (mk[d]["sw_dot16"]["cpi"] for d in (32, 64, 256))
    ax.text(0.03, 0.035, f"CPI (SW+dot16):\nd=32 {c32:.2f} → d=64 {c64:.2f} → d=256 {c256:.2f}",
            transform=ax.transAxes, ha="left", va="bottom", fontsize=7.0, color=C["sub"],
            linespacing=1.25,
            bbox=dict(facecolor="white", alpha=0.88, edgecolor="#E2D9C9", linewidth=0.5, pad=2.0))
    ax.set_xlim(14, 300)
    ax.set_ylim(0, 0.42)
    ax.set_xticks([16, 32, 64, 128, 256], ["16", "32", "64", "128", "256"])
    ax.set_xticks([48, 96, 192], minor=True)
    ax.set_yticks([0, 0.1, 0.2, 0.3, 0.4])
    ax.set_xlabel("隐藏维度 d（对数轴）")
    ax.set_ylabel("INT8 MAC / 拍")
    style_axes(ax, grid="y")
    finish_ticks(ax)
    ax.legend(loc="upper left", fontsize=8.0, handlelength=1.4, borderaxespad=0.15, labelspacing=0.25)
    panel_title(ax, "有效吞吐与 D-Cache 拐点")
    panel_label(fig, ax, "(b)", dx=-0.06, dy=1.0)

    save(fig, str(OUT / "fig19.png"))


def main() -> None:
    apply_style()
    make_fig14()
    make_fig15()
    make_fig16()
    make_fig18()
    make_fig19()
    print("group-d figures done")


if __name__ == "__main__":
    main()
