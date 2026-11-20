"""VexRiscv RV32IM scalar target model.

This is a functional execution model of the single-hart scalar firmware path
defined by ``student_mini_native_nano.c``.  It owns the INT8 weights and runs
every operator in program order with explicit binary32 rounding and the frozen
Q-format/LUT primitives.  It is not an RTL or gate-level simulation, and it
does not use host SIMD, NumPy, CUDA or threads.

The separate real-RTL run (VexRiscv RTL + LiteX SoC RTL, Verilator) is under
``rtl/`` and is not produced by this module.
"""
from __future__ import annotations

from typing import Any

from .checkpoint import Checkpoint
from .numeric import (
    NumericContract,
    bf16_rne_bits,
    bf16_value,
    f32,
    quantize,
    rne_div,
    rounded,
)
from .model import TargetBackend


class VexRiscvBackend(TargetBackend):
    platform = "cpu"
    backend = "vexriscv-rv32im-functional"
    target = (
        "VexRiscv RV32IM, one hart, 4 KiB I/D-cache profile "
        "(SPEC.json hardware.cpu)"
    )

    def __init__(self, checkpoint: Checkpoint, numeric: NumericContract):
        super().__init__(checkpoint, numeric)
        self.work: dict[str, int] = {}

    def begin_session(self) -> None:
        self.work = {
            "int8_mac": 0,
            "int32_accumulate": 0,
            "fp32_ops": 0,
            "bf16_rounds": 0,
            "lut_reads": 0,
            "quantized_elements": 0,
            "weight_bytes_read": 0,
            "operator_calls": 0,
        }

    def info(self) -> dict[str, Any]:
        return {
            "platform": self.platform,
            "backend": self.backend,
            "target": self.target,
            "isa": "RV32IM",
            "harts": 1,
            "cache_profile_kib": 4,
            "nominal_clock_hz": 100_000_000,
            "host_acceleration": "none (scalar Python interpreter of the target ABI)",
            "evidence_level": (
                "functional operator-ABI execution; not RTL/gate/physical sign-off; "
                "separate real-RTL/RTLSIM evidence for 根号五等于几 is under rtl/"
            ),
        }

    def stats(self) -> dict[str, Any]:
        return dict(self.work)

    # ------------------------------------------------------------------
    # small counter helpers
    def _mac(self, count: int = 1) -> None:
        self.work["int8_mac"] += count

    def _acc(self, count: int = 1) -> None:
        self.work["int32_accumulate"] += count

    def _fp(self, count: int = 1) -> None:
        self.work["fp32_ops"] += count

    def _bf(self, count: int = 1) -> None:
        self.work["bf16_rounds"] += count

    # ------------------------------------------------------------------
    def embedding(self, token: int) -> list[float]:
        self.work["operator_calls"] += 1
        table = self.weights["embedding"]
        scale = f32(self.scales["embedding"])
        result: list[float] = []
        for index in range(16):
            self.work["weight_bytes_read"] += 1
            self._fp(1)
            result.append(rounded(f32(f32(float(table[token * 16 + index])) * scale)))
            self._bf(1)
        return result

    def rmsnorm(self, name: str, value: list[float]) -> list[float]:
        self.work["operator_calls"] += 1
        weight = self.weights[name]
        scale = f32(self.scales[name])
        total = f32(0.0)
        for item in value:
            self._fp(2)
            total = f32(total + f32(f32(item) * f32(item)))
        mean = f32(f32(f32(total) / f32(16.0)) + f32(0.000001))
        root = f32(mean if mean > f32(1.0) else f32(1.0))
        for _ in range(12):
            self._fp(3)
            root = f32(f32(0.5) * f32(root + f32(mean / root)))
        result: list[float] = []
        for index in range(16):
            self._fp(3)
            gain = f32(f32(float(weight[index])) * scale)
            result.append(rounded(f32(f32(value[index] / root) * gain)))
            self._bf(1)
        return result

    def matmul(
        self, name: str, value: list[float], in_dim: int, out_dim: int, transpose: bool
    ) -> list[float]:
        self.work["operator_calls"] += 1
        weight = self.weights[name]
        activation, activation_scale = self.quantize(value[:in_dim])
        combined = f32(f32(activation_scale) * f32(self.scales[name]))
        output: list[float] = []
        for column in range(out_dim):
            accumulator = 0
            for row in range(in_dim):
                self._mac(1)
                self._acc(1)
                self.work["weight_bytes_read"] += 1
                if transpose:
                    accumulator += activation[row] * weight[column * in_dim + row]
                else:
                    accumulator += activation[row] * weight[row * out_dim + column]
            self._fp(2)
            output.append(rounded(f32(f32(float(accumulator)) * combined)))
            self._bf(1)
        return output

    def rope(self, value: list[float], offset: int, position: int) -> None:
        self.work["operator_calls"] += 1
        pi = f32(3.14159265358979323846)
        tau = f32(6.28318530717958647692)
        for pair in range(2):
            self._fp(1)
            angle = f32(float(position) * (f32(0.01) if pair else f32(1.0)))
            while angle > pi:
                self._fp(1)
                angle = f32(angle - tau)
            self._fp(1)
            angle2 = f32(angle * angle)
            sine = f32(-0.0000000250521084)
            for coefficient in (
                0.0000027557319224,
                -0.0001984126984127,
                0.0083333333333333,
                -0.1666666666666667,
            ):
                self._fp(2)
                sine = f32(f32(coefficient) + f32(angle2 * sine))
            self._fp(2)
            sine = f32(angle * f32(f32(1.0) + f32(angle2 * sine)))
            cosine = f32(0.0000000020876757)
            for coefficient in (
                -0.0000002755731922,
                0.0000248015873016,
                -0.0013888888888889,
                0.0416666666666667,
                -0.5,
            ):
                self._fp(2)
                cosine = f32(f32(coefficient) + f32(angle2 * cosine))
            self._fp(2)
            cosine = f32(f32(1.0) + f32(angle2 * cosine))
            even = value[offset + 2 * pair]
            odd = value[offset + 2 * pair + 1]
            self._fp(4)
            value[offset + 2 * pair] = rounded(f32(f32(even * cosine) - f32(odd * sine)))
            value[offset + 2 * pair + 1] = rounded(f32(f32(even * sine) + f32(odd * cosine)))
            self._bf(2)

    def quantize(self, value: list[float]) -> tuple[list[int], float]:
        self.work["operator_calls"] += 1
        self.work["quantized_elements"] += len(value)
        codes, scale = quantize(value)
        self._fp(len(value) + 1)
        return codes, scale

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
        self.work["operator_calls"] += 1
        numeric = self.numeric
        output = [[0] * 8 for _ in range(rows)]
        for row in range(rows):
            visible = length - rows + row + 1
            ids = list(range(visible))
            count = visible
            scores: list[int] = []
            for token in range(visible):
                accumulator = 0
                for index in range(8):
                    self._mac(1)
                    accumulator += index_query[row * 8 + index] * index_keys[token * 8 + index]
                scores.append(numeric.q5_11(accumulator, index_scale))
                self.work["lut_reads"] += 1
            if prefill:
                for left in range(visible):
                    for right in range(left + 1, visible):
                        if (
                            scores[ids[right]] > scores[ids[left]]
                            or (
                                scores[ids[right]] == scores[ids[left]]
                                and ids[right] < ids[left]
                            )
                        ):
                            ids[left], ids[right] = ids[right], ids[left]
                if count > 4:
                    count = 4
            maximum = 0
            denominator = 0
            numerator = [0] * 8
            for position in range(count):
                accumulator = 0
                token = ids[position]
                for index in range(12):
                    self._mac(1)
                    accumulator += query[row * 12 + index] * keys[token * 12 + index]
                score = numeric.q5_11(accumulator, score_scale)
                self.work["lut_reads"] += 1
                if position == 0:
                    maximum = score
                    denominator = 32768
                    for index in range(8):
                        numerator[index] = keys[token * 12 + index] * 32768
                else:
                    next_maximum = maximum if maximum > score else score
                    old = numeric.exp_neg_q15(maximum - next_maximum)
                    added = numeric.exp_neg_q15(score - next_maximum)
                    self.work["lut_reads"] += 2
                    denominator = rne_div(denominator * old, 32768) + added
                    for index in range(8):
                        numerator[index] = (
                            rne_div(numerator[index] * old, 32768)
                            + keys[token * 12 + index] * added
                        )
                    maximum = next_maximum
            for index in range(8):
                code = rne_div(numerator[index] * 65536, denominator)
                self._fp(2)
                output[row][index] = bf16_rne_bits(f32(f32(float(code) / f32(65536.0)) * f32(value_scale)))
                self._bf(1)
        return output

    def expert(self, expert_id: int, value: list[int], input_scale: float) -> list[int]:
        self.work["operator_calls"] += 1
        numeric = self.numeric
        gate_name = "shared_gate" if expert_id == 2 else "gate"
        up_name = "shared_up" if expert_id == 2 else "up"
        down_name = "shared_down" if expert_id == 2 else "down"
        offset = 0 if expert_id == 2 else expert_id * 256
        gate_weight = self.weights[gate_name]
        up_weight = self.weights[up_name]
        down_weight = self.weights[down_name]
        gate_scale = f32(f32(input_scale) * f32(self.scales[gate_name]))
        up_scale = f32(f32(input_scale) * f32(self.scales[up_name]))
        down_scale = f32(f32(2.0**-6) * f32(self.scales[down_name]))
        intermediate = [0] * 16
        for row in range(16):
            gate_accumulator = 0
            up_accumulator = 0
            for column in range(16):
                self._mac(2)
                self.work["weight_bytes_read"] += 2
                gate_accumulator += value[column] * gate_weight[offset + column * 16 + row]
                up_accumulator += value[column] * up_weight[offset + column * 16 + row]
            gate = numeric.q5_11(gate_accumulator, gate_scale)
            up = numeric.q5_11(up_accumulator, up_scale)
            self.work["lut_reads"] += 2
            intermediate[row] = numeric.q22_requantize_int8(
                numeric.silu_q11(gate) * up, f32(2.0**-6)
            )
            self.work["lut_reads"] += 1
        output: list[int] = []
        for row in range(16):
            accumulator = 0
            for column in range(16):
                self._mac(1)
                self._acc(1)
                self.work["weight_bytes_read"] += 1
                accumulator += intermediate[column] * down_weight[offset + column * 16 + row]
            self._fp(2)
            output.append(bf16_rne_bits(f32(f32(float(accumulator)) * down_scale)))
            self._bf(1)
        return output

    def residual(self, hidden: list[float], projected: list[float]) -> list[float]:
        self.work["operator_calls"] += 1
        result: list[float] = []
        for index in range(16):
            self._fp(2)
            result.append(rounded(f32(f32(hidden[index]) + f32(projected[index]))))
            self._bf(1)
        return result

    def residual_experts(
        self, hidden: list[float], routed: list[int], shared: list[int]
    ) -> list[float]:
        self.work["operator_calls"] += 1
        result: list[float] = []
        for index in range(16):
            self._fp(3)
            result.append(
                rounded(
                    f32(
                        f32(hidden[index])
                        + f32(f32(bf16_value(routed[index])) + f32(bf16_value(shared[index])))
                    )
                )
            )
            self._bf(1)
        return result

    def argmax(self, logits: list[float]) -> int:
        self.work["operator_calls"] += 1
        best = 0
        for index in range(1, len(logits)):
            self._fp(1)
            if logits[index] > logits[best]:
                best = index
        return best
