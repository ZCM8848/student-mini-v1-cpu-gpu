#!/usr/bin/env python3
"""Run all 1,000 optimized GPU cases through:
  1. Traced physical-top Vortex RTLSIM (vortex_phys_trace) + full post-route
     gate netlist replay (gatesim_nosaif_readfirst on gpu_vortex_pincmp_final.v);
  2. Non-traced MPM classes 4 & 7 (DCache & memory traffic counters);
  3. Golden bit-exact & status verification + baseline speedup/regression assembly.

Outputs:
  - results/optimized/rtl/gpu.json
  - results/optimized/gate/gpu.json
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
import statistics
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
BASE_RTL_JSON = BASE_EVID / "results/baseline/rtl/gpu.json"
BASE_GATE_JSON = BASE_EVID / "results/baseline/gate/gpu.json"
INPUTS_BIN = GPU_SIGNOFF / "rtl_verify/test1000/inputs.bin"
GATESIM = BASE_EVID / "harness/gatesim_nosaif_readfirst"
GSPROG = BASE_EVID / "harness/gatesim_program/program.txt"
GSMAP = BASE_EVID / "harness/gatesim_program/saifmap.txt"
NETLIST_PATH = GPU_SIGNOFF / "build/gpu_vortex_pincmp_final.v"

OPT_ROOT = SOC / "deliverables/gpu-p3-optimize"
OPT_BIN = OPT_ROOT / "work/student_mini/student_mini"
OPT_KDIR = OPT_ROOT / "work/student_mini"
CASE_DIR = OPT_ROOT / "work/case_results"
MPM_DIR = OPT_ROOT / "work/mpm_results"
TMP_ROOT = OPT_ROOT / "work/tmp_1000"
TMP_MPM = OPT_ROOT / "work/tmp_mpm"
CACHE_ROOT = OPT_ROOT / "work/tmp_caches_1000"

OUT_RTL_JSON = OPT_ROOT / "results/optimized/rtl/gpu.json"
OUT_GATE_JSON = OPT_ROOT / "results/optimized/gate/gpu.json"

sys.path.insert(0, str(SRC_ROOT))
from scripts.student_mini import compare_outputs  # noqa: E402
from scripts.assemble_student_mini_gpu_results import PATTERN  # noqa: E402
from scripts.assemble_student_mini_cpu_results import STATUS  # noqa: E402
from scripts.student_mini_gate_power import reset_release_cycle, write_qualifiers, gpu_rule  # noqa: E402

PERF = re.compile(r"^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$")
DCACHE = re.compile(r"^PERF: core(\d+): dcache: reqs=(\d+),")
MEMORY = re.compile(r"^PERF: memory: reqs=(\d+) \(r=(\d+), w=(\d+)\),")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_env(variant: str, cache: Path, cls: int, tmpdir: Path) -> dict[str, str]:
    overlay = BASE_WORK / variant / "vortex-overlay"
    vbuild = BASE_WORK / variant / "vortex-build"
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
        f"{OPT_KDIR}/device_compat.o -fuse-ld=lld -Wl,-z,norelro "
        f"-Wl,-Bstatic,--gc-sections,-T{overlay}/sw/kernel/scripts/link32.ld,"
        f"--defsym=STARTUP_ADDR=0x80000000 {OPT_KDIR}/kernel_compat/libvortex2.a "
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


def run_one_gate_case(ordinal: int, golden: dict, shared_qual: Path, slot_q: queue.Queue) -> dict:
    ckpt = CASE_DIR / f"ord_{ordinal:04d}.json"
    if ckpt.is_file():
        data = json.loads(ckpt.read_text())
        if data.get("numeric_match") is True and data.get("gate_mismatches") == 0 and data.get("gate_races") == 0:
            return data

    wid = slot_q.get()
    try:
        rdir = TMP_ROOT / f"ord_{ordinal:04d}"
        if rdir.exists():
            shutil.rmtree(rdir)
        rdir.mkdir(parents=True)
        cache = CACHE_ROOT / f"trace_w{wid:02d}"
        env = make_env("vortex_phys_trace", cache, 0, rdir)

        t_rtl0 = time.monotonic()
        rtl_log = rdir / "rtl.log"
        with rtl_log.open("w") as f:
            rc = subprocess.run([str(OPT_BIN), str(INPUTS_BIN), str(ordinal), "1"],
                                cwd=rdir, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=600).returncode
        t_rtl = time.monotonic() - t_rtl0
        assert rc == 0, f"RTL failed on ord={ordinal}"
        text = rtl_log.read_text(errors="replace")
        faults = [int(x) for x in re.findall(r"^STUDENT_GPU_DEVICE_STATUS fault=(\d+) busy=0$", text, re.M)]
        perf_m = re.search(r"^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$", text, re.M)
        m = None
        for line in text.splitlines():
            if line.startswith("STUDENT_GPU "):
                m = PATTERN.fullmatch(line)
        assert m and perf_m and faults, f"Incomplete RTL log ord={ordinal}"
        expect_fault = bool(golden["inputs"]["protocol"]["inject_dma_error"])
        max_fault = max(faults)
        assert max_fault == (1 if expect_fault else 0), f"Fault mismatch ord={ordinal}"
        status_code = int(m[2])
        actual_status = "BUS_ERROR" if (expect_fault and max_fault == 1 and status_code == 6) else STATUS[status_code]
        values = [int(v, 16) for v in m[4].split(",") if v]
        actual = [struct.unpack("<f", struct.pack("<I", v << 16))[0] for v in values]
        selected = [int(v) for v in m[5].split(",") if v]

        exp = golden["golden"]
        if exp["output_values"]:
            cmp = compare_outputs(exp["output_values"], actual, exp["output_bits"], values)
            matched = (cmp["status"] == "PASS") and (actual_status == exp["expected_status"])
            if golden["case"]["operator"] == "p1":
                matched = matched and (selected == [t for ids in exp["selected_token_ids"] for t in ids])
            if "primitive_witness_result" in exp:
                matched = matched and (int(m[3]) == exp["primitive_witness_result"])
        else:
            matched = (actual_status == exp["expected_status"]) and (not values)
        assert matched, f"Numeric/status mismatch ord={ordinal}: got={actual_status} exp={exp['expected_status']}"

        trace = rdir / "port-trace.txt"
        assert trace.is_file(), f"Missing port-trace.txt ord={ordinal}"
        begin = reset_release_cycle(trace, "rst_ni")
        gs_out = rdir / "gs_out"
        gs_out.mkdir()
        t_gs0 = time.monotonic()
        cmd = [
            str(GATESIM), str(GSPROG), str(GSMAP), str(trace), str(gs_out),
            "--begin", str(begin), "--qualify", str(shared_qual),
            "--check-from", str(begin), "--mismatch-log", "200",
        ]
        with (gs_out / "gatesim.log").open("w") as f:
            rc_gs = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, timeout=3600).returncode
        t_gs = time.monotonic() - t_gs0
        gs_json = json.loads((gs_out / "gatesim.json").read_text())
        assert rc_gs == 0 and gs_json["mismatched_cycles"] == 0 and gs_json["races"] == 0, (
            f"Gate mismatch ord={ordinal}: {gs_json}"
        )
        win = gs_json["windows"][0]

        rec = {
            "ordinal": ordinal,
            "case_id": golden["case"]["id"],
            "operator": golden["case"]["operator"],
            "seed": golden["seed"],
            "actual_status": actual_status,
            "numeric_match": True,
            "device_fault": max_fault,
            "rtl_cycles": int(perf_m[2]),
            "rtl_instrs": int(perf_m[1]),
            "gate_engine": "gatesim_nosaif_readfirst",
            "gate_total_cycles": gs_json["cycles"],
            "gate_checked_cycles": gs_json["checked_cycles"],
            "gate_mismatches": gs_json["mismatched_cycles"],
            "gate_races": gs_json["races"],
            "begin_cycle": win["begin_cycle"],
            "end_cycle": win["end_cycle"],
            "macro_read_write_conflicts": gs_json["macro_read_write_conflicts"],
            "rtl_wall_s": round(t_rtl, 3),
            "gate_wall_s": round(t_gs, 3),
        }
        ckpt.write_text(json.dumps(rec) + "\n")
        shutil.rmtree(rdir)
        return rec
    finally:
        slot_q.put(wid)


def run_one_mpm(ordinal: int, slot_q: queue.Queue) -> dict:
    ckpt = MPM_DIR / f"mpm_{ordinal:04d}.json"
    if ckpt.is_file():
        return json.loads(ckpt.read_text())

    wid = slot_q.get()
    try:
        cache = CACHE_ROOT / f"notrace_w{wid:02d}"
        results = {}
        for cls in (4, 7):
            rdir = TMP_MPM / f"ord_{ordinal:04d}_c{cls}"
            if rdir.exists():
                shutil.rmtree(rdir)
            rdir.mkdir(parents=True)
            env = make_env("vortex_phys_notrace", cache, cls, rdir)
            log_p = rdir / "rtl.log"
            with log_p.open("w") as f:
                rc = subprocess.run([str(OPT_BIN), str(INPUTS_BIN), str(ordinal), "1"],
                                    cwd=rdir, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=300).returncode
            assert rc == 0, f"MPM c{cls} failed ord={ordinal}"
            text = log_p.read_text(errors="replace")
            lines = text.splitlines()
            perf = [PERF.fullmatch(l).groups() for l in lines if PERF.fullmatch(l)]
            assert len(perf) == 1, f"Missing perf c{cls} ord={ordinal}"
            results[cls] = {"instrs": int(perf[0][0]), "cycles": int(perf[0][1])}
            if cls == 4:
                dc = [DCACHE.match(l).groups() for l in lines if DCACHE.match(l)]
                assert len(dc) == 1 and dc[0][0] == "0", f"Missing dcache c4 ord={ordinal}"
                results[cls]["dcache_requests"] = int(dc[0][1])
            else:
                mem = [MEMORY.match(l).groups() for l in lines if MEMORY.match(l)]
                assert len(mem) == 1, f"Missing memory c7 ord={ordinal}"
                req, rd, wr = map(int, mem[0])
                results[cls].update(memory_requests=req, memory_reads=rd, memory_writes=wr)
            shutil.rmtree(rdir)

        rec = {
            "ordinal": ordinal,
            "cycles_c4": results[4]["cycles"],
            "cycles_c7": results[7]["cycles"],
            "dcache_requests": results[4]["dcache_requests"],
            "cache_bytes": results[4]["dcache_requests"] * 8,
            "memory_requests": results[7]["memory_requests"],
            "memory_reads": results[7]["memory_reads"],
            "memory_writes": results[7]["memory_writes"],
            "dma_bytes": results[7]["memory_requests"] * 64,
        }
        ckpt.write_text(json.dumps(rec) + "\n")
        return rec
    finally:
        slot_q.put(wid)


def category_of(case_id: str) -> str:
    num = int(case_id.split("-")[-1])
    if 1 <= num <= 12:
        return "basic_01_12"
    if 13 <= num <= 24:
        return "numeric_13_24"
    if 25 <= num <= 30:
        return "layout_invalid_25_30"
    return "protocol_recovery_31_34"


def group_stats(rows: list[dict]) -> dict:
    vals = [r["rtl_cycles"] for r in rows]
    base_vals = [r["baseline_rtl_cycles"] for r in rows]
    sps = [r["speedup"] for r in rows]
    gm_cyc = math.exp(sum(math.log(max(1, v)) for v in vals) / len(vals))
    gm_sp = math.exp(sum(math.log(s) for s in sps) / len(sps))
    return {
        "count": len(rows),
        "passed": sum(1 for r in rows if r["numeric_match"]),
        "cycles_sum": sum(vals),
        "baseline_cycles_sum": sum(base_vals),
        "cycles_avg": statistics.fmean(vals),
        "cycles_geomean": gm_cyc,
        "geomean_speedup": gm_sp,
        "total_speedup_ratio": sum(base_vals) / sum(vals),
        "latency_us_avg": statistics.fmean(vals) / 100.0,
        "instructions_sum": sum(r["rtl_instrs"] for r in rows),
        "dcache_requests_sum": sum(r["dcache_requests"] for r in rows),
        "cache_bytes_sum": sum(r["cache_bytes"] for r in rows),
        "memory_requests_sum": sum(r["memory_requests"] for r in rows),
        "dma_bytes_sum": sum(r["dma_bytes"] for r in rows),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=64)
    args = parser.parse_args()

    t0 = time.monotonic()
    CASE_DIR.mkdir(parents=True, exist_ok=True)
    MPM_DIR.mkdir(parents=True, exist_ok=True)
    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    TMP_MPM.mkdir(parents=True, exist_ok=True)
    CACHE_ROOT.mkdir(parents=True, exist_ok=True)
    OUT_RTL_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_GATE_JSON.parent.mkdir(parents=True, exist_ok=True)

    shared_qual = OPT_ROOT / "work/qualify_gpu.txt"
    if not shared_qual.is_file():
        layout = [
            ("host_cmd_ready_o", 1), ("host_rsp_valid_o", 1), ("host_rsp_data_o", 32), ("host_rsp_error_o", 1),
            ("busy_o", 1), ("mem_req_valid_o", 2), ("mem_req_rw_o", 2), ("mem_req_byteen_o", 128),
            ("mem_req_addr_o", 52), ("mem_req_data_o", 1024), ("mem_req_tag_o", 20), ("mem_rsp_ready_o", 2),
        ]
        write_qualifiers(shared_qual, layout, gpu_rule)

    goldens = [json.loads(l) for l in VECTORS.read_text().splitlines() if l.strip()]
    base_rtl = json.loads(BASE_RTL_JSON.read_text())
    base_gate = json.loads(BASE_GATE_JSON.read_text())
    base_map = {r["ordinal"]: r for r in base_rtl["records"]}
    assert len(goldens) == 1000 and len(base_map) == 1000

    slot_q: queue.Queue[int] = queue.Queue()
    for w in range(args.workers):
        slot_q.put(w)

    # Phase 1: 1,000 traced RTL + gate replay
    pending = [o for o in range(1000) if not (CASE_DIR / f"ord_{o:04d}.json").is_file()]
    print(f"[1/3] Running {len(pending)}/1000 traced RTL + post-route gate replays ({args.workers} workers)...", flush=True)
    gate_recs: dict[int, dict] = {}
    for o in range(1000):
        p = CASE_DIR / f"ord_{o:04d}.json"
        if p.is_file():
            gate_recs[o] = json.loads(p.read_text())

    done_cnt = len(gate_recs)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(run_one_gate_case, o, goldens[o], shared_qual, slot_q): o for o in pending}
        for fut in as_completed(futs):
            rec = fut.result()
            gate_recs[rec["ordinal"]] = rec
            done_cnt += 1
            if done_cnt % 100 == 0 or done_cnt == 1000:
                print(f"  gate progress: {done_cnt}/1000 ({time.monotonic() - t0:.1f}s)", flush=True)
    if TMP_ROOT.exists():
        shutil.rmtree(TMP_ROOT)

    # Phase 2: 1,000 MPM classes 4 & 7
    pending_mpm = [o for o in range(1000) if not (MPM_DIR / f"mpm_{o:04d}.json").is_file()]
    print(f"[2/3] Collecting MPM classes 4/7 for {len(pending_mpm)}/1000 cases ({args.workers} workers)...", flush=True)
    mpm_recs: dict[int, dict] = {}
    for o in range(1000):
        p = MPM_DIR / f"mpm_{o:04d}.json"
        if p.is_file():
            mpm_recs[o] = json.loads(p.read_text())
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(run_one_mpm, o, slot_q): o for o in pending_mpm}
        for fut in as_completed(futs):
            rec = fut.result()
            mpm_recs[rec["ordinal"]] = rec
    if TMP_MPM.exists():
        shutil.rmtree(TMP_MPM)

    # Phase 3: Join and verify
    print("[3/3] Assembling results/optimized/rtl/gpu.json and results/optimized/gate/gpu.json...", flush=True)
    rows = []
    gate_rtl_exact_matches = 0
    for o in range(1000):
        gr = gate_recs[o]
        mr = mpm_recs[o]
        br = base_map[o]
        assert gr["rtl_cycles"] == mr["cycles_c4"] == mr["cycles_c7"], f"MPM cycle drift ord={o}"
        if gr["gate_total_cycles"] == gr["rtl_cycles"]:
            gate_rtl_exact_matches += 1
        sp = br["rtl_cycles"] / gr["rtl_cycles"]
        row = {
            **gr,
            "category": category_of(gr["case_id"]),
            "baseline_rtl_cycles": br["rtl_cycles"],
            "baseline_rtl_instrs": br["rtl_instrs"],
            "baseline_dcache_requests": br["dcache_requests"],
            "baseline_memory_requests": br["memory_requests"],
            "speedup": sp,
            "cand_over_base_ratio": gr["rtl_cycles"] / br["rtl_cycles"],
            "dcache_requests": mr["dcache_requests"],
            "cache_bytes": mr["cache_bytes"],
            "memory_requests": mr["memory_requests"],
            "memory_reads": mr["memory_reads"],
            "memory_writes": mr["memory_writes"],
            "dma_bytes": mr["dma_bytes"],
        }
        rows.append(row)

    p3_ok_rows = [r for r in rows if r["operator"] == "p3" and goldens[r["ordinal"]]["golden"]["expected_status"] == "OK"]
    groups = {
        "all": group_stats(rows),
        "p1": group_stats([r for r in rows if r["operator"] == "p1"]),
        "p2": group_stats([r for r in rows if r["operator"] == "p2"]),
        "p3": group_stats([r for r in rows if r["operator"] == "p3"]),
        "p3_ok": group_stats(p3_ok_rows),
        "nonfault_970": group_stats([r for r in rows if r["device_fault"] == 0]),
        "bus_error_30": group_stats([r for r in rows if r["device_fault"] == 1]),
    }
    categories = {
        cat: group_stats([r for r in rows if r["category"] == cat])
        for cat in ("basic_01_12", "numeric_13_24", "layout_invalid_25_30", "protocol_recovery_31_34")
    }

    slower = [r for r in rows if r["rtl_cycles"] > r["baseline_rtl_cycles"]]
    slower_gt5 = [r for r in slower if r["cand_over_base_ratio"] > 1.05]
    slower_sorted = sorted(slower, key=lambda r: r["cand_over_base_ratio"], reverse=True)
    slowdown_summary = {
        "count_slower_than_base": len(slower),
        "count_gt_5pct_slower": len(slower_gt5),
        "max_cand_over_base_ratio": max((r["cand_over_base_ratio"] for r in rows), default=1.0),
        "worst_cases": [
            {
                "ordinal": r["ordinal"],
                "case_id": r["case_id"],
                "operator": r["operator"],
                "baseline_cycles": r["baseline_rtl_cycles"],
                "optimized_cycles": r["rtl_cycles"],
                "ratio": round(r["cand_over_base_ratio"], 6),
            }
            for r in slower_sorted[:10]
        ],
    }

    base_cache_bytes = sum(r["cache_bytes"] for r in base_rtl["records"])
    base_dma_bytes = sum(r["dma_bytes"] for r in base_rtl["records"])
    opt_cache_bytes = sum(r["cache_bytes"] for r in rows)
    opt_dma_bytes = sum(r["dma_bytes"] for r in rows)
    traffic_summary = {
        "baseline_dcache_bytes": base_cache_bytes,
        "optimized_dcache_bytes": opt_cache_bytes,
        "dcache_bytes_delta": opt_cache_bytes - base_cache_bytes,
        "dcache_bytes_pct": round(100.0 * (opt_cache_bytes - base_cache_bytes) / base_cache_bytes, 2),
        "baseline_dma_bytes": base_dma_bytes,
        "optimized_dma_bytes": opt_dma_bytes,
        "dma_bytes_delta": opt_dma_bytes - base_dma_bytes,
        "dma_bytes_pct": round(100.0 * (opt_dma_bytes - base_dma_bytes) / base_dma_bytes, 2),
    }

    vec_sha = sha256(VECTORS)
    bin_sha = sha256(OPT_BIN)
    net_sha = sha256(NETLIST_PATH)
    base_rtl_sha = sha256(BASE_RTL_JSON)
    base_gate_sha = sha256(BASE_GATE_JSON)

    rtl_doc = {
        "schema_version": 1,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "platform": "gpu",
        "variant": "gpu_p3_sw_opt",
        "backend": "vortex_physical_top-rtlsim",
        "clock_hz": 100000000,
        "vectors_sha256": vec_sha,
        "inputs_bin_sha256": sha256(INPUTS_BIN),
        "binary_sha256": bin_sha,
        "baseline_rtl_sha256": base_rtl_sha,
        "total_cases": 1000,
        "passed": sum(1 for r in rows if r["numeric_match"]),
        "failed": sum(1 for r in rows if not r["numeric_match"]),
        "hw_bus_error_cases": sum(1 for r in rows if r["device_fault"] == 1),
        "overall_geomean_speedup": groups["all"]["geomean_speedup"],
        "total_cycles_opt": groups["all"]["cycles_sum"],
        "total_cycles_base": groups["all"]["baseline_cycles_sum"],
        "total_speedup_ratio": groups["all"]["total_speedup_ratio"],
        "by_operator": {k: groups[k] for k in ("p1", "p2", "p3", "p3_ok")},
        "groups": groups,
        "categories": categories,
        "slowdown_summary": slowdown_summary,
        "traffic_summary": traffic_summary,
        "records": rows,
        "wall_seconds": round(time.monotonic() - t0, 2),
    }
    OUT_RTL_JSON.write_text(json.dumps(rtl_doc, indent=2) + "\n")

    gate_cats = {}
    for cat in ("basic_01_12", "numeric_13_24", "layout_invalid_25_30", "protocol_recovery_31_34"):
        sub = [r for r in rows if r["category"] == cat]
        gate_cats[cat] = {
            "cases": len(sub) // 10,
            "questions": len(sub),
            "passed": sum(1 for r in sub if r["gate_mismatches"] == 0 and r["gate_races"] == 0 and r["numeric_match"]),
            "checked_cycles_sum": sum(r["gate_checked_cycles"] for r in sub),
            "total_cycles_sum": sum(r["gate_total_cycles"] for r in sub),
            "rtl_cycles_sum": sum(r["rtl_cycles"] for r in sub),
            "mismatched_cycles_sum": sum(r["gate_mismatches"] for r in sub),
            "races_sum": sum(r["gate_races"] for r in sub),
            "macro_read_write_conflicts_sum": sum(r["macro_read_write_conflicts"] for r in sub),
        }

    gate_doc = {
        "schema_version": 1,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "platform": "gpu",
        "variant": "gpu_p3_sw_opt",
        "top_module": "vortex_physical_top",
        "netlist_path": str(NETLIST_PATH),
        "netlist_sha256": net_sha,
        "vectors_sha256": vec_sha,
        "binary_sha256": bin_sha,
        "baseline_gate_sha256": base_gate_sha,
        "clock_hz": 100000000,
        "total_cases": 1000,
        "passed": sum(1 for r in rows if r["gate_mismatches"] == 0 and r["gate_races"] == 0 and r["numeric_match"]),
        "failed": sum(1 for r in rows if r["gate_mismatches"] != 0 or r["gate_races"] != 0 or not r["numeric_match"]),
        "total_checked_cycles": sum(r["gate_checked_cycles"] for r in rows),
        "total_replayed_cycles": sum(r["gate_total_cycles"] for r in rows),
        "total_rtl_cycles": sum(r["rtl_cycles"] for r in rows),
        "total_mismatched_cycles": sum(r["gate_mismatches"] for r in rows),
        "total_races": sum(r["gate_races"] for r in rows),
        "total_macro_read_write_conflicts": sum(r["macro_read_write_conflicts"] for r in rows),
        "gate_equals_rtl_cycles_cases": gate_rtl_exact_matches,
        "overall_geomean_speedup": groups["all"]["geomean_speedup"],
        "total_cycles_opt": groups["all"]["cycles_sum"],
        "total_cycles_base": groups["all"]["baseline_cycles_sum"],
        "total_speedup_ratio": groups["all"]["total_speedup_ratio"],
        "by_operator": {k: groups[k] for k in ("p1", "p2", "p3", "p3_ok")},
        "categories": gate_cats,
        "groups": groups,
        "slowdown_summary": slowdown_summary,
        "traffic_summary": traffic_summary,
        "records": rows,
        "wall_seconds": round(time.monotonic() - t0, 2),
    }
    OUT_GATE_JSON.write_text(json.dumps(gate_doc, indent=2) + "\n")

    if CACHE_ROOT.exists():
        shutil.rmtree(CACHE_ROOT)

    # Verification gates
    assert rtl_doc["passed"] == 1000 and rtl_doc["failed"] == 0
    assert gate_doc["passed"] == 1000 and gate_doc["failed"] == 0
    assert gate_doc["total_mismatched_cycles"] == 0 and gate_doc["total_races"] == 0
    assert rtl_doc["overall_geomean_speedup"] >= 1.05, f"Speedup too low: {rtl_doc['overall_geomean_speedup']}"
    assert slowdown_summary["count_gt_5pct_slower"] == 0, f"Regression >5%: {slowdown_summary}"

    print(
        f"OPT_GPU_1000_DONE passed=1000/1000 checked_cycles={gate_doc['total_checked_cycles']:,} "
        f"mismatches=0 geomean={rtl_doc['overall_geomean_speedup']:.4f}x "
        f"p3_ok={groups['p3_ok']['geomean_speedup']:.4f}x "
        f"slower={slowdown_summary['count_slower_than_base']} max_ratio={slowdown_summary['max_cand_over_base_ratio']:.4f} "
        f"wall={time.monotonic() - t0:.1f}s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
