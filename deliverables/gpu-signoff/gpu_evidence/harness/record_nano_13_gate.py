#!/usr/bin/env python3
"""Record 13 NanoChat sessions on vortex_phys_trace RTLSIM and replay each through the
GPU gate netlist (gatesim_nosaif_readfirst) for per-cycle output verification.

Produces a NEW file results/baseline/gate/gpu_nano_13.json — does NOT touch the
existing gpu_nano_sqrt5.json or any other GPU product.

Flow per session:
  1. compile a traced native_nano binary (vortex_phys_trace build) from the session image
  2. run full generation on RTLSIM -> port-trace.txt
  3. gatesim_nosaif_readfirst gatesim_program/program.txt saifmap.txt port-trace.txt out -> gatesim.json
  4. assert mismatched_cycles == 0 (gate netlist equivalent to RTL)
"""
from __future__ import annotations
import json, os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

SOC = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[4])).resolve()
SRC_ROOT = SOC / "source/student-mini-v1-cpu-gpu/sources"
sys.path.insert(0, str(SRC_ROOT))
from scripts.student_mini_gate_power import reset_release_cycle, trace_layout, write_qualifiers, gpu_rule  # noqa: E402
SESSIONS_JSON = SOC / "source/student-mini-v1-cpu-gpu/data/nano/sessions.json"
SELECTED_ROOT = SRC_ROOT / "build/student-mini/selected-native-image"
TOOLDIR = Path(os.environ.get("VORTEX_TOOLDIR", "/home/soclab/tools/vortex-prefix"))
OCL_VENDORS = Path(os.environ.get("OCL_ICD_VENDORS", "/home/casey/nano-run/opencl/vendors"))

DELIV = SOC / "deliverables/gpu-signoff"
EVID = DELIV / "gpu_evidence"
WORK = EVID / "work"
TMP_ROOT = EVID / "tmp/nano_13_gate"
GATESIM = EVID / "harness/gatesim_nosaif_readfirst"
GSPROG = EVID / "harness/gatesim_program/program.txt"
GSMAP = EVID / "harness/gatesim_program/saifmap.txt"
OUT_JSON = EVID / "results/baseline/gate/gpu_nano_13.json"

CONFIGS = "-DVX_CFG_NUM_CORES=1 -DVX_CFG_NUM_WARPS=2 -DVX_CFG_NUM_THREADS=4 -DVX_CFG_FPU_TYPE=STD"
TENSORS = ["embedding","lm_head","final_norm","attention_norm","moe_norm",
    "attention_q_nope","attention_q_pe","attention_index_q","attention_ckv","attention_kpe",
    "attention_index_k","attention_out","router","gate","up","down","shared_gate","shared_up","shared_down"]


def replace_once(s, old, new):
    if s.count(old) != 1: raise ValueError("seam changed: " + old)
    return s.replace(old, new, 1)


def project(header, body):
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


def run_cmd(cmd, cwd, env, log_path, timeout=7200):
    with log_path.open("w") as f:
        return subprocess.run(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=timeout).returncode


def find_images():
    by_q = {}
    for d in sorted(SELECTED_ROOT.iterdir()):
        m = json.loads((d / "manifest.json").read_text())
        img = (d / "image.bin").read_bytes()
        u_key = [k for k in m["segments"] if "user" in k][0]
        uoff, ulen = m["segments"][u_key]["offset"], m["segments"][u_key]["size"]
        q = img[uoff:uoff+ulen].rstrip(b"\x00").decode("utf-8")
        by_q[q] = d
    sess = json.loads(SESSIONS_JSON.read_text())["gpu"]["sessions"]
    meta = []
    for row in sess:
        idx = int(row["index"])
        q = row["question"]
        if q not in by_q: raise ValueError(f"no image for session {idx}: {q}")
        meta.append({"idx": idx, "q": q, "domain": row["domain"], "img_dir": by_q[q], "expected": row["expected_tokens"]})
    meta.append({"idx": 12, "q": "根号5等于几？", "domain": "math_sqrt5",
                 "img_dir": WORK / "nano_images/sqrt5_qmark", "expected": [67,69,84,97,90,56,71,51,82,8,4]})
    return meta


