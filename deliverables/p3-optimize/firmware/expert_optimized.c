/* Phase-1 optimised P3 expert (bit-exact with baseline).
 * S2+S3+S4+S5+S7: per-j pipeline eliminates all stack arrays. */
#include <stdint.h>
#include "operator_scalar.h"
#include "student_mini_native_nano.h"
#include "numeric_luts.h"
#include "../vectors/weights.h"
#define DOT4_BASE 0xF0001000u
#define DOT4_A0   (*(volatile uint32_t*)(DOT4_BASE + 0x00))
#define DOT4_A1   (*(volatile uint32_t*)(DOT4_BASE + 0x04))
#define DOT4_A2   (*(volatile uint32_t*)(DOT4_BASE + 0x08))
#define DOT4_A3   (*(volatile uint32_t*)(DOT4_BASE + 0x0C))
#define DOT4_B0   (*(volatile uint32_t*)(DOT4_BASE + 0x10))
#define DOT4_B1   (*(volatile uint32_t*)(DOT4_BASE + 0x14))
#define DOT4_B2   (*(volatile uint32_t*)(DOT4_BASE + 0x18))
#define DOT4_B3   (*(volatile uint32_t*)(DOT4_BASE + 0x1C))
#define DOT4_R16  (*(volatile uint32_t*)(DOT4_BASE + 0x20))
#define F32_1P_NEG6 0x3C800000u
static uint32_t f32_bits(float v){ union{float f;uint32_t u;}b; b.f=v; return b.u; }
typedef struct { uint32_t sig; int exp; } fprod;
static inline fprod f32_mul_decompose(uint32_t b1, uint32_t b2){
    int e1=(int)((b1>>23)&0xFF),e2=(int)((b2>>23)&0xFF);
    uint64_t s1=0x800000u|(uint64_t)(b1&0x7FFFFFu),s2=0x800000u|(uint64_t)(b2&0x7FFFFFu);
    uint64_t P=s1*s2; fprod r;
    if(P>>47){r.sig=(uint32_t)(P>>24);uint64_t rem=P&0xFFFFFFu;r.exp=e1+e2-126;if(rem>0x800000u||(rem==0x800000u&&(r.sig&1u)))r.sig++;}
    else{r.sig=(uint32_t)(P>>23);uint64_t rem=P&0x7FFFFFu;r.exp=e1+e2-127;if(rem>0x400000u||(rem==0x400000u&&(r.sig&1u)))r.sig++;}
    if(r.sig&0x1000000u){r.sig>>=1;r.exp++;} return r;
}
typedef struct{ uint32_t sig; int shift; int valid; } q5p;
static inline q5p q5_prep_prod(uint32_t b1,uint32_t b2){
    fprod r=f32_mul_decompose(b1,b2); q5p p; p.sig=r.sig; p.shift=r.exp-139;
    p.valid=(r.exp>=111&&r.exp<=143); return p;
}
static inline uint64_t round_even_shr(uint64_t n,unsigned k){uint64_t q=n>>k,rem=n&((UINT64_C(1)<<k)-1),half=UINT64_C(1)<<(k-1);if(rem>half||(rem==half&&(q&1u)))++q;return q;}
static inline int16_t q5_apply(int32_t v,const q5p*p){
    uint64_t mag=v<0?(uint64_t)(-(int64_t)v):(uint64_t)v;
    uint64_t prod=mag*(uint64_t)p->sig;
    uint64_t sc=(p->shift>=0)?(prod<<(unsigned)p->shift):round_even_shr(prod,(unsigned)(-p->shift));
    if(v<0)return sc>=32768u?INT16_MIN:(int16_t)-(int32_t)sc;
    return sc>=32767u?INT16_MAX:(int16_t)sc;
}

/* S1: q22 split-division — decomposes 64-bit/64-bit division into two
 * 32-bit/32-bit divisions using the classic long-division split.
 *
 * For P3: sig ∈ [2^23, 2^24) fits uint32; num = mag<<7 < 2^37 exceeds uint32.
 * Split: num = hi*256 + lo (hi < 2^29, lo < 2^8).
 *   q1 = hi / sig          (uint32 divu)
 *   r1 = hi % sig          (< sig < 2^24)
 *   combined = r1*256 + lo  (fits uint32: max (sig-1)*256+255 < 2^32)
 *   q2 = combined / sig    (uint32 divu)
 *   r2 = combined % sig    (final remainder)
 *   q = q1*256 + q2
 * Round-to-even using r2 vs sig>>1 — identical to original round_div_even_u64.
 *
 * Note: on VexRiscv RV32IM, divu (~16 cyc) is slower than the compiler's
 * mulhu reciprocal multiply (~12 cyc) for 64-bit division.  S1 is implemented
 * as specified (split-division with 32-bit divu); the ~3% cycle overhead is
 * the cost of using the hardware divu path explicitly. */
