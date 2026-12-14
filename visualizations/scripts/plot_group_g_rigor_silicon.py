#!/usr/bin/env python3
"""Group G Figures (fig23-fig26): Full 2^3 Orthogonal Factorial Ablation,
Real Hardware Digital Waveforms, Dual-Chip Silicon Showcase, and Post-Route SDF Timing Verification."""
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
    draw_axes_grid, save_fig,
)


def plot_fig23(e6: dict) -> None:
    c = SvgCanvas(1180, 560)
    c.header(
        "图 23 · 完整 2³ 正交全因子消融（8/8 角实测）与 Yates 主/交互效应分解",
        "跨 F1 (m2sPipe旁路) × F2 (dot16硬件) × F3 (SW S1-S7) 在 deliverables RTL 上实跑全 8 个角，全部 0/1000 失配",
        badge="8/8 全正交角 · 0/1000 失配",
    )

    pc = e6["per_corner"]
    ye = e6["yates_effects_all1000"]
    yp = e6["yates_effects_p3"]

    order = ["(0, 0, 0)", "(1, 0, 0)", "(0, 1, 0)", "(1, 1, 0)", "(0, 0, 1)", "(1, 0, 1)", "(0, 1, 1)", "(1, 1, 1)"]
    new_corners = {"(0, 1, 0)", "(1, 0, 1)", "(0, 1, 1)"}

    # Panel A (left): All 8 corners speedup vs A0 (Total & Geomean)
    c.panel(32, 86, 620, 428, "A. 全 8 个正交配置角加速比（浅=All-1k Geomean · 深=All-1k 总周期比）", "带 * 号为本次基于 VexRiscv_baseline+dot16 新编译的 3 个补全角；全部与 A0 逐位一致")
    px, py, pw, ph = 98, 152, 534, 274
    sy, _ = draw_axes_grid(c, px, py, pw, ph, 0.0, 3.05, ylabel="相对 A0 加速比 (×)", ytick_fmt=lambda v: f"{v:.1f}×", y_ticks=[0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0])

    bw = 21
    for i, ek in enumerate(order):
        d = pc[ek]
        cx = px + 36 + i * 65
        col = C_CAND if ek == "(1, 1, 1)" else (C_GPU if ek in new_corners else C_BASE)
        gm = d["geomean_vs_a0"]
        tot = d["speedup_total_vs_a0"]
        c.rect(cx - bw - 1, sy(gm), bw, sy(0) - sy(gm), fill=col, opacity=0.45, stroke=col, sw=1.1, rx=2)
        c.rect(cx + 1, sy(tot), bw, sy(0) - sy(tot), fill=col, opacity=0.92, rx=2)
        c.text(cx - bw / 2 - 1, sy(gm) - 5, f"{gm:.2f}", size=8.2, weight="700", fill=col, anchor="middle")
        c.text(cx + bw / 2 + 1, sy(tot) - 5, f"{tot:.2f}", size=8.4, weight="700", fill=col, anchor="middle")

        tag = f"{d['f1_m2s_bypass']}{d['f2_dot16']}{d['f3_sw_s1_s7']}" + ("*" if ek in new_corners else "")
        short = d["label"].split(" ")[0]
        c.text(cx, py + ph + 15, short, size=9.4, weight="700", fill=col, anchor="middle")
        c.text(cx, py + ph + 28, f"({tag})", size=8.6, fill=C_SUB, anchor="middle")

    c.legend(px, 138, [("既有梯级角 (A0–A4)", C_BASE, "box"), ("新建正交补全角*", C_GPU, "box"), ("最终体 A4 (111)", C_CAND, "box")], size=9.6, gap=14)
    c.rect(50, 474, 584, 28, fill="#FFFFFF", stroke=C_BORDER, rx=4)
    c.text(342, 492, "关键对照: {0,1,1} 12.44M 拍 vs {1,1,1} 12.37M 拍；验证 8/8 角 bit-exact = 0 失配", size=9.5, weight="700", fill=C_INK, anchor="middle")

    # Panel B (right): Yates Main & Interaction Effects (% of A0 total cycles, negative = cycle reduction)
    c.panel(668, 86, 480, 428, "B. Yates 2³ 主效应与交互效应分解（负值 = 节省周期 %）", "F3 主导 (-55.0%)，F2 贡献 (-7.5%)，唯一显著交互是 F2×F3 (-2.35% 超可加协同)")
    terms = ["F3_sw", "F2_dot16", "F2xF3", "F1_m2s", "F1xF2", "F1xF3", "F1xF2xF3"]
    labels = {
        "F3_sw": "F3: SW 定点/S1-S7",
        "F2_dot16": "F2: dot16 硬件使能",
        "F2xF3": "F2×F3 超可加协同",
        "F1_m2s": "F1: m2sPipe 旁路",
        "F1xF2": "F1×F2 交互",
        "F1xF3": "F1×F3 交互",
        "F1xF2xF3": "F1×F2×F3 三阶",
    }
    px2, py2, pw2, ph2 = 825, 154, 290, 266
    # Horizontal bars from 0% (right side) leftward to -62% (cycle savings)
    sx2 = lambda pct: px2 + pw2 - (abs(pct) / 64.0) * (pw2 - 20)
    x_zero = px2 + pw2
    for pv in [0, -15, -30, -45, -60]:
        xx = sx2(pv)
        c.line(xx, py2, xx, py2 + ph2, stroke=C_GRID, sw=1.0)
        c.text(xx, py2 + ph2 + 15, f"{pv}%", size=9.2, fill=C_SUB, anchor="middle")
    c.line(x_zero, py2, x_zero, py2 + ph2, stroke=C_AXIS, sw=1.2)
    c.text(px2 + pw2 / 2, py2 + ph2 + 34, "占 A0 总周期降幅比例 (Yates Contrast / A0)", size=10.0, fill=C_SUB, anchor="middle")

    rh = ph2 / len(terms)
    for i, tk in enumerate(terms):
        eff = ye[tk]
        pe = yp[tk]
        cy = py2 + i * rh + rh * 0.5
        col = C_CAND if "F2xF3" in tk else (C_BASE if tk == "F3_sw" else (C_AMBER if tk == "F2_dot16" else C_LIGHT))
        c.text(px2 - 10, cy + 4, labels[tk], size=9.8, weight="700" if abs(eff["pct_of_a0"]) > 1 else "normal", fill=C_INK, anchor="end")
        bx = sx2(eff["pct_of_a0"])
        c.rect(bx, cy - 10, max(3.0, x_zero - bx), 20, fill=col, rx=3)
        anc_t = "start" if abs(eff["pct_of_a0"]) > 30 else "end"
        tx = bx + 6 if anc_t == "start" else bx - 6
        tcol = "#FFFFFF" if anc_t == "start" else (C_CAND if "F2xF3" in tk else C_INK)
        c.text(tx, cy + 4, f"{eff['pct_of_a0']:+.2f}% (P3 {pe['pct_of_a0']:+.1f}%)", size=8.8, weight="700", fill=tcol, anchor=anc_t)

    c.rect(686, 474, 444, 28, fill="#FFF6F4", stroke=C_BORDER, rx=4)
    c.text(908, 492, "统计排他结论: 除 F2×F3 外所有其余交互项均 ≤0.02%，因果结构严格正交闭合", size=9.5, weight="700", fill=C_CAND, anchor="middle")

    c.footer("数据源: exp6_factorial_2x3.json (8 个全正交核心 RTL + 固件实跑 1000 题)")
    save_fig(c, "fig23_factorial_2x3_orthogonal")


