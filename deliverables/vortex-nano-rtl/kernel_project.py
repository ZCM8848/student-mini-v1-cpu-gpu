"""Project NanoChat C model into a Vortex RTLSIM device kernel.

This is an independent implementation: it reads the source-tree NanoChat C code
and the platform_full.cu GPU utility prefix, projects them into a single .cu
file with a custom host launcher that reads prompt length from the image at
runtime (so one kernel build serves all 12 frozen questions).
"""
import re
import struct
import sys
from pathlib import Path

# Source tree paths (platform infrastructure, not deliverable implementations).
SOURCE_ROOT = Path('/mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/sources')

PLATFORM_FULL_CU = SOURCE_ROOT / 'integration/vortex/platform_full.cu'
NANO_HEADER = SOURCE_ROOT / 'software/include/student_mini_native_nano.h'
NANO_SOURCE = SOURCE_ROOT / 'software/student_mini_native_nano.c'
NUMERIC_LUTS_H = SOURCE_ROOT / 'software/include/numeric_luts.h'
DEVICE_COMPAT_CC = SOURCE_ROOT / 'integration/vortex/device_compat.cc'

from image_pack import WEIGHT_TENSORS

# Weight tensor name -> enum ID (from the header, same order).
TENSOR_ENUM = [
    ('embedding', 'MINI_EMBEDDING'),
    ('lm_head', 'MINI_LM_HEAD'),
    ('final_norm', 'MINI_FINAL_NORM'),
    ('attention_norm', 'MINI_ATTN_NORM'),
    ('moe_norm', 'MINI_MOE_NORM'),
    ('attention_q_nope', 'MINI_Q_NOPE'),
    ('attention_q_pe', 'MINI_Q_PE'),
    ('attention_index_q', 'MINI_INDEX_Q'),
    ('attention_ckv', 'MINI_CKV'),
    ('attention_kpe', 'MINI_KPE'),
    ('attention_index_k', 'MINI_INDEX_K'),
    ('attention_out', 'MINI_ATTN_OUT'),
    ('router', 'MINI_ROUTER'),
    ('gate', 'MINI_GATE'),
    ('up', 'MINI_UP'),
    ('down', 'MINI_DOWN'),
    ('shared_gate', 'MINI_SHARED_GATE'),
    ('shared_up', 'MINI_SHARED_UP'),
    ('shared_down', 'MINI_SHARED_DOWN'),
]


def _replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f'projection seam changed: {old[:60]!r}')
    return source.replace(old, new)


def extract_gpu_prefix():
    """Extract the GPU utility functions from platform_full.cu.

    Everything before the platform_case_runtime include is device-side
    numeric utility code (BF16 rounding, LUT access, scaling).
    """
    text = PLATFORM_FULL_CU.read_text()
    marker = '#include "../../software/include/platform_case_runtime.h"'
    prefix = text.split(marker)[0]
    # Fix the numeric_luts include path to absolute.
    prefix = prefix.replace('../../software/include/numeric_luts.h',
                            str(NUMERIC_LUTS_H))
    return prefix


def project_nano_header(header_text):
    """Add __device__ to function declarations and slim down the result struct.

    The workspace is removed from mini_native_result (declared as a local
    variable in the generate function instead) and logits/final_hidden are
    removed, to fit within the Vortex device's 8 KB single-allocation limit.
    """
    text = re.sub(r'^int (mini_native_)', r'__device__ int \1',
                  header_text, flags=re.M)
    # Remove logits, final_hidden, and workspace from the result struct.
    text = text.replace('    uint16_t final_hidden[12][16];\n', '')
    text = text.replace('    uint16_t logits[12][256];\n', '')
    text = text.replace('    // Caller owns placement. RV32 firmware puts this in SDRAM, not the 8 KiB stack.\n    mini_native_workspace workspace;\n', '')
    return text