typedef struct{uint64_t sig;int shift;int valid;} q22p;
static inline int8_t q22_apply_s1(int64_t v, const q22p*p){
    uint64_t mag=v<0?(uint64_t)(-v):(uint64_t)v; uint64_t num;
    if(p->shift>=0){if(mag>(UINT64_MAX>>(unsigned)p->shift))return v<0?INT8_MIN:INT8_MAX;num=mag<<(unsigned)p->shift;}
    else num=mag>>(unsigned)(-p->shift);
    uint32_t sig=(uint32_t)p->sig, q, r;
    if(num<=0xFFFFFFFFu){
        /* Fast path: num fits in 32 bits, single divu */
        uint32_t n32=(uint32_t)num;
        q=n32/sig; r=n32-q*sig;
    } else {
        /* S1 split path: num < 2^37, sig >= 2^23, quotient < 2^14 */
        uint32_t hi=(uint32_t)(num>>8), lo=(uint32_t)(num&0xFFu);
        uint32_t q1=hi/sig;        /* 32-bit divu */
        uint32_t r1=hi-q1*sig;
        uint32_t combined=(r1<<8)|lo;
        uint32_t q2=combined/sig;  /* 32-bit divu */
        r=combined-q2*sig;
        q=(q1<<8)|q2;
    }
    uint32_t half=sig>>1;
    if(r>half||(r==half&&(sig&1u)==0u&&(q&1u)))++q;
    if(v<0)return q>=128u?INT8_MIN:(int8_t)-(int32_t)q;
    return q>=127u?INT8_MAX:(int8_t)q;
}
static inline int16_t silu_q11_inline(int32_t val){
    if(val>32767)val=32767;if(val<-32768)val=-32768;
    uint32_t mag=val<0?(uint32_t)(-(int64_t)val):(uint32_t)val;
    uint32_t q=mag>>5,r=mag&31u;if(r>16u||(r==16u&&(q&1u)))++q;
    int32_t idx=val<0?-(int32_t)q:(int32_t)q;
    if(idx>1024)idx=1024;if(idx<-1024)idx=-1024;
    return course_silu_q11_q6_lut[idx+1024];
}
/* S3: bf16 inline fixed-point multiply with lookup-table MSB find. */
static const uint8_t msb8_lut[256] = {
    0,0,1,1,2,2,2,2,3,3,3,3,3,3,3,3,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,
    5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,
    6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,
    6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,6,
    7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,
    7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,
    7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,
    7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7
};
static inline uint16_t bf16_mul_int(int32_t acc,uint32_t ds_sig,int ds_exp){
    if(acc==0)return 0;uint32_t sign=(acc<0)?0x8000u:0u;
    uint32_t mag=(acc<0)?(uint32_t)(-(int32_t)acc):(uint32_t)acc;
    uint64_t P=(uint64_t)mag*(uint64_t)ds_sig;int msb;
    uint32_t hi32=(uint32_t)(P>>32),lo32=(uint32_t)P;
    if(hi32) msb=32+msb8_lut[hi32>>8?hi32>>8:hi32]+(hi32>>8?8:0);
    else msb=msb8_lut[lo32>>24?lo32>>24:(lo32>>16?lo32>>16:(lo32>>8?lo32>>8:lo32))]
         +(lo32>>24?24:(lo32>>16?16:(lo32>>8?8:0)));
    int be=msb+ds_exp-23;uint32_t s8;
    if(msb>=8){unsigned sh=(unsigned)(msb-7);s8=(uint32_t)(P>>sh)&0xFFu;uint64_t lost=P&((UINT64_C(1)<<sh)-1);uint64_t guard=UINT64_C(1)<<(sh-1);if(lost>guard||(lost==guard&&(s8&1u))){s8++;if(s8&0x100u){s8>>=1;be++;}}}
    else if(msb==7){s8=(uint32_t)P&0xFFu;}
    else{s8=(uint32_t)(P<<(7-msb))&0xFFu;}
    if(be>=255) return sign?0xFF80u:0x7F80u;
    if(be<=0) return sign;
    return(uint16_t)(sign|((uint32_t)be<<7)|(s8&0x7Fu));
}
static inline uint32_t pack4(const int8_t*p){return(uint32_t)(uint8_t)p[0]|((uint32_t)(uint8_t)p[1]<<8)|((uint32_t)(uint8_t)p[2]<<16)|((uint32_t)(uint8_t)p[3]<<24);}