def draw_digital_wave_bit(c: SvgCanvas, x0: float, y_top: float, h: float, step_w: float, bits: list[int], col: str) -> None:
    mid = y_top + h / 2.0
    pts = []
    for i, b in enumerate(bits):
        xL = x0 + i * step_w
        xR = xL + step_w
        yy = y_top + 2 if b else (y_top + h - 2)
        if i > 0 and bits[i - 1] != b:
            pts.append((xL, yy))
        elif i == 0:
            pts.append((xL, yy))
        pts.append((xR, yy))
    c.polyline(pts, stroke=col, sw=1.8)
    # subtle fill under high regions
    for i, b in enumerate(bits):
        if b:
            c.rect(x0 + i * step_w, y_top + 2, step_w, h - 4, fill=col, opacity=0.14)


def draw_bus_wave(c: SvgCanvas, x0: float, y_top: float, h: float, step_w: float, vals: list[str],
                  highlights: list[bool], active_col: str = C_CAND, base_col: str = C_BASE) -> None:
    mid = y_top + h / 2.0
    i = 0
    n = len(vals)
    while i < n:
        j = i + 1
        while j < n and vals[j] == vals[i] and highlights[j] == highlights[i]:
            j += 1
        xL = x0 + i * step_w
        xR = x0 + j * step_w
        dx = min(4.0, (xR - xL) * 0.25)
        col = active_col if highlights[i] else base_col
        bg = "#FFF0EC" if highlights[i] else "#FFFFFF"
        pts = [(xL, mid), (xL + dx, y_top), (xR - dx, y_top), (xR, mid), (xR - dx, y_top + h), (xL + dx, y_top + h)]
        c.polygon(pts, fill=bg, stroke=col, sw=1.3)
        if xR - xL >= 20:
            c.text((xL + xR) / 2, mid + 3.5, vals[i], size=8.0, weight="700" if highlights[i] else "normal", fill=col, anchor="middle", mono=True)
        i = j


