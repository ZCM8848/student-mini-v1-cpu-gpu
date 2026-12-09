/* Bit-exact P3-optimized student_mini_execute() (hardware 16-MAC dot16 @ 0xF0001000 + S1-S7).
 * Option A split: P1, P2, and non-P3 descriptors tail-call the untouched baseline
 * student_mini_execute_baseline() object compiled directly from source/student_mini_scalar.c,
 * while all P3-only code/rodata live in .p3_opt / .rodata.p3_opt after baseline .text/.rodata
 * so 4 KiB direct-mapped I-cache layout for P1/P2 is preserved byte-for-byte.
 */
#include "student_mini_scalar.h"
#include "operator_scalar.h"
#include "numeric_luts.h"
#include <string.h>
#include <stdint.h>

extern void student_mini_execute_baseline(const uint8_t *p, student_mini_result *r);

#define P3_SEC   __attribute__((section(".p3_opt")))
#define P3_NOINL __attribute__((noinline, section(".p3_opt")))
#define P3_RO    __attribute__((section(".rodata.p3_opt")))

#ifndef P3_SW_ONLY
#define DOT16_BASE ((volatile uint32_t *)0xF0001000u)
#define DOT16_A0   (DOT16_BASE[0])
#define DOT16_A1   (DOT16_BASE[1])
#define DOT16_A2   (DOT16_BASE[2])
#define DOT16_A3   (DOT16_BASE[3])
#define DOT16_B0   (DOT16_BASE[4])
#define DOT16_B1   (DOT16_BASE[5])
#define DOT16_B2   (DOT16_BASE[6])
#define DOT16_B3   (DOT16_BASE[7])
#define DOT16_RES  (*(volatile int32_t *)(0xF0001020u))
#endif

static inline uint32_t p3_word(const uint8_t *p, unsigned i) {
    p += 4 * i;
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}
static inline float p3_real(const uint8_t *p, unsigned i) {
    union { uint32_t u; float f; } v = { .u = p3_word(p, i) };
    return v.f;
}
static inline uint32_t f32_bits(float v) {
    union { float f; uint32_t u; } b = { .f = v };
    return b.u;
}
static inline int p3_valid_scale(float f) { return f >= 0x1p-16f && f <= 0x1p16f; }

static P3_SEC int64_t p3_rne(int64_t n, int64_t d) {
    uint64_t m = n < 0 ? (uint64_t)(-(n + 1)) + 1u : (uint64_t)n;
    uint64_t q = m / (uint64_t)d, r = m % (uint64_t)d;
    if (r * 2u > (uint64_t)d || (r * 2u == (uint64_t)d && (q & 1u))) ++q;
    return n < 0 ? -(int64_t)q : (int64_t)q;
}

static inline uint32_t pack4_i8(const int8_t *p) {
    if (((uintptr_t)p & 3u) == 0u) return *(const uint32_t *)p;
    return (uint32_t)(uint8_t)p[0]
         | ((uint32_t)(uint8_t)p[1] << 8)
         | ((uint32_t)(uint8_t)p[2] << 16)
         | ((uint32_t)(uint8_t)p[3] << 24);
}

#ifdef P3_SW_ONLY
static int8_t sw_a[16];
static inline void dot16_load_a(const int8_t *a) {
    for (unsigned i = 0; i < 16; ++i) sw_a[i] = a[i];
}
static inline int32_t dot16_run_b(const int8_t *b) {
    int32_t s = 0;
    for (unsigned i = 0; i < 16; ++i) s += (int32_t)sw_a[i] * b[i];
    return s;
}
#else
static inline void dot16_load_a(const int8_t *a) {
    if (((uintptr_t)a & 3u) == 0u) {
        const uint32_t *ap = (const uint32_t *)a;
        DOT16_A0 = ap[0]; DOT16_A1 = ap[1]; DOT16_A2 = ap[2]; DOT16_A3 = ap[3];
    } else {
        DOT16_A0 = pack4_i8(a + 0); DOT16_A1 = pack4_i8(a + 4);
        DOT16_A2 = pack4_i8(a + 8); DOT16_A3 = pack4_i8(a + 12);
    }
}
static inline int32_t dot16_run_b(const int8_t *b) {
    if (((uintptr_t)b & 3u) == 0u) {
        const uint32_t *bp = (const uint32_t *)b;
        DOT16_B0 = bp[0]; DOT16_B1 = bp[1]; DOT16_B2 = bp[2]; DOT16_B3 = bp[3];
    } else {
        DOT16_B0 = pack4_i8(b + 0); DOT16_B1 = pack4_i8(b + 4);
        DOT16_B2 = pack4_i8(b + 8); DOT16_B3 = pack4_i8(b + 12);
    }
    return DOT16_RES;
}
#endif