def compile_one(m):
    idx, img_dir = m["idx"], m["img_dir"]
    sdir = TMP_ROOT / f"s_{idx:02d}"
    if sdir.exists(): shutil.rmtree(sdir)
    sdir.mkdir(parents=True)
    overlay = WORK / "vortex_phys_trace/vortex-overlay"
    vbuild = WORK / "vortex_phys_trace/vortex-build"
    kcompat = WORK / "student_mini"
    manifest = json.loads((img_dir / "manifest.json").read_text())
    prefix = (SRC_ROOT / "integration/vortex/platform_full.cu").read_text().split('#include "../../software/include/platform_case_runtime.h"')[0]
    prefix = prefix.replace("../../software/include/numeric_luts.h", str(SRC_ROOT / "software/include/numeric_luts.h"))
    device = project((SRC_ROOT / "software/include/student_mini_native_nano.h").read_text(),
                     (SRC_ROOT / "software/student_mini_native_nano.c").read_text())
    image_header = (img_dir / "student_mini_native_image.h").read_text()
    img_bin = img_dir / "image.bin"
    assigns = [f'model.weight[{i}]=(const int8_t *)(image+{manifest["segments"]["weight."+name]["offset"]}); model.scale[{i}]=scales[{manifest["scale_index"][name]}];'
               for i, name in enumerate(TENSORS)]
    host = (SRC_ROOT / "integration/vortex/student_mini_native_host.inc").read_text()
    host = replace_once(host, "// __NATIVE_MODEL_BINDINGS__", "\n    ".join(assigns))
    (sdir / "native_nano.cu").write_text(prefix + "\n" + device + "\n" + image_header + f"\n#define COURSE_NATIVE_IMAGE_BYTES {img_bin.stat().st_size}\n" + host)
    shutil.copyfile(SRC_ROOT / "integration/vortex/device_compat.cc", sdir / "device_compat.cc")
    (sdir / "common.h").write_text(f"// Nano session {idx} {m['q']} trace.\n")
    (sdir / "kernel_compat").mkdir()
    shutil.copyfile(kcompat / "device_compat.o", sdir / "device_compat.o")
    shutil.copyfile(kcompat / "kernel_compat/libvortex2.a", sdir / "kernel_compat/libvortex2.a")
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
    (sdir / "Makefile").write_text(makefile)
    rv = TOOLDIR / "riscv32-gnu-toolchain"
    env = dict(os.environ, TMPDIR=str(EVID / "tmp"), CUDA_VISIBLE_DEVICES="", HIP_VISIBLE_DEVICES="")
    env["PATH"] = f"{TOOLDIR}/verilator/bin:{rv}/bin:{env['PATH']}"
    rc = run_cmd(["make", "-j4", "native_nano"], cwd=sdir, env=env, log_path=sdir / "build.log", timeout=600)
    if rc != 0: raise RuntimeError(f"build failed s{idx} rc={rc}; see {sdir}/build.log")
    return sdir, img_bin


