#!/usr/bin/env python3
"""Group K Figure (fig35): Commercial EDA Cross-Validation Audit & Correlation."""
from __future__ import annotations

import json

from common_viz import (
    C_AMBER, C_AXIS, C_BASE, C_BORDER, C_CAND, C_GPU, C_GREEN, C_GRID, C_INK,
    C_LIGHT, C_PANEL, C_PANEL_ALT, C_PURPLE, C_RED, C_SUB, EXP_DIR, SvgCanvas,
    save_fig,
)


def plot_fig35(e16: dict) -> None:
    sta = e16["sta_comparison"]
    cpu_o, cpu_p = sta["cpu_opensta"], sta["cpu_primetime"]
    gpu_o, gpu_p = sta["gpu_opensta"], sta["gpu_primetime"]
    fm = e16["formal_equivalence"]["formality_cpu"]
    cf = e16["formal_equivalence"]["conformal_cpu"]
    vr = e16["simulation"]["vcs_rtl_cpu_baseline"]
    vg = e16["simulation"]["vcs_gate_gpu_sdf_sanity"]
    matched = sta["matched_paths"]

    c = SvgCanvas(1340, 620)
    c.header(
        "图 35 · 独立商业 EDA 交叉验证：Synopsys + Cadence vs OpenROAD/OpenSTA",
        f"同一 SKY130HD TT 100 MHz 网表/SPEF/SDC 复核 · PrimeTime n={len(matched)} 同路径相关性 · Formality + Conformal 双重等价 · 严格审计边界",
        badge=f"{e16['curation_notes']['manifest_verified_files']} 项哈希锁定 · 0 功能失配",
    )

    # =========================================================================
    # Panel A (Left): OpenSTA vs PrimeTime Global WNS & 42-Path Correlation
    # =========================================================================
    c.panel(32, 84, 456, 492, "A. OpenSTA vs PrimeTime 时序相关性与裕量边界", "上方为 4 项全局 WNS 对照，下方为 Top-20 匹配关键路径散点 (ns)")

    # Subchart A1: Dumbbell WNS comparison (y=142..268)
    ax1, ay1, aw1 = 128, 152, 336
    xmin1, xmax1 = -0.25, 0.50
    def sx1(v: float) -> float:
        return ax1 + (v - xmin1) / (xmax1 - xmin1) * aw1

    # Shaded passing zone >= 0
    x0 = sx1(0.0)
    c.rect(x0, ay1 - 8, sx1(xmax1) - x0, 114, fill="#ECFDF5", opacity=0.65)
    c.rect(ax1, ay1 - 8, x0 - ax1, 114, fill="#FEF2F2", opacity=0.65)
    for tv in [-0.2, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5]:
        xx = sx1(tv)
        is_z = abs(tv) < 1e-9
        c.line(xx, ay1 - 8, xx, ay1 + 106, stroke=C_RED if is_z else C_GRID, sw=1.4 if is_z else 1.0, dash="4,3" if is_z else "")
        c.text(xx, ay1 + 120, f"{tv:+.1f}" if tv != 0 else "0.0", size=8.6, fill=C_RED if is_z else C_SUB, weight="700" if is_z else "normal", anchor="middle")
    c.text(x0 + 4, ay1 + 4, "100 MHz 签核线", size=8.0, fill=C_GREEN, weight="700")

    dumbbells = [
        ("CPU Setup", cpu_o["setup_wns_ns"], cpu_p["setup_wns_ns"], C_CAND),
        ("CPU Hold", cpu_o["hold_wns_ns"], cpu_p["hold_wns_ns"], C_PURPLE),
        ("GPU Setup", gpu_o["setup_wns_ns"], gpu_p["setup_wns_ns"], C_GPU),
        ("GPU Hold", gpu_o["hold_wns_ns"], gpu_p["hold_wns_ns"], C_AMBER),
    ]
    for i, (lbl, vo, vp, col) in enumerate(dumbbells):
        yy = ay1 + 18 + i * 24
        c.text(ax1 - 8, yy + 3.5, lbl, size=9.2, weight="700", fill=C_INK, anchor="end")
        xo, xp = sx1(vo), sx1(vp)
        c.line(xo, yy, xp, yy, stroke=col, sw=2.4)
        c.circle(xo, yy, 4.4, fill="#FFFFFF", stroke=col, sw=2.0)
        c.rect(xp - 4.0, yy - 4.0, 8.0, 8.0, fill=col, stroke="#FFFFFF", sw=1.0)
        delta_ps = (vp - vo) * 1000.0
        tx = max(xo, xp) + 7
        if tx > ax1 + aw1 - 66:
            tx = min(xo, xp) - 7
            anch = "end"
        else:
            anch = "start"
        c.text(tx, yy + 3.5, f"{vp:+.3f} ({delta_ps:+.0f}ps)", size=8.1, weight="700", fill=col, anchor=anch)

    c.legend(ax1 - 48, ay1 - 15, [("OpenSTA (开源)", C_INK, "dot"), ("PrimeTime (商业)", C_CAND, "box")], size=8.6, gap=16)

    # Subchart A2: Matched paths scatter (y=302..516)
    ax2, ay2, aw2, ah2 = 88, 304, 376, 206
    vmin2, vmax2 = -0.25, 0.52
    def sx2(v: float) -> float:
        return ax2 + (v - vmin2) / (vmax2 - vmin2) * aw2
    def sy2(v: float) -> float:
        return ay2 + ah2 - (v - vmin2) / (vmax2 - vmin2) * ah2

    # Divergence region (OpenSTA >= 0, PT < 0)
    c.rect(sx2(0.0), sy2(0.0), sx2(vmax2) - sx2(0.0), sy2(vmin2) - sy2(0.0), fill="#FEF3C7", opacity=0.55)
    c.text(sx2(0.28), sy2(-0.18), "OpenSTA 过关 / PT 负裕量区\n(GPU 仅留 +46~+62 ps 临界裕量)", size=7.8, fill="#92400E", anchor="middle")
    #Wait: multiline text doesn't auto-wrap in SVG; split into two explicit lines!
    c.body.pop()
    c.text(sx2(0.29), sy2(-0.145), "OpenSTA MET / PT 轻微负裕量区", size=8.0, weight="700", fill="#92400E", anchor="middle")
    c.text(sx2(0.29), sy2(-0.195), "(GPU 仅留 +46~+62 ps 临界边界)", size=7.8, fill="#92400E", anchor="middle")

    for tv in [-0.2, 0.0, 0.2, 0.4]:
        xx, yy = sx2(tv), sy2(tv)
        is_z = abs(tv) < 1e-9
        c.line(xx, ay2, xx, ay2 + ah2, stroke=C_RED if is_z else C_GRID, sw=1.1 if is_z else 0.9, dash="3,3" if is_z else "")
        c.line(ax2, yy, ax2 + aw2, yy, stroke=C_RED if is_z else C_GRID, sw=1.1 if is_z else 0.9, dash="3,3" if is_z else "")
        c.text(xx, ay2 + ah2 + 13, f"{tv:+.1f}" if tv != 0 else "0.0", size=8.4, fill=C_SUB, anchor="middle")
        c.text(ax2 - 6, yy + 3, f"{tv:+.1f}" if tv != 0 else "0.0", size=8.4, fill=C_SUB, anchor="end")

    c.line(ax2, ay2, ax2, ay2 + ah2, stroke=C_AXIS, sw=1.1)
    c.line(ax2, ay2 + ah2, ax2 + aw2, ay2 + ah2, stroke=C_AXIS, sw=1.1)
    # y = x diagonal
    c.line(sx2(vmin2), sy2(vmin2), sx2(vmax2), sy2(vmax2), stroke=C_AXIS, sw=1.2, dash="5,3")
    c.text(sx2(0.45), sy2(0.475), "y = x", size=8.2, fill=C_SUB, anchor="middle")
    c.text(ax2 + aw2 / 2, ay2 + ah2 + 27, "OpenSTA 路径 Slack (ns)", size=9.2, fill=C_SUB, anchor="middle")
    c.text(ax2 - 36, ay2 + ah2 / 2, "PrimeTime Slack (ns)", size=9.2, fill=C_SUB, anchor="middle", rotate=-90)

    cat_styles = {
        ("CPU", "setup"): (C_CAND, 4.3),
        ("CPU", "hold"): (C_PURPLE, 3.8),
        ("GPU", "setup"): (C_GPU, 3.8),
        ("GPU", "hold"): (C_AMBER, 3.6),
    }
    for m in matched:
        col, rad = cat_styles[(m["chip"], m["type"])]
        c.circle(sx2(m["opensta_ns"]), sy2(m["pt_ns"]), rad, fill=col, stroke="#FFFFFF", sw=0.8, opacity=0.90)

    # Callout CPU top1 & GPU top1
    c.text(sx2(0.31) - 6, sy2(0.47) - 4, "CPU Top 均 >= +0.36 ns", size=8.1, weight="700", fill=C_CAND, anchor="end")
    c.text(sx2(0.05) + 7, sy2(-0.10) + 3, "GPU rst_ni (-0.10 ns)", size=8.0, weight="700", fill=C_GPU, anchor="start")
    c.legend(ax2, ay2 + ah2 + 44, [("CPU Setup", C_CAND, "dot"), ("CPU Hold", C_PURPLE, "dot"), ("GPU Setup", C_GPU, "dot"), ("GPU Hold", C_AMBER, "dot")], size=8.2, gap=10)

    # =========================================================================
    # Panel B (Middle): Dual Commercial Formal LEC & VCS Golden Reproduction
    # =========================================================================
    c.panel(504, 84, 388, 492, "B. 双商业形式等价性与 VCS 黄金仿真", "综合后 (mapped) vs 布线后 (final) 网表全功能等价")

    # Section B1: Formality & Conformal bar cards
    bx, bw = 522, 352
    c.rect(bx, 138, bw, 206, fill="#FFFFFF", stroke=C_BORDER, rx=6)
    c.text(bx + 12, 158, "CPU Formal LEC：双独立商业引擎结论一致", size=10.2, weight="700", fill=C_INK)

    # Stacked horizontal bars (max ~ 17,500)
    bar_x, bar_w = bx + 12, bw - 24
    tot_max = 17500.0
    # 1) Formality bar
    c.text(bar_x, 180, f"Synopsys Formality S-2021.06 ({fm['passing_total']:,} 功能点全通过)", size=8.9, weight="700", fill=C_CAND)
    w_dff = (fm["passing_dff"] / tot_max) * bar_w
    w_bbp = (fm["passing_bbpin"] / tot_max) * bar_w
    w_prt = max(5.0, (fm["passing_port"] / tot_max) * bar_w)
    c.rect(bar_x, 187, w_dff, 18, fill=C_CAND, rx=2)
    c.rect(bar_x + w_dff + 1, 187, w_bbp, 18, fill=C_AMBER, rx=2)
    c.rect(bar_x + w_dff + w_bbp + 2, 187, w_prt, 18, fill=C_BASE, rx=2)
    c.text(bar_x + w_dff / 2, 199, f"16,107 DFF + 970 宏引脚 + 180 端口 · 0 功能失败", size=8.2, weight="700", fill="#FFFFFF", anchor="middle")
    c.text(bar_x, 220, f"⚠ 20 Failing + 30 Unverified = 50 处均为 ROM bank VDD/GND 电源脚伪影", size=8.0, fill=C_SUB)

    # 2) Conformal bar
    c.text(bar_x, 248, f"Cadence Conformal LEC 20.20 ({cf['equivalent_total']:,} 可达点 Equivalent)", size=8.9, weight="700", fill=C_GPU)
    w_cdff = (cf["equivalent_dff"] / tot_max) * bar_w
    w_cpo = max(5.0, (cf["equivalent_po"] / tot_max) * bar_w)
    w_cbx = max(4.0, (cf["equivalent_bbox"] / tot_max) * bar_w)
    c.rect(bar_x, 255, w_cdff, 18, fill=C_GPU, rx=2)
    c.rect(bar_x + w_cdff + 1, 255, w_cpo, 18, fill=C_BASE, rx=2)
    c.rect(bar_x + w_cdff + w_cpo + 2, 255, w_cbx, 18, fill=C_PURPLE, rx=2)
    c.text(bar_x + w_cdff / 2, 267, "16,110 DFF + 180 PO + 37 BBOX · 0 Non-eq · 0 Abort", size=8.2, weight="700", fill="#FFFFFF", anchor="middle")
    c.text(bar_x, 288, f"注: {cf['symmetric_unreachable_dff']} 个 unreachable DFF 两侧对称未比；无 PG 伪影", size=8.0, fill=C_SUB)

    c.rect(bar_x, 304, bar_w, 28, fill="#ECFDF5", stroke=C_GREEN, rx=4)
    c.text(bar_x + bar_w / 2, 322, "结论: P&R / v5_qclk_eco / m2sPipe 旁路 / 天线修复未改变功能", size=8.5, weight="700", fill=C_GREEN, anchor="middle")

    # Section B2: VCS RTL CPU Baseline + VCS GPU SDF Sanity
    c.rect(bx, 358, bw, 98, fill="#FFFFFF", stroke=C_BORDER, rx=6)
    c.text(bx + 12, 378, "Synopsys VCS 2020.12 · CPU 基线 RTL「根号五」黄金验证", size=9.8, weight="700", fill=C_INK)
    c.text(bx + 12, 396, f"• 输出 Token: {vr['token_count']}/11 与 Verilator Golden 逐位一致 (0 失配)", size=8.5, fill=C_INK)
    c.text(bx + 12, 412, f"• Cycles = {vr['cycles']:,} · Instructions = {vr['instructions']:,} 逐拍相等", size=8.5, fill=C_BASE, weight="700")
    c.text(bx + 12, 429, "⚠ 诚实范围: 仿真对象为 Baseline sim.v (非 v5；v5≡基线由 Formality+Verilator 闭合)", size=7.9, fill="#92400E")
    c.text(bx + 12, 444, f"  Token 序列: {vr['tokens']}", size=7.8, fill=C_SUB, mono=True)

    c.rect(bx, 468, bw, 90, fill="#FFFFFF", stroke=C_BORDER, rx=6)
    c.text(bx + 12, 488, "Synopsys VCS + PT SDF v3.0 · GPU 门级反标连通性校验", size=9.8, weight="700", fill=C_INK)
    c.text(bx + 12, 506, "• GPU 布线后网表 (426,928 单元) + 395 MB PT SDF 编译注解成功", size=8.5, fill=C_INK)
    c.text(bx + 12, 522, f"• 100 MHz 运行 200 周期退出码 0 (cmd_ready={vg['host_cmd_ready_o']}, rsp_valid={vg['host_rsp_valid_o']}, {vg['cpu_seconds']:.2f}s)", size=8.4, fill=C_GPU, weight="700")
    c.text(bx + 12, 539, "⚠ 工具连通性 Sanity (无固件空闲态 busy_o=x；功能回放由 Verilator 1000+13 题承担)", size=7.8, fill=C_SUB)

    # =========================================================================
    # Panel C (Right): Full Cross-Validation Matrix & Honest Audit Caveats
    # =========================================================================
    c.panel(908, 84, 400, 492, "C. 全栈工具链交叉认证矩阵与勘误边界", "整合开源签核与 6 套商用验证，明确剔除项与误差来源")

    tx0, ty0, tw = 922, 138, 372
    cols = [110, 131, 131]  # sums to 372
    cx0 = tx0
    cx1 = tx0 + cols[0]
    cx2 = cx1 + cols[1]
    c.rect(tx0, ty0, tw, 24, fill=C_PANEL_ALT, stroke=C_BORDER, rx=3)
    c.text(cx0 + 6, ty0 + 16, "验证维度", size=8.6, weight="700", fill=C_INK)
    c.text(cx1 + cols[1] / 2, ty0 + 16, "CPU (signoff_v5)", size=8.6, weight="700", fill=C_CAND, anchor="middle")
    c.text(cx2 + cols[2] / 2, ty0 + 16, "GPU (未修改基线)", size=8.6, weight="700", fill=C_GPU, anchor="middle")

    matrix_rows = [
        ("OpenSTA\n100 MHz", "+0.312 / +0.322 ns\nTNS 0 (MET)", "#ECFDF5", C_GREEN, "+0.046 / +0.062 ns\nTNS 0 (MET)", "#ECFDF5", C_GREEN),
        ("PrimeTime\nS-2021.06", "+0.385 / +0.279 ns\nMET (局部 PARA-124)", "#ECFDF5", C_GREEN, "-0.102 / -0.177 ns\n100% & (同路径更保守)", "#FEF3C7", "#92400E"),
        ("Formality +\nConformal", "17,257 + 16,327\n全部功能等价 (PASS)", "#ECFDF5", C_GREEN, "未运行\n(缺 mapped.v / 非必填)", C_PANEL_ALT, C_SUB),
        ("Synopsys\nVCS 仿真", "Baseline sqrt5 11/11\n11.08M 拍逐位一致", "#EFF6FF", C_BASE, "395 MB PT SDF\n200 拍反标连通 Sanity", "#F3F4F6", C_SUB),
        ("开源功能与\nSDF 时序后仿", "4000 题 + 52 Nano\n+ p3_dot4 200 向量过", "#ECFDF5", C_GREEN, "1000 题 + 13 Nano\n门级 0 失配 / 0 竞争", "#ECFDF5", C_GREEN),
    ]
    rh = 44
    for ri, (dim, ctxt, cbg, cfg, gtxt, gbg, gfg) in enumerate(matrix_rows):
        ry = ty0 + 26 + ri * (rh + 3)
        c.rect(cx0, ry, cols[0] - 2, rh, fill="#FFFFFF", stroke=C_BORDER, rx=3)
        c.rect(cx1, ry, cols[1] - 2, rh, fill=cbg, stroke=C_BORDER, rx=3)
        c.rect(cx2, ry, cols[2], rh, fill=gbg, stroke=C_BORDER, rx=3)
        for li, ln in enumerate(dim.split("\n")):
            c.text(cx0 + 6, ry + 17 + li * 13, ln, size=8.2, weight="700" if li == 0 else "normal", fill=C_INK)
        for li, ln in enumerate(ctxt.split("\n")):
            c.text(cx1 + cols[1] / 2, ry + 17 + li * 13, ln, size=8.0, weight="700" if li == 0 else "normal", fill=cfg if li == 0 else C_INK, anchor="middle")
        for li, ln in enumerate(gtxt.split("\n")):
            c.text(cx2 + cols[2] / 2, ry + 17 + li * 13, ln, size=8.0, weight="700" if li == 0 else "normal", fill=gfg if li == 0 else C_INK, anchor="middle")

    # Excluded Innovus / Tempus span row
    ry_ex = ty0 + 26 + len(matrix_rows) * (rh + 3)
    c.rect(tx0, ry_ex, tw, 36, fill="#FEF2F2", stroke="#FECACA", rx=4)
    c.text(tx0 + 8, ry_ex + 15, "Cadence Innovus / Tempus 已审计剔除：", size=8.3, weight="700", fill=C_RED)
    c.text(tx0 + 8, ry_ex + 29, "远端 EDA 服务器缺 genus 阻塞时序；Innovus DRC 324/25 系 PG/LEF 口径伪影", size=7.8, fill=C_INK)

    # Audit Notes Card at bottom of Panel C
    c.rect(tx0, 444, tw, 114, fill="#FFFFFF", stroke=C_BORDER, rx=6)
    c.text(tx0 + 10, 463, "关键审计勘误与工程结论", size=9.6, weight="700", fill=C_INK)
    c.text(tx0 + 10, 480, "1. GPU PT 勘误: 实查 pt_gpu_console.log 确认 PARA-124=0、", size=8.0, fill=C_INK)
    c.text(tx0 + 22, 493, "Top-20 100% 为 '&' 完整 RC 注解（修正草稿 28% 笔误）。", size=8.0, fill=C_INK)
    c.text(tx0 + 10, 509, "2. CPU SPEF 边界: 局部命名转义导致 ~28% 网 PARA-124，但", size=8.0, fill=C_INK)
    c.text(tx0 + 22, 522, "OpenSTA #1 路径 (_73544_->quad3) 在 PT 36/36 全 '&' 且 +0.40ns。", size=8.0, fill=C_INK)
    c.text(tx0 + 10, 538, "3. 裕量工程验证: CPU 预留 >300 ps 裕量一次性通过商业 PT；", size=8.0, weight="700", fill=C_CAND)
    c.text(tx0 + 22, 551, "而 GPU 仅 +46~+62 ps 裕量被 PT 更保守 CTS/min-delay 击穿。", size=8.0, weight="700", fill=C_GPU)

    c.footer("数据源: deliverables/commercial-crossval/ (COMMERCIAL_MANIFEST.sha256 38/38 OK) · exp16_commercial_crossval.json")
    save_fig(c, "fig35_commercial_crossval")


def main() -> None:
    e16 = json.loads((EXP_DIR / "exp16_commercial_crossval.json").read_text(encoding="utf-8"))
    plot_fig35(e16)
    print("Generated fig35_commercial_crossval.{svg,png}")


if __name__ == "__main__":
    main()
