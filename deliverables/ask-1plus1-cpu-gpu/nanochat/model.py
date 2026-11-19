"""Autoregressive deployment loop of the delivered student-mini-v1 Nano LLM.

The control flow is a literal port of ``mini_native_generate`` in
``sources/software/student_mini_native_nano.c``.  Every numeric operator is
dispatched to a target backend (VexRiscv scalar CPU or Vortex SIMT GPU); the
Python process only carries the prompt, the token hand-off, and the evidence
buffers, exactly like the host driver around the real firmware.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Any

from .checkpoint import Checkpoint
from .numeric import (
    NumericContract,
    bf16_rne_bits,
    bf16_value,
    clamp_scale,
    f32,
    rounded,
)
from .tokenizer import EOS, Tokenizer

CONTEXT = 32
MAX_NEW_TOKENS = 12
HIDDEN = 16
VOCAB = 256
SQRT_12 = f32(math.sqrt(12.0))


class BackendError(RuntimeError):
    pass


class TargetBackend:
    """Operator ABI executed by one target platform model."""

    platform = "unknown"
    backend = "unknown"
    target = "unknown"

    def __init__(self, checkpoint: Checkpoint, numeric: NumericContract):
        self.checkpoint = checkpoint
        self.numeric = numeric
        self.weights = checkpoint.arrays
        self.scales = checkpoint.scales

    # -- lifecycle ---------------------------------------------------------
    def begin_session(self) -> None:
        raise NotImplementedError

    def info(self) -> dict[str, Any]:
        raise NotImplementedError

    def stats(self) -> dict[str, Any]:
        raise NotImplementedError

    # -- numeric kernels ---------------------------------------------------
    def embedding(self, token: int) -> list[float]:
        raise NotImplementedError

    def rmsnorm(self, name: str, value: list[float]) -> list[float]:
        raise NotImplementedError

    def matmul(
        self, name: str, value: list[float], in_dim: int, out_dim: int, transpose: bool
    ) -> list[float]:
        raise NotImplementedError

    def rope(self, value: list[float], offset: int, position: int) -> None:
        """Apply RoPE to ``value[offset:offset+4]`` in place (C ``rope``)."""
        raise NotImplementedError

    def quantize(self, value: list[float]) -> tuple[list[int], float]:
        raise NotImplementedError

    def attention(
        self,
        prefill: bool,
        rows: int,
        length: int,
        query: list[int],
        keys: list[int],
        index_query: list[int],
        index_keys: list[int],
        score_scale: float,
        index_scale: float,
        value_scale: float,
    ) -> list[list[int]]:
        raise NotImplementedError

    def expert(
        self, expert_id: int, value: list[int], input_scale: float
    ) -> list[int]:
        raise NotImplementedError

    def residual(self, hidden: list[float], projected: list[float]) -> list[float]:
        raise NotImplementedError

    def residual_experts(
        self, hidden: list[float], routed: list[int], shared: list[int]
    ) -> list[float]:
        raise NotImplementedError

    def argmax(self, logits: list[float]) -> int:
        raise NotImplementedError


@dataclass
class StepRecord:
    step: int
    rows: int
    start: int
    length: int
    token: int
    token_text: str
    final_hidden_bf16: list[int]
    logits_bf16: list[int]
    top5: list[dict[str, Any]]


@dataclass
class GenerationResult:
    question: str
    prompt: list[int]
    prompt_text: str
    tokens: list[int]
    text: str
    steps: list[StepRecord] = field(default_factory=list)
    p1_calls: int = 0
    p2_calls: int = 0
    p3_calls: int = 0
    wall_seconds: float = 0.0
    backend_info: dict[str, Any] = field(default_factory=dict)
    backend_stats: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "question": self.question,
            "prompt": self.prompt,
            "prompt_text": self.prompt_text,
            "tokens": self.tokens,
            "text": self.text,
            "p1_calls": self.p1_calls,
            "p2_calls": self.p2_calls,
            "p3_calls": self.p3_calls,
            "wall_seconds_host": round(self.wall_seconds, 6),
            "backend": dict(self.backend_info),
            "work": dict(self.backend_stats),
            "steps": [
                {
                    "step": step.step,
                    "rows": step.rows,
                    "start": step.start,
                    "length": step.length,
                    "token": step.token,
                    "token_text": step.token_text,
                    "final_hidden_bf16": [
                        f"{value:04x}" for value in step.final_hidden_bf16
                    ],
                    "logits_bf16": [f"{value:04x}" for value in step.logits_bf16],
                    "top5": step.top5,
                }
                for step in self.steps
            ],
        }


def generate(
    backend: TargetBackend,
    tokenizer: Tokenizer,
    question: str,
    *,
    max_new_tokens: int = MAX_NEW_TOKENS,
) -> GenerationResult:
    """Run the whole session on ``backend`` and return token/evidence data."""
    prompt = tokenizer.prompt_tokens(question)
    if len(prompt) + max_new_tokens > CONTEXT:
        raise ValueError("prompt plus generation budget exceeds the 32-token context")
    backend.begin_session()
    started = time.monotonic()

    cache = [[0.0] * 12 for _ in range(CONTEXT)]
    index_cache = [[0.0] * 8 for _ in range(CONTEXT)]
    hidden = [[0.0] * HIDDEN for _ in range(CONTEXT)]
    normalized = [[0.0] * HIDDEN for _ in range(CONTEXT)]
    queries = [[0.0] * 12 for _ in range(CONTEXT)]
    index_queries = [[0.0] * 8 for _ in range(CONTEXT)]

    generated: list[int] = []
    steps: list[StepRecord] = []
    length = 0
    p1 = p2 = p3 = 0

    for step in range(max_new_tokens):
        rows = len(prompt) if step == 0 else 1
        start = length
        length += rows
        for row in range(rows):
            token = generated[step - 1] if step else prompt[row]
            hidden[row] = backend.embedding(token)
            normalized[row] = backend.rmsnorm("attention_norm", hidden[row])
            cache[start + row][0:8] = backend.matmul(
                "attention_ckv", normalized[row], 16, 8, False
            )
            cache[start + row][8:12] = backend.matmul(
                "attention_kpe", normalized[row], 16, 4, False
            )
            backend.rope(cache[start + row], 8, start + row)
            index_cache[start + row] = backend.matmul(
                "attention_index_k", normalized[row], 16, 8, False
            )
            queries[row][0:8] = backend.matmul(
                "attention_q_nope", normalized[row], 16, 8, False
            )
            queries[row][8:12] = backend.matmul(
                "attention_q_pe", normalized[row], 16, 4, False
            )
            backend.rope(queries[row], 8, start + row)
            index_queries[row] = backend.matmul(
                "attention_index_q", normalized[row], 16, 8, False
            )

        key_flat = [item for row in cache[:length] for item in row]
        index_key_flat = [item for row in index_cache[:length] for item in row]
        query_flat = [item for row in queries[:rows] for item in row]
        index_query_flat = [item for row in index_queries[:rows] for item in row]

        keys, key_scale = backend.quantize(key_flat)
        index_keys, index_key_scale = backend.quantize(index_key_flat)
        quantized_query, query_scale = backend.quantize(query_flat)
        quantized_index_query, index_query_scale = backend.quantize(index_query_flat)

        score_scale = clamp_scale(f32(f32(query_scale * key_scale) / SQRT_12))
        index_scale = clamp_scale(f32(index_query_scale * index_key_scale))
        attended = backend.attention(
            step == 0,
            rows,
            length,
            quantized_query,
            keys,
            quantized_index_query,
            index_keys,
            score_scale,
            index_scale,
            key_scale,
        )
        if step:
            p2 += 1
        else:
            p1 += 1

        for row in range(rows):
            value = [bf16_value(bits) for bits in attended[row]]
            projected = backend.matmul("attention_out", value, 8, 16, False)
            hidden[row] = backend.residual(hidden[row], projected)
            normalized[row] = backend.rmsnorm("moe_norm", hidden[row])
            router = backend.matmul("router", normalized[row], 16, 2, False)
            chosen = 1 if router[1] > router[0] else 0
            activation, activation_scale = backend.quantize(normalized[row])
            routed = backend.expert(chosen, activation, activation_scale)
            shared = backend.expert(2, activation, activation_scale)
            p3 += 2
            hidden[row] = backend.residual_experts(hidden[row], routed, shared)

        final = backend.rmsnorm("final_norm", hidden[rows - 1])
        logits = backend.matmul("lm_head", final, 16, VOCAB, True)
        best = backend.argmax(logits)
        if not 0 <= best < VOCAB:
            raise BackendError(f"argmax returned {best}")
        final_hidden_bits = [bf16_rne_bits(item) for item in final]
        logits_bits = [bf16_rne_bits(item) for item in logits]
        order = sorted(range(VOCAB), key=lambda index: (-logits[index], index))[:5]
        steps.append(
            StepRecord(
                step=step,
                rows=rows,
                start=start,
                length=length,
                token=best,
                token_text=tokenizer.reverse.get(best, "[UNK]"),
                final_hidden_bf16=final_hidden_bits,
                logits_bf16=logits_bits,
                top5=[
                    {
                        "token": index,
                        "text": tokenizer.reverse.get(index, "[UNK]"),
                        "logit": round(logits[index], 9),
                        "bf16": f"{logits_bits[index]:04x}",
                    }
                    for index in order
                ],
            )
        )
        generated.append(best)
        if best == EOS:
            break
    result = GenerationResult(
        question=question,
        prompt=prompt,
        prompt_text=tokenizer.decode(prompt, keep_eos=True),
        tokens=generated,
        text=tokenizer.decode(generated),
        steps=steps,
        p1_calls=p1,
        p2_calls=p2,
        p3_calls=p3,
        wall_seconds=time.monotonic() - started,
        backend_info=backend.info(),
        backend_stats=backend.stats(),
    )
    return result