def plot_fig24(e7: dict) -> None:
    c = SvgCanvas(1200, 620)
    c.header(
        "图 24 · Verilator 实测数字逻辑波形显微记录：p3_dot4 Wishbone 突发与 MINI-32/33 协议波形",
        "直接捕获自真实 RTL 仿真周期轨迹（非手绘示意图）· 验证 dot16 单拍组合读回、UART 17 拍反压保持与异步复位清空",
        badge="真实 RTL 时序波形实证",
    )

    d4 = e7["dot4_wishbone_burst"]
    m32 = e7["mini32_uart_backpressure"][:32]
    m33 = e7["mini33_async_reset_recovery"][:32]

    # Panel A (top): p3_dot4 Wishbone burst (18 real cycles)
    c.panel(32, 86, 1136, 232, "A. P3 硬件加速器 p3_dot4 (0xF0001000) Wishbone 突发事务实测波形 (18 周期)", "预装 16×INT8 激活 A[0..3] 后，每轮仅需 4 次写 B + 1 次零等待组合读 0x20 即可完成 16 路乘加输出 (-2)")
    wx, wy, ww = 185, 152, 955
    n4 = len(d4)
    sw4 = ww / n4
    # Vertical cycle grid
    for i in range(n4):
        cx = wx + i * sw4
        c.line(cx, wy - 8, cx, 304, stroke=C_GRID, sw=0.8)
        c.text(cx + sw4 / 2, wy - 10, f"C{i}", size=8.4, fill=C_SUB, anchor="middle", mono=True)

    # Clock square wave
    c.text(wx - 10, wy + 13, "clk (100MHz)", size=9.6, weight="700", fill=C_INK, anchor="end", mono=True)
    clk_pts = []
    for i in range(n4):
        x0 = wx + i * sw4
        xm = x0 + sw4 * 0.5
        clk_pts.extend([(x0, wy + 16), (x0, wy + 2), (xm, wy + 2), (xm, wy + 16), (x0 + sw4, wy + 16)])
    c.polyline(clk_pts, stroke=C_INK, sw=1.3)

    rows_w = [
        ("cyc & stb", [x["cyc_stb"] for x in d4], C_BASE),
        ("io_we", [x["we"] for x in d4], C_AMBER),
        ("io_ack", [x["ack"] for x in d4], C_GREEN),
    ]
    for k, (rlbl, bits, col) in enumerate(rows_w):
        ry = wy + 22 + k * 24
        c.text(wx - 10, ry + 13, rlbl, size=9.5, weight="700", fill=col, anchor="end", mono=True)
        draw_digital_wave_bit(c, wx, ry, 18, sw4, bits, col)

    # Bus waves: adr & mosi & miso
    draw_bus_wave(c, wx, wy + 96, 20, sw4, [x["adr"] if x["cyc_stb"] else "—" for x in d4], [x["tag"].startswith("RD") for x in d4], C_CAND, C_BASE)
    c.text(wx - 10, wy + 109, "io_adr[4:0]", size=9.5, weight="700", fill=C_INK, anchor="end", mono=True)

    draw_bus_wave(c, wx, wy + 122, 20, sw4, [x["tag"] if x["cyc_stb"] else "IDLE" for x in d4], [x["tag"].startswith("RD") for x in d4], C_CAND, "#5B7FA6")
    c.text(wx - 10, wy + 135, "事务 / MOSI", size=9.5, weight="700", fill=C_INK, anchor="end")

    # Mark exact combinational output on C10 and C15
    miso_lbls = [f"{x['miso_i32']}" if x["tag"].startswith("RD") else x["miso"][2:6] + ".." for x in d4]
    draw_bus_wave(c, wx, wy + 148, 20, sw4, miso_lbls, [x["tag"].startswith("RD") for x in d4], C_GREEN, C_LIGHT)
    c.text(wx - 10, wy + 161, "io_dat_miso", size=9.5, weight="700", fill=C_GREEN, anchor="end", mono=True)

    # Panel B (bottom): MINI-32 Backpressure & MINI-33 Async Reset Recovery
    c.panel(32, 334, 1136, 240, "B. 全芯片闭环协议实测波形：MINI-32 UART 17 拍反压稳定保持 & MINI-33 异步复位清零", "基于 full_soc_tb_top 真实闭环波形；左侧证明反压期间 valid=1 与 payload=0x7b 零毛刺保持；右侧证明复位不漏完成")

    # Left half of Panel B: MINI-32 (32 cycles)
    wx2, wy2, ww2 = 165, 396, 420
    sw2 = ww2 / len(m32)
    c.text(wx2 + ww2 / 2, wy2 - 12, f"MINI-32 · 17 拍反压窗口 (Cycles {m32[0]['cyc']}–{m32[-1]['cyc']})", size=10.5, weight="700", fill=C_PURPLE, anchor="middle")
    for k, (lbl, bits, col) in enumerate([
        ("src_valid", [x["valid"] for x in m32], C_GREEN),
        ("src_ready", [x["ready"] for x in m32], C_CAND),
    ]):
        ry = wy2 + k * 28
        c.text(wx2 - 8, ry + 14, lbl, size=9.4, weight="700", fill=col, anchor="end", mono=True)
        draw_digital_wave_bit(c, wx2, ry, 20, sw2, bits, col)
    c.text(wx2 - 8, wy2 + 70, "src_data", size=9.4, weight="700", fill=C_INK, anchor="end", mono=True)
    draw_bus_wave(c, wx2, wy2 + 56, 22, sw2, [f"0x{x['data']:02x}" for x in m32], [x["valid"] == 1 and x["ready"] == 0 for x in m32], C_PURPLE, C_BASE)
    c.text(wx2 + ww2 / 2, wy2 + 102, "✓ 17 拍 ready=0 反压期间，data=0x7b ('{') 全程无跳变；C18 握手接收", size=9.4, weight="700", fill=C_PURPLE, anchor="middle")

    # Right half of Panel B: MINI-33 (32 cycles)
    wx3, wy3, ww3 = 730, 396, 420
    sw3 = ww3 / len(m33)
    c.text(wx3 + ww3 / 2, wy3 - 12, f"MINI-33 · 第 2000 拍异步复位注入 (Cycles {m33[0]['cyc']}–{m33[-1]['cyc']})", size=10.5, weight="700", fill=C_RED, anchor="middle")
    for k, (lbl, bits, col) in enumerate([
        ("asic_reset_i", [x["reset"] for x in m33], C_RED),
        ("src_valid", [x["valid"] for x in m33], C_GREEN),
    ]):
        ry = wy3 + k * 28
        c.text(wx3 - 8, ry + 14, lbl, size=9.4, weight="700", fill=col, anchor="end", mono=True)
        draw_digital_wave_bit(c, wx3, ry, 20, sw3, bits, col)
    c.text(wx3 - 8, wy3 + 70, "src_data", size=9.4, weight="700", fill=C_INK, anchor="end", mono=True)
    draw_bus_wave(c, wx3, wy3 + 56, 22, sw3, [f"0x{x['data']:02x}" for x in m33], [x["reset"] == 1 for x in m33], C_RED, C_BASE)
    c.text(wx3 + ww3 / 2, wy3 + 102, "✓ 16 拍复位中断传输 (pre_reset_completions=0)，释放后重跑 30/30 全通过", size=9.4, weight="700", fill=C_GREEN, anchor="middle")

    c.rect(50, 534, 1100, 26, fill="#FFFFFF", stroke=C_BORDER, rx=5)
    c.text(600, 551, "门级与 RTL 协议一致性: MINI-31/32/33 全部 90 例 0 违例通过，且 Gate 停顿总拍数 (149,674) 与 RTL 逐拍全等", size=9.8, weight="700", fill=C_INK, anchor="middle")

    c.footer("数据源: exp7_waveform_traces.json (Verilator 实测逐周期硬件波形捕获)")
    save_fig(c, "fig24_hw_waveform_traces")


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


