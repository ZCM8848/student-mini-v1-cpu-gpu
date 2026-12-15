#!/usr/bin/env python3
"""Record all 13 optimized NanoChat sessions on vortex_phys_trace RTLSIM and replay each
through the unmodified GPU post-route gate netlist (gatesim_nosaif_readfirst) for
per-cycle output verification.

Saves raw RTL + gatesim logs to results/optimized/gate/nano_logs/ and deletes
bulky port-trace.txt files immediately after replay passes.

Outputs:
  - results/optimized/gate/gpu_nano_13.json
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

SOC = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[3])).resolve()
SRC_ROOT = SOC / "source/student-mini-v1-cpu-gpu/sources"
SESSIONS_JSON = SOC / "source/student-mini-v1-cpu-gpu/data/nano/sessions.json"
SELECTED_ROOT = SRC_ROOT / "build/student-mini/selected-native-image"
TOOLDIR = Path(os.environ.get("VORTEX_TOOLDIR", "/home/soclab/tools/vortex-prefix"))
OCL_VENDORS = Path(os.environ.get("OCL_ICD_VENDORS", "/home/casey/nano-run/opencl/vendors"))

GPU_SIGNOFF = SOC / "deliverables/gpu-signoff"
BASE_EVID = GPU_SIGNOFF / "gpu_evidence"
BASE_WORK = BASE_EVID / "work"
GATESIM = BASE_EVID / "harness/gatesim_nosaif_readfirst"
GSPROG = BASE_EVID / "harness/gatesim_program/program.txt"
GSMAP = BASE_EVID / "harness/gatesim_program/saifmap.txt"
NETLIST_PATH = GPU_SIGNOFF / "build/gpu_vortex_pincmp_final.v"

OPT_ROOT = SOC / "deliverables/gpu-p3-optimize"
OPT_KDIR = OPT_ROOT / "work/student_mini"
TMP_ROOT = OPT_ROOT / "work/tmp_nano_13_gate"
LOG_DIR = OPT_ROOT / "results/optimized/gate/nano_logs"
OUT_JSON = OPT_ROOT / "results/optimized/gate/gpu_nano_13.json"

sys.path.insert(0, str(SRC_ROOT))
from scripts.student_mini_gate_power import reset_release_cycle, trace_layout, write_qualifiers, gpu_rule  # noqa: E402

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


def replace_once(s: str, old: str, new: str) -> str:
    if s.count(old) != 1:
        raise ValueError("seam changed: " + old)
    return s.replace(old, new, 1)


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
    return inject_optimized_expert(header + "\n" + body)


def find_images() -> list[dict]:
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
        meta.append({"idx": idx, "q": q, "domain": row["domain"], "img_dir": by_q[q], "expected": row["expected_tokens"]})
    meta.append({"idx": 12, "q": "根号5等于几？", "domain": "math_sqrt5",
                 "img_dir": BASE_WORK / "nano_images/sqrt5_qmark", "expected": [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]})
    return meta


def compile_one(m: dict) -> tuple[Path, Path]:
    idx, img_dir = m["idx"], m["img_dir"]
    sdir = TMP_ROOT / f"s_{idx:02d}"
    if sdir.exists():
        shutil.rmtree(sdir)
    sdir.mkdir(parents=True)
    vbuild = BASE_WORK / "vortex_phys_trace/vortex-build"
    llvm = TOOLDIR / "llvm-vortex"
    chip = TOOLDIR / "chipstar"
    pocl = TOOLDIR / "pocl"
    manifest = json.loads((img_dir / "manifest.json").read_text())
    prefix = (SRC_ROOT / "integration/vortex/platform_full.cu").read_text().split(
        '#include "../../software/include/platform_case_runtime.h"'
    )[0]
    prefix = prefix.replace("../../software/include/numeric_luts.h", str(SRC_ROOT / "software/include/numeric_luts.h"))
    device = project((SRC_ROOT / "software/include/student_mini_native_nano.h").read_text(),
                     (SRC_ROOT / "software/student_mini_native_nano.c").read_text())
    image_header = (img_dir / "student_mini_native_image.h").read_text()
    img_bin = img_dir / "image.bin"
    assigns = [
        f'model.weight[{i}]=(const int8_t *)(image+{manifest["segments"]["weight." + name]["offset"]}); '
        f'model.scale[{i}]=scales[{manifest["scale_index"][name]}];'
        for i, name in enumerate(TENSORS)
    ]
    host = (SRC_ROOT / "integration/vortex/student_mini_native_host.inc").read_text()
    host = replace_once(host, "// __NATIVE_MODEL_BINDINGS__", "\n    ".join(assigns))
    cu_path = sdir / "native_nano.cu"
    cu_path.write_text(prefix + "\n" + device + "\n" + image_header + f"\n#define COURSE_NATIVE_IMAGE_BYTES {img_bin.stat().st_size}\n" + host)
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
    return sdir, img_bin


def run_trace_and_gate(m: dict, sdir: Path, img_bin: Path) -> tuple[dict, dict]:
    idx = m["idx"]
    rdir = sdir / "run"
    if rdir.exists():
        shutil.rmtree(rdir)
    rdir.mkdir()
    cache = sdir / "cache"
    cache.mkdir(exist_ok=True)
    (cache / "pocl").mkdir(exist_ok=True)

    overlay = BASE_WORK / "vortex_phys_trace/vortex-overlay"
    vbuild = BASE_WORK / "vortex_phys_trace/vortex-build"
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
    env = dict(os.environ, TMPDIR=str(rdir), CUDA_VISIBLE_DEVICES="", HIP_VISIBLE_DEVICES="")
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
    t0 = time.monotonic()
    rtl_log = rdir / "rtl_trace.log"
    with rtl_log.open("w") as f:
        rc = subprocess.run([str(sdir / "native_nano"), str(img_bin)], cwd=rdir, env=env,
                            stdout=f, stderr=subprocess.STDOUT, timeout=7200).returncode
    rtl_wall = time.monotonic() - t0
    assert rc == 0, f"rtlsim failed s{idx} rc={rc}; see {rtl_log}"
    text = rtl_log.read_text(errors="replace")
    shutil.copyfile(rtl_log, LOG_DIR / f"session_{idx:02d}_rtl.log")
    tokens = [int(x[1]) for x in re.finditer(r"^STUDENT_NATIVE_TOKEN step=\d+ token=(\d+) ", text, re.M)]
    perf = re.search(r"^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$", text, re.M)
    trace = rdir / "port-trace.txt"
    assert trace.is_file(), f"no port-trace.txt s{idx}"
    assert tokens == m["expected"], f"Token mismatch s{idx}: {tokens} != {m['expected']}"

    gdir = rdir / "gate"
    gdir.mkdir()
    begin = reset_release_cycle(trace, "rst_ni")
    qual = gdir / "qualify.txt"
    write_qualifiers(qual, trace_layout(trace), gpu_rule)
    cmd = [
        str(GATESIM), str(GSPROG), str(GSMAP), str(trace), str(gdir),
        "--begin", str(begin), "--qualify", str(qual), "--check-from", str(begin), "--mismatch-log", "200",
    ]
    tg0 = time.monotonic()
    with (gdir / "gatesim.log").open("w") as f:
        rc_gs = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, timeout=7200).returncode
    gate_wall = time.monotonic() - tg0
    gj = json.loads((gdir / "gatesim.json").read_text())
    shutil.copyfile(gdir / "gatesim.log", LOG_DIR / f"session_{idx:02d}_gatesim.log")
    shutil.copyfile(gdir / "gatesim.json", LOG_DIR / f"session_{idx:02d}_gatesim.json")
    assert rc_gs == 0 and gj["mismatched_cycles"] == 0 and gj["races"] == 0, f"Gate mismatch s{idx}: {gj}"

    info = {
        "idx": idx, "tokens": tokens,
        "instrs": int(perf[1]), "cycles": int(perf[2]), "ipc": float(perf[3]),
        "wall_s": round(rtl_wall, 1),
        "image_sha256": sha256(img_bin),
        "binary_sha256": sha256(sdir / "native_nano"),
    }
    gj["wall_s"] = round(gate_wall, 1)
    gj["begin_cycle"] = begin
    # Delete bulky port-trace.txt immediately
    shutil.rmtree(rdir)
    return info, gj


def main() -> int:
    t0 = time.monotonic()
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    if TMP_ROOT.exists():
        shutil.rmtree(TMP_ROOT)
    TMP_ROOT.mkdir(parents=True)

    meta = find_images()
    print(f"[1/2] Compiling 13 traced optimized Nano binaries (13 parallel)...", flush=True)
    compiled = {}
    with ThreadPoolExecutor(max_workers=13) as pool:
        futs = {pool.submit(compile_one, m): m["idx"] for m in meta}
        for fut in as_completed(futs):
            idx = futs[fut]
            compiled[idx] = fut.result()
    print(f"      compile done in {time.monotonic()-t0:.1f}s", flush=True)

    print("[2/2] Running 13 traced RTLSIM + gatesim_nosaif_readfirst replays (13 parallel)...", flush=True)
    results = {}
    with ThreadPoolExecutor(max_workers=13) as pool:
        futs = {pool.submit(run_trace_and_gate, m, *compiled[m["idx"]]): m["idx"] for m in meta}
        for fut in as_completed(futs):
            idx = futs[fut]
            results[idx] = fut.result()
            info, gj = results[idx]
            print(f"      s{idx:02d}: rtl_cyc={info['cycles']:,} gate_checked={gj['checked_cycles']:,} "
                  f"mismatch={gj['mismatched_cycles']} gate_wall={gj['wall_s']}s", flush=True)

    shutil.rmtree(TMP_ROOT)

    sessions = []
    all_ok = True
    for m in sorted(meta, key=lambda x: x["idx"]):
        idx = m["idx"]
        info, gj = results[idx]
        ok = (gj["mismatched_cycles"] == 0 and gj["races"] == 0 and info["tokens"] == m["expected"])
        all_ok = all_ok and ok
        sessions.append({
            "session": idx,
            "question": m["q"],
            "domain": m["domain"],
            "expected_tokens": m["expected"],
            "actual_tokens": info["tokens"],
            "token_match": info["tokens"] == m["expected"],
            "rtl_cycles": info["cycles"],
            "rtl_instrs": info["instrs"],
            "rtl_ipc": info["ipc"],
            "rtl_wall_s": info["wall_s"],
            "gate_checked_cycles": gj["checked_cycles"],
            "gate_mismatched_cycles": gj["mismatched_cycles"],
            "gate_races": gj["races"],
            "gate_macro_read_write_conflicts": gj["macro_read_write_conflicts"],
            "gate_engine": "gatesim_nosaif_readfirst",
            "gate_pass": ok,
            "image_sha256": info["image_sha256"],
            "binary_sha256": info["binary_sha256"],
            "rtl_log": f"results/optimized/gate/nano_logs/session_{idx:02d}_rtl.log",
            "gatesim_json": f"results/optimized/gate/nano_logs/session_{idx:02d}_gatesim.json",
        })

    out = {
        "schema_version": 1,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "platform": "gpu",
        "variant": "gpu_p3_sw_opt",
        "description": "13 optimized NanoChat sessions (12 sessions.json + sqrt5) gate-level per-cycle replay on unmodified gpu_vortex_pincmp_final.v via gatesim_nosaif_readfirst.",
        "top_module": "vortex_physical_top",
        "netlist_path": str(NETLIST_PATH),
        "netlist_sha256": sha256(NETLIST_PATH),
        "sessions_sha256": sha256(SESSIONS_JSON),
        "engine": "gatesim_nosaif_readfirst",
        "sessions_total": len(sessions),
        "all_pass": all_ok,
        "total_gate_checked_cycles": sum(s["gate_checked_cycles"] for s in sessions),
        "total_gate_mismatched_cycles": sum(s["gate_mismatched_cycles"] for s in sessions),
        "total_gate_races": sum(s["gate_races"] for s in sessions),
        "sessions": sessions,
        "wall_seconds": round(time.monotonic() - t0, 2),
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    assert all_ok
    print(f"OPT_GPU_NANO_13_GATE_DONE 13/13 PASS checked={out['total_gate_checked_cycles']:,} "
          f"mismatch=0 wall={time.monotonic()-t0:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
