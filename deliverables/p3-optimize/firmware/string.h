/* Freestanding shim for <string.h> (only what student_mini_native_nano.c uses:
 * memset).  The implementations live in full_main.c. */
#ifndef P3_FREESTANDING_STRING_H
#define P3_FREESTANDING_STRING_H
#include <stddef.h>
void *memset(void *d, int c, size_t n);
void *memcpy(void *d, const void *s, size_t n);
#endif
