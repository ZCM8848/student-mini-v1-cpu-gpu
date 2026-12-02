// GPU sqrt5 end-to-end generation on Vortex RTLSIM.
// Architecture:
//   - Host: mini_native_generate + mini_native_scalar_attention + course_* 
//     compiled with gcc (nano_host.o + operator_host.o), C linkage.
//   - Device: gpu_expert_kernel with device-only course_gpu_* functions.
//   - The .cu provides: device kernel + host callback + main().
// Separation avoids chipStar's __host__ __device__ inlining bug where the
// device LUT path is used for host code.

#include <cuda_runtime.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// Host-side types and function declarations (C linkage from nano_host.o)
extern "C" {
#include "/mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/sources/software/include/student_mini_native_nano.h"
}

// Host-side LUT arrays (static const, for cudaMemcpy to device)
#include "/mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/sources/software/include/numeric_luts.h"

// ---------------------------------------------------------------------------
// Device LUT pointers (set inside kernel from kernel arguments)
// ---------------------------------------------------------------------------
__device__ static const uint16_t *gpu_exp_lut_device;
__device__ static const int16_t *gpu_silu_lut_device;

// ---------------------------------------------------------------------------
// Device-only utility functions (bit manipulation, no convert_*_sat)
// ---------------------------------------------------------------------------
__device__ static uint32_t gpu_float_bits(float value) {
    union { float f; uint32_t u; } bits = {value};
    return bits.u;
}

__device__ __attribute__((noinline, optnone)) static uint32_t
gpu_signed_magnitude_i32(int32_t value) {
    uint32_t raw = (uint32_t)value;
    uint32_t sign_mask = 0u - (raw >> 31);
    return (raw ^ sign_mask) - sign_mask;
}

__device__ __attribute__((noinline, optnone)) static uint64_t
gpu_signed_magnitude_i64(int64_t value) {
    uint64_t raw = (uint64_t)value;
    uint64_t sign_mask = UINT64_C(0) - (raw >> 63);
    return (raw ^ sign_mask) - sign_mask;
}

__device__ __attribute__((noinline, optnone)) static uint64_t gpu_round_even_u64(
    uint64_t numerator, uint64_t denominator
) {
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
    if (remainder > half || (remainder == half && !(denominator & 1u) &&
                             (quotient & 1u))) ++quotient;
    return quotient;
}

__device__ __attribute__((noinline, optnone)) static int32_t gpu_round_q11_to_q6(int32_t value) {
    uint32_t magnitude = gpu_signed_magnitude_i32(value);
    uint32_t quotient = magnitude >> 5;
    uint32_t remainder = magnitude & 31u;
    if (remainder > 16u || (remainder == 16u && (quotient & 1u))) ++quotient;
    return value < 0 ? -(int32_t)quotient : (int32_t)quotient;
}

// ---------------------------------------------------------------------------
// Device-only course_gpu_* functions (from student_mini.cu pattern)
// ---------------------------------------------------------------------------
__device__ uint16_t course_gpu_bf16_rne_bits(float value) {
    uint32_t bits = gpu_float_bits(value);
    uint32_t upper = bits >> 16;
    uint32_t lower = bits & 0xffffu;
    if (lower > 0x8000u || (lower == 0x8000u && (upper & 1u))) ++upper;
    return (uint16_t)upper;
}

__device__ uint16_t course_gpu_exp_neg_q15(int32_t delta_q5_11) {
    if (delta_q5_11 > 0) delta_q5_11 = 0;
    if (delta_q5_11 < -32768) delta_q5_11 = -32768;
    int32_t index = gpu_round_q11_to_q6(delta_q5_11) + 1024;
    return gpu_exp_lut_device[index];
}

__device__ int16_t course_gpu_silu_q11(int32_t value_q5_11) {
    if (value_q5_11 > 32767) value_q5_11 = 32767;
    if (value_q5_11 < -32768) value_q5_11 = -32768;
    int32_t index = gpu_round_q11_to_q6(value_q5_11);
    if (index > 1024) index = 1024;
    if (index < -1024) index = -1024;
    return gpu_silu_lut_device[index + 1024];
}