def project_nano_body(body_text):
    """Project the NanoChat C implementation to device code.

    - Remove includes (device code doesn't need them)
    - Add __device__ to static functions and definitions
    - Replace function-pointer dispatch with static scalar calls
    - Replace memset with byte loop (SPIR-V compatible)
    - Fix signed-magnitude for SPIR-V
    """
    # Remove all include lines.
    body_text = re.sub(r'^#include .*\n', '', body_text, flags=re.M)
    # Add __device__ to static functions.
    body_text = re.sub(r'^static ', '__device__ static ', body_text, flags=re.M)
    # Add __device__ to public function definitions.
    body_text = re.sub(r'^int (mini_native_)', r'__device__ int \1',
                       body_text, flags=re.M)
    # Fix the signed-magnitude idiom for SPIR-V (i64 version).
    body_text = _replace_once(
        body_text,
        'n<0 ? (uint64_t)(-(n+1))+1u : (uint64_t)n',
        'gpu_signed_magnitude_i64(n)')
    # Replace memset with a byte loop.
    body_text = _replace_once(
        body_text,
        'memset(result,0,sizeof(*result));',
        'for(unsigned i=0;i<sizeof(*result);++i)((uint8_t *)result)[i]=0;')
    # Remove the backend validation (device uses static scalar dispatch only).
    body_text = _replace_once(
        body_text,
        'if(backend && (!backend->attention || !backend->expert)) return -1;',
        'if(backend) return -1; // Static scalar dispatch only on device.')
    # Replace function-pointer dispatch with direct scalar calls.
    body_text = _replace_once(
        body_text,
        'mini_attention_fn attention=backend ? backend->attention : mini_native_scalar_attention;',
        '')
    body_text = _replace_once(
        body_text,
        'mini_expert_fn expert_fn=backend ? backend->expert : mini_native_scalar_expert;',
        '')
    body_text = _replace_once(
        body_text,
        'void *user=backend ? backend->user : 0;',
        'void *user=0;')
    body_text = _replace_once(
        body_text,
        'if(attention(user,',
        'if(mini_native_scalar_attention(user,')
    body_text = _replace_once(
        body_text,
        'if(expert_fn(user,expert,',
        'if(mini_native_scalar_expert(user,expert,')
    body_text = _replace_once(
        body_text,
        '|| expert_fn(user,2,',
        '|| mini_native_scalar_expert(user,2,')
    # Remove the step_complete callback.
    body_text = _replace_once(
        body_text,
        'if(backend && backend->step_complete) backend->step_complete(user,step,best);',
        '')
    # Remove final_hidden and logits writes (fields removed from struct for memory).
    body_text = _replace_once(
        body_text,
        'for(unsigned j=0;j<16;++j) result->final_hidden[step][j]=course_bf16_rne_bits(final[j]);\n',
        '')
    body_text = body_text.replace(
        'result->logits[step][j]=course_bf16_rne_bits(logits[j]);\n', '')
    # Move workspace from result struct to local variables (reduces allocation size).
    body_text = body_text.replace(
        'float (*cache)[12]=result->workspace.cache, (*index_cache)[8]=result->workspace.index_cache;',
        'float cache[32][12], index_cache[32][8];')
    body_text = body_text.replace(
        'float (*hidden)[16]=result->workspace.hidden, (*normalized)[16]=result->workspace.normalized;',
        'float hidden[32][16], normalized[32][16];')
    body_text = body_text.replace(
        'float (*queries)[12]=result->workspace.queries, (*index_queries)[8]=result->workspace.index_queries;',
        'float queries[32][12], index_queries[32][8];')
    body_text = body_text.replace(
        'int8_t (*ki)[12]=result->workspace.ki, (*iki)[8]=result->workspace.iki;',
        'int8_t ki[32][12], iki[32][8];')
    body_text = body_text.replace(
        'int8_t (*qi)[12]=result->workspace.qi, (*iqi)[8]=result->workspace.iqi;',
        'int8_t qi[32][12], iqi[32][8];')
    body_text = body_text.replace(
        'uint16_t (*attended)[8]=result->workspace.attended;',
        'uint16_t attended[32][8];')
    return body_text


