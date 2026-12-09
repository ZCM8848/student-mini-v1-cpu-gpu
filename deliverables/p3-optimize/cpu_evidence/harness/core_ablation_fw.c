#include <stdint.h>
#include <stddef.h>

#ifdef NANO_MODE
#include "student_mini_native_nano.h"
#include "weights.h"
#include "golden_sessions.h"
#else
#include "student_mini_scalar.h"
#endif

__attribute__((used, optimize("no-tree-loop-distribute-patterns")))
void *memset(void *dst, int c, size_t n) {
    unsigned char *p = (unsigned char *)dst;
    while (n--) *p++ = (unsigned char)c;
    return dst;
}

__attribute__((used, optimize("no-tree-loop-distribute-patterns")))
void *memcpy(void *dst, const void *src, size_t n) {
    unsigned char *d = (unsigned char *)dst;
    const unsigned char *s = (const unsigned char *)src;
    while (n--) *d++ = *s++;
    return dst;
}

static inline uint64_t read_mcycle(void) {
    uint32_t hi, lo, again;
    do {
        __asm__ volatile("csrr %0, mcycleh" : "=r"(hi));
        __asm__ volatile("csrr %0, mcycle"  : "=r"(lo));
        __asm__ volatile("csrr %0, mcycleh" : "=r"(again));
    } while (hi != again);
    return ((uint64_t)hi << 32) | lo;
}

static inline uint64_t read_minstret(void) {
    uint32_t hi, lo, again;
    do {
        __asm__ volatile("csrr %0, minstreth" : "=r"(hi));
        __asm__ volatile("csrr %0, minstret"  : "=r"(lo));
        __asm__ volatile("csrr %0, minstreth" : "=r"(again));
    } while (hi != again);
    return ((uint64_t)hi << 32) | lo;
}

#define INPUT_BASE  0x00100000u
#define IO_START    ((volatile uint32_t *)0xF0000000u)
#define IO_RESULT   ((volatile uint32_t *)0xF0000004u)
#define IO_DONE     ((volatile uint32_t *)0xF0000008u)
#define IO_STREAM   ((volatile uint32_t *)0xF0000010u)
#define IO_END_CASE ((volatile uint32_t *)0xF0000014u)

#ifndef NANO_MODE
#ifdef USE_P3_OPT
extern void student_mini_execute_baseline(const uint8_t *p, student_mini_result *r);
extern void exec_p3_entry(const uint8_t *p, student_mini_result *r);
#endif
int main(void) {
    for (uint32_t i = 0; i < 1000u; ++i) {
        const uint8_t *rec = (const uint8_t *)(INPUT_BASE + i * STUDENT_MINI_RECORD_BYTES);
        student_mini_result r;
        *IO_START = i;
        uint64_t c0 = read_mcycle(), i0 = read_minstret();
#ifdef USE_P3_OPT
        if ((((uintptr_t)rec & 3u) == 0u) && ((const uint32_t *)rec)[1] == 3u && ((const uint32_t *)rec)[0] == 0x31494e4du)
            exec_p3_entry(rec, &r);
        else
            student_mini_execute_baseline(rec, &r);
#else
        student_mini_execute(rec, &r);
#endif
        uint64_t dc = read_mcycle() - c0, di = read_minstret() - i0;
        *IO_STREAM = i;
        *IO_STREAM = r.status;
        *IO_STREAM = (uint32_t)dc;
        *IO_STREAM = (uint32_t)di;
        *IO_STREAM = r.count;
        *IO_STREAM = r.selected_count;
        *IO_STREAM = (uint32_t)r.primitive;
        for (uint32_t j = 0; j < r.count; ++j)
            *IO_STREAM = (uint32_t)r.output[j];
        for (uint32_t j = 0; j < r.selected_count; ++j)
            *IO_STREAM = (uint32_t)r.selected[j];
        *IO_END_CASE = i;
    }
    *IO_DONE = 0xDEADBEEFu;
    return 0;
}
#else
static float bits_to_float(uint32_t u){ union{uint32_t u;float f;} v; v.u=u; return v.f; }
static mini_native_result g_result;

