#!/usr/bin/env python3
"""Extract the Vortex RTLSIM Nano session and compare it with the CPU RTL run."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path("/mnt/hotmodels/SOC/deliverables/ask-1plus1-cpu-gpu")
IMAGE = ROOT / "rtl/image-sqrt5"
GPU = ROOT / "rtl/gpu-rtlsim"
EVIDENCE = ROOT / "rtl/evidence"

TOKEN = re.compile(
    r"^STUDENT_NATIVE_TOKEN step=(\d+) token=(\d+) hidden=([0-9a-f,]+) logits=([0-9a-f,]+)$"
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    log = (GPU / "rtlsim-console.log").read_text(errors="replace")
    status = re.search(r"^STUDENT_NATIVE_GPU status=(\d+) count=(\d+)$", log, re.M)
    complete = re.search(
        r"^STUDENT_NATIVE_GPU_COMPLETE count=(\d+) p1=(\d+) p2=(\d+) p3=(\d+)$", log, re.M
    )
    perf = re.search(
        r"^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$", log, re.M
    )
    if not (status and complete and perf):
        raise SystemExit("missing GPU RTLSIM markers")
    steps = []
    for line in log.splitlines():
        match = TOKEN.match(line)
        if match:
            steps.append(
                {
                    "step": int(match[1]),
                    "token": int(match[2]),
                    "final_hidden_bf16": match[3].split(","),
                    "logits_bf16": match[4].split(","),
                }
            )
    tokens = [row["token"] for row in steps]
    chars = {
        92: "等", 16: "于", 15: "二", 8: "。",
        67: "我", 69: "无", 84: "法", 97: "获", 90: "知",
        56: "实", 71: "时", 51: "天", 82: "气",
    }
    answer = "".join(chars.get(token, "[UNK]") for token in tokens if token != 4)
    payload = {
        "schema_version": 1,
        "platform": "gpu",
        "simulation": "Vortex RTL (Verilator RTLSIM), 1 core / 2 warps / 4 threads / no L2",
        "vortex_version": "3.0",
        "vortex_commit": "b8c5a24336026d9d029a67197160eee6b017f262",
        "rtlsim_verilator": "Verilator 5.050 2026-07-01 rev v5.050",
        "question": "根号五等于几",
        "prompt_tokens": [1, 2, 5, 5, 5, 92, 16, 27, 3],
        "tokens": tokens,
        "text": answer,
        "steps": steps,
        "status": {"exit": int(status[1]), "count": int(status[2])},
        "complete": {
            "count": int(complete[1]),
            "p1": int(complete[2]),
            "p2": int(complete[3]),
            "p3": int(complete[4]),
        },
        "rtlsim_perf": {
            "instrs": int(perf[1]),
            "cycles": int(perf[2]),
            "ipc": float(perf[3]),
        },
        "bindings": {
            "image_bin": str(IMAGE / "image.bin"),
            "image_sha256": sha(IMAGE / "image.bin"),
            "image_header_sha256": sha(IMAGE / "student_mini_native_image.h"),
            "native_nano": str(GPU / "native_nano"),
            "native_nano_sha256": sha(GPU / "native_nano"),
            "native_nano_cu_sha256": sha(GPU / "native_nano.cu"),
            "rtlsim_build": "/home/soclab/work/student-mini-v1-cpu-gpu-I2/build/student-mini/gpu/7b34c735d172525619b0b1f620f720c05e6dabfad538fa50b056647f939588c7",
            "librtlsim_sha256": sha(Path("/home/soclab/work/student-mini-v1-cpu-gpu-I2/build/student-mini/gpu/7b34c735d172525619b0b1f620f720c05e6dabfad538fa50b056647f939588c7/vortex-build/sw/runtime/librtlsim.so")),
            "libvortex_rtlsim_sha256": sha(Path("/home/soclab/work/student-mini-v1-cpu-gpu-I2/build/student-mini/gpu/7b34c735d172525619b0b1f620f720c05e6dabfad538fa50b056647f939588c7/vortex-build/sw/runtime/libvortex-rtlsim.so")),
            "driver": "VORTEX_DRIVER=rtlsim",
            "config": {"cores": 1, "warps": 2, "threads": 4, "l2": False},
        },
        "boundary": (
            "Real Vortex RTL simulation via the POCL/chipStar RTLSIM backend; "
            "not gate-level/physical sign-off."
        ),
    }
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "gpu-rtlsim.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    shutil.copyfile(GPU / "rtlsim-console.log", EVIDENCE / "gpu-rtlsim-console.log")
    shutil.copyfile(GPU / "rtlsim-console.log", EVIDENCE / "gpu-rtlsim-run.log")
    cpu = json.loads((EVIDENCE / "cpu-rtl.json").read_text(encoding="utf-8"))
    by_step = {
        "step": len(cpu["steps"]) == len(steps),
        "tokens": cpu["tokens"] == tokens,
        "final_hidden": all(
            left["final_hidden_bf16"] == right["final_hidden_bf16"]
            for left, right in zip(cpu["steps"], steps)
        ),
        "logits": all(
            left["logits_bf16"] == right["logits_bf16"]
            for left, right in zip(cpu["steps"], steps)
        ),
    }
    comparison = {
        "cpu": "evidence/cpu-rtl.json",
        "gpu": "evidence/gpu-rtlsim.json",
        "tokens_equal": cpu["tokens"] == tokens,
        "text_equal": cpu["text"] == answer,
        "step_count_equal": by_step["step"],
        "final_hidden_bf16_equal": by_step["final_hidden"],
        "logits_bf16_equal": by_step["logits"],
        "bitwise_equal": all(by_step.values()),
        "cpu_tokens": cpu["tokens"],
        "gpu_tokens": tokens,
        "cpu_cycles": cpu["status"]["cycles"],
        "gpu_cycles": payload["rtlsim_perf"]["cycles"],
    }
    (EVIDENCE / "comparison.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(comparison, ensure_ascii=False))


if __name__ == "__main__":
    main()