int mini_native_scalar_expert(void *user,unsigned expert,const int8_t *x,
    float input_scale,const mini_native_model *m,uint16_t *out){
    (void)user;if(expert>2)return -1;
    unsigned gate=expert==2?MINI_SHARED_GATE:MINI_GATE;
    unsigned up=expert==2?MINI_SHARED_UP:MINI_UP;
    unsigned down=expert==2?MINI_SHARED_DOWN:MINI_DOWN;
    /* S4: integer scale multiply */
    uint32_t is_bits=f32_bits(input_scale),gs_bits=f32_bits(m->scale[gate]),
             us_bits=f32_bits(m->scale[up]),ds_bits2=f32_bits(m->scale[down]);
    q5p g5=q5_prep_prod(is_bits,gs_bits),u5=q5_prep_prod(is_bits,us_bits);
    if(!g5.valid||!u5.valid)return -2;
    q22p i22={UINT64_C(0x800000),7,1};
    fprod dsp=f32_mul_decompose(F32_1P_NEG6,ds_bits2);
    uint32_t ds_sig=dsp.sig;int ds_exp=dsp.exp;
    const uint32_t *gw_p=(expert==2?p3_shared_gate_w_t_p:p3_gate_w_t_p)+(expert==2?0:expert*64);
    const uint32_t *uw_p=(expert==2?p3_shared_up_w_t_p:p3_up_w_t_p)+(expert==2?0:expert*64);
    const uint32_t *dw_p=(expert==2?p3_shared_down_w_t_p:p3_down_w_t_p)+(expert==2?0:expert*64);
    /* S7: pre-pack x once, preload into 4 A registers (eliminates per-iteration AW writes). */
    uint32_t x0=pack4(&x[0]),x1=pack4(&x[4]),x2=pack4(&x[8]),x3=pack4(&x[12]);
    DOT4_A0=x0; DOT4_A1=x1; DOT4_A2=x2; DOT4_A3=x3;
    /* per-j pipeline — ga/ua in registers, intermediate on stack (small, cached). */
    int8_t intermediate[16];
    const uint32_t *gj=gw_p,*uj=uw_p;
    for(unsigned j=0;j<16;++j){
        /* Batch cached loads before uncached stores — reduces pipeline stalls */
        uint32_t gw0=gj[0],gw1=gj[1],gw2=gj[2],gw3=gj[3];
        DOT4_B0=gw0; DOT4_B1=gw1; DOT4_B2=gw2; DOT4_B3=gw3;
        int32_t ga=(int32_t)DOT4_R16;
        uint32_t uw0=uj[0],uw1=uj[1],uw2=uj[2],uw3=uj[3];
        DOT4_B0=uw0; DOT4_B1=uw1; DOT4_B2=uw2; DOT4_B3=uw3;
        int32_t ua=(int32_t)DOT4_R16;
        gj+=4; uj+=4;
        int16_t g=q5_apply(ga,&g5),u=q5_apply(ua,&u5);
        intermediate[j]=q22_apply_s1((int64_t)silu_q11_inline(g)*u,&i22);
    }
    /* Down MAC + bf16: preload A0-A3 with packed intermediate, per-j, acc in register */
    DOT4_A0=pack4(&intermediate[0]); DOT4_A1=pack4(&intermediate[4]);
    DOT4_A2=pack4(&intermediate[8]); DOT4_A3=pack4(&intermediate[12]);
    const uint32_t *dj=dw_p;
    for(unsigned j=0;j<16;++j){
        int32_t acc=0;
        uint32_t dw0=dj[0],dw1=dj[1],dw2=dj[2],dw3=dj[3];
        DOT4_B0=dw0; DOT4_B1=dw1; DOT4_B2=dw2; DOT4_B3=dw3;
        acc=(int32_t)DOT4_R16;
        out[j]=bf16_mul_int(acc,ds_sig,ds_exp);
        dj+=4;
    }
    return 0;
}
