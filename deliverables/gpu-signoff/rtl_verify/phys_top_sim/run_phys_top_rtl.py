#!/usr/bin/env python3
"""Full Physical Top RTL Simulation: vortex_physical_top + 37 real OpenRAM .v behavioral models
+ gpu_fault_memory_adapter.sv + gpu_status_command_adapter.sv + student_mini_gpu_fault_bridge.sv.

Proves the exact exported & synthesized GPU ASIC RTL boots, runs P1/P2/P3 kernels bit-identically
against vectors.jsonl using real 100 MHz OpenRAM timing events, and reports real bus faults via
DCR 0xFFF (fault=0 on non-fault cases, fault=1 on 0xE0000000 unmapped loads).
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
import struct
import subprocess
import sys
import time

SOC = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[4])).resolve()
SRC_ROOT = SOC / "source/student-mini-v1-cpu-gpu/sources"
VECTORS = SOC / "source/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl"
VORTEX_SRC = Path(os.environ.get("VORTEX_SRC", "/home/soclab/src/vortex"))
TOOLDIR = Path(os.environ.get("VORTEX_TOOLDIR", "/home/soclab/tools/vortex-prefix"))
OCL_VENDORS = Path(os.environ.get("OCL_ICD_VENDORS", "/home/casey/nano-run/opencl/vendors"))

DELIV = SOC / "deliverables/gpu-signoff"
RTL_DIR = DELIV / "rtl"
OPENRAM_DIR = DELIV / "openram"
HERE = DELIV / "rtl_verify/phys_top_sim"
WORK = DELIV / "work/phys_top_sim"
TEST1000_DIR = DELIV / "rtl_verify/test1000"
TEST1000_WORK = DELIV / "work/test1000_build"

sys.path.insert(0, str(SRC_ROOT))
from scripts.student_mini_gpu_physical_replay_sources import rename_modules, timing_processor, quiet_macro  # noqa: E402
from scripts.student_mini_gpu_constant_calls import lower_scheduler_constants  # noqa: E402
from scripts.student_mini_gpu_host_handshake import drain_read_response  # noqa: E402
from scripts.student_mini import compare_outputs  # noqa: E402
from scripts.assemble_student_mini_gpu_results import PATTERN  # noqa: E402
from scripts.assemble_student_mini_cpu_results import STATUS  # noqa: E402

CONFIGS = "-DVX_CFG_NUM_CORES=1 -DVX_CFG_NUM_WARPS=2 -DVX_CFG_NUM_THREADS=4 -DVX_CFG_FPU_TYPE=STD"
MACRO_NAMES = ("vortex_dp_80x64_w4", "vortex_sp_32x256_w1", "vortex_sp_64x128_w8", "vortex_sp_32x1024_w4")

# Representative P1/P2/P3 OK cases + 3 P1/P2/P3 bus-fault cases + error-status cases
TEST_ORDINALS = [0, 10, 330, 340, 670, 680, 290, 620, 950]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def status_processor(source: str) -> str:
    anchor = "    if (cout_drainer) cout_drainer->tick(); // final flush\n\n    this->cout_flush();\n  }\n"
    if source.count(anchor) != 1:
        raise ValueError("unknown processor.cpp run() seam")
    return source.replace(anchor, """    if (cout_drainer) cout_drainer->tick(); // final flush

    this->cout_flush();
    // Real hardware DCR 0xFFF readout from gpu_status_command_adapter.sv: {busy, sticky bus fault}
    uint32_t student_status = 0;
    this->dcr_read(0xFFF, 0, &student_status);
    std::cout << "STUDENT_GPU_DEVICE_STATUS fault=" << (student_status & 1u)
              << " busy=" << ((student_status >> 1) & 1u) << std::endl;
  }
