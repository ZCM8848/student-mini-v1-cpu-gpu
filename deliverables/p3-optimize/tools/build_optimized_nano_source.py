#!/usr/bin/env python3
"""Build the optimized student_mini_native_nano.c for the real-SoC RTL run.

import os
Takes the shipped student_mini_native_nano.c (read-only, SHA-bound) and replaces
ONLY the mini_native_scalar_expert function body with the algorithm-optimised
version (hoist + q5.11 shift-specialisation + q22 param precompute), plus the
helper statics it needs.  Every other function (matmul, norm, rope, attention,
mini_native_generate) is byte-identical to the shipped source.  Writes the
spliced file to overlay/software/student_mini_native_nano.c.
"""
import re
import sys
from pathlib import Path

ROOT = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[3])).resolve()
ORIG = Path(os.environ.get("NANO_ORIG_C", str(ROOT / "source/student-mini-v1-cpu-gpu/sources/software/student_mini_native_nano.c")))
EXPERT_ALGO = ROOT / "deliverables/p3-optimize/firmware/expert_algo.c"
OUT = ROOT / "deliverables/p3-optimize/rtl/overlay/software/student_mini_native_nano.c"

# helpers + optimised expert extracted from expert_algo.c (self-contained,
# depend only on course_* primitives in operator_scalar.c + numeric_luts.h).
HELPERS = r'''
/* ---- P3 algorithm optimisation (injected; see firmware/expert_algo.c) ---- */
static uint32_t p3_f32_bits(float v){ union{float f;uint32_t u;}b; b.f=v; return b.u; }
static int p3_finite_f(float v){ return (p3_f32_bits(v)&0x7f800000u)!=0x7f800000u; }
static int p3_contract_scale(float v){ return p3_finite_f(v)&&v>0.0f&&v>=0x1p-16f&&v<=0x1p16f; }
static inline uint64_t p3_round_even_shr(uint64_t n,unsigned k){
    uint64_t q=n>>k,rem=n&((UINT64_C(1)<<k)-1),half=UINT64_C(1)<<(k-1);
    if(rem>half||(rem==half&&(q&1u)))++q; return q;
}
static uint64_t p3_round_div_even_u64(uint64_t n,uint64_t d){
    uint64_t q=n/d,r=n%d,half=d>>1;
    if(r>half||(r==half&&(d&1u)==0u&&(q&1u)))++q; return q;
}
typedef struct{uint64_t sig;int shift;int valid;} p3_q5p;
static p3_q5p p3_q5_prep(float s){
    p3_q5p p; p.valid=p3_contract_scale(s);
    uint32_t b=p3_f32_bits(s); int e=(int)((b>>23)&0xffu);
    p.sig=UINT64_C(0x800000)|(uint64_t)(b&0x7fffffu); p.shift=e-139; return p;
}
static inline int16_t p3_q5_apply(int32_t v,const p3_q5p*p){
    uint64_t mag=v<0?(uint64_t)(-(int64_t)v):(uint64_t)v;
    uint64_t prod=mag*p->sig;
    uint64_t sc=(p->shift>=0)?(prod<<p->shift):p3_round_even_shr(prod,(unsigned)(-p->shift));
    if(v<0) return sc>=32768u?INT16_MIN:(int16_t)-(int32_t)sc;
    return sc>=32767u?INT16_MAX:(int16_t)sc;
}
typedef struct{uint64_t sig;int shift;int valid;} p3_q22p;
static p3_q22p p3_q22_prep(float s){
    p3_q22p p; p.valid=p3_contract_scale(s);
    uint32_t b=p3_f32_bits(s); int e=(int)((b>>23)&0xffu);
    p.sig=UINT64_C(0x800000)|(uint64_t)(b&0x7fffffu); p.shift=128-e; return p;
}
static inline int8_t p3_q22_apply(int64_t v,const p3_q22p*p){
    uint64_t mag=v<0?(uint64_t)(-v):(uint64_t)v; uint64_t num;
    if(p->shift>=0){ if(mag>(UINT64_MAX>>p->shift)) return v<0?INT8_MIN:INT8_MAX; num=mag<<p->shift; }
    else num=mag>>(-p->shift);
    uint64_t r=p3_round_div_even_u64(num,p->sig);
    if(v<0) return r>=128u?INT8_MIN:(int8_t)-(int32_t)r;
    return r>=127u?INT8_MAX:(int8_t)r;
}
'''

OPT_EXPERT = r'''int mini_native_scalar_expert(void *user, unsigned expert, const int8_t *x,
    float input_scale, const mini_native_model *m, uint16_t *out) {
    (void)user;
    if(expert>2) return -1;
    unsigned gate=expert==2 ? MINI_SHARED_GATE : MINI_GATE;
    unsigned up=expert==2 ? MINI_SHARED_UP : MINI_UP;
    unsigned down=expert==2 ? MINI_SHARED_DOWN : MINI_DOWN;
    unsigned offset=expert==2 ? 0 : expert*256;
    float gs=input_scale*m->scale[gate];
    float us=input_scale*m->scale[up];
    float ds=0x1p-6f*m->scale[down];
    p3_q5p g5=p3_q5_prep(gs), u5=p3_q5_prep(us); p3_q22p i22=p3_q22_prep(0x1p-6f);
    if(!g5.valid||!u5.valid||!i22.valid) return -2;
    int8_t intermediate[16];
    for(unsigned j=0;j<16;++j) {
        int32_t ga=0, ua=0;
        for(unsigned k=0;k<16;++k) {
            ga+=(int32_t)x[k]*m->weight[gate][offset+k*16+j];
            ua+=(int32_t)x[k]*m->weight[up][offset+k*16+j];
        }
        int16_t g=p3_q5_apply(ga,&g5), u=p3_q5_apply(ua,&u5);
        intermediate[j]=p3_q22_apply((int64_t)course_silu_q11(g)*u,&i22);
    }
    for(unsigned j=0;j<16;++j) {
        int32_t acc=0;
        for(unsigned k=0;k<16;++k) acc+=(int32_t)intermediate[k]*m->weight[down][offset+k*16+j];
        out[j]=course_bf16_rne_bits((float)acc*ds);
    }
    return 0;
}'''


def main() -> int:
    src = ORIG.read_text(encoding="utf-8")
    # locate the original expert function (signature ... up to its closing brace
    # before the generate function).
    m = re.search(
        r"int mini_native_scalar_expert\(void \*user,.*?\n\}\n", src, re.DOTALL
    )
    if not m:
        print("ERROR: could not locate mini_native_scalar_expert in source", file=sys.stderr)
        return 1
    # inject helpers right before the expert function, and replace the expert.
    new = src[: m.start()] + HELPERS + OPT_EXPERT + "\n" + src[m.end():]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(new, encoding="utf-8")
    # sanity: the generate function and others are unchanged
    assert "mini_native_generate" in new
    assert "mini_native_scalar_attention" in new
    print(f"wrote {OUT} ({len(new.splitlines())} lines; orig {len(src.splitlines())} lines)")
    print(f"  expert fn: {len(OPT_EXPERT.splitlines())} lines (algo-optimised)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
