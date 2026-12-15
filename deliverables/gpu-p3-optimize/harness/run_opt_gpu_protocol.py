#!/usr/bin/env python3
"""Build an isolated physical-top GPU protocol RTLSIM (MINI-31/32/33 pin-level
backpressure, response hold, and mid-launch reset+reissue) using unmodified
deliverables/gpu-signoff/rtl/* + source/.../student_mini_gpu_protocol_bridge.sv,
then run all 90 GPU protocol/recovery cases on the optimized student_mini binary.

Outputs:
  - results/optimized/protocol/gpu_protocol.json
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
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
VORTEX_SRC = Path(os.environ.get("VORTEX_SRC", "/home/soclab/src/vortex"))
TOOLDIR = Path(os.environ.get("VORTEX_TOOLDIR", "/home/soclab/tools/vortex-prefix"))
OCL_VENDORS = Path(os.environ.get("OCL_ICD_VENDORS", "/home/casey/nano-run/opencl/vendors"))

GPU_SIGNOFF = SOC / "deliverables/gpu-signoff"
RTL_DIR = GPU_SIGNOFF / "rtl"
OPENRAM_DIR = GPU_SIGNOFF / "openram"
INPUTS_BIN = GPU_SIGNOFF / "rtl_verify/test1000/inputs.bin"

OPT_ROOT = SOC / "deliverables/gpu-p3-optimize"
OPT_BIN = OPT_ROOT / "work/student_mini/student_mini"
OPT_KDIR = OPT_ROOT / "work/student_mini"
PROTO_WORK = OPT_ROOT / "work/vortex_phys_protocol"
TMP_RUN = OPT_ROOT / "work/tmp_protocol"
OUT_JSON = OPT_ROOT / "results/optimized/protocol/gpu_protocol.json"

sys.path.insert(0, str(SRC_ROOT))
from scripts.student_mini import compare_outputs  # noqa: E402
from scripts.assemble_student_mini_gpu_results import PATTERN  # noqa: E402
from scripts.assemble_student_mini_cpu_results import STATUS  # noqa: E402
from scripts.student_mini_gpu_physical_replay_sources import rename_modules, timing_processor, quiet_macro  # noqa: E402
from scripts.student_mini_gpu_constant_calls import lower_scheduler_constants  # noqa: E402
from scripts.student_mini_gpu_host_handshake import drain_read_response  # noqa: E402
from scripts.student_mini_gpu_protocol_sources import (  # noqa: E402
    protocol_processor, silent_macro, protocol_env, protocol_events
)

CONFIGS = "-DVX_CFG_NUM_CORES=1 -DVX_CFG_NUM_WARPS=2 -DVX_CFG_NUM_THREADS=4 -DVX_CFG_FPU_TYPE=STD"
MACRO_NAMES = ("vortex_dp_80x64_w4", "vortex_sp_32x256_w1", "vortex_sp_64x128_w8", "vortex_sp_32x1024_w4")
PROTOCOL_CASES = ("MINI-31", "MINI-32", "MINI-33")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def status_processor(source: str) -> str:
    anchor = "    if (cout_drainer) cout_drainer->tick(); // final flush\n\n    this->cout_flush();\n  }\n"
    if source.count(anchor) != 1:
        raise ValueError("unknown processor.cpp run() seam")
    return source.replace(
        anchor,
        """    if (cout_drainer) cout_drainer->tick(); // final flush

    this->cout_flush();
    uint32_t student_status = 0;
    this->dcr_read(0xFFF, 0, &student_status);
    std::cout << "STUDENT_GPU_DEVICE_STATUS fault=" << (student_status & 1u)
              << " busy=" << ((student_status >> 1) & 1u) << std::endl;
  }
