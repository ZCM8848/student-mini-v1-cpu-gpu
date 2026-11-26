/* Micro-benchmark: measure raw VexRiscv uncached IO latency.
 * Runs 3 benchmarks via MARK register (testbench records cycle deltas):
 *   1: 100 back-to-back uncached stores to DOT4_B0
 *   2: 100 back-to-back uncached loads from DOT4_R16
 *   3: 50 store+load pairs (DOT4_B0 write + DOT4_R16 read)
 * Also measures rdcycle overhead and cached SRAM access for comparison.
 */
#include <stdint.h>

#define IO_BASE   0xF0000000u
#define MARK      (*(volatile uint32_t*)(IO_BASE + 0x00))
#define DONE      (*(volatile uint32_t*)(IO_BASE + 0x08))
#define DOT4_B0   (*(volatile uint32_t*)(0xF0001000u + 0x10))
#define DOT4_R16  (*(volatile uint32_t*)(0xF0001000u + 0x20))

static uint32_t scratch[256];  /* cached SRAM */

void main(void) {
    volatile uint32_t tmp = 0;
    uint32_t i;

    /* Benchmark 0: rdcycle overhead (100 reads) */
    MARK = 0xA0000000u;
    for (i = 0; i < 100; i++) {
        uint32_t c;
        __asm__ volatile ("rdcycle %0" : "=r"(c));
        tmp += c;
    }
    MARK = 0xB0000000u;

    /* Benchmark 1: 100 uncached stores to DOT4_B0 */
    MARK = 0xA0000001u;
    for (i = 0; i < 100; i++) {
        DOT4_B0 = i;
    }
    MARK = 0xB0000001u;

    /* Benchmark 2: 100 uncached loads from DOT4_R16 */
    MARK = 0xA0000002u;
    for (i = 0; i < 100; i++) {
        tmp = DOT4_R16;
    }
    MARK = 0xB0000002u;

    /* Benchmark 3: 50 store+load pairs */
    MARK = 0xA0000003u;
    for (i = 0; i < 50; i++) {
        DOT4_B0 = i;
        tmp = DOT4_R16;
    }
    MARK = 0xB0000003u;

    /* Benchmark 4: 100 cached SRAM stores */
    MARK = 0xA0000004u;
    for (i = 0; i < 100; i++) {
        scratch[i] = i;
    }
    MARK = 0xB0000004u;

    /* Benchmark 5: 100 cached SRAM loads */
    MARK = 0xA0000005u;
    for (i = 0; i < 100; i++) {
        tmp = scratch[i];
    }
    MARK = 0xB0000005u;

    /* Benchmark 6: 4 stores + 1 load (one dot16 sequence) × 50 */
    MARK = 0xA0000006u;
    for (i = 0; i < 50; i++) {
        *(volatile uint32_t*)(0xF0001010u) = i;
        *(volatile uint32_t*)(0xF0001014u) = i;
        *(volatile uint32_t*)(0xF0001018u) = i;
        *(volatile uint32_t*)(0xF000101Cu) = i;
        tmp = *(volatile uint32_t*)(0xF0001020u);
    }
    MARK = 0xB0000006u;

    (void)tmp;
    DONE = 0xDEADBEEFu;
    for (;;) {}
}
