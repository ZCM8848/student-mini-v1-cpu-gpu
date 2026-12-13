#!/usr/bin/env python3
"""Compile stock uninstrumented native_nano for sqrt5_qmark and record port-trace.txt on vortex_phys_trace RTLSIM."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

SOC = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[4])).resolve()
SRC_ROOT = SOC / "source/student-mini-v1-cpu-gpu/sources"
TOOLDIR = Path(os.environ.get("VORTEX_TOOLDIR", "/home/soclab/tools/vortex-prefix"))
OCL_VENDORS = Path(os.environ.get("OCL_ICD_VENDORS", "/home/casey/nano-run/opencl/vendors"))

DELIV = SOC / "deliverables/gpu-signoff"
EVID = DELIV / "gpu_evidence"
WORK = EVID / "work"
TMP = EVID / "tmp/nano_sqrt5"

sys.path.insert(0, str(SRC_ROOT))
from scripts.student_mini_gate_power import reset_release_cycle, trace_layout, write_qualifiers, gpu_rule  # noqa: E402

CONFIGS = "-DVX_CFG_NUM_CORES=1 -DVX_CFG_NUM_WARPS=2 -DVX_CFG_NUM_THREADS=4 -DVX_CFG_FPU_TYPE=STD"
TENSORS = [
    "embedding", "lm_head", "final_norm", "attention_norm", "moe_norm",
    "attention_q_nope", "attention_q_pe", "attention_index_q", "attention_ckv",
    "attention_kpe", "attention_index_k", "attention_out", "router", "gate", "up",
    "down", "shared_gate", "shared_up", "shared_down",
]


def replace_once(source: str, old: str, new: str) -> str:
    if source.count(old) != 1:
        raise ValueError("seam changed: " + old)
    return source.replace(old, new)


def project(header: str, body: str) -> str:
    header = re.sub(r"^int (mini_native_)", r"__device__ int \1", header, flags=re.M)
    body = re.sub(r"^#include .*\n", "", body, flags=re.M)
    body = re.sub(r"^static ", "__device__ static ", body, flags=re.M)
    body = re.sub(r"^int (mini_native_)", r"__device__ int \1", body, flags=re.M)
    body = replace_once(body, "n<0 ? (uint64_t)(-(n+1))+1u : (uint64_t)n", "gpu_signed_magnitude_i64(n)")
    body = replace_once(body, "memset(result,0,sizeof(*result));", "for(unsigned i=0;i<sizeof(*result);++i)((uint8_t *)result)[i]=0;")
    body = replace_once(body, "if(backend && (!backend->attention || !backend->expert)) return -1;", "if(backend) return -1;")
    body = replace_once(body, "mini_attention_fn attention=backend ? backend->attention : mini_native_scalar_attention;", "")
    body = replace_once(body, "mini_expert_fn expert_fn=backend ? backend->expert : mini_native_scalar_expert;", "")
    body = replace_once(body, "void *user=backend ? backend->user : 0;", "void *user=0;")
    body = replace_once(body, "if(attention(user,", "if(mini_native_scalar_attention(user,")
    body = replace_once(body, "if(expert_fn(user,expert,", "if(mini_native_scalar_expert(user,expert,")
    body = replace_once(body, "|| expert_fn(user,2,", "|| mini_native_scalar_expert(user,2,")
    body = replace_once(body, "if(backend && backend->step_complete) backend->step_complete(user,step,best);", "")
    return header + "\n" + body


def run_cmd(cmd: list[str], cwd: Path, env: dict[str, str], log_path: Path) -> int:
    with log_path.open("w") as f:
        return subprocess.run(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT).returncode


def main() -> int:
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True)
    cache = TMP / "cache"
    cache.mkdir()

    overlay = WORK / "vortex_phys_trace/vortex-overlay"
    vbuild = WORK / "vortex_phys_trace/vortex-build"
    kcompat = WORK / "student_mini"
    img_dir = WORK / "nano_images/sqrt5_qmark"
    manifest = json.loads((img_dir / "manifest.json").read_text())

    prefix = (SRC_ROOT / "integration/vortex/platform_full.cu").read_text().split(
        '#include "../../software/include/platform_case_runtime.h"'
    )[0]
    prefix = prefix.replace(
        "../../software/include/numeric_luts.h",
        str(SRC_ROOT / "software/include/numeric_luts.h"),
    )
    device = project(
        (SRC_ROOT / "software/include/student_mini_native_nano.h").read_text(),
        (SRC_ROOT / "software/student_mini_native_nano.c").read_text(),
    )
    image_header = (img_dir / "student_mini_native_image.h").read_text()
    img_bin = img_dir / "image.bin"
    assigns = [
        f'model.weight[{i}]=(const int8_t *)(image+{manifest["segments"]["weight." + name]["offset"]}); '
        f'model.scale[{i}]=scales[{manifest["scale_index"][name]}];'
        for i, name in enumerate(TENSORS)
    ]
    host = (SRC_ROOT / "integration/vortex/student_mini_native_host.inc").read_text()
    host = replace_once(host, "// __NATIVE_MODEL_BINDINGS__", "\n    ".join(assigns))
    (TMP / "native_nano.cu").write_text(
        prefix + "\n" + device + "\n" + image_header
        + f"\n#define COURSE_NATIVE_IMAGE_BYTES {img_bin.stat().st_size}\n" + host
    )
    shutil.copyfile(SRC_ROOT / "integration/vortex/device_compat.cc", TMP / "device_compat.cc")
    (TMP / "common.h").write_text("// Input-only Nano sqrt5_qmark trace.\n")
    (TMP / "kernel_compat").mkdir()
    shutil.copyfile(kcompat / "device_compat.o", TMP / "device_compat.o")
    shutil.copyfile(kcompat / "kernel_compat/libvortex2.a", TMP / "kernel_compat/libvortex2.a")

    makefile = f"""VORTEX_BUILD := {vbuild}