def run_trace(m, sdir, img_bin):
    idx = m["idx"]
    rdir = sdir / "run"
    if rdir.exists(): shutil.rmtree(rdir)
    rdir.mkdir()
    cache = sdir / "cache"; cache.mkdir(exist_ok=True)
    llvm = TOOLDIR / "llvm-vortex"; chip = TOOLDIR / "chipstar"; pocl = TOOLDIR / "pocl"
    rv = TOOLDIR / "riscv32-gnu-toolchain"; sysroot = rv / "riscv32-unknown-elf"
    libc = TOOLDIR / "libc32"; libcrt = TOOLDIR / "libcrt32"
    env = dict(os.environ, TMPDIR=str(EVID / "tmp"), CUDA_VISIBLE_DEVICES="", HIP_VISIBLE_DEVICES="")
    env["PATH"] = f"{TOOLDIR}/verilator/bin:{rv}/bin:{env['PATH']}"
    vx_cflags = (f"-O2 -ffp-contract=off -I{WORK}/vortex_phys_trace/vortex-build/sw -mllvm -vortex-branch-divergence=0 "
                 f"--target=riscv32-unknown-elf -O3 -mcmodel=medany --sysroot={sysroot} --gcc-toolchain={rv} "
                 f"-fno-rtti -fno-exceptions -nostartfiles -nostdlib -fdata-sections -ffunction-sections "
                 f"-I{WORK}/vortex_phys_trace/vortex-build/sw -I{WORK}/vortex_phys_trace/vortex-build/hw "
                 f"-I{WORK}/vortex_phys_trace/vortex-overlay/sw/kernel/include -DVX_CFG_XLEN=32 -DVX_CFG_XLEN_32 "
                 f"-DNDEBUG -D__VORTEX__ -Xclang -target-feature -Xclang +xvortex -Xclang -target-feature -Xclang +zicond "
                 f"-mllvm -disable-loop-idiom-all -march=rv32imaf -mabi=ilp32f")
    vx_ldflags = (f"{sdir}/device_compat.o -fuse-ld=lld -Wl,-z,norelro "
                  f"-Wl,-Bstatic,--gc-sections,-T{WORK}/vortex_phys_trace/vortex-overlay/sw/kernel/scripts/link32.ld,"
                  f"--defsym=STARTUP_ADDR=0x80000000 {sdir}/kernel_compat/libvortex2.a "
                  f"-L{libc}/lib -lm -lc {libcrt}/lib/baremetal/libclang_rt.builtins-riscv32.a")
    env.update({"CHIP_BE":"opencl","CHIP_MODULE_CACHE_DIR":str(cache),"POCL_CACHE_DIR":str(cache/"pocl"),
        "OCL_ICD_VENDORS":str(OCL_VENDORS),"HIP_CLANG_PATH":str(llvm/"bin"),"POCL_IGNORE_CL_STD":"1",
        "POCL_VORTEX_XLEN":"32","LLVM_PREFIX":str(llvm),
        "POCL_PATH_LLVM_SPIRV":str(llvm/"bin"/"llvm-spirv"),
        "POCL_VORTEX_BINTOOL":f"OBJCOPY={llvm}/bin/llvm-objcopy {WORK}/vortex_phys_trace/vortex-overlay/sw/kernel/scripts/vxbin.py",
        "POCL_VORTEX_CFLAGS":vx_cflags,"POCL_VORTEX_LDFLAGS":vx_ldflags,
        "LD_LIBRARY_PATH":f"/usr/lib/x86_64-linux-gnu:{chip}/lib:{pocl}/lib:{WORK}/vortex_phys_trace/vortex-build/sw/runtime:{llvm}/lib",
        "VORTEX_DRIVER":"rtlsim","VORTEX_PROFILING":"0"})
    t0 = time.monotonic()
    rc = run_cmd([str(sdir / "native_nano"), str(img_bin)], cwd=rdir, env=env, log_path=rdir / "rtl_trace.log", timeout=7200)
    wall = time.monotonic() - t0
    if rc != 0: raise RuntimeError(f"rtlsim failed s{idx} rc={rc}; see {rdir}/rtl_trace.log")
    text = (rdir / "rtl_trace.log").read_text(errors="replace")
    tokens = [int(x[1]) for x in re.finditer(r"^STUDENT_NATIVE_TOKEN step=\d+ token=(\d+) ", text, re.M)]
    perf = re.search(r"^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$", text, re.M)
    trace = rdir / "port-trace.txt"
    if not trace.exists(): raise RuntimeError(f"no port-trace.txt s{idx}")
    return {"idx": idx, "tokens": tokens, "instrs": int(perf[1]) if perf else 0,
            "cycles": int(perf[2]) if perf else 0, "ipc": float(perf[3]) if perf else 0,
            "wall_s": round(wall, 1), "trace": str(trace), "rdir": str(rdir)}