def generate_image_header(manifest):
    """Generate the C header with compile-time offsets for weight segments.

    Since all 12 images have identical weight tensors (same shapes, same order),
    the weight offsets are the same across all images. Only prompt_count differs
    and is read from the image at runtime.
    """
    macro = lambda s: ''.join(c if c.isalnum() else '_' for c in s.upper())
    lines = [
        '// Generated by kernel_project.py — independent Vortex RTLSIM NanoChat image header.',
        '#ifndef VORTEX_NANO_IMAGE_H',
        '#define VORTEX_NANO_IMAGE_H',
        '',
        f'#define VORTEX_NANO_IMAGE_MAGIC 0x{manifest["magic"]:08X}u',
        f'#define VORTEX_NANO_IMAGE_VERSION {manifest["version"]}u',
        f'#define VORTEX_NANO_IMAGE_BYTES {manifest["size_bytes"]}u',
        f'#define VORTEX_NANO_NUM_WEIGHTS {len(manifest["weight_order"])}u',
        '',
    ]
    for name, seg in manifest['segments'].items():
        m = macro(name)
        lines.append(f'#define VORTEX_NANO_SEGMENT_{m}_OFFSET {seg["offset"]}u')
    lines += [
        '',
        f'#define VORTEX_NANO_SCALES_OFFSET {manifest["scales_offset"]}u',
        f'#define VORTEX_NANO_PROMPT_OFFSET {manifest["prompt_offset"]}u',
        f'#define VORTEX_NANO_MAX_TOKENS 12u',
        f'#define VORTEX_NANO_VOCAB 256u',
        '',
        '// Prompt count is read at runtime from image header offset 8 (u32).',
        '// This makes the kernel generic: one build serves all 12 questions.',
        '#endif',
        '',
    ]
    return '\n'.join(lines)


