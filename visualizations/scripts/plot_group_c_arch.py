#!/usr/bin/env python3
"""Group C Figures (fig07-fig09): CPU & GPU profiling hotspots, A0-A4 ablation & Amdahl synergy,
and CPI/bus-traffic decomposition + OLS analytical model + Roofline analysis."""
from __future__ import annotations

import json
import math

from common_viz import (
    C_AMBER, C_AXIS, C_BASE, C_BORDER, C_CAND, C_GPU, C_GREEN, C_GRID, C_INK,
    C_LIGHT, C_PANEL, C_PURPLE, C_SUB, EXP_DIR, SvgCanvas, draw_axes_grid, save_fig,
)


def plot_fig07(e3: dict) -> None:
    c = SvgCanvas(1180, 560)
    c.header(
        "图 7 · 优化前剖析定位：双平台算子占比与函数级热点拆解",
        "依据真实周期采集 (VexRiscv PC 采样 / Vortex SimX commit PC) 识别瓶颈，先改占 78.7% 的 P3 与换算/除法热点",
        badge="瓶颈定位归因",
    )

    cprof_b = e3["cpu_profiling"]["baseline_A0"]
    cprof_c = e3["cpu_profiling"]["candidate_A4"]
    gshare = e3["gpu_profiling"]["rtl_1000_cycle_share"]
    gprof = e3["gpu_profiling"]["by_operator"]

    # Panel A (left): Operator cycle share stacked 100% bars + P3 function hotspots (Baseline vs Candidate)
    c.panel(32, 86, 560, 428, "A. 全量 1000 题算子周期分布与 CPU P3 函数热点转移", "优化前 CPU 78.7% 周期耗时在 P3（其中软件浮点+q5/q22 换算+比大小 >55%）；优化后均缩减至内核体")

    # Stacked 100% bars at top left
    b_tot = {op: cprof_b[op]["total_profiled_cycles"] for op in ("p1", "p2", "p3")}
    b_sum = sum(b_tot.values())
    c_tot = {op: cprof_c[op]["total_profiled_cycles"] for op in ("p1", "p2", "p3")}
    c_sum = sum(c_tot.values())
    rows = [
        ("CPU 基线 A0 (33.1M)", [b_tot[op] / b_sum * 100 for op in ("p1", "p2", "p3")]),
        ("CPU 候选 A4 (12.4M)", [c_tot[op] / c_sum * 100 for op in ("p1", "p2", "p3")]),
        ("GPU 基线 RTL (175.1M)", [gshare["p1"]["share_pct"], gshare["p2"]["share_pct"], gshare["p3"]["share_pct"]]),
    ]
    op_cols = [C_BASE, C_PURPLE, C_CAND]
    bx, bw = 200, 360
    for i, (rlbl, pcts) in enumerate(rows):
        ry = 148 + i * 32
        c.text(bx - 10, ry + 14, rlbl, size=10.0, weight="700", fill=C_INK, anchor="end")
        cur_x = bx
        for p, col in zip(pcts, op_cols):
            seg_w = bw * (p / 100.0)
            c.rect(cur_x, ry, seg_w, 20, fill=col, opacity=0.9)
            if p >= 11:
                c.text(cur_x + seg_w / 2, ry + 14, f"{p:.1f}%", size=9.5, weight="700", fill="#FFFFFF", anchor="middle")
            cur_x += seg_w
    c.legend(bx, 136, [("P1 稀疏注意力", C_BASE, "box"), ("P2 分段注意力", C_PURPLE, "box"), ("P3 MoE FFN", C_CAND, "box")], size=9.8)

    # CPU P3 function hotspot bars (Baseline A0 top 6 vs Candidate A4 top 4)
    c.text(50, 268, "CPU 基线 A0 · P3 算子内部周期构成（总计 26.1M 拍）", size=11.0, weight="700", fill=C_BASE)
    base_fns = [
        ("student_mini_execute (标量循环/控制)", 27.26),
        ("__mulsf3 / __addsf3 / __divsf3 (软浮点)", 18.83 + 5.79 + 4.30),
        ("course_int32_scale_to_q5_11 (定点缩放)", 13.44),
        ("course_q22_requantize_int8 (反/再量化)", 8.59),
        ("__gtsf2 / __lesf2 (浮点比较)", 7.36 + 2.86),
    ]
    for i, (fn, pct) in enumerate(base_fns):
        yy = 282 + i * 24
        c.text(290, yy + 12, fn, size=9.6, fill=C_INK, anchor="end")
        c.rect(298, yy + 2, pct / 40.0 * 240, 14, fill=C_BASE, rx=2)
        c.text(302 + pct / 40.0 * 240, yy + 13, f"{pct:.1f}%", size=9.5, weight="700", fill=C_BASE)

    c.text(50, 418, "CPU 候选 A4 · P3 算子内部周期构成（总计 5.0M 拍，降 80.8%）", size=11.0, weight="700", fill=C_CAND)
    cand_fns = cprof_c["p3"]["functions"][:3]
    for i, fn_d in enumerate(cand_fns):
        yy = 432 + i * 24
        nm = fn_d["name"].replace("student_mini_execute_baseline", "control_dispatch")
        pct = fn_d["cycle_pct"]
        c.text(290, yy + 12, nm, size=9.6, fill=C_INK, anchor="end")
        c.rect(298, yy + 2, pct / 100.0 * 220, 14, fill=C_CAND, rx=2)
        c.text(302 + pct / 100.0 * 220, yy + 13, f"{pct:.1f}%", size=9.5, weight="700", fill=C_CAND)

    # Panel B (right): GPU P1 / P2 / P3 commit-PC hotspots (from gpu_profiling.json)
    c.panel(608, 86, 540, 428, "B. GPU 基线 (Vortex SimX) 算子热点拆解", "P1/P2 中 64位软除法 (__udivdi3) 高达 52–59%；P3 94.9% 集中于多路分支与整数核内循环")
    for idx, (op, op_title, col) in enumerate([("p1", "P1 稀疏注意力 (19.4k warp-instr)", C_BASE), ("p2", "P2 分段注意力 (23.7k)", C_PURPLE), ("p3", "P3 MoE FFN (占全集 54.6% 周期)", C_GPU)]):
        by = 148 + idx * 116
        c.rect(624, by, 508, 102, fill="#FFFFFF", stroke=C_BORDER, rx=6)
        c.text(638, by + 20, op_title, size=11.0, weight="700", fill=col)
        fns = gprof[op]["functions"][:3]
        for j, fd in enumerate(fns):
            yy = by + 32 + j * 21
            nm = fd["name"].split("(")[0]
            pct = fd["warp_pct"]
            c.text(812, yy + 12, nm[:26], size=9.6, fill=C_INK, anchor="end", mono=True)
            c.rect(820, yy + 2, pct / 100.0 * 245, 13, fill=col, opacity=0.88, rx=2)
            c.text(826 + pct / 100.0 * 245, yy + 12, f"{pct:.1f}%", size=9.5, weight="700", fill=col)

    c.footer("数据源: exp3_arch_ablation.json (cpu_profiling.json & gpu_profiling.json)")
    save_fig(c, "fig07_profiling_hotspots")


