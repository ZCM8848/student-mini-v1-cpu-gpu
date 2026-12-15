#!/usr/bin/env python3
"""Generate visualizations/gallery.html indexing all 37 figures and verify SVG/PNG presence."""
from __future__ import annotations

import html
import json
from pathlib import Path

from common_viz import EXP_DIR, FIG_DIR, VIZ_ROOT

FIGURES = [
    ("Group A · 1000 题算子统计与协议资格", [
        ("fig01_ops_geomean_ci", "图 1 · 1000 题算子加权提速（±95% Bootstrap CI）与双平台总周期对比", "Gate 总体 1.85× / P3 5.56×；总硬件周期由 44.66M 降至 13.94M (-68.8%)；Sign Test p=9.13e-252。"),
        ("fig02_ops_1000_strip_cdf", "图 2 · 1000 题逐题加速比分布、CDF 与 RTL/门级一致性", "1000 点全量实测无降采样；最小单题比 0.991×，>5% 退化 0 例；RTL 与门级斜率紧贴 1:1。"),
        ("fig03_category_matrix_protocol", "图 3 · 四类测试矩阵与 CPU MINI-31/32/33 协议握手/复位恢复资格验证", "基础/数值边界/非法布局/协议恢复四大类均 100% PASS；MINI-31/32/33 RTL 与 Gate 均 90/90 PASS，累计受控停顿 149,674 拍。"),
    ]),
    ("Group B · NanoChat LLM 推理指标（MLPerf 口径）", [
        ("fig04_nano_sqrt5_timeline", "图 4 ·「根号五等于几？」对齐时间轴与硬件时间 vs 仿真墙钟分离", "4 种执行 mode 逐位一致诚实拒答；严守 100 MHz 硬件毫秒 (100.5 ms) 与仿真器宿主墙钟 (390 s) 分离。"),
        ("fig05_nano_13sessions_speedup", "图 5 · 13 段 NanoChat 会话逐题 E2E 时延构成与提速对比", "13 个独立闭环会话总耗时 1080.2 → 876.8 ms（几何平均 1.24×，MoE FFN 算子 7.42×）。"),
        ("fig06_llm_serving_distributions", "图 6 · 学界与工业界 LLM 推理服务指标评估（TTFT / TPOT / ITL 与吞吐率）", "TTFT p50 31.1→23.3 ms、TPOT p50 7.6→6.4 ms、ITL p95 7.94 ms；含/去 EOS 输出吞吐 104.9 / 90.1 tok/s。"),
    ]),
    ("Group C · 微架构剖析、Amdahl 消融与 Roofline", [
        ("fig07_profiling_hotspots", "图 7 · 优化前剖析定位：双平台算子占比与函数级热点拆解", "CPU P3 占比 75.8–78.7%，其中软浮点+q5/q22 缩放占过半；GPU P1/P2 64 位软除法占比 59%。"),
        ("fig08_ablation_amdahl_synergy", "图 8 · CPU 消融实验（A0→A4）与 Amdahl 超可加协同归因", "仅开 dot16 (A2) 仅 1.07×，仅 SW (A3) 3.21×；软件先清除瓶颈释放 42% MAC 后，软硬合力超线性冲至 5.54×。"),
        ("fig09_cpi_traffic_roofline", "图 9 · CPI/访存流量归因、OLS 解析预测模型与 Roofline 算术强度分析", "指令减少贡献 90.0%、CPI 贡献 10.0%、总线流量降 75.8%；门级 OLS 留出 MAPE <3.2%；Roofline 显著右上方爬升。"),
    ]),
    ("Group D · 功耗、能耗账本与 ISSCC PPA Pareto 前沿", [
        ("fig10_power_30saif_breakdown", "图 10 · 同口径功耗对照（Vectorless 与 30-SAIF 门级功耗拆解）", "严守 Vectorless-vs-Vectorless (163→189 mW) 与 SAIF-vs-SAIF (181.7→195.9 mW)；GPU 30-SAIF 1305.0 mW。"),
        ("fig11_energy_per_op_and_token", "图 11 · 能耗账本：单次算子能耗 (µJ) 与 LLM 每 Token 能耗 (mJ/tok)", "P3 单次能耗由 195.9 降至 30.9 µJ (-84.2%)；13 会话总能量降 12.5%，仅 1.87 mJ/tok (535.5 tok/J)。"),
        ("fig12_ppa_pareto_edp", "图 12 · ISSCC/MLPerf 多目标 PPA Pareto 前沿与复合优值", "CPU 候选 v5 严格 Pareto 支配基线与 GPU：EDP 降 28.9%，达成 535.5 tok/s/W 与 4.39 tok/s/mm²。"),
    ]),
    ("Group E · 物理版图、Post-RCX STA、多角 Fmax 与答辩看板", [
        ("fig13_dual_die_floorplan_scale", "图 13 · 双芯片 1:1 真实物理版图规划与硅片面积构成", "CPU 5.2×4.6 mm (23.92 mm², 38% util) vs GPU 7.4×7.4 mm (54.76 mm², 30% util)，各含 37 颗硬核宏。"),
        ("fig14_cpu_layout_density_anatomy", "图 14 · CPU 候选核 (signoff_v5_1r1w) 空间密度与布线分布热力图", "50 µm 网格直采自 292 MB DEF，清晰呈现逻辑走廊、宏边界与高密交叉走线走廊。"),
        ("fig15_sta_slack_critical_path", "图 15 · Post-RCX 静态时序裕量分布与真实关键路径拆解", "前 1000 条 Setup (+0.312~0.86 ns) 与 Hold (+0.322+ ns) 全正 MET；拆解 12.27 ns 真实关键路径逻辑与 RCX 线延迟。"),
        ("fig16_multicorner_fmax_sensitivity", "图 16 · 多 PVT Corner 时序灵敏度与极限主频 Fmax", "TT/FF 四角 103.2–120.1 MHz 全达标；诚实披露标准单元慢角 ss_100C_1v60 下 Fmax 为 51.6 MHz 及宏库 TT 边界。"),
        ("fig17_signoff_closure_and_gates", "图 17 · 双芯片物理签核闭合清单、CPU 16/16 晋升门控与 Rubric 矩阵", "DRC=0、Antenna=0、LVS=PASS、PDN=PASS、Pin 100% 兼容、16/16 门控全 TRUE，客观项与理解证据就绪。"),
        ("fig18_cpu_vs_gpu_executive_dashboard", "图 18 · 16:9 答辩汇报项目全景总结看板", "汇聚 1.85×/5.56×/1.24×/-28.9% 核心 KPI、Amdahl 协同、三方对照表与可信度/复现声明。"),
    ]),
    ("Group F · 微架构机理、工程迭代轨迹与跨层级归因", [
        ("fig19_arch_and_p3_dataflow", "图 19 · CPU 软硬件协同微架构拓扑与 P3 算子数据流优化对比", "展示 VexRiscv m2sPipe 旁路、p3_dot4 (0xF0001000) 零等待挂载、12 SRAM + 25 ROM 宏与 P3 去浮点/16-MAC 数据流重组。"),
        ("fig20_signoff_convergence_history", "图 20 · 双芯片物理签核真实收敛历程：Antenna / DRC 违例逐轮清零曲线", "CPU v5 (R0→R5: 438→0 nets) 与 GPU inc4 (1271→0 nets) 的真实天线/DRC 清零轨迹，所有阶段严格 DRC=0。"),
        ("fig21_candidate_genealogy", "图 21 · 候选演进谱系、失败淘汰记录与晋升决策树 (A0 → A4 → signoff_v5_1r1w)", "完整呈现软件路径、dot16 演进、v4 1RW 端口退化修复至最终 signoff_v5_1r1w 全胜晋升的工程迭代树。"),
        ("fig22_four_quadrant_cross_layer", "图 22 · 四象限跨层级（RTL vs Gate × Base vs Cand）周期拆解与差异归因", "实测 RTL/门级四象限 P0–P3 周期对照：基线几乎恒等 (0.14%)，候选因 iBus wait-state 差 1.24%（P3 仍达 5.56×）。"),
    ]),
    ("Group G · 全因子正交因果、真实波形、双芯片版图与 SDF 后仿", [
        ("fig23_factorial_2x3_orthogonal", "图 23 · 完整 2³ 正交全因子消融（8/8 角实测）与 Yates 主/交互效应分解", "新增 3 个缺失正交角后实跑全 8/8 角 (0/1000 失配)；Yates 分解确立 F3 (-55.0%)、F2 (-7.5%) 与 F2×F3 (-2.35%) 因果闭合。"),
        ("fig24_hw_waveform_traces", "图 24 · Verilator 实测数字逻辑波形显微记录：p3_dot4 Wishbone 突发与 MINI-32/33 协议波形", "捕获 p3_dot4 18 拍突发读写 (-2)、MINI-32 17 拍 ready=0 零毛刺反压保持与 MINI-33 第 2000 拍异步复位清零恢复。"),
        ("fig25_dual_chip_silicon_showcase", "图 25 · 双芯片物理版图视觉展示：GPU 3D/MET2 走线特写 与 CPU 核心走廊显微/金属分布", "融入 SHA-256 同源验证的 GPU 3D 叠层、MET2 局部走线特写、CPU 5 µm/px 核心显微图与 6.75 m 分层线长分布。"),
        ("fig26_sdf_timing_verification", "图 26 · 全芯片 Post-Route SDF 延迟分布与 $sdf_annotate 时序反标后仿验证", "统计 67,301 单元全芯片 SDF (159,978 IOPATH + 167,260 RCX) 并以 Icarus -gspecify -Tmax 实跑 200 向量 200/200 PASS (4.31–5.71 ns < 10.0 ns)。"),
    ]),
    ("Group H · 静态 IR-Drop/EM 电源完整性与 CPU GDS/模块面积拆解", [
        ("fig27_power_grid_irdrop_em", "图 27 · 电源完整性签核：OpenROAD PDNSim 静态 IR-Drop 压降与 EM 电流密度分析", "全网格 C4 与 8-Pad 周边打线压力测试均满足 100% 连通与远低于 5% (90 mV) 签核门限，附全芯片 1.25M 支路 EM 热力分布。"),
        ("fig28_cpu_gds_and_area_breakdown", "图 28 · CPU (v5) KLayout 真实 GDS 版图与全芯片模块/硅片面积开销精确拆解", "真实 GDS 全芯片与 140×140 µm dot4 核心微距渲染，搭配 ODB 全实例与 Yosys p3_dot4 精准硅片面积 ROI 账本。"),
    ]),
    ("Group I ·「零 NRE 原位替换」引脚/晶圆经济性与 2D 电-功-热场", [
        ("fig29_pin_compat_dropin_microscope", "图 29 ·「零 NRE 原位热替换」实证：321 根顶层信号引脚 100% 坐标/金属层精确叠合", "对比冻结基线 6_final.def.gz 与 v5 DEF，321/321 引脚偏差 ≤0.0020 µm，封装/PCB/Die 零改动原位替换。"),
        ("fig30_wafer_map_silicon_economics", "图 30 · 200 mm 晶圆排片图与「零硅片税」制造经济学 (Gross / Good DPW)", "CPU 1,127 vs GPU 483 颗/片实尺度排片与 Murphy 良率建模；v5 零扩片税实现较 GPU 4.47× 单位硅成本吞吐领先。"),
        ("fig31_power_density_thermal_map", "图 31 · 全芯片 2D 功率密度分布与 QFN-48 稳态热扩散场仿真 (电-功-热物理闭环)", "直采 OpenROAD 1.76M 实例功耗并求 2D 热扩散场：均功率密度仅 8.19 mW/mm²（GPU 2.91×），片内温差梯度仅 0.84 °C。"),
    ]),
    ("Group J · 指令 DNA 光谱、隐藏维度扩展率与边缘产品续航", [
        ("fig32_rv32im_instruction_dna", "图 32 · RV32IM 指令级执行 DNA 光谱与 64-Bin 实时硬件流水线指纹", "逐周期解码 330 题 P3 退休指令与停顿：软浮点占比由 71.7% 骤降至 10.2%，可视化展现 64-bin 真实执行 DNA 条形码。"),
        ("fig33_hidden_dim_scaling_dcache", "图 33 · 隐藏维度扩展定律 (Scaling Law) 与 4 KB D-Cache 缓存拐点相图", "自编译裸机 RV32IM 微基准扫描 d=16..256，揭示 d>64 (4 KB D-Cache 墙) 后的 CPI 演化与 dot16 边际增效。"),
        ("fig34_edge_hci_and_battery_autonomy", "图 34 · 边缘产品级落地换算：人类交互响应红线 (HCI) 与纽扣/穿戴电池续航推演", "23.3 ms TTFT 快过 Nielsen 100 ms 线 4.3×，104.9 tok/s 超极速阅读 5.8×；500 mAh 电池可运行 42.8 万轮对话。"),
    ]),
    ("Group K · 商业 EDA 独立交叉验证（Synopsys + Cadence）", [
        ("fig35_commercial_crossval", "图 35 · 独立商业 EDA 交叉验证：Synopsys + Cadence vs OpenROAD/OpenSTA", "PrimeTime 42 条同路径相关性（CPU +0.385/+0.279 ns MET；实查 GPU PARA-124=0），Formality(17,257)+Conformal(16,327) 双商业等价与 VCS 黄金复现。"),
    ]),
    ("Group L · 第一性原理手算建模与 GPU 纯软件优化", [
        ("fig36_hand_models_vs_eda", "图 36 · 第一性原理手算物理模型 vs EDA 签核仿真（Checklist B1 & B3）", "B1.1 Logical Effort (35 级 +14.6%)、B1.2 SPEF 广义 Elmore (+9.5%) vs 0.5RC、B1.3 alpha*C*V^2*f vs 30-SAIF/PT PX 与 B3.1 时序公式代换。"),
        ("fig37_gpu_p3_sw_opt_and_ablation", "图 37 · GPU P3 纯软件优化加速、9 变体消融与双平台 A+D 满分全景", "不改硬件 1,000 算子 1.236x (P3_ok 2.390x)、Nano 13 E2E 1.323x (能耗 -23.8%)、Q22+Q5 消融归因与 GPU PT 3-Corner/PX 补充签核。"),
    ]),
]


