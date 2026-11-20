"""Vortex SIMT target model (1 core / 2 warps / 4 threads = 8 lanes).

The device model mirrors the delivered GPU profile in ``SPEC.json``:
``cores=1, warps=2, threads=4, l2_kib=0`` and the SimX functional backend.
Work is dispatched in warp rounds over eight lanes; the bit-exact seams that
the golden requires (the sequential RMSNorm reduction and the prefill top-k
sort) are executed by lane 0 as scalar control, so no floating-point
reassociation is introduced.  Matmuls, embedding, RoPE, attention numerator
lanes, expert rows, residual vectors and the LM-head argmax are lane-parallel.

No CUDA, OpenCL, host GPU or host SIMD is used: this is the functional device
model, not a claim of RTL/physical execution.  The separate real Vortex RTL
RTLSIM run is under ``rtl/`` and is not produced by this module.
"""
from __future__ import annotations

from typing import Any, Callable

from .checkpoint import Checkpoint
from .numeric import (
    NumericContract,
    bf16_rne_bits,
    bf16_value,
    clamp_scale,
    f32,
    rne_div,
    rne_float,
    rounded,
)
from .model import TargetBackend

LANES = 8


class VortexSimXBackend(TargetBackend):
    platform = "gpu"
    backend = "vortex-simx-functional"
    target = (
        "Vortex, 1 core / 2 warps / 4 threads (8 lanes), no L2, SimX functional backend "
        "(SPEC.json hardware.gpu)"
    )
    warps = 2
    threads = 4
    lanes = LANES

    def __init__(self, checkpoint: Checkpoint, numeric: NumericContract):
        super().__init__(checkpoint, numeric)
        self.work: dict[str, Any] = {}

    def begin_session(self) -> None:
        self.work = {
            "cores": 1,
            "warps": self.warps,
            "threads_per_warp": self.threads,
            "lanes": self.lanes,
            "kernel_launches": 0,
            "warp_rounds": 0,
            "lane_work_items": 0,
            "scalar_control_ops": 0,
            "max_active_lanes": 0,
            "per_warp_work_items": [0] * self.warps,
            "per_lane_work_items": [0] * self.lanes,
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
            "cores": 1,
            "warps": self.warps,
            "threads_per_warp": self.threads,
            "lanes": self.lanes,
            "l2_kib": 0,
            "functional_backend": "simx",
            "performance_backend": "rtlsim (not used by this functional session)",
            "host_acceleration": "none (Python SIMT model; no CUDA/OpenCL/host GPU)",
            "evidence_level": (
                "functional operator-ABI execution; not RTL/gate/physical sign-off; "
                "separate real-RTL/RTLSIM evidence for 根号五等于几 is under rtl/"
            ),
        }

    def stats(self) -> dict[str, Any]:
        return dict(self.work)

    # ------------------------------------------------------------------
    def _scalar_control(self, operations: int = 1) -> None:
        self.work["scalar_control_ops"] += operations
        self.work["warp_rounds"] += operations

    def _dispatch(self, items: int, worker: Callable[[int, int], None]) -> None:
        if items <= 0:
            return
        self.work["kernel_launches"] += 1
        rounds = (items + self.lanes - 1) // self.lanes
        self.work["warp_rounds"] += rounds
        self.work["max_active_lanes"] = max(
            self.work["max_active_lanes"], min(items, self.lanes)
        )
        for item in range(items):
            lane = item % self.lanes
            warp = lane // self.threads
            self.work["lane_work_items"] += 1
            self.work["per_warp_work_items"][warp] += 1
            self.work["per_lane_work_items"][lane] += 1
            worker(item, lane)

    def _gpu_quantize(self, value: list[float]) -> tuple[list[int], float]:
        """Lane-parallel activation quantisation with an exact max reduction."""
        self.work["quantized_elements"] += len(value)
        peak = 0.0

        def max_worker(item: int, lane: int) -> None:
            nonlocal peak
            magnitude = -value[item] if value[item] < 0 else value[item]
            if magnitude > peak:
                peak = magnitude
            self.work["fp32_ops"] += 1

        self._dispatch(len(value), max_worker)
        scale = clamp_scale(f32(f32(peak) / f32(127.0))) if peak else f32(1.0)
        codes = [0] * len(value)

        def code_worker(item: int, lane: int) -> None:
            quotient = f32(f32(value[item]) / scale)
            code = rne_float(quotient)
            if code < -128:
                code = -128
            elif code > 127:
                code = 127
            codes[item] = code
            self.work["fp32_ops"] += 1

        self._dispatch(len(value), code_worker)
        return codes, scale

    # ------------------------------------------------------------------
    def embedding(self, token: int) -> list[float]:
        self.work["operator_calls"] += 1
        table = self.weights["embedding"]
        scale = f32(self.scales["embedding"])
        result = [0.0] * 16

        def worker(index: int, lane: int) -> None:
            self.work["weight_bytes_read"] += 1
            self.work["fp32_ops"] += 1
            result[index] = rounded(f32(f32(float(table[token * 16 + index])) * scale))
            self.work["bf16_rounds"] += 1

        self._dispatch(16, worker)
        return result

    def rmsnorm(self, name: str, value: list[float]) -> list[float]:
        self.work["operator_calls"] += 1
        weight = self.weights[name]
        scale = f32(self.scales[name])
        self._scalar_control(1)
        total = f32(0.0)
        for item in value:
            self.work["fp32_ops"] += 2
            total = f32(total + f32(f32(item) * f32(item)))
        mean = f32(f32(f32(total) / f32(16.0)) + f32(0.000001))
        root = f32(mean if mean > f32(1.0) else f32(1.0))
        self._scalar_control(12)
        for _ in range(12):
            self.work["fp32_ops"] += 3
            root = f32(f32(0.5) * f32(root + f32(mean / root)))
        result = [0.0] * 16

        def worker(index: int, lane: int) -> None:
            self.work["fp32_ops"] += 3
            gain = f32(f32(float(weight[index])) * scale)
            result[index] = rounded(f32(f32(value[index] / root) * gain))
            self.work["bf16_rounds"] += 1

        self._dispatch(16, worker)
        return result

    def matmul(
        self, name: str, value: list[float], in_dim: int, out_dim: int, transpose: bool
    ) -> list[float]:
        self.work["operator_calls"] += 1
        weight = self.weights[name]
        activation, activation_scale = self._gpu_quantize(value[:in_dim])
        combined = f32(f32(activation_scale) * f32(self.scales[name]))
        result = [0.0] * out_dim

        def worker(column: int, lane: int) -> None:
            accumulator = 0
            for row in range(in_dim):
                self.work["int8_mac"] += 1
                self.work["int32_accumulate"] += 1
                self.work["weight_bytes_read"] += 1
                if transpose:
                    accumulator += activation[row] * weight[column * in_dim + row]
                else:
                    accumulator += activation[row] * weight[row * out_dim + column]
            self.work["fp32_ops"] += 2
            result[column] = rounded(f32(f32(float(accumulator)) * combined))
            self.work["bf16_rounds"] += 1

        self._dispatch(out_dim, worker)
        return result

    def rope(self, value: list[float], offset: int, position: int) -> None:
        self.work["operator_calls"] += 1
        pi = f32(3.14159265358979323846)
        tau = f32(6.28318530717958647692)

        def worker(pair: int, lane: int) -> None:
            self.work["fp32_ops"] += 1
            angle = f32(float(position) * (f32(0.01) if pair else f32(1.0)))
            while angle > pi:
                self.work["fp32_ops"] += 1
                angle = f32(angle - tau)
            self.work["fp32_ops"] += 1
            angle2 = f32(angle * angle)
            sine = f32(-0.0000000250521084)
            for coefficient in (
                0.0000027557319224,
                -0.0001984126984127,
                0.0083333333333333,
                -0.1666666666666667,
            ):
                self.work["fp32_ops"] += 2
                sine = f32(f32(coefficient) + f32(angle2 * sine))
            self.work["fp32_ops"] += 2
            sine = f32(angle * f32(f32(1.0) + f32(angle2 * sine)))
            cosine = f32(0.0000000020876757)
            for coefficient in (
                -0.0000002755731922,
                0.0000248015873016,
                -0.0013888888888889,
                0.0416666666666667,
                -0.5,
            ):
                self.work["fp32_ops"] += 2
                cosine = f32(f32(coefficient) + f32(angle2 * cosine))
            self.work["fp32_ops"] += 2
            cosine = f32(f32(1.0) + f32(angle2 * cosine))
            even = value[offset + 2 * pair]
            odd = value[offset + 2 * pair + 1]
            self.work["fp32_ops"] += 4
            value[offset + 2 * pair] = rounded(f32(f32(even * cosine) - f32(odd * sine)))
            value[offset + 2 * pair + 1] = rounded(f32(f32(even * sine) + f32(odd * cosine)))
            self.work["bf16_rounds"] += 2

        self._dispatch(2, worker)

    def quantize(self, value: list[float]) -> tuple[list[int], float]:
        self.work["operator_calls"] += 1
        return self._gpu_quantize(value)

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
            scores = [0] * visible

            def index_worker(token: int, lane: int) -> None:
                accumulator = 0
                for index in range(8):
                    self.work["int8_mac"] += 1
                    accumulator += index_query[row * 8 + index] * index_keys[token * 8 + index]
                scores[token] = numeric.q5_11(accumulator, index_scale)
                self.work["lut_reads"] += 1

            self._dispatch(visible, index_worker)
            if prefill:
                self._scalar_control(1)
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
                token = ids[position]
                # Every lane redundantly evaluates the score; lane j owns numerator[j].
                for lane in range(self.lanes):
                    accumulator = 0
                    for index in range(12):
                        self.work["int8_mac"] += 1
                        accumulator += query[row * 12 + index] * keys[token * 12 + index]
                    self.work["lane_work_items"] += 1
                    self.work["int32_accumulate"] += 1
                    if lane == 0:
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
            self._scalar_control(1)
            for index in range(8):
                code = rne_div(numerator[index] * 65536, denominator)
                self.work["fp32_ops"] += 2
                output[row][index] = bf16_rne_bits(
                    f32(f32(float(code) / f32(65536.0)) * f32(value_scale))
                )
                self.work["bf16_rounds"] += 1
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

        def intermediate_worker(row: int, lane: int) -> None:
            gate_accumulator = 0
            up_accumulator = 0
            for column in range(16):
                self.work["int8_mac"] += 2
                self.work["weight_bytes_read"] += 2
                gate_accumulator += value[column] * gate_weight[offset + column * 16 + row]
                up_accumulator += value[column] * up_weight[offset + column * 16 + row]
            gate = numeric.q5_11(gate_accumulator, gate_scale)
            up = numeric.q5_11(up_accumulator, up_scale)
            self.work["lut_reads"] += 3
            intermediate[row] = numeric.q22_requantize_int8(
                numeric.silu_q11(gate) * up, f32(2.0**-6)
            )

        self._dispatch(16, intermediate_worker)
        output = [0] * 16

        def down_worker(row: int, lane: int) -> None:
            accumulator = 0
            for column in range(16):
                self.work["int8_mac"] += 1
                self.work["int32_accumulate"] += 1
                self.work["weight_bytes_read"] += 1
                accumulator += intermediate[column] * down_weight[offset + column * 16 + row]
            self.work["fp32_ops"] += 2
            output[row] = bf16_rne_bits(f32(f32(float(accumulator)) * down_scale))
            self.work["bf16_rounds"] += 1

        self._dispatch(16, down_worker)
        return output

    def residual(self, hidden: list[float], projected: list[float]) -> list[float]:
        self.work["operator_calls"] += 1
        result = [0.0] * 16

        def worker(index: int, lane: int) -> None:
            self.work["fp32_ops"] += 2
            result[index] = rounded(f32(f32(hidden[index]) + f32(projected[index])))
            self.work["bf16_rounds"] += 1

        self._dispatch(16, worker)
        return result

    def residual_experts(
        self, hidden: list[float], routed: list[int], shared: list[int]
    ) -> list[float]:
        self.work["operator_calls"] += 1
        result = [0.0] * 16

        def worker(index: int, lane: int) -> None:
            self.work["fp32_ops"] += 3
            result[index] = rounded(
                f32(
                    f32(hidden[index])
                    + f32(
                        f32(bf16_value(routed[index]))
                        + f32(bf16_value(shared[index]))
                    )
                )
            )
            self.work["bf16_rounds"] += 1

        self._dispatch(16, worker)
        return result

    def argmax(self, logits: list[float]) -> int:
        self.work["operator_calls"] += 1
        self._scalar_control(1)
        local_values = [float("-inf")] * self.lanes
        local_indices = [0] * self.lanes
        for index in range(len(logits)):
            lane = index % self.lanes
            self.work["lane_work_items"] += 1
            self.work["fp32_ops"] += 1
            if logits[index] > local_values[lane]:
                local_values[lane] = logits[index]
                local_indices[lane] = index
        best_value = local_values[0]
        best_index = local_indices[0]
        for lane in range(1, self.lanes):
            self.work["fp32_ops"] += 1
            if local_values[lane] > best_value or (
                local_values[lane] == best_value and local_indices[lane] < best_index
            ):
                best_value = local_values[lane]
                best_index = local_indices[lane]
        return best_index