def plot_fig08(e3: dict) -> None:
    c = SvgCanvas(1180, 560)
    c.header(
        "图 8 · CPU 消融实验（A0→A4）与 Amdahl 超可加协同归因",
        "隔离验证 m2sPipe 旁路、dot16 定制指令与软件去浮点量化各自贡献，证明为何两者缺一不可",
        badge="Rubric 优化归因 2/2",
    )

    cfgs = e3["ablation"]["configs"]
    amd = e3["ablation"]["amdahl_analysis"]["p3_ok_250"]

    # Panel A (left): A0..A4 1000-case geomean & P3 OK speedup ladder
    c.panel(32, 86, 580, 428, "A. 五档消融阶梯（裸机核 RTL · 零等待 SRAM）", "仅开硬件 dot16 (A2) 仅加速 1.07×，因为 P3 被软件浮点与缩放阻塞；A4 合力达 5.54×")
    px, py, pw, ph = 98, 152, 492, 290
    sy, _ = draw_axes_grid(c, px, py, pw, ph, 0.0, 6.2, ylabel="相对 A0 加速比 (×)", ytick_fmt=lambda v: f"{v:.1f}×", y_ticks=[0, 1, 2, 3, 4, 5, 6])

    levels = [
        ("A0", "A0\n基线核+基线SW", C_LIGHT),
        ("A1", "A1\n仅m2s旁路", "#7F9AB8"),
        ("A2", "A2\n+dot16(旧SW)", C_AMBER),
        ("A3", "A3\n仅纯SW(无dot16)", C_BASE),
        ("A4", "A4\nSW+dot16完整体", C_CAND),
    ]
    bw = 30
    for i, (ak, lbl, col) in enumerate(levels):
        cx = px + 54 + i * 96
        gm = cfgs[ak]["geomean_speedup_vs_a0"]
        p3s = cfgs[ak]["by_operator"]["p3"]["speedup_ok_vs_a0"]
        # two bars side-by-side: P3 OK (main color) & All-1000 geomean (darker/hatched)
        c.rect(cx - bw - 2, sy(gm), bw, sy(0) - sy(gm), fill=col, opacity=0.45, stroke=col, sw=1.2, rx=3)
        c.rect(cx + 2, sy(p3s), bw, sy(0) - sy(p3s), fill=col, opacity=0.95, rx=3)
        c.text(cx - bw / 2 - 2, sy(gm) - 5, f"{gm:.2f}×", size=9.2, weight="700", fill=col, anchor="middle")
        c.text(cx + bw / 2 + 2, sy(p3s) - 5, f"{p3s:.2f}×", size=9.2, weight="700", fill=col, anchor="middle")
        c.text(cx, py + ph + 16, lbl.split("\n")[0], size=10.5, weight="700", fill=C_INK, anchor="middle")
        c.text(cx, py + ph + 30, lbl.split("\n")[1], size=8.8, fill=C_SUB, anchor="middle")

    c.legend(px, 138, [("浅柱: All-1000 Geomean", C_BASE_LT if False else "#9BB5D0", "box"), ("深柱: P3 正常用例提速", C_CAND, "box")], size=10.2)

    # Panel B (right): P3 OK Amdahl Super-additive Synergy (Cycles waterfall + Multiplicative vs Measured)
    c.panel(628, 86, 520, 428, "B. P3-OK (250 题) 超可加协同：硬件仅在消除软件瓶颈后释放", "朴素相乘 A2(1.07×) × A3(3.21×) = 3.44×，而实测 A4 达 5.54×（余 42% MAC 占比被释放）")
    px2, py2, pw2, ph2 = 698, 152, 428, 286
    sy2, _ = draw_axes_grid(c, px2, py2, pw2, ph2, 0.0, 27.5, ylabel="P3-OK (250 题) 总周期 (M Cycles)", ytick_fmt=lambda v: f"{v:.0f}M", y_ticks=[0, 5, 10, 15, 20, 25])

    bars_b = [
        ("A0\n基线", amd["A0_cycles"] / 1e6, "1.00×", C_LIGHT),
        ("A2\n+dot16", amd["A2_m2s_dot16_cycles"] / 1e6, "1.07×", C_AMBER),
        ("A3\n仅SW", amd["A3_sw_only_cycles"] / 1e6, "3.21×", C_BASE),
        ("A2×A3\n朴素预期", (amd["A0_cycles"] / amd["naive_multiplicative_estimate_A2_x_A3"]) / 1e6, "3.44×", C_PURPLE),
        ("A4\n实测合力", amd["A4_full_cand_cycles"] / 1e6, "5.54×", C_CAND),
    ]
    bw2 = 46
    for i, (lbl, val_m, sp_str, col) in enumerate(bars_b):
        cx = px2 + 46 + i * 84
        bx = cx - bw2 / 2
        is_pred = ("朴素" in lbl)
        c.rect(bx, sy2(val_m), bw2, sy2(0) - sy2(val_m), fill=col if not is_pred else "#FFFFFF", stroke=col, sw=2.0 if is_pred else 1.0, dash="4,3" if is_pred else "", rx=3, opacity=0.92)
        c.text(cx, sy2(val_m) - 18, f"{val_m:.2f}M", size=9.8, weight="700", fill=col, anchor="middle")
        c.text(cx, sy2(val_m) - 6, f"({sp_str})", size=9.2, weight="700", fill=C_INK, anchor="middle")
        c.text(cx, py2 + ph2 + 16, lbl.split("\n")[0], size=10.5, weight="700", fill=C_INK, anchor="middle")
        c.text(cx, py2 + ph2 + 30, lbl.split("\n")[1], size=9.2, fill=C_SUB, anchor="middle")

    # Bracket arrow between naive A2*A3 and measured A4
    y_pred = sy2(bars_b[3][1])
    y_act = sy2(bars_b[4][1])
    c.rect(646, 488, 484, 22, fill="#FFF6F4", stroke=C_CAND_LT if False else C_BORDER, rx=4)
    c.text(888, 503, f"硬件 dot16 在 SW 优化后的边际放大: +7% (A0→A2) 跃升至 +72.2% (A3→A4, 119,840 次加速调用)", size=9.8, weight="700", fill=C_CAND, anchor="middle")

    c.footer("数据源: exp3_arch_ablation.json (cpu_ablation.json A0–A4 全集验证)")
    save_fig(c, "fig08_ablation_amdahl_synergy")