typedef struct { uint32_t sig; int exp; } fprod;
static inline fprod f32_mul_decompose(uint32_t b1, uint32_t b2) {
    int e1 = (int)((b1 >> 23) & 0xFFu), e2 = (int)((b2 >> 23) & 0xFFu);
    uint64_t s1 = 0x800000u | (uint64_t)(b1 & 0x7FFFFFu);
    uint64_t s2 = 0x800000u | (uint64_t)(b2 & 0x7FFFFFu);
    uint64_t P = s1 * s2;
    fprod r;
    if (P >> 47) {
        r.sig = (uint32_t)(P >> 24);
        uint64_t rem = P & 0xFFFFFFu;
        r.exp = e1 + e2 - 126;
        if (rem > 0x800000u || (rem == 0x800000u && (r.sig & 1u))) r.sig++;
    } else {
        r.sig = (uint32_t)(P >> 23);
        uint64_t rem = P & 0x7FFFFFu;
        r.exp = e1 + e2 - 127;
        if (rem > 0x400000u || (rem == 0x400000u && (r.sig & 1u))) r.sig++;
    }
    if (r.sig & 0x1000000u) { r.sig >>= 1; r.exp++; }
    return r;
}

typedef struct { uint32_t sig; int shift; int valid; float fscale; } q5p;
static inline P3_SEC q5p q5_prep_prod(uint32_t b1, uint32_t b2, float fscale) {
    fprod r = f32_mul_decompose(b1, b2);
    q5p p;
    p.sig = r.sig;
    p.shift = r.exp - 139;
    p.valid = (r.exp >= 111 && r.exp <= 143) && (p.shift > -64 && p.shift < 0);
    p.fscale = fscale;
    return p;
}
static inline uint64_t round_even_shr(uint64_t n, unsigned k) {
    uint64_t q = n >> k;
    uint64_t mask = (UINT64_C(1) << k) - 1u;
    uint64_t rem = n & mask;
    uint64_t half = UINT64_C(1) << (k - 1u);
    if (rem > half || (rem == half && (q & 1u))) ++q;
    return q;
}
static inline int16_t q5_apply(int32_t v, const q5p *p) {
    if (!p->valid) {
        int16_t res = 0;
        course_int32_scale_to_q5_11(v, p->fscale, &res);
        return res;
    }
    uint64_t mag = v < 0 ? (uint64_t)(-(int64_t)v) : (uint64_t)v;
    uint64_t prod = mag * (uint64_t)p->sig;
    uint64_t sc = round_even_shr(prod, (unsigned)(-p->shift));
    if (v < 0) return sc >= 32768u ? INT16_MIN : (int16_t)-(int32_t)sc;
    return sc >= 32767u ? INT16_MAX : (int16_t)sc;
}

static inline int16_t silu_q11_inline(int32_t val) {
    if (val > 32767) val = 32767;
    if (val < -32768) val = -32768;
    uint32_t mag = val < 0 ? (uint32_t)(-(int64_t)val) : (uint32_t)val;
    uint32_t q = mag >> 5, r = mag & 31u;
    if (r > 16u || (r == 16u && (q & 1u))) ++q;
    int32_t idx = val < 0 ? -(int32_t)q : (int32_t)q;
    if (idx > 1024) idx = 1024;
    if (idx < -1024) idx = -1024;
    return course_silu_q11_q6_lut[idx + 1024];
}