def generate_host_launcher(manifest):
    """Generate host launcher with split allocations for 8KB device limit.

    Three buffers to stay well under MAX_MEM_ALLOC_SIZE=8192:
    buf_emb = embedding (4096 bytes)
    buf_lmh = lm_head (4096 bytes)
    buf_rest = other weights + scales + prompt (< 4096 bytes)
    """
    big = {'embedding', 'lm_head'}
    # Offsets within buf_rest
    rest_off = {}
    cur = 0
    for name in WEIGHT_TENSORS:
        if name in big:
            continue
        rest_off[name] = cur
        cur += manifest['segments'][f'weight.{name}']['size']
    scales_off = cur
    cur += len(WEIGHT_TENSORS) * 4
    prompt_off = cur
    cur += 128
    rest_size = cur

    # Binding code
    binds = []
    for name, enum_id in TENSOR_ENUM:
        si = manifest['weight_order'].index(name)
        if name == 'embedding':
            binds.append(f'    model.weight[{enum_id}]=(const int8_t*)(buf_emb); model.scale[{enum_id}]=scales[{si}];')
        elif name == 'lm_head':
            binds.append(f'    model.weight[{enum_id}]=(const int8_t*)(buf_lmh); model.scale[{enum_id}]=scales[{si}];')
        else:
            binds.append(f'    model.weight[{enum_id}]=(const int8_t*)(buf_rest+{rest_off[name]}u); model.scale[{enum_id}]=scales[{si}];')
    bind_code = '\n'.join(binds)

    # Host memcpy for buf_rest
    copies = []
    for name in WEIGHT_TENSORS:
        if name in big:
            continue
        seg = manifest['segments'][f'weight.{name}']
        copies.append(f'    memcpy(br+{rest_off[name]}, img+{seg["offset"]}u, {seg["size"]}u);')
    copies.append(f'    memcpy(br+{scales_off}, img+{manifest["segments"]["scales.fp32"]["offset"]}u, {len(WEIGHT_TENSORS)*4}u);')
    copies.append(f'    memcpy(br+{prompt_off}, img+{manifest["segments"]["prompt.tokens.u32"]["offset"]}u, 128u);')
    copy_code = '\n'.join(copies)

    emb_off = manifest['segments']['weight.embedding']['offset']
    lmh_off = manifest['segments']['weight.lm_head']['offset']

    return f'''// Host launcher: 3 buffers (emb, lmh, rest) for Vortex 8KB alloc limit.
#include <cuda_runtime.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define REST_SIZE {rest_size}u

__global__ void native_nano_kernel(
    const uint16_t *exp_lut, const int16_t *silu_lut,
    const uint8_t *buf_emb, const uint8_t *buf_lmh, const uint8_t *buf_rest,
    unsigned prompt_count,
    mini_native_result *result, int *status) {{
    if (threadIdx.x || blockIdx.x) return;
    gpu_exp_lut_device = exp_lut;
    gpu_silu_lut_device = silu_lut;
    mini_native_model model;
    const float *scales = (const float*)(buf_rest + {scales_off}u);
{bind_code}
    const uint32_t *prompt = (const uint32_t*)(buf_rest + {prompt_off}u);
    *status = mini_native_generate(&model, prompt, prompt_count, nullptr, result);
}}

static void ck(cudaError_t c, const char *w) {{
    if (c != cudaSuccess) {{ fprintf(stderr, "%s: %s\\n", w, cudaGetErrorString(c)); exit(2); }}
}}
template<class T> static T *dcopy(const T *s, size_t n) {{
    T *d=nullptr; ck(cudaMalloc(&d, n*sizeof(T)), "alloc"); ck(cudaMemcpy(d, s, n*sizeof(T), cudaMemcpyHostToDevice), "cpy"); return d;
}}

int main(int argc, char **argv) {{
    if (argc != 2) return 2;
    FILE *f = fopen(argv[1], "rb");
    if (!f) return 2;
    fseek(f, 0, SEEK_END); long len = ftell(f); rewind(f);
    if (len != VORTEX_NANO_IMAGE_BYTES) return 2;
    uint8_t *img = (uint8_t*)malloc(len);
    if (!img || fread(img, 1, len, f) != (size_t)len) return 2;
    fclose(f);
    unsigned prompt_count = *(const uint32_t*)(img + 8u);

    uint8_t be[4096]; memcpy(be, img+{emb_off}u, 4096);
    uint8_t bl[4096]; memcpy(bl, img+{lmh_off}u, 4096);
    uint8_t br[REST_SIZE]; memset(br, 0, REST_SIZE);
{copy_code}

    auto exp = dcopy(course_exp_q15_q6_lut, 1025);
    auto silu = dcopy(course_silu_q11_q6_lut, 2049);
    auto de = dcopy(be, 4096);
    auto dl = dcopy(bl, 4096);
    auto dr = dcopy(br, REST_SIZE);

    mini_native_result *dres = nullptr;
    int init = -99;
    auto ds = dcopy(&init, 1);
    ck(cudaMalloc(&dres, sizeof(mini_native_result)), "alloc result");

    native_nano_kernel<<<1, 1>>>(exp, silu, de, dl, dr, prompt_count, dres, ds);
    ck(cudaGetLastError(), "launch");
    ck(cudaDeviceSynchronize(), "sync");

    auto result = (mini_native_result*)calloc(1, sizeof(mini_native_result));
    ck(cudaMemcpy(result, dres, sizeof(*result), cudaMemcpyDeviceToHost), "read");
    int status = -99;
    ck(cudaMemcpy(&status, ds, sizeof(status), cudaMemcpyDeviceToHost), "read status");

    printf("STUDENT_NATIVE_GPU status=%d count=%u\\n", status, result->count);
    if (status || !result->count || result->count > 12) return 3;
    for (unsigned step = 0; step < result->count; ++step)
        printf("STUDENT_NATIVE_TOKEN step=%u token=%u\\n", step, result->tokens[step]);
    printf("STUDENT_NATIVE_GPU_COMPLETE count=%u p1=%u p2=%u p3=%u\\n",
           result->count, result->p1_calls, result->p2_calls, result->p3_calls);
    fflush(stdout);
    cudaFree(exp); cudaFree(silu); cudaFree(de); cudaFree(dl); cudaFree(dr); cudaFree(dres); cudaFree(ds);
    free(img); free(result);
    return 0;
}}
'''


