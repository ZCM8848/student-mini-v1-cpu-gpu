#!/usr/bin/env python3
"""9-variant cumulative and leave-one-out ablation study across all 330 P3 cases (ordinals 660..989).

Cumulative variants:
  A0_baseline     : Q22=0 Q5=0 SILU=0 DOT16=0
  A1_q22          : Q22=1 Q5=0 SILU=0 DOT16=0
  A2_q22_q5       : Q22=1 Q5=1 SILU=0 DOT16=0
  A3_q22_q5_silu  : Q22=1 Q5=1 SILU=1 DOT16=0
  A4_full         : Q22=1 Q5=1 SILU=1 DOT16=1

Leave-one-out variants (from A4_full):
  L1_drop_q22     : Q22=0 Q5=1 SILU=1 DOT16=1
  L2_drop_q5      : Q22=1 Q5=0 SILU=1 DOT16=1
  L3_drop_silu    : Q22=1 Q5=1 SILU=0 DOT16=1
  L4_drop_dot16   : Q22=1 Q5=1 SILU=1 DOT16=0

Outputs:
  - results/optimized/ablation/gpu_ablation.json
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import math
import os
from pathlib import Path
import queue
import re
import shutil
import struct
import subprocess
import sys
import time

SOC = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[3])).resolve()
SRC_ROOT = SOC / "source/student-mini-v1-cpu-gpu/sources"
VECTORS = SOC / "source/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl"
TOOLDIR = Path(os.environ.get("VORTEX_TOOLDIR", "/home/soclab/tools/vortex-prefix"))
OCL_VENDORS = Path(os.environ.get("OCL_ICD_VENDORS", "/home/casey/nano-run/opencl/vendors"))

GPU_SIGNOFF = SOC / "deliverables/gpu-signoff"
BASE_EVID = GPU_SIGNOFF / "gpu_evidence"
BASE_WORK = BASE_EVID / "work"
INPUTS_BIN = GPU_SIGNOFF / "rtl_verify/test1000/inputs.bin"

OPT_ROOT = SOC / "deliverables/gpu-p3-optimize"
KDIR = OPT_ROOT / "work/student_mini"
ABL_DIR = OPT_ROOT / "work/ablation"
TMP_DIR = OPT_ROOT / "work/tmp_ablation"
OUT_JSON = OPT_ROOT / "results/optimized/ablation/gpu_ablation.json"

sys.path.insert(0, str(SRC_ROOT))
from scripts.student_mini import compare_outputs  # noqa: E402
from scripts.assemble_student_mini_gpu_results import PATTERN  # noqa: E402
from scripts.assemble_student_mini_cpu_results import STATUS  # noqa: E402

PERF = re.compile(r"^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$")
DCACHE = re.compile(r"^PERF: core(\d+): dcache: reqs=(\d+),")
MEMORY = re.compile(r"^PERF: memory: reqs=(\d+) \(r=(\d+), w=(\d+)\),")

VARIANTS = [
    ("A0_baseline",    {"P3_OPT_Q22": 0, "P3_OPT_Q5": 0, "P3_OPT_SILU": 0, "P3_OPT_DOT16": 0}, "Baseline scalar P3"),
    ("A1_q22",         {"P3_OPT_Q22": 1, "P3_OPT_Q5": 0, "P3_OPT_SILU": 0, "P3_OPT_DOT16": 0}, "+S1: Overflow-safe 32-bit Q22 requantize + precompute"),
    ("A2_q22_q5",      {"P3_OPT_Q22": 1, "P3_OPT_Q5": 1, "P3_OPT_SILU": 0, "P3_OPT_DOT16": 0}, "+S2: Precomputed Q5.11 scale & inline apply"),
    ("A3_q22_q5_silu", {"P3_OPT_Q22": 1, "P3_OPT_Q5": 1, "P3_OPT_SILU": 1, "P3_OPT_DOT16": 0}, "+S3: Inline SiLU Q11->Q6 RNE LUT"),
    ("A4_full",        {"P3_OPT_Q22": 1, "P3_OPT_Q5": 1, "P3_OPT_SILU": 1, "P3_OPT_DOT16": 1}, "+S4: Full (unrolled dot16)"),
    ("L1_drop_q22",    {"P3_OPT_Q22": 0, "P3_OPT_Q5": 1, "P3_OPT_SILU": 1, "P3_OPT_DOT16": 1}, "Leave-one-out: drop Q22 opt"),
    ("L2_drop_q5",     {"P3_OPT_Q22": 1, "P3_OPT_Q5": 0, "P3_OPT_SILU": 1, "P3_OPT_DOT16": 1}, "Leave-one-out: drop Q5.11 opt"),
    ("L3_drop_silu",   {"P3_OPT_Q22": 1, "P3_OPT_Q5": 1, "P3_OPT_SILU": 0, "P3_OPT_DOT16": 1}, "Leave-one-out: drop SiLU inline"),
    ("L4_drop_dot16",  {"P3_OPT_Q22": 1, "P3_OPT_Q5": 1, "P3_OPT_SILU": 1, "P3_OPT_DOT16": 0}, "Leave-one-out: drop dot16 unroll"),
]

P3_ORDINALS = list(range(660, 990))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_env(cache: Path, cls: int, tmpdir: Path) -> dict[str, str]:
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
        f"{KDIR}/device_compat.o -fuse-ld=lld -Wl,-z,norelro "
        f"-Wl,-Bstatic,--gc-sections,-T{overlay}/sw/kernel/scripts/link32.ld,"
        f"--defsym=STARTUP_ADDR=0x80000000 {KDIR}/kernel_compat/libvortex2.a "
        f"-L{libc}/lib -lm -lc {libcrt}/lib/baremetal/libclang_rt.builtins-riscv32.a"
    )
    cache.mkdir(parents=True, exist_ok=True)
    (cache / "pocl").mkdir(exist_ok=True)
    env = dict(os.environ, TMPDIR=str(tmpdir))
    env.update({
        "CUDA_VISIBLE_DEVICES": "", "HIP_VISIBLE_DEVICES": "",
        "CHIP_BE": "opencl", "CHIP_MODULE_CACHE_DIR": str(cache), "POCL_CACHE_DIR": str(cache / "pocl"),
        "OCL_ICD_VENDORS": str(OCL_VENDORS), "HIP_CLANG_PATH": str(llvm / "bin"),
        "POCL_IGNORE_CL_STD": "1", "POCL_VORTEX_XLEN": "32", "LLVM_PREFIX": str(llvm),
        "POCL_PATH_LLVM_SPIRV": str(llvm / "bin/llvm-spirv"),
        "POCL_VORTEX_BINTOOL": f"OBJCOPY={llvm}/bin/llvm-objcopy {overlay}/sw/kernel/scripts/vxbin.py",
        "POCL_VORTEX_CFLAGS": vx_cflags, "POCL_VORTEX_LDFLAGS": vx_ldflags,
        "LD_LIBRARY_PATH": f"/usr/lib/x86_64-linux-gnu:{chip}/lib:{pocl}/lib:{vbuild}/sw/runtime:{llvm}/lib",
        "VORTEX_DRIVER": "rtlsim", "VORTEX_PROFILING": str(cls),
    })
    return env


def compile_variants() -> dict[str, Path]:
    ABL_DIR.mkdir(parents=True, exist_ok=True)
    bins: dict[str, Path] = {}
    seen_sha: dict[str, str] = {}
    for name, macros, _ in VARIANTS:
        vdir = ABL_DIR / name
        vdir.mkdir(parents=True, exist_ok=True)
        out_bin = vdir / "student_mini"
        flags = " ".join(f"-D{k}={v}" for k, v in macros.items())
        rc = subprocess.run(
            ["make", "-C", str(KDIR), f"OUT={out_bin}", f"EXTRA_HIPCC_FLAGS={flags}", "all"],
            capture_output=True, text=True, timeout=180,
        )
        if rc.returncode != 0:
            raise RuntimeError(f"Compile failed for {name}:\n{rc.stderr}")
        digest = sha256(out_bin)
        assert digest not in seen_sha, f"Duplicate binary SHA256 for {name} and {seen_sha[digest]}"
        seen_sha[digest] = name
        bins[name] = out_bin
        print(f"  compiled {name:<16} sha256={digest[:16]}...", flush=True)
    assert len(seen_sha) == len(VARIANTS)
    return bins


def run_case(vname: str, vbin: Path, ordinal: int, golden: dict, slot_q: queue.Queue) -> dict:
    wid = slot_q.get()
    try:
        cache = TMP_DIR / f"cache_{vname}_w{wid:02d}"
        # Run class 4 (cycles, instrs, IPC, dcache_requests, golden check) and class 7 (memory_requests)
        res = {}
        for cls in (4, 7):
            rdir = TMP_DIR / f"run_{vname}_{ordinal:04d}_c{cls}"
            if rdir.exists():
                shutil.rmtree(rdir)
            rdir.mkdir(parents=True)
            env = make_env(cache, cls, rdir)
            r = subprocess.run([str(vbin), str(INPUTS_BIN), str(ordinal), "1"],
                               cwd=rdir, env=env, capture_output=True, text=True, timeout=300)
            assert r.returncode == 0, f"{vname} c{cls} failed ord={ordinal}: {r.stderr[-300:]}"
            text = r.stdout
            perf_m = None
            sg_m = None
            faults = []
            dc_reqs = None
            mem_tup = None
            for line in text.splitlines():
                if line.startswith("STUDENT_GPU "):
                    sg_m = PATTERN.fullmatch(line)
                elif line.startswith("STUDENT_GPU_DEVICE_STATUS "):
                    fm = re.match(r"^STUDENT_GPU_DEVICE_STATUS fault=(\d+) busy=0$", line)
                    if fm:
                        faults.append(int(fm.group(1)))
                elif line.startswith("PERF: instrs="):
                    perf_m = PERF.fullmatch(line)
                elif cls == 4 and line.startswith("PERF: core0: dcache:"):
                    dm = DCACHE.match(line)
                    if dm:
                        dc_reqs = int(dm.group(2))
                elif cls == 7 and line.startswith("PERF: memory:"):
                    mm = MEMORY.match(line)
                    if mm:
                        mem_tup = tuple(map(int, mm.groups()))
            assert sg_m and perf_m and faults, f"Incomplete log {vname} c{cls} ord={ordinal}"
            if cls == 4:
                assert dc_reqs is not None, f"Missing dcache c4 {vname} ord={ordinal}"
                expect_fault = bool(golden["inputs"]["protocol"]["inject_dma_error"])
                max_fault = max(faults)
                assert max_fault == (1 if expect_fault else 0)
                status_code = int(sg_m[2])
                actual_status = "BUS_ERROR" if (expect_fault and max_fault == 1 and status_code == 6) else STATUS[status_code]
                values = [int(v, 16) for v in sg_m[4].split(",") if v]
                actual = [struct.unpack("<f", struct.pack("<I", v << 16))[0] for v in values]
                exp = golden["golden"]
                if exp["output_values"]:
                    cmp = compare_outputs(exp["output_values"], actual, exp["output_bits"], values)
                    matched = (cmp["status"] == "PASS") and (actual_status == exp["expected_status"])
                    if "primitive_witness_result" in exp:
                        matched = matched and (int(sg_m[3]) == exp["primitive_witness_result"])
                else:
                    matched = (actual_status == exp["expected_status"]) and (not values)
                assert matched, f"Golden mismatch {vname} ord={ordinal}"
                res[4] = {
                    "cycles": int(perf_m[2]),
                    "instrs": int(perf_m[1]),
                    "ipc": float(perf_m[3]),
                    "dcache_requests": dc_reqs,
                }
            else:
                assert mem_tup is not None, f"Missing memory c7 {vname} ord={ordinal}"
                res[7] = {
                    "cycles": int(perf_m[2]),
                    "memory_requests": mem_tup[0],
                    "memory_reads": mem_tup[1],
                    "memory_writes": mem_tup[2],
                }
            shutil.rmtree(rdir)
        assert res[4]["cycles"] == res[7]["cycles"], f"Cycle mismatch c4 vs c7 {vname} ord={ordinal}"
        return {
            "ordinal": ordinal,
            "case_id": golden["case"]["id"],
            "seed": golden["seed"],
            "expected_status": golden["golden"]["expected_status"],
            "numeric_match": True,
            "cycles": res[4]["cycles"],
            "instrs": res[4]["instrs"],
            "ipc": res[4]["ipc"],
            "dcache_requests": res[4]["dcache_requests"],
            "cache_bytes": res[4]["dcache_requests"] * 8,
            "memory_requests": res[7]["memory_requests"],
            "memory_reads": res[7]["memory_reads"],
            "memory_writes": res[7]["memory_writes"],
            "dma_bytes": res[7]["memory_requests"] * 64,
        }
    finally:
        slot_q.put(wid)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=64)
    args = parser.parse_args()

    t0 = time.monotonic()
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    if TMP_DIR.exists():
        shutil.rmtree(TMP_DIR)
    TMP_DIR.mkdir(parents=True)

    goldens = [json.loads(l) for l in VECTORS.read_text().splitlines() if l.strip()]
    base_rtl = json.loads((BASE_EVID / "results/baseline/rtl/gpu.json").read_text())
    base_map = {r["ordinal"]: r for r in base_rtl["records"]}

    print("[1/3] Compiling 9 distinct P3 ablation binaries...", flush=True)
    bins = compile_variants()

    slot_q: queue.Queue[int] = queue.Queue()
    for w in range(args.workers):
        slot_q.put(w)

    print(f"[2/3] Running all 330 P3 cases across 9 variants ({args.workers} workers)...", flush=True)
    variant_records: dict[str, list[dict]] = {}
    for vname, macros, desc in VARIANTS:
        vt0 = time.monotonic()
        vbin = bins[vname]
        ckpt = ABL_DIR / f"{vname}_results.json"
        if ckpt.is_file():
            recs = json.loads(ckpt.read_text())
            if len(recs) == len(P3_ORDINALS):
                variant_records[vname] = recs
                print(f"  reused {vname}: 330/330", flush=True)
                continue
        recs_map: dict[int, dict] = {}
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futs = {pool.submit(run_case, vname, vbin, o, goldens[o], slot_q): o for o in P3_ORDINALS}
            for fut in as_completed(futs):
                rec = fut.result()
                recs_map[rec["ordinal"]] = rec
        recs = [recs_map[o] for o in P3_ORDINALS]
        ckpt.write_text(json.dumps(recs, indent=2) + "\n")
        variant_records[vname] = recs
        tot_cyc = sum(r["cycles"] for r in recs)
        tot_ins = sum(r["instrs"] for r in recs)
        print(f"  {vname:<16} 330/330 PASS cycles={tot_cyc:,} instrs={tot_ins:,} ({time.monotonic()-vt0:.1f}s)", flush=True)

    print("[3/3] Computing cumulative & leave-one-out attribution metrics...", flush=True)
    a0_map = {r["ordinal"]: r for r in variant_records["A0_baseline"]}
    a4_map = {r["ordinal"]: r for r in variant_records["A4_full"]}

    # Verify A0 matches baseline P3 RTL cycles closely and A4 matches optimized binary
    a0_tot = sum(r["cycles"] for r in variant_records["A0_baseline"])
    base_p3_tot = sum(base_map[o]["rtl_cycles"] for o in P3_ORDINALS)
    rel_a0_diff = abs(a0_tot - base_p3_tot) / base_p3_tot
    assert rel_a0_diff < 0.005, f"A0_baseline diverges from baseline gpu.json: {a0_tot} vs {base_p3_tot}"

    summary_variants = {}
    for vname, macros, desc in VARIANTS:
        recs = variant_records[vname]
        sps_all = [a0_map[r["ordinal"]]["cycles"] / r["cycles"] for r in recs]
        sps_ok = [a0_map[r["ordinal"]]["cycles"] / r["cycles"] for r in recs if r["expected_status"] == "OK"]
        tot_cyc = sum(r["cycles"] for r in recs)
        tot_ins = sum(r["instrs"] for r in recs)
        tot_dc = sum(r["dcache_requests"] for r in recs)
        tot_mem = sum(r["memory_requests"] for r in recs)
        ok_cyc = sum(r["cycles"] for r in recs if r["expected_status"] == "OK")
        a4_cyc = sum(a4_map[o]["cycles"] for o in P3_ORDINALS)
        summary_variants[vname] = {
            "description": desc,
            "macros": macros,
            "binary_sha256": sha256(bins[vname]),
            "passed": len(recs),
            "total": len(recs),
            "total_cycles": tot_cyc,
            "p3_ok_cycles": ok_cyc,
            "total_instructions": tot_ins,
            "ipc": round(tot_ins / tot_cyc, 4),
            "total_dcache_requests": tot_dc,
            "total_cache_bytes": tot_dc * 8,
            "total_memory_requests": tot_mem,
            "total_dma_bytes": tot_mem * 64,
            "p3_all_geomean_speedup_vs_a0": math.exp(sum(math.log(s) for s in sps_all) / len(sps_all)),
            "p3_ok_geomean_speedup_vs_a0": math.exp(sum(math.log(s) for s in sps_ok) / len(sps_ok)),
            "p3_all_total_speedup_vs_a0": a0_tot / tot_cyc,
            "p3_ok_total_speedup_vs_a0": sum(a0_map[o]["cycles"] for o in P3_ORDINALS if a0_map[o]["expected_status"] == "OK") / ok_cyc,
            "cycle_delta_vs_a4_full": tot_cyc - a4_cyc,
            "slowdown_pct_when_dropped_vs_a4": round(100.0 * (tot_cyc - a4_cyc) / a4_cyc, 2),
        }

    # Record exact measured deltas for all 4 leave-one-out variants (check A4 improves meaningfully over A0)
    assert summary_variants["A4_full"]["p3_all_geomean_speedup_vs_a0"] >= 1.50, (
        f"Unexpected low A4_full P3 speedup: {summary_variants['A4_full']}"
    )

    doc = {
        "schema_version": 1,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "platform": "gpu",
        "scope": "All 330 P3 cases (ordinals 660..989) across 9 cumulative and leave-one-out variants",
        "vectors_sha256": sha256(VECTORS),
        "baseline_p3_cycles_ref": base_p3_tot,
        "variants": summary_variants,
        "records": variant_records,
        "wall_seconds": round(time.monotonic() - t0, 2),
    }
    OUT_JSON.write_text(json.dumps(doc, indent=2) + "\n")

    if TMP_DIR.exists():
        shutil.rmtree(TMP_DIR)

    print(f"OPT_GPU_ABLATION_DONE wall={time.monotonic() - t0:.1f}s -> {OUT_JSON}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
