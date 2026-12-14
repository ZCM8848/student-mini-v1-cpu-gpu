#!/usr/bin/env python3
"""Experiment 6: Complete 2^3 (8/8 corners) orthogonal factorial ablation on deliverables RTL/firmware.
Factors: F1 = m2sPipe bypass (VexRiscv_Full_4k vs VexRiscv_baseline), F2 = dot16 HW+FW, F3 = SW S1-S7 opt.
"""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
from pathlib import Path

from common_viz import DELIV_ROOT, EXP_DIR

HARNESS = DELIV_ROOT / "p3-optimize/cpu_evidence/harness"
SYNTH = DELIV_ROOT / "p3-optimize/synth"
SCRATCH = DELIV_ROOT / "p3-optimize/cpu_evidence/scratch"
RTL_VER = SYNTH / "pincmp/rtl_verify"


def find_verilator() -> str:
    return os.environ.get("VERILATOR_BIN") or shutil.which("verilator") or "/usr/bin/verilator"


def build_core_sim(name: str, vex_v: Path, work_root: Path) -> Path:
    mdir = work_root / f"obj_{name}"
    mdir.mkdir(parents=True, exist_ok=True)
    verilator = find_verilator()
    cmd_v = [
        verilator, "--cc", "--exe",
        "-Wno-fatal", "-Wno-WIDTH", "-Wno-CASEINCOMPLETE", "-Wno-UNOPTFLAT",
        "-Wno-UNUSEDPARAM", "-Wno-TIMESCALEMOD",
        "--top-module", "p3_core_dot16_top",
        "-Mdir", str(mdir),
        "-CFLAGS", "-O2",
        str(HARNESS / "tb_core_profile_ablation.cpp"),
        str(RTL_VER / "p3_core_dot16_top.v"),
        str(vex_v),
        str(SYNTH / "p3_dot4.v"),
    ]
    r1 = subprocess.run(cmd_v, capture_output=True, text=True)
    if r1.returncode != 0:
        raise RuntimeError(f"Verilator failed for {name}:\n{r1.stderr[-1200:]}")
    r2 = subprocess.run(["make", "-C", str(mdir), "-f", "Vp3_core_dot16_top.mk", "-j32"], capture_output=True, text=True)
    if r2.returncode != 0:
        raise RuntimeError(f"Make failed for {name}:\n{r2.stderr[-1200:]}")
    return mdir / "Vp3_core_dot16_top"


def load_jsonl(path: Path) -> dict[int, dict]:
    rows = {}
    for ln in path.read_text().splitlines():
        s = ln.strip()
        if not s or not s.startswith("{"):
            continue
        d = json.loads(s)
        if "ordinal" in d:
            rows[int(d["ordinal"])] = d
    return rows


def geomean(vals: list[float]) -> float:
    return math.exp(sum(math.log(max(v, 1e-12)) for v in vals) / len(vals))


