#!/usr/bin/env python3
"""Fresh 13-session Golden NanoChat verification (12 sessions.json + sqrt5) on Vortex 3.0 GPU RTLSIM.

Compiles native_nano.cu fresh from read-only source/ for every input-only image,
runs all 13 sessions in parallel on the freshly built Vortex 3.0 RTLSIM runtime,
and verifies 100% bit-exact tokens, 16-dim BF16 hidden states, and 256-dim BF16 logits.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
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
SESSIONS_JSON = SOC / "source/student-mini-v1-cpu-gpu/data/nano/sessions.json"
SELECTED_ROOT = SRC_ROOT / "build/student-mini/selected-native-image"
SQRT5_IMG_DIR = SOC / "deliverables/ask-1plus1-cpu-gpu/rtl/image-sqrt5"
SQRT5_CPU_REF = SOC / "deliverables/ask-1plus1-cpu-gpu/rtl/evidence/cpu-rtl.json"
TOOLDIR = Path(os.environ.get("VORTEX_TOOLDIR", "/home/soclab/tools/vortex-prefix"))
OCL_VENDORS = Path(os.environ.get("OCL_ICD_VENDORS", "/home/casey/nano-run/opencl/vendors"))

DELIV = SOC / "deliverables/gpu-signoff"
HERE = DELIV / "rtl_verify/golden_sessions"
WORK = DELIV / "work/golden_sessions_build"
TEST1000_WORK = DELIV / "work/test1000_build"

TENSORS = [
    "embedding", "lm_head", "final_norm", "attention_norm", "moe_norm",
    "attention_q_nope", "attention_q_pe", "attention_index_q", "attention_ckv",
    "attention_kpe", "attention_index_k", "attention_out", "router", "gate", "up",
    "down", "shared_gate", "shared_up", "shared_down",
]


def replace_once(source: str, old: str, new: str) -> str:
    if source.count(old) != 1:
        raise ValueError("native projection seam changed: " + old)
    return source.replace(old, new)


def project(header: str, body: str) -> str:
    header = re.sub(r"^int (mini_native_)", r"__device__ int \1", header, flags=re.M)
    body = re.sub(r"^#include .*\n", "", body, flags=re.M)
    body = re.sub(r"^static ", "__device__ static ", body, flags=re.M)
    body = re.sub(r"^int (mini_native_)", r"__device__ int \1", body, flags=re.M)
    body = replace_once(body, "n<0 ? (uint64_t)(-(n+1))+1u : (uint64_t)n", "gpu_signed_magnitude_i64(n)")
    body = replace_once(
        body,
        "memset(result,0,sizeof(*result));",
        "for(unsigned i=0;i<sizeof(*result);++i)((uint8_t *)result)[i]=0;",
    )
    body = replace_once(
        body,
        "if(backend && (!backend->attention || !backend->expert)) return -1;",
        "if(backend) return -1; // This device projection has static scalar dispatch only.",
    )
    body = replace_once(body, "mini_attention_fn attention=backend ? backend->attention : mini_native_scalar_attention;", "")
    body = replace_once(body, "mini_expert_fn expert_fn=backend ? backend->expert : mini_native_scalar_expert;", "")
    body = replace_once(body, "void *user=backend ? backend->user : 0;", "void *user=0;")
    body = replace_once(body, "if(attention(user,", "if(mini_native_scalar_attention(user,")
    body = replace_once(body, "if(expert_fn(user,expert,", "if(mini_native_scalar_expert(user,expert,")
    body = replace_once(body, "|| expert_fn(user,2,", "|| mini_native_scalar_expert(user,2,")
    body = replace_once(body, "if(backend && backend->step_complete) backend->step_complete(user,step,best);", "")
    return header + "\n" + body

CONFIGS = "-DVX_CFG_NUM_CORES=1 -DVX_CFG_NUM_WARPS=2 -DVX_CFG_NUM_THREADS=4 -DVX_CFG_FPU_TYPE=STD"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_cmd(cmd: list[str], cwd: Path, env: dict[str, str], log_path: Path) -> int:
    with log_path.open("w") as f:
        return subprocess.run(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT).returncode


def norm_hex(arr: list) -> list[str]:
    return [f"{x:04x}" if isinstance(x, int) else str(x).lower().removeprefix("0x") for x in arr]


def run_one_session(idx: int, question: str, img_dir: Path, ref_tokens: list[int], ref_steps: list[dict] | None) -> dict:
    t0 = time.monotonic()
    sdir = WORK / f"session_{idx:02d}"
    if sdir.exists():
        shutil.rmtree(sdir)
    sdir.mkdir(parents=True)
    cache_dir = sdir / "cache"
    cache_dir.mkdir()

    overlay_dir = TEST1000_WORK / "vortex-overlay"
    vbuild = TEST1000_WORK / "vortex-build"
    kcompat_src = TEST1000_WORK / "student_mini"

    # Prepare native_nano.cu fresh from source/ + input-only image header
    manifest = json.loads((img_dir / "manifest.json").read_text()) if (img_dir / "manifest.json").is_file() else None
    prefix = (SRC_ROOT / "integration/vortex/platform_full.cu").read_text().split(
        '#include "../../software/include/platform_case_runtime.h"'
    )[0]
    prefix = prefix.replace(
        '../../software/include/numeric_luts.h',
        str(SRC_ROOT / "software/include/numeric_luts.h"),
    )
    device = project(
        (SRC_ROOT / "software/include/student_mini_native_nano.h").read_text(),
        (SRC_ROOT / "software/student_mini_native_nano.c").read_text(),
    )
    image_header = (img_dir / "student_mini_native_image.h").read_text()
    img_bin = img_dir / "image.bin"
    img_bytes = img_bin.stat().st_size

    if manifest is not None:
        assigns = [
            f'model.weight[{i}]=(const int8_t *)(image+{manifest["segments"]["weight." + name]["offset"]}); '
            f'model.scale[{i}]=scales[{manifest["scale_index"][name]}];'
            for i, name in enumerate(TENSORS)
        ]
    else:
        # Derive exact offsets & scale indices directly from student_mini_native_image.h macros
        assigns = [
            f'model.weight[{i}]=(const int8_t *)(image+COURSE_NANO_SEGMENT_WEIGHT_{name.upper()}_OFFSET); '
            f'model.scale[{i}]=scales[COURSE_NANO_SCALE_{name.upper()}_INDEX];'
            for i, name in enumerate(TENSORS)
        ]

    host = (SRC_ROOT / "integration/vortex/student_mini_native_host.inc").read_text()
    host = replace_once(host, "// __NATIVE_MODEL_BINDINGS__", "\n    ".join(assigns))
    (sdir / "native_nano.cu").write_text(
        prefix + "\n" + device + "\n" + image_header
        + f"\n#define COURSE_NATIVE_IMAGE_BYTES {img_bytes}\n" + host
    )
    shutil.copyfile(SRC_ROOT / "integration/vortex/device_compat.cc", sdir / "device_compat.cc")
    (sdir / "common.h").write_text("// Input-only native model, no expected answer.\n")
    (sdir / "kernel_compat").mkdir()
    shutil.copyfile(kcompat_src / "device_compat.o", sdir / "device_compat.o")
    shutil.copyfile(kcompat_src / "kernel_compat/libvortex2.a", sdir / "kernel_compat/libvortex2.a")

    makefile = f"""VORTEX_BUILD := {vbuild}