def generate_makefile(work_dir, vortex_build):
    """Generate the Makefile for building native_nano for Vortex."""
    return f'''# Independent Vortex RTLSIM NanoChat build.
VORTEX_BUILD := {vortex_build}
include $(VORTEX_BUILD)/config.mk
ROOT_DIR := $(VORTEX_BUILD)
VORTEX_RT_SRC := $(VORTEX_BUILD)/sw/runtime
VORTEX_RT_LIB := $(VORTEX_BUILD)/sw/runtime
VORTEX_KN_PATH := $(CURDIR)/kernel_compat
PROJECT := native_nano
SRCS := $(CURDIR)/native_nano.cu
HIPCC := $(TOOLDIR)/chipstar/bin/cucc
CONFIGS := -DVX_CFG_NUM_CORES=1 -DVX_CFG_NUM_WARPS=2 -DVX_CFG_NUM_THREADS=4 -DVX_CFG_FPU_TYPE=STD
HIPCC_FLAGS += -O2 -ffp-contract=off -fno-fast-math -fno-builtin -fno-builtin-abs -fno-builtin-labs
VX_CFLAGS += -O2 -ffp-contract=off -I$(VORTEX_BUILD)/sw
VX_LDFLAGS += $(CURDIR)/device_compat.o
include $(VORTEX_HOME)/tests/hip/common.mk
# Suppress chipStar #warning directives that become fatal under -Werror.
HIPCC_FLAGS += -Wno-error=#warnings -Wno-#warnings
device_compat.o: device_compat.cc
\t$(RISCV_TOOLCHAIN_PATH)/bin/$(RISCV_PREFIX)-g++ -march=rv32imaf -mabi=ilp32f -O2 -ffreestanding -fno-builtin -fno-exceptions -fno-rtti -c $< -o $@
$(CURDIR)/kernel_compat/libvortex2.a: $(VORTEX_BUILD)/sw/kernel/libvortex2.a device_compat.o
\tmkdir -p $(CURDIR)/kernel_compat
\tcp $< $@
\t$(RISCV_TOOLCHAIN_PATH)/bin/$(RISCV_PREFIX)-gcc-ar rcs $@ device_compat.o
$(PROJECT): device_compat.o
'''


def prepare_kernel(work_dir, manifest, vortex_source):
    """Prepare the Vortex device kernel in the work directory.

    Args:
        work_dir: output directory for kernel files
        manifest: image manifest (for compile-time offsets)
        vortex_source: path to Vortex source tree
    """
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    # 1. GPU utility prefix from platform_full.cu.
    gpu_prefix = extract_gpu_prefix()

    # 2. Project NanoChat header + body to device code.
    header_text = project_nano_header(NANO_HEADER.read_text())
    body_text = project_nano_body(NANO_SOURCE.read_text())

    # 3. Generate image header with compile-time offsets.
    image_header = generate_image_header(manifest)

    # 4. Generate host launcher.
    host_launcher = generate_host_launcher(manifest)

    # 5. Combine into native_nano.cu.
    cu_source = (gpu_prefix + '\n' + header_text + '\n' + body_text + '\n'
                 + image_header + '\n' + host_launcher)
    (work_dir / 'native_nano.cu').write_text(cu_source)

    # 6. Copy device_compat.cc.
    (work_dir / 'device_compat.cc').write_bytes(DEVICE_COMPAT_CC.read_bytes())

    # 7. Write common.h (required by common.mk).
    (work_dir / 'common.h').write_text('// Independent Vortex RTLSIM NanoChat.\n')

    # 8. Write Makefile.
    vortex_build = work_dir / 'vortex-build'
    makefile = generate_makefile(work_dir, vortex_build)
    (work_dir / 'Makefile').write_text(makefile)

    return {
        'native_nano_cu': work_dir / 'native_nano.cu',
        'device_compat_cc': work_dir / 'device_compat.cc',
        'common_h': work_dir / 'common.h',
        'makefile': work_dir / 'Makefile',
        'vortex_build': vortex_build,
    }


if __name__ == '__main__':
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--vortex-source', type=Path,
                        default=Path('/tmp/opencode/vortex-master'))
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    result = prepare_kernel(args.work, manifest, args.vortex_source)
    print(json.dumps({k: str(v) for k, v in result.items()}, indent=2))
