/* Phase-1 optimised P3 expert (bit-exact with baseline).
 *
 * Builds on firmware/expert_circuit.c (hoisted scales, q5.11 shift-specialisation,
 * q22 param precompute, dot4 compute register) AND adds:
 *
 *  S2 — pre-packed weights: transposed (out-major) weight arrays are pre-packed
 *       as uint32_t (vectors/weights.h _p arrays), eliminating ~260 runtime
 *       pack4() calls in the hot loop.  Pure byte rearrangement, bit-identical.
 *
 *  S3 — bf16 inline fixed-point multiply: replaces __floatsisf + __mulsf3 +
 *       course_bf16_rne_bits (~93 cyc) with integer multiply + shift + round
 *       (~20 cyc).  Bit-exact by the double-rounding theorem: binary32 (24-bit)
 *       → bf16 (8-bit) double rounding = single rounding to 8 bits when
 *       intermediate precision ≥ 2×final+1 (24 ≥ 17).
 *
 * Note: S1 (q22 split-division) was found redundant — GCC at -O2 already
 * optimises the 64-bit/64-bit division to mulhu-based reciprocal multiply on
 * RV32, so both circuit and split-division produce identical code.
 *
 * All optimisations preserve the exact binary32/Q-format ABI of
 * source/.../student_mini_native_nano.c::mini_native_scalar_expert.
 */
#include <stdint.h>
#include "operator_scalar.h"
#include "student_mini_native_nano.h"
#include "numeric_luts.h"
#include "../vectors/weights.h"

#define DOT4_BASE 0xF0001000u
#define DOT4_AW   (*(volatile uint32_t*)(DOT4_BASE + 0x00))
#define DOT4_BW   (*(volatile uint32_t*)(DOT4_BASE + 0x04))
#define DOT4_RD   (*(volatile uint32_t*)(DOT4_BASE + 0x00))

/* ---- float bit + scale helpers (same as expert_algo.c) ---- */
static uint32_t f32_bits(float v){ union{float f;uint32_t u;}b; b.f=v; return b.u; }
static int finite_f(float v){ return (f32_bits(v)&0x7f800000u)!=0x7f800000u; }
static int contract_scale(float v){
    return finite_f(v) && v>0.0f && v>=0x1p-16f && v<=0x1p16f;
}
static inline uint64_t round_even_shr(uint64_t n, unsigned k){
    uint64_t q=n>>k, rem=n&((UINT64_C(1)<<k)-1), half=UINT64_C(1)<<(k-1);
    if(rem>half || (rem==half && (q&1u))) ++q;
    return q;
}
/* round-to-even divide (general) — for q22 (kept identical to source). */
static uint64_t round_div_even_u64(uint64_t n, uint64_t d){
    uint64_t q=n/d, r=n%d, half=d>>1;
    if(r>half || (r==half && (d&1u)==0u && (q&1u))) ++q;
    return q;
}

/* ---- q5.11 (unchanged — already shift-based, no divide) ---- */
typedef struct{ uint64_t sig; int shift; int valid; } q5p;
static q5p q5_prep(float s){
    q5p p; p.valid=contract_scale(s);
    uint32_t b=f32_bits(s); int e=(int)((b>>23)&0xffu);
    p.sig=UINT64_C(0x800000)|(uint64_t)(b&0x7fffffu); p.shift=e-139; return p;
}
static inline int16_t q5_apply(int32_t v, const q5p*p){
    uint64_t mag=v<0?(uint64_t)(-(int64_t)v):(uint64_t)v;
    uint64_t prod=mag*p->sig;
    uint64_t sc=(p->shift>=0)?(prod<<p->shift):round_even_shr(prod,(unsigned)(-p->shift));
    if(v<0) return sc>=32768u?INT16_MIN:(int16_t)-(int32_t)sc;
    return sc>=32767u?INT16_MAX:(int16_t)sc;
}