""",
    )


def connect_shim(source: str, bridge_name: str) -> str:
    changed, count = re.subn(r"\bVortex\s+vortex\s*\(", f"{bridge_name} vortex (", source)
    if count != 1:
        raise ValueError("ambiguous simulator core instance")
    return changed


def build_protocol_rtlsim(jobs: int = 48) -> tuple[Path, Path]:
    rtlsim_so = PROTO_WORK / "vortex-build/sw/runtime/librtlsim.so"
    if rtlsim_so.is_file():
        return PROTO_WORK / "vortex-overlay", PROTO_WORK / "vortex-build"

    if PROTO_WORK.exists():
        shutil.rmtree(PROTO_WORK)
    PROTO_WORK.mkdir(parents=True)
    overlay = PROTO_WORK / "vortex-overlay"
    overlay.mkdir()
    for src in VORTEX_SRC.iterdir():
        if src.is_file() or src.is_symlink():
            (overlay / src.name).symlink_to(src)
    for sub in ("hw", "sw", "sim", "ci", "third_party", "tests"):
        src = VORTEX_SRC / sub
        if not src.exists():
            continue
        if sub == "sim":
            sim_dir = overlay / "sim"
            sim_dir.mkdir()
            for child in src.iterdir():
                if child.name == "rtlsim":
                    shutil.copytree(child, sim_dir / "rtlsim")
                elif child.is_dir():
                    shutil.copytree(child, sim_dir / child.name, symlinks=True, copy_function=os.symlink)
                else:
                    (sim_dir / child.name).symlink_to(child)
        else:
            shutil.copytree(src, overlay / sub, symlinks=True, copy_function=os.symlink)

    private = overlay / "sim/rtlsim"
    transformed, mapping = rename_modules(lower_scheduler_constants((RTL_DIR / "project-banked.v").read_text()))
    (private / "physical-project.v").write_text(transformed)
    top_sv, _ = rename_modules((RTL_DIR / "vortex_physical_top.sv").read_text(), mapping)
    (private / "physical-top.sv").write_text(top_sv)

    proc = protocol_processor(status_processor(drain_read_response(timing_processor((VORTEX_SRC / "sim/rtlsim/processor.cpp").read_text()))))
    (private / "processor.cpp").write_text(proc)

    bridge_sv = SRC_ROOT / "tests/rtl/student_mini_gpu_protocol_bridge.sv"
    (private / "rtlsim_shim.sv").write_text(
        connect_shim((VORTEX_SRC / "sim/rtlsim/rtlsim_shim.sv").read_text(), "student_mini_gpu_fault_bridge")
    )

    extra = [
        private / "physical-project.v",
        private / "physical-top.sv",
        RTL_DIR / "gpu_status_command_adapter.sv",
        RTL_DIR / "gpu_fault_memory_adapter.sv",
        RTL_DIR / "vortex_banked_large_sram_wrappers.sv",
        bridge_sv,
    ]
    for mname in MACRO_NAMES:
        v_src = OPENRAM_DIR / "staged" / mname / f"{mname}.v"
        dst = private / f"{mname}.v"
        dst.write_text(silent_macro(quiet_macro(v_src.read_text())))
        extra.append(dst)

    mf = (VORTEX_SRC / "sim/rtlsim/Makefile").read_text()
    mf += (
        "\n# Physical-top GPU protocol RTL (unmodified vortex_physical_top + protocol bridge).\n"
        "VL_FLAGS += --timing --timescale-override 1ns/1ps "
        + " ".join(str(p) for p in extra)
        + "\nCXXFLAGS := $(filter-out -std=c++17,$(CXXFLAGS)) -std=c++20\n"
    )
    (private / "Makefile").write_text(mf)

    vbuild = PROTO_WORK / "vortex-build"
    vbuild.mkdir()
    tmp_b = PROTO_WORK / "tmp_build"
    tmp_b.mkdir()
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", HIP_VISIBLE_DEVICES="", TMPDIR=str(tmp_b))
    env["PATH"] = f"{TOOLDIR}/verilator/bin:{TOOLDIR}/riscv32-gnu-toolchain/bin:{env['PATH']}"

    def run_b(cmd, cwd, log_p):
        with log_p.open("w") as f:
            rc = subprocess.run(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
        if rc != 0:
            raise RuntimeError(f"Protocol build step failed ({cmd}); see {log_p}")

    run_b([str(overlay / "configure"), "--xlen=32", f"--tooldir={TOOLDIR}",
           "--osversion=ubuntu/focal", f"--prefix={PROTO_WORK}/install"],
          vbuild, PROTO_WORK / "configure.log")
    run_b(["make", f"-j{jobs}", "-C", str(vbuild / "hw")], vbuild, PROTO_WORK / "build_hw.log")
    run_b(["make", f"-j{jobs}", "-C", str(vbuild / "sw/kernel"), f"VORTEX_HOME={overlay}", f"CONFIGS={CONFIGS}", "PERF=1"],
          vbuild, PROTO_WORK / "build_kernel.log")
    run_b(["make", f"-j{jobs}", "-C", str(vbuild / "sw/runtime/stub"),
           f"DESTDIR={vbuild / 'sw/runtime'}", f"VORTEX_HOME={overlay}", f"CONFIGS={CONFIGS}", "PERF=1"],
          vbuild, PROTO_WORK / "build_stub.log")
    run_b(["make", f"-j{jobs}", "-C", str(vbuild / "sw/runtime/rtlsim"),
           f"DESTDIR={vbuild / 'sw/runtime'}", f"VORTEX_HOME={overlay}", f"CONFIGS={CONFIGS}", "PERF=1"],
          vbuild, PROTO_WORK / "build_rtlsim.log")
    return overlay, vbuild


def run_one_protocol(ordinal: int, golden: dict, overlay: Path, vbuild: Path, slot_q: queue.Queue) -> dict:
    wid = slot_q.get()
    try:
        rdir = TMP_RUN / f"ord_{ordinal:04d}"
        if rdir.exists():
            shutil.rmtree(rdir)
        rdir.mkdir(parents=True)
        cache = TMP_RUN / f"cache_w{wid:02d}"
        cache.mkdir(parents=True, exist_ok=True)
        (cache / "pocl").mkdir(exist_ok=True)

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
        proto_str = protocol_env(golden)
        env = dict(os.environ, TMPDIR=str(rdir))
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
            "STUDENT_MINI_PROTOCOL": proto_str,
        })

        t0 = time.monotonic()
        r = subprocess.run([str(OPT_BIN), str(INPUTS_BIN), str(ordinal), "1"],
                           cwd=rdir, env=env, capture_output=True, text=True, timeout=1800)
        wall = time.monotonic() - t0
        assert r.returncode == 0, f"Protocol run failed ord={ordinal}: {r.stderr[-400:]}"
        text = r.stdout
        faults = [int(x) for x in re.findall(r"^STUDENT_GPU_DEVICE_STATUS fault=(\d+) busy=0$", text, re.M)]
        perf_m = re.search(r"^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$", text, re.M)
        m = None
        for line in text.splitlines():
            if line.startswith("STUDENT_GPU "):
                m = PATTERN.fullmatch(line)
        assert m and perf_m and faults, f"Incomplete protocol log ord={ordinal}"
        max_fault = max(faults)
        assert max_fault == 0
        actual_status = STATUS[int(m[2])]
        values = [int(v, 16) for v in m[4].split(",") if v]
        actual = [struct.unpack("<f", struct.pack("<I", v << 16))[0] for v in values]
        selected = [int(v) for v in m[5].split(",") if v]
        exp = golden["golden"]
        cmp = compare_outputs(exp["output_values"], actual, exp["output_bits"], values)
        matched = (cmp["status"] == "PASS") and (actual_status == exp["expected_status"])
        if golden["case"]["operator"] == "p1":
            matched = matched and (selected == [t for ids in exp["selected_token_ids"] for t in ids])
        assert matched, f"Golden mismatch under protocol stimulus ord={ordinal}"

        pe = protocol_events(text)
        assert pe.get("complete"), f"Incomplete protocol events ord={ordinal}: {pe}"
        stalled_req = int(pe["stalled_req_cycles"])
        stalled_rsp = int(pe["stalled_rsp_cycles"])
        held_rsp = int(pe["held_rsp_cycles"])
        stab_viol = int(pe["stability_violations"])
        resets = len(pe["resets"])
        reissues = len(pe["reissues"])

        ctype = "MINI-" + golden["case"]["id"].split("-")[-1]
        assert stab_viol == 0, f"Stability violation ord={ordinal}: {stab_viol}"
        if ctype == "MINI-31":
            assert (stalled_req + stalled_rsp) > 0, f"MINI-31 did not stall ord={ordinal}"
        elif ctype == "MINI-32":
            assert held_rsp > 0, f"MINI-32 did not hold response ord={ordinal}"
        elif ctype == "MINI-33":
            assert resets >= 1 and reissues >= 1, f"MINI-33 did not reset+reissue ord={ordinal}: {pe}"

        shutil.rmtree(rdir)
        return {
            "ordinal": ordinal,
            "case_id": golden["case"]["id"],
            "case_type": ctype,
            "operator": golden["case"]["operator"],
            "seed": golden["seed"],
            "protocol_param": proto_str,
            "passed": True,
            "cycles": int(perf_m[2]),
            "instrs": int(perf_m[1]),
            "stalled_req_cycles": stalled_req,
            "stalled_rsp_cycles": stalled_rsp,
            "held_rsp_cycles": held_rsp,
            "stability_violations": stab_viol,
            "resets": resets,
            "reissues": reissues,
            "wall_s": round(wall, 2),
        }
    finally:
        slot_q.put(wid)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=48)
    args = parser.parse_args()

    t0 = time.monotonic()
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    if TMP_RUN.exists():
        shutil.rmtree(TMP_RUN)
    TMP_RUN.mkdir(parents=True)

    print("[1/2] Building isolated physical-top GPU protocol RTLSIM...", flush=True)
    overlay, vbuild = build_protocol_rtlsim(jobs=args.workers)
    print(f"      built in {time.monotonic()-t0:.1f}s", flush=True)

    goldens = [json.loads(l) for l in VECTORS.read_text().splitlines() if l.strip()]
    proto_ords = [i for i, g in enumerate(goldens) if g["case"]["id"].split("-", 1)[1] in PROTOCOL_CASES]
    assert len(proto_ords) == 90

    slot_q: queue.Queue[int] = queue.Queue()
    for w in range(args.workers):
        slot_q.put(w)

    print(f"[2/2] Running all {len(proto_ords)} GPU protocol cases ({args.workers} workers)...", flush=True)
    recs_map = {}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(run_one_protocol, o, goldens[o], overlay, vbuild, slot_q): o for o in proto_ords}
        for fut in as_completed(futs):
            rec = fut.result()
            recs_map[rec["ordinal"]] = rec
            if len(recs_map) % 15 == 0 or len(recs_map) == len(proto_ords):
                print(f"  protocol progress: {len(recs_map)}/{len(proto_ords)} ({time.monotonic()-t0:.1f}s)", flush=True)

    shutil.rmtree(TMP_RUN)
    recs = [recs_map[o] for o in proto_ords]

    by_type = {}
    for ct in PROTOCOL_CASES:
        sub = [r for r in recs if r["case_type"] == ct]
        by_type[ct] = {
            "total": len(sub),
            "passed": sum(1 for r in sub if r["passed"]),
            "stalled_req_cycles_sum": sum(r["stalled_req_cycles"] for r in sub),
            "stalled_rsp_cycles_sum": sum(r["stalled_rsp_cycles"] for r in sub),
            "held_rsp_cycles_sum": sum(r["held_rsp_cycles"] for r in sub),
            "stability_violations_sum": sum(r["stability_violations"] for r in sub),
            "resets_sum": sum(r["resets"] for r in sub),
            "reissues_sum": sum(r["reissues"] for r in sub),
        }

    doc = {
        "schema_version": 1,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "platform": "gpu",
        "variant": "gpu_p3_sw_opt",
        "status": "GPU_PROTOCOL_QUALIFICATION_PASS",
        "interface": "unmodified vortex_physical_top ports via student_mini_gpu_protocol_bridge.sv (MINI-31 seeded mem req/rsp stalls, MINI-32 host_rsp_ready_i holds, MINI-33 reset after 64 busy cycles + DCR replay + launch reissue)",
        "vectors_sha256": sha256(VECTORS),
        "binary_sha256": sha256(OPT_BIN),
        "total": len(recs),
        "passed": sum(1 for r in recs if r["passed"]),
        "failed": sum(1 for r in recs if not r["passed"]),
        "total_stability_violations": sum(r["stability_violations"] for r in recs),
        "by_case_type": by_type,
        "records": recs,
        "wall_seconds": round(time.monotonic() - t0, 2),
    }
    OUT_JSON.write_text(json.dumps(doc, indent=2) + "\n")
    print(f"OPT_GPU_PROTOCOL_DONE {doc['passed']}/{doc['total']} PASS stability_violations={doc['total_stability_violations']} wall={time.monotonic()-t0:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
