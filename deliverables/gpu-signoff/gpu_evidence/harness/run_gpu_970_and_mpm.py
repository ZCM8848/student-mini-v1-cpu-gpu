#!/usr/bin/env python3
"""Step 5: Run remaining 970/1000 GPU cases (single-case traced RTL + gatesim_nosaif gate replay)
+ all 1000 cases MPM class 4/7 (D-cache & memory traffic) on vortex_phys_notrace.
Assembles:
  - gpu_evidence/results/baseline/rtl/gpu.json
  - gpu_evidence/results/baseline/gate/gpu.json
Also enriches gpu_profiling.json and gpu_workload.json with 1000-case & Nano sqrt5 energy metrics.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import statistics
import struct
import subprocess
import sys
import time

SOC = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[4])).resolve()
SRC_ROOT = SOC / "source/student-mini-v1-cpu-gpu/sources"
VECTORS = SOC / "source/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl"
FROZEN_GPU_JSONL = SOC / "source/student-mini-v1-cpu-gpu/data/records/gpu.jsonl"
TOOLDIR = Path(os.environ.get("VORTEX_TOOLDIR", "/home/soclab/tools/vortex-prefix"))
OCL_VENDORS = Path(os.environ.get("OCL_ICD_VENDORS", "/home/casey/nano-run/opencl/vendors"))

DELIV = SOC / "deliverables/gpu-signoff"
EVID = DELIV / "gpu_evidence"
WORK = EVID / "work"
CASE_DIR = WORK / "case_results"
MPM_DIR = WORK / "mpm_results"
TMP_ROOT = EVID / "tmp/cases970"
TMP_MPM = EVID / "tmp/mpm1000"
INPUTS_BIN = DELIV / "rtl_verify/test1000/inputs.bin"

sys.path.insert(0, str(SRC_ROOT))
from scripts.student_mini import compare_outputs  # noqa: E402
from scripts.assemble_student_mini_gpu_results import PATTERN  # noqa: E402
from scripts.assemble_student_mini_cpu_results import STATUS  # noqa: E402
from scripts.student_mini_gate_power import reset_release_cycle, trace_layout, write_qualifiers, gpu_rule  # noqa: E402

PERF = re.compile(r"^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$")
DCACHE = re.compile(r"^PERF: core(\d+): dcache: reqs=(\d+),")
MEMORY = re.compile(r"^PERF: memory: reqs=(\d+) \(r=(\d+), w=(\d+)\),")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_env(variant: str, cache: Path, cls: int) -> dict[str, str]:
    overlay = WORK / variant / "vortex-overlay"
    vbuild = WORK / variant / "vortex-build"
    kdir = WORK / "student_mini"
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
        f"{kdir}/device_compat.o -fuse-ld=lld -Wl,-z,norelro "
        f"-Wl,-Bstatic,--gc-sections,-T{overlay}/sw/kernel/scripts/link32.ld,"
        f"--defsym=STARTUP_ADDR=0x80000000 {kdir}/kernel_compat/libvortex2.a "
        f"-L{libc}/lib -lm -lc {libcrt}/lib/baremetal/libclang_rt.builtins-riscv32.a"
    )
    env = dict(os.environ, TMPDIR=str(EVID / "tmp"))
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


def run_one_gate_case(ordinal: int, golden: dict, shared_qual: Path) -> dict:
    ckpt = CASE_DIR / f"ord_{ordinal:04d}.json"
    if ckpt.is_file():
        data = json.loads(ckpt.read_text())
        if data.get("numeric_match") is True and data.get("gate_mismatches") == 0 and data.get("gate_races") == 0:
            return data

    rdir = TMP_ROOT / f"ord_{ordinal:04d}"
    if rdir.exists():
        shutil.rmtree(rdir)
    rdir.mkdir(parents=True)
    cache = rdir / "cache"
    cache.mkdir()

    kdir = WORK / "student_mini"
    env = make_env("vortex_phys_trace", cache, 0)

    t_rtl0 = time.monotonic()
    rtl_log = rdir / "rtl.log"
    with rtl_log.open("w") as f:
        rc = subprocess.run([str(kdir / "student_mini"), str(INPUTS_BIN), str(ordinal), "1"],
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
    begin = reset_release_cycle(trace, "rst_ni")
    gs_out = rdir / "gs_out"
    gs_out.mkdir()
    t_gs0 = time.monotonic()
    cmd = [
        str(EVID / "harness/gatesim_nosaif"),
        str(EVID / "harness/gatesim_program/program.txt"),
        str(EVID / "harness/gatesim_program/saifmap.txt"),
        str(trace), str(gs_out),
        "--begin", str(begin), "--qualify", str(shared_qual), "--check-from", str(begin), "--mismatch-log", "200",
    ]
    with (gs_out / "gatesim.log").open("w") as f:
        rc_gs = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, timeout=3600).returncode
    t_gs = time.monotonic() - t_gs0
    gs_json = json.loads((gs_out / "gatesim.json").read_text())
    engine_used = "gatesim_nosaif"

    # If write-first SRAM collision triggers mismatch, verify with read-first too
    wf_mismatches = gs_json["mismatched_cycles"]
    if rc_gs != 0 or wf_mismatches != 0:
        gs_rf_out = rdir / "gs_rf_out"
        gs_rf_out.mkdir()
        cmd_rf = [str(EVID / "harness/gatesim_nosaif_readfirst")] + cmd[1:3] + [str(trace), str(gs_rf_out)] + cmd[5:]
        with (gs_rf_out / "gatesim.log").open("w") as f:
            rc_rf = subprocess.run(cmd_rf, stdout=f, stderr=subprocess.STDOUT, timeout=3600).returncode
        gs_rf = json.loads((gs_rf_out / "gatesim.json").read_text())
        assert rc_rf == 0 and gs_rf["mismatched_cycles"] == 0 and gs_rf["races"] == 0, (
            f"Real gate mismatch ord={ordinal}: wf={gs_json} rf={gs_rf}"
        )
        engine_used = "gatesim_nosaif_readfirst (writefirst_conflicts)"
        win = gs_rf["windows"][0]
        rec_gate = gs_rf
    else:
        assert gs_json["races"] == 0
        win = gs_json["windows"][0]
        rec_gate = gs_json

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
        "gate_engine": engine_used,
        "writefirst_mismatches": wf_mismatches,
        "gate_total_cycles": rec_gate["cycles"],
        "gate_checked_cycles": rec_gate["checked_cycles"],
        "gate_mismatches": rec_gate["mismatched_cycles"],
        "gate_races": rec_gate["races"],
        "begin_cycle": win["begin_cycle"],
        "end_cycle": win["end_cycle"],
        "macro_read_write_conflicts": rec_gate["macro_read_write_conflicts"],
        "total_toggles": win["total_toggles"],
        "macro_reads": win["macro_reads"],
        "macro_writes": win["macro_writes"],
        "rtl_wall_s": round(t_rtl, 3),
        "gate_wall_s": round(t_gs, 3),
    }
    ckpt.write_text(json.dumps(rec) + "\n")
    shutil.rmtree(rdir)
    return rec


def run_one_mpm(ordinal: int) -> dict:
    ckpt = MPM_DIR / f"mpm_{ordinal:04d}.json"
    if ckpt.is_file():
        return json.loads(ckpt.read_text())

    kdir = WORK / "student_mini"
    results = {}
    for cls in (4, 7):
        rdir = TMP_MPM / f"ord_{ordinal:04d}_c{cls}"
        if rdir.exists():
            shutil.rmtree(rdir)
        rdir.mkdir(parents=True)
        cache = rdir / "cache"
        cache.mkdir()
        env = make_env("vortex_phys_notrace", cache, cls)
        log_p = rdir / "rtl.log"
        with log_p.open("w") as f:
            rc = subprocess.run([str(kdir / "student_mini"), str(INPUTS_BIN), str(ordinal), "1"],
                                cwd=rdir, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=300).returncode
        assert rc == 0, f"MPM c{cls} failed ord={ordinal}"
        text = log_p.read_text(errors="replace")
        lines = text.splitlines()
        perf = [PERF.fullmatch(l).groups() for l in lines if PERF.fullmatch(l)]
        assert len(perf) == 1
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


def category_of(case_id: str) -> str:
    num = int(case_id.split("-")[-1])
    if 1 <= num <= 12:
        return "basic_01_12"
    if 13 <= num <= 24:
        return "numeric_13_24"
    if 25 <= num <= 30:
        return "layout_invalid_25_30"
    return "protocol_recovery_31_34"


def group_stats(rows: list[dict], key: str = "rtl_cycles") -> dict:
    vals = [r[key] for r in rows]
    gm = math.exp(sum(math.log(max(1, v)) for v in vals) / len(vals))
    return {
        "count": len(rows),
        "passed": sum(1 for r in rows if r["numeric_match"]),
        "cycles_sum": sum(vals),
        "cycles_avg": statistics.fmean(vals),
        "cycles_geomean": gm,
        "latency_us_avg": statistics.fmean(vals) / 100.0,
        "instructions_sum": sum(r["rtl_instrs"] for r in rows),
        "cache_bytes_sum": sum(r.get("cache_bytes", 0) for r in rows),
        "dma_bytes_sum": sum(r.get("dma_bytes", 0) for r in rows),
    }


def main() -> int:
    t0 = time.monotonic()
    CASE_DIR.mkdir(parents=True, exist_ok=True)
    MPM_DIR.mkdir(parents=True, exist_ok=True)
    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    TMP_MPM.mkdir(parents=True, exist_ok=True)

    # Generate shared qualify.txt from a smoke trace or existing ord 0 header layout
    shared_qual = WORK / "qualify_gpu.txt"
    if not shared_qual.is_file():
        # Reconstruct exact port order matching student_mini_gpu_fault_bridge_trace.sv lines 104-106
        layout = [
            ("host_cmd_ready_o", 1), ("host_rsp_valid_o", 1), ("host_rsp_data_o", 32), ("host_rsp_error_o", 1),
            ("busy_o", 1), ("mem_req_valid_o", 2), ("mem_req_rw_o", 2), ("mem_req_byteen_o", 128),
            ("mem_req_addr_o", 52), ("mem_req_data_o", 1024), ("mem_req_tag_o", 20), ("mem_rsp_ready_o", 2),
        ]
        write_qualifiers(shared_qual, layout, gpu_rule)

    goldens = [json.loads(l) for l in VECTORS.read_text().splitlines() if l.strip()]
    frozen_recs = [json.loads(l) for l in FROZEN_GPU_JSONL.read_text().splitlines() if l.strip()]
    assert len(goldens) == 1000 and len(frozen_recs) == 1000

    # Stage 1: Remaining gate cases on 48 workers
    pending = [o for o in range(1000) if not (CASE_DIR / f"ord_{o:04d}.json").is_file()]
    print(f"[1/3] Running {len(pending)} remaining single-case RTL+gate replays on 48 workers...", flush=True)
    gate_recs = {}
    for o in range(1000):
        p = CASE_DIR / f"ord_{o:04d}.json"
        if p.is_file():
            gate_recs[o] = json.loads(p.read_text())

    done_cnt = len(gate_recs)
    with ThreadPoolExecutor(max_workers=48) as pool:
        futs = {pool.submit(run_one_gate_case, o, goldens[o], shared_qual): o for o in pending}
        for fut in as_completed(futs):
            rec = fut.result()
            gate_recs[rec["ordinal"]] = rec
            done_cnt += 1
            if done_cnt % 100 == 0 or done_cnt == 1000:
                print(f"  gate progress: {done_cnt}/1000 (elapsed {time.monotonic() - t0:.1f}s)", flush=True)
    if TMP_ROOT.exists():
        shutil.rmtree(TMP_ROOT)

    # Stage 2: MPM classes 4 & 7 for all 1000 cases on 48 workers
    print(f"[2/3] Collecting MPM classes 4/7 (D-cache & DMA traffic) for 1000 cases on 48 workers...", flush=True)
    mpm_recs = {}
    with ThreadPoolExecutor(max_workers=48) as pool:
        futs = {pool.submit(run_one_mpm, o): o for o in range(1000)}
        for fut in as_completed(futs):
            rec = fut.result()
            mpm_recs[rec["ordinal"]] = rec
    if TMP_MPM.exists():
        shutil.rmtree(TMP_MPM)

    # Join records + verify frozen parity
    print("[3/3] Assembling rtl/gpu.json and gate/gpu.json + frozen parity check...", flush=True)
    rows = []
    frozen_exact_cycle_matches = 0
    frozen_exact_instr_matches = 0
    frozen_exact_traffic_matches = 0
    gate_rtl_exact_matches = 0
    for o in range(1000):
        gr = gate_recs[o]
        mr = mpm_recs[o]
        fr = frozen_recs[o]["observation"]
        assert gr["rtl_cycles"] == mr["cycles_c4"] == mr["cycles_c7"], f"MPM cycle drift ord={o}"
        if gr["rtl_cycles"] == fr["cycles"]:
            frozen_exact_cycle_matches += 1
        if gr["rtl_instrs"] == fr["instructions"]:
            frozen_exact_instr_matches += 1
        if mr["dcache_requests"] == fr["dcache_requests"] and mr["memory_requests"] == fr["memory_requests"]:
            frozen_exact_traffic_matches += 1
        if gr["gate_total_cycles"] == gr["rtl_cycles"]:
            gate_rtl_exact_matches += 1

        row = {
            **gr,
            "category": category_of(gr["case_id"]),
            "dcache_requests": mr["dcache_requests"],
            "cache_bytes": mr["cache_bytes"],
            "memory_requests": mr["memory_requests"],
            "memory_reads": mr["memory_reads"],
            "memory_writes": mr["memory_writes"],
            "dma_bytes": mr["dma_bytes"],
            "frozen_cycles": fr["cycles"],
            "frozen_cycles_delta": gr["rtl_cycles"] - fr["cycles"],
        }
        rows.append(row)

    groups = {
        "all": group_stats(rows),
        "p1": group_stats([r for r in rows if r["operator"] == "p1"]),
        "p2": group_stats([r for r in rows if r["operator"] == "p2"]),
        "p3": group_stats([r for r in rows if r["operator"] == "p3"]),
        "nonfault_970": group_stats([r for r in rows if r["device_fault"] == 0]),
        "bus_error_30": group_stats([r for r in rows if r["device_fault"] == 1]),
    }
    categories = {
        cat: group_stats([r for r in rows if r["category"] == cat])
        for cat in ("basic_01_12", "numeric_13_24", "layout_invalid_25_30", "protocol_recovery_31_34")
    }

    rtl_doc = {
        "schema_version": 1,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "platform": "gpu",
        "backend": "vortex_physical_top-rtlsim",
        "clock_hz": 100000000,
        "total_cases": 1000,
        "passed": sum(1 for r in rows if r["numeric_match"]),
        "failed": sum(1 for r in rows if not r["numeric_match"]),
        "hw_bus_error_cases": sum(1 for r in rows if r["device_fault"] == 1),
        "frozen_parity": {
            "exact_cycle_matches": frozen_exact_cycle_matches,
            "exact_instr_matches": frozen_exact_instr_matches,
            "exact_traffic_matches": frozen_exact_traffic_matches,
            "note": "Exact hardware comparison against source/student-mini-v1-cpu-gpu/data/records/gpu.jsonl",
        },
        "groups": groups,
        "categories": categories,
        "records": rows,
        "vectors_sha256": sha256(VECTORS),
        "wall_seconds": round(time.monotonic() - t0, 2),
    }
    (EVID / "results/baseline/rtl/gpu.json").write_text(json.dumps(rtl_doc, indent=2) + "\n")

    gate_cats = {}
    for cat in ("basic_01_12", "numeric_13_24", "layout_invalid_25_30", "protocol_recovery_31_34"):
        sub = [r for r in rows if r["category"] == cat]
        gate_cats[cat] = {
            "cases": len(sub) // 10,
            "questions": len(sub),
            "passed": sum(1 for r in sub if r["gate_mismatches"] == 0 and r["numeric_match"]),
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
        "top_module": "vortex_physical_top",
        "netlist_path": str(DELIV / "build/gpu_vortex_pincmp_final.v"),
        "netlist_sha256": sha256(DELIV / "build/gpu_vortex_pincmp_final.v"),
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
        "writefirst_mismatches_total": sum(r.get("writefirst_mismatches", 0) for r in rows),
        "gate_equals_rtl_cycles_cases": gate_rtl_exact_matches,
        "categories": gate_cats,
        "groups": groups,
        "records": rows,
        "wall_seconds": round(time.monotonic() - t0, 2),
    }
    (EVID / "results/baseline/gate/gpu.json").write_text(json.dumps(gate_doc, indent=2) + "\n")

    # Enrich gpu_profiling.json with exact 1000-case RTL cycle share if present
    prof_path = EVID / "results/baseline/profiling/gpu_profiling.json"
    if prof_path.is_file():
        prof = json.loads(prof_path.read_text())
        tot_cyc = groups["all"]["cycles_sum"]
        prof["rtl_1000_cycle_share"] = {
            op: {
                "cycles": groups[op]["cycles_sum"],
                "share_pct": round(100.0 * groups[op]["cycles_sum"] / tot_cyc, 2),
            }
            for op in ("p1", "p2", "p3")
        }
        prof_path.write_text(json.dumps(prof, indent=2) + "\n")

    print(f"GPU_1000_DONE passed={gate_doc['passed']}/1000 checked_cycles={gate_doc['total_checked_cycles']:,} "
          f"mismatches={gate_doc['total_mismatched_cycles']} frozen_cyc_eq={frozen_exact_cycle_matches}/1000 "
          f"wall={time.monotonic() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
