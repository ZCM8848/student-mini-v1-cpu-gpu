#include <stdint.h>
#include <stddef.h>

#ifdef NANO_MODE
#include "student_mini_native_nano.h"
#include "student_mini_native_image.h"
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

#define MAIN_RAM_BASE             0x40000000u
#define COURSE_UNCACHED_DRAM_BASE 0xE2000000u
#define ACCELERATOR_BASE          0xE0000000u
#define CTRL_HDR_UNCACHED         ((volatile uint32_t *)(COURSE_UNCACHED_DRAM_BASE + 0x3FF000u))
#define CTRL_MAGIC                0xCAFE0001u

#define CSR_TRAFFIC_RESET         (*(volatile uint32_t *)0xF0000800u)
#define CSR_TRAFFIC_CAPTURE       (*(volatile uint32_t *)0xF0000804u)
#define CSR_TRAFFIC_IBUS_HI       (*(volatile uint32_t *)0xF0000808u)
#define CSR_TRAFFIC_IBUS_LO       (*(volatile uint32_t *)0xF000080Cu)
#define CSR_TRAFFIC_DBUS_HI       (*(volatile uint32_t *)0xF0000810u)
#define CSR_TRAFFIC_DBUS_LO       (*(volatile uint32_t *)0xF0000814u)
#define CSR_TRAFFIC_DMA_HI        (*(volatile uint32_t *)0xF0000818u)
#define CSR_TRAFFIC_DMA_LO        (*(volatile uint32_t *)0xF000081Cu)

#define CSR_SDRAM_DFII_CONTROL    (*(volatile uint32_t *)0xF0002000u)
#define CSR_UART_RXTX             (*(volatile uint32_t *)0xF0003000u)
#define CSR_UART_TXFULL           (*(volatile uint32_t *)0xF0003004u)

