// GPU sqrt5 end-to-end generation on Vortex RTLSIM.
// Entire mini_native_generate runs on Vortex GPU device (via chipStar).
// No CUDA rewrite — existing C compiled for RV32IMAF.
#include <cuda_runtime.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// Device-side memset/memcpy
static __device__ void *dev_memset(void *d, int c, unsigned long n) {
    unsigned char *p=(unsigned char*)d; while(n--) *p++=(unsigned char)c; return d;
}
static __device__ void *dev_memcpy(void *d, const void *s, unsigned long n) {
    unsigned char *dp=(unsigned char*)d; const unsigned char *sp=(const unsigned char*)s;
    while(n--) *dp++=*sp++; return d;
}

#define memset dev_memset
#define memcpy dev_memcpy

// Include generation pipeline + scalar backend as device code
extern "C" __device__ {
#include "/mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/sources/software/include/student_mini_native_nano.h"
#include "/mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/sources/software/student_mini_native_nano.c"
#include "/mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/sources/software/operator_scalar.c"
}

// Expert baseline (includes operator_scalar.h — provide path via -I)
extern "C" __device__ {
#include "/mnt/hotmodels/SOC/deliverables/p3-optimize/firmware/expert_baseline.c"
}

#undef memset
#undef memcpy

// Model weights
#include "/mnt/hotmodels/SOC/deliverables/p3-optimize/vectors/weights.h"

struct GpuResult {
    uint32_t result;
    uint32_t token_count;
    uint32_t tokens[16];
};

__global__ void gpu_sqrt5_kernel(GpuResult *out) {
    if (threadIdx.x) return;

    mini_native_model m;
    const int8_t *T[] = {
        p3_full_embedding, p3_full_lm_head,
        p3_full_final_norm, p3_full_attention_norm, p3_full_moe_norm,
        p3_full_attention_q_nope, p3_full_attention_q_pe,
        p3_full_attention_index_q, p3_full_attention_ckv,
        p3_full_attention_kpe, p3_full_attention_index_k,
        p3_full_attention_out, p3_full_router,
        p3_full_gate, p3_full_up, p3_full_down,
        p3_full_shared_gate, p3_full_shared_up, p3_full_shared_down,
    };
    for (unsigned i = 0; i < MINI_TENSOR_COUNT; ++i) m.weight[i] = T[i];

    union { uint32_t u; float f; } v;
    auto f2 = [](uint32_t u) -> float { union { uint32_t u; float f; } v; v.u = u; return v.f; };
    m.scale[MINI_EMBEDDING]   = f2(p3_full_scale_embedding_bits);
    m.scale[MINI_LM_HEAD]     = f2(p3_full_scale_lm_head_bits);
    m.scale[MINI_FINAL_NORM]  = f2(p3_full_scale_final_norm_bits);
    m.scale[MINI_ATTN_NORM]   = f2(p3_full_scale_attention_norm_bits);
    m.scale[MINI_MOE_NORM]    = f2(p3_full_scale_moe_norm_bits);
    m.scale[MINI_Q_NOPE]      = f2(p3_full_scale_attention_q_nope_bits);
    m.scale[MINI_Q_PE]        = f2(p3_full_scale_attention_q_pe_bits);
    m.scale[MINI_INDEX_Q]     = f2(p3_full_scale_attention_index_q_bits);
    m.scale[MINI_CKV]         = f2(p3_full_scale_attention_ckv_bits);
    m.scale[MINI_KPE]         = f2(p3_full_scale_attention_kpe_bits);
    m.scale[MINI_INDEX_K]     = f2(p3_full_scale_attention_index_k_bits);
    m.scale[MINI_ATTN_OUT]    = f2(p3_full_scale_attention_out_bits);
    m.scale[MINI_ROUTER]      = f2(p3_full_scale_router_bits);
    m.scale[MINI_GATE]        = f2(p3_full_scale_gate_bits);
    m.scale[MINI_UP]          = f2(p3_full_scale_up_bits);
    m.scale[MINI_DOWN]        = f2(p3_full_scale_down_bits);
    m.scale[MINI_SHARED_GATE] = f2(p3_full_scale_shared_gate_bits);
    m.scale[MINI_SHARED_UP]   = f2(p3_full_scale_shared_up_bits);
    m.scale[MINI_SHARED_DOWN] = f2(p3_full_scale_shared_down_bits);

    static const uint32_t prompt[] = {67, 69, 84, 97, 90, 56, 71, 51, 82};
    mini_native_result g_result;
    mini_native_backend backend = {mini_native_scalar_attention, mini_native_scalar_expert, 0, 0};

    int rc = mini_native_generate(&m, prompt, 9, &backend, &g_result);

    static const uint32_t expected[] = {67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4};
    int ok = (rc == 0);
    for (unsigned i = 0; i < g_result.count && i < 11; ++i)
        if (g_result.tokens[i] != expected[i]) ok = 0;
    if (g_result.count != 11) ok = 0;

    out->result = (ok ? 1u : 0u) | ((uint32_t)g_result.p3_calls << 8);
    out->token_count = g_result.count;
    for (unsigned i = 0; i < g_result.count && i < 16; ++i)
        out->tokens[i] = g_result.tokens[i];
}

int main() {
    GpuResult *dev_out;
    cudaMalloc(&dev_out, sizeof(GpuResult));
    gpu_sqrt5_kernel<<<1, 1>>>(dev_out);
    cudaDeviceSynchronize();
    GpuResult host_out;
    cudaMemcpy(&host_out, dev_out, sizeof(GpuResult), cudaMemcpyDeviceToHost);
    cudaFree(dev_out);
    printf("GPU_SQRT5 result=%u ok=%u p3_calls=%u token_count=%u\n",
           host_out.result, host_out.result & 1, (host_out.result >> 8) & 0xFFFFFF, host_out.token_count);
    printf("tokens:");
    for (unsigned i = 0; i < host_out.token_count && i < 16; ++i) printf(" %u", host_out.tokens[i]);
    printf("\n%s\n", (host_out.result & 1) ? "PASS" : "FAIL");
    return (host_out.result & 1) ? 0 : 1;
}