def replay_gate(m, info):
    idx = m["idx"]
    gdir = TMP_ROOT / f"gate_{idx:02d}"
    if gdir.exists(): shutil.rmtree(gdir)
    gdir.mkdir(parents=True)
    trace = Path(info["trace"])
    begin = reset_release_cycle(trace, "rst_ni")
    qual = gdir / "qualify.txt"
    write_qualifiers(qual, trace_layout(trace), gpu_rule)
    cmd = [str(GATESIM), str(GSPROG), str(GSMAP), str(trace), str(gdir),
           "--begin", str(begin), "--qualify", str(qual),
           "--check-from", str(begin), "--mismatch-log", "200"]
    t0 = time.monotonic()
    with (gdir / "gatesim.log").open("w") as f:
        rc = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, timeout=7200).returncode
    wall = time.monotonic() - t0
    gj_path = gdir / "gatesim.json"
    if not gj_path.exists():
        raise RuntimeError(f"gatesim produced no json s{idx} rc={rc}; see {gdir}/gatesim.log")
    gj = json.loads(gj_path.read_text())
    gj["wall_s"] = round(wall, 1)
    gj["begin_cycle"] = begin
    return gj


def reconstruct_trace(m):
    """Rebuild trace info from an existing recorded run (skip RTLSIM)."""
    idx = m["idx"]
    sdir = TMP_ROOT / f"s_{idx:02d}"
    rdir = sdir / "run"
    trace = rdir / "port-trace.txt"
    if not trace.exists(): raise FileNotFoundError(f"no existing trace s{idx}: {trace}")
    text = (rdir / "rtl_trace.log").read_text(errors="replace")
    tokens = [int(x[1]) for x in re.finditer(r"^STUDENT_NATIVE_TOKEN step=\d+ token=(\d+) ", text, re.M)]
    perf = re.search(r"^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$", text, re.M)
    return {"idx": idx, "tokens": tokens, "instrs": int(perf[1]) if perf else 0,
            "cycles": int(perf[2]) if perf else 0, "ipc": float(perf[3]) if perf else 0,
            "wall_s": 0.0, "trace": str(trace), "rdir": str(rdir)}


