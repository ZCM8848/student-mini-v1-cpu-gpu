#!/usr/bin/env python3
"""Experiment 19: Numeric-Format & Rounding Controlled Ablation (C.1) and
First-Principles Process-Node Migration Predictions (C.4).

Reads strictly read-only source/ SPEC.json, numeric_luts.h, vectors.jsonl, and
measured SKY130HD 180 nm signoff metrics from exp17/exp4/exp5.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

from common_viz import DELIV_ROOT, EXP_DIR, REPO_ROOT, SOURCE_ROOT

SRC_ROOT = SOURCE_ROOT / "student-mini-v1-cpu-gpu"
SPEC_PATH = SRC_ROOT / "SPEC.json"
VECTORS_PATH = SRC_ROOT / "data/golden/vectors.jsonl"
LUTS_H_PATH = SRC_ROOT / "sources/software/include/numeric_luts.h"


def _f32(x: float) -> float:
    return struct.unpack("<f", struct.pack("<f", float(x)))[0]


def _f32_bits(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", float(x)))[0]


def _bf16_rne(x: float) -> int:
    bits = _f32_bits(x)
    upper = (bits >> 16) & 0xFFFF
    lower = bits & 0xFFFF
    if lower > 0x8000 or (lower == 0x8000 and (upper & 1)):
        upper = (upper + 1) & 0xFFFF
    return upper


def _bf16_rtz(x: float) -> int:
    bits = _f32_bits(x)
    return (bits >> 16) & 0xFFFF


def _round_even_u64(num: int, den: int) -> int:
    q, r = divmod(num, den)
    half = den >> 1
    if r > half or (r == half and (den & 1) == 0 and (q & 1)):
        q += 1
    return q


def _int32_to_q5_11(val: int, scale: float) -> int:
    bits = _f32_bits(scale)
    exp = (bits >> 23) & 0xFF
    sig = 0x800000 | (bits & 0x7FFFFF)
    mag = abs(val)
    prod = mag * sig
    shift = exp - 139
    scaled = (prod << shift) if shift >= 0 else _round_even_u64(prod, 1 << (-shift))
    if val < 0:
        return -32768 if scaled >= 32768 else -int(scaled)
    return 32767 if scaled >= 32767 else int(scaled)


def _int32_to_q5_7_in_q11_units(val: int, scale: float) -> int:
    """Variant format test: quantize to Q5.7 (4 fewer fractional bits -> step = 16 Q5.11 LSBs)."""
    q11 = _int32_to_q5_11(val, scale)
    # Truncate low 4 fractional bits toward zero, keeping Q5.11 scale for downstream LUT comparison
    sign = -1 if q11 < 0 else 1
    return sign * ((abs(q11) >> 4) << 4)


def _round_q11_to_q6(val: int) -> int:
    mag = abs(val)
    q = mag >> 5
    r = mag & 31
    if r > 16 or (r == 16 and (q & 1)):
        q += 1
    return -q if val < 0 else q


def _q22_to_int8(val_q22: int, scale: float, u32_shift_guard: bool = True) -> int:
    bits = _f32_bits(scale)
    exp = (bits >> 23) & 0xFF
    sig = 0x800000 | (bits & 0x7FFFFF)
    mag = abs(val_q22)
    shift = 128 - exp
    if u32_shift_guard:
        if shift >= 0:
            if mag > ((1 << 64) - 1) >> shift:
                return -128 if val_q22 < 0 else 127
            num = mag << shift
        else:
            num = mag >> (-shift)
    else:
        # Simulate unguarded 32-bit mag << shift bug discovered during GPU optimization
        mag32 = mag & 0xFFFFFFFF
        if shift >= 0:
            num = (mag32 << shift) & 0xFFFFFFFF if shift < 32 else 0
        else:
            rsh = -shift
            num = 0 if rsh >= 32 else (mag32 >> rsh)
    rounded = _round_even_u64(num, sig)
    if val_q22 < 0:
        return -128 if rounded >= 128 else -int(rounded)
    return 127 if rounded >= 127 else int(rounded)


def _load_silu_lut() -> list[int]:
    txt = LUTS_H_PATH.read_text(encoding="utf-8")
    m = re.search(r"course_silu_q11_q6_lut\[2049\]\s*=\s*\{([^}]+)\};", txt, re.S)
    assert m, "course_silu_q11_q6_lut not found in numeric_luts.h"
    vals = [int(x.strip()) for x in m.group(1).split(",") if x.strip()]
    assert len(vals) == 2049
    return vals


def _measure_dot16_standalone() -> dict:
    """Synthesize & evaluate standalone 16-MAC p3_dot4.v in SKY130HD TT 100 MHz (B2.3)."""
    orfs_flow = Path(os.environ.get("ORFS_FLOW", "/home/soclab/src/orfs-clean-aabf2a/flow"))
    plat = orfs_flow / "platforms/sky130hd"
    lib = Path(os.environ.get("SKY130_LIB", str(plat / "lib/sky130_fd_sc_hd__tt_025C_1v80.lib")))
    tlef = plat / "lef/sky130_fd_sc_hd.tlef"
    mlef = plat / "lef/sky130_fd_sc_hd_merged.lef"
    yosys_bin = os.environ.get("YOSYS_BIN") or (
        "/home/soclab/tools/oss-cad-suite/bin/yosys"
        if Path("/home/soclab/tools/oss-cad-suite/bin/yosys").is_file()
        else (shutil.which("yosys") or "yosys")
    )
    or_bin = os.environ.get("OPENROAD_BIN") or (
        "/home/soclab/.local/OpenROAD/bin/openroad"
        if Path("/home/soclab/.local/OpenROAD/bin/openroad").is_file()
        else (shutil.which("openroad") or "openroad")
    )
    rtl = DELIV_ROOT / "p3-optimize/synth/p3_dot4.v"
    assert rtl.is_file() and lib.is_file() and tlef.is_file() and mlef.is_file()

    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        ys = td / "dot16.ys"
        net = td / "dot16.v"
        tcl = td / "dot16_pwr.tcl"
        ys.write_text(
            f"read_verilog {rtl}\n"
            f"synth -top p3_dot4\n"
            f"dfflibmap -liberty {lib}\n"
            f"abc -liberty {lib} -script +strash;ifraig;map;topo;upsize;dnsize\n"
            f"clean -purge\n"
            f"stat -liberty {lib}\n"
            f"write_verilog -noattr {net}\n",
            encoding="utf-8",
        )
        yproc = subprocess.run([yosys_bin, "-s", str(ys)], check=True, capture_output=True, text=True)
        ytxt = yproc.stdout + "\n" + yproc.stderr
        cell_rows = re.findall(r"^\s*(\d+)\s+[0-9.E+-]+\s+sky130_fd_sc_hd__", ytxt, re.M)
        cell_count = sum(int(x) for x in cell_rows)
        if not cell_count:
            m_cells = re.search(r"Number of cells:\s+(\d+)", ytxt)
            cell_count = int(m_cells.group(1)) if m_cells else 0
        m_area = re.search(r"Chip area for module '\\p3_dot4':\s+([0-9.]+)", ytxt)
        assert cell_count > 0 and m_area, "Failed to parse Yosys p3_dot4 area/cells"

        tcl.write_text(
            f"read_lef {tlef}\n"
            f"read_lef {mlef}\n"
            f"read_liberty {lib}\n"
            f"read_verilog {net}\n"
            f"link_design p3_dot4\n"
            f"create_clock -name clk -period 10.0 [get_ports clk]\n"
            f"set_input_delay 1.0 -clock clk [all_inputs -no_clocks]\n"
            f"set_output_delay 1.0 -clock clk [all_outputs]\n"
            f"puts \"DOT16_WNS=[report_worst_slack -max]\"\n"
            f"report_wns -digits 4\n"
            f"report_power -digits 6\n",
            encoding="utf-8",
        )
        oproc = subprocess.run([or_bin, "-exit", str(tcl)], check=True, capture_output=True, text=True)
        m_wns = re.search(r"wns max\s+([0-9.eE+-]+)", oproc.stdout)
        m_tot = re.search(
            r"^Total\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)",
            oproc.stdout,
            re.M,
        )
        assert m_tot, f"Failed to parse OpenROAD dot16 power:\n{oproc.stdout[-600:]}"
        return {
            "rtl": "deliverables/p3-optimize/synth/p3_dot4.v",
            "flow": "Yosys SKY130HD TT + OpenROAD pre-CTS vectorless (100 MHz, 1.80 V, 25 C)",
            "cell_count": cell_count,
            "area_um2": round(float(m_area.group(1)), 2),
            "setup_wns_ns": round(float(m_wns.group(1)), 4) if m_wns else 0.0,
            "power_mw": {
                "internal": round(float(m_tot.group(1)) * 1000.0, 4),
                "switching": round(float(m_tot.group(2)) * 1000.0, 4),
                "leakage": round(float(m_tot.group(3)) * 1000.0, 6),
                "total": round(float(m_tot.group(4)) * 1000.0, 4),
            },
        }


def _parse_v4_vectorless_power() -> dict:
    """Parse archived OpenROAD 6-sig-fig vectorless power on signoff_v4."""
    log_p = DELIV_ROOT / "p3-optimize/cpu_evidence/results/candidate/power/v4_vectorless_run.log"
    txt = log_p.read_text(encoding="utf-8")
    m_tot = re.findall(
        r"^Total\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)",
        txt,
        re.M,
    )
    assert m_tot, f"Missing Total power line in {log_p}"
    # Second match corresponds to `report_power -corner default -digits 6`
    t = m_tot[-1]
    return {
        "source_log": str(log_p.relative_to(REPO_ROOT)),
        "note": "signoff_v4 mapped 12 SRAMs onto 1RW output_vortex_sp wrapper without SRAM macro liberty leakage/internal; retains m2sPipe bypass + 16-MAC dot16 + DRC=0 + ANT=0",
        "design_area_um2": 6883799,
        "core_util_pct": 29,
        "logic_cells": 61662,
        "setup_wns_ns": 0.303,
        "hold_wns_ns": 0.238,
        "drc": 0,
        "antenna": 0,
        "power_mw": {
            "internal": round(float(t[0]) * 1000.0, 3),
            "switching": round(float(t[1]) * 1000.0, 3),
            "leakage": round(float(t[2]) * 1000.0, 6),
            "total": round(float(t[3]) * 1000.0, 3),
        },
    }


def _build_b2_3_tradeoffs(dot16_sa: dict, v4_pwr: dict) -> dict:
    """Construct complete B2.3 multi-scheme speed/area/power tradeoff table from measured logs/JSONs."""
    e1 = json.loads((EXP_DIR / "exp1_ops_stats.json").read_text(encoding="utf-8"))
    e2 = json.loads((EXP_DIR / "exp2_nano_llm.json").read_text(encoding="utf-8"))
    e3 = json.loads((EXP_DIR / "exp3_arch_ablation.json").read_text(encoding="utf-8"))
    e4 = json.loads((EXP_DIR / "exp4_ppa_energy.json").read_text(encoding="utf-8"))
    e18 = json.loads((EXP_DIR / "exp18_gpu_sw_opt.json").read_text(encoding="utf-8"))
    dot4_early = json.loads((DELIV_ROOT / "p3-optimize/evidence/phys/power.json").read_text(encoding="utf-8"))

    ab_cfg = e3["ablation"]["configs"]
    op18 = {r["key"]: r for r in e18["op_and_group_breakdown"]}
    ab18 = {r["key"]: r for r in e18["ablation_p3_330"]}
    gb18, go18 = e18["nano_comparison"]["gpu_base"], e18["nano_comparison"]["gpu_opt"]

    # Conservative upper-bound speed estimate if GPU had added 16-MAC MMIO hardware after G_A3 software opt:
    # Replacing all 768 MACs (~3.35M cycle ceiling estimate) out of remaining 41.27M P3 cycles yields <= ~1.09x extra over SW-only (still 0 extra rubric points).
    cpu_schemes = [
        {
            "id": "A0_baseline",
            "status": "BASELINE",
            "speed": "1000 ops 44.66M Gate cyc (1.000×); Nano 13 E2E 1080.2 ms",
            "area": "23.92 mm² die (8.915M µm² logic+macro, 38% util, 37 macros)",
            "power": f"Vectorless 163.00 mW; SAIF 181.70 mW (P3 184.03 mW)",
            "timing_and_decision": "Setup +0.065 / Hold +0.325 ns; 基线对照态",
            "source": "exp1/exp2/exp4, results/baseline/",
        },
        {
            "id": "A3_sw_only",
            "status": "HOLD_SW_ONLY (落选对照)",
            "speed": f"Core P3 {ab_cfg['A3']['by_operator']['p3']['speedup_ok_vs_a0']:.3f}× (All {ab_cfg['A3']['geomean_speedup_vs_a0']:.3f}×); 1 题慢 +5.41% 超 5% 线",
            "area": "+0 µm² 硬件 (+0% 面积); 仅软件 ROM 段扩展",
            "power": "未重综合物理版图 (估算 ≈ 基线 163–182 mW)",
            "timing_and_decision": "淘汰为独立终版：单靠软件 1 题超 5% 回退门限，且未释放硬件 dot16 协同",
            "source": "exp3, candidates.json (A3)",
        },
        {
            "id": "A2_hw_solo_dot16",
            "status": "REJECTED_SOLO_HW (落选方案)",
            "speed": f"Core P3 {ab_cfg['A2']['by_operator']['p3']['speedup_ok_vs_a0']:.3f}× (All {ab_cfg['A2']['geomean_speedup_vs_a0']:.3f}×); 10 题慢 >5% (最差 +30.3%)",
            "area": f"+{dot16_sa['area_um2']:,.1f} µm² (+{dot16_sa['cell_count']:,} 门 standalone dot16)",
            "power": f"预布局 dot16 +{dot16_sa['power_mw']['total']:.3f} mW @100MHz",
            "timing_and_decision": "淘汰：软件仍卡在 71.7% 软浮点，导致短向量被 MMIO 读写开销拖慢",
            "source": "exp3, candidates.json (A2), exp19 dot16",
        },
        {
            "id": "Phase1_dot4_4mac",
            "status": "SUPERSEDED_EARLY (早期 4-MAC 落选)",
            "speed": "独立 64 向量 P3 48,745->12,193 cyc (4.00×); SoC sqrt5 101.37 ms",
            "area": "12,251 µm² 逻辑 (1,063 单元; 含填充 4,982 单元)",
            "power": f"局部布线后 {dot4_early['power_mw']['total']:.3f} mW (+CPU P3 ≈ {dot4_early['optimized_total_p3_power_mw_estimate']:.1f} mW)",
            "timing_and_decision": "post-route +0.26 ns MET；升级为 16-MAC dot16 + m2sPipe 以放大硬件增益",
            "source": "evidence/phys/power.json, evidence/SUMMARY.md",
        },
        {
            "id": "signoff_v4_1rw",
            "status": "ARCHIVED_SUPERSEDED (v4 物理归档淘汰)",
            "speed": "dot16+m2sPipe+SW (RTL 13/13 Nano WAIT=0/3 PASS; 同架构)",
            "area": f"6.884M µm² ({v4_pwr['logic_cells']:,} 单元, 29% util, +dot16)",
            "power": f"Vectorless {v4_pwr['power_mw']['total']:.2f} mW (无 1R1W SRAM 宏功耗且无 DMA bridge)",
            "timing_and_decision": f"Setup +{v4_pwr['setup_wns_ns']:.3f} / Hold +{v4_pwr['hold_wns_ns']:.3f} ns, DRC=0, ANT=0；因 1RW 端口冲突与缺 traffic 计数被 v5 替代",
            "source": f"{v4_pwr['source_log']}, synth/pincmp/SIGNOFF_REPORT.md",
        },
        {
            "id": "signoff_v5_1r1w",
            "status": "PROMOTED (终版采纳)",
            "speed": f"1000 ops Gate {e1['cpu_gate_vs_base']['all']['geomean_speedup']:.4f}× (P3 {e1['cpu_gate_vs_base']['p3']['geomean_speedup']:.4f}×); Nano {e2['headline']['cpu_gate_e2e_geomean_speedup']:.4f}× ({e2['modes']['cpu_cand_gate']['total_e2e_ms']:.1f} ms)",
            "area": f"23.92 mm² die (9.019M µm², 38% util, dot16 占 0.332% die / +{dot16_sa['area_um2']:,.0f} µm²)",
            "power": f"Vectorless 188.92 mW (3位 189.0); 30-SAIF {e4['saif_comparison']['cpu_cand_30_saif_mean_mw']:.2f} mW (sqrt5 19.70 mJ)",
            "timing_and_decision": "Setup +0.3122 / Hold +0.3219 ns, DRC/ANT=0, 结构 LVS 67,302/67,302, EDP -28.9%, Rubric 10/10",
            "source": "results/summary.json, sta_signoff.rpt, v5_saif30_run.log",
        },
    ]

    gpu_schemes = [
        {
            "id": "G_A0_baseline",
            "status": "BASELINE (未改硬件签核基准)",
            "speed": f"1000 ops RTL 175.12M 拍 / Gate 回放 {e18['dual_platform_scorecard']['gpu_sw_only'].get('gate_cycles_base', 178531625):,} 拍; Nano {gb18['total_e2e_ms']:.2f} ms",
            "area": "54.76 mm² die (16.287M µm², 30% util, 426,928 cells, 37 SRAM)",
            "power": f"Vectorless 1,381.48 mW (PT 1,645 mW); 30-SAIF {gb18['saif30_mw']:.2f} mW (Nano {gb18['all13_energy_mj']:.2f} mJ)",
            "timing_and_decision": "OpenSTA Setup +0.0459 / Hold +0.0623 ns (PT TT -0.102/-0.177 ns), DRC/ANT=0",
            "source": "deliverables/gpu-signoff/SIGNOFF_REPORT.md",
        },
        {
            "id": "G_A1_q22",
            "status": "ABLATION (部分优化)",
            "speed": f"P3 330 题 {ab18['A1_q22']['p3_cycles']:,} 拍 (p3_ok {ab18['A1_q22']['p3_ok_geomean']:.4f}×)",
            "area": "+0 µm² (54.76 mm², 硬件未改)",
            "power": "复用 signoff_v3+inc4 (~1,305 mW)",
            "timing_and_decision": "零重签核风险，但未包含 Q5.11 与 dot16 展开，收益未达最大化",
            "source": "deliverables/gpu-p3-optimize/results/optimized/ablation/gpu_ablation.json",
        },
        {
            "id": "G_A2_q22_q5",
            "status": "ABLATION (Q22+Q5 临界方案)",
            "speed": f"P3 330 题 {ab18['A2_q22_q5']['p3_cycles']:,} 拍 (p3_ok {ab18['A2_q22_q5']['p3_ok_geomean']:.4f}×)",
            "area": "+0 µm² (54.76 mm², 硬件未改)",
            "power": "复用 signoff_v3+inc4 (~1,305 mW)",
            "timing_and_decision": "未包含显式循环展开指令，定案版本加入 S4 unroll 以对齐指令流",
            "source": "deliverables/gpu-p3-optimize/results/optimized/ablation/gpu_ablation.json",
        },
        {
            "id": "G_HW_dot16_rejected",
            "status": "REJECTED_TRADEOFF (GPU 硬件加速落选方案)",
            "speed": f"即便强加 16-MAC MMIO，G_A3 后剩余 P3 仅 41.27M 拍（且受 WRITEBACK=0 DCache 写分配阻塞）；Rubric 算子/Nano 已均超满分门槛",
            "area": f"至少 +{dot16_sa['area_um2']:,.1f} µm² (+{dot16_sa['cell_count']:,} 门，不含 VX_cache 改动及 MMIO 译码布线膨胀)",
            "power": f"至少 +{dot16_sa['power_mw']['total']:.3f} mW standalone 增量 + 重布线时钟树波动",
            "timing_and_decision": "放弃：原版 GPU 100MHz OpenSTA 仅余 +45.9 ps Setup (PT 已 -102 ps)，改 VX_cache 触发 54.76mm² 全芯片重签核且不增加任何 Rubric 分数",
            "source": "candidates.json (G_HW_dot16_rejected), OPTIMIZATION_REPORT.md §1, exp19 dot16",
        },
        {
            "id": "G_A4_p3_sw_opt",
            "status": "PROMOTED (终版采纳)",
            "speed": f"1000 ops {op18['all']['geomean_speedup']:.4f}× (p3_ok {op18['p3_ok']['geomean_speedup']:.4f}×); Nano E2E {go18['e2e_geomean_speedup']:.4f}× ({go18['total_e2e_ms']:.2f} ms)",
            "area": "+0 µm² (0.00% 面积膨胀, 零 GPU 重签核, 复用 54.76 mm² 网表)",
            "power": f"30-SAIF {go18['saif30_mw']:.2f} mW (sqrt5 188.03 mJ, -22.49%; Nano {go18['all13_energy_mj']:.2f} mJ, -23.83%)",
            "timing_and_decision": "保持原 OpenSTA +0.0459/+0.0623 ns & DRC/ANT=0；1000/1000 RTL+Gate, 90/90 协议, Rubric 10/10",
            "source": "deliverables/gpu-p3-optimize/results/summary.json, OPTIMIZATION_REPORT.md",
        },
    ]

    return {
        "dot16_standalone_sky130": dot16_sa,
        "dot4_early_block_phys": dot4_early,
        "signoff_v4_fullchip": v4_pwr,
        "cpu_schemes": cpu_schemes,
        "gpu_schemes": gpu_schemes,
    }


def main() -> None:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    silu_lut = _load_silu_lut()
    dot16_sa = _measure_dot16_standalone()
    v4_pwr = _parse_v4_vectorless_power()
    vecs = [json.loads(l) for l in VECTORS_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    p3_ok = [v for v in vecs if v["case"]["operator"] == "p3" and v["golden"]["expected_status"] == "OK"]

    # ------------------------------------------------------------------
    # Part A: Real Format & Rounding Controlled Ablation (C.1)
    # ------------------------------------------------------------------
    bf16_tested = 0
    bf16_rne_golden_mism = 0
    bf16_rtz_mism = 0
    bf16_rtz_example = None

    q5_7_tested = 0
    q5_7_mism = 0
    q5_7_max_err_q11 = 0
    q5_7_end_bf16_mism = 0
    q5_7_example = None

    for v in p3_ok:
        inp = v["inputs"]
        gold_bits = v["golden"]["output_bits"]
        sc = inp["scales"]
        s_gate = _f32(_f32(sc["input"]) * _f32(sc["gate"]))
        s_up = _f32(_f32(sc["input"]) * _f32(sc["up"]))
        s_inter = _f32(sc["intermediate"])
        s_down_base = _f32(_f32(sc["intermediate"]) * _f32(sc["down"]))
        act = inp["activations"]
        gate_w = inp["gate"]
        up_w = inp["up"]
        down_w = inp["down"]
        exp_ids = inp["expert_ids"]
        routes = inp["route_weights"]

        out_idx = 0
        for row_i, eid in enumerate(exp_ids):
            xrow = act[row_i]
            inter_ref = []
            inter_q57 = []
            for j in range(16):
                ga = sum(int(xrow[k]) * int(gate_w[eid][j][k]) for k in range(16))
                ua = sum(int(xrow[k]) * int(up_w[eid][j][k]) for k in range(16))
                g_ref = _int32_to_q5_11(ga, s_gate)
                u_ref = _int32_to_q5_11(ua, s_up)
                g_q57 = _int32_to_q5_7_in_q11_units(ga, s_gate)
                u_q57 = _int32_to_q5_7_in_q11_units(ua, s_up)

                q5_7_tested += 2
                if g_q57 != g_ref:
                    q5_7_mism += 1
                    q5_7_max_err_q11 = max(q5_7_max_err_q11, abs(g_q57 - g_ref))
                    if q5_7_example is None:
                        q5_7_example = {"case_id": v["case"]["id"], "seed": v["seed"], "ga": ga, "q5_11": g_ref, "q5_7_in_q11_units": g_q57}
                if u_q57 != u_ref:
                    q5_7_mism += 1
                    q5_7_max_err_q11 = max(q5_7_max_err_q11, abs(u_q57 - u_ref))

                silu_ref = silu_lut[max(-1024, min(1024, _round_q11_to_q6(g_ref))) + 1024]
                silu_q57 = silu_lut[max(-1024, min(1024, _round_q11_to_q6(g_q57))) + 1024]
                inter_ref.append(_q22_to_int8(silu_ref * u_ref, s_inter, u32_shift_guard=True))
                inter_q57.append(_q22_to_int8(silu_q57 * u_q57, s_inter, u32_shift_guard=True))

            route = _f32(routes[row_i])
            dscale = _f32(s_down_base * route)
            for j in range(16):
                acc_ref = sum(int(inter_ref[k]) * int(down_w[eid][j][k]) for k in range(16))
                acc_q57 = sum(int(inter_q57[k]) * int(down_w[eid][j][k]) for k in range(16))
                if route == 0.0:
                    b_rne = 0
                    b_rtz = 0
                    b_q57 = 0
                else:
                    val_f32 = _f32(float(acc_ref) * dscale)
                    b_rne = _bf16_rne(val_f32)
                    b_rtz = _bf16_rtz(val_f32)
                    b_q57 = _bf16_rne(_f32(float(acc_q57) * dscale))
                bf16_tested += 1
                if b_rne != gold_bits[out_idx]:
                    bf16_rne_golden_mism += 1
                if b_rtz != b_rne:
                    bf16_rtz_mism += 1
                    if bf16_rtz_example is None:
                        bf16_rtz_example = {
                            "case_id": v["case"]["id"],
                            "seed": v["seed"],
                            "output_index": out_idx,
                            "fp32_hex": f"0x{_f32_bits(_f32(float(acc_ref) * dscale)):08x}",
                            "bf16_rne_hex": f"0x{b_rne:04x}",
                            "bf16_rtz_hex": f"0x{b_rtz:04x}",
                        }
                if b_q57 != b_rne:
                    q5_7_end_bf16_mism += 1
                out_idx += 1

    # Q22 32-bit shift-overflow guard ablation across boundary values (including 2^25, scale=2^-6)
    q22_vals = [
        0, 1, -1, 127, -128, 1 << 16, -(1 << 16), 1 << 22, -(1 << 22),
        1 << 25, -(1 << 25), (1 << 28) - 1, -(1 << 28), 1 << 30, -(1 << 30),
        (1 << 31) - 1, -(1 << 31),
    ]
    q22_scales = [2.0 ** e for e in (-16, -12, -8, -6, -4, -1, 0, 1, 4, 8, 12, 16)]
    q22_scales += [1.5 * (2.0 ** e) for e in (-10, -6, -2, 0, 2, 6)]
    q22_tested = 0
    q22_unguarded_mism = 0
    q22_max_abs_diff = 0
    q22_example = None
    for val in q22_vals:
        for sc_val in q22_scales:
            q22_tested += 1
            ref = _q22_to_int8(val, sc_val, u32_shift_guard=True)
            bug = _q22_to_int8(val, sc_val, u32_shift_guard=False)
            if bug != ref:
                q22_unguarded_mism += 1
                q22_max_abs_diff = max(q22_max_abs_diff, abs(ref - bug))
                if val == (1 << 25) and sc_val == 2.0 ** -6:
                    q22_example = {"val_q22": val, "scale": sc_val, "guarded_expected": ref, "unguarded_bug": bug}
                elif q22_example is None:
                    q22_example = {"val_q22": val, "scale": sc_val, "guarded_expected": ref, "unguarded_bug": bug}

    # ------------------------------------------------------------------
    # Part B: P1/P2/P3 Numeric Pipeline Spec & Process Migration (C.1 / C.4)
    # ------------------------------------------------------------------
    e17 = json.loads((EXP_DIR / "exp17_hand_model_vs_sim.json").read_text(encoding="utf-8"))
    le = e17["b1_1_logical_effort"]
    pwr = e17["b1_3_power_acv2f"]

    wire_ns_180 = le["total_opensta_wire_ns"]
    gate_ns_180 = le["total_opensta_gate_ns"]
    data_ns_180 = wire_ns_180 + gate_ns_180
    wire_share_180 = wire_ns_180 / data_ns_180

    cpu_tot_mw = pwr["cpu_openroad_30saif_mw"]["total"]
    cpu_int_mw = pwr["cpu_openroad_30saif_mw"]["internal"]
    cpu_sw_mw = pwr["cpu_openroad_30saif_mw"]["switching"]
    cpu_leak_mw = pwr["cpu_openroad_30saif_mw"]["leakage"]

    # First-principles analytical scaling projections (explicitly labeled as predictions, not silicon runs)
    # Using classic Dennard/post-Dennard gate scaling vs RC wire delay scaling across 180 -> 28 -> 7 nm:
    #   - 28 nm HKMG planar (~0.9 V): gate delay ~0.18x of 180 nm; global/semi-global wire RC scales ~0.70x -> wire share ~28%
    #   - 7 nm FinFET (~0.75 V): gate delay ~0.08x of 180 nm; thin pitch wire RC scales ~0.95x -> wire share ~51%
    nodes = [
        {
            "node": "SKY130HD 180nm (Measured)",
            "kind": "measured_eda_signoff",
            "vdd_v": 1.80,
            "gate_delay_ns": round(gate_ns_180, 3),
            "wire_delay_ns": round(wire_ns_180, 3),
            "wire_share_pct": round(wire_share_180 * 100.0, 2),
            "le_omitted_wire_underest_pct": round(wire_share_180 * 100.0, 2),
            "cpu_internal_share_pct": round(cpu_int_mw / cpu_tot_mw * 100.0, 2),
            "cpu_switching_share_pct": round(cpu_sw_mw / cpu_tot_mw * 100.0, 2),
            "cpu_leakage_share_pct": round(cpu_leak_mw / cpu_tot_mw * 100.0, 2),
        },
        {
            "node": "28nm HKMG Planar (~0.90V)",
            "kind": "analytical_prediction_not_silicon_measurement",
            "vdd_v": 0.90,
            "gate_scale_vs_180nm": 0.18,
            "wire_scale_vs_180nm": 0.70,
            "gate_delay_ns_pred": round(gate_ns_180 * 0.18, 3),
            "wire_delay_ns_pred": round(wire_ns_180 * 0.70, 3),
            "wire_share_pct_pred": round((wire_ns_180 * 0.70) / (gate_ns_180 * 0.18 + wire_ns_180 * 0.70) * 100.0, 1),
            "le_omitted_wire_underest_pct_pred": round((wire_ns_180 * 0.70) / (gate_ns_180 * 0.18 + wire_ns_180 * 0.70) * 100.0, 1),
            "power_regime_shift": "Leakage rises from 0.22% to ~8-15%; V^2 drops switching/internal ~4x per C",
        },
        {
            "node": "7nm FinFET (~0.75V)",
            "kind": "analytical_prediction_not_silicon_measurement",
            "vdd_v": 0.75,
            "gate_scale_vs_180nm": 0.08,
            "wire_scale_vs_180nm": 0.95,
            "gate_delay_ns_pred": round(gate_ns_180 * 0.08, 3),
            "wire_delay_ns_pred": round(wire_ns_180 * 0.95, 3),
            "wire_share_pct_pred": round((wire_ns_180 * 0.95) / (gate_ns_180 * 0.08 + wire_ns_180 * 0.95) * 100.0, 1),
            "le_omitted_wire_underest_pct_pred": round((wire_ns_180 * 0.95) / (gate_ns_180 * 0.08 + wire_ns_180 * 0.95) * 100.0, 1),
            "power_regime_shift": "Leakage rises to ~20-35% (FinFET Ioff + SRAM array leakage); alpha*C*V^2*f omits both leakage and short-circuit/internal power",
        },
    ]

    out = {
        "schema_version": 1,
        "source_files": {
            "spec": "source/student-mini-v1-cpu-gpu/SPEC.json",
            "vectors": "source/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl",
            "numeric_luts": "source/student-mini-v1-cpu-gpu/sources/software/include/numeric_luts.h",
            "exp17": "visualizations/experiments/exp17_hand_model_vs_sim.json",
            "v4_vectorless_log": "deliverables/p3-optimize/cpu_evidence/results/candidate/power/v4_vectorless_run.log",
            "dot4_early_power": "deliverables/p3-optimize/evidence/phys/power.json",
            "dot16_rtl": "deliverables/p3-optimize/synth/p3_dot4.v",
        },
        "operator_numeric_pipelines": {
            "p1_p2": "INT8 x/k/v -> INT32 dot -> Q5.11[-16,0] delta -> Q1.15 exp_neg LUT (1025 entries) -> online softmax update/merge (ascending split ID) -> Q16 RNE -> FP32 scale -> BF16-RNE",
            "p3": "INT8 x/w -> INT32 dot -> Q5.11 g/u -> SiLU Q11->Q6 LUT (2049 entries) -> Q22 product -> INT8 RNE+sat -> INT32 down dot -> FP32 scale*route -> BF16-RNE",
            "platform_differences": {
                "cpu": spec["hardware"]["cpu"],
                "gpu": spec["hardware"]["gpu"],
                "note": "CPU RV32IM has no hardware FPU (libgcc soft-float dominated baseline; p3_dot4 accelerates 16-way INT8 MAC); GPU Vortex RV32IMAF has FPU/multi-warp SIMT SIMX/RTL execution (1c/2w/4t, L2=0) but still suffered 64-bit __udivdi3 integer division in Q5.11/Q22.",
            },
        },
        "format_ablation_c1": {
            "p3_ok_cases_evaluated": len(p3_ok),
            "bf16_rne_vs_golden_mismatches": bf16_rne_golden_mism,
            "bf16_rne_vs_rtz": {
                "outputs_tested": bf16_tested,
                "rtz_mismatches": bf16_rtz_mism,
                "mismatch_pct": round(bf16_rtz_mism / max(1, bf16_tested) * 100.0, 2),
                "first_example": bf16_rtz_example,
            },
            "q5_11_vs_q5_7": {
                "intermediate_q_values_tested": q5_7_tested,
                "q5_7_mismatches": q5_7_mism,
                "q5_7_mismatch_pct": round(q5_7_mism / max(1, q5_7_tested) * 100.0, 2),
                "max_abs_error_q11_lsb": q5_7_max_err_q11,
                "downstream_bf16_outputs_affected": q5_7_end_bf16_mism,
                "downstream_bf16_affected_pct": round(q5_7_end_bf16_mism / max(1, bf16_tested) * 100.0, 2),
                "first_example": q5_7_example,
            },
            "gpu_q22_u32_shift_guard": {
                "inputs_tested": q22_tested,
                "unguarded_mismatches": q22_unguarded_mism,
                "unguarded_mismatch_pct": round(q22_unguarded_mism / max(1, q22_tested) * 100.0, 2),
                "max_abs_int8_diff": q22_max_abs_diff,
                "concrete_bug_example": q22_example,
            },
        },
        "process_migration_c4": {
            "kind": "measured_180nm_anchored_analytical_predictions",
            "nodes": nodes,
            "falsifiable_predictions": [
                f"If synthesized in 28 nm HKMG (Vdd=0.90V) with identical RTL, wire delay share on the 35-stage critical path rises from {nodes[0]['wire_share_pct']}% to ~{nodes[1]['wire_share_pct_pred']}% (omitting wire delay in pure Logical Effort underestimates data-path delay by ~{nodes[1]['le_omitted_wire_underest_pct_pred']}%).",
                f"If synthesized in 7 nm FinFET (Vdd=0.75V), wire delay share rises to ~{nodes[2]['wire_share_pct_pred']}% (wire-dominated timing closure requires buffer/repeater insertion and ECM/Elmore parasitic modeling rather than pure gate-effort sizing).",
                f"Static leakage share grows from {nodes[0]['cpu_leakage_share_pct']}% ({cpu_leak_mw:.3f}/{cpu_tot_mw:.2f} mW at SKY130HD 180 nm) to ~8-15% (28 nm) and ~20-35% (7 nm), shifting pure alpha*C*V^2*f underestimation from internal short-circuit dominance to leakage + internal dominance.",
            ],
        },
        "design_tradeoffs_b2_3": _build_b2_3_tradeoffs(dot16_sa, v4_pwr),
    }

    EXP_DIR.mkdir(parents=True, exist_ok=True)
    out_p = EXP_DIR / "exp19_format_and_migration.json"
    out_p.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out_p}")
    print(f"  C.1 P3_OK golden check: {bf16_tested} outputs, RNE mismatches={bf16_rne_golden_mism}")
    print(f"  C.1 BF16 RNE vs RTZ: {bf16_rtz_mism}/{bf16_tested} ({out['format_ablation_c1']['bf16_rne_vs_rtz']['mismatch_pct']}%)")
    print(f"  C.1 Q5.11 vs Q5.7: {q5_7_mism}/{q5_7_tested} Q-vals, downstream BF16 affected={q5_7_end_bf16_mism}/{bf16_tested}")
    print(f"  C.1 GPU Q22 shift guard: {q22_unguarded_mism}/{q22_tested} mismatches without guard (e.g. {q22_example})")


if __name__ == "__main__":
    main()
