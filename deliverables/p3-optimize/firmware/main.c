/* Common bare-metal main for P3 cycle measurement on VexRiscv RV32IM.
 *
 * Loads the real P3 I/O vectors captured by tools/extract_vectors.py, builds the
 * mini_native_model from the delivered PTQ weights (read-only), and for every
 * vector calls `mini_native_scalar_expert` exactly once, bracketing each call
 * with memory-mapped markers so the Verilator testbench records per-call cycles.
 *
 * The expert implementation is selected at link time:
 *   baseline  -> source/student_mini_native_nano.c (shipped code, untouched)
 *   algo      -> firmware/expert_algo.c  (algorithm-optimised, same ABI)
 *   circuit   -> firmware/expert_circuit.c (uses the custom INT8 MAC instruction)
 */
#include <stdint.h>
#include "../../../source/student-mini-v1-cpu-gpu/sources/software/include/student_mini_native_nano.h"
#include "../vectors/vectors.h"
#include "../vectors/weights.h"

#define IO_BASE   0xF0000000u
#define MARK      (*(volatile uint32_t *)(IO_BASE + 0x00))
#define RESULT    (*(volatile uint32_t *)(IO_BASE + 0x04))
#define DONE      (*(volatile uint32_t *)(IO_BASE + 0x08))

/* Freestanding runtime: the shipped mini_native_generate calls memset; provide a
 * trivial implementation so -nostdlib links cleanly.  Expert itself does not
 * use it. */
void *memset(void *d, int c, unsigned long n) {
    unsigned char *p = (unsigned char *)d;
    while (n--) *p++ = (unsigned char)c;
    return d;
}
void *memcpy(void *d, const void *s, unsigned long n) {
    unsigned char *dp = d; const unsigned char *sp = s;
    while (n--) *dp++ = *sp++;
    return d;
}

static float bits_to_float(uint32_t u) {
    union { uint32_t u; float f; } v; v.u = u; return v.f;
}

static void build_model(mini_native_model *m) {
    for (int i = 0; i < MINI_TENSOR_COUNT; i++) { m->weight[i] = 0; m->scale[i] = 1.0f; }
    /* only the six tensors expert() reads are populated */
    m->weight[MINI_GATE]         = p3_gate_w;
    m->weight[MINI_UP]           = p3_up_w;
    m->weight[MINI_DOWN]         = p3_down_w;
    m->weight[MINI_SHARED_GATE]  = p3_shared_gate_w;
    m->weight[MINI_SHARED_UP]    = p3_shared_up_w;
    m->weight[MINI_SHARED_DOWN]  = p3_shared_down_w;
    m->scale[MINI_GATE]         = bits_to_float(p3_scale_gate_bits);
    m->scale[MINI_UP]           = bits_to_float(p3_scale_up_bits);
    m->scale[MINI_DOWN]         = bits_to_float(p3_scale_down_bits);
    m->scale[MINI_SHARED_GATE]  = bits_to_float(p3_scale_shared_gate_bits);
    m->scale[MINI_SHARED_UP]    = bits_to_float(p3_scale_shared_up_bits);
    m->scale[MINI_SHARED_DOWN]  = bits_to_float(p3_scale_shared_down_bits);
}

int main(void) {
    mini_native_model m;
    build_model(&m);
    uint32_t pass = 0;

    for (int i = 0; i < P3_VECTOR_COUNT; i++) {
        const p3_vector_t *v = &p3_vectors[i];
        float input_scale = bits_to_float(v->input_scale_bits);
        uint16_t out[16];

        MARK = 0xA0000000u | (uint32_t)i;                 /* start marker */
        int rc = mini_native_scalar_expert(0, v->expert_id, v->activation,
                                           input_scale, &m, out);
        int ok = (rc == 0);
        for (int j = 0; j < 16; j++)
            if (out[j] != v->expected_output[j]) ok = 0;
        MARK = 0xB0000000u | (uint32_t)(ok ? 1u : 0u);    /* end marker */

        if (ok) pass++;
    }

    RESULT = pass;
    DONE = 0xDEADBEEFu;
    for (;;) { }
    return 0;
}
