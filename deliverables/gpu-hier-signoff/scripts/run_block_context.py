#!/usr/bin/env python3
"""Derive per-block real-chip timing context SDCs from assembled full-chip OpenSTA."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import time

BASE = Path("/mnt/hotmodels/SOC/deliverables/gpu-hier-signoff")
SRC_ROOT = Path("/mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/sources")
sys.path.insert(0, str(BASE / "scripts"))
from run_fullchip_sta import STA, STD_LIB, SRAM_LIBS, passing, sha256  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--top", type=Path, required=True)
    parser.add_argument("--blocks", type=Path, nargs=4, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--margin", type=float, default=0.15)
    args = parser.parse_args()

    top = passing(args.top)
    blocks = [passing(b) for b in args.blocks]
    top_res = Path(top["result_directory"])

    triples, instances = [], []
    for done in blocks:
        r = Path(done["result_directory"])
        module = re.search(r"^module (\S+)", (r / "6_final.v").read_text(errors="replace")[:4000], re.M).group(1)
        triples += [f"{module}_inst", str(r / "6_final.v"), str(r / "6_final.spef")]
        instances.append(f"{module}_inst")

    work = args.work_dir.resolve()
    work.mkdir(parents=True, exist_ok=True)
    env = dict(
        STUDENT_MINI_LIBS=" ".join(str(p) for p in [STD_LIB, *SRAM_LIBS]),
        STUDENT_MINI_TOP_V=str(top_res / "6_final.v"),
        STUDENT_MINI_TOP_SPEF=str(top_res / "6_final.spef"),
        STUDENT_MINI_SDC=str(top_res / "6_final.sdc"),
        STUDENT_MINI_BLOCKS=" ".join(triples),
        STUDENT_MINI_TOP=top.get("design", "vortex_physical_top"),
        STUDENT_MINI_CONTEXT_OUT=str(work),
        STUDENT_MINI_CONTEXT_BLOCKS=" ".join(instances),
        STUDENT_MINI_CONTEXT_MARGIN=str(args.margin),
        PATH="/usr/bin:/bin",
    )
    started = time.monotonic()
    with (work / "sta.log").open("w") as log:
        code = subprocess.call(
            ["/usr/bin/time", "-v", str(STA), "-exit", "-no_splash",
             str(SRC_ROOT / "integration/student-mini/gpu_block_context.tcl")],
            env=env, stdout=log, stderr=subprocess.STDOUT,
        )
    text = (work / "sta.log").read_text(errors="replace")
    assert code == 0 and "STUDENT_MINI_CONTEXT_COMPLETE" in text, f"context STA failed; see {work / 'sta.log'}"
    contexts = {}
    for inst in instances:
        sdc = work / f"{inst}.sdc"
        assert sdc.is_file(), f"missing context SDC for {inst}"
        contexts[inst] = dict(sdc=str(sdc), sha256=sha256(sdc))
    result = dict(status="GPU_BLOCK_CONTEXT_PASS", margin_ns=args.margin, elapsed_seconds=round(time.monotonic() - started, 2), contexts=contexts)
    (work / "completion.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
