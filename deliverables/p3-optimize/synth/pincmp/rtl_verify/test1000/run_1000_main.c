#include <stdint.h>
#include <stddef.h>
#include "student_mini_scalar.h"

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

#define INPUT_BASE  0x00100000u
#define TEST_COUNT  1000u

#define IO_START    ((volatile uint32_t *)0xF0000000u)
#define IO_DONE     ((volatile uint32_t *)0xF0000008u)
#define IO_STREAM   ((volatile uint32_t *)0xF0000010u)
#define IO_END_CASE ((volatile uint32_t *)0xF0000014u)

int main(void) {
    for (uint32_t i = 0; i < TEST_COUNT; ++i) {
        const uint8_t *rec = (const uint8_t *)(INPUT_BASE + i * STUDENT_MINI_RECORD_BYTES);
        student_mini_result r;
        *IO_START = i;
        student_mini_execute(rec, &r);
        *IO_STREAM = i;
        *IO_STREAM = r.status;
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
