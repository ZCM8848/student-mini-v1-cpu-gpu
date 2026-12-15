// Exact host-side numeric verification of GPU P3 optimization primitives
// against the official scalar reference primitives.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <climits>
#include <vector>

#include "numeric_luts.h"

static uint32_t gpu_float_bits(float value) {
    uint32_t u;
    std::memcpy(&u, &value, sizeof(u));
    return u;
}

static uint32_t gpu_signed_magnitude_i32(int32_t value) {
    uint32_t raw = (uint32_t)value;
    uint32_t sign_mask = 0u - (raw >> 31);
    return (raw ^ sign_mask) - sign_mask;
}

static uint64_t gpu_signed_magnitude_i64(int64_t value) {
    uint64_t raw = (uint64_t)value;
    uint64_t sign_mask = UINT64_C(0) - (raw >> 63);
    return (raw ^ sign_mask) - sign_mask;
}

static uint64_t gpu_round_even_u64(uint64_t numerator, uint64_t denominator) {
    uint64_t quotient, remainder;
    if (denominator && !(denominator & (denominator - 1u))) {
        unsigned shift = 0;
        for (uint64_t probe = denominator; probe > 1u; probe >>= 1) ++shift;
        quotient = numerator >> shift;
        remainder = numerator & (denominator - 1u);
    } else {
        quotient = numerator / denominator;
        remainder = numerator % denominator;
    }
    uint64_t half = denominator >> 1;
    if (remainder > half || (remainder == half && !(denominator & 1u) && (quotient & 1u))) ++quotient;
    return quotient;
}

static int32_t gpu_round_q11_to_q6(int32_t value) {
    uint32_t magnitude = gpu_signed_magnitude_i32(value);
    uint32_t quotient = magnitude >> 5;
    uint32_t remainder = magnitude & 31u;
    if (remainder > 16u || (remainder == 16u && (quotient & 1u))) ++quotient;
    return value < 0 ? -(int32_t)quotient : (int32_t)quotient;
}

// Baseline references
static int16_t ref_silu_q11(int32_t value_q5_11) {
    if (value_q5_11 > 32767) value_q5_11 = 32767;
    if (value_q5_11 < -32768) value_q5_11 = -32768;
    int32_t index = gpu_round_q11_to_q6(value_q5_11);
    if (index > 1024) index = 1024;
    if (index < -1024) index = -1024;
    return course_silu_q11_q6_lut[index + 1024];
}

static int ref_int32_scale_to_q5_11(int32_t value, float scale, int16_t *result) {
    if (!result) return -1;
    uint32_t bits = gpu_float_bits(scale);
    if ((bits & 0x7f800000u) == 0x7f800000u || !(bits & 0x7fffffffu) ||
        scale < 0x1p-16f || scale > 0x1p16f) return -2;
    int exponent = (int)((bits >> 23) & 0xffu);
    uint64_t significand = UINT64_C(0x800000) | (bits & 0x7fffffu);
    uint64_t magnitude = gpu_signed_magnitude_i64((int64_t)value);
    uint64_t product = magnitude * significand;
    int shift = exponent - 139;
    uint64_t scaled = shift >= 0 ? product << shift
        : gpu_round_even_u64(product, UINT64_C(1) << -shift);
    if (value < 0) *result = scaled >= 32768u ? INT16_MIN : (int16_t)-(int32_t)scaled;
    else *result = scaled >= 32767u ? INT16_MAX : (int16_t)scaled;
    return 0;
}

static int ref_q22_requantize_int8(int64_t value_q22, float scale, int8_t *result) {
    if (!result) return -1;
    uint32_t bits = gpu_float_bits(scale);
    if ((bits & 0x7f800000u) == 0x7f800000u || !(bits & 0x7fffffffu) ||
        scale < 0x1p-16f || scale > 0x1p16f) return -2;
    if (value_q22 < -INT64_C(140737488355328) ||
        value_q22 > INT64_C(140737488355327)) return -3;
    int exponent = (int)((bits >> 23) & 0xffu);
    uint64_t significand = UINT64_C(0x800000) | (bits & 0x7fffffu);
    uint64_t magnitude = gpu_signed_magnitude_i64(value_q22);
    int shift = 128 - exponent;
    uint64_t numerator;
    if (shift >= 0) {
        if (magnitude > (UINT64_MAX >> shift)) {
            *result = value_q22 < 0 ? INT8_MIN : INT8_MAX;
            return 0;
        }
        numerator = magnitude << shift;
    } else numerator = magnitude >> -shift;
    uint64_t rounded = gpu_round_even_u64(numerator, significand);
    if (value_q22 < 0) *result = rounded >= 128u ? INT8_MIN : (int8_t)-(int32_t)rounded;
    else *result = rounded >= 127u ? INT8_MAX : (int8_t)rounded;
    return 0;
}

// Optimized P3 primitives under test
static uint32_t p3_smag32(int32_t v) { return gpu_signed_magnitude_i32(v); }

static uint32_t p3_round_even_u32(uint32_t num, uint32_t den) {
    uint32_t q = num / den;
    uint32_t r = num % den;
    uint32_t half = den >> 1;
    if (r > half || (r == half && !(den & 1u) && (q & 1u))) ++q;
    return q;
}

