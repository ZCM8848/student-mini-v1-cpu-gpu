#!/usr/bin/env python3
"""Ask the delivered student-mini-v1 Nano LLM "1+1等于几" on CPU and GPU.

This producer writes the **functional** target-model evidence (software models of
the VexRiscv scalar and Vortex SIMT operator ABI).  It is not the real-RTL run;
the real VexRiscv RTL / Vortex RTLSIM evidence for `根号五等于几` is produced by
the separate scripts under `rtl/` and recorded in `rtl/evidence/`.

The x86 host only runs the interpreters and writes evidence; it is not the
platform under test and it does not use CUDA/OpenCL.

Usage:
    python3 run_ask.py                 # regression + the requested question
    python3 run_ask.py --check         # regression only
    python3 run_ask.py --platform cpu  # one target
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

from nanochat.checkpoint import Checkpoint  # noqa: E402
from nanochat.cpu_vexriscv import VexRiscvBackend  # noqa: E402
from nanochat.gpu_vortex import VortexSimXBackend  # noqa: E402
from nanochat.model import GenerationResult, generate  # noqa: E402
from nanochat.numeric import NumericContract  # noqa: E402
from nanochat.tokenizer import Tokenizer  # noqa: E402

SOURCE = ROOT / "source" / "student-mini-v1-cpu-gpu"
CHECKPOINT = (
    SOURCE
    / "sources/build/student-mini/native-nano"
    / "876398eac822028468e275044f350988a847429d5c3a2f3aed2be1e74ca47572"
    / "ptq.npz"
)
INPUTS_JSON = CHECKPOINT.with_name("inputs.json")
SESSIONS_JSON = SOURCE / "data/nano/sessions.json"
LUT_HEADER = SOURCE / "sources/software/include/numeric_luts.h"
DEFAULT_QUESTION = "1+1等于几"
PLATFORMS = ("cpu", "gpu")
RTL_RUNS = {
    "根号五等于几": {
        "available": True,
        "kind": "real RTL / RTLSIM",
        "comparison": "rtl/evidence/comparison.json",
        "cpu": "rtl/evidence/cpu-rtl.json",
        "gpu": "rtl/evidence/gpu-rtlsim.json",
        "summary": (
            "CPU VexRiscv RV32IM RTL + LiteX SoC RTL (Verilator); "
            "GPU Vortex RTL RTLSIM (1 core / 2 warps / 4 threads); "
            "both produce the same tokens and bitwise-identical hidden/logits"
        ),
    }
}


def _sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_context() -> tuple[Checkpoint, NumericContract, Tokenizer]:
    checkpoint = Checkpoint.load(CHECKPOINT)
    numeric = NumericContract.from_header(LUT_HEADER)
    tokenizer = Tokenizer.load(INPUTS_JSON)
    return checkpoint, numeric, tokenizer


def make_backend(platform: str, checkpoint: Checkpoint, numeric: NumericContract):
    if platform == "cpu":
        return VexRiscvBackend(checkpoint, numeric)
    if platform == "gpu":
        return VortexSimXBackend(checkpoint, numeric)
    raise ValueError(f"unknown platform {platform!r}")


def run_regression(
    checkpoint: Checkpoint, numeric: NumericContract, tokenizer: Tokenizer
) -> dict:
    delivered = json.loads(SESSIONS_JSON.read_text(encoding="utf-8"))
    rows: list[dict] = []
    for platform in PLATFORMS:
        backend = make_backend(platform, checkpoint, numeric)
        for expected in delivered[platform]["sessions"]:
            result = generate(backend, tokenizer, expected["question"])
            passed = (
                result.tokens == expected["tokens"]
                and result.text == expected["expected_text"]
            )
            rows.append(
                {
                    "platform": platform,
                    "index": expected["index"],
                    "domain": expected["domain"],
                    "question": expected["question"],
                    "expected_tokens": expected["tokens"],
                    "actual_tokens": result.tokens,
                    "expected_text": expected["expected_text"],
                    "actual_text": result.text,
                    "pass": passed,
                }
            )
    by_question: dict[str, dict[str, list[int]]] = {}
    for row in rows:
        by_question.setdefault(row["question"], {})[row["platform"]] = row["actual_tokens"]
    cross_platform = {
        question: values["cpu"] == values["gpu"]
        for question, values in by_question.items()
        if "cpu" in values and "gpu" in values
    }
    return {
        "schema_version": 1,
        "level": "functional-target-model",
        "note": (
            "Functional CPU/GPU target-model regression only; it is not RTL. "
            "The separate real-RTL/RTLSIM run is for `根号五等于几` under rtl/."
        ),
        "source": str(SESSIONS_JSON.relative_to(ROOT)),
        "source_sha256": _sha(SESSIONS_JSON),
        "cases": rows,
        "summary": {
            "passed": sum(1 for row in rows if row["pass"]),
            "total": len(rows),
            "cpu_passed": sum(1 for row in rows if row["platform"] == "cpu" and row["pass"]),
            "gpu_passed": sum(1 for row in rows if row["platform"] == "gpu" and row["pass"]),
            "cross_platform_token_equal": all(cross_platform.values()),
        },
    }


def rtl_evidence(question: str) -> dict:
    return RTL_RUNS.get(
        question,
        {
            "available": False,
            "note": "No real-RTL/RTLSIM run for this question in this deliverable.",
        },
    )


def boundary_for(question: str) -> str:
    if rtl_evidence(question).get("available"):
        return (
            "Functional target-model session at the delivered CPU/GPU operator ABI. "
            "This artifact is not RTL. The same `根号五等于几` question has separate "
            "real VexRiscv RTL / Vortex RTLSIM evidence under `rtl/`; that RTL evidence "
            "is not gate-level/physical sign-off. No host GPU/CUDA/OpenCL."
        )
    return (
        "Functional target-model session at the delivered CPU/GPU operator ABI. "
        "This artifact is not RTL. No real-RTL/RTLSIM run was made for this question; "
        "the separate `根号五等于几` RTL run is under `rtl/`. "
        "Not gate-level/physical sign-off; no host GPU/CUDA/OpenCL."
    )


def session_payload(
    result: GenerationResult,
    checkpoint: Checkpoint,
    tokenizer: Tokenizer,
    numeric: NumericContract,
) -> dict:
    return {
        "schema_version": 1,
        "platform": result.backend_info["platform"],
        "backend": result.backend_info["backend"],
        "target": result.backend_info["target"],
        "backend_info": result.backend_info,
        "question": result.question,
        "prompt_tokens": result.prompt,
        "prompt_text": result.prompt_text,
        "tokens": result.tokens,
        "token_sha256": hashlib.sha256(
            json.dumps(result.tokens, separators=(",", ":")).encode()
        ).hexdigest(),
        "text": result.text,
        "eos": bool(result.tokens and result.tokens[-1] == 4),
        "p1_calls": result.p1_calls,
        "p2_calls": result.p2_calls,
        "p3_calls": result.p3_calls,
        "wall_seconds_host": round(result.wall_seconds, 6),
        "steps": result.to_dict()["steps"],
        "work": result.backend_stats,
        "rtl_evidence": rtl_evidence(result.question),
        "bindings": {
            "checkpoint": str(checkpoint.path.relative_to(ROOT)),
            "checkpoint_sha256": checkpoint.sha256,
            "checkpoint_metadata_sha256": checkpoint.metadata_sha256,
            "tokenizer_inputs": str(tokenizer.source_path.relative_to(ROOT)),
            "tokenizer_inputs_sha256": tokenizer.source_sha256,
            "numeric_lut_header": str(LUT_HEADER.relative_to(ROOT)),
            "numeric_lut_header_sha256": numeric.source_sha256,
        },
        "boundary": boundary_for(result.question),
    }


def question_membership(question: str) -> dict[str, bool]:
    """Check exact-string membership; used only to document that no lookup ran."""
    payload = json.loads(INPUTS_JSON.read_text(encoding="utf-8"))
    dataset = payload.get("dataset", {})
    membership = {
        split: any(row.get("question") == question for row in rows)
        for split, rows in dataset.items()
    }
    delivered = json.loads(SESSIONS_JSON.read_text(encoding="utf-8"))
    membership["frozen_sessions"] = any(
        row.get("question") == question
        for platform in delivered.values()
        for row in platform.get("sessions", [])
    )
    return membership


def _answer_markdown(summary: dict) -> str:
    platforms = summary["platforms"]
    lines = [
        f"# {summary['question']} — CPU / GPU 功能级目标模型会话",
        "",
        f"- 问题：`{summary['question']}`",
        f"- 提示 token：`{summary['prompt_tokens']}`",
    ]
    for name, data in platforms.items():
        lines.append(
            f"- {name.upper()}（{data['backend']}）：`{data['tokens']}` → **{data['text']}**"
        )
    rtl = summary.get("rtl_evidence", {})
    if rtl.get("available"):
        lines.append(
            f"- 真实 RTL/RTLSIM：{rtl['summary']}；证据 {rtl['comparison']}"
        )
    else:
        lines.append("- 本问题没有真实 RTL/RTLSIM 轮；本文件仅记录功能级会话。")
    lines += [
        f"- 两平台 token 一致：`{summary['platforms_equal']}`",
        f"- 两平台逐 step hidden/logits 位级一致：`{summary['bitwise_parity']}`",
        f"- 冻结 12 题回归：`{summary['regression']['summary']['passed']}/{summary['regression']['summary']['total']}` 通过",
        f"- 检查点 SHA-256：`{summary['bindings']['checkpoint_sha256']}`",
        "",
        (
            "说明：本文件是功能级目标模型会话，不是 RTL/门级签核；"
            "真实 RTL/RTLSIM 结果见 `rtl/README.md`（仅 `根号五等于几`）。"
            if rtl.get("available")
            else "说明：这是交付包所定义 CPU/GPU 算子 ABI 的功能级执行，不是 RTL/门级签核。"
        ),
        "本机 x86 只作为解释器，未使用本机 GPU、CUDA、OpenCL 或 SIMD 加速。",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--question", default=DEFAULT_QUESTION)
    parser.add_argument("--platform", choices=("cpu", "gpu", "both"), default="both")
    parser.add_argument("--out", type=Path, default=HERE / "evidence")
    parser.add_argument("--check", action="store_true", help="run the frozen 12-question regression only")
    args = parser.parse_args()

    checkpoint, numeric, tokenizer = load_context()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    print(f"checkpoint {checkpoint.sha256}  tensors={len(checkpoint.arrays)}")
    print(f"tokenizer  {tokenizer.source_sha256}")
    print(f"numeric    {numeric.source_sha256}")

    regression = run_regression(checkpoint, numeric, tokenizer)
    (out / "regression.json").write_text(
        json.dumps(regression, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    summary = regression["summary"]
    print(f"regression {summary['passed']}/{summary['total']}  cross-platform={summary['cross_platform_token_equal']}")
    if summary["passed"] != summary["total"]:
        for row in regression["cases"]:
            if not row["pass"]:
                print(f"FAIL {row['platform']} {row['question']!r}: {row['actual_tokens']} != {row['expected_tokens']}")
        return 1
    if args.check:
        return 0

    platforms = PLATFORMS if args.platform == "both" else (args.platform,)
    results: dict[str, GenerationResult] = {}
    payloads: dict[str, dict] = {}
    for platform in platforms:
        backend = make_backend(platform, checkpoint, numeric)
        result = generate(backend, tokenizer, args.question)
        results[platform] = result
        payload = session_payload(result, checkpoint, tokenizer, numeric)
        payloads[platform] = payload
        (out / f"session-{platform}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"{platform}: {result.tokens} -> {result.text}")

    generated_at = datetime.now(timezone.utc).isoformat()
    computed_parity = None
    parity_by_step: list[dict[str, bool]] = []
    if "cpu" in results and "gpu" in results:
        cpu_steps = results["cpu"].steps
        gpu_steps = results["gpu"].steps
        if len(cpu_steps) == len(gpu_steps):
            parity_by_step = [
                {
                    "step": left.step,
                    "final_hidden_bf16": left.final_hidden_bf16 == right.final_hidden_bf16,
                    "logits_bf16": left.logits_bf16 == right.logits_bf16,
                }
                for left, right in zip(cpu_steps, gpu_steps)
            ]
            computed_parity = all(
                row["final_hidden_bf16"] and row["logits_bf16"]
                for row in parity_by_step
            )
    summary_payload = {
        "schema_version": 1,
        "generated_at": generated_at,
        "question": args.question,
        "prompt_tokens": results[platforms[0]].prompt,
        "platforms": {
            platform: {
                "backend": results[platform].backend_info["backend"],
                "target": results[platform].backend_info["target"],
                "tokens": results[platform].tokens,
                "text": results[platform].text,
                "token_sha256": payloads[platform]["token_sha256"],
                "session": f"session-{platform}.json",
            }
            for platform in platforms
        },
        "platforms_equal": len({tuple(results[p].tokens) for p in platforms}) == 1,
        "bitwise_parity": computed_parity,
        "bitwise_parity_by_step": parity_by_step,
        "rtl_evidence": rtl_evidence(args.question),
        "question_membership": question_membership(args.question),
        "runtime_answer_lookup": False,
        "regression": regression,
        "bindings": {
            "checkpoint": str(checkpoint.path.relative_to(ROOT)),
            "checkpoint_sha256": checkpoint.sha256,
            "tokenizer_inputs": str(tokenizer.source_path.relative_to(ROOT)),
            "tokenizer_inputs_sha256": tokenizer.source_sha256,
            "numeric_lut_header": str(LUT_HEADER.relative_to(ROOT)),
            "numeric_lut_header_sha256": numeric.source_sha256,
        },
        "boundary": boundary_for(args.question),
    }
    (out / "answer.json").write_text(
        json.dumps(summary_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out / "answer.md").write_text(_answer_markdown(summary_payload), encoding="utf-8")
    print(f"wrote {out}")
    return 0 if summary_payload["platforms_equal"] and computed_parity is not False else 2


if __name__ == "__main__":
    raise SystemExit(main())