typedef struct {
    uint64_t start_cyc;
    uint64_t start_ins;
    uint64_t step_cyc[12];
    uint64_t op_cyc[3];
} nano_timer_t;

static void on_step(void *user, unsigned step, uint32_t token) {
    (void)token;
    nano_timer_t *t = (nano_timer_t *)user;
    if (step < 12) t->step_cyc[step] = read_mcycle() - t->start_cyc;
}
static int on_attn(void *user, unsigned prefill, unsigned rows, unsigned length,
    const int8_t *q, const int8_t *k, const int8_t *iq, const int8_t *ik,
    float ss, float is, float vs, uint16_t *out) {
    uint64_t b = read_mcycle();
    int rc = mini_native_scalar_attention(0, prefill, rows, length, q, k, iq, ik, ss, is, vs, out);
    ((nano_timer_t *)user)->op_cyc[prefill ? 0 : 1] += read_mcycle() - b;
    return rc;
}
static int on_expert(void *user, unsigned id, const int8_t *x, float s, const mini_native_model *m, uint16_t *out) {
    uint64_t b = read_mcycle();
    int rc = mini_native_scalar_expert(0, id, x, s, m, out);
    ((nano_timer_t *)user)->op_cyc[2] += read_mcycle() - b;
    return rc;
}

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
    uint32_t passed = 0;
#ifdef SINGLE_SESSION
    unsigned s_start = SINGLE_SESSION, s_end = SINGLE_SESSION + 1;
#else
    unsigned s_start = 0, s_end = NUM_GOLDEN_SESSIONS;
#endif
    for (unsigned s = s_start; s < s_end; ++s) {
        const golden_session_t *gs = &GOLDEN_SESSIONS[s];
        nano_timer_t t;
        for (int k = 0; k < 12; ++k) t.step_cyc[k] = 0;
        t.op_cyc[0] = t.op_cyc[1] = t.op_cyc[2] = 0;
        mini_native_backend backend = { &t, on_attn, on_expert, on_step };

        *IO_START = 0xA0000000u | s;
        t.start_ins = read_minstret();
        t.start_cyc = read_mcycle();
        int rc = mini_native_generate(&m, gs->prompt, gs->plen, &backend, &g_result);
        uint64_t tot_cyc = read_mcycle() - t.start_cyc;
        uint64_t tot_ins = read_minstret() - t.start_ins;

        int ok = (rc == 0) && (g_result.count == gs->elen);
        for (unsigned i = 0; i < g_result.count && i < gs->elen; ++i)
            if (g_result.tokens[i] != gs->expected[i]) ok = 0;

        *IO_STREAM = s;
        *IO_STREAM = (uint32_t)ok;
        *IO_STREAM = (uint32_t)tot_cyc;
        *IO_STREAM = (uint32_t)tot_ins;
        *IO_STREAM = gs->plen;
        *IO_STREAM = g_result.count;
        *IO_STREAM = g_result.p1_calls;
        *IO_STREAM = g_result.p2_calls;
        *IO_STREAM = g_result.p3_calls;
        *IO_STREAM = (uint32_t)t.op_cyc[0];
        *IO_STREAM = (uint32_t)t.op_cyc[1];
        *IO_STREAM = (uint32_t)t.op_cyc[2];
        for (unsigned i = 0; i < g_result.count; ++i)
            *IO_STREAM = g_result.tokens[i];
        for (unsigned i = 0; i < g_result.count; ++i)
            *IO_STREAM = (uint32_t)t.step_cyc[i];
        *IO_END_CASE = s;
        if (ok) passed++;
    }
    *IO_RESULT = passed;
    *IO_DONE = 0xDEADBEEFu;
    return 0;
}
#endif
