#!/usr/bin/env python3
"""Step 2B: Run 30 official GPU power workloads (P1/P2/P3 MINI-01 seeds 1..10) through traced RTLSIM + verbatim gatesim SAIF + OpenROAD report_power."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import time

SOC = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[4])).resolve()
SRC_ROOT = SOC / "source/student-mini-v1-cpu-gpu/sources"
VECTORS = SOC / "source/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl"
TOOLDIR = Path(os.environ.get("VORTEX_TOOLDIR", "/home/soclab/tools/vortex-prefix"))
OCL_VENDORS = Path(os.environ.get("OCL_ICD_VENDORS", "/home/casey/nano-run/opencl/vendors"))
OPENROAD = Path(os.environ.get("OPENROAD_BIN", shutil.which("openroad") or "/home/soclab/.local/bin/openroad"))
ORFS_FLOW = Path(os.environ.get("ORFS_FLOW", "/home/soclab/src/orfs-clean-aabf2a/flow"))
STD_LIB = Path(os.environ.get("SKY130_LIB", str(ORFS_FLOW / "platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib")))

DELIV = SOC / "deliverables/gpu-signoff"
EVID = DELIV / "gpu_evidence"
WORK = EVID / "work"
SAIF_DIR = WORK / "power_saifs"
CASE_DIR = WORK / "case_results"
TMP_ROOT = EVID / "tmp/power30"
INPUTS_BIN = DELIV / "rtl_verify/test1000/inputs.bin"

sys.path.insert(0, str(SRC_ROOT))
from scripts.student_mini import compare_outputs  # noqa: E402
from scripts.assemble_student_mini_gpu_results import PATTERN  # noqa: E402
from scripts.assemble_student_mini_cpu_results import STATUS  # noqa: E402
from scripts.student_mini_gate_power import reset_release_cycle, trace_layout, write_qualifiers, gpu_rule  # noqa: E402
from scripts.collect_openroad_activity_power import parse_activity_annotation, parse_power_json  # noqa: E402

WORKLOAD_ORDINALS = list(range(0, 10)) + list(range(330, 340)) + list(range(660, 670))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_one_power_workload(ordinal: int, golden: dict) -> dict:
    ckpt = CASE_DIR / f"ord_{ordinal:04d}.json"
    saif_raw = SAIF_DIR / f"ord_{ordinal:04d}.saif"
    saif_gz = SAIF_DIR / f"ord_{ordinal:04d}.saif.gz"
    if ckpt.is_file() and (saif_raw.is_file() or saif_gz.is_file()):
        data = json.loads(ckpt.read_text())
        if data.get("gate_mismatches") == 0 and data.get("gate_races") == 0:
            return data

    rdir = TMP_ROOT / f"ord_{ordinal:04d}"
    if rdir.exists():
        shutil.rmtree(rdir)
    rdir.mkdir(parents=True)
    cache = rdir / "cache"
    cache.mkdir()

    overlay = WORK / "vortex_phys_trace/vortex-overlay"
    vbuild = WORK / "vortex_phys_trace/vortex-build"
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
        "VORTEX_DRIVER": "rtlsim", "VORTEX_PROFILING": "0",
    })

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
    cmp = compare_outputs(exp["output_values"], actual, exp["output_bits"], values)
    matched = (cmp["status"] == "PASS") and (actual_status == exp["expected_status"])
    if golden["case"]["operator"] == "p1":
        matched = matched and (selected == [t for ids in exp["selected_token_ids"] for t in ids])
    assert matched, f"Numeric mismatch ord={ordinal}"

    trace = rdir / "port-trace.txt"
    begin = reset_release_cycle(trace, "rst_ni")
    qual = rdir / "qualify.txt"
    write_qualifiers(qual, trace_layout(trace), gpu_rule)

    gs_out = rdir / "gs_out"
    gs_out.mkdir()
    t_gs0 = time.monotonic()
    cmd = [
        str(EVID / "harness/gatesim"),
        str(EVID / "harness/gatesim_program/program.txt"),
        str(EVID / "harness/gatesim_program/saifmap.txt"),
        str(trace), str(gs_out),
        "--begin", str(begin), "--qualify", str(qual), "--check-from", str(begin), "--mismatch-log", "200",
    ]
    with (gs_out / "gatesim.log").open("w") as f:
        rc_gs = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, timeout=3600).returncode
    t_gs = time.monotonic() - t_gs0
    gs_json = json.loads((gs_out / "gatesim.json").read_text())
    assert rc_gs == 0 and gs_json["mismatched_cycles"] == 0 and gs_json["races"] == 0, f"Gate mismatch ord={ordinal}: {gs_json}"

    shutil.move(str(gs_out / "window.saif"), str(saif_raw))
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
        "gate_engine": "gatesim_verbatim_saif",
        "gate_total_cycles": gs_json["cycles"],
        "gate_checked_cycles": gs_json["checked_cycles"],
        "gate_mismatches": gs_json["mismatched_cycles"],
        "gate_races": gs_json["races"],
        "begin_cycle": win["begin_cycle"],
        "end_cycle": win["end_cycle"],
        "macro_read_write_conflicts": gs_json["macro_read_write_conflicts"],
        "total_toggles": win["total_toggles"],
        "macro_reads": win["macro_reads"],
        "macro_writes": win["macro_writes"],
        "rtl_wall_s": round(t_rtl, 3),
        "gate_wall_s": round(t_gs, 3),
    }
    ckpt.write_text(json.dumps(rec) + "\n")
    shutil.rmtree(rdir)
    return rec


def run_openroad_batch(workloads: list[dict]) -> list[dict]:
    libs = [STD_LIB] + sorted((WORK / "sanitized_libs").glob("*.lib"))
    or_work = EVID / "tmp/openroad_power30"
    if or_work.exists():
        shutil.rmtree(or_work)
    or_work.mkdir(parents=True)

    items = []
    for w in workloads:
        ord_ = w["ordinal"]
        out_dir = or_work / f"ord_{ord_:04d}"
        out_dir.mkdir()
        saif_p = SAIF_DIR / f"ord_{ord_:04d}.saif"
        items.append(f"{saif_p} {out_dir}")

    tcl = or_work / "power30.tcl"
    tcl.write_text("""set_thread_count 16