static inline void uart_putc(char c) {
    while (CSR_UART_TXFULL) {}
    CSR_UART_RXTX = (uint32_t)(uint8_t)c;
}
static void uart_puts(const char *s) {
    while (*s) uart_putc(*s++);
}
static void uart_putu64(uint64_t v) {
    char buf[24];
    int n = 0;
    if (v == 0) { uart_putc('0'); return; }
    while (v) { buf[n++] = (char)('0' + (v % 10u)); v /= 10u; }
    while (n--) uart_putc(buf[n]);
}
static void uart_puti32(int32_t v) {
    if (v < 0) { uart_putc('-'); uart_putu64((uint64_t)(-(int64_t)v)); }
    else uart_putu64((uint64_t)(uint32_t)v);
}
static void uart_puthex16(uint16_t v) {
    static const char hx[] = "0123456789abcdef";
    uart_putc(hx[(v >> 12) & 0xFu]);
    uart_putc(hx[(v >> 8) & 0xFu]);
    uart_putc(hx[(v >> 4) & 0xFu]);
    uart_putc(hx[v & 0xFu]);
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
static inline uint64_t read_ibus_bytes(void) {
    return ((uint64_t)CSR_TRAFFIC_IBUS_HI << 32) | CSR_TRAFFIC_IBUS_LO;
}
static inline uint64_t read_dbus_bytes(void) {
    return ((uint64_t)CSR_TRAFFIC_DBUS_HI << 32) | CSR_TRAFFIC_DBUS_LO;
}
static inline uint64_t read_dma_bytes(void) {
    return ((uint64_t)CSR_TRAFFIC_DMA_HI << 32) | CSR_TRAFFIC_DMA_LO;
}

static void init_sdram(void) {
    CSR_SDRAM_DFII_CONTROL = 0x0Fu;
    for (volatile unsigned i = 0; i < 32u; ++i) {}
}

#ifndef NANO_MODE
#ifdef USE_P3_OPT
extern void student_mini_execute_baseline(const uint8_t *p, student_mini_result *r);
extern void exec_p3_entry(const uint8_t *p, student_mini_result *r);
#endif

static unsigned dma_command(unsigned opcode, unsigned inject_fault) {
    volatile uint32_t *d = (volatile uint32_t *)(COURSE_UNCACHED_DRAM_BASE + 0x200000u);
    for (unsigned i = 0; i < 16u; ++i) d[i] = 0u;
    d[0] = 1u | (opcode << 8);
    d[1] = 1u;
    d[2] = 1u;
    d[3] = 1u;
    volatile uint32_t *csr = (volatile uint32_t *)ACCELERATOR_BASE;
    csr[1] = opcode;
    csr[2] = inject_fault ? 0x30000000u : (MAIN_RAM_BASE + 0x200000u);
    csr[0] = 1u;
    for (unsigned wait = 0; wait < 1000000u; ++wait) {
        if (csr[0] & 2u) {
            unsigned status = csr[4];
            csr[3] = 1u;
            return status;
        }
    }
    return 255u;
}

static void run_one_op(uint32_t idx) {
    const uint8_t *p = (const uint8_t *)(MAIN_RAM_BASE + idx * STUDENT_MINI_RECORD_BYTES);
    student_mini_result r;
    CSR_TRAFFIC_RESET = 1u;
    CSR_TRAFFIC_RESET = 0u;
    uint64_t c0 = read_mcycle(), i0 = read_minstret();
#ifdef USE_P3_OPT
    if ((((uintptr_t)p & 3u) == 0u) && ((const uint32_t *)p)[1] == 3u && ((const uint32_t *)p)[0] == 0x31494e4du)
        exec_p3_entry(p, &r);
    else
        student_mini_execute_baseline(p, &r);
#else
    student_mini_execute(p, &r);
#endif
    if (r.status == 6u) r.status = dma_command(((const uint32_t *)p)[1], 1u);
    uint64_t dc = read_mcycle() - c0, di = read_minstret() - i0;
    CSR_TRAFFIC_CAPTURE = 1u;
    CSR_TRAFFIC_CAPTURE = 0u;
    uint64_t ibus = read_ibus_bytes(), dbus = read_dbus_bytes(), dma = read_dma_bytes();

    uart_puts("{\"ordinal\":"); uart_putu64(idx);
    uart_puts(",\"status\":"); uart_putu64(r.status);
    uart_puts(",\"cycles\":"); uart_putu64(dc);
    uart_puts(",\"instructions\":"); uart_putu64(di);
    uart_puts(",\"ibus_bytes\":"); uart_putu64(ibus);
    uart_puts(",\"dbus_bytes\":"); uart_putu64(dbus);
    uart_puts(",\"dma_bytes\":"); uart_putu64(dma);
    uart_puts(",\"primitive\":"); uart_puti32(r.primitive);
    uart_puts(",\"bits\":\"");
    for (unsigned j = 0; j < r.count; ++j) {
        if (j) uart_putc(',');
        uart_puthex16(r.output[j]);
    }
    uart_puts("\",\"selected\":[");
    for (unsigned j = 0; j < r.selected_count; ++j) {
        if (j) uart_putc(',');
        uart_putu64(r.selected[j]);
    }
    uart_puts("]}\n");
}

int main(void) {
    init_sdram();
    uint32_t start = 0u, end = 1000u, mode = 0u;
    if (CTRL_HDR_UNCACHED[3] == CTRL_MAGIC) {
        start = CTRL_HDR_UNCACHED[0];
        end   = CTRL_HDR_UNCACHED[1];
        mode  = CTRL_HDR_UNCACHED[2];
    }
    if (start == 0u) {
        CSR_TRAFFIC_RESET = 1u;
        CSR_TRAFFIC_RESET = 0u;
        unsigned probe = dma_command(1u, 0u);
        CSR_TRAFFIC_CAPTURE = 1u;
        CSR_TRAFFIC_CAPTURE = 0u;
        uart_puts("{\"probe_status\":"); uart_putu64(probe);
        uart_puts(",\"probe_dma_bytes\":"); uart_putu64(read_dma_bytes());
        uart_puts("}\n");
    }
    if (mode == 1u) {
        static const uint16_t win_ords[30] = {
            0,1,2,3,4,5,6,7,8,9,
            330,331,332,333,334,335,336,337,338,339,
            660,661,662,663,664,665,666,667,668,669
        };
        for (unsigned k = 0; k < 30u; ++k) run_one_op(win_ords[k]);
    } else {
        for (uint32_t i = start; i < end; ++i) run_one_op(i);
    }
    uart_puts("SOC_DONE\n");
    return 0;
}
#else
#define TENSOR_MAP(X) \
 X(EMBEDDING,EMBEDDING) X(LM_HEAD,LM_HEAD) X(FINAL_NORM,FINAL_NORM) \
 X(ATTN_NORM,ATTENTION_NORM) X(MOE_NORM,MOE_NORM) \
 X(Q_NOPE,ATTENTION_Q_NOPE) X(Q_PE,ATTENTION_Q_PE) X(INDEX_Q,ATTENTION_INDEX_Q) \
 X(CKV,ATTENTION_CKV) X(KPE,ATTENTION_KPE) X(INDEX_K,ATTENTION_INDEX_K) \
 X(ATTN_OUT,ATTENTION_OUT) X(ROUTER,ROUTER) X(GATE,GATE) X(UP,UP) X(DOWN,DOWN) \
 X(SHARED_GATE,SHARED_GATE) X(SHARED_UP,SHARED_UP) X(SHARED_DOWN,SHARED_DOWN)

typedef struct {
    uint64_t start_cyc;
    uint64_t step_cyc[12];
    uint64_t op_cyc[3];
} nano_timer_t;

static void on_step(void *user, unsigned step, uint32_t token) {
    (void)token;
    nano_timer_t *t = (nano_timer_t *)user;
    if (step < 12u) t->step_cyc[step] = read_mcycle() - t->start_cyc;
}
static int on_attn(void *user, unsigned prefill, unsigned rows, unsigned length,
    const int8_t *q, const int8_t *k, const int8_t *iq, const int8_t *ik,
    float ss, float is, float vs, uint16_t *out) {
    uint64_t b = read_mcycle();
    int code = mini_native_scalar_attention(0, prefill, rows, length, q, k, iq, ik, ss, is, vs, out);
    ((nano_timer_t *)user)->op_cyc[prefill ? 0u : 1u] += read_mcycle() - b;
    return code;
}
static int on_expert(void *user, unsigned id, const int8_t *x, float s, const mini_native_model *m, uint16_t *out) {
    uint64_t b = read_mcycle();
    int code = mini_native_scalar_expert(0, id, x, s, m, out);
    ((nano_timer_t *)user)->op_cyc[2] += read_mcycle() - b;
    return code;
}

static unsigned prompt_len(const uint32_t *prompt) {
    for (unsigned i = 0; i < 32u; ++i) {
        if (prompt[i] == 3u) return i + 1u;
    }
    return 0u;
}

int main(void) {
    init_sdram();
    uint8_t *image = (uint8_t *)MAIN_RAM_BASE;
    mini_native_model model;
    const float *scales = (const float *)(image + COURSE_NANO_SEGMENT_SCALES_FP32_OFFSET);
#define LOAD(ID, NAME) \
    model.weight[MINI_##ID] = (const int8_t *)(image + COURSE_NANO_SEGMENT_WEIGHT_##NAME##_OFFSET); \
    model.scale[MINI_##ID]  = scales[COURSE_NANO_SCALE_##NAME##_INDEX];
    TENSOR_MAP(LOAD)
#undef LOAD
    mini_native_result *res = (mini_native_result *)(image + COURSE_NANO_SEGMENT_OPERATOR_SCRATCH_OFFSET);
    const volatile uint32_t *ptbl = (const volatile uint32_t *)(COURSE_UNCACHED_DRAM_BASE + 0x200000u);
    uint32_t n_sess = ptbl[0];
    uint32_t start = 0u, end = n_sess;
    if (CTRL_HDR_UNCACHED[3] == CTRL_MAGIC) {
        start = CTRL_HDR_UNCACHED[0];
        end   = CTRL_HDR_UNCACHED[1];
    }
    for (uint32_t s = start; s < end && s < n_sess; ++s) {
        uint32_t prompt[32];
        for (unsigned j = 0; j < 32u; ++j) prompt[j] = ptbl[1u + s * 32u + j];
        unsigned plen = prompt_len(prompt);
        memset(image + 15552u, 0, 2048u);
        memset(res, 0, sizeof(*res));
        nano_timer_t t = {0};
        mini_native_backend be = { &t, on_attn, on_expert, on_step };
        CSR_TRAFFIC_RESET = 1u;
        CSR_TRAFFIC_RESET = 0u;
        uint64_t i0 = read_minstret();
        t.start_cyc = read_mcycle();
        int st = mini_native_generate(&model, prompt, plen, &be, res);
        uint64_t dc = read_mcycle() - t.start_cyc;
        uint64_t di = read_minstret() - i0;
        CSR_TRAFFIC_CAPTURE = 1u;
        CSR_TRAFFIC_CAPTURE = 0u;
        uint64_t ibus = read_ibus_bytes(), dbus = read_dbus_bytes(), dma = read_dma_bytes();

        uart_puts("{\"session\":"); uart_putu64(s);
        uart_puts(",\"ok\":"); uart_putu64(st == 0 ? 1u : 0u);
        uart_puts(",\"cycles\":"); uart_putu64(dc);
        uart_puts(",\"instructions\":"); uart_putu64(di);
        uart_puts(",\"ibus_bytes\":"); uart_putu64(ibus);
        uart_puts(",\"dbus_bytes\":"); uart_putu64(dbus);
        uart_puts(",\"dma_bytes\":"); uart_putu64(dma);
        uart_puts(",\"prompt_tokens\":"); uart_putu64(plen);
        uart_puts(",\"output_tokens\":"); uart_putu64(res->count);
        uart_puts(",\"op_cycles\":[");
        uart_putu64(t.op_cyc[0]); uart_putc(',');
        uart_putu64(t.op_cyc[1]); uart_putc(',');
        uart_putu64(t.op_cyc[2]);
        uart_puts("],\"tokens\":[");
        for (unsigned j = 0; j < res->count; ++j) {
            if (j) uart_putc(',');
            uart_putu64(res->tokens[j]);
        }
        uart_puts("],\"step_cycles\":[");
        for (unsigned j = 0; j < res->count; ++j) {
            if (j) uart_putc(',');
            uart_putu64(t.step_cyc[j]);
        }
        uart_puts("],\"hidden\":\"");
        if (res->count > 0u) {
            unsigned last = res->count - 1u;
            for (unsigned j = 0; j < 16u; ++j) {
                if (j) uart_putc(',');
                uart_puthex16(res->final_hidden[last][j]);
            }
        }
        uart_puts("\"}\n");
    }
    uart_puts("SOC_DONE\n");
    return 0;
}
#endif