def main() -> None:
    missing = []
    sections_html = []
    for gname, items in FIGURES:
        cards = []
        for stem, title, desc in items:
            svg_p = FIG_DIR / f"{stem}.svg"
            png_p = FIG_DIR / f"{stem}.png"
            if not svg_p.exists() or svg_p.stat().st_size == 0:
                missing.append(str(svg_p))
            if not png_p.exists() or png_p.stat().st_size == 0:
                missing.append(str(png_p))
            cards.append(
                f'<div class="card">'
                f'  <div class="card-head">'
                f'    <h3>{html.escape(title)}</h3>'
                f'    <div class="links">'
                f'      <a href="figures/{stem}.png" target="_blank">PNG (HiDPI)</a>'
                f'      <a href="figures/{stem}.svg" target="_blank">SVG (矢量)</a>'
                f'    </div>'
                f'  </div>'
                f'  <p class="desc">{html.escape(desc)}</p>'
                f'  <a href="figures/{stem}.png" target="_blank">'
                f'    <img src="figures/{stem}.png" loading="lazy" alt="{html.escape(title)}"/>'
                f'  </a>'
                f'</div>'
            )
        sections_html.append(f'<section><h2>{html.escape(gname)}</h2><div class="grid">{"".join(cards)}</div></section>')

    if missing:
        raise FileNotFoundError(f"Missing/empty figure outputs: {missing}")

    e1 = json.loads((EXP_DIR / "exp1_ops_stats.json").read_text())
    e2 = json.loads((EXP_DIR / "exp2_nano_llm.json").read_text())
    e4 = json.loads((EXP_DIR / "exp4_ppa_energy.json").read_text())

    page = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<title>SOC 最终交付独立评测与可视化图库 (37 Figures)</title>