VORTEX_HOME := {overlay_dir}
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
    (sdir / "Makefile").write_text(makefile)

    llvm = TOOLDIR / "llvm-vortex"
    chip = TOOLDIR / "chipstar"
    pocl = TOOLDIR / "pocl"
    rv = TOOLDIR / "riscv32-gnu-toolchain"
    sysroot = rv / "riscv32-unknown-elf"
    libc = TOOLDIR / "libc32"
    libcrt = TOOLDIR / "libcrt32"

    env = dict(os.environ)
    env["PATH"] = f"{TOOLDIR}/verilator/bin:{rv}/bin:{env['PATH']}"
    env["CUDA_VISIBLE_DEVICES"] = ""
    env["HIP_VISIBLE_DEVICES"] = ""

    rc = run_cmd(["make", "-j2", "native_nano"], cwd=sdir, env=env, log_path=sdir / "build.log")
    if rc != 0:
        raise RuntimeError(f"session {idx} build failed rc={rc}; see {sdir}/build.log")

    vx_cflags = (
        f"-O2 -ffp-contract=off -I{vbuild}/sw -mllvm -vortex-branch-divergence=0 "
        f"--target=riscv32-unknown-elf -O3 -mcmodel=medany --sysroot={sysroot} "
        f"--gcc-toolchain={rv} -fno-rtti -fno-exceptions -nostartfiles -nostdlib "
        f"-fdata-sections -ffunction-sections -I{vbuild}/sw -I{vbuild}/hw "
        f"-I{overlay_dir}/sw/kernel/include -DVX_CFG_XLEN=32 -DVX_CFG_XLEN_32 "
        f"-DNDEBUG -D__VORTEX__ -Xclang -target-feature -Xclang +xvortex "
        f"-Xclang -target-feature -Xclang +zicond -mllvm -disable-loop-idiom-all "
        f"-march=rv32imaf -mabi=ilp32f"
    )
    vx_ldflags = (
        f"{sdir}/device_compat.o -fuse-ld=lld -Wl,-z,norelro "
        f"-Wl,-Bstatic,--gc-sections,-T{overlay_dir}/sw/kernel/scripts/link32.ld,"
        f"--defsym=STARTUP_ADDR=0x80000000 {sdir}/kernel_compat/libvortex2.a "
        f"-L{libc}/lib -lm -lc {libcrt}/lib/baremetal/libclang_rt.builtins-riscv32.a"
    )
    run_env = dict(env)
    run_env.update({
        "CHIP_BE": "opencl",
        "CHIP_MODULE_CACHE_DIR": str(cache_dir),
        "POCL_CACHE_DIR": str(cache_dir / "pocl"),
        "OCL_ICD_VENDORS": str(OCL_VENDORS),
        "HIP_CLANG_PATH": str(llvm / "bin"),
        "POCL_IGNORE_CL_STD": "1",
        "POCL_VORTEX_XLEN": "32",
        "LLVM_PREFIX": str(llvm),
        "POCL_PATH_LLVM_SPIRV": str(llvm / "bin/llvm-spirv"),
        "POCL_VORTEX_BINTOOL": f"OBJCOPY={llvm}/bin/llvm-objcopy {overlay_dir}/sw/kernel/scripts/vxbin.py",
        "POCL_VORTEX_CFLAGS": vx_cflags,
        "POCL_VORTEX_LDFLAGS": vx_ldflags,
        "LD_LIBRARY_PATH": f"/usr/lib/x86_64-linux-gnu:{chip}/lib:{pocl}/lib:{vbuild}/sw/runtime:{llvm}/lib",
        "VORTEX_DRIVER": "rtlsim",
    })

    log_path = HERE / "session_logs" / f"session_{idx:02d}.log"
    rc = run_cmd([str(sdir / "native_nano"), str(img_bin)], cwd=sdir, env=run_env, log_path=log_path)
    if rc != 0:
        raise RuntimeError(f"session {idx} RTLSIM failed rc={rc}; see {log_path}")

    text = log_path.read_text(errors="replace")
    steps = []
    for m in re.finditer(r"^STUDENT_NATIVE_TOKEN step=(\d+) token=(\d+) hidden=([0-9a-f,]+) logits=([0-9a-f,]+)$", text, re.M):
        steps.append({
            "step": int(m[1]),
            "token": int(m[2]),
            "hidden": m[3].split(","),
            "logits": m[4].split(","),
        })
    comp = re.search(r"^STUDENT_NATIVE_GPU_COMPLETE count=(\d+) p1=(\d+) p2=(\d+) p3=(\d+)$", text, re.M)
    perf = re.search(r"^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$", text, re.M)
    faults = [int(x) for x in re.findall(r"^STUDENT_GPU_DEVICE_STATUS fault=(\d+) busy=0$", text, re.M)]
    if not comp or not perf:
        raise RuntimeError(f"session {idx} incomplete log: {log_path}")
    if faults and max(faults) != 0:
        raise RuntimeError(f"session {idx} unexpected bus fault={faults}")

    gen_tokens = [s["token"] for s in steps]
    tok_ok = gen_tokens == ref_tokens
    hid_ok = True
    log_ok = True
    if ref_steps is not None:
        hid_ok = len(steps) == len(ref_steps) and all(
            s["hidden"] == norm_hex(rs["final_hidden_bf16"]) for s, rs in zip(steps, ref_steps)
        )
        log_ok = len(steps) == len(ref_steps) and all(
            s["logits"] == norm_hex(rs["logits_bf16"]) for s, rs in zip(steps, ref_steps)
        )
    ok = tok_ok and hid_ok and log_ok
    return {
        "idx": idx,
        "question": question,
        "ok": ok,
        "tokens_match": tok_ok,
        "hidden_match": hid_ok,
        "logits_match": log_ok,
        "tokens": gen_tokens,
        "expected_tokens": ref_tokens,
        "p1_calls": int(comp[2]),
        "p2_calls": int(comp[3]),
        "p3_calls": int(comp[4]),
        "instrs": int(perf[1]),
        "cycles": int(perf[2]),
        "ipc": float(perf[3]),
        "device_fault": max(faults) if faults else 0,
        "elapsed_s": round(time.monotonic() - t0, 1),
        "image_sha256": sha256(img_bin),
        "log": str(log_path),
    }