/* ---- q22 (unchanged from circuit — compiler already optimises to mulhu) ---- */
typedef struct{ uint64_t sig; int shift; int valid; } q22p;
static q22p q22_prep(float s){
    q22p p; p.valid=contract_scale(s);
    uint32_t b=f32_bits(s); int e=(int)((b>>23)&0xffu);
    p.sig=UINT64_C(0x800000)|(uint64_t)(b&0x7fffffu); p.shift=128-e; return p;
}
static inline int8_t q22_apply(int64_t v, const q22p*p){
    uint64_t mag=v<0?(uint64_t)(-v):(uint64_t)v; uint64_t num;
    if(p->shift>=0){ if(mag>(UINT64_MAX>>p->shift)) return v<0?INT8_MIN:INT8_MAX; num=mag<<p->shift; }
    else num=mag>>(-p->shift);
    uint64_t r=round_div_even_u64(num,p->sig);
    if(v<0) return r>=128u?INT8_MIN:(int8_t)-(int32_t)r;
    return r>=127u?INT8_MAX:(int8_t)r;
}

/* ---- S3: bf16 inline fixed-point multiply ----
 *
 * NOT inlined (static, not inline) to avoid 16× code duplication that would
 * overflow the 4 KiB I-cache.  Function call overhead (~10 cyc) is small vs
 * the saved __mulsf3+__floatsisf (~55 cyc).
 *
 * Computes bf16_rne((float)acc * ds) where:
 *   - acc is int32, |acc| < 2¹⁸ (exact conversion to binary32)
 *   - ds decomposed: ds_sig (24-bit), ds_exp (biased exponent)
 *
 * Exact product P = |acc| × ds_sig (< 2⁴², fits uint64).
 * Double rounding (42→24→8) = single rounding to 8 bits (24 ≥ 2×8+1=17).
 */
static inline uint16_t bf16_mul_int(int32_t acc, uint32_t ds_sig, int ds_exp){
    if(acc == 0) return 0;
    uint32_t sign = (acc < 0) ? 0x8000u : 0u;
    uint32_t mag = (acc < 0) ? (uint32_t)(-(int32_t)acc) : (uint32_t)acc;
    uint64_t P = (uint64_t)mag * (uint64_t)ds_sig;

    /* Manual MSB (avoids __clzsi2 function call which adds ~15 cyc/call).
     * P < 2⁴² so hi32 < 2¹⁰. */
    int msb;
    uint32_t hi32 = (uint32_t)(P >> 32);
    if(hi32){
        /* hi32 < 2¹⁰: only need a few comparisons */
        msb = 32;
        if(hi32 >= 0x100u){ msb += 8; hi32 >>= 8; }
        if(hi32 >= 0x10u){ msb += 4; hi32 >>= 4; }
        if(hi32 >= 0x4u){ msb += 2; hi32 >>= 2; }
        if(hi32 >= 0x2u) msb += 1;
    } else {
        uint32_t lo32 = (uint32_t)P;
        msb = 0;
        if(lo32 >= 0x10000u){ msb += 16; lo32 >>= 16; }
        if(lo32 >= 0x100u){ msb += 8; lo32 >>= 8; }
        if(lo32 >= 0x10u){ msb += 4; lo32 >>= 4; }
        if(lo32 >= 0x4u){ msb += 2; lo32 >>= 2; }
        if(lo32 >= 0x2u) msb += 1;
    }

    int biased_exp = msb + ds_exp - 23;
    uint32_t sig8;
    if(msb >= 8){
        unsigned shift = (unsigned)(msb - 7);
        sig8 = (uint32_t)(P >> shift) & 0xFFu;
        uint64_t lost = P & ((UINT64_C(1) << shift) - 1);
        uint64_t guard = UINT64_C(1) << (shift - 1);
        if(lost > guard || (lost == guard && (sig8 & 1u))){
            sig8++;
            if(sig8 & 0x100u){ sig8 >>= 1; biased_exp++; }
        }
    } else if(msb == 7){
        sig8 = (uint32_t)P & 0xFFu;
    } else {
        sig8 = (uint32_t)(P << (7 - msb)) & 0xFFu;
    }
    if(biased_exp >= 255) return sign ? 0xFF80u : 0x7F80u;
    if(biased_exp <= 0) return sign;
    return (uint16_t)(sign | ((uint32_t)biased_exp << 7) | (sig8 & 0x7Fu));
}

