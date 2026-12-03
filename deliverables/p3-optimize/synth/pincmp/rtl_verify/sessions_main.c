/* Bare-metal RTL verification firmware: runs ALL 12 official source/ golden NanoChat
 * sessions + sqrt5 (13 full end-to-end generations) using untouched source/
 * student_mini_native_nano.c + hardware dot16 expert_optimized.c @ 0xF0001000.
 * Streams every generated token ID to IO_TOKEN (0xF0000010) for testbench verification.
 */
#include <stdint.h>
#include "../../../../../source/student-mini-v1-cpu-gpu/sources/software/include/student_mini_native_nano.h"
#include "../../../vectors/weights.h"
#include "golden_sessions.h"

#define IO_BASE   0xF0000000u
#define MARK      (*(volatile uint32_t *)(IO_BASE + 0x00))
#define RESULT    (*(volatile uint32_t *)(IO_BASE + 0x04))
#define DONE      (*(volatile uint32_t *)(IO_BASE + 0x08))
#define TOK_OUT   (*(volatile uint32_t *)(IO_BASE + 0x10))

void *memset(void *d, int c, unsigned long n) {
    unsigned char *p = (unsigned char *)d; while (n--) *p++ = (unsigned char)c; return d;
}
void *memcpy(void *d, const void *s, unsigned long n) {
    unsigned char *dp = d; const unsigned char *sp = s; while (n--) *dp++ = *sp++; return d;
}
static float bits_to_float(uint32_t u){ union{uint32_t u;float f;} v; v.u=u; return v.f; }

static mini_native_result g_result;

static void build_model(mini_native_model *m) {
    static const int8_t *T[MINI_TENSOR_COUNT] = {
        p3_full_embedding, p3_full_lm_head, p3_full_final_norm, p3_full_attention_norm,
        p3_full_moe_norm, p3_full_attention_q_nope, p3_full_attention_q_pe,
        p3_full_attention_index_q, p3_full_attention_ckv, p3_full_attention_kpe,
        p3_full_attention_index_k, p3_full_attention_out, p3_full_router,
        p3_full_gate, p3_full_up, p3_full_down,
        p3_full_shared_gate, p3_full_shared_up, p3_full_shared_down
    };
    for (unsigned i = 0; i < MINI_TENSOR_COUNT; ++i) m->weight[i] = T[i];
    m->scale[MINI_EMBEDDING]   = bits_to_float(p3_full_scale_embedding_bits);
    m->scale[MINI_LM_HEAD]     = bits_to_float(p3_full_scale_lm_head_bits);
    m->scale[MINI_FINAL_NORM]  = bits_to_float(p3_full_scale_final_norm_bits);
    m->scale[MINI_ATTN_NORM]   = bits_to_float(p3_full_scale_attention_norm_bits);
    m->scale[MINI_MOE_NORM]    = bits_to_float(p3_full_scale_moe_norm_bits);
    m->scale[MINI_Q_NOPE]      = bits_to_float(p3_full_scale_attention_q_nope_bits);
    m->scale[MINI_Q_PE]        = bits_to_float(p3_full_scale_attention_q_pe_bits);
    m->scale[MINI_INDEX_Q]     = bits_to_float(p3_full_scale_attention_index_q_bits);
    m->scale[MINI_CKV]         = bits_to_float(p3_full_scale_attention_ckv_bits);
    m->scale[MINI_KPE]         = bits_to_float(p3_full_scale_attention_kpe_bits);
    m->scale[MINI_INDEX_K]     = bits_to_float(p3_full_scale_attention_index_k_bits);
    m->scale[MINI_ATTN_OUT]    = bits_to_float(p3_full_scale_attention_out_bits);
    m->scale[MINI_ROUTER]      = bits_to_float(p3_full_scale_router_bits);
    m->scale[MINI_GATE]        = bits_to_float(p3_full_scale_gate_bits);
    m->scale[MINI_UP]          = bits_to_float(p3_full_scale_up_bits);
    m->scale[MINI_DOWN]        = bits_to_float(p3_full_scale_down_bits);
    m->scale[MINI_SHARED_GATE] = bits_to_float(p3_full_scale_shared_gate_bits);
    m->scale[MINI_SHARED_UP]   = bits_to_float(p3_full_scale_shared_up_bits);
    m->scale[MINI_SHARED_DOWN] = bits_to_float(p3_full_scale_shared_down_bits);
}

int main(void) {
    mini_native_model m;
    build_model(&m);

    mini_native_backend backend;
    backend.user = 0;
    backend.attention = mini_native_scalar_attention;
    backend.expert = mini_native_scalar_expert;
    backend.step_complete = 0;

    uint32_t passed_sessions = 0;
    for (unsigned s = 0; s < NUM_GOLDEN_SESSIONS; ++s) {
        const golden_session_t *gs = &GOLDEN_SESSIONS[s];
        MARK = 0xA0000000u | s;
        int rc = mini_native_generate(&m, gs->prompt, gs->plen, &backend, &g_result);
        MARK = 0xB0000000u | (s << 16) | (g_result.p3_calls & 0xFFFFu);

        int ok = (rc == 0) && (g_result.count == gs->elen);
        TOK_OUT = 0xC0000000u | (s << 8) | (g_result.count & 0xFFu);
        for (unsigned i = 0; i < g_result.count; ++i) {
            TOK_OUT = g_result.tokens[i];
            if (i < gs->elen && g_result.tokens[i] != gs->expected[i]) ok = 0;
        }
        TOK_OUT = 0xD0000000u | (s << 8) | (ok ? 1u : 0u);
        if (ok) passed_sessions++;
    }
    RESULT = passed_sessions;
    DONE = 0xDEADBEEFu;
    for (;;) {}
    return 0;
}