VORTEX_HOME := {overlay}
include $(VORTEX_BUILD)/config.mk
ROOT_DIR := $(VORTEX_BUILD)
VORTEX_RT_SRC := $(VORTEX_BUILD)/sw/runtime
VORTEX_RT_LIB := $(VORTEX_BUILD)/sw/runtime
VORTEX_KN_PATH := $(CURDIR)/kernel_compat
PROJECT := native_nano
SRCS := $(CURDIR)/native_nano.cu
HIPCC := $(TOOLDIR)/chipstar/bin/cucc
CONFIGS := {CONFIGS}
HIPCC_FLAGS += -O2 -ffp-contract=off -fno-fast-math -fno-builtin -fno-builtin-abs -fno-builtin-labs
VX_CFLAGS += -O2 -ffp-contract=off -I$(VORTEX_BUILD)/sw -mllvm -vortex-branch-divergence=0
VX_LDFLAGS += $(CURDIR)/device_compat.o
include $(VORTEX_HOME)/tests/hip/common.mk
"""
    (TMP / "Makefile").write_text(makefile)

    llvm = TOOLDIR / "llvm-vortex"
    chip = TOOLDIR / "chipstar"
    pocl = TOOLDIR / "pocl"
    rv = TOOLDIR / "riscv32-gnu-toolchain"
    sysroot = rv / "riscv32-unknown-elf"
    libc = TOOLDIR / "libc32"
    libcrt = TOOLDIR / "libcrt32"

    env = dict(os.environ, TMPDIR=str(EVID / "tmp"), CUDA_VISIBLE_DEVICES="", HIP_VISIBLE_DEVICES="")
    env["PATH"] = f"{TOOLDIR}/verilator/bin:{rv}/bin:{env['PATH']}"

    rc = run_cmd(["make", "-j4", "native_nano"], cwd=TMP, env=env, log_path=TMP / "build.log")
    assert rc == 0, f"build failed rc={rc}"

    vx_cflags = (
        f"-O2 -ffp-contract=off -I{vbuild}/sw -mllvm -vortex-branch-divergence=0 "
        f"--target=riscv32-unknown-elf -O3 -mcmodel=medany --sysroot={sysroot} "
        f"--gcc-toolchain={rv} -fno-rtti -fno-exceptions -nostartfiles -nostdlib "
        f"-fdata-sections -ffunction-sections -I{vbuild}/sw -I{vbuild}/hw "
        f"-I{overlay}/sw/kernel/include -DVX_CFG_XLEN=32 -DVX_CFG_XLEN_32 "
        f"-DNDEBUG -D__VORTEX__ -Xclang -target-feature -Xclang +xvortex "
        f"-Xclang -target-feature -Xclang +zicond -mllvm -disable-loop-idiom-all "
        f"-march=rv32imaf -mabi=ilp32f"
    )
    vx_ldflags = (
        f"{TMP}/device_compat.o -fuse-ld=lld -Wl,-z,norelro "
        f"-Wl,-Bstatic,--gc-sections,-T{overlay}/sw/kernel/scripts/link32.ld,"
        f"--defsym=STARTUP_ADDR=0x80000000 {TMP}/kernel_compat/libvortex2.a "
        f"-L{libc}/lib -lm -lc {libcrt}/lib/baremetal/libclang_rt.builtins-riscv32.a"
    )
    run_env = dict(env)
    run_env.update({
        "CHIP_BE": "opencl",
        "CHIP_MODULE_CACHE_DIR": str(cache),
        "POCL_CACHE_DIR": str(cache / "pocl"),
        "OCL_ICD_VENDORS": str(OCL_VENDORS),
        "HIP_CLANG_PATH": str(llvm / "bin"),
        "POCL_IGNORE_CL_STD": "1",
        "POCL_VORTEX_XLEN": "32",
        "LLVM_PREFIX": str(llvm),
        "POCL_PATH_LLVM_SPIRV": str(llvm / "bin/llvm-spirv"),
        "POCL_VORTEX_BINTOOL": f"OBJCOPY={llvm}/bin/llvm-objcopy {overlay}/sw/kernel/scripts/vxbin.py",
        "POCL_VORTEX_CFLAGS": vx_cflags,
        "POCL_VORTEX_LDFLAGS": vx_ldflags,
        "LD_LIBRARY_PATH": f"/usr/lib/x86_64-linux-gnu:{chip}/lib:{pocl}/lib:{vbuild}/sw/runtime:{llvm}/lib",
        "VORTEX_DRIVER": "rtlsim",
        "VORTEX_PROFILING": "0",
    })
    t0 = time.monotonic()
    rc = run_cmd([str(TMP / "native_nano"), str(img_bin)], cwd=TMP, env=run_env, log_path=TMP / "rtl_trace.log")
    wall = time.monotonic() - t0
    assert rc == 0, f"rtl_trace failed rc={rc}"
    text = (TMP / "rtl_trace.log").read_text(errors="replace")
    tokens = [int(m[1]) for m in re.finditer(r"^STUDENT_NATIVE_TOKEN step=\d+ token=(\d+) ", text, re.M)]
    perf = re.search(r"^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$", text, re.M)
    trace = TMP / "port-trace.txt"
    begin = reset_release_cycle(trace, "rst_ni")
    write_qualifiers(TMP / "qualify.txt", trace_layout(trace), gpu_rule)
    info = {
        "tokens": tokens,
        "instrs": int(perf[1]),
        "cycles": int(perf[2]),
        "begin_cycle": begin,
        "wall_seconds": round(wall, 3),
        "trace_bytes": trace.stat().st_size,
    }
    (TMP / "trace_info.json").write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info))
    assert tokens == [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4], f"Unexpected tokens: {tokens}"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