__device__ __attribute__((noinline, optnone)) int course_gpu_int32_scale_to_q5_11(
    int32_t value, float scale, int16_t *result
) {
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

__device__ __attribute__((noinline, optnone)) int course_gpu_q22_requantize_int8(
    int64_t value_q22, float scale, int8_t *result
) {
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

// ---------------------------------------------------------------------------
// Expert kernel args
// ---------------------------------------------------------------------------
struct ExpertArgs {
    int8_t x[16];
    float input_scale;
    int8_t gate_w[512];
    int8_t up_w[512];
    int8_t down_w[512];
    float scale_gate;
    float scale_up;
    float scale_down;
    unsigned expert;
    uint16_t output[16];
    int status;
};

// ---------------------------------------------------------------------------
// GPU expert kernel: same computation as mini_native_scalar_expert
// ---------------------------------------------------------------------------
__global__ void gpu_expert_kernel(
    const uint16_t *exp_lut, const int16_t *silu_lut, ExpertArgs *a
) {
    if (threadIdx.x) return;
    gpu_exp_lut_device = exp_lut;
    gpu_silu_lut_device = silu_lut;

    unsigned offset = a->expert == 2 ? 0 : a->expert * 256;
    const int8_t *gate = a->gate_w + offset;
    const int8_t *up = a->up_w + offset;
    const int8_t *down = a->down_w + offset;
    int8_t intermediate[16];
    a->status = 0;

    for (unsigned j = 0; j < 16; ++j) {
        int32_t ga = 0, ua = 0;
        int16_t g, u;
        for (unsigned k = 0; k < 16; ++k) {
            ga += (int32_t)a->x[k] * gate[k * 16 + j];
            ua += (int32_t)a->x[k] * up[k * 16 + j];
        }
        if (course_gpu_int32_scale_to_q5_11(ga, a->input_scale * a->scale_gate, &g) ||
            course_gpu_int32_scale_to_q5_11(ua, a->input_scale * a->scale_up, &u) ||
            course_gpu_q22_requantize_int8(
                (int64_t)course_gpu_silu_q11(g) * u, 0x1p-6f, &intermediate[j])) {
            a->status = -2;
            return;
        }
    }
    for (unsigned j = 0; j < 16; ++j) {
        int32_t acc = 0;
        for (unsigned k = 0; k < 16; ++k)
            acc += (int32_t)intermediate[k] * down[k * 16 + j];
        a->output[j] = course_gpu_bf16_rne_bits((float)acc * (0x1p-6f * a->scale_down));
    }
}

// ---------------------------------------------------------------------------
// Host-side GPU expert callback (C linkage to match mini_expert_fn typedef)
// ---------------------------------------------------------------------------
static ExpertArgs *d_args = nullptr;
static uint16_t *d_exp_lut = nullptr;
static int16_t *d_silu_lut = nullptr;

extern "C" int gpu_expert(void *user, unsigned expert, const int8_t *input,
                          float input_scale, const mini_native_model *m,
                          uint16_t *output) {
    if (expert > 2) return -1;
    ExpertArgs h;
    memset(&h, 0, sizeof(h));
    memcpy(h.x, input, 16);
    h.input_scale = input_scale;
    h.expert = expert;

    unsigned gi = expert == 2 ? MINI_SHARED_GATE : MINI_GATE;
    unsigned ui = expert == 2 ? MINI_SHARED_UP : MINI_UP;
    unsigned di = expert == 2 ? MINI_SHARED_DOWN : MINI_DOWN;
    unsigned copy_size = expert == 2 ? 256 : 512;
    memcpy(h.gate_w, m->weight[gi], copy_size);
    memcpy(h.up_w, m->weight[ui], copy_size);
    memcpy(h.down_w, m->weight[di], copy_size);
    h.scale_gate = m->scale[gi];
    h.scale_up = m->scale[ui];
    h.scale_down = m->scale[di];

    cudaMemcpy(d_args, &h, sizeof(ExpertArgs), cudaMemcpyHostToDevice);
    gpu_expert_kernel<<<1, 1>>>(d_exp_lut, d_silu_lut, d_args);
    cudaDeviceSynchronize();
    cudaMemcpy(&h, d_args, sizeof(ExpertArgs), cudaMemcpyDeviceToHost);

    if (h.status != 0) return h.status;
    memcpy(output, h.output, 16 * sizeof(uint16_t));
    return 0;
}

// ---------------------------------------------------------------------------
// Model weights
// ---------------------------------------------------------------------------
#include "/mnt/hotmodels/SOC/deliverables/p3-optimize/vectors/weights.h"

// ---------------------------------------------------------------------------
// main: build model, run generate with GPU expert, verify sqrt5 output
// ---------------------------------------------------------------------------
int main() {
    // Copy LUTs to device
    cudaMalloc((void **)&d_exp_lut, 1025 * sizeof(uint16_t));
    cudaMalloc((void **)&d_silu_lut, 2049 * sizeof(int16_t));
    cudaMemcpy(d_exp_lut, course_exp_q15_q6_lut,
               1025 * sizeof(uint16_t), cudaMemcpyHostToDevice);
    cudaMemcpy(d_silu_lut, course_silu_q11_q6_lut,
               2049 * sizeof(int16_t), cudaMemcpyHostToDevice);
    cudaMalloc((void **)&d_args, sizeof(ExpertArgs));

    // Build model
    mini_native_model m;
    const int8_t *T[] = {
        p3_full_embedding, p3_full_lm_head, p3_full_final_norm,
        p3_full_attention_norm, p3_full_moe_norm,
        p3_full_attention_q_nope, p3_full_attention_q_pe,
        p3_full_attention_index_q, p3_full_attention_ckv,
        p3_full_attention_kpe, p3_full_attention_index_k,
        p3_full_attention_out, p3_full_router,
        p3_full_gate, p3_full_up, p3_full_down,
        p3_full_shared_gate, p3_full_shared_up, p3_full_shared_down,
    };
    for (unsigned i = 0; i < MINI_TENSOR_COUNT; ++i) m.weight[i] = T[i];

    union { uint32_t u; float f; } v;
    #define F2(x, n) v.u = p3_full_scale_##n##_bits; m.scale[x] = v.f;
    F2(MINI_EMBEDDING, embedding)
    F2(MINI_LM_HEAD, lm_head)
    F2(MINI_FINAL_NORM, final_norm)
    F2(MINI_ATTN_NORM, attention_norm)
    F2(MINI_MOE_NORM, moe_norm)
    F2(MINI_Q_NOPE, attention_q_nope)
    F2(MINI_Q_PE, attention_q_pe)
    F2(MINI_INDEX_Q, attention_index_q)
    F2(MINI_CKV, attention_ckv)
    F2(MINI_KPE, attention_kpe)
    F2(MINI_INDEX_K, attention_index_k)
    F2(MINI_ATTN_OUT, attention_out)
    F2(MINI_ROUTER, router)
    F2(MINI_GATE, gate)
    F2(MINI_UP, up)
    F2(MINI_DOWN, down)
    F2(MINI_SHARED_GATE, shared_gate)
    F2(MINI_SHARED_UP, shared_up)
    F2(MINI_SHARED_DOWN, shared_down)
    #undef F2

    // sqrt5: prompt = "sqrt5" (9 tokens), generates 2 tokens {8, 4} (4=EOS)
    static const uint32_t prompt[] = {67, 69, 84, 97, 90, 56, 71, 51, 82};
    static const uint32_t expected_gen[] = {8, 4};

    // Heap-allocate result (workspace is ~11KB)
    mini_native_result *result = (mini_native_result *)calloc(1, sizeof(mini_native_result));
    mini_native_backend backend = {0, mini_native_scalar_attention, gpu_expert, 0};
    int rc = mini_native_generate(&m, prompt, 9, &backend, result);

    // generate stores only generated tokens (not prompt); count=2, tokens={8,4}
    int ok = (rc == 0);
    for (unsigned i = 0; i < result->count; ++i)
        if (result->tokens[i] != expected_gen[i]) ok = 0;
    if (result->count != 2) ok = 0;

    printf("GPU_SQRT5 result=%u ok=%u p3_calls=%u token_count=%u\n",
           (ok ? 1u : 0u) | ((uint32_t)result->p3_calls << 8),
           ok, result->p3_calls, result->count);
    printf("tokens:");
    for (unsigned i = 0; i < result->count; ++i) printf(" %u", result->tokens[i]);
    printf("\n%s\n", ok ? "PASS" : "FAIL");

    free(result);
    cudaFree((void *)d_args);
    cudaFree((void *)d_exp_lut);
    cudaFree((void *)d_silu_lut);
    return ok ? 0 : 1;
}