/* pack4 for runtime data (activation x, intermediate) — cannot pre-pack */
static inline uint32_t pack4(const int8_t *p){
    return (uint32_t)(uint8_t)p[0] | ((uint32_t)(uint8_t)p[1]<<8)
         | ((uint32_t)(uint8_t)p[2]<<16) | ((uint32_t)(uint8_t)p[3]<<24);
}

int mini_native_scalar_expert(void *user, unsigned expert, const int8_t *x,
    float input_scale, const mini_native_model *m, uint16_t *out){
    (void)user;
    if(expert>2) return -1;
    unsigned gate=expert==2?MINI_SHARED_GATE:MINI_GATE;
    unsigned up  =expert==2?MINI_SHARED_UP:MINI_UP;
    unsigned down=expert==2?MINI_SHARED_DOWN:MINI_DOWN;
    unsigned off=expert==2?0:expert*256;

    float gs=input_scale*m->scale[gate];
    float us=input_scale*m->scale[up];
    float ds=0x1p-6f*m->scale[down];
    q5p g5=q5_prep(gs), u5=q5_prep(us); q22p i22=q22_prep(0x1p-6f);
    if(!g5.valid||!u5.valid||!i22.valid) return -2;

    /* S3: precompute ds decomposition for bf16 fixed-point multiply */
    uint32_t ds_bits = f32_bits(ds);
    uint32_t ds_sig = 0x800000u | (ds_bits & 0x7FFFFFu);
    int ds_exp = (int)((ds_bits >> 23) & 0xFFu);

    /* S2: use pre-packed uint32_t weight arrays (eliminates pack4 in hot loop).
     * off_packed = expert × 64 (256 bytes / 4 bytes per word). */
    const uint32_t *gw_p = (expert==2 ? p3_shared_gate_w_t_p : p3_gate_w_t_p)
                           + (expert==2 ? 0 : expert*64);
    const uint32_t *uw_p = (expert==2 ? p3_shared_up_w_t_p : p3_up_w_t_p)
                           + (expert==2 ? 0 : expert*64);
    const uint32_t *dw_p = (expert==2 ? p3_shared_down_w_t_p : p3_down_w_t_p)
                           + (expert==2 ? 0 : expert*64);

    int32_t ga[16]={0}, ua[16]={0};
    for(unsigned w=0; w<16; w+=4){
        DOT4_AW = pack4(&x[w]);
        unsigned wi = w >> 2;
        for(unsigned j=0;j<16;++j){
            DOT4_BW = gw_p[j*4 + wi];
            ga[j] += (int32_t)DOT4_RD;
            DOT4_BW = uw_p[j*4 + wi];
            ua[j] += (int32_t)DOT4_RD;
        }
    }
    int8_t intermediate[16];
    for(unsigned j=0;j<16;++j){
        int16_t g=q5_apply(ga[j],&g5), u=q5_apply(ua[j],&u5);
        intermediate[j]=q22_apply((int64_t)course_silu_q11(g)*u,&i22);
    }
    int32_t acc[16]={0};
    for(unsigned w=0; w<16; w+=4){
        DOT4_AW = pack4(&intermediate[w]);
        unsigned wi = w >> 2;
        for(unsigned j=0;j<16;++j){
            DOT4_BW = dw_p[j*4 + wi];
            acc[j] += (int32_t)DOT4_RD;
        }
    }
    for(unsigned j=0;j<16;++j)
        out[j]=bf16_mul_int(acc[j], ds_sig, ds_exp);
    return 0;
}
