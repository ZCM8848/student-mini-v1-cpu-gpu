/* Baseline P3 expert: verbatim copy of mini_native_scalar_expert from
 * source/.../student_mini_native_nano.c (SHA-bound, read-only reference).
 * No modifications -- this is the shipped code whose cycles we measure.
 * It depends only on the course_* primitives in operator_scalar.c (freestanding).
 */
#include "operator_scalar.h"
#include "student_mini_native_nano.h"

/* Verbatim from student_mini_native_nano.c (lines 119-144), unchanged. */
int mini_native_scalar_expert(void *user, unsigned expert, const int8_t *x,
    float input_scale, const mini_native_model *m, uint16_t *out) {
    (void)user;
    if(expert>2) return -1;
    unsigned gate=expert==2 ? MINI_SHARED_GATE : MINI_GATE;
    unsigned up=expert==2 ? MINI_SHARED_UP : MINI_UP;
    unsigned down=expert==2 ? MINI_SHARED_DOWN : MINI_DOWN;
    unsigned offset=expert==2 ? 0 : expert*256;
    int8_t intermediate[16];
    for(unsigned j=0;j<16;++j) {
        int32_t ga=0, ua=0; int16_t g,u;
        for(unsigned k=0;k<16;++k) {
            ga+=(int32_t)x[k]*m->weight[gate][offset+k*16+j];
            ua+=(int32_t)x[k]*m->weight[up][offset+k*16+j];
        }
        if(course_int32_scale_to_q5_11(ga,input_scale*m->scale[gate],&g) ||
           course_int32_scale_to_q5_11(ua,input_scale*m->scale[up],&u) ||
           course_q22_requantize_int8((int64_t)course_silu_q11(g)*u,0x1p-6f,&intermediate[j])) return -2;
    }
    for(unsigned j=0;j<16;++j) {
        int32_t acc=0;
        for(unsigned k=0;k<16;++k) acc+=(int32_t)intermediate[k]*m->weight[down][offset+k*16+j];
        out[j]=course_bf16_rne_bits((float)acc*(0x1p-6f*m->scale[down]));
    }
    return 0;
}