""")


def connect_fault_shim(source: str) -> str:
    changed, count = re.subn(r"\bVortex\s+vortex\s*\(", "student_mini_gpu_fault_bridge vortex (", source)
    if count != 1:
        raise ValueError("ambiguous simulator core instance")
    return changed


def run_cmd(cmd: list[str], cwd: Path, env: dict[str, str], log_path: Path) -> int:
    with log_path.open("w") as f:
        return subprocess.run(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT).returncode


def build_phys_rtlsim() -> tuple[Path, Path]:
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    overlay = WORK / "vortex-overlay"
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
    # Alpha-rename exported project-banked.v modules so they don't collide with upstream VX_* modules
    transformed, mapping = rename_modules(lower_scheduler_constants((RTL_DIR / "project-banked.v").read_text()))
    (private / "physical-project.v").write_text(transformed)
    top_sv, _ = rename_modules((RTL_DIR / "vortex_physical_top.sv").read_text(), mapping)
    (private / "physical-top.sv").write_text(top_sv)

    proc = status_processor(drain_read_response(timing_processor((VORTEX_SRC / "sim/rtlsim/processor.cpp").read_text())))
    (private / "processor.cpp").write_text(proc)
    (private / "rtlsim_shim.sv").write_text(connect_fault_shim((VORTEX_SRC / "sim/rtlsim/rtlsim_shim.sv").read_text()))

    extra = [
        private / "physical-project.v",
        private / "physical-top.sv",
        RTL_DIR / "gpu_status_command_adapter.sv",
        RTL_DIR / "gpu_fault_memory_adapter.sv",
        RTL_DIR / "vortex_banked_large_sram_wrappers.sv",
        SRC_ROOT / "tests/rtl/student_mini_gpu_fault_bridge.sv",
    ]
    for mname in MACRO_NAMES:
        v_src = OPENRAM_DIR / mname / f"{mname}.v"
        assert v_src.is_file(), f"Missing OpenRAM behavioral model {v_src}"
        dst = private / f"{mname}.v"
        dst.write_text(quiet_macro(v_src.read_text()))
        extra.append(dst)

    mf = (VORTEX_SRC / "sim/rtlsim/Makefile").read_text()
    mf += (
        "\n# Full physical-top GPU RTL (exported vortex_physical_top + 37 real OpenRAM behavioral models).\n"
        "VL_FLAGS += --timing --timescale-override 1ns/1ps "
        + " ".join(str(p) for p in extra)
        + "\nCXXFLAGS := $(filter-out -std=c++17,$(CXXFLAGS)) -std=c++20\n"
    )
    (private / "Makefile").write_text(mf)

    vbuild = WORK / "vortex-build"
    vbuild.mkdir()
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", HIP_VISIBLE_DEVICES="")
    env["PATH"] = f"{TOOLDIR}/verilator/bin:{TOOLDIR}/riscv32-gnu-toolchain/bin:{env['PATH']}"

    rc = run_cmd(
        [str(overlay / "configure"), "--xlen=32", f"--tooldir={TOOLDIR}",
         "--osversion=ubuntu/focal", f"--prefix={WORK}/install"],
        cwd=vbuild, env=env, log_path=WORK / "configure.log",
    )
    if rc != 0:
        raise RuntimeError(f"configure failed rc={rc}")

    for sub, extra_env, logname in [
        ("sw/runtime/stub", {"DESTDIR": str(vbuild / "sw/runtime")}, "build_stub.log"),
        ("sw/runtime/rtlsim", {"DESTDIR": str(vbuild / "sw/runtime"), "CONFIGS": CONFIGS, "PERF": "1"}, "build_phys_rtlsim.log"),
    ]:
        rc = run_cmd(
            ["make", "-j32", "-C", str(vbuild / sub), f"VORTEX_HOME={overlay}", f"CONFIGS={CONFIGS}", "PERF=1"],
            cwd=vbuild, env=dict(env, **extra_env), log_path=WORK / logname,
        )
        if rc != 0:
            raise RuntimeError(f"make {sub} failed rc={rc}; see {WORK}/{logname}")
    return overlay, vbuild


def run_case(ordinal: int, expect_fault: bool, overlay: Path, vbuild: Path, inputs_bin: Path) -> dict:
    rdir = WORK / f"case_{ordinal:03d}"
    rdir.mkdir(parents=True, exist_ok=True)
    cache_dir = rdir / "cache"
    cache_dir.mkdir(exist_ok=True)
    kdir = TEST1000_WORK / "student_mini"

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
    env = dict(os.environ)
    env.update({
        "CUDA_VISIBLE_DEVICES": "",
        "HIP_VISIBLE_DEVICES": "",
        "CHIP_BE": "opencl",
        "CHIP_MODULE_CACHE_DIR": str(cache_dir),
        "POCL_CACHE_DIR": str(cache_dir / "pocl"),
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
    })
    log_path = HERE / "case_logs" / f"phys_ord_{ordinal:03d}.log"
    t0 = time.monotonic()
    rc = run_cmd([str(kdir / "student_mini"), str(inputs_bin), str(ordinal), "1"], cwd=rdir, env=env, log_path=log_path)
    elapsed = time.monotonic() - t0
    if rc != 0:
        raise RuntimeError(f"phys_top_sim ord={ordinal} failed rc={rc}; see {log_path}")
    text = log_path.read_text(errors="replace")
    faults = [int(x) for x in re.findall(r"^STUDENT_GPU_DEVICE_STATUS fault=(\d+) busy=0$", text, re.M)]
    perf_m = re.search(r"^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$", text, re.M)
    m = None
    for line in text.splitlines():
        if line.startswith("STUDENT_GPU "):
            m = PATTERN.fullmatch(line)
    if not m or not faults:
        raise RuntimeError(f"Incomplete phys_top_sim log {log_path}")
    max_fault = max(faults)
    status_code = int(m[2])
    actual_status = "BUS_ERROR" if (expect_fault and max_fault == 1 and status_code == 6) else STATUS[status_code]
    values = [int(v, 16) for v in m[4].split(",") if v]
    return {
        "ordinal": ordinal,
        "expect_fault": expect_fault,
        "dcr_0xfff_fault": max_fault,
        "kernel_status": status_code,
        "actual_status": actual_status,
        "primitive": int(m[3]),
        "actual_bits": values,
        "actual": [struct.unpack("<f", struct.pack("<I", v << 16))[0] for v in values],
        "selected": [int(v) for v in m[5].split(",") if v],
        "instrs": int(perf_m[1]) if perf_m else 0,
        "cycles": int(perf_m[2]) if perf_m else 0,
        "elapsed_s": round(elapsed, 1),
        "log": str(log_path),
    }


def main() -> int:
    t0 = time.monotonic()
    HERE.mkdir(parents=True, exist_ok=True)
    (HERE / "case_logs").mkdir(exist_ok=True)
    goldens = [json.loads(line) for line in VECTORS.read_text().splitlines()]
    inputs_bin = TEST1000_DIR / "inputs.bin"

    print("[1/2] Building Verilator RTLSIM of exact exported vortex_physical_top + 37 real OpenRAM .v models...", flush=True)
    overlay, vbuild = build_phys_rtlsim()
    print(f"      Build complete in {time.monotonic() - t0:.1f}s", flush=True)

    print(f"[2/2] Running {len(TEST_ORDINALS)} representative + bus-fault cases on vortex_physical_top in parallel...", flush=True)
    results = []
    with ThreadPoolExecutor(max_workers=len(TEST_ORDINALS)) as pool:
        futs = {
            pool.submit(run_case, ord_, bool(goldens[ord_]["inputs"]["protocol"]["inject_dma_error"]), overlay, vbuild, inputs_bin): ord_
            for ord_ in TEST_ORDINALS
        }
        for fut in as_completed(futs):
            res = fut.result()
            results.append(res)
    results.sort(key=lambda x: x["ordinal"])

    # Compare every single case against vectors.jsonl golden
    lines = ["=== Full Physical-Top GPU RTL Verification (vortex_physical_top + 37 OpenRAM .v + DCR 0xFFF) ==="]
    all_ok = True
    for r in results:
        g = goldens[r["ordinal"]]
        exp = g["golden"]
        case = g["case"]
        if exp["output_values"]:
            cmp = compare_outputs(exp["output_values"], r["actual"], exp["output_bits"], r["actual_bits"])
            matched = (cmp["status"] == "PASS") and (r["actual_status"] == exp["expected_status"])
            if case["operator"] == "p1":
                matched = matched and (r["selected"] == [t for ids in exp["selected_token_ids"] for t in ids])
            if "primitive_witness_result" in exp:
                matched = matched and (r["primitive"] == exp["primitive_witness_result"])
        else:
            matched = (r["actual_status"] == exp["expected_status"]) and (not r["actual_bits"])
        fault_ok = (r["dcr_0xfff_fault"] == (1 if r["expect_fault"] else 0))
        ok = matched and fault_ok
        all_ok = all_ok and ok
        r["numeric_match"] = ok
        r["case_id"] = case["id"]
        r["operator"] = case["operator"]
        lines.append(
            f"ORD={r['ordinal']:3d} case={r['case_id']:12s} op={r['operator']} status={r['actual_status']:10s} "
            f"dcr_0xfff_fault={r['dcr_0xfff_fault']} cycles={r['cycles']:,} instrs={r['instrs']:,} ok={int(ok)}"
        )
    lines.append(
        f"PHYS_TOP_GPU_RTL_SUMMARY cases={len(results)} passed={sum(r['numeric_match'] for r in results)} "
        f"wall_s={time.monotonic() - t0:.1f} RESULT={'GPU_PHYS_TOP_PASS' if all_ok else 'FAIL'}"
    )
    out_log = "\n".join(lines) + "\n"
    (HERE / "full_gpu_phys_top_rtl.log").write_text(out_log)
    (HERE / "full_gpu_phys_top_rtl.json").write_text(json.dumps({
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "passed": all_ok,
        "cases": len(results),
        "wall_seconds": round(time.monotonic() - t0, 1),
        "records": results,
    }, indent=2) + "\n")
    print("\n" + out_log, flush=True)
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