typedef struct { uint32_t sig; int shift; int is_pow2; float fscale; } q22p;
static inline P3_SEC q22p q22_prep(float fscale) {
    uint32_t bits = f32_bits(fscale);
    int exponent = (int)((bits >> 23) & 0xFFu);
    q22p p;
    p.sig = 0x800000u | (bits & 0x7FFFFFu);
    p.shift = 128 - exponent;
    p.is_pow2 = ((bits & 0x7FFFFFu) == 0u);
    p.fscale = fscale;
    return p;
}
static inline P3_SEC int8_t q22_apply(int64_t v, const q22p *p) {
    uint64_t mag = v < 0 ? (uint64_t)(-v) : (uint64_t)v;
    uint64_t q;
    if (p->is_pow2 && p->shift < 23 && (mag <= (UINT64_MAX >> (p->shift > 0 ? (unsigned)p->shift : 0u)))) {
        unsigned rsh = (unsigned)(23 - p->shift);
        q = (rsh < 64u) ? round_even_shr(mag, rsh) : 0u;
    } else {
        uint64_t num;
        if (p->shift >= 0) {
            if (mag > (UINT64_MAX >> (unsigned)p->shift)) return v < 0 ? INT8_MIN : INT8_MAX;
            num = mag << (unsigned)p->shift;
        } else {
            num = mag >> (unsigned)(-p->shift);
        }
        uint32_t sig = p->sig;
        if (num <= 0xFFFFFFFFu) {
            uint32_t n32 = (uint32_t)num;
            uint32_t q32 = n32 / sig, r32 = n32 - q32 * sig;
            uint32_t half = sig >> 1;
            if (r32 > half || (r32 == half && (sig & 1u) == 0u && (q32 & 1u))) ++q32;
            q = q32;
        } else if (num < ((uint64_t)sig << 8)) {
            uint32_t hi = (uint32_t)(num >> 8), lo = (uint32_t)(num & 0xFFu);
            uint32_t q1 = hi / sig, r1 = hi - q1 * sig;
            uint32_t comb = (r1 << 8) | lo;
            uint32_t q2 = comb / sig, r2 = comb - q2 * sig;
            uint32_t q32 = (q1 << 8) | q2;
            uint32_t half = sig >> 1;
            if (r2 > half || (r2 == half && (sig & 1u) == 0u && (q32 & 1u))) ++q32;
            q = q32;
        } else {
            int8_t res = 0;
            course_q22_requantize_int8(v, p->fscale, &res);
            return res;
        }
    }
    if (v < 0) return q >= 128u ? INT8_MIN : (int8_t)-(int32_t)q;
    return q >= 127u ? INT8_MAX : (int8_t)q;
}

static P3_RO const uint8_t msb8_lut[256] = {
    0,0,1,1,2,2,2,2,3,3,3,3,3,3,3,3,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,
    5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,
    6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,
    6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,
    7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,
    7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,
    7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,
    7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7
};

static inline P3_SEC uint16_t bf16_mul_int(int32_t acc, uint32_t ds_sig, int ds_exp) {
    if (acc == 0) return 0;
    uint32_t sign = (acc < 0) ? 0x8000u : 0u;
    uint32_t mag = (acc < 0) ? (uint32_t)(-(int32_t)acc) : (uint32_t)acc;
    uint64_t P = (uint64_t)mag * (uint64_t)ds_sig;
    int msb;
    uint32_t hi32 = (uint32_t)(P >> 32), lo32 = (uint32_t)P;
    if (hi32) msb = 32 + msb8_lut[hi32 >> 8 ? hi32 >> 8 : hi32] + (hi32 >> 8 ? 8 : 0);
    else msb = msb8_lut[lo32 >> 24 ? lo32 >> 24 : (lo32 >> 16 ? lo32 >> 16 : (lo32 >> 8 ? lo32 >> 8 : lo32))]
             + (lo32 >> 24 ? 24 : (lo32 >> 16 ? 16 : (lo32 >> 8 ? 8 : 0)));
    int be = msb + ds_exp - 23;
    uint32_t s8;
    if (msb >= 8) {
        unsigned sh = (unsigned)(msb - 7);
        s8 = (uint32_t)(P >> sh) & 0xFFu;
        uint64_t lost = P & ((UINT64_C(1) << sh) - 1u);
        uint64_t guard = UINT64_C(1) << (sh - 1u);
        if (lost > guard || (lost == guard && (s8 & 1u))) {
            s8++;
            if (s8 & 0x100u) { s8 >>= 1; be++; }
        }
    } else if (msb == 7) {
        s8 = (uint32_t)P & 0xFFu;
    } else {
        s8 = (uint32_t)(P << (7 - msb)) & 0xFFu;
    }
    if (be >= 255) return sign ? 0xFF80u : 0x7F80u;
    if (be <= 0) return (uint16_t)sign;
    return (uint16_t)(sign | ((uint32_t)be << 7) | (s8 & 0x7Fu));
}

