#!/usr/bin/env python3
"""Parse OpenROAD report_power output from run_v5_power.tcl into JSON deliverables.

Produces:
  candidate/power/cpu_vectorless.json  - full-chip vectorless power
  candidate/power/cpu_workload.json    - 30-window gate-level SAIF power + Nano sqrt5 energy
  candidate/power/cpu_power.json       - consolidated vectorless + 30-SAIF + baseline power & energy
"""
import hashlib
import json
import os
import re
import statistics
from pathlib import Path

SOC_ROOT = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[4])).resolve()
ROOT = SOC_ROOT / "deliverables/p3-optimize"
LOG = ROOT / "cpu_evidence/results/candidate/power/v5_saif30_run.log"
GATESIM_JSON = ROOT / "cpu_evidence/results/candidate/power/gatesim_v5.json"
NANO_GATE_JSON = ROOT / "cpu_evidence/results/candidate/gate/cpu_nano.json"
BASE_VEC_LOG = ROOT / "cpu_evidence/results/baseline/power/base_vectorless_power.log"
VEC_EXACT_LOG = ROOT / "cpu_evidence/results/candidate/power/vectorless_v5_run.log"
VECTORS = SOC_ROOT / "source/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl"
SAIF_DIR = Path(os.environ.get("SAIF_DIR", str(ROOT / "cpu_evidence/scratch/saif_v5")))
OUT = ROOT / "cpu_evidence/results/candidate/power"
CLOCK_HZ = 100_000_000
ODB_SIGNAL_PINS = 237686  # 237,363 signal/clock/reset ITerms + 323 BTerms from post_signoff_v5.odb
GATESIM_SAIF_PINS = 233420

VEC_RE = re.compile(
    r"^(Sequential|Combinational|Clock|Macro|Pad|Total)\s+"
    r"([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)",
    re.M,
)


def parse_block(text: str):
    tables = VEC_RE.findall(text)
    if not tables:
        return None
    by = {}
    for g, i, s, l, t in tables:
        by[g] = dict(internal=float(i), switching=float(s), leakage=float(l), total=float(t))
    return by


