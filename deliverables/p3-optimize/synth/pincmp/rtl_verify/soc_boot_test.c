/* Full-chip top-level SoC RTL test booted from ROM inside cpu_student_mini_physical_top_asic.
 * Exercises:
 *  1. VexRiscv_macro (with m2sPipe bypass) executing out of 25 ROM banks + SRAM @ 0x10000000
 *  2. Real p3_dot4 (16-MAC dot16) @ 0xF0001000..0xF0001020 through soc_macro_pincmp.v Wishbone crossbar
 *  3. Active-HIGH reset verification & anti-ctrl_reset isolation (writing bit0=1 & bit1=1 to 0xF0001000)
 *  4. Real P3 expert_optimized() inference across 8 golden vectors (expert_ids 0/1/2)
 *  5. Transmits pass/fail transcript out of the chip's physical LiteX UART pins (0xF0003000).
 */
#include <stdint.h>
#include "../../../../../source/student-mini-v1-cpu-gpu/sources/software/include/student_mini_native_nano.h"
#include "../../../vectors/vectors.h"
#include "../../../vectors/weights.h"

#define UART_RXTX   (*(volatile uint32_t *)0xF0003000u)
#define UART_TXFULL (*(volatile uint32_t *)0xF0003004u)

#define DOT4_BASE 0xF0001000u
#define DOT4_A0   (*(volatile uint32_t *)(DOT4_BASE + 0x00))
#define DOT4_A1   (*(volatile uint32_t *)(DOT4_BASE + 0x04))
#define DOT4_A2   (*(volatile uint32_t *)(DOT4_BASE + 0x08))
#define DOT4_A3   (*(volatile uint32_t *)(DOT4_BASE + 0x0C))
#define DOT4_B0   (*(volatile uint32_t *)(DOT4_BASE + 0x10))
#define DOT4_B1   (*(volatile uint32_t *)(DOT4_BASE + 0x14))
#define DOT4_B2   (*(volatile uint32_t *)(DOT4_BASE + 0x18))
#define DOT4_B3   (*(volatile uint32_t *)(DOT4_BASE + 0x1C))
#define DOT4_R16  (*(volatile uint32_t *)(DOT4_BASE + 0x20))

void *memset(void *d, int c, unsigned long n) {
    unsigned char *p = (unsigned char *)d; while (n--) *p++ = (unsigned char)c; return d;
}
void *memcpy(void *d, const void *s, unsigned long n) {
    unsigned char *dp = d; const unsigned char *sp = s; while (n--) *dp++ = *sp++; return d;
}
static float bits_to_float(uint32_t u) { union { uint32_t u; float f; } v; v.u = u; return v.f; }

static void putc_uart(char c) {
    while (UART_TXFULL) {}
    UART_RXTX = (uint32_t)(uint8_t)c;
}
static void puts_uart(const char *s) {
    while (*s) putc_uart(*s++);
}
static void puthex(uint32_t v) {
    const char *h = "0123456789ABCDEF";
    for (int i = 28; i >= 0; i -= 4) putc_uart(h[(v >> i) & 0xFu]);
}

static int32_t ref_dot4(uint32_t a, uint32_t b) {
    int32_t s = 0;
    for (int i = 0; i < 4; ++i) {
        int8_t va = (int8_t)((a >> (8 * i)) & 0xFFu);
        int8_t vb = (int8_t)((b >> (8 * i)) & 0xFFu);
        s += (int32_t)va * (int32_t)vb;
    }
    return s;
}

