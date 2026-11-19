"""Bit-exact numeric contract of the delivered student-mini-v1 Nano runtime.

This module is the Python counterpart of

    source/student-mini-v1-cpu-gpu/sources/software/operator_scalar.c
    source/student-mini-v1-cpu-gpu/sources/software/include/numeric_luts.h

and keeps the binary32 rounding points explicit.  It deliberately does not
use NumPy: a Python float is a binary64 value, so every operation that the C
contract performs in ``float`` is rounded back to binary32 here.

The two target backends share these primitives.  That is intentional: the
LUTs and integer requantisation rules are part of the frozen ABI, while the
backends differ in *where and how* the work is scheduled (one scalar hart vs.
an 8-lane SIMT device).
"""
from __future__ import annotations

import hashlib
import math
import re
import struct
from pathlib import Path

_F32 = struct.Struct("<f")
_U32 = struct.Struct("<I")

TWO_M16 = 2.0**-16
TWO_P16 = 2.0**16


def f32(value: float) -> float:
    """Round a Python float to IEEE-754 binary32."""
    return _F32.unpack(_F32.pack(float(value)))[0]


def float_bits(value: float) -> int:
    return _U32.unpack(_F32.pack(float(value)))[0]


def bf16_rne_bits(value: float) -> int:
    """Round binary32 to bfloat16, round-to-nearest-even, return the bits."""
    bits = float_bits(value)
    upper = bits >> 16
    lower = bits & 0xFFFF
    if lower > 0x8000 or (lower == 0x8000 and (upper & 1)):
        upper = (upper + 1) & 0xFFFF
    return upper


def bf16_value(upper: int) -> float:
    """Reinterpret 16 stored bfloat16 bits as binary32."""
    return _F32.unpack(_U32.pack((upper & 0xFFFF) << 16))[0]


def rounded(value: float) -> float:
    """The C helper ``rounded``: bf16 RNE followed by widening to binary32."""
    return bf16_value(bf16_rne_bits(value))


def clamp_scale(value: float) -> float:
    """``clamp`` from student_mini_native_nano.c, evaluated in binary32."""
    value = f32(value)
    if value < TWO_M16:
        return f32(TWO_M16)
    if value > TWO_P16:
        return f32(TWO_P16)
    return value


def rne_float(value: float) -> int:
    """C ``rne_float``: truncate toward zero, then round half to even."""
    value = f32(value)
    quotient = int(value)  # Python int() truncates toward zero, like C.
    if value < f32(float(quotient)):
        quotient -= 1
    remainder = f32(value - f32(float(quotient)))
    if remainder > 0.5 or (remainder == 0.5 and (quotient & 1)):
        quotient += 1
    return quotient


def round_divide_even_u64(numerator: int, denominator: int) -> int:
    """``round_divide_even_u64`` from operator_scalar.c."""
    quotient, remainder = divmod(numerator, denominator)
    half = denominator >> 1
    if remainder > half or (
        remainder == half and (denominator & 1) == 0 and (quotient & 1)
    ):
        quotient += 1
    return quotient


def rne_div(numerator: int, denominator: int) -> int:
    """Signed integer division with round-to-nearest-even (C ``rne_div``)."""
    magnitude = -numerator if numerator < 0 else numerator
    quotient = round_divide_even_u64(magnitude, denominator)
    return -quotient if numerator < 0 else quotient


def quantize(values: list[float]) -> tuple[list[int], float]:
    """Per-vector symmetric INT8 activation quantisation (C ``quantize``)."""
    peak = 0.0
    for value in values:
        magnitude = -value if value < 0 else value
        if magnitude > peak:
            peak = magnitude
    scale = clamp_scale(f32(f32(peak) / f32(127.0))) if peak else f32(1.0)
    out: list[int] = []
    for value in values:
        code = rne_float(f32(f32(value) / scale))
        if code < -128:
            code = -128
        elif code > 127:
            code = 127
        out.append(code)
    return out, scale