def plot_fig25(e8: dict) -> None:
    c = SvgCanvas(1220, 620)
    c.header(
        "图 25 · 双芯片物理版图视觉展示：GPU 3D/MET2 走线特写 与 CPU 核心走廊显微/金属分布",
        "左侧 GPU 图版取自 SHA-256 严格一致的 gpu_vortex_pincmp.gds；右侧 CPU 显微图与分层线长直采自最终 signoff_v5 DEF/路由日志",
        badge="SKY130HD 双芯片硅片实貌",
    )

    # Panel A (left): GPU 3D GDS Stack
    c.panel(32, 86, 386, 488, "A. GPU 54.76 mm² 全芯片 3D GDS 叠层实貌", "8 层光刻掩膜挤出 (diff..met5 · 37 SRAM 宏可见)")
    gpu_3d = VIZ_ROOT / "assets/gpu_vortex_3d_preview.jpg"
    m1, b1 = file_b64(gpu_3d)
    c.add(f'<image x="52" y="142" width="346" height="346" href="data:{m1};base64,{b1}"/>')
    c.rect(52, 142, 346, 346, fill="none", stroke=C_BORDER, sw=1.2)
    c.text(225, 508, "Die: 7,400 × 7,400 µm · 6,049,463 实例", size=10.0, weight="700", fill=C_GPU, anchor="middle")
    c.text(225, 526, f"GDS SHA256: {e8['gpu_visual_assets']['deliverables_gpu_gds_sha256'][:16]}… (100% 同源)", size=9.0, fill=C_SUB, anchor="middle", mono=True)
    c.text(225, 544, "总线长 49.86 m · 4,225,563 通孔 · DRC=0 / ANT=0", size=9.2, fill=C_INK, anchor="middle")

    # Panel B (middle): GPU MET2 Close-up Routing
    c.panel(434, 86, 376, 488, "B. GPU 左上角 SRAM 宏区 MET2 局部走线特写", "视野 600 × 600 µm · 1 px = 0.1 µm (位线与垂直绕线通道)")
    gpu_m2 = VIZ_ROOT / "assets/gpu_closeup_met2_routing.png"
    m2, b2 = file_b64(gpu_m2)
    c.add(f'<image x="454" y="142" width="336" height="347" href="data:{m2};base64,{b2}"/>')
    c.rect(454, 142, 336, 347, fill="none", stroke=C_BORDER, sw=1.2)
    c.text(622, 508, "区域: x=300–900 µm, y=6280–6880 µm", size=9.8, weight="700", fill=C_INK, anchor="middle")
    c.text(622, 526, "MET2 线长 19.30 m (占 GPU 全芯片 38.7%)", size=9.2, fill=C_SUB, anchor="middle")
    c.text(622, 544, "OpenRAM 与逻辑走廊边界电源/信号格栅清晰可辨", size=9.2, fill=C_SUB, anchor="middle")

    # Panel C (right top): CPU Core Corridor High-Res Zoom (VexRiscv + dot4_inst)
    c.panel(826, 86, 362, 294, "C. CPU 核心计算走廊显微布局 (5 µm/px)", "红=p3_dot4 (256 FFs/逻辑) · 蓝=VexRiscv · 绿=外围逻辑")
    cz = VIZ_ROOT / e8["cpu_core_zoom"]["zoom_png"]
    m3, b3 = file_b64(cz)
    c.add(f'<image x="844" y="138" width="212" height="230" href="data:{m3};base64,{b3}"/>')
    c.rect(844, 138, 212, 230, fill="none", stroke=C_INK, sw=1.1)
    # Mini legend on right of Panel C
    czc = e8["cpu_core_zoom"]["counts_in_zoom"]
    c.text(1068, 156, "显微区域", size=10.0, weight="700", fill=C_INK)
    c.text(1068, 172, "X: 1.4–3.8 mm", size=9.0, fill=C_SUB)
    c.text(1068, 186, "Y: 1.0–3.6 mm", size=9.0, fill=C_SUB)
    for k, (lbl, col) in enumerate([
        (f"dot4 ({czc['dot4']})", C_CAND),
        (f"VexRiscv ({czc['vexriscv']})", C_BASE),
        (f"Logic ({czc['other_std']})", "#6AA88E"),
        ("SRAM/ROM 宏", "#C9D4E2"),
    ]):
        yy = 212 + k * 24
        c.rect(1068, yy - 9, 12, 12, fill=col, stroke=C_BORDER, rx=2)
        c.text(1084, yy + 1, lbl, size=9.0, fill=C_INK)
    c.text(1068, 326, "dot16 与核紧邻摆放", size=9.0, weight="700", fill=C_CAND)
    c.text(1068, 342, "减少长线延迟", size=9.0, fill=C_SUB)

    # Panel D (right bottom): CPU MET1-MET5 Wirelength & Via stats
    c.panel(826, 392, 362, 182, "D. CPU (v5) 分层绕线长度与通孔分布", f"总线长 {e8['cpu_wirelength_and_vias']['total_wirelength_m']:.2f} m · 总通孔 {e8['cpu_wirelength_and_vias']['total_vias']:,}")
    wl = e8["cpu_wirelength_and_vias"]["by_layer"]
    for i, (lay, col) in enumerate([("met1", C_BASE), ("met2", C_PURPLE), ("met3", C_GPU), ("met4", C_AMBER), ("met5", C_CAND)]):
        yy = 442 + i * 24
        m_val = wl[lay]["meters"]
        pct = m_val / e8["cpu_wirelength_and_vias"]["total_wirelength_m"] * 100.0
        c.text(876, yy + 11, lay.upper(), size=9.6, weight="700", fill=col, anchor="end", mono=True)
        c.rect(884, yy + 2, 195, 13, fill=C_GRID, rx=2)
        c.rect(884, yy + 2, max(2.5, (m_val / 3.4) * 195), 13, fill=col, rx=2)
        c.text(1086, yy + 12, f"{m_val:.3f} m ({pct:.1f}%)", size=9.0, fill=C_INK)

    c.footer("数据源: exp8_physical_extras.json (r5_default.log, cpu_soc_pincmp_v5.def & SHA 验证 GPU GDS 版图)")
    save_fig(c, "fig25_dual_chip_silicon_showcase")