foreach lib $::env(GATE_POWER_LIBS) { read_liberty $lib }
read_db $::env(GATE_POWER_ODB)
read_sdc $::env(GATE_POWER_SDC)
read_spef $::env(GATE_POWER_SPEF)
foreach {saif out} $::env(GATE_POWER_ITEMS) {
  read_saif -scope TOP/vortex_physical_top $saif
  report_activity_annotation -report_unannotated > $out/annotation.rpt
  report_power -format json -digits 15 > $out/power.json
  report_power > $out/power.rpt
}
puts "OPENROAD_POWER30_DONE"
""")
    env = dict(
        os.environ,
        TMPDIR=str(EVID / "tmp"),
        GATE_POWER_LIBS=" ".join(str(p) for p in libs),
        GATE_POWER_ODB=str(DELIV / "build/post_signoff_final.odb"),
        GATE_POWER_SDC=str(DELIV / "build/gpu_vortex_pincmp.sdc"),
        GATE_POWER_SPEF=str(DELIV / "build/gpu_vortex_pincmp.spef"),
        GATE_POWER_ITEMS=" ".join(items),
    )
    log_p = WORK / "openroad_power30.log"
    with log_p.open("w") as f:
        rc = subprocess.run([str(OPENROAD), "-exit", "-no_splash", "-threads", "16", str(tcl)],
                            env=env, stdout=f, stderr=subprocess.STDOUT, timeout=7200).returncode
    assert rc == 0, f"OpenROAD power30 exited {rc}; see {log_p}"

    power_rows = []
    for w in workloads:
        ord_ = w["ordinal"]
        out_dir = or_work / f"ord_{ord_:04d}"
        ann = (out_dir / "annotation.rpt").read_text()
        annotated, total, coverage = parse_activity_annotation(ann, "SAIF")
        assert coverage >= 95.0, f"Low coverage ord={ord_}: {coverage}"
        dyn_mw, leak_mw, tot_mw = parse_power_json(out_dir / "power.json")
        # gzip SAIF after OpenROAD reads it
        saif_p = SAIF_DIR / f"ord_{ord_:04d}.saif"
        saif_gz = SAIF_DIR / f"ord_{ord_:04d}.saif.gz"
        with saif_p.open("rb") as src_f, saif_gz.open("wb") as raw_f, gzip.GzipFile(fileobj=raw_f, mode="wb", filename="", mtime=0) as dst_f:
            shutil.copyfileobj(src_f, dst_f, 1 << 20)
        saif_p.unlink()

        secs = (w["end_cycle"] - w["begin_cycle"]) * 10e-9
        rtl_secs = w["rtl_cycles"] * 10e-9
        energy_window_mj = tot_mw * secs
        energy_rtl_mj = tot_mw * rtl_secs
        power_rows.append({
            **w,
            "annotated_pins": annotated,
            "total_pins": total,
            "annotation_percent": coverage,
            "dynamic_mw": dyn_mw,
            "leakage_mw": leak_mw,
            "total_mw": tot_mw,
            "window_cycles": w["end_cycle"] - w["begin_cycle"],
            "window_ms": secs * 1e3,
            "rtl_ms": rtl_secs * 1e3,
            "energy_window_mj": energy_window_mj,
            "energy_rtl_mj": energy_rtl_mj,
            "saif_gz_path": str(saif_gz),
            "saif_gz_sha256": sha256(saif_gz),
        })
    shutil.rmtree(or_work)
    return power_rows


def main() -> int:
    t0 = time.monotonic()
    SAIF_DIR.mkdir(parents=True, exist_ok=True)
    CASE_DIR.mkdir(parents=True, exist_ok=True)
    TMP_ROOT.mkdir(parents=True, exist_ok=True)

    goldens = [json.loads(line) for line in VECTORS.read_text().splitlines() if line.strip()]
    print(f"[1/2] Running 30 power workloads (P1/P2/P3 MINI-01 seeds 1..10) on 30 workers with verbatim gatesim...", flush=True)
    workloads = []
    with ThreadPoolExecutor(max_workers=30) as pool:
        futs = {pool.submit(run_one_power_workload, o, goldens[o]): o for o in WORKLOAD_ORDINALS}
        for fut in as_completed(futs):
            rec = fut.result()
            workloads.append(rec)
            print(f"  done ord={rec['ordinal']:3d} ({rec['case_id']} s{rec['seed']:02d}) "
                  f"cycles={rec['rtl_cycles']} gate_mismatches={rec['gate_mismatches']} "
                  f"wall={rec['gate_wall_s']}s", flush=True)
    workloads.sort(key=lambda r: r["ordinal"])
    if TMP_ROOT.exists():
        shutil.rmtree(TMP_ROOT)

    print(f"[2/2] Running OpenROAD single-session 30-SAIF report_power ({time.monotonic() - t0:.1f}s elapsed)...", flush=True)
    rows = run_openroad_batch(workloads)

    by_op = {}
    for op in ("p1", "p2", "p3"):
        sub = [r for r in rows if r["operator"] == op]
        by_op[op] = {
            "count": len(sub),
            "mean_dynamic_mw": sum(r["dynamic_mw"] for r in sub) / len(sub),
            "mean_leakage_mw": sum(r["leakage_mw"] for r in sub) / len(sub),
            "mean_total_mw": sum(r["total_mw"] for r in sub) / len(sub),
            "min_total_mw": min(r["total_mw"] for r in sub),
            "max_total_mw": max(r["total_mw"] for r in sub),
            "min_annotation_percent": min(r["annotation_percent"] for r in sub),
            "mean_window_energy_mj": sum(r["energy_window_mj"] for r in sub) / len(sub),
            "mean_rtl_energy_mj": sum(r["energy_rtl_mj"] for r in sub) / len(sub),
        }

    out_doc = {
        "schema_version": 1,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "platform": "gpu",
        "top_module": "vortex_physical_top",
        "frequency_hz": 100000000,
        "corner": "sky130_fd_sc_hd__tt_025C_1v80",
        "saif_scope": "TOP/vortex_physical_top",
        "workloads_count": len(rows),
        "all_zero_mismatches": all(r["gate_mismatches"] == 0 and r["gate_races"] == 0 for r in rows),
        "min_annotation_percent": min(r["annotation_percent"] for r in rows),
        "overall_mean_total_mw": sum(r["total_mw"] for r in rows) / len(rows),
        "overall_min_total_mw": min(r["total_mw"] for r in rows),
        "overall_max_total_mw": max(r["total_mw"] for r in rows),
        "by_operator": by_op,
        "records": rows,
        "wall_seconds": round(time.monotonic() - t0, 2),
    }
    out_path = EVID / "results/baseline/power/gpu_workload.json"
    out_path.write_text(json.dumps(out_doc, indent=2) + "\n")
    print(f"POWER30_DONE total_s={out_path.stat().st_size}B wall={time.monotonic() - t0:.1f}s "
          f"mean_mw={out_doc['overall_mean_total_mw']:.2f} min_ann={out_doc['min_annotation_percent']:.2f}%", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