class NumericContract:
    """LUT-backed integer primitives from ``operator_scalar.c``."""

    def __init__(self, exp_lut: list[int], silu_lut: list[int], source_sha256: str):
        if len(exp_lut) != 1025 or len(silu_lut) != 2049:
            raise ValueError("numeric LUT sizes do not match the frozen contract")
        self.exp_lut = exp_lut
        self.silu_lut = silu_lut
        self.source_sha256 = source_sha256

    @classmethod
    def from_header(cls, path: Path) -> "NumericContract":
        text = Path(path).read_text(encoding="utf-8")
        exp = _extract_lut(text, "course_exp_q15_q6_lut", 1025)
        silu = _extract_lut(text, "course_silu_q11_q6_lut", 2049)
        return cls(exp, silu, hashlib.sha256(Path(path).read_bytes()).hexdigest())

    def q5_11(self, value: int, scale: float) -> int:
        """``course_int32_scale_to_q5_11`` (signed Q5.11 saturation)."""
        scale = f32(scale)
        if not (math.isfinite(scale) and scale > 0.0 and TWO_M16 <= scale <= TWO_P16):
            raise ValueError("scale outside the frozen contract")
        bits = float_bits(scale)
        exponent = (bits >> 23) & 0xFF
        significand = 0x800000 | (bits & 0x7FFFFF)
        magnitude = -value if value < 0 else value
        product = magnitude * significand
        shift = exponent - 139
        if shift >= 0:
            scaled = product << shift
        else:
            scaled = round_divide_even_u64(product, 1 << -shift)
        if value < 0:
            return -32768 if scaled >= 32768 else -scaled
        return 32767 if scaled >= 32767 else scaled

    def exp_neg_q15(self, delta_q5_11: int) -> int:
        """``course_exp_neg_q15`` (Q1.15 exp lookup, delta clamped at 0)."""
        if delta_q5_11 > 0:
            delta_q5_11 = 0
        if delta_q5_11 < -32768:
            delta_q5_11 = -32768
        index_q6 = _round_q11_to_q6(delta_q5_11)
        return self.exp_lut[index_q6 + 1024]

    def silu_q11(self, value_q5_11: int) -> int:
        """``course_silu_q11`` (Q5.11 SiLU lookup)."""
        if value_q5_11 > 32767:
            value_q5_11 = 32767
        if value_q5_11 < -32768:
            value_q5_11 = -32768
        index_q6 = _round_q11_to_q6(value_q5_11)
        if index_q6 > 1024:
            index_q6 = 1024
        if index_q6 < -1024:
            index_q6 = -1024
        return self.silu_lut[index_q6 + 1024]

    def q22_requantize_int8(self, value_q22: int, scale: float) -> int:
        """``course_q22_requantize_int8`` (RNE then INT8 saturation)."""
        scale = f32(scale)
        if not (math.isfinite(scale) and scale > 0.0 and TWO_M16 <= scale <= TWO_P16):
            raise ValueError("scale outside the frozen contract")
        if value_q22 < -(1 << 47) or value_q22 > (1 << 47) - 1:
            raise ValueError("Q22 value outside the frozen requantisation range")
        bits = float_bits(scale)
        exponent = (bits >> 23) & 0xFF
        significand = 0x800000 | (bits & 0x7FFFFF)
        magnitude = -value_q22 if value_q22 < 0 else value_q22
        shift = 128 - exponent
        if shift >= 0:
            if magnitude > ((1 << 64) - 1) >> shift:
                return -128 if value_q22 < 0 else 127
            numerator = magnitude << shift
        else:
            numerator = magnitude >> -shift
        rounded_value = round_divide_even_u64(numerator, significand)
        if value_q22 < 0:
            return -128 if rounded_value >= 128 else -rounded_value
        return 127 if rounded_value >= 127 else rounded_value


def _round_q11_to_q6(value: int) -> int:
    magnitude = -value if value < 0 else value
    quotient = magnitude >> 5
    remainder = magnitude & 31
    if remainder > 16 or (remainder == 16 and (quotient & 1)):
        quotient += 1
    return -quotient if value < 0 else quotient


def _extract_lut(text: str, name: str, expected: int) -> list[int]:
    match = re.search(
        re.escape(name) + r"\s*\[\s*\d+\s*\]\s*=\s*\{(.*?)\}\s*;",
        text,
        re.DOTALL,
    )
    if not match:
        raise ValueError(f"numeric LUT {name} not found")
    body = re.sub(r"/\*.*?\*/", "", match.group(1), flags=re.DOTALL)
    body = re.sub(r"//[^\n]*", "", body)
    values = [int(token.rstrip("uU"), 0) for token in re.findall(r"-?\d+[uU]?", body)]
    if len(values) != expected:
        raise ValueError(f"numeric LUT {name}: expected {expected}, got {len(values)}")
    return values