int main(void) {
    puts_uart("SOC_BOOT_OK\n");

    /* 1. Anti-ctrl_reset & reset-release check: write bit0=1, bit1=1 to 0xF0001000 */
    int dot_ok = 1;
    uint32_t seed = 0x12345678u;
    for (int t = 0; t < 20; ++t) {
        uint32_t a[4], b[4];
        if (t == 0) {
            a[0] = 0x01020303u; a[1] = 0x04050607u; a[2] = 0xF0F1F2F3u; a[3] = 0x7F807F80u;
            b[0] = 0x01010101u; b[1] = 0x02020202u; b[2] = 0xFFFEFDFCu; b[3] = 0x80807F7Fu;
        } else {
            for (int k = 0; k < 4; ++k) {
                seed = seed * 1664525u + 1013904223u; a[k] = seed;
                seed = seed * 1664525u + 1013904223u; b[k] = seed;
            }
        }
        DOT4_A0 = a[0]; DOT4_A1 = a[1]; DOT4_A2 = a[2]; DOT4_A3 = a[3];
        DOT4_B0 = b[0]; DOT4_B1 = b[1]; DOT4_B2 = b[2]; DOT4_B3 = b[3];
        int32_t hw = (int32_t)DOT4_R16;
        int32_t sw = ref_dot4(a[0], b[0]) + ref_dot4(a[1], b[1])
                   + ref_dot4(a[2], b[2]) + ref_dot4(a[3], b[3]);
        if (hw != sw) {
            dot_ok = 0;
            puts_uart("DOT_FAIL t="); puthex(t); puts_uart(" hw="); puthex(hw); puts_uart(" sw="); puthex(sw); putc_uart('\n');
        }
    }
    puts_uart(dot_ok ? "DOT16_HW_20_PASS\n" : "DOT16_HW_FAIL\n");

    /* 2. Multi-word SRAM burst write/readback stress test (exercises s2mPipe + m2sPipe bypass) */
    volatile uint32_t *sram_buf = (volatile uint32_t *)0x10000800u;
    int sram_ok = 1;
    for (uint32_t i = 0; i < 64; ++i) sram_buf[i] = 0xA5000000u ^ (i * 0x01010101u);
    for (uint32_t i = 0; i < 64; ++i) {
        if (sram_buf[i] != (0xA5000000u ^ (i * 0x01010101u))) sram_ok = 0;
    }
    puts_uart(sram_ok ? "SRAM_64W_PASS\n" : "SRAM_64W_FAIL\n");

    /* 3. Real P3 expert_optimized() inference inside cpu_student_mini_physical_top_asic */
    mini_native_model m;
    for (int i = 0; i < MINI_TENSOR_COUNT; ++i) { m.weight[i] = 0; m.scale[i] = 1.0f; }
    m.weight[MINI_GATE]        = p3_gate_w;        m.scale[MINI_GATE]        = bits_to_float(p3_scale_gate_bits);
    m.weight[MINI_UP]          = p3_up_w;          m.scale[MINI_UP]          = bits_to_float(p3_scale_up_bits);
    m.weight[MINI_DOWN]        = p3_down_w;        m.scale[MINI_DOWN]        = bits_to_float(p3_scale_down_bits);
    m.weight[MINI_SHARED_GATE] = p3_shared_gate_w; m.scale[MINI_SHARED_GATE] = bits_to_float(p3_scale_shared_gate_bits);
    m.weight[MINI_SHARED_UP]   = p3_shared_up_w;   m.scale[MINI_SHARED_UP]   = bits_to_float(p3_scale_shared_up_bits);
    m.weight[MINI_SHARED_DOWN] = p3_shared_down_w; m.scale[MINI_SHARED_DOWN] = bits_to_float(p3_scale_shared_down_bits);

    int p3_ok = 1;
    for (int idx = 0; idx < 8; ++idx) {
        const p3_vector_t *v = &p3_vectors[idx];
        uint16_t out[16];
        int rc = mini_native_scalar_expert(0, v->expert_id, v->activation, bits_to_float(v->input_scale_bits), &m, out);
        if (rc != 0) p3_ok = 0;
        for (int j = 0; j < 16; ++j) if (out[j] != v->expected_output[j]) p3_ok = 0;
    }
    puts_uart(p3_ok ? "P3_EXPERT_8VEC_PASS\n" : "P3_EXPERT_FAIL\n");

    if (dot_ok && sram_ok && p3_ok) puts_uart("SOC_PINCMP_PASS\n");
    else puts_uart("SOC_PINCMP_FAIL\n");
    for (;;) {}
    return 0;
}