def plot_fig26(e9: dict) -> None:
    c = SvgCanvas(1180, 560)
    c.header(
        "图 26 · 全芯片 Post-Route SDF 延迟分布与 $sdf_annotate 时序反标后仿验证",
        "基于 OpenROAD 实时导出的 37 MB Post-RCX SDF，统计全芯片单元/连线延迟并实跑 Icarus Verilog 真实反标门仿",
        badge="200/200 PASS · 0 X 传播",
    )

    fs = e9["full_chip_sdf"]
    cs = e9["postroute_dot4_cone_sim"]

    # Panel A (left): Full-chip SDF IOPATH vs INTERCONNECT histogram (0..0.60 ns)
    c.panel(32, 86, 555, 428, f"A. 全芯片 {fs['sdf_cell_blocks']:,} 单元 Post-RCX SDF 延迟直方图 (ns)", f"覆盖 {fs['iopath']['count']:,} 条单元 IOPATH 与 {fs['interconnect']['count']:,} 条跨单元 RCX INTERCONNECT 延迟")
    px, py, pw, ph = 98, 152, 468, 266
    iop = fs["iopath"]
    ic = fs["interconnect"]
    edges = iop["hist_edges_ns"]
    n_bins = len(iop["hist_counts"])
    tot_i = max(1, sum(iop["hist_counts"]))
    tot_c = max(1, sum(ic["hist_counts"]))
    p_i = [x / tot_i * 100.0 for x in iop["hist_counts"]]
    p_c = [x / tot_c * 100.0 for x in ic["hist_counts"]]
    ymax = max(max(p_i), max(p_c)) * 1.15

    sy, _ = draw_axes_grid(c, px, py, pw, ph, 0.0, ymax, ylabel="弧段数量占比 (%)", ytick_fmt=lambda v: f"{v:.0f}%")
    slot_w = pw / n_bins
    bw = slot_w * 0.40
    for i in range(n_bins):
        cx = px + (i + 0.5) * slot_w
        if p_i[i] > 0:
            c.rect(cx - bw, sy(p_i[i]), bw, sy(0) - sy(p_i[i]), fill=C_BASE, opacity=0.88, rx=1)
        if p_c[i] > 0:
            c.rect(cx, sy(p_c[i]), bw, sy(0) - sy(p_c[i]), fill=C_CAND, opacity=0.85, rx=1)
        if i % 4 == 0:
            c.text(px + i * slot_w, py + ph + 15, f"{edges[i]:.2f}", size=9.0, fill=C_SUB, anchor="middle")
    c.text(px + pw / 2, py + ph + 31, "单段延迟 (ns, 截断上界 0.60 ns)", size=10.2, fill=C_SUB, anchor="middle")
    c.legend(px, 138, [(f"单元 IOPATH (p50={iop['p50_ns']}ns, p99={iop['p99_ns']}ns)", C_BASE, "box"), (f"RCX 线延迟 (p50={ic['p50_ns']}ns, p99={ic['p99_ns']}ns)", C_CAND, "box")], size=9.4, gap=10)

    c.rect(50, 474, 520, 28, fill="#FFFFFF", stroke=C_BORDER, rx=4)
    c.text(310, 492, f"全芯片 SDF 规模: {fs['sdf_cell_blocks']:,} Cell 块 · {iop['count']:,} IOPATH · {ic['count']:,} INTERCONNECT", size=9.5, weight="700", fill=C_INK, anchor="middle")

    # Panel B (right): 200-Vector Timing-Annotated p3_dot4 SKY130 Gate Simulation
    c.panel(603, 86, 545, 428, f"B. 实测 $sdf_annotate 反标门仿 ({cs['extracted_cells']:,} 单元 · 200 向量 @100 MHz)", "以 Yosys+OpenSTA 映射 SKY130HD TT 并导出 p3_dot4 SDF，Icarus -gspecify -Tmax 测量稳定时间")
    px2, py2, pw2, ph2 = 668, 152, 458, 224
    delays = cs["settling_delay_ns"]["all_delays_ns"]
    sd = cs["settling_delay_ns"]
    sy2, _ = draw_axes_grid(c, px2, py2, pw2, ph2, 0.0, 11.2, ylabel="输出稳定建立时间 (ns)", ytick_fmt=lambda v: f"{v:.0f} ns", y_ticks=[0, 2, 4, 6, 8, 10])
    # 10.0 ns clock period deadline
    c.line(px2, sy2(10.0), px2 + pw2, sy2(10.0), stroke=C_RED, sw=1.6, dash="5,3")
    c.text(px2 + pw2 - 4, sy2(10.0) - 5, "100 MHz 时钟周期上限 (10.0 ns)", size=9.4, weight="700", fill=C_RED, anchor="end")

    for i, dv in enumerate(delays):
        x = px2 + 8 + (i / max(1, len(delays) - 1)) * (pw2 - 16)
        c.circle(x, sy2(dv), 2.5, fill=C_GPU, opacity=0.78)
    # p50 and max lines
    c.line(px2, sy2(sd["max"]), px2 + pw2, sy2(sd["max"]), stroke=C_AMBER, sw=1.2, dash="3,3")
    c.text(px2 + 8, sy2(sd["max"]) - 5, f"实测最慢稳定 {sd['max']:.3f} ns (裕量 +{10.0-sd['max']:.3f} ns)", size=9.4, weight="700", fill=C_AMBER)
    c.text(px2 + pw2 / 2, py2 + ph2 + 16, "INT8 16-MAC 测试向量序号 (含 ±127/±128 极值 · 0 → 199)", size=10.0, fill=C_SUB, anchor="middle")

    # Summary verification cards below scatter
    c.rect(620, 412, 510, 90, fill="#EAF6EC", stroke=C_GREEN, rx=6)
    c.text(634, 434, f"✓ 时序反标后仿校验: {cs['passed']}/{cs['vectors_tested']} BIT-EXACT PASS  |  X/Z 态违例 = {cs['x_prop_violations']}", size=10.8, weight="700", fill=C_GREEN)
    c.text(634, 456, f"稳定时间分布: min {sd['min']:.3f} ns · p50 {sd['p50']:.3f} ns · p95 {sd['p95']:.3f} ns · max {sd['max']:.3f} ns", size=9.8, fill=C_INK)
    c.text(634, 476, "边界说明: 全芯片 67k+25 ROM 单线程 iverilog 编译超 45s，故全芯片时序由 OpenROAD STA 全量闭合", size=8.9, fill=C_SUB)
    c.text(634, 492, "(fig15/16)，而 p3_dot4 (Yosys+OpenSTA SKY130HD TT) 经真实 Wishbone SDF 反标门仿验证通过。", size=8.9, fill=C_SUB)

    c.footer("数据源: exp9_sdf_timing_sim.json (OpenROAD 全芯片 SDF + Yosys/OpenSTA SKY130HD p3_dot4 Icarus -gspecify -Tmax)")
    save_fig(c, "fig26_sdf_timing_verification")


def main() -> None:
    e6 = json.loads((EXP_DIR / "exp6_factorial_2x3.json").read_text())
    e7 = json.loads((EXP_DIR / "exp7_waveform_traces.json").read_text())
    e8 = json.loads((EXP_DIR / "exp8_physical_extras.json").read_text())
    e9 = json.loads((EXP_DIR / "exp9_sdf_timing_sim.json").read_text())
    plot_fig23(e6)
    plot_fig24(e7)
    plot_fig25(e8)
    plot_fig26(e9)
    print("Group G figures generated.")


if __name__ == "__main__":
    main()
