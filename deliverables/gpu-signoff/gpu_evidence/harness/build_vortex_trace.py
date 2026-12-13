#!/usr/bin/env python3
"""Build isolated physical-top Vortex RTLSIM (traced & non-traced), SimX, and student_mini binary under gpu_evidence/."""
from __future__ import annotations

import argparse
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
VORTEX_SRC = Path(os.environ.get("VORTEX_SRC", "/home/soclab/src/vortex"))
TOOLDIR = Path(os.environ.get("VORTEX_TOOLDIR", "/home/soclab/tools/vortex-prefix"))
OCL_VENDORS = Path(os.environ.get("OCL_ICD_VENDORS", "/home/casey/nano-run/opencl/vendors"))

DELIV = SOC / "deliverables/gpu-signoff"
RTL_DIR = DELIV / "rtl"
OPENRAM_DIR = DELIV / "openram"
EVID = DELIV / "gpu_evidence"
WORK = EVID / "work"
TEST1000_INPUTS = DELIV / "rtl_verify/test1000/inputs.bin"

sys.path.insert(0, str(SRC_ROOT))
from scripts.student_mini_gpu_physical_replay_sources import rename_modules, timing_processor, quiet_macro  # noqa: E402
from scripts.student_mini_gpu_constant_calls import lower_scheduler_constants  # noqa: E402
from scripts.student_mini_gpu_host_handshake import drain_read_response  # noqa: E402

CONFIGS = "-DVX_CFG_NUM_CORES=1 -DVX_CFG_NUM_WARPS=2 -DVX_CFG_NUM_THREADS=4 -DVX_CFG_FPU_TYPE=STD"
MACRO_NAMES = ("vortex_dp_80x64_w4", "vortex_sp_32x256_w1", "vortex_sp_64x128_w8", "vortex_sp_32x1024_w4")


def status_processor(source: str) -> str:
    anchor = "    if (cout_drainer) cout_drainer->tick(); // final flush\n\n    this->cout_flush();\n  }\n"
    if source.count(anchor) != 1:
        raise ValueError("unknown processor.cpp run() seam")
    return source.replace(
        anchor,
        """    if (cout_drainer) cout_drainer->tick(); // final flush

    this->cout_flush();
    // Real hardware DCR 0xFFF readout from gpu_status_command_adapter.sv: {busy, sticky bus fault}
    uint32_t student_status = 0;
    this->dcr_read(0xFFF, 0, &student_status);
    std::cout << "STUDENT_GPU_DEVICE_STATUS fault=" << (student_status & 1u)
              << " busy=" << ((student_status >> 1) & 1u) << std::endl;
  }
""",
    )


def trace_teardown_and_zero_reset(source: str) -> str:
    if source.count("#define VERILATOR_RESET_VALUE 2") != 1:
        raise ValueError("missing VERILATOR_RESET_VALUE 2 seam")
    if source.count("    delete device_;\n") != 1:
        raise ValueError("missing delete device_ seam")
    source = source.replace("#define VERILATOR_RESET_VALUE 2", "#define VERILATOR_RESET_VALUE 0")
    source = source.replace("    delete device_;\n", "    device_->final();\n    delete device_;\n")
    return source


def connect_fault_shim(source: str, bridge_name: str) -> str:
    changed, count = re.subn(r"\bVortex\s+vortex\s*\(", f"{bridge_name} vortex (", source)
    if count != 1:
        raise ValueError("ambiguous simulator core instance")
    return changed


def run_cmd(cmd: list[str], cwd: Path, env: dict[str, str], log_path: Path) -> int:
    with log_path.open("w") as f:
        return subprocess.run(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT).returncode