def main():
    t0 = time.monotonic()
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    meta = find_images()
    reuse = all((TMP_ROOT / f"s_{m['idx']:02d}" / "run" / "port-trace.txt").exists() for m in meta)
    if reuse:
        print("[reuse] all 13 traces already recorded; skipping compile + RTLSIM", flush=True)
        traces = {m["idx"]: reconstruct_trace(m) for m in meta}
    else:
        if TMP_ROOT.exists(): shutil.rmtree(TMP_ROOT)
        TMP_ROOT.mkdir(parents=True)
        print(f"[1/4] {len(meta)} sessions; compiling traced binaries (13 parallel)...", flush=True)
        compiled = {}
        with ThreadPoolExecutor(max_workers=13) as pool:
            futs = {pool.submit(compile_one, m): m["idx"] for m in meta}
            for fut in as_completed(futs):
                idx = futs[fut]
                sdir, img_bin = fut.result()
                compiled[idx] = (sdir, img_bin)
                print(f"      compiled s{idx}", flush=True)
        print(f"      compile done in {time.monotonic()-t0:.1f}s", flush=True)

        print("[2/4] Recording 13 port-traces on vortex_phys_trace RTLSIM (4 parallel)...", flush=True)
        traces = {}
        with ThreadPoolExecutor(max_workers=4) as pool:
            futs = {pool.submit(run_trace, m, *compiled[m["idx"]]): m["idx"] for m in meta}
            for fut in as_completed(futs):
                idx = futs[fut]
                info = fut.result()
                traces[idx] = info
                print(f"      s{idx}: cyc={info['cycles']:,} tok={info['tokens'][:4]}... wall={info['wall_s']}s", flush=True)
        print(f"      traces done in {time.monotonic()-t0:.1f}s", flush=True)

    print("[3/4] Replaying 13 traces through gatesim_nosaif_readfirst (13 parallel)...", flush=True)
    gates = {}
    with ThreadPoolExecutor(max_workers=13) as pool:
        futs = {pool.submit(replay_gate, m, traces[m["idx"]]): m["idx"] for m in meta}
        for fut in as_completed(futs):
            idx = futs[fut]
            gj = fut.result()
            gates[idx] = gj
            mm = gj.get("mismatched_cycles", -1)
            print(f"      s{idx}: checked={gj.get('checked_cycles',0):,} mismatch={mm} wall={gj['wall_s']}s", flush=True)
    print(f"      gate replay done in {time.monotonic()-t0:.1f}s", flush=True)

    print("[4/4] Packaging gpu_nano_13.json...", flush=True)
    sessions = []
    all_ok = True
    for m in sorted(meta, key=lambda x: x["idx"]):
        idx = m["idx"]
        info = traces[idx]; gj = gates[idx]
        ok = (gj.get("mismatched_cycles") == 0 and gj.get("races", 0) == 0)
        all_ok = all_ok and ok
        sessions.append({
            "session": idx, "question": m["q"], "domain": m["domain"],
            "expected_tokens": m["expected"], "actual_tokens": info["tokens"],
            "token_match": info["tokens"] == m["expected"],
            "rtl_cycles": info["cycles"], "rtl_instrs": info["instrs"], "rtl_ipc": info["ipc"],
            "rtl_wall_s": info["wall_s"],
            "gate_checked_cycles": gj.get("checked_cycles", 0),
            "gate_mismatched_cycles": gj.get("mismatched_cycles", -1),
            "gate_races": gj.get("races", 0),
            "gate_macro_read_write_conflicts": gj.get("macro_read_write_conflicts", 0),
            "gate_engine": "gatesim_nosaif_readfirst (read-first negedge OpenRAM port order matching RTL)",
            "gate_pass": ok,
        })
    out = {
        "schema_version": 1, "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "platform": "gpu",
        "description": "13 NanoChat sessions (12 sessions.json + sqrt5) gate-level per-cycle replay on gpu_vortex_pincmp_final.v via gatesim_nosaif_readfirst; 0 mismatch = gate netlist cycle-equivalent to RTL.",
        "top_module": "vortex_physical_top",
        "netlist": "deliverables/gpu-signoff/build/gpu_vortex_pincmp_final.v",
        "gatesim_program": "deliverables/gpu-signoff/gpu_evidence/harness/gatesim_program/{program.txt,saifmap.txt}",
        "engine": "gatesim_nosaif_readfirst",
        "sessions_total": len(sessions), "all_pass": all_ok,
        "total_gate_checked_cycles": sum(s["gate_checked_cycles"] for s in sessions),
        "total_gate_mismatched_cycles": sum(s["gate_mismatched_cycles"] for s in sessions),
        "sessions": sessions,
        "note": "This file is NEW; the existing gpu_nano_sqrt5.json (sqrt5-only, run_a write-first + run_b read-first) is retained unchanged. This file extends gate replay coverage to all 13 sessions using the read-first engine that matches RTL OpenRAM behavioral semantics.",
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(f"\nDONE {time.monotonic()-t0:.1f}s: {len(sessions)} sessions, all_pass={all_ok}, "
          f"total checked={out['total_gate_checked_cycles']:,}, total mismatch={out['total_gate_mismatched_cycles']}")
    print(f"wrote {OUT_JSON}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