<style>
  body {{ font-family: "Noto Sans CJK SC", "DejaVu Sans", system-ui, sans-serif; background: #faf9f5; color: #1e1d1a; margin: 0; padding: 28px 36px; }}
  header {{ border-bottom: 2px solid #dfd9cc; padding-bottom: 16px; margin-bottom: 24px; }}
  h1 {{ margin: 0 0 6px 0; font-size: 24px; }}
  .sub {{ color: #5f5b53; font-size: 13px; margin: 0 0 12px 0; }}
  .kpis {{ display: flex; flex-wrap: wrap; gap: 12px; }}
  .kpi {{ background: #fff; border: 1px solid #dfd9cc; border-radius: 8px; padding: 10px 14px; font-size: 12.5px; }}
  .kpi strong {{ color: #c84b31; font-size: 16px; margin-right: 6px; }}
  h2 {{ font-size: 18px; border-left: 4px solid #c84b31; padding-left: 10px; margin: 28px 0 14px 0; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(520px, 1fr)); gap: 18px; }}
  .card {{ background: #fff; border: 1px solid #dfd9cc; border-radius: 10px; padding: 14px; box-shadow: 0 1px 3px rgba(0,0,0,0.04); }}
  .card-head {{ display: flex; justify-content: space-between; align-items: baseline; gap: 10px; }}
  .card-head h3 {{ margin: 0; font-size: 14px; }}
  .links {{ white-space: nowrap; font-size: 12px; }}
  .links a {{ color: #3b6998; text-decoration: none; margin-left: 8px; border: 1px solid #dfd9cc; padding: 2px 7px; border-radius: 4px; }}
  .desc {{ color: #5f5b53; font-size: 12px; margin: 6px 0 10px 0; line-height: 1.45; }}
  .card img {{ width: 100%; height: auto; border: 1px solid #ebe7df; border-radius: 6px; display: block; }}
</style>
</head>
<body>
<header>
  <h1>SOC 最终交付独立评测与可视化图库（CPU signoff_v5_1r1w &amp; GPU gpu_vortex_pincmp）</h1>
  <p class="sub">全部 37 张图版（SVG 矢量 + HiDPI PNG）均直接计算自最终提交至 GitHub main 的 deliverables/ 产物（19 组实验数据包，含 <a href="report_tables.md">report_tables.md</a>）；配套学术指标调研见 <a href="metrics_survey.md">metrics_survey.md</a>。</p>
  <div class="kpis">
    <div class="kpi"><strong>{e1["cpu_gate_vs_base"]["all"]["geomean_speedup"]:.2f}×</strong>1000 题门级总提速 (P3 {e1["cpu_gate_vs_base"]["p3"]["geomean_speedup"]:.2f}×)</div>
    <div class="kpi"><strong>{e2["headline"]["cpu_gate_e2e_geomean_speedup"]:.2f}×</strong>Nano 13 会话 E2E 提速</div>
    <div class="kpi"><strong>{e4["fom_nano_13"]["cpu_cand_gate"]["tok_per_joule_with_eos"]:.1f} tok/J</strong>CPU 候选能效 (EDP -28.9%)</div>
    <div class="kpi"><strong>90/90 PASS</strong>MINI-31/32/33 RTL &amp; Gate 协议</div>
    <div class="kpi"><strong>0 违例</strong>CPU &amp; GPU DRC/Ant/结构LVS/PDN</div>
  </div>
</header>
{"".join(sections_html)}
</body>
</html>
"""
    out = VIZ_ROOT / "gallery.html"
    out.write_text(page)
    print(f"Verified 37/37 SVG+PNG pairs and wrote {out}")


if __name__ == "__main__":
    main()
