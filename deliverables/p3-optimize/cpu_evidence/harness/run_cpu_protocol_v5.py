#!/usr/bin/env python3
"""CPU protocol qualification (MINI-31 backpressure, MINI-32 response hold, MINI-33 reset recovery)
on candidate signoff_v5_1r1w (both RTL and post-route Gate netlist).

Runs all 90 protocol records (P1/P2/P3 x MINI-31/32/33 x seeds 1..10) on the closed-loop
Verilator SoC testbench (tb_full_soc_protocol.cpp), placing each target record in SDRAM slot 0,
driving serial_source_ready and asic_reset_i per SPEC.json, and verifying:
  - MINI-31: seeded PRNG UART backpressure (prob256/256), 0 stability violations, stalled_cycles > 0
  - MINI-32: per-byte response hold (17 cycles/byte), 0 stability violations, stalled_cycles > 0
  - MINI-33: mid-record asic_reset_i pulse (16 cycles at armed_cycle + 2000), 0 pre-reset
             completions, clean reboot & re-execution, exact golden & reference parity.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import time

SOC_ROOT = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[4])).resolve()
P3_DIR = SOC_ROOT / "deliverables/p3-optimize"
EVID_DIR = P3_DIR / "cpu_evidence"
VECTORS_PATH = SOC_ROOT / "source/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl"
SRC_ROOT = SOC_ROOT / "source/student-mini-v1-cpu-gpu/sources"

DEFAULT_SKY130_STDCELL_V = (
    "/home/soclab/pdk/volare/sky130/versions/"
    "c6d73a35f524070e85faff4a6a9eef49553ebc2b/"
    "sky130A/libs.ref/sky130_fd_sc_hd/verilog/sky130_fd_sc_hd.v"
)

CASES = ("MINI-31", "MINI-32", "MINI-33")
RESET_AFTER = 2000
STATUS_MAP = {0: "OK", 1: "BAD_DESCRIPTOR", 2: "BAD_LENGTH", 4: "NUMERIC_ERROR", 5: "BUS_ERROR"}
PROTO_LINE_RE = re.compile(r"^STUDENT_CPU_PROTOCOL\s+(.*)$", re.M)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_sim(mode: str, scratch: Path, verilator: str, sky130_v: Path, jobs: int) -> Path:
    harness = EVID_DIR / "harness"
    v5_dir = P3_DIR / "synth/pincmp/build_v5_1r1w"
    src_dir = P3_DIR / "synth/orfs_designs/sky130hd/cpu_soc_pincmp/src"
    shrd_dir = SRC_ROOT / "shared/rtl"

    if mode == "rtl":
        mdir = scratch / "obj_cand_rtl_proto"
        bin_path = scratch / "Vcand_soc_rtl_proto"
        v_files = [
            harness / "soc_base_macros.v",
            harness / "rom_banks_beh.v",
            v5_dir / "soc_macro_v5.v",
            src_dir / "VexRiscv_macro.v",
            src_dir / "p3_dot4.v",
            src_dir / "accelerator_shell.sv",
            src_dir / "course_csr.sv",
            src_dir / "litex_descriptor_engine.sv",
            src_dir / "litex_native_dma_bridge.sv",
            shrd_dir / "student_mini_native_dma_bridge.sv",
            src_dir / "litex_wishbone_csr_bridge.sv",
            harness / "dfi_sdram_model.sv",
            harness / "full_soc_tb_top.sv",
            harness / "tb_full_soc_protocol.cpp",
        ]
        v_flags = [
            "--cc", "--exe", "-O3", "-Wno-lint", "-Wno-COMBDLY", "-Wno-LATCH",
            "-Wno-TIMESCALEMOD", "-Wno-BLKANDNBLK", "-Wno-MODDUP",
        ]
    elif mode == "gate":
        mdir = scratch / "obj_cand_gate_proto"
        bin_path = scratch / "Vcand_soc_gate_proto"
        if not sky130_v.is_file():
            raise FileNotFoundError(f"Missing SKY130 stdcell verilog (set SKY130_STDCELL_V): {sky130_v}")
        v_files = [
            harness / "sky130_verilator_primitives.v",
            sky130_v,
            harness / "soc_base_macros.v",
            harness / "rom_banks_beh.v",
            v5_dir / "cpu_soc_pincmp_v5_final.v",
            harness / "dfi_sdram_model.sv",
            harness / "full_soc_tb_top_gate.sv",
            harness / "tb_full_soc_protocol.cpp",
        ]
        v_flags = [
            "--cc", "--exe", "-O3", "-DFUNCTIONAL", "-DUNIT_DELAY=",
            "-Wno-WIDTH", "-Wno-UNOPTFLAT", "-Wno-TIMESCALEMOD", "-Wno-PINMISSING",
            "-Wno-CASEINCOMPLETE", "-Wno-IMPLICIT", "-Wno-DECLFILENAME",
            "-Wno-BLKANDNBLK", "-Wno-MODDUP", "-Wno-UNUSED",
        ]
    else:
        raise ValueError(f"Unsupported mode: {mode}")

    if mdir.exists():
        shutil.rmtree(mdir)
    mdir.mkdir(parents=True, exist_ok=True)

    cmd_cc = [verilator, *v_flags, "--Mdir", str(mdir), "-o", str(bin_path), "--top-module", "full_soc_tb_top"] + [
        str(p) for p in v_files
    ]
    print(f"[build:{mode}] running verilator --cc ...", flush=True)
    subprocess.run(cmd_cc, check=True)
    print(f"[build:{mode}] running make -j {jobs} ...", flush=True)
    subprocess.run(["make", "-C", str(mdir), "-f", "Vfull_soc_tb_top.mk", f"-j{jobs}"], check=True)
    if not bin_path.is_file():
        raise RuntimeError(f"Expected binary not produced: {bin_path}")
    return bin_path


def load_ref_rows(path: Path) -> dict[int, dict]:
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s.startswith("{"):
            continue
        d = json.loads(s)
        if "ordinal" in d:
            rows[int(d["ordinal"])] = d
    return rows


def run_one(
    ordinal: int,
    vec: dict,
    ref_row: dict,
    sim_bin: Path,
    dram_bin: Path,
    romdir: Path,
    work_dir: Path,
    compare_outputs,
) -> dict:
    p = vec["inputs"]["protocol"]
    prob256 = int(round(p["backpressure_probability"] * 256))
    seed = int(p["backpressure_seed"])
    hold = int(p["response_hold_cycles"])
    reset_after = RESET_AFTER if p["reset_and_reissue"] else 0
    proto_arg = f"{prob256},{seed},{hold},{reset_after}"

    out_log = work_dir / f"ord_{ordinal:04d}.jsonl"
    if out_log.exists():
        out_log.unlink()

    cmd = [
        str(sim_bin),
        "--dram", str(dram_bin),
        "--target", str(ordinal),
        "--protocol", proto_arg,
        "--out", str(out_log),
        f"+ROMDIR={romdir}",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    m = PROTO_LINE_RE.search(proc.stdout)
    if not m:
        raise RuntimeError(f"Missing STUDENT_CPU_PROTOCOL on ord={ordinal} rc={proc.returncode}: {proc.stdout} {proc.stderr}")

    events = {}
    for kv in m.group(1).split():
        k, v = kv.split("=", 1)
        events[k] = float(v) if "." in v else int(v)

    uart_lines = [l.strip() for l in out_log.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()]
    op_objs = []
    for l in uart_lines:
        if l.startswith("{"):
            d = json.loads(l)
            if "ordinal" in d:
                op_objs.append(d)
    assert len(op_objs) == 1, f"ord={ordinal}: expected 1 completion record, got {len(op_objs)}"
    obs = op_objs[0]

    got_status = STATUS_MAP.get(obs["status"], f"UNK({obs['status']})")
    bits = [int(x, 16) for x in obs["bits"].split(",") if x] if obs.get("bits") else []
    g = vec["golden"]
    if not g["output_values"]:
        numeric_match = (got_status == g["expected_status"]) and (not bits)
    else:
        actual = [struct.unpack("<f", struct.pack("<I", b << 16))[0] for b in bits]
        cmp = compare_outputs(g["output_values"], actual, g["output_bits"], bits)
        numeric_match = (cmp["status"] == "PASS") and (got_status == g["expected_status"])
        if vec["case"]["operator"] == "p1":
            exp_sel = [t for row in g.get("selected_token_ids", []) for t in row]
            numeric_match = numeric_match and (obs.get("selected", []) == exp_sel)
        if "primitive_witness_result" in g:
            numeric_match = numeric_match and (int(obs["primitive"]) == int(g["primitive_witness_result"]))

    ref_match = (
        obs["status"] == ref_row["status"]
        and obs.get("bits", "") == ref_row.get("bits", "")
        and obs.get("selected", []) == ref_row.get("selected", [])
        and int(obs.get("primitive", 0)) == int(ref_row.get("primitive", 0))
    )

    checks = {
        "exactly-one-completion": events.get("completions") == 1,
        "stable-response-until-ready": (
            events.get("stability_violations") == 0
            and (events.get("stalled_cycles", 0) > 0 if (prob256 > 0 or hold > 0) else True)
        ),
    }
    if reset_after > 0:
        checks.update({
            "no-spurious-pre-reset-completion": (
                events.get("completions_before_reset") == 0
                and events.get("reset_cycle", -1) > events.get("armed_cycle", -1) >= 0
            ),
            "reissued-command-passes": (
                numeric_match and ref_match and events.get("lines_after_reset", 0) >= 2
            ),
        })

    actual_events = sorted(k for k, ok in checks.items() if ok)
    expected_events = sorted(g["expected_events"])
    passed = (
        proc.returncode == 0
        and events.get("done") == 1
        and numeric_match
        and ref_match
        and all(checks.values())
        and actual_events == expected_events
    )

    return {
        "ordinal": ordinal,
        "case_id": vec["case"]["id"],
        "case_type": vec["case"]["id"].split("-", 1)[1],
        "operator": vec["case"]["operator"],
        "seed": int(vec["seed"]),
        "protocol": p,
        "setting": proto_arg,
        "status": "PASS" if passed else "FAIL",
        "numeric_match": numeric_match,
        "ref_match": ref_match,
        "actual_status": got_status,
        "cycles": int(obs["cycles"]),
        "instructions": int(obs["instructions"]),
        "expected_events": expected_events,
        "actual_events": actual_events,
        "events": events,
    }


def run_stage(
    mode: str,
    sim_bin: Path,
    vecs: list[dict],
    targets: list[int],
    dram_bin: Path,
    romdir: Path,
    scratch: Path,
    jobs: int,
    compare_outputs,
) -> Path:
    ref_path = EVID_DIR / f"results/candidate/{mode}" / ("cand_rtl_ops_all.jsonl" if mode == "rtl" else "cand_gate_ops_all.jsonl")
    ref_rows = load_ref_rows(ref_path)
    work_dir = scratch / f"proto_{mode}_logs"
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.monotonic()
    records = []
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        futs = {
            pool.submit(
                run_one, ord_i, vecs[ord_i], ref_rows[ord_i], sim_bin, dram_bin, romdir, work_dir, compare_outputs
            ): ord_i
            for ord_i in targets
        }
        for fut in as_completed(futs):
            rec = fut.result()
            records.append(rec)
    records.sort(key=lambda r: r["ordinal"])
    elapsed = round(time.monotonic() - t0, 3)

    by_type = {}
    for ct in CASES:
        sub = [r for r in records if r["case_type"] == ct]
        by_type[ct] = {
            "total": len(sub),
            "passed": sum(1 for r in sub if r["status"] == "PASS"),
            "failed": sum(1 for r in sub if r["status"] != "PASS"),
            "stalled_cycles_sum": sum(int(r["events"]["stalled_cycles"]) for r in sub),
            "stability_violations_sum": sum(int(r["events"]["stability_violations"]) for r in sub),
            "completions_before_reset_sum": sum(int(r["events"]["completions_before_reset"]) for r in sub),
        }

    passed = sum(1 for r in records if r["status"] == "PASS")
    failed = len(records) - passed
    out_obj = {
        "schema_version": 1,
        "platform": "cpu",
        "variant": "signoff_v5_1r1w",
        "stage": mode,
        "status": "CPU_PROTOCOL_QUALIFICATION_PASS" if failed == 0 else "CPU_PROTOCOL_QUALIFICATION_FAIL",
        "interface": "CPU die UART result stream (serial_source valid/ready) and asic_reset_i; DFI is a fixed-latency PHY interface without handshake",
        "target_slot": 0,
        "reset_after_cycles": RESET_AFTER,
        "vectors_sha256": sha256_file(VECTORS_PATH),
        "total": len(records),
        "passed": passed,
        "failed": failed,
        "total_stalled_cycles": sum(int(r["events"]["stalled_cycles"]) for r in records),
        "total_stability_violations": sum(int(r["events"]["stability_violations"]) for r in records),
        "total_completions_before_reset": sum(int(r["events"]["completions_before_reset"]) for r in records),
        "wall_seconds": elapsed,
        "by_case_type": by_type,
        "records": records,
    }
    out_path = EVID_DIR / f"results/candidate/{mode}/cpu_protocol.json"
    out_path.write_text(json.dumps(out_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"[{mode}] {out_obj['status']}: {passed}/{len(records)} PASS, "
        f"stalled={out_obj['total_stalled_cycles']}, "
        f"violations={out_obj['total_stability_violations']}, "
        f"pre_reset_comp={out_obj['total_completions_before_reset']}, "
        f"wall={elapsed}s -> {out_path}",
        flush=True,
    )
    if failed:
        raise RuntimeError(f"Protocol qualification failed on {mode}: {failed} failures")
    return out_path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mode", choices=("rtl", "gate", "both"), default="both")
    ap.add_argument("--jobs", type=int, default=32)
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--dram", type=Path, default=EVID_DIR / "scratch/inputs.bin")
    ap.add_argument("--romdir", type=Path, default=EVID_DIR / "scratch/rom_cand_ops")
    ap.add_argument("--scratch", type=Path, default=EVID_DIR / "scratch")
    args = ap.parse_args()

    sys.path.insert(0, str(SRC_ROOT))
    from scripts.student_mini import compare_outputs

    verilator = os.environ.get("VERILATOR_BIN", shutil.which("verilator") or "verilator")
    sky130_v = Path(os.environ.get("SKY130_STDCELL_V", DEFAULT_SKY130_STDCELL_V))
    vecs = [json.loads(l) for l in VECTORS_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    targets = [i for i, v in enumerate(vecs) if v["case"]["id"].split("-", 1)[1] in CASES]
    assert len(targets) == 90, f"Expected 90 protocol targets, got {len(targets)}"
    assert args.dram.is_file(), f"Missing DRAM image: {args.dram}"
    assert args.romdir.is_dir(), f"Missing ROM dir: {args.romdir}"

    modes = ("rtl", "gate") if args.mode == "both" else (args.mode,)
    for m in modes:
        bin_path = args.scratch / ("Vcand_soc_rtl_proto" if m == "rtl" else "Vcand_soc_gate_proto")
        if not args.skip_build or not bin_path.is_file():
            bin_path = build_sim(m, args.scratch, verilator, sky130_v, args.jobs)
        run_stage(m, bin_path, vecs, targets, args.dram, args.romdir, args.scratch, args.jobs, compare_outputs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
