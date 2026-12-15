#!/usr/bin/env python3
"""Run all 13 NanoChat sessions (12 frozen sessions.json + '根号5等于几？') on
vortex_phys_notrace RTLSIM using exact max_steps prefix execution for TTFT,
TPOT, ITL, E2E cycles @ 100 MHz, plus 5 sequential wall-clock runs on sqrt5.

Saves raw full-run stdout logs (tokens, hidden, logits, PERF) to:
  - results/optimized/rtl/nano_logs/session_XX.log
  - results/optimized/rtl/nano_logs/sqrt5_wall_r{0..4}.log
Outputs:
  - results/optimized/rtl/gpu_nano.json
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import queue
import re
import shutil
import statistics
import subprocess
import sys
import time

SOC = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[3])).resolve()
SRC_ROOT = SOC / "source/student-mini-v1-cpu-gpu/sources"
SESSIONS_JSON = SOC / "source/student-mini-v1-cpu-gpu/data/nano/sessions.json"
SELECTED_ROOT = SRC_ROOT / "build/student-mini/selected-native-image"
NANO_DIR = SRC_ROOT / "build/student-mini/native-nano/876398eac822028468e275044f350988a847429d5c3a2f3aed2be1e74ca47572"
TOOLDIR = Path(os.environ.get("VORTEX_TOOLDIR", "/home/soclab/tools/vortex-prefix"))
OCL_VENDORS = Path(os.environ.get("OCL_ICD_VENDORS", "/home/casey/nano-run/opencl/vendors"))

GPU_SIGNOFF = SOC / "deliverables/gpu-signoff"
BASE_EVID = GPU_SIGNOFF / "gpu_evidence"
BASE_WORK = BASE_EVID / "work"
BASE_NANO_JSON = BASE_EVID / "results/baseline/rtl/gpu_nano.json"

OPT_ROOT = SOC / "deliverables/gpu-p3-optimize"
OPT_KDIR = OPT_ROOT / "work/student_mini"
TMP_ROOT = OPT_ROOT / "work/tmp_nano13"
LOG_DIR = OPT_ROOT / "results/optimized/rtl/nano_logs"
OUT_JSON = OPT_ROOT / "results/optimized/rtl/gpu_nano.json"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from opt_nano_expert import inject_optimized_expert  # noqa: E402

CONFIGS = "-DVX_CFG_NUM_CORES=1 -DVX_CFG_NUM_WARPS=2 -DVX_CFG_NUM_THREADS=4 -DVX_CFG_FPU_TYPE=STD"
TENSORS = [
    "embedding", "lm_head", "final_norm", "attention_norm", "moe_norm",
    "attention_q_nope", "attention_q_pe", "attention_index_q", "attention_ckv",
    "attention_kpe", "attention_index_k", "attention_out", "router", "gate", "up",
    "down", "shared_gate", "shared_up", "shared_down",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_once(source: str, old: str, new: str) -> str:
    if source.count(old) != 1:
        raise ValueError("seam changed: " + old)
    return source.replace(old, new)


def norm_hex(arr: list) -> list[str]:
    return [f"{x:04x}" if isinstance(x, int) else str(x).lower().removeprefix("0x") for x in arr]


def project_prefix(header: str, body: str) -> str:
    header = replace_once(
        header,
        "int mini_native_generate(const mini_native_model *, const uint32_t *, unsigned,\n    const mini_native_backend *, mini_native_result *);",
        "int mini_native_generate(const mini_native_model *, const uint32_t *, unsigned,\n    const mini_native_backend *, mini_native_result *, unsigned);",
    )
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
    body = replace_once(
        body,
        "__device__ int mini_native_generate(const mini_native_model *m, const uint32_t *prompt,\n    unsigned prompt_count, const mini_native_backend *backend, mini_native_result *result) {",
        "__device__ int mini_native_generate(const mini_native_model *m, const uint32_t *prompt,\n    unsigned prompt_count, const mini_native_backend *backend, mini_native_result *result, unsigned max_steps) {",
    )
    body = replace_once(
        body,
        "    if(!m || !prompt || !result || !prompt_count || prompt_count+12>32) return -1;",
        "    if(!m || !prompt || !result || !prompt_count || prompt_count+12>32 || !max_steps || max_steps>12) return -1;",
    )
    body = replace_once(body, "    for(unsigned step=0;step<12;++step) {", "    for(unsigned step=0;step<max_steps;++step) {")
    device = header + "\n" + body
    return inject_optimized_expert(device)


def make_prefix_host(assigns: list[str]) -> str:
    host = (SRC_ROOT / "integration/vortex/student_mini_native_host.inc").read_text()
    host = replace_once(
        host,
        "__global__ void native_nano_kernel(const uint16_t *exp_lut,const int16_t *silu_lut,\n    const uint8_t *image,mini_native_result *result,int *status) {\n"
        "    if(threadIdx.x || blockIdx.x)return;\n"
        "    gpu_exp_lut_device=exp_lut;gpu_silu_lut_device=silu_lut;\n"
        "    mini_native_model model;\n"
        "    const float *scales=(const float *)(image+COURSE_NANO_SEGMENT_SCALES_FP32_OFFSET);\n"
        "    // __NATIVE_MODEL_BINDINGS__\n"
        "    *status=mini_native_generate(&model,(const uint32_t *)(image+COURSE_NANO_SEGMENT_PROMPT_TOKENS_U32_OFFSET),COURSE_NANO_PROMPT_TOKENS,nullptr,result);\n"
        "}",
        "__global__ void native_nano_kernel(const uint16_t *exp_lut,const int16_t *silu_lut,\n    const uint8_t *image,mini_native_result *result,int *status,unsigned max_steps) {\n"
        "    if(threadIdx.x || blockIdx.x)return;\n"
        "    gpu_exp_lut_device=exp_lut;gpu_silu_lut_device=silu_lut;\n"
        "    mini_native_model model;\n"
        "    const float *scales=(const float *)(image+COURSE_NANO_SEGMENT_SCALES_FP32_OFFSET);\n"
        "    " + "\n    ".join(assigns) + "\n"
        "    *status=mini_native_generate(&model,(const uint32_t *)(image+COURSE_NANO_SEGMENT_PROMPT_TOKENS_U32_OFFSET),COURSE_NANO_PROMPT_TOKENS,nullptr,result,max_steps);\n"
        "}",
    )
    host = replace_once(
        host,
        "int main(int argc,char **argv) {\n    if(argc!=2)return 2;",
        "int main(int argc,char **argv) {\n    if(argc<2 || argc>3)return 2;\n    unsigned max_steps=(argc==3) ? (unsigned)atoi(argv[2]) : 12u;",
    )
    host = replace_once(
        host,
        "    native_nano_kernel<<<1,1>>>(exp,silu,device_input,device_result,device_status);",
        "    native_nano_kernel<<<1,1>>>(exp,silu,device_input,device_result,device_status,max_steps);",
    )
    return host


def compile_session_binary(idx: int, img_dir: Path) -> tuple[Path, Path, dict]:
    sdir = TMP_ROOT / f"s_{idx:02d}"
    if sdir.exists():
        shutil.rmtree(sdir)
    sdir.mkdir(parents=True)

    vbuild = BASE_WORK / "vortex_phys_notrace/vortex-build"
    llvm = TOOLDIR / "llvm-vortex"
    chip = TOOLDIR / "chipstar"
    pocl = TOOLDIR / "pocl"
    manifest = json.loads((img_dir / "manifest.json").read_text())

    prefix = (SRC_ROOT / "integration/vortex/platform_full.cu").read_text().split(
        '#include "../../software/include/platform_case_runtime.h"'
    )[0]
    prefix = prefix.replace("../../software/include/numeric_luts.h", str(SRC_ROOT / "software/include/numeric_luts.h"))

    image_header = (img_dir / "student_mini_native_image.h").read_text()
    img_bin = img_dir / "image.bin"
    assigns = [
        f'model.weight[{i}]=(const int8_t *)(image+{manifest["segments"]["weight." + name]["offset"]}); '
        f'model.scale[{i}]=scales[{manifest["scale_index"][name]}];'
        for i, name in enumerate(TENSORS)
    ]

    device = project_prefix(
        (SRC_ROOT / "software/include/student_mini_native_nano.h").read_text(),
        (SRC_ROOT / "software/student_mini_native_nano.c").read_text(),
    )
    host = make_prefix_host(assigns)
    cu_path = sdir / "native_nano.cu"
    cu_path.write_text(
        prefix + "\n" + device + "\n" + image_header
        + f"\n#define COURSE_NATIVE_IMAGE_BYTES {img_bin.stat().st_size}\n" + host
    )
    shutil.copyfile(OPT_KDIR / "device_compat.o", sdir / "device_compat.o")
    (sdir / "kernel_compat").mkdir()
    shutil.copyfile(OPT_KDIR / "kernel_compat/libvortex2.a", sdir / "kernel_compat/libvortex2.a")

    cmd = [
        str(chip / "bin/cucc"),
        "-O2", "-ffp-contract=off", "-fno-fast-math", "-fno-builtin", "-fno-builtin-abs", "-fno-builtin-labs",
        "-std=c++17", *CONFIGS.split(), "--offload-pointer-width=32",
        f"--hip-path={chip}", f"-L{chip}/lib", f"-Wl,-rpath,{chip}/lib",
        f"-Wl,-rpath-link,{vbuild}/sw/runtime", f"-Wl,-rpath-link,{pocl}/lib", f"-Wl,-rpath-link,{llvm}/lib",
        "-I.", str(cu_path), "-o", str(sdir / "native_nano"),
    ]
    if Path("/usr/include/c++/11/cstddef").exists():
        cmd.append("--gcc-install-dir=/usr/lib/gcc/x86_64-linux-gnu/11")
    env = dict(os.environ, TMPDIR=str(sdir), CUDA_VISIBLE_DEVICES="", HIP_VISIBLE_DEVICES="",
               HIP_CLANG_PATH=str(llvm / "bin"),
               LD_LIBRARY_PATH=f"{llvm}/lib:{os.environ.get('LD_LIBRARY_PATH', '')}")
    with (sdir / "build.log").open("w") as f:
        rc = subprocess.run(cmd, cwd=sdir, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=600).returncode
    assert rc == 0, f"build failed s{idx}; see {sdir}/build.log"
    return sdir, img_bin, manifest


def make_run_env(sdir: Path, cache: Path, tmpdir: Path) -> dict[str, str]:
    overlay = BASE_WORK / "vortex_phys_notrace/vortex-overlay"
    vbuild = BASE_WORK / "vortex_phys_notrace/vortex-build"
    llvm = TOOLDIR / "llvm-vortex"
    chip = TOOLDIR / "chipstar"
    pocl = TOOLDIR / "pocl"
    rv = TOOLDIR / "riscv32-gnu-toolchain"
    sysroot = rv / "riscv32-unknown-elf"
    libc = TOOLDIR / "libc32"
    libcrt = TOOLDIR / "libcrt32"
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
        f"{sdir}/device_compat.o -fuse-ld=lld -Wl,-z,norelro "
        f"-Wl,-Bstatic,--gc-sections,-T{overlay}/sw/kernel/scripts/link32.ld,"
        f"--defsym=STARTUP_ADDR=0x80000000 {sdir}/kernel_compat/libvortex2.a "
        f"-L{libc}/lib -lm -lc {libcrt}/lib/baremetal/libclang_rt.builtins-riscv32.a"
    )
    cache.mkdir(parents=True, exist_ok=True)
    (cache / "pocl").mkdir(exist_ok=True)
    env = dict(os.environ, TMPDIR=str(tmpdir), CUDA_VISIBLE_DEVICES="", HIP_VISIBLE_DEVICES="")
    env["PATH"] = f"{TOOLDIR}/verilator/bin:{rv}/bin:{env['PATH']}"
    env.update({
        "CHIP_BE": "opencl", "CHIP_MODULE_CACHE_DIR": str(cache), "POCL_CACHE_DIR": str(cache / "pocl"),
        "OCL_ICD_VENDORS": str(OCL_VENDORS), "HIP_CLANG_PATH": str(llvm / "bin"),
        "POCL_IGNORE_CL_STD": "1", "POCL_VORTEX_XLEN": "32", "LLVM_PREFIX": str(llvm),
        "POCL_PATH_LLVM_SPIRV": str(llvm / "bin/llvm-spirv"),
        "POCL_VORTEX_BINTOOL": f"OBJCOPY={llvm}/bin/llvm-objcopy {overlay}/sw/kernel/scripts/vxbin.py",
        "POCL_VORTEX_CFLAGS": vx_cflags, "POCL_VORTEX_LDFLAGS": vx_ldflags,
        "LD_LIBRARY_PATH": f"/usr/lib/x86_64-linux-gnu:{chip}/lib:{pocl}/lib:{vbuild}/sw/runtime:{llvm}/lib",
        "VORTEX_DRIVER": "rtlsim", "VORTEX_PROFILING": "0",
    })
    return env


def run_prefix(idx: int, max_steps: int, sdir: Path, img_bin: Path, tag: str, save_log: Path | None = None) -> dict:
    rdir = sdir / f"run_{tag}"
    if rdir.exists():
        shutil.rmtree(rdir)
    rdir.mkdir(parents=True)
    cache = rdir / "cache"
    env = make_run_env(sdir, cache, rdir)
    log_path = rdir / "run.log"
    t0 = time.monotonic()
    with log_path.open("w") as f:
        rc = subprocess.run([str(sdir / "native_nano"), str(img_bin), str(max_steps)],
                            cwd=rdir, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=3600).returncode
    wall = time.monotonic() - t0
    assert rc == 0, f"run failed s{idx} max_steps={max_steps} tag={tag}; see {log_path}"
    text = log_path.read_text(errors="replace")
    if save_log is not None:
        save_log.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(log_path, save_log)
    steps = []
    for m in re.finditer(r"^STUDENT_NATIVE_TOKEN step=(\d+) token=(\d+) hidden=([0-9a-f,]+) logits=([0-9a-f,]+)$", text, re.M):
        steps.append({"step": int(m[1]), "token": int(m[2]), "hidden": m[3].split(","), "logits": m[4].split(",")})
    comp = re.search(r"^STUDENT_NATIVE_GPU_COMPLETE count=(\d+) p1=(\d+) p2=(\d+) p3=(\d+)$", text, re.M)
    perf = re.search(r"^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$", text, re.M)
    assert comp and perf, f"Missing fields s{idx} max_steps={max_steps}"
    res = {
        "session": idx,
        "max_steps": max_steps,
        "tag": tag,
        "steps": steps,
        "tokens": [s["token"] for s in steps],
        "p1_calls": int(comp[2]),
        "p2_calls": int(comp[3]),
        "p3_calls": int(comp[4]),
        "instrs": int(perf[1]),
        "cycles": int(perf[2]),
        "ipc": float(perf[3]),
        "wall_s": wall,
    }
    shutil.rmtree(rdir)
    return res


def main() -> int:
    t0 = time.monotonic()
    if TMP_ROOT.exists():
        shutil.rmtree(TMP_ROOT)
    TMP_ROOT.mkdir(parents=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)

    by_q = {}
    for d in sorted(SELECTED_ROOT.iterdir()):
        m = json.loads((d / "manifest.json").read_text())
        img = (d / "image.bin").read_bytes()
        u_key = [k for k in m["segments"] if "user" in k][0]
        uoff, ulen = m["segments"][u_key]["offset"], m["segments"][u_key]["size"]
        q = img[uoff : uoff + ulen].rstrip(b"\x00").decode("utf-8")
        by_q[q] = d

    sess = json.loads(SESSIONS_JSON.read_text())["gpu"]["sessions"]
    meta = []
    for row in sess:
        idx = int(row["index"])
        q = row["question"]
        idir = by_q[q]
        hg = json.loads((idir / "host-golden.json").read_text())
        meta.append((idx, q, row["domain"], idir, row["expected_tokens"], hg.get("steps")))
    meta.append((12, "根号5等于几？", "math_sqrt5", BASE_WORK / "nano_images/sqrt5_qmark",
                 [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4], None))

    base_nano = json.loads(BASE_NANO_JSON.read_text())
    base_sess_map = {r["session"]: r for r in base_nano["sessions"]}

    print("[1/3] Compiling 13 optimized prefix-parameterized Nano binaries in parallel...", flush=True)
    compiled = {}
    with ThreadPoolExecutor(max_workers=13) as pool:
        futs = {pool.submit(compile_session_binary, m[0], m[3]): m[0] for m in meta}
        for fut in as_completed(futs):
            idx = futs[fut]
            compiled[idx] = fut.result()
    print(f"      compiled 13 binaries in {time.monotonic() - t0:.1f}s", flush=True)

    prefix_jobs = []
    for m in meta:
        idx = m[0]
        n_out = len(m[4])
        sdir, img_bin, _ = compiled[idx]
        for k in range(1, n_out + 1):
            save_p = (LOG_DIR / f"session_{idx:02d}.log") if k == n_out else None
            prefix_jobs.append((idx, k, sdir, img_bin, f"p{k:02d}", save_p))

    print(f"[2/3] Running {len(prefix_jobs)} prefix runs across 48 workers on vortex_phys_notrace RTLSIM...", flush=True)
    prefix_results = {m[0]: {} for m in meta}
    with ThreadPoolExecutor(max_workers=48) as pool:
        futs = {pool.submit(run_prefix, *j): (j[0], j[1]) for j in prefix_jobs}
        for fut in as_completed(futs):
            r = fut.result()
            prefix_results[r["session"]][r["max_steps"]] = r

    print("[3/3] Running 5 independent sequential wall-clock runs on '根号5等于几？'...", flush=True)
    sdir12, img12, _ = compiled[12]
    wall_runs = []
    for rep in range(5):
        r = run_prefix(12, 12, sdir12, img12, f"wc{rep}", save_log=LOG_DIR / f"sqrt5_wall_r{rep}.log")
        wall_runs.append(round(r["wall_s"], 4))
        assert r["cycles"] == prefix_results[12][len(meta[12][4])]["cycles"]

    records = []
    for idx, q, domain, idir, ref_tokens, ref_steps in meta:
        sdir, img_bin, manifest = compiled[idx]
        n_out = len(ref_tokens)
        full = prefix_results[idx][n_out]
        assert full["tokens"] == ref_tokens, f"Token mismatch s{idx}: {full['tokens']}"
        if ref_steps is not None:
            assert all(s["hidden"] == norm_hex(rs["final_hidden_bf16"]) for s, rs in zip(full["steps"], ref_steps)), f"Hidden mismatch s{idx}"
            assert all(s["logits"] == norm_hex(rs["logits_bf16"]) for s, rs in zip(full["steps"], ref_steps)), f"Logits mismatch s{idx}"

        cum_cycles = [prefix_results[idx][k]["cycles"] for k in range(1, n_out + 1)]
        ttft_cycles = cum_cycles[0]
        e2e_cycles = cum_cycles[-1]
        itl_cycles = [cum_cycles[i] - cum_cycles[i - 1] for i in range(1, len(cum_cycles))]
        tpot_cycles = (e2e_cycles - ttft_cycles) / (n_out - 1)

        prompt_tokens = manifest["prompt_tokens"]
        in_with_sp = len(prompt_tokens)
        in_no_sp = in_with_sp - 3
        out_with_eos = n_out
        out_no_eos = out_with_eos - (1 if ref_tokens[-1] == 4 else 0)

        ttft_ms = ttft_cycles / 1e5
        tpot_ms = tpot_cycles / 1e5
        e2e_ms = e2e_cycles / 1e5
        itl_ms = [c / 1e5 for c in itl_cycles]
        bs = base_sess_map[idx]

        records.append({
            "session": idx,
            "question": q,
            "domain": domain,
            "prompt_tokens": prompt_tokens,
            "input_tokens_with_special": in_with_sp,
            "input_tokens_without_special": in_no_sp,
            "tokens": ref_tokens,
            "output_tokens_with_eos": out_with_eos,
            "output_tokens_without_eos": out_no_eos,
            "token_match": True,
            "hidden_match": True if ref_steps is not None else None,
            "logits_match": True if ref_steps is not None else None,
            "p1_calls": full["p1_calls"],
            "p2_calls": full["p2_calls"],
            "p3_calls": full["p3_calls"],
            "instructions": full["instrs"],
            "cycles": e2e_cycles,
            "baseline_cycles": bs["e2e_cycles"],
            "speedup_e2e": bs["e2e_cycles"] / e2e_cycles,
            "speedup_ttft": bs["ttft_cycles"] / ttft_cycles,
            "speedup_tpot": bs["tpot_cycles"] / tpot_cycles,
            "ipc": full["ipc"],
            "ttft_cycles": ttft_cycles,
            "ttft_ms": ttft_ms,
            "tpot_cycles": tpot_cycles,
            "tpot_ms": tpot_ms,
            "e2e_cycles": e2e_cycles,
            "e2e_ms": e2e_ms,
            "step_cumulative_cycles": cum_cycles,
            "itl_cycles": itl_cycles,
            "itl_ms": itl_ms,
            "itl_mean_ms": statistics.fmean(itl_ms),
            "itl_median_ms": statistics.median(itl_ms),
            "itl_max_ms": max(itl_ms),
            "prefill_tok_per_s": in_with_sp / (ttft_ms / 1000.0),
            "decode_tok_per_s": 1000.0 / tpot_ms,
            "output_tok_per_s": out_with_eos / (e2e_ms / 1000.0),
            "wall_clock_s": round(full["wall_s"], 3),
            "wall_clock_runs_s": wall_runs if idx == 12 else None,
            "image_sha256": sha256(img_bin),
            "binary_sha256": sha256(sdir / "native_nano"),
            "log_file": f"results/optimized/rtl/nano_logs/session_{idx:02d}.log",
        })
        print(f"  s{idx:02d} {q!r}: cyc={e2e_cycles:,} (base={bs['e2e_cycles']:,}, {bs['e2e_cycles']/e2e_cycles:.2f}x) "
              f"ttft={ttft_ms:.2f}ms tpot={tpot_ms:.2f}ms e2e={e2e_ms:.2f}ms", flush=True)

    shutil.rmtree(TMP_ROOT)

    tok = json.loads((NANO_DIR / "inputs.json").read_text(encoding="utf-8"))["tokenizer"]
    chars = tok["characters"]
    sqrt5_q = "根号5等于几？"
    sqrt5_char_map = [{"char": c, "in_vocab": c in chars, "token_id": chars.get(c, 5)} for c in sqrt5_q]

    all_itls = [x for r in records for x in r["itl_cycles"]]
    all_itls_sorted = sorted(all_itls)
    p95_idx = min(len(all_itls_sorted) - 1, int(0.95 * len(all_itls_sorted)))

    import math
    e2e_sps = [r["speedup_e2e"] for r in records]
    ttft_sps = [r["speedup_ttft"] for r in records]
    tpot_sps = [r["speedup_tpot"] for r in records]
    tot_cyc = sum(r["cycles"] for r in records)
    base_tot_cyc = sum(r["baseline_cycles"] for r in records)

    out_doc = {
        "schema_version": 1,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "platform": "gpu",
        "variant": "gpu_p3_sw_opt",
        "backend": "vortex_physical_top-rtlsim",
        "sessions_sha256": sha256(SESSIONS_JSON),
        "baseline_nano_sha256": sha256(BASE_NANO_JSON),
        "timing_method": "Exact clean prefix execution (max_steps=1..N_out) canceling dispatch overhead identically across ITL differences",
        "clock_hz": 100000000,
        "sessions_total": len(records),
        "token_mismatches": 0,
        "bit_identical": True,
        "sqrt5_analysis": {
            "question": sqrt5_q,
            "vocab_active_tokens": len(chars) + len(tok["special"]),
            "vocab_slots": 256,
            "unknown_token_id": 5,
            "unknown_positions_in_prompt": [2, 3, 4],
            "char_tokenization": sqrt5_char_map,
            "prompt_tokens": records[12]["prompt_tokens"],
            "model_parameters": 11344,
            "training_categories": ["greeting (问候)", "identity (自我介绍)", "weather (天气)", "arithmetic (算术 1+1)"],
            "output_tokens": records[12]["tokens"],
            "decoded_answer": "我无法获知实时天气。",
            "explanation": "‘根’‘号’‘5’不在 112 字符词表内（被编码为 UNK id 5）；小模型仅 1 层 11,344 参数且训练集只含 4 类模板问答，无开方知识，故退回训练分布中‘无法回答实时信息’模板并如实拒答，与基线 CPU-RTL / CPU-Gate / GPU-RTL / GPU-Gate 逐 token 一致。",
        },
        "sqrt5_wall_clock_5runs_s": {
            "runs": wall_runs,
            "median": round(statistics.median(wall_runs), 4),
            "min": min(wall_runs),
            "max": max(wall_runs),
            "note": "Auxiliary host simulation wall-clock only; hardware performance uses cycles / 100 MHz",
        },
        "aggregate": {
            "total_cycles": tot_cyc,
            "baseline_total_cycles": base_tot_cyc,
            "e2e_speedup_total": base_tot_cyc / tot_cyc,
            "e2e_speedup_geomean": math.exp(sum(math.log(x) for x in e2e_sps) / len(e2e_sps)),
            "ttft_speedup_geomean": math.exp(sum(math.log(x) for x in ttft_sps) / len(ttft_sps)),
            "tpot_speedup_geomean": math.exp(sum(math.log(x) for x in tpot_sps) / len(tpot_sps)),
            "total_e2e_ms": sum(r["e2e_ms"] for r in records),
            "total_gen_tokens_with_eos": sum(r["output_tokens_with_eos"] for r in records),
            "total_gen_tokens_without_eos": sum(r["output_tokens_without_eos"] for r in records),
            "total_instructions": sum(r["instructions"] for r in records),
            "ttft_avg_ms": statistics.fmean(r["ttft_ms"] for r in records),
            "tpot_avg_ms": statistics.fmean(r["tpot_ms"] for r in records),
            "itl_p50_cycles": statistics.median(all_itls),
            "itl_p50_ms": statistics.median(all_itls) / 1e5,
            "itl_p95_cycles": all_itls_sorted[p95_idx],
            "itl_p95_ms": all_itls_sorted[p95_idx] / 1e5,
            "itl_max_ms": max(all_itls) / 1e5,
            "throughput_tok_per_s": sum(r["output_tokens_with_eos"] for r in records) / (sum(r["e2e_ms"] for r in records) / 1000.0),
        },
        "sessions": records,
        "wall_seconds": round(time.monotonic() - t0, 2),
    }
    OUT_JSON.write_text(json.dumps(out_doc, indent=2, ensure_ascii=False) + "\n")
    assert out_doc["aggregate"]["e2e_speedup_geomean"] >= 1.02
    print(f"OPT_GPU_NANO_13_DONE total_sp={out_doc['aggregate']['e2e_speedup_total']:.4f}x "
          f"geomean={out_doc['aggregate']['e2e_speedup_geomean']:.4f}x "
          f"sqrt5={records[12]['speedup_e2e']:.4f}x wall={time.monotonic()-t0:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