def build_variant(name: str, traced: bool, build_simx: bool) -> tuple[Path, Path]:
    base = WORK / name
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True)
    overlay = base / "vortex-overlay"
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

    proc = status_processor(drain_read_response(timing_processor((VORTEX_SRC / "sim/rtlsim/processor.cpp").read_text())))
    if traced:
        proc = trace_teardown_and_zero_reset(proc)
    (private / "processor.cpp").write_text(proc)

    bridge_sv = (
        SRC_ROOT / "tests/rtl/student_mini_gpu_fault_bridge_trace.sv"
        if traced
        else SRC_ROOT / "tests/rtl/student_mini_gpu_fault_bridge.sv"
    )
    (private / "rtlsim_shim.sv").write_text(
        connect_fault_shim((VORTEX_SRC / "sim/rtlsim/rtlsim_shim.sv").read_text(), "student_mini_gpu_fault_bridge")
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
        assert v_src.is_file(), f"Missing {v_src}"
        dst = private / f"{mname}.v"
        dst.write_text(quiet_macro(v_src.read_text()))
        extra.append(dst)

    mf = (VORTEX_SRC / "sim/rtlsim/Makefile").read_text()
    mf += (
        "\n# Physical-top GPU RTL (vortex_physical_top + 37 fresh OpenRAM behavioral models).\n"
        "VL_FLAGS += --timing --timescale-override 1ns/1ps "
        + " ".join(str(p) for p in extra)
        + "\nCXXFLAGS := $(filter-out -std=c++17,$(CXXFLAGS)) -std=c++20\n"
    )
    (private / "Makefile").write_text(mf)

    vbuild = base / "vortex-build"
    vbuild.mkdir()
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", HIP_VISIBLE_DEVICES="", TMPDIR=str(EVID / "tmp"))
    env["PATH"] = f"{TOOLDIR}/verilator/bin:{TOOLDIR}/riscv32-gnu-toolchain/bin:{env['PATH']}"

    rc = run_cmd(
        [str(overlay / "configure"), "--xlen=32", f"--tooldir={TOOLDIR}",
         "--osversion=ubuntu/focal", f"--prefix={base}/install"],
        cwd=vbuild, env=env, log_path=base / "configure.log",
    )
    if rc != 0:
        raise RuntimeError(f"{name} configure failed rc={rc}")

    rc = run_cmd(["make", "-j24", "-C", str(vbuild / "hw")], cwd=vbuild, env=env, log_path=base / "build_hw.log")
    if rc != 0:
        raise RuntimeError(f"{name} make hw failed rc={rc}")

    targets = [
        ("sw/kernel", {}, "build_kernel.log"),
        ("sw/runtime/stub", {"DESTDIR": str(vbuild / "sw/runtime")}, "build_stub.log"),
        ("sw/runtime/rtlsim", {"DESTDIR": str(vbuild / "sw/runtime"), "CONFIGS": CONFIGS, "PERF": "1"}, "build_rtlsim.log"),
    ]
    if build_simx:
        targets.append(("sw/runtime/simx", {"DESTDIR": str(vbuild / "sw/runtime"), "CONFIGS": CONFIGS, "PERF": "1"}, "build_simx.log"))

    for sub, extra_env, logname in targets:
        rc = run_cmd(
            ["make", "-j24", "-C", str(vbuild / sub), f"VORTEX_HOME={overlay}", f"CONFIGS={CONFIGS}", "PERF=1"],
            cwd=vbuild, env=dict(env, **extra_env), log_path=base / logname,
        )
        if rc != 0:
            raise RuntimeError(f"{name} make {sub} failed rc={rc}; see {base}/{logname}")
    return overlay, vbuild


def build_student_mini(overlay: Path, vbuild: Path) -> Path:
    kdir = WORK / "student_mini"
    if kdir.exists():
        shutil.rmtree(kdir)
    kdir.mkdir(parents=True)

    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", HIP_VISIBLE_DEVICES="", TMPDIR=str(EVID / "tmp"))
    env["PATH"] = f"{TOOLDIR}/verilator/bin:{TOOLDIR}/riscv32-gnu-toolchain/bin:{env['PATH']}"

    prefix = (SRC_ROOT / "integration/vortex/platform_full.cu").read_text().split(
        '#include "../../software/include/platform_case_runtime.h"'
    )[0]
    prefix = prefix.replace(
        "../../software/include/numeric_luts.h",
        str(SRC_ROOT / "software/include/numeric_luts.h"),
    )
    header = (SRC_ROOT / "software/include/student_mini_scalar.h").read_text().replace(
        "void student_mini_execute", "__device__ void student_mini_execute"
    )
    body = (SRC_ROOT / "software/student_mini_scalar.c").read_text()
    body = re.sub(r"^#include .*\n", "", body, flags=re.M)
    body = re.sub(r"^static ", "__device__ static ", body, flags=re.M)
    body = body.replace("void student_mini_execute", "__device__ void student_mini_execute")
    body = body.replace("n<0 ? (uint64_t)(-(n+1))+1u : (uint64_t)n", "gpu_signed_magnitude_i64(n)")
    body = body.replace(
        "memset(r,0,sizeof(*r));",
        "for(unsigned zero=0;zero<sizeof(*r);++zero)((uint8_t *)r)[zero]=0;",
    )
    host_inc = (SRC_ROOT / "integration/vortex/student_mini_host_fault.inc").read_text()
    (kdir / "student_mini.cu").write_text(prefix + "\n" + header + "\n" + body + "\n" + host_inc)
    shutil.copyfile(SRC_ROOT / "integration/vortex/device_compat.cc", kdir / "device_compat.cc")
    (kdir / "common.h").write_text("// Input-only student_mini GPU harness.\n")

    (kdir / "kernel_compat").mkdir()
    rc = run_cmd(
        [f"{TOOLDIR}/riscv32-gnu-toolchain/bin/riscv32-unknown-elf-g++",
         "-march=rv32imaf", "-mabi=ilp32f", "-O2", "-ffreestanding", "-fno-builtin",
         "-fno-exceptions", "-fno-rtti", "-c", "device_compat.cc", "-o", "device_compat.o"],
        cwd=kdir, env=env, log_path=kdir / "device_compat.log",
    )
    if rc != 0:
        raise RuntimeError(f"device_compat compile failed rc={rc}")
    shutil.copyfile(vbuild / "sw/kernel/libvortex2.a", kdir / "kernel_compat/libvortex2.a")
    rc = run_cmd(
        [f"{TOOLDIR}/riscv32-gnu-toolchain/bin/riscv32-unknown-elf-gcc-ar",
         "rcs", "kernel_compat/libvortex2.a", "device_compat.o"],
        cwd=kdir, env=env, log_path=kdir / "ar.log",
    )
    if rc != 0:
        raise RuntimeError(f"gcc-ar failed rc={rc}")

    makefile = f"""VORTEX_BUILD := {vbuild}
VORTEX_HOME := {overlay}
include $(VORTEX_BUILD)/config.mk
ROOT_DIR := $(VORTEX_BUILD)
VORTEX_RT_SRC := $(VORTEX_BUILD)/sw/runtime
VORTEX_RT_LIB := $(VORTEX_BUILD)/sw/runtime
VORTEX_KN_PATH := $(CURDIR)/kernel_compat
PROJECT := student_mini
SRCS := $(CURDIR)/student_mini.cu
HIPCC := $(TOOLDIR)/chipstar/bin/cucc
CONFIGS := {CONFIGS}
HIPCC_FLAGS += -O2 -ffp-contract=off -fno-fast-math -fno-builtin -fno-builtin-abs -fno-builtin-labs
VX_CFLAGS += -O2 -ffp-contract=off -I$(VORTEX_BUILD)/sw -mllvm -vortex-branch-divergence=0
VX_LDFLAGS += $(CURDIR)/device_compat.o
include $(VORTEX_HOME)/tests/hip/common.mk
"""
    (kdir / "Makefile").write_text(makefile)
    rc = run_cmd(["make", "-j4", "student_mini"], cwd=kdir, env=env, log_path=kdir / "build_student_mini.log")
    if rc != 0:
        raise RuntimeError(f"student_mini compile failed rc={rc}; see {kdir}/build_student_mini.log")
    return kdir / "student_mini"


def main() -> int:
    t0 = time.monotonic()
    print("[1/3] Building traced vortex_physical_top RTLSIM + SimX...", flush=True)
    ov_tr, vb_tr = build_variant("vortex_phys_trace", traced=True, build_simx=True)
    print(f"      done in {time.monotonic() - t0:.1f}s", flush=True)

    t1 = time.monotonic()
    print("[2/3] Building non-traced vortex_physical_top RTLSIM (fast MPM/wall-clock)...", flush=True)
    build_variant("vortex_phys_notrace", traced=False, build_simx=False)
    print(f"      done in {time.monotonic() - t1:.1f}s", flush=True)

    t2 = time.monotonic()
    print("[3/3] Building student_mini host binary...", flush=True)
    bin_path = build_student_mini(ov_tr, vb_tr)
    print(f"      done in {time.monotonic() - t2:.1f}s -> {bin_path}", flush=True)
    print(f"BUILD_ALL_DONE total_s={time.monotonic() - t0:.1f}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
