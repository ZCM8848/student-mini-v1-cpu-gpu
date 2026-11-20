/* Algorithm + circuit optimised P3 expert (bit-exact with baseline).
 *
 * Builds on firmware/expert_algo.c (hoisted scales, q5.11 shift-specialisation,
 * q22 param precompute) AND adds the circuit optimisation: the INT8 MAC inner
 * loops are moved to the CPU-attached p3_dot4 compute register (synth/p3_dot4.v),
 * which performs a 4-way signed INT8 dot product in one uncached IO round-trip.
 *
 * To pack 4 weights per dot4 call the gate/up/down weights are transposed once
 * (at lazy init) into [out][in] layout so each output's 16 weights are contiguous.
 * Integer MAC is associative, so regrouping sum_k x[k]*W[k,j] as
 * sum_w dot4(x[4w..4w+3], W_t[j][4w..4w+3]) is bit-identical to the scalar C.
 */
#include <stdint.h>
#include "operator_scalar.h"
#include "student_mini_native_nano.h"
#include "numeric_luts.h"
#include "../vectors/weights.h"

#define DOT4_BASE 0xF0001000u
#define DOT4_AW   (*(volatile uint32_t*)(DOT4_BASE + 0x00))  /* write: latch A */
#define DOT4_BW   (*(volatile uint32_t*)(DOT4_BASE + 0x04))  /* write: latch B */
#define DOT4_RD   (*(volatile uint32_t*)(DOT4_BASE + 0x00))  /* read: dot4(A,B) */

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
static uint64_t round_div_even_u64(uint64_t n, uint64_t d){
    uint64_t q=n/d, r=n%d, half=d>>1;
    if(r>half || (r==half && (d&1u)==0u && (q&1u))) ++q;
    return q;
}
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

/* ---- transposed weights: precomputed at pack time (vectors/weights.h) ---- */
/* p3_gate_w_t etc. are the out-major reorder of p3_gate_w (bit-identical). */

/* pack 4 int8 (little-endian) into a uint32 */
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

    const int8_t *gw = (expert==2?p3_shared_gate_w_t:p3_gate_w_t) + off;
    const int8_t *uw = (expert==2?p3_shared_up_w_t:p3_up_w_t) + off;
    const int8_t *dw = (expert==2?p3_shared_down_w_t:p3_down_w_t) + off;

    int32_t ga[16]={0}, ua[16]={0};
    /* gate + up: latch activation word once, stream 16 transposed weight words */
    for(unsigned w=0; w<16; w+=4){
        DOT4_AW = pack4(&x[w]);
        for(unsigned j=0;j<16;++j){
            DOT4_BW = pack4(&gw[j*16+w]);
            ga[j] += (int32_t)DOT4_RD;            /* ga[j] starts 0 first iter */
            DOT4_BW = pack4(&uw[j*16+w]);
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
        for(unsigned j=0;j<16;++j){
            DOT4_BW = pack4(&dw[j*16+w]);
            acc[j] += (int32_t)DOT4_RD;
        }
    }
    for(unsigned j=0;j<16;++j)
        out[j]=course_bf16_rne_bits((float)acc[j]*ds);
    return 0;
}
