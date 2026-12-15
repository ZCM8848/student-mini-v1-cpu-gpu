"""Shared overflow-safe optimized P3 expert for NanoChat GPU kernels."""
from __future__ import annotations
import re

OPTIMIZED_EXPERT = r'''
__device__ __attribute__((always_inline)) static inline int32_t opt_dot16_col(
    const int8_t *x, const int8_t *w_col
) {
    return (int32_t)x[0]*w_col[0*16]  + (int32_t)x[1]*w_col[1*16]
         + (int32_t)x[2]*w_col[2*16]  + (int32_t)x[3]*w_col[3*16]
         + (int32_t)x[4]*w_col[4*16]  + (int32_t)x[5]*w_col[5*16]
         + (int32_t)x[6]*w_col[6*16]  + (int32_t)x[7]*w_col[7*16]
         + (int32_t)x[8]*w_col[8*16]  + (int32_t)x[9]*w_col[9*16]
         + (int32_t)x[10]*w_col[10*16] + (int32_t)x[11]*w_col[11*16]
         + (int32_t)x[12]*w_col[12*16] + (int32_t)x[13]*w_col[13*16]
         + (int32_t)x[14]*w_col[14*16] + (int32_t)x[15]*w_col[15*16];
}

__device__ int mini_native_scalar_expert(void *user, unsigned expert, const int8_t *x,
    float input_scale, const mini_native_model *m, uint16_t *out) {
    (void)user;
    if(expert>2) return -1;
    unsigned gate=expert==2 ? MINI_SHARED_GATE : MINI_GATE;
    unsigned up=expert==2 ? MINI_SHARED_UP : MINI_UP;
    unsigned down=expert==2 ? MINI_SHARED_DOWN : MINI_DOWN;
    unsigned offset=expert==2 ? 0 : expert*256;
    int8_t intermediate[16];

    float gs = input_scale * m->scale[gate];
    float us = input_scale * m->scale[up];
    uint32_t gbits = gpu_float_bits(gs), ubits = gpu_float_bits(us);
    if((gbits & 0x7f800000u) == 0x7f800000u || !(gbits & 0x7fffffffu) || gs < 0x1p-16f || gs > 0x1p16f) return -2;
    if((ubits & 0x7f800000u) == 0x7f800000u || !(ubits & 0x7fffffffu) || us < 0x1p-16f || us > 0x1p16f) return -2;
    uint32_t g_sig = 0x800000u | (gbits & 0x7fffffu);
    int g_shift = (int)((gbits >> 23) & 0xffu) - 139;
    uint32_t u_sig = 0x800000u | (ubits & 0x7fffffu);
    int u_shift = (int)((ubits >> 23) & 0xffu) - 139;

    const int8_t *gw = m->weight[gate] + offset;
    const int8_t *uw = m->weight[up] + offset;
    for(unsigned j=0;j<16;++j) {
        int32_t ga = opt_dot16_col(x, gw + j);
        int32_t ua = opt_dot16_col(x, uw + j);
        int16_t g, u;
        {
            uint32_t mag = gpu_signed_magnitude_i32(ga);
            uint64_t prod = (uint64_t)mag * (uint64_t)g_sig;
            uint64_t sc;
            if(g_shift>=0) sc = prod << g_shift;
            else { unsigned sh=(unsigned)(-g_shift); uint64_t q=prod>>sh; uint64_t r=prod&((UINT64_C(1)<<sh)-1); uint64_t h=UINT64_C(1)<<(sh-1); if(r>h||(r==h&&(q&1u)))q++; sc=q; }
            if(ga<0) g = sc>=32768u?INT16_MIN:(int16_t)-(int32_t)sc; else g = sc>=32767u?INT16_MAX:(int16_t)sc;
        }
        {
            uint32_t mag = gpu_signed_magnitude_i32(ua);
            uint64_t prod = (uint64_t)mag * (uint64_t)u_sig;
            uint64_t sc;
            if(u_shift>=0) sc = prod << u_shift;
            else { unsigned sh=(unsigned)(-u_shift); uint64_t q=prod>>sh; uint64_t r=prod&((UINT64_C(1)<<sh)-1); uint64_t h=UINT64_C(1)<<(sh-1); if(r>h||(r==h&&(q&1u)))q++; sc=q; }
            if(ua<0) u = sc>=32768u?INT16_MIN:(int16_t)-(int32_t)sc; else u = sc>=32767u?INT16_MAX:(int16_t)sc;
        }
        int16_t silu_g;
        {
            int32_t v = g; if(v>32767) v=32767; if(v<-32768) v=-32768;
            uint32_t mag = gpu_signed_magnitude_i32(v);
            uint32_t q = mag >> 5;
            uint32_t r = mag & 31u;
            if(r > 16u || (r == 16u && (q & 1u))) ++q;
            int32_t idx = v < 0 ? -(int32_t)q : (int32_t)q;
            if(idx>1024) idx=1024; if(idx<-1024) idx=-1024;
            silu_g = gpu_silu_lut_device[idx + 1024];
        }
        int32_t q22_val = (int32_t)silu_g * (int32_t)u;
        {
            uint32_t mag = gpu_signed_magnitude_i32(q22_val);
            if(mag > (UINT32_MAX >> 7)) {
                intermediate[j] = q22_val < 0 ? INT8_MIN : INT8_MAX;
            } else {
                uint32_t num = mag << 7;
                uint32_t q = num >> 23;
                uint32_t r = num & 0x7fffffu;
                if(r > 0x400000u || (r == 0x400000u && (q & 1u))) ++q;
                if(q22_val < 0) intermediate[j] = q>=128u?INT8_MIN:(int8_t)-(int32_t)q;
                else intermediate[j] = q>=127u?INT8_MAX:(int8_t)q;
            }
        }
    }
    float dscale = 0x1p-6f * m->scale[down];
    const int8_t *dw = m->weight[down] + offset;
    for(unsigned j=0;j<16;++j) {
        int32_t acc = opt_dot16_col(intermediate, dw + j);
        out[j]=course_bf16_rne_bits((float)acc*dscale);
    }
    return 0;
}
'''


def inject_optimized_expert(device_src: str) -> str:
    pattern = r"__device__ int mini_native_scalar_expert\(void \*user.*?\n\}\n"
    new_src, count = re.subn(pattern, OPTIMIZED_EXPERT.lstrip("\n"), device_src, count=1, flags=re.DOTALL)
    assert count == 1, "Failed to locate mini_native_scalar_expert seam"
    return new_src