typedef struct { uint32_t sig; int shift; int valid; int is_pow2; } p3_q22_t;

static p3_q22_t p3_q22_prep(float scale) {
    p3_q22_t p; p.sig = 0; p.shift = 0; p.valid = 0; p.is_pow2 = 0;
    uint32_t bits = gpu_float_bits(scale);
    if ((bits & 0x7f800000u) == 0x7f800000u || !(bits & 0x7fffffffu) ||
        scale < 0x1p-16f || scale > 0x1p16f) return p;
    p.sig = 0x800000u | (bits & 0x7fffffu);
    p.shift = 128 - (int)((bits >> 23) & 0xffu);
    p.is_pow2 = (p.sig == 0x800000u);
    p.valid = 1;
    return p;
}

static void p3_q22_apply(int32_t value_q22, p3_q22_t p, int8_t *result) {
    if (!p.valid) { *result = 0; return; }
    uint32_t mag = p3_smag32(value_q22);
    uint32_t num;
    if (p.shift >= 0) {
        if (p.shift >= 32 || mag > (UINT32_MAX >> (unsigned)p.shift)) {
            *result = value_q22 < 0 ? INT8_MIN : INT8_MAX;
            return;
        }
        num = mag << (unsigned)p.shift;
    } else {
        unsigned rsh = (unsigned)(-p.shift);
        num = (rsh >= 32u) ? 0u : (mag >> rsh);
    }
    uint32_t rounded;
    if (p.is_pow2) {
        uint32_t q = num >> 23;
        uint32_t r = num & 0x7fffffu;
        if (r > 0x400000u || (r == 0x400000u && (q & 1u))) ++q;
        rounded = q;
    } else {
        rounded = p3_round_even_u32(num, p.sig);
    }
    if (value_q22 < 0) *result = rounded >= 128u ? INT8_MIN : (int8_t)-(int32_t)rounded;
    else *result = rounded >= 127u ? INT8_MAX : (int8_t)rounded;
}

typedef struct { uint32_t sig; int shift; int valid; } p3_q5_t;

static p3_q5_t p3_q5_prep(float scale) {
    p3_q5_t p; p.sig = 0; p.shift = 0; p.valid = 0;
    uint32_t bits = gpu_float_bits(scale);
    if ((bits & 0x7f800000u) == 0x7f800000u || !(bits & 0x7fffffffu) ||
        scale < 0x1p-16f || scale > 0x1p16f) return p;
    p.sig = 0x800000u | (bits & 0x7fffffu);
    p.shift = (int)((bits >> 23) & 0xffu) - 139;
    p.valid = 1;
    return p;
}

static void p3_q5_apply(int32_t value, p3_q5_t p, int16_t *result) {
    if (!p.valid) { *result = 0; return; }
    uint32_t mag = p3_smag32(value);
    uint64_t product = (uint64_t)mag * (uint64_t)p.sig;
    uint64_t scaled;
    if (p.shift >= 0) {
        scaled = product << p.shift;
    } else {
        unsigned sh = (unsigned)(-p.shift);
        uint64_t mask = (UINT64_C(1) << sh) - 1;
        uint64_t q = product >> sh;
        uint64_t r = product & mask;
        uint64_t half = UINT64_C(1) << (sh - 1);
        if (r > half || (r == half && (q & 1u))) q = q + 1;
        scaled = q;
    }
    if (value < 0) *result = scaled >= 32768u ? INT16_MIN : (int16_t)-(int32_t)scaled;
    else *result = scaled >= 32767u ? INT16_MAX : (int16_t)scaled;
}

static int16_t p3_silu_q11(int16_t g) {
    int32_t v = g;
    if (v > 32767) v = 32767;
    if (v < -32768) v = -32768;
    uint32_t mag = p3_smag32(v);
    uint32_t q = mag >> 5;
    uint32_t r = mag & 31u;
    if (r > 16u || (r == 16u && (q & 1u))) ++q;
    int32_t idx = v < 0 ? -(int32_t)q : (int32_t)q;
    if (idx > 1024) idx = 1024;
    if (idx < -1024) idx = -1024;
    return course_silu_q11_q6_lut[idx + 1024];
}

