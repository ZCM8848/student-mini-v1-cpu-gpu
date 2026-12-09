#!/usr/bin/env python3
"""Full-chip 10 ns STA signoff over assembled top + 4 quadrant block real netlists & SPEFs."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

BASE = Path("/mnt/hotmodels/SOC/deliverables/gpu-hier-signoff")
SRC_ROOT = Path("/mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/sources")
STA = Path("/home/soclab/.local/OpenROAD/bin/sta")
STD_LIB = Path("/home/soclab/src/orfs-clean-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib")
STAGED = BASE / "openram/staged"
SRAM_LIBS = [
    STAGED / m / f"{m}_TT_1p8V_25C.lib"
    for m in ("vortex_dp_80x64_w4", "vortex_sp_32x256_w1", "vortex_sp_64x128_w8", "vortex_sp_32x1024_w4")
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def passing(path: Path) -> dict:
    done = json.loads(path.read_text())
    if done.get("status") != "PLATFORM_PHYSICAL_ROUTE_STAGE_PASS":
        raise ValueError(f"{path} is not a passing run")
    return done


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--top", type=Path, required=True)
    parser.add_argument("--blocks", type=Path, nargs=4, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    args = parser.parse_args()

    top = passing(args.top)
    blocks = [passing(b) for b in args.blocks]
    top_res = Path(top["result_directory"])

    files = [
        STA, STD_LIB, *SRAM_LIBS, SRC_ROOT / "integration/student-mini/gpu_fullchip_sta.tcl",
        args.top.resolve(), top_res / "6_final.v", top_res / "6_final.spef", top_res / "6_final.sdc",
    ]
    triples = []
    for path, done in zip(args.blocks, blocks):
        r = Path(done["result_directory"])
        module = re.search(r"^module (\S+)", (r / "6_final.v").read_text(errors="replace")[:4000], re.M).group(1)
        triples += [f"{module}_inst", str(r / "6_final.v"), str(r / "6_final.spef")]
        files += [path.resolve(), r / "6_final.v", r / "6_final.spef"]
    bindings = {str(p): sha256(p) for p in files}

    work = args.work_dir.resolve()
    work.mkdir(parents=True, exist_ok=True)
    env = dict(
        STUDENT_MINI_LIBS=" ".join(str(p) for p in [STD_LIB, *SRAM_LIBS]),
        STUDENT_MINI_TOP_V=str(top_res / "6_final.v"),
        STUDENT_MINI_TOP_SPEF=str(top_res / "6_final.spef"),
        STUDENT_MINI_SDC=str(top_res / "6_final.sdc"),
        STUDENT_MINI_BLOCKS=" ".join(triples),
        STUDENT_MINI_TOP=top.get("design", "vortex_physical_top"),
        STUDENT_MINI_REPORT=str(work / "fullchip.rpt"),
        PATH="/usr/bin:/bin",
    )
    started = time.monotonic()
    with (work / "sta.log").open("w") as log:
        code = subprocess.call(
            ["/usr/bin/time", "-v", str(STA), "-exit", "-no_splash",
             str(SRC_ROOT / "integration/student-mini/gpu_fullchip_sta.tcl")],
            env=env, stdout=log, stderr=subprocess.STDOUT,
        )
    text = (work / "sta.log").read_text(errors="replace")
    setup = re.search(r"STUDENT_MINI_FULLCHIP_SETUP\s+worst slack max (\S+)\s+tns max (\S+)", text)
    hold = re.search(r"STUDENT_MINI_FULLCHIP_HOLD\s+worst slack min (\S+)\s+tns min (\S+)", text)
    black = re.findall(r"Warning 198: .* not found\. Creating black box", text)
    peak = re.findall(r"Maximum resident set size \(kbytes\): (\d+)", text)
    result = dict(
        status="HOLD", bindings=bindings, clock_period_ns=10,
        elapsed_seconds=round(time.monotonic() - started, 2),
        peak_rss_bytes=int(peak[-1]) * 1024 if peak else None,
        report=str(work / "fullchip.rpt"),
    )
    try:
        if code or not setup or not hold or "STUDENT_MINI_FULLCHIP_COMPLETE" not in text:
            raise RuntimeError("full-chip STA did not complete; see sta.log")
        if black:
            raise ValueError(f"unlinked cells (black boxes): {black[:3]}")
        result.update(
            setup_wns_ns=float(setup.group(1)), setup_tns_ns=float(setup.group(2)),
            hold_wns_ns=float(hold.group(1)), hold_tns_ns=float(hold.group(2)),
        )
        if result["setup_wns_ns"] < 0 or result["hold_wns_ns"] < 0:
            raise ValueError("full-chip 10 ns timing not closed")
        result.update(status="GPU_FULLCHIP_SIGNOFF_PASS", reason="setup and hold closed at 10 ns over assembled GPU")
    except Exception as error:
        result["reason"] = f"{type(error).__name__}: {error}"
    (work / "completion.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: result.get(k) for k in ("status", "setup_wns_ns", "setup_tns_ns", "hold_wns_ns", "hold_tns_ns", "elapsed_seconds", "reason")}, indent=2))
    return 0 if result["status"] == "GPU_FULLCHIP_SIGNOFF_PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