def main() -> None:
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    work_root = Path("/tmp/viz_exp6_ablation")
    shutil.rmtree(work_root, ignore_errors=True)
    work_root.mkdir(parents=True, exist_ok=True)

    inputs_bin = SCRATCH / "inputs.bin"
    if not inputs_bin.exists():
        raise FileNotFoundError(f"Missing inputs.bin in {SCRATCH}")

    bin_base = build_core_sim("base_dot16", HARNESS / "VexRiscv_baseline.v", work_root)
    bin_cand = build_core_sim("cand_dot16", SYNTH / "VexRiscv_Full_4k.v", work_root)

    # All 8 corners (F1, F2, F3): (binary, fw_bin, label, desc)
    corner_defs = {
        (0, 0, 0): (bin_base, SCRATCH / "fw_a0.bin", "A0 (000)", "Baseline RTL + Baseline SW"),
        (1, 0, 0): (bin_cand, SCRATCH / "fw_a1.bin", "A1 (100)", "m2sPipe Bypass + Baseline SW"),
        (0, 1, 0): (bin_base, SCRATCH / "fw_a2.bin", "C010",     "Base RTL + dot16 HW + dot16-only SW"),
        (1, 1, 0): (bin_cand, SCRATCH / "fw_a2.bin", "A2 (110)", "m2sPipe + dot16 HW + dot16-only SW"),
        (0, 0, 1): (bin_base, SCRATCH / "fw_a3.bin", "A3 (001)", "Base RTL + SW S1-S7 (no dot16)"),
        (1, 0, 1): (bin_cand, SCRATCH / "fw_a3.bin", "C101",     "m2sPipe + SW S1-S7 (no dot16)"),
        (0, 1, 1): (bin_base, SCRATCH / "fw_a4.bin", "C011",     "Base RTL + dot16 HW + Full SW S1-S7"),
        (1, 1, 1): (bin_cand, SCRATCH / "fw_a4.bin", "A4 (111)", "m2sPipe + dot16 HW + Full SW (Promoted)"),
    }

    corner_rows = {}
    for enc, (sim_bin, fw_bin, lbl, desc) in corner_defs.items():
        tag = "".join(str(x) for x in enc)
        out_j = work_root / f"out_{tag}.jsonl"
        res = subprocess.run(
            [str(sim_bin), "ops", str(fw_bin), str(out_j), "--inputs", str(inputs_bin)],
            capture_output=True, text=True, check=True,
        )
        rows = load_jsonl(out_j)
        assert len(rows) == 1000, f"{enc}: got {len(rows)} rows"
        corner_rows[enc] = rows
        print(f"  {lbl}: total_cycles={sum(r['cycles'] for r in rows.values()):,}")

    a0 = corner_rows[(0, 0, 0)]
    all_ords = sorted(a0.keys())
    p3_ords = [i for i in all_ords if i >= 670]
    a0_tot = sum(a0[i]["cycles"] for i in all_ords)
    a0_p3 = sum(a0[i]["cycles"] for i in p3_ords)

    per_corner = {}
    tot_map = {}
    p3_map = {}
    for enc, (_, _, lbl, desc) in corner_defs.items():
        rows = corner_rows[enc]
        mism = sum(1 for i in all_ords if rows[i].get("bits") != a0[i].get("bits"))
        tc = sum(rows[i]["cycles"] for i in all_ords)
        p3c = sum(rows[i]["cycles"] for i in p3_ords)
        gm = geomean([a0[i]["cycles"] / rows[i]["cycles"] for i in all_ords])
        p3_gm = geomean([a0[i]["cycles"] / rows[i]["cycles"] for i in p3_ords])
        reg_gt5 = sum(1 for i in all_ords if rows[i]["cycles"] / a0[i]["cycles"] > 1.05)
        tot_map[enc] = tc
        p3_map[enc] = p3c
        per_corner[str(enc)] = {
            "f1_m2s_bypass": enc[0],
            "f2_dot16": enc[1],
            "f3_sw_s1_s7": enc[2],
            "label": lbl,
            "description": desc,
            "total_cycles": tc,
            "p3_total_cycles": p3c,
            "speedup_total_vs_a0": round(a0_tot / tc, 6),
            "p3_speedup_total_vs_a0": round(a0_p3 / p3c, 6),
            "geomean_vs_a0": round(gm, 6),
            "p3_geomean_vs_a0": round(p3_gm, 6),
            "bit_mismatches_vs_a0": mism,
            "reg_gt_5pct_count": reg_gt5,
            "dot4_hw_txns": sum(rows[i].get("dot4_hw_txns", 0) for i in all_ords),
        }

    # Standard Yates 2^3 factorial effects on total_cycles & p3_total_cycles: Effect(S) = (1/4) sum(prod_{k in S} sign_k * y)
    def yates(val_map: dict[tuple[int, int, int], int], ref_cyc: int) -> dict:
        terms = [
            ("F1_m2s", (1,), "F1: m2sPipe 旁路"),
            ("F2_dot16", (2,), "F2: dot16 硬件/接口使能"),
            ("F3_sw", (3,), "F3: SW 定点化/S1-S7"),
            ("F1xF2", (1, 2), "F1×F2 交互"),
            ("F1xF3", (1, 3), "F1×F3 交互"),
            ("F2xF3", (2, 3), "F2×F3 (dot16×SW 超可加)"),
            ("F1xF2xF3", (1, 2, 3), "F1×F2×F3 三阶交互"),
        ]
        res = {}
        for key, idxs, title in terms:
            acc = 0.0
            for enc, y in val_map.items():
                s = 1
                for idx in idxs:
                    s *= (1 if enc[idx - 1] else -1)
                acc += s * y
            eff = acc / 4.0
            res[key] = {
                "title": title,
                "delta_cycles": round(eff, 1),
                "pct_of_a0": round(eff / ref_cyc * 100.0, 3),
            }
        return res

    out = {
        "schema_version": 1,
        "harness": "Fresh Verilator 2^3 Orthogonal Core RTL Build (VexRiscv_baseline vs VexRiscv_Full_4k + p3_dot4.v + fw_a0..a4)",
        "corners_present": 8,
        "per_corner": per_corner,
        "yates_effects_all1000": yates(tot_map, a0_tot),
        "yates_effects_p3": yates(p3_map, a0_p3),
    }
    out_path = EXP_DIR / "exp6_factorial_2x3.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n")
    shutil.rmtree(work_root, ignore_errors=True)
    print(f"Wrote {out_path}")
    for k, v in out["yates_effects_all1000"].items():
        print(f"  Yates All {k}: {v['delta_cycles']:,.0f} cyc ({v['pct_of_a0']:+.2f}%)")


if __name__ == "__main__":
    main()