int main() {
    uint64_t mismatches = 0;
    uint64_t silu_checks = 0, q22_checks = 0, q5_checks = 0;

    // 1. Exhaustive all 65,536 int16_t values for SiLU
    for (int32_t g = INT16_MIN; g <= INT16_MAX; ++g) {
        int16_t r_ref = ref_silu_q11(g);
        int16_t r_opt = p3_silu_q11((int16_t)g);
        ++silu_checks;
        if (r_ref != r_opt) {
            std::printf("SILU MISMATCH g=%d ref=%d opt=%d\n", g, r_ref, r_opt);
            ++mismatches;
        }
    }

    const float scales[] = {
        0x1p-16f, 0x1p-15f, 0x1p-10f, 0x1p-6f, 0x1.8p-6f, 0.1f, 0.33333334f,
        0.5f, 1.0f, 1.5f, 2.0f, 3.0f, 4.0f, 16.0f, 128.0f, 0x1p16f
    };

    const int32_t q22_vals[] = {
        0, 1, -1, 16, -16, 32, -32, 32767, -32768,
        (1 << 15), -(1 << 15), (1 << 16), -(1 << 16),
        (1 << 20), -(1 << 20), (1 << 25) - 1, (1 << 25), (1 << 25) + 1,
        -(1 << 25) + 1, -(1 << 25), -(1 << 25) - 1,
        32767 * 32767, -32768 * 32767, (1 << 30), -(1 << 30),
        INT32_MAX, INT32_MIN,
        // Exact tie-to-even candidates for scale=0x1p-6f (den=2^23, shift=7 -> step=2^16)
        (1 << 15), 3 * (1 << 15), -(1 << 15), -3 * (1 << 15),
        // Exact tie-to-even for scale=1.0f (den=2^23, shift=1 -> step=2^22)
        (1 << 21), 3 * (1 << 21), -(1 << 21), -3 * (1 << 21)
    };

    for (float sc : scales) {
        p3_q22_t qp = p3_q22_prep(sc);
        for (int32_t v : q22_vals) {
            int8_t r_ref = 0, r_opt = 0;
            int rc = ref_q22_requantize_int8((int64_t)v, sc, &r_ref);
            p3_q22_apply(v, qp, &r_opt);
            ++q22_checks;
            if (rc != 0 || r_ref != r_opt) {
                std::printf("Q22 EDGE MISMATCH v=%d sc=%g rc=%d ref=%d opt=%d\n",
                            v, sc, rc, (int)r_ref, (int)r_opt);
                ++mismatches;
            }
        }
    }

    // 100,000 seeded random Q22 pairs (deterministic xorshift32)
    uint32_t rng = 0x12345678u;
    auto next_u32 = [&]() -> uint32_t {
        rng ^= rng << 13;
        rng ^= rng >> 17;
        rng ^= rng << 5;
        return rng;
    };
    for (int i = 0; i < 100000; ++i) {
        int32_t g = (int32_t)(int16_t)(next_u32() & 0xffffu);
        int32_t u = (int32_t)(int16_t)(next_u32() & 0xffffu);
        int32_t v = g * u; // full [-2^30, 2^30] range of silu(g)*u
        float sc = scales[next_u32() % (sizeof(scales) / sizeof(scales[0]))];
        int8_t r_ref = 0, r_opt = 0;
        int rc = ref_q22_requantize_int8((int64_t)v, sc, &r_ref);
        p3_q22_apply(v, p3_q22_prep(sc), &r_opt);
        ++q22_checks;
        if (rc != 0 || r_ref != r_opt) {
            std::printf("Q22 RAND MISMATCH i=%d v=%d sc=%g rc=%d ref=%d opt=%d\n",
                        i, v, sc, rc, (int)r_ref, (int)r_opt);
            ++mismatches;
            if (mismatches > 20) break;
        }
    }

    // Q5.11 boundary and random dot products
    const int32_t q5_vals[] = {
        0, 1, -1, 16, -16, 1024, -1024,
        16 * 127 * 127, -16 * 128 * 127, 16 * 128 * 128, -16 * 128 * 128,
        INT32_MAX, INT32_MIN
    };
    for (float sc : scales) {
        p3_q5_t qp = p3_q5_prep(sc);
        for (int32_t v : q5_vals) {
            int16_t r_ref = 0, r_opt = 0;
            int rc = ref_int32_scale_to_q5_11(v, sc, &r_ref);
            p3_q5_apply(v, qp, &r_opt);
            ++q5_checks;
            if (rc != 0 || r_ref != r_opt) {
                std::printf("Q5 EDGE MISMATCH v=%d sc=%g rc=%d ref=%d opt=%d\n",
                            v, sc, rc, (int)r_ref, (int)r_opt);
                ++mismatches;
            }
        }
    }
    for (int i = 0; i < 50000; ++i) {
        int32_t v = (int32_t)(next_u32() % 524289u) - 262144; // [-16*128*128, +16*128*128]
        float sc = scales[next_u32() % (sizeof(scales) / sizeof(scales[0]))];
        int16_t r_ref = 0, r_opt = 0;
        int rc = ref_int32_scale_to_q5_11(v, sc, &r_ref);
        p3_q5_apply(v, p3_q5_prep(sc), &r_opt);
        ++q5_checks;
        if (rc != 0 || r_ref != r_opt) {
            std::printf("Q5 RAND MISMATCH i=%d v=%d sc=%g rc=%d ref=%d opt=%d\n",
                        i, v, sc, rc, (int)r_ref, (int)r_opt);
            ++mismatches;
            if (mismatches > 20) break;
        }
    }

    std::printf("P3_NUMERIC_EXACT_TEST: silu=%llu q22=%llu q5=%llu mismatches=%llu\n",
                (unsigned long long)silu_checks,
                (unsigned long long)q22_checks,
                (unsigned long long)q5_checks,
                (unsigned long long)mismatches);
    return mismatches == 0 ? 0 : 1;
}