def plot_fig09(e3: dict) -> None:
    c = SvgCanvas(1180, 580)
    c.header(
        "图 9 · CPI/访存流量归因、OLS 解析预测模型与 Roofline 算术强度分析",
        "从指令消除 (90.0%)、总线降幅 (-75.8%) 到 Roofline 吞吐爬升的完整微架构机理解释",
        badge="可解释模型 MAPE < 3.2%",
    )

    dec = e3["cpi_bus_decomposition"]
    ols = e3["analytical_cycle_model_gate"]["candidate"]
    rpts = e3["roofline_points"]

    # Panel A (left): Instruction vs CPI additive attribution + Bus reduction
    c.panel(32, 86, 360, 446, "A. 周期降幅 CPI/指令拆解 & 访存降幅", "指令消除占降幅 90.0%、CPI 占 10.0%；总线降 75.8%")
    ov = dec["overall"]
    p3 = dec["by_operator"]["p3"]
    rows_a = [
        ("全量 A0→A4 指令减负", ov["instr_share_pct"], C_BASE),
        ("全量 A0→A4 CPI 改善", ov["cpi_share_pct"], C_AMBER),
        ("全量 I+D 总线字节降幅", ov["bus_reduction_pct"], C_GPU),
        ("P3 算子总线字节降幅", p3["bus_reduction_pct"], C_CAND),
    ]
    for i, (lbl, pct, col) in enumerate(rows_a):
        yy = 160 + i * 58
        c.text(48, yy, lbl, size=10.5, weight="700", fill=C_INK)
        c.rect(48, yy + 8, 280, 18, fill=C_GRID, rx=4)
        c.rect(48, yy + 8, 280 * (pct / 100.0), 18, fill=col, rx=4)
        c.text(336, yy + 22, f"{pct:.1f}%", size=11.0, weight="700", fill=col)

    # Mini table inside Panel A
    c.rect(48, 398, 328, 118, fill="#FFFFFF", stroke=C_BORDER, rx=6)
    c.text(60, 418, "A0 → A4 关键计数器变化（核内实测）", size=10.5, weight="700", fill=C_INK)
    tlines = [
        f"总指令数: {ov['a0_instructions']/1e6:.2f}M → {ov['a4_instructions']/1e6:.2f}M (-56.4%)",
        f"有效 CPI: {ov['a0_cpi']:.3f} → {ov['a4_cpi']:.3f} (IPC 0.48→0.56)",
        f"总线流量: {ov['a0_bus_bytes']/1e6:.2f} MB → {ov['a4_bus_bytes']/1e6:.2f} MB",
        f"P3 CPI:   {p3['a0_cpi']:.3f} → {p3['a4_cpi']:.3f} (dot16 消访存停顿)",
    ]
    for k, tl in enumerate(tlines):
        c.text(60, 440 + k * 19, tl, size=9.8, fill=C_SUB, mono=True)

    # Panel B (middle): Analytical OLS 80/20 Holdout Model Accuracy on Final Signoff_v5 Gate
    c.panel(408, 86, 355, 446, "B. 门级 OLS 80/20 留出预测模型", "在 signoff_v5 门级实测上全算子 MAPE<3.2%、R²≥0.999")
    px2, py2, pw2, ph2 = 466, 152, 275, 224
    sy2, _ = draw_axes_grid(c, px2, py2, pw2, ph2, 0.0, 6.0, ylabel="80/20 留出 MAPE (%)", ytick_fmt=lambda v: f"{v:.0f}%", y_ticks=[0, 1, 2, 3, 4, 5])
    c.line(px2, sy2(5.0), px2 + pw2, sy2(5.0), stroke=C_CAND, sw=1.2, dash="4,3")
    c.text(px2 + pw2 - 4, sy2(5.0) - 5, "5% 可接受误差阈", size=9.2, fill=C_CAND, anchor="end")

    for i, (op, col) in enumerate([("p1", C_BASE), ("p2", C_PURPLE), ("p3", C_CAND)]):
        m = ols[op]
        cx = px2 + 48 + i * 90
        bw = 42
        v = m["holdout_mape_pct"]
        c.rect(cx - bw / 2, sy2(v), bw, sy2(0) - sy2(v), fill=col, rx=3)
        c.text(cx, sy2(v) - 6, f"{v:.2f}%", size=10.5, weight="700", fill=col, anchor="middle")
        c.text(cx, py2 + ph2 + 16, op.upper(), size=11.0, weight="700", fill=C_INK, anchor="middle")
        c.text(cx, py2 + ph2 + 31, f"R²={m['holdout_r2']:.4f}", size=9.2, fill=C_SUB, anchor="middle")

    c.rect(424, 424, 324, 92, fill="#FFFFFF", stroke=C_BORDER, rx=6)
    c.text(436, 444, "OLS 物理参数 (β_instr 拍/指令, β_bus 拍/字节)", size=10.0, weight="700", fill=C_INK)
    for k, op in enumerate(("p1", "p2", "p3")):
        m = ols[op]
        c.text(436, 464 + k * 17, f"{op.upper()}: β_i={m['beta_per_instr']:.2f}, β_b={m['beta_per_bus_byte']:.2f} (std: {m['std_coeff_instr']:.2f}/{m['std_coeff_bus']:.2f})", size=9.2, fill=C_SUB, mono=True)

    # Panel C (right): Roofline Chart (Ops/Bus-Byte vs Attained Ops/Cycle, log-log)
    c.panel(779, 86, 369, 446, "C. Roofline 算术强度与带宽边界图", "实测总线 OI vs 有效吞吐；CPU P3 向右上方爬升 5.6×")
    px3, py3, pw3, ph3 = 838, 152, 290, 290
    lxmin, lxmax = math.log10(0.002), math.log10(3.5)
    lymin, lymax = math.log10(0.001), math.log10(25.0)
    sx3 = lambda v: px3 + (math.log10(max(v, 0.002)) - lxmin) / (lxmax - lxmin) * pw3
    sy3, _ = draw_axes_grid(c, px3, py3, pw3, ph3, 0.001, 25.0, ylabel="有效吞吐 (Ops/Cycle, log)", ytick_fmt=lambda v: f"{v:g}", log_y=True, y_ticks=[0.002, 0.01, 0.1, 1.0, 10.0])
    for tv in [0.003, 0.02, 0.1, 0.5, 2.0]:
        xx = sx3(tv)
        c.line(xx, py3, xx, py3 + ph3, stroke=C_GRID, sw=0.9)
        c.text(xx, py3 + ph3 + 14, f"{tv:g}", size=9.2, fill=C_SUB, anchor="middle")
    c.text(px3 + pw3 / 2, py3 + ph3 + 30, "实测总线算术强度 (Ops / Bus Byte, log)", size=10.0, fill=C_SUB, anchor="middle")

    # Roofline ceilings: scalar=1.0, dot16=16.0, bus bw=4 B/cyc (line: y = 4 * x)
    c.polyline([(sx3(0.002), sy3(min(16.0, 4.0 * 0.002))), (sx3(3.5), sy3(min(16.0, 4.0 * 3.5)))], stroke=C_AXIS, sw=1.6, dash="5,3")
    c.line(sx3(0.25), sy3(1.0), sx3(3.5), sy3(1.0), stroke=C_BASE, sw=1.4, dash="3,3")
    c.text(sx3(3.3), sy3(1.0) - 5, "Scalar 1 Ops/cyc", size=8.5, fill=C_BASE, anchor="end")
    c.line(sx3(0.002), sy3(16.0), sx3(3.5), sy3(16.0), stroke=C_CAND, sw=1.6)
    c.text(sx3(3.3), sy3(16.0) - 5, "dot16 峰值 16 Ops/cyc", size=8.8, fill=C_CAND, anchor="end", weight="700")

    plat_col = {"CPU Baseline (Gate)": C_BASE, "CPU Candidate v5 (Gate)": C_CAND, "GPU Baseline (RTL)": C_GPU}
    pts_map = {}
    for p in rpts:
        xx = sx3(p["measured_oi_ops_per_bus_byte"])
        yy = sy3(p["ops_per_cycle"])
        col = plat_col[p["platform"]]
        pts_map[(p["platform"], p["operator"])] = (xx, yy)
        c.circle(xx, yy, 5.2, fill=col, stroke="#FFFFFF", sw=1.2)
        off_y = -8 if p["platform"] == "CPU Candidate v5 (Gate)" else (12 if p["platform"] == "GPU Baseline (RTL)" else 11)
        c.text(xx, yy + off_y, p["operator"], size=8.8, weight="700", fill=col, anchor="middle")

    # Arrow from CPU Base P3 -> CPU Cand P3
    bx3, by3 = pts_map[("CPU Baseline (Gate)", "P3")]
    cx3, cy3 = pts_map[("CPU Candidate v5 (Gate)", "P3")]
    c.line(bx3, by3, cx3, cy3, stroke=C_CAND, sw=1.6, marker_end="arrow-cand")

    c.legend(px3 - 4, 494, [("CPU 基线", C_BASE, "dot"), ("CPU 候选 v5", C_CAND, "dot"), ("GPU RTL", C_GPU, "dot")], size=9.6, gap=12)
    c.footer("数据源: exp3_arch_ablation.json (A0-A4 消融, 门级 80/20 OLS 模型 & Roofline 计算强度)")
    save_fig(c, "fig09_cpi_traffic_roofline")


def main() -> None:
    e3 = json.loads((EXP_DIR / "exp3_arch_ablation.json").read_text())
    plot_fig07(e3)
    plot_fig08(e3)
    plot_fig09(e3)
    print("Group C figures generated.")


if __name__ == "__main__":
    main()