def main() -> int:
    t0 = time.monotonic()
    HERE.mkdir(parents=True, exist_ok=True)
    (HERE / "session_logs").mkdir(exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)

    # Index all 12 selected-native-image directories by question string
    by_q: dict[str, Path] = {}
    for d in sorted(SELECTED_ROOT.iterdir()):
        m = json.loads((d / "manifest.json").read_text())
        img = (d / "image.bin").read_bytes()
        u_key = [k for k in m["segments"] if "user" in k][0]
        uoff = m["segments"][u_key]["offset"]
        ulen = m["segments"][u_key]["size"]
        q = img[uoff : uoff + ulen].rstrip(b"\x00").decode("utf-8")
        by_q[q] = d

    sess = json.loads(SESSIONS_JSON.read_text())["gpu"]["sessions"]
    tasks = []
    for row in sess:
        idx = int(row["index"])
        q = row["question"]
        idir = by_q[q]
        hg = json.loads((idir / "host-golden.json").read_text())
        assert hg["tokens"] == row["expected_tokens"], f"golden mismatch on {idx}"
        tasks.append((idx, q, idir, row["expected_tokens"], hg.get("steps")))

    # Add session 12: sqrt5 ("根号五等于几")
    sqrt5_cpu = json.loads(SQRT5_CPU_REF.read_text())
    tasks.append((12, "根号五等于几", SQRT5_IMG_DIR, sqrt5_cpu["tokens"], sqrt5_cpu["steps"]))

    print(f"Launching all {len(tasks)} Golden NanoChat GPU RTLSIM sessions in parallel...", flush=True)
    results = []
    with ThreadPoolExecutor(max_workers=13) as pool:
        futs = {pool.submit(run_one_session, *t): t[0] for t in tasks}
        for fut in as_completed(futs):
            res = fut.result()
            results.append(res)
            print(
                f"  SESSION idx={res['idx']:2d} ok={int(res['ok'])} p3_calls={res['p3_calls']:2d} "
                f"cycles={res['cycles']:,} instrs={res['instrs']:,} tokens={res['tokens']} "
                f"q={res['question']!r} ({res['elapsed_s']}s)",
                flush=True,
            )

    results.sort(key=lambda x: x["idx"])
    passed = sum(1 for r in results if r["ok"])
    total_cycles = sum(r["cycles"] for r in results)
    total_instrs = sum(r["instrs"] for r in results)
    summary = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "platform": "gpu",
        "backend": "vortex-3.0-rtlsim-fresh",
        "sessions": len(results),
        "passed": passed,
        "all_bitwise_parity": all(r["ok"] and r["tokens_match"] and r["hidden_match"] and r["logits_match"] for r in results),
        "total_cycles": total_cycles,
        "total_instrs": total_instrs,
        "overall_ipc": round(total_instrs / total_cycles, 4) if total_cycles else 0.0,
        "wall_seconds": round(time.monotonic() - t0, 1),
        "records": results,
    }
    (HERE / "golden_sessions_gpu_rtl.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")

    lines = []
    for r in results:
        tok_s = ",".join(str(x) for x in r["tokens"])
        lines.append(
            f"SESSION idx={r['idx']} ok={int(r['ok'])} p1={r['p1_calls']} p2={r['p2_calls']} p3={r['p3_calls']} "
            f"cycles={r['cycles']} instrs={r['instrs']} ipc={r['ipc']:.3f} fault={r['device_fault']} "
            f"tokens=[{tok_s}] question={r['question']}"
        )
    lines.append(
        f"GOLDEN_GPU_RTL_SUMMARY sessions={len(results)} passed={passed} "
        f"bitwise_parity={int(summary['all_bitwise_parity'])} "
        f"total_cycles={total_cycles} total_instrs={total_instrs} wall_s={summary['wall_seconds']}"
    )
    out_log = "\n".join(lines) + "\n"
    (HERE / "golden_sessions_gpu_rtl.log").write_text(out_log)
    print("\n" + out_log, flush=True)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