def split_sections(log: str):
    cur_kind, cur_idx, cur = None, None, []
    for line in log.splitlines():
        m = re.match(r"=== (CANDIDATE_VECTORLESS_POWER|CANDIDATE_SAIF_WINDOW)(?:\s+(\d+))?", line)
        if m:
            if cur_kind:
                yield cur_kind, cur_idx, "\n".join(cur)
            cur_kind = m.group(1)
            cur_idx = int(m.group(2)) if m.group(2) else None
            cur = []
        else:
            cur.append(line)
    if cur_kind:
        yield cur_kind, cur_idx, "\n".join(cur)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    log = LOG.read_text()
    gatesim = json.loads(GATESIM_JSON.read_text())
    if gatesim["mismatched_cycles"] != 0 or gatesim["races"] != 0:
        raise SystemExit(
            f"Refusing to publish SAIF power with mismatched_cycles={gatesim['mismatched_cycles']} races={gatesim['races']}"
        )

    nano_gate = json.loads(NANO_GATE_JSON.read_text())
    sqrt5_sess = nano_gate["sessions"][12]
    sqrt5_cycles = int(sqrt5_sess["cycles"])  # 10,054,160 session cycles
    sqrt5_ms = sqrt5_cycles / CLOCK_HZ * 1000.0
    sqrt5_full_run_cycles = 10143186
    sqrt5_full_run_ms = sqrt5_full_run_cycles / CLOCK_HZ * 1000.0

    sections = list(split_sections(log))
    vec_block = next((t for k, _, t in sections if k == "CANDIDATE_VECTORLESS_POWER"), "")
    vec = parse_block(vec_block)
    if vec is None:
        raise SystemExit("no vectorless table found")

    base_vec = parse_block(BASE_VEC_LOG.read_text()) if BASE_VEC_LOG.exists() else None
    vec_exact = parse_block(VEC_EXACT_LOG.read_text()) if VEC_EXACT_LOG.exists() else None
    vectors_sha = sha256(VECTORS)
    seeds_list = list(range(1, 11))

    tot = vec["Total"]
    odb_sha = sha256(ROOT / "synth/pincmp/build_v5_1r1w/post_signoff_v5.odb")
    spef_sha = sha256(ROOT / "synth/pincmp/build_v5_1r1w/cpu_soc_pincmp_v5.spef")
    log_sha = sha256(LOG)
    gatesim_sha = sha256(GATESIM_JSON)

    vectorless_json = {
        "schema_version": 1,
        "platform": "cpu",
        "top_module": "cpu_student_mini_physical_top_asic",
        "build": "synth/pincmp/build_v5_1r1w (signoff_v5, 12x 1R1W SRAM + restored DMA counters + dot16 + m2sPipe bypass)",
        "method": "OpenROAD vectorless report_power on post_signoff_v5.odb + OpenRCX SPEF + clean sign-off SDC (tt_025C_1v80, 100 MHz)",
        "frequency_hz": CLOCK_HZ,
        "corner": "sky130_fd_sc_hd__tt_025C_1v80",
        "boundary": "full CPU die: mapped VexRiscv SoC top (std cells) + 12 OpenRAM SRAM macros + 25 ROM-bank hard macros; external SDRAM/host/board excluded",
        "note": "OpenRAM/ROM broken internal_power groups removed from power-only liberty; macro leakage & pin capacitance retained",
        "source_log": "cpu_evidence/results/candidate/power/v5_saif30_run.log",
        "source_log_sha256": log_sha,
        "exact_log": "cpu_evidence/results/candidate/power/vectorless_v5_run.log",
        "exact_log_sha256": sha256(VEC_EXACT_LOG) if VEC_EXACT_LOG.exists() else None,
        "dynamic_mw": (tot["internal"] + tot["switching"]) * 1000.0,
        "leakage_mw": tot["leakage"] * 1000.0,
        "total_mw": tot["total"] * 1000.0,
        "groups": {g: {k: v * 1000.0 for k, v in d.items()} for g, d in vec.items()},
        "exact_6sig_total_mw": round(vec_exact["Total"]["total"] * 1000.0, 4) if vec_exact else None,
        "exact_6sig_groups_mw": (
            {g: {k: round(v * 1000.0, 6) for k, v in d.items()} for g, d in vec_exact.items()}
            if vec_exact else None
        ),
        "rounding_note": (
            "v5_saif30_run.log prints OpenROAD 3-sig-fig summary (189.0 mW total, 107.0 mW Clock), "
            "while vectorless_v5_run.log prints the 6-sig-fig table (188.9164 mW total, 107.3882 mW Clock)."
        ),
        "odb_sha256": odb_sha,
        "spef_sha256": spef_sha,
    }
    (OUT / "cpu_vectorless.json").write_text(json.dumps(vectorless_json, indent=2) + "\n")

    prev_saif_sha = {}
    prev_wkl = OUT / "cpu_workload.json"
    if prev_wkl.exists():
        try:
            for pw in json.loads(prev_wkl.read_text()).get("windows", []):
                if pw.get("saif_sha256"):
                    prev_saif_sha[pw["window"]] = pw["saif_sha256"]
        except Exception:
            pass

    win_meta = {w["index"]: w for w in gatesim.get("windows", [])}
    windows = []
    for kind, idx, text in sections:
        if kind != "CANDIDATE_SAIF_WINDOW":
            continue
        g = parse_block(text)
        if not g or "Total" not in g:
            continue
        t = g["Total"]
        ann = None
        cov_odb = None
        am = re.search(r"Annotated\s+(\d+)\s+pin activities", text)
        if am:
            ann = int(am.group(1))
            cov_odb = round(min(100.0, ann / ODB_SIGNAL_PINS * 100.0), 2)
        saif_path = SAIF_DIR / f"window-{idx}.saif"
        wm = win_meta.get(idx, {})
        op_group = "p1" if idx <= 10 else ("p2" if idx <= 20 else "p3")
        cyc = (wm.get("end_cycle", 0) - wm.get("begin_cycle", 0)) if wm else None
        tot_mw = t["total"] * 1000.0
        energy_uj = (tot_mw * (cyc / CLOCK_HZ) * 1000.0) if cyc else None
        windows.append({
            "window": idx,
            "operator": op_group,
            "seed": ((idx - 1) % 10) + 1,
            "cycles": cyc,
            "mismatched_cycles": wm.get("mismatched_cycles", 0),
            "saif": f"cpu_evidence/scratch/saif_v5/window-{idx}.saif",
            "saif_sha256": sha256(saif_path) if saif_path.exists() else prev_saif_sha.get(idx),
            "annotated_pins": ann,
            "odb_signal_pins": ODB_SIGNAL_PINS,
            "gatesim_saif_pins": GATESIM_SAIF_PINS,
            "annotation_coverage_percent": cov_odb,
            "power_mw": {gg: {k: v * 1000.0 for k, v in d.items()} for gg, d in g.items()},
            "total_mw": tot_mw,
            "energy_uj": round(energy_uj, 4) if energy_uj is not None else None,
        })
    windows.sort(key=lambda w: w["window"])

    mean_wkl_mw = statistics.mean(w["total_mw"] for w in windows)
    median_wkl_mw = statistics.median(w["total_mw"] for w in windows)
    by_op = {}
    for op in ("p1", "p2", "p3"):
        ws = [w for w in windows if w["operator"] == op]
        by_op[op] = {
            "window_count": len(ws),
            "mean_mw": round(statistics.mean(w["total_mw"] for w in ws), 3),
            "min_mw": min(w["total_mw"] for w in ws),
            "max_mw": max(w["total_mw"] for w in ws),
            "mean_energy_uj": round(statistics.mean(w["energy_uj"] for w in ws), 3),
        }

    nano_energy_mj = mean_wkl_mw * sqrt5_ms / 1000.0
    nano_energy_full_run_mj = mean_wkl_mw * sqrt5_full_run_ms / 1000.0
    sqrt5_tok_eos = int(sqrt5_sess.get("output_tokens_with_eos", sqrt5_sess["gen_tokens"]))
    sqrt5_tok_no_eos = int(sqrt5_sess.get("output_tokens_without_eos", max(1, sqrt5_tok_eos - 1)))

    nano_13_energy = []
    for sess in nano_gate["sessions"]:
        e_ms = float(sess["e2e_ms"])
        e_mj = mean_wkl_mw * e_ms / 1000.0
        t_eos = int(sess.get("output_tokens_with_eos", sess["gen_tokens"]))
        t_no = int(sess.get("output_tokens_without_eos", max(1, t_eos - 1)))
        nano_13_energy.append({
            "session": sess["session"],
            "question": sess["question"],
            "e2e_ms": round(e_ms, 5),
            "output_tokens_with_eos": t_eos,
            "output_tokens_without_eos": t_no,
            "session_energy_mj": round(e_mj, 4),
            "energy_per_token_with_eos_mj": round(e_mj / max(1, t_eos), 4),
            "energy_per_token_without_eos_mj": round(e_mj / max(1, t_no), 4),
        })

    workload_json = {
        "schema_version": 1,
        "platform": "cpu",
        "top_module": "cpu_student_mini_physical_top_asic",
        "build": "synth/pincmp/build_v5_1r1w (signoff_v5)",
        "vectors_sha256": vectors_sha,
        "seeds": seeds_list,
        "source_log_sha256": log_sha,
        "gatesim_json_sha256": gatesim_sha,
        "odb_sha256": odb_sha,
        "spef_sha256": spef_sha,
        "method": "30 per-seed gate-level SAIF replay (P1/P2/P3 MINI-01 seeds 1-10) through matching port-trace.txt + gatesim_rom (--check-from 1, 0 mismatches) + OpenROAD report_power on post_signoff_v5.odb + OpenRCX SPEF (tt_025C_1v80, 100 MHz, 32 threads)",
        "frequency_hz": CLOCK_HZ,
        "corner": "sky130_fd_sc_hd__tt_025C_1v80",
        "boundary": "full CPU die: mapped VexRiscv SoC top (std cells) + 12 OpenRAM SRAM macros + 25 ROM-bank hard macros",
        "stimulus": "port-trace.txt (matching trace from Vcand_soc_rtl_trace + scratch/rom_cand_ops, 548,374 cycles, 31 marker pairs; windows 1-30)",
        "gatesim": {
            "program": "cpu_evidence/scratch/gatesim_prog_v5",
            "checked_cycles": gatesim["checked_cycles"],
            "mismatched_cycles": gatesim["mismatched_cycles"],
            "races": gatesim["races"],
            "saif_instances": gatesim["saif_instances"],
            "saif_pins": gatesim["saif_pins"],
            "odb_signal_pins": ODB_SIGNAL_PINS,
        },
        "window_count": len(windows),
        "annotation_coverage_percent": round(statistics.mean(w["annotation_coverage_percent"] for w in windows), 2),
        "workload_30_saif_mean_mw": round(mean_wkl_mw, 4),
        "workload_30_saif_median_mw": round(median_wkl_mw, 4),
        "workload_30_saif_range_mw": [min(w["total_mw"] for w in windows), max(w["total_mw"] for w in windows)],
        "by_operator": by_op,
        "nano_sqrt5": {
            "basis": "30-workload 0-mismatch SAIF mean OpenROAD power (signoff_v5) x signoff_v5 gate-level Nano sqrt5 E2E time",
            "sqrt5_cycles": sqrt5_cycles,
            "sqrt5_ms": round(sqrt5_ms, 4),
            "output_tokens_with_eos": sqrt5_tok_eos,
            "output_tokens_without_eos": sqrt5_tok_no_eos,
            "session_energy_mj_at_mean_power": round(nano_energy_mj, 4),
            "energy_per_token_with_eos_mj": round(nano_energy_mj / max(1, sqrt5_tok_eos), 4),
            "energy_per_token_without_eos_mj": round(nano_energy_mj / max(1, sqrt5_tok_no_eos), 4),
            "sqrt5_full_run_cycles": sqrt5_full_run_cycles,
            "sqrt5_full_run_ms": round(sqrt5_full_run_ms, 4),
            "full_run_energy_mj_at_mean_power": round(nano_energy_full_run_mj, 4),
        },
        "nano_13_sessions_energy": nano_13_energy,
        "windows": windows,
    }
    (OUT / "cpu_workload.json").write_text(json.dumps(workload_json, indent=2) + "\n")

    cpu_power_json = {
        "schema_version": 1,
        "platform": "cpu",
        "top_module": "cpu_student_mini_physical_top_asic",
        "signoff_variant": "signoff_v5_1r1w",
        "corner": "sky130_fd_sc_hd__tt_025C_1v80",
        "frequency_hz": CLOCK_HZ,
        "vectors_sha256": vectors_sha,
        "seeds": seeds_list,
        "odb_sha256": odb_sha,
        "spef_sha256": spef_sha,
        "base_vectorless_log_sha256": sha256(BASE_VEC_LOG) if BASE_VEC_LOG.exists() else None,
        "baseline_vectorless": {
            "source_log": "cpu_evidence/results/baseline/power/base_vectorless_power.log",
            "netlist": "source/student-mini-v1-cpu-gpu/physical/cpu/top/6_final.v.gz",
            "note": "Cleaned OpenRAM liberty (stripping spurious 959 MW analytical internal_power)",
            "total_mw": base_vec["Total"]["total"] * 1000.0 if base_vec else None,
            "groups_mw": {g: {k: v * 1000.0 for k, v in d.items()} for g, d in base_vec.items()} if base_vec else None,
        },
        "candidate_vectorless": vectorless_json,
        "candidate_workload_saif30": {
            k: v for k, v in workload_json.items() if k != "windows"
        },
        "windows": windows,
    }
    (OUT / "cpu_power.json").write_text(json.dumps(cpu_power_json, indent=2) + "\n")

    print(f"baseline vectorless = {cpu_power_json['baseline_vectorless']['total_mw']:.2f} mW")
    print(f"candidate vectorless = {vectorless_json['total_mw']:.2f} mW")
    print(
        f"30-SAIF mean = {workload_json['workload_30_saif_mean_mw']:.2f} mW "
        f"(median={workload_json['workload_30_saif_median_mw']:.2f}, "
        f"range={workload_json['workload_30_saif_range_mw'][0]:.2f}-{workload_json['workload_30_saif_range_mw'][1]:.2f}, "
        f"cov={workload_json['annotation_coverage_percent']:.2f}%, "
        f"mismatches={gatesim['mismatched_cycles']})"
    )
    print(f"by_operator = {by_op}")
    print(f"sqrt5 energy = {nano_energy_mj:.4f} mJ @ {sqrt5_ms:.4f} ms ({sqrt5_cycles} cyc)")


if __name__ == "__main__":
    main()
