/* Algorithm-optimised P3 expert (bit-exact with baseline).
 *
 * Optimisations (all preserve the exact binary32/Q-format ABI of
 * source/.../student_mini_native_nano.c::mini_native_scalar_expert):
 *
 *  A. Hoist scale validation: contract_scale() re-runs 3 float comparisons on
 *     the SAME per-expert scale 48 times in the baseline.  Validated once here.
 *  B. Hoist `input_scale * m->scale[gate/up/down]` (3 float muls, not 48).
 *  C. q5_11 specialisation: its "64-bit divide by 1<<(-shift)" is a power-of-2
 *     round-to-even -> replaced by a shift+mask (eliminates __udivdi3 entirely).
 *  D. q5_11/q22 conversion params (significand, shift) precomputed per expert.
 *  E. -funroll-loops on the inner k-loops (Makefile) for tighter register use.
 *
 * The q22 divide-by-significand (24-bit, NOT power-of-2) is unavoidable and
 * kept bit-exact via the same round_divide_even_u64.  No floating-point
 * reassociation; every binary32 boundary matches the scalar C reference.
 */
#include <stdint.h>
#include "operator_scalar.h"
#include "student_mini_native_nano.h"
#include "numeric_luts.h"   /* course_silu_q11, course_exp_q15_q6_lut */

/* ---- float bit helpers (copied verbatim from operator_scalar.c) ---- */
static uint32_t f32_bits(float v) { union { float f; uint32_t u; } b; b.f = v; return b.u; }
static int finite_f(float v) { return (f32_bits(v) & 0x7f800000u) != 0x7f800000u; }
static int contract_scale(float v) {
    return finite_f(v) && v > 0.0f && v >= 0x1p-16f && v <= 0x1p16f;
}

/* round-to-even divide by an arbitrary power of two (d = 1 << k, k >= 1).
 * Bit-exact with round_divide_even_u64(n, 1u<<k) for the same inputs. */
static inline uint64_t round_even_shr(uint64_t n, unsigned k) {
    uint64_t q = n >> k;
    uint64_t rem = n & ((UINT64_C(1) << k) - 1);
    uint64_t half = UINT64_C(1) << (k - 1);
    if (rem > half || (rem == half && (q & 1u))) ++q;
    return q;
}
/* round-to-even divide (general) — copied from operator_scalar.c for q22. */
static uint64_t round_div_even_u64(uint64_t n, uint64_t d) {
    uint64_t q = n / d, r = n % d, half = d >> 1;
    if (r > half || (r == half && (d & 1u) == 0u && (q & 1u))) ++q;
    return q;
}

/* Precomputed q5.11 conversion params for one (value-independent) scale. */
typedef struct { uint64_t sig; int shift; int valid; } q5_params;
static q5_params q5_prep(float scale) {
    q5_params p;
    p.valid = contract_scale(scale);
    uint32_t bits = f32_bits(scale);
    int exp = (int)((bits >> 23) & 0xffu);
    p.sig = UINT64_C(0x800000) | (uint64_t)(bits & 0x7fffffu);
    p.shift = exp - 139;
    return p;
}
/* q5.11 convert with precomputed params (no validation, no divide). */
static inline int16_t q5_apply(int32_t value, const q5_params *p) {
    uint64_t mag = value < 0 ? (uint64_t)(-(int64_t)value) : (uint64_t)value;
    uint64_t prod = mag * p->sig;
    uint64_t scaled = (p->shift >= 0) ? (prod << p->shift)
                                      : round_even_shr(prod, (unsigned)(-p->shift));
    if (value < 0) return scaled >= 32768u ? INT16_MIN : (int16_t)-(int32_t)scaled;
    return scaled >= 32767u ? INT16_MAX : (int16_t)scaled;
}

/* Precomputed q22 requantize params.  divide is by sig (24-bit, unavoidable). */
typedef struct { uint64_t sig; int shift; int valid; } q22_params;
static q22_params q22_prep(float scale) {
    q22_params p;
    p.valid = contract_scale(scale);
    uint32_t bits = f32_bits(scale);
    int exp = (int)((bits >> 23) & 0xffu);
    p.sig = UINT64_C(0x800000) | (uint64_t)(bits & 0x7fffffu);
    p.shift = 128 - exp;
    return p;
}
static inline int8_t q22_apply(int64_t value, const q22_params *p) {
    uint64_t mag = value < 0 ? (uint64_t)(-value) : (uint64_t)value;
    uint64_t num;
    if (p->shift >= 0) {
        if (mag > (UINT64_MAX >> p->shift))
            return value < 0 ? INT8_MIN : INT8_MAX;
        num = mag << p->shift;
    } else {
        num = mag >> (-p->shift);
    }
    uint64_t r = round_div_even_u64(num, p->sig);
    if (value < 0) return r >= 128u ? INT8_MIN : (int8_t)-(int32_t)r;
    return r >= 127u ? INT8_MAX : (int8_t)r;
}

int mini_native_scalar_expert(void *user, unsigned expert, const int8_t *x,
    float input_scale, const mini_native_model *m, uint16_t *out) {
    (void)user;
    if (expert > 2) return -1;
    unsigned gate = expert == 2 ? MINI_SHARED_GATE : MINI_GATE;
    unsigned up   = expert == 2 ? MINI_SHARED_UP   : MINI_UP;
    unsigned down = expert == 2 ? MINI_SHARED_DOWN : MINI_DOWN;
    unsigned offset = expert == 2 ? 0 : expert * 256;

    /* A+B+D: hoist per-expert scale mul, validate once, precompute params. */
    float gs = input_scale * m->scale[gate];
    float us = input_scale * m->scale[up];
    float ds = 0x1p-6f * m->scale[down];
    q5_params  g5 = q5_prep(gs), u5 = q5_prep(us);
    q22_params i22 = q22_prep(0x1p-6f);
    if (!g5.valid || !u5.valid || !i22.valid) return -2;

    const int8_t *gw = m->weight[gate] + offset;
    const int8_t *uw = m->weight[up]   + offset;
    const int8_t *dw = m->weight[down] + offset;

    int8_t intermediate[16];
    for (unsigned j = 0; j < 16; ++j) {
        int32_t ga = 0, ua = 0;
        for (unsigned k = 0; k < 16; ++k) {
            ga += (int32_t)x[k] * gw[k * 16 + j];
            ua += (int32_t)x[k] * uw[k * 16 + j];
        }
        int16_t g = q5_apply(ga, &g5);
        int16_t u = q5_apply(ua, &u5);
        /* silu_q11 + q22 requantize (unchanged numeric path) */
        intermediate[j] = q22_apply((int64_t)course_silu_q11(g) * u, &i22);
    }
    for (unsigned j = 0; j < 16; ++j) {
        int32_t acc = 0;
        for (unsigned k = 0; k < 16; ++k)
            acc += (int32_t)intermediate[k] * dw[k * 16 + j];
        out[j] = course_bf16_rne_bits((float)acc * ds);
    }
    return 0;
}
