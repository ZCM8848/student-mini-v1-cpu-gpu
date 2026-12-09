#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include "student_mini_scalar.h"

/* Host stubs for hardware MMIO registers so student_mini_p3_opt.c can be verified on host */
static int8_t g_a[16];
static int8_t g_b[16];

int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "usage: %s inputs.bin out.txt\n", argv[0]); return 2; }
    FILE *fi = fopen(argv[1], "rb");
    FILE *fo = fopen(argv[2], "w");
    if (!fi || !fo) return 2;
    uint8_t rec[STUDENT_MINI_RECORD_BYTES];
    uint32_t ord = 0;
    while (fread(rec, 1, STUDENT_MINI_RECORD_BYTES, fi) == STUDENT_MINI_RECORD_BYTES) {
        student_mini_result r;
        student_mini_execute(rec, &r);
        fprintf(fo, "{\"ordinal\":%u,\"status\":%u,\"cycles\":0,\"primitive\":%d,\"bits\":[",
                ord, r.status, r.primitive);
        for (uint32_t j = 0; j < r.count; ++j) fprintf(fo, "%s%u", j ? "," : "", r.output[j]);
        fprintf(fo, "],\"selected\":[");
        for (uint32_t j = 0; j < r.selected_count; ++j) fprintf(fo, "%s%u", j ? "," : "", r.selected[j]);
        fprintf(fo, "]}\n");
        ord++;
    }
    fclose(fi);
    fclose(fo);
    printf("HOST_PREFLIGHT_DONE count=%u\n", ord);
    return 0;
}
