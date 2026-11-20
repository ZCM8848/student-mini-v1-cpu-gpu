/* End-to-end bare-metal main: runs the full NanoChat generation for the
 * sqrt5 question on the VexRiscv RV32IM RTL, using the selected P3 expert
 * (baseline / algo / circuit, chosen at link time).  Writes a DONE marker with
 * the pass/fail flag so the testbench records total generation cycles.
 *
 * Only the P3 expert implementation differs between builds; every other stage
 * (embedding, rmsnorm, matmul, rope, attention, lm_head) is the shipped
 * mini_native_generate from source/.../student_mini_native_nano.c (untouched).
 */
#include <stdint.h>
#include "../../../source/student-mini-v1-cpu-gpu/sources/software/include/student_mini_native_nano.h"
#include "../vectors/weights.h"   /* p3_full_* tensors + scales */

#define IO_BASE   0xF0000000u
#define MARK      (*(volatile uint32_t *)(IO_BASE + 0x00))
#define RESULT    (*(volatile uint32_t *)(IO_BASE + 0x04))
#define DONE      (*(volatile uint32_t *)(IO_BASE + 0x08))

void *memset(void *d, int c, unsigned long n) {
    unsigned char *p = (unsigned char *)d; while (n--) *p++ = (unsigned char)c; return d;
}
void *memcpy(void *d, const void *s, unsigned long n) {
    unsigned char *dp = d; const unsigned char *sp = s; while (n--) *dp++ = *sp++; return d;
}

static float bits_to_float(uint32_t u){ union{uint32_t u;float f;} v; v.u=u; return v.f; }

/* result workspace is ~128 KiB -> place in .bss (main RAM), not on the stack */
static mini_native_result g_result;

/* sqrt5 prompt + expected tokens (from rtl/evidence/cpu-rtl.json) */
static const uint32_t prompt[9] = {1, 2, 5, 5, 5, 92, 16, 27, 3};
static const uint32_t expected[11] = {67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4};

static void build_model(mini_native_model *m) {
    static const struct { const char *name; const int8_t *w; } T[] = {
        {"embedding", p3_full_embedding}, {"lm_head", p3_full_lm_head},
        {"final_norm", p3_full_final_norm}, {"attention_norm", p3_full_attention_norm},
        {"moe_norm", p3_full_moe_norm},
        {"attention_q_nope", p3_full_attention_q_nope}, {"attention_q_pe", p3_full_attention_q_pe},
        {"attention_index_q", p3_full_attention_index_q}, {"attention_ckv", p3_full_attention_ckv},
        {"attention_kpe", p3_full_attention_kpe}, {"attention_index_k", p3_full_attention_index_k},
        {"attention_out", p3_full_attention_out}, {"router", p3_full_router},
        {"gate", p3_full_gate}, {"up", p3_full_up}, {"down", p3_full_down},
        {"shared_gate", p3_full_shared_gate}, {"shared_up", p3_full_shared_up},
        {"shared_down", p3_full_shared_down},
    };
    /* enum mini_tensor order must match T[] above */
    for (unsigned i = 0; i < MINI_TENSOR_COUNT; ++i) {
        m->weight[i] = (const int8_t *)T[i].w;
    }
    m->scale[MINI_EMBEDDING]      = bits_to_float(p3_full_scale_embedding_bits);
    m->scale[MINI_LM_HEAD]        = bits_to_float(p3_full_scale_lm_head_bits);
    m->scale[MINI_FINAL_NORM]     = bits_to_float(p3_full_scale_final_norm_bits);
    m->scale[MINI_ATTN_NORM]      = bits_to_float(p3_full_scale_attention_norm_bits);
    m->scale[MINI_MOE_NORM]       = bits_to_float(p3_full_scale_moe_norm_bits);
    m->scale[MINI_Q_NOPE]         = bits_to_float(p3_full_scale_attention_q_nope_bits);
    m->scale[MINI_Q_PE]           = bits_to_float(p3_full_scale_attention_q_pe_bits);
    m->scale[MINI_INDEX_Q]        = bits_to_float(p3_full_scale_attention_index_q_bits);
    m->scale[MINI_CKV]            = bits_to_float(p3_full_scale_attention_ckv_bits);
    m->scale[MINI_KPE]            = bits_to_float(p3_full_scale_attention_kpe_bits);
    m->scale[MINI_INDEX_K]        = bits_to_float(p3_full_scale_attention_index_k_bits);
    m->scale[MINI_ATTN_OUT]       = bits_to_float(p3_full_scale_attention_out_bits);
    m->scale[MINI_ROUTER]         = bits_to_float(p3_full_scale_router_bits);
    m->scale[MINI_GATE]           = bits_to_float(p3_full_scale_gate_bits);
    m->scale[MINI_UP]             = bits_to_float(p3_full_scale_up_bits);
    m->scale[MINI_DOWN]           = bits_to_float(p3_full_scale_down_bits);
    m->scale[MINI_SHARED_GATE]    = bits_to_float(p3_full_scale_shared_gate_bits);
    m->scale[MINI_SHARED_UP]      = bits_to_float(p3_full_scale_shared_up_bits);
    m->scale[MINI_SHARED_DOWN]    = bits_to_float(p3_full_scale_shared_down_bits);
}

int main(void) {
    mini_native_model m;
    build_model(&m);

    /* Pass a backend so generate calls OUR expert (selected at link time:
     * baseline/algo/circuit) via backend->expert, and the shipped scalar
     * attention via backend->attention.  The source's own expert symbol is
     * renamed out (objcopy) and unused. */
    mini_native_backend backend;
    backend.user = 0;
    backend.attention = mini_native_scalar_attention;
    backend.expert = mini_native_scalar_expert;
    backend.step_complete = 0;

    MARK = 0xA0000000u;                          /* generation start */
    int rc = mini_native_generate(&m, prompt, 9, &backend, &g_result);
    MARK = 0xB0000000u;                          /* generation end */

    int ok = (rc == 0);
    for (unsigned i = 0; i < g_result.count && i < 11; ++i)
        if (g_result.tokens[i] != expected[i]) ok = 0;
    if (g_result.count != 11) ok = 0;

    RESULT = (ok ? 1u : 0u) | ((uint32_t)g_result.p3_calls << 8);
    DONE = 0xDEADBEEFu;
    for (;;) { }
    return 0;
}
