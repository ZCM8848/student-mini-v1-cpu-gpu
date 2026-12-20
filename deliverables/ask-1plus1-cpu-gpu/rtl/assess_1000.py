#!/usr/bin/env python3
"""Assess the actual 1000-case CPU/GPU transcripts against the test vectors.

The test corpus (`vectors.jsonl`) is the input+oracle definition.  This script
does NOT read `data/records/*.jsonl`, `data/nano/sessions.json`, or any prior
execution transcript; it parses the fresh transcripts produced by the CPU RTL
and GPU RTLSIM runs and compares them itself.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOC_ROOT = Path(os.environ.get("SOC_ROOT", HERE.parents[2])).resolve()
SOURCE = Path(os.environ.get("NANO_RUN_SOURCES", SOC_ROOT / "source/student-mini-v1-cpu-gpu/sources"))
VECTORS = SOC_ROOT / "source/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl"
BASELINE = Path(os.environ.get(
    "BASELINE_INPUTS_BIN",
    "/home/casey/nano-run/baseline-inputs/"
    "bcf2f79f54e3aac5bda5a7b56898600757cbb88cb136f4cd4535852ceaac7e6f/inputs.bin",
))
CPU_WORK = HERE / "work-cpu-1000"
GPU_LOG = HERE / "gpu-1000/console.log"
EVIDENCE = HERE / "evidence"

sys.path.insert(0, str(SOURCE))
from scripts.assemble_student_mini_cpu_results import (  # noqa: E402
    parse as cpu_parse,
    join as cpu_join,
)
from scripts.assemble_student_mini_gpu_results import (  # noqa: E402
    parse as gpu_parse,
    join as gpu_join,
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def find_cpu_run() -> Path:
    copied = EVIDENCE / "1000-cpu-console.log"
    if copied.is_file() and "STUDENT_CPU_COMPLETE count=1000" in copied.read_text(errors="replace"):
        return copied
    runs = [p for p in CPU_WORK.glob("*/console.log") if p.is_file()]
    runs = [p for p in runs if "STUDENT_CPU_COMPLETE count=1000" in p.read_text(errors="replace")]
    if len(runs) != 1:
        raise SystemExit(f"expected one completed CPU 1000 run, got {len(runs)}")
    return runs[0]


def summarize(report: dict, platform: str, total: int) -> dict:
    rows = report["records"]
    observations = [row["observation"] for row in rows]
    numeric_matches = sum(obs.get("numeric_match") is True for obs in observations)
    failures = sum(obs.get("numeric_match") is False for obs in observations)
    unsupported = sum(obs.get("actual_status") == "UNSUPPORTED_BUS_INJECTION" for obs in observations)
    expected_errors = sum(not row["golden"].get("output_values") for row in rows)
    failed_rows = [
        {
            "ordinal": obs["ordinal"],
            "case_id": obs.get("case_id"),
            "seed": obs.get("seed"),
            "status": obs.get("actual_status"),
            "expected_status": row["golden"].get("expected_status"),
            "numeric_match": obs.get("numeric_match"),
        }
        for row, obs in ((row, row["observation"]) for row in rows)
        if obs.get("numeric_match") is False
    ]
    unsupported_rows = [
        {"ordinal": obs["ordinal"], "case_id": obs.get("case_id"), "seed": obs.get("seed")}
        for row in rows
        for obs in [row["observation"]]
        if obs.get("actual_status") == "UNSUPPORTED_BUS_INJECTION"
    ]
    return {
        "platform": platform,
        "total_cases": total,
        "numeric_matches": numeric_matches,
        "numeric_failures": failures,
        "unsupported_bus_injection": unsupported,
        "expected_error_cases": expected_errors,
        "status_distribution": {
            status: sum(obs.get("actual_status") == status for obs in observations)
            for status in sorted({obs.get("actual_status") for obs in observations})
        },
        "all_numeric_cases_match": failures == 0,
        "strict_1000_pass": numeric_matches == total,
        "failed": failed_rows,
        "unsupported": unsupported_rows,
        "bytes_passed_to_device": None,
        "note": (
            "numeric_matches counts cases whose status/bits/selection/primitive match the "
            "test vector; UNSUPPORTED_BUS_INJECTION cases are not counted as numeric failures "
            "but also not as strict 1000/1000 passes."
        ),
    }


def main() -> None:
    goldens = [json.loads(line) for line in VECTORS.read_text().splitlines()]
    if len(goldens) != 1000:
        raise SystemExit(f"expected 1000 test vectors, got {len(goldens)}")

    cpu_log = find_cpu_run()
    cpu_text = cpu_log.read_text(errors="replace")
    cpu_actual = cpu_parse(cpu_text, 1000)
    cpu_report = cpu_join(goldens, cpu_actual)
    cpu_summary = summarize(cpu_report, "cpu", 1000)
    cpu_summary["bindings"] = {
        "transcript": str(cpu_log.relative_to(HERE)),
        "transcript_sha256": sha(cpu_log),
        "vectors": str(VECTORS),
        "vectors_sha256": sha(VECTORS),
        "image": "image-sqrt5/image.bin",
        "image_sha256": sha(HERE / "image-sqrt5/image.bin"),
        "baseline_input": str(BASELINE),
        "baseline_input_sha256": sha(BASELINE),
        "target": "VexRiscv_Full_4k RTL + LiteX SoC RTL (Verilator 5.040)",
    }
    native = re.search(
        r"STUDENT_NATIVE_CPU_COMPLETE count=(\d+) p1=(\d+) p2=(\d+) p3=(\d+)", cpu_text
    )
    cpu_summary["native_session"] = (
        {
            "count": int(native[1]),
            "p1": int(native[2]),
            "p2": int(native[3]),
            "p3": int(native[4]),
            "tokens": [
                int(match[1])
                for match in re.finditer(r"^STUDENT_NATIVE_TOKEN step=\d+ token=(\d+) ", cpu_text, re.M)
            ],
        }
        if native
        else None
    )

    gpu_text = GPU_LOG.read_text(errors="replace")
    gpu_actual = gpu_parse(gpu_text, 1000)
    gpu_report = gpu_join(goldens, gpu_actual)
    gpu_summary = summarize(gpu_report, "gpu", 1000)
    for row in gpu_report["records"]:
        row["observation"]["backend"] = "vortex-rtlsim"
        row["observation"]["counter_source"] = "Vortex RTLSIM (Verilator) whole-launch aggregate"
    gpu_summary["bindings"] = {
        "transcript": str(GPU_LOG.relative_to(HERE)),
        "transcript_sha256": sha(GPU_LOG),
        "vectors": str(VECTORS),
        "vectors_sha256": sha(VECTORS),
        "target": "Vortex RTLSIM (Verilator), 1 core / 2 warps / 4 threads",
        "input_image": str(BASELINE),
        "input_sha256": sha(BASELINE),
    }
    perf = re.search(r"^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$", gpu_text, re.M)
    gpu_summary["rtlsim_perf"] = (
        {"instrs": int(perf[1]), "cycles": int(perf[2]), "ipc": float(perf[3])} if perf else None
    )

    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "1000-cpu.json").write_text(
        json.dumps(cpu_summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (EVIDENCE / "1000-gpu.json").write_text(
        json.dumps(gpu_summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    summary = {
        "schema_version": 1,
        "test_corpus": {"path": str(VECTORS), "sha256": sha(VECTORS), "cases": 1000,
                        "note": "inputs+golden test vectors; no frozen execution records were read"},
        "cpu": cpu_summary,
        "gpu": gpu_summary,
        "comparison": {
            "cpu_numeric_matches": cpu_summary["numeric_matches"],
            "gpu_numeric_matches": gpu_summary["numeric_matches"],
            "cpu_numeric_failures": cpu_summary["numeric_failures"],
            "gpu_numeric_failures": gpu_summary["numeric_failures"],
            "cpu_unsupported": cpu_summary["unsupported_bus_injection"],
            "gpu_unsupported": gpu_summary["unsupported_bus_injection"],
            "both_strict_1000": cpu_summary["strict_1000_pass"] and gpu_summary["strict_1000_pass"],
        },
    }
    (EVIDENCE / "1000-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary["comparison"], ensure_ascii=False))
    print(json.dumps({"cpu": cpu_summary["bindings"]["transcript"],
                      "gpu": gpu_summary["bindings"]["transcript"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