static P3_NOINL void exec_p3_body(const uint8_t *p, unsigned rows, student_mini_result *r) {
    const int8_t *x = (const int8_t *)(p + 128);
    const int8_t *gate = x + 32 + 96 + 64 + 16 + 64;
    const int8_t *up = gate + 512;
    const int8_t *down = up + 512;
    uint32_t s16 = p3_word(p, 16), s17 = p3_word(p, 17), s18 = p3_word(p, 18);
    float f16 = p3_real(p, 16), f17 = p3_real(p, 17), f18 = p3_real(p, 18), f19 = p3_real(p, 19), f20 = p3_real(p, 20);
    q5p g5 = q5_prep_prod(s16, s17, f16 * f17);
    q5p u5 = q5_prep_prod(s16, s18, f16 * f18);
    q22p i22 = q22_prep(f19);
    float s_down_base = f19 * f20;
    for (unsigned row = 0; row < rows; ++row) {
        unsigned expert = p3_word(p, 14 + row);
        int8_t intermediate[16];
        const int8_t *gj = gate + expert * 256;
        const int8_t *uj = up + expert * 256;
        dot16_load_a(x + row * 16);
        for (unsigned j = 0; j < 16; ++j) {
            int32_t g_acc = dot16_run_b(gj);
            int32_t u_acc = dot16_run_b(uj);
            gj += 16; uj += 16;
            int16_t g = q5_apply(g_acc, &g5);
            int16_t u = q5_apply(u_acc, &u5);
            intermediate[j] = q22_apply((int64_t)silu_q11_inline(g) * u, &i22);
        }
        float route = p3_real(p, 23 + row);
        if (route == 0.0f) {
            for (unsigned j = 0; j < 16; ++j) r->output[r->count++] = 0;
        } else {
            float scale = s_down_base * route;
            uint32_t sb = f32_bits(scale);
            int sexp = (int)((sb >> 23) & 0xFFu);
            int use_int_bf16 = ((sb >> 31) == 0u) && (sexp > 0) && (sexp < 255);
            uint32_t ds_sig = 0x800000u | (sb & 0x7FFFFFu);
            int ds_exp = sexp;
            const int8_t *dj = down + expert * 256;
            dot16_load_a(intermediate);
            for (unsigned j = 0; j < 16; ++j) {
                int32_t acc = dot16_run_b(dj);
                dj += 16;
                r->output[r->count++] = use_int_bf16
                    ? bf16_mul_int(acc, ds_sig, ds_exp)
                    : course_bf16_rne_bits((float)acc * scale);
            }
        }
    }
    if (p3_word(p, 25) == 1) r->primitive = (int32_t)p3_rne((int32_t)p3_word(p, 26), p3_word(p, 27));
    if (p3_word(p, 25) == 2) { int32_t z = (int32_t)p3_word(p, 28); r->primitive = z < -128 ? -128 : z > 127 ? 127 : z; }
}

P3_NOINL void exec_p3_entry(const uint8_t *p, student_mini_result *r) {
    const uint32_t *w = (const uint32_t *)p;
    unsigned rows = w[4];
    r->count = 0u;
    r->selected_count = 0u;
    r->primitive = 0;
    if (!rows || rows > 2u || w[8] != 16u || w[9] != 16u ||
        w[14] >= 2u || (rows == 2u && w[15] >= 2u)) {
        r->status = 1u;
        return;
    }
    for (unsigned i = 16u; i <= 20u; ++i) {
        union { uint32_t u; float f; } v = { .u = w[i] };
        if (!p3_valid_scale(v.f)) {
            r->status = 4u;
            return;
        }
    }
    if (w[12] & 1u) {
        r->status = 6u;
        return;
    }
    r->status = 0u;
    exec_p3_body(p, rows, r);
}

void __attribute__((section(".p3_dispatch"))) student_mini_execute(const uint8_t *p, student_mini_result *r) {
    if ((((uintptr_t)p & 3u) == 0u) && ((const uint32_t *)p)[0] == 0x31494e4du && ((const uint32_t *)p)[1] == 3u) {
        exec_p3_entry(p, r);
        return;
    }
    student_mini_execute_baseline(p, r);
}
