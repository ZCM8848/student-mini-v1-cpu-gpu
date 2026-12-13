#!/usr/bin/env python3
"""Fresh 1000-case Vortex GPU RTL (RTLSIM) verification suite.

Builds a clean, isolated Vortex 3.0 RTLSIM runtime (1 core / 2 warps / 4 threads,
STD FPU, no L2) with simulator-side bus-fault witness (rtlsim_shim.sv fault_o +
processor.cpp status readout), generates input-only inputs.bin directly from
read-only source/ vectors.jsonl, compiles student_mini.cu fresh, executes all
1000 cases (970 non-fault in parallel shards + 30 individual bus-fault cases)
on Vortex RTL RTLSIM, and verifies 1000/1000 exact match against vectors.jsonl.

Does NOT read source/ data/records/*.jsonl or reuse any prior run transcripts.
"""
from __future__ import annotations

from collections import Counter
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
HERE = DELIV / "rtl_verify/test1000"
WORK = DELIV / "work/test1000_build"

sys.path.insert(0, str(SRC_ROOT))
from scripts.export_student_mini_input import encode  # noqa: E402
from scripts.assemble_student_mini_gpu_results import PATTERN, join as gpu_join  # noqa: E402
from scripts.assemble_student_mini_cpu_results import STATUS  # noqa: E402

CONFIGS = "-DVX_CFG_NUM_CORES=1 -DVX_CFG_NUM_WARPS=2 -DVX_CFG_NUM_THREADS=4 -DVX_CFG_FPU_TYPE=STD"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_cmd(cmd: list[str], cwd: Path, env: dict[str, str] | None = None, log_path: Path | None = None) -> int:
    if log_path:
        with log_path.open("w") as f:
            p = subprocess.run(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT)
            return p.returncode
    p = subprocess.run(cmd, cwd=cwd, env=env)
    return p.returncode


def prepare_overlay_vortex(overlay_dir: Path) -> None:
    if overlay_dir.exists():
        shutil.rmtree(overlay_dir)
    overlay_dir.mkdir(parents=True)
    for src in VORTEX_SRC.iterdir():
        if src.is_file() or src.is_symlink():
            (overlay_dir / src.name).symlink_to(src)
    for sub in ("hw", "sw", "sim", "ci", "third_party", "tests"):
        src = VORTEX_SRC / sub
        if not src.exists():
            continue
        if sub == "sim":
            sim_dir = overlay_dir / "sim"
            sim_dir.mkdir()
            for child in src.iterdir():
                if child.name == "rtlsim":
                    shutil.copytree(child, sim_dir / "rtlsim")
                elif child.is_dir():
                    shutil.copytree(child, sim_dir / child.name, symlinks=True, copy_function=os.symlink)
                else:
                    (sim_dir / child.name).symlink_to(child)
        else:
            shutil.copytree(src, overlay_dir / sub, symlinks=True, copy_function=os.symlink)
    sim_dir = overlay_dir / "sim"

    # Patch rtlsim_shim.sv with simulator-side bus-fault witness (fault_o)
    shim_path = sim_dir / "rtlsim/rtlsim_shim.sv"
    shim = shim_path.read_text()
    old_port = "    input  wire                             start,\n    output wire                             busy\n);"
    new_port = "    input  wire                             start,\n    output wire                             busy,\n    output wire                             fault_o\n);"
    assert shim.count(old_port) == 1, "unexpected rtlsim_shim.sv port block"
    shim = shim.replace(old_port, new_port, 1)

    old_busy = "        .busy           (busy)\n    );"
    new_busy = """        .busy           (busy)
    );

    // Simulator-side bus-fault witness: detects read to unmapped window 0xE0000000
    // (line address 0x03800000..0x0380003F). Sticky per launch, cleared on start.
    wire [VX_MEM_PORTS-1:0] fault_req;
    for (genvar fp = 0; fp < VX_MEM_PORTS; fp++) begin : g_fault_decode
        assign fault_req[fp] = vx_mem_req_valid[fp] && vx_mem_req_ready[fp]
            && !vx_mem_req_rw[fp]
            && (((vx_mem_req_addr[fp] >= 32'h03800000) && (vx_mem_req_addr[fp] < 32'h03800040))
             || ((vx_mem_req_addr[fp] >= 32'hE0000000) && (vx_mem_req_addr[fp] < 32'hE0001000)));
    end
    reg fault_q;
    always @(posedge clk) begin
        if (reset) fault_q <= 1'b0;
        else if (start) fault_q <= 1'b0;
        else if (|fault_req) fault_q <= 1'b1;
    end
    assign fault_o = fault_q;"""
    assert shim.count(old_busy) == 1, "unexpected rtlsim_shim.sv busy hook"
    shim = shim.replace(old_busy, new_busy, 1)
    shim_path.write_text(shim)

    # Patch processor.cpp to print device bus-fault status after each launch
    proc_path = sim_dir / "rtlsim/processor.cpp"
    proc = proc_path.read_text()
    old_flush = "    if (cout_drainer) cout_drainer->tick(); // final flush\n\n    this->cout_flush();\n  }"
    new_flush = """    if (cout_drainer) cout_drainer->tick(); // final flush

    this->cout_flush();
    std::cout << "STUDENT_GPU_DEVICE_STATUS fault="
              << (uint32_t)device_->fault_o
              << " busy=" << (uint32_t)device_->busy << std::endl;
  }"""
    assert proc.count(old_flush) == 1, "unexpected processor.cpp flush hook"
    proc = proc.replace(old_flush, new_flush, 1)
    proc_path.write_text(proc)


def build_vortex_and_kernel(overlay_dir: Path, vbuild: Path, kdir: Path) -> None:
    env = dict(os.environ)
    env["PATH"] = f"{TOOLDIR}/verilator/bin:{TOOLDIR}/riscv32-gnu-toolchain/bin:{env['PATH']}"
    env["CUDA_VISIBLE_DEVICES"] = ""
    env["HIP_VISIBLE_DEVICES"] = ""

    # 1. Configure Vortex build
    if vbuild.exists():
        shutil.rmtree(vbuild)
    vbuild.mkdir(parents=True, exist_ok=True)
    rc = run_cmd(
        [str(overlay_dir / "configure"), "--xlen=32", f"--tooldir={TOOLDIR}",
         "--osversion=ubuntu/focal", f"--prefix={WORK}/install"],
        cwd=vbuild, env=env, log_path=WORK / "configure.log",
    )
    if rc != 0:
        raise RuntimeError(f"vortex configure failed rc={rc}; see {WORK}/configure.log")

    # Build top-level hw/sw headers + kernel + stub + fault-capable rtlsim
    rc = run_cmd(["make", "-j32", "-C", str(vbuild / "hw")], cwd=vbuild, env=env, log_path=WORK / "build_hw.log")
    if rc != 0:
        raise RuntimeError(f"make hw failed rc={rc}; see {WORK}/build_hw.log")

    # 2. Build kernel lib, stub runtime, and fault-capable rtlsim runtime
    for sub, target_env_extra, logname in [
        ("sw/kernel", {}, "build_kernel.log"),
        ("sw/runtime/stub", {"DESTDIR": str(vbuild / "sw/runtime")}, "build_stub.log"),
        ("sw/runtime/rtlsim", {"DESTDIR": str(vbuild / "sw/runtime"), "CONFIGS": CONFIGS}, "build_rtlsim.log"),
    ]:
        sub_env = dict(env, **target_env_extra)
        rc = run_cmd(
            ["make", "-j32", "-C", str(vbuild / sub), f"VORTEX_HOME={overlay_dir}", f"CONFIGS={CONFIGS}"],
            cwd=vbuild, env=sub_env, log_path=WORK / logname,
        )
        if rc != 0:
            raise RuntimeError(f"make {sub} failed rc={rc}; see {WORK}/{logname}")

    # 3. Generate student_mini.cu fresh from source/ (fault-capable host)
    kdir.mkdir(parents=True, exist_ok=True)
    prefix = (SRC_ROOT / "integration/vortex/platform_full.cu").read_text().split(
        '#include "../../software/include/platform_case_runtime.h"'
    )[0]
    prefix = prefix.replace(
        '../../software/include/numeric_luts.h',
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
    (kdir / "common.h").write_text("// Input-only fresh GPU 1000-case verification harness.\n")

    # Compile device_compat.o and kernel_compat/libvortex2.a
    (kdir / "kernel_compat").mkdir(exist_ok=True)
    rc = run_cmd(
        [f"{TOOLDIR}/riscv32-gnu-toolchain/bin/riscv32-unknown-elf-g++",
         "-march=rv32imaf", "-mabi=ilp32f", "-O2", "-ffreestanding", "-fno-builtin",
         "-fno-exceptions", "-fno-rtti", "-c", "device_compat.cc", "-o", "device_compat.o"],
        cwd=kdir, env=env, log_path=WORK / "device_compat.log",
    )
    if rc != 0:
        raise RuntimeError(f"device_compat compile failed rc={rc}")
    shutil.copyfile(vbuild / "sw/kernel/libvortex2.a", kdir / "kernel_compat/libvortex2.a")
    rc = run_cmd(
        [f"{TOOLDIR}/riscv32-gnu-toolchain/bin/riscv32-unknown-elf-gcc-ar",
         "rcs", "kernel_compat/libvortex2.a", "device_compat.o"],
        cwd=kdir, env=env,
    )
    if rc != 0:
        raise RuntimeError(f"gcc-ar failed rc={rc}")

    # Build student_mini host binary with embedded SPIR-V via chipStar cucc
    makefile = f"""VORTEX_BUILD := {vbuild}
VORTEX_HOME := {overlay_dir}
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
    rc = run_cmd(["make", "-j4", "student_mini"], cwd=kdir, env=env, log_path=WORK / "build_student_mini.log")
    if rc != 0:
        raise RuntimeError(f"student_mini compile failed rc={rc}; see {WORK}/build_student_mini.log")


def make_run_env(overlay_dir: Path, vbuild: Path, kdir: Path, cache_dir: Path) -> dict[str, str]:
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
        f"-I{overlay_dir}/sw/kernel/include -DVX_CFG_XLEN=32 -DVX_CFG_XLEN_32 "
        f"-DNDEBUG -D__VORTEX__ -Xclang -target-feature -Xclang +xvortex "
        f"-Xclang -target-feature -Xclang +zicond -mllvm -disable-loop-idiom-all "
        f"-march=rv32imaf -mabi=ilp32f"
    )
    vx_ldflags = (
        f"{kdir}/device_compat.o -fuse-ld=lld -Wl,-z,norelro "
        f"-Wl,-Bstatic,--gc-sections,-T{overlay_dir}/sw/kernel/scripts/link32.ld,"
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
        "POCL_VORTEX_BINTOOL": f"OBJCOPY={llvm}/bin/llvm-objcopy {overlay_dir}/sw/kernel/scripts/vxbin.py",
        "POCL_VORTEX_CFLAGS": vx_cflags,
        "POCL_VORTEX_LDFLAGS": vx_ldflags,
        "LD_LIBRARY_PATH": f"/usr/lib/x86_64-linux-gnu:{chip}/lib:{pocl}/lib:{vbuild}/sw/runtime:{llvm}/lib",
        "VORTEX_DRIVER": "rtlsim",
    })
    return env


def run_shard(name: str, start: int, count: int, expect_fault: bool, overlay_dir: Path, vbuild: Path, kdir: Path, inputs_bin: Path, logs_dir: Path) -> dict:
    run_dir = WORK / "runs" / name
    run_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = run_dir / "cache"
    cache_dir.mkdir(exist_ok=True)
    env = make_run_env(overlay_dir, vbuild, kdir, cache_dir)
    log_path = logs_dir / f"{name}.log"
    t0 = time.monotonic()
    rc = run_cmd([str(kdir / "student_mini"), str(inputs_bin), str(start), str(count)], cwd=run_dir, env=env, log_path=log_path)
    elapsed = time.monotonic() - t0
    if rc != 0:
        raise RuntimeError(f"Shard {name} ({start}+{count}) failed rc={rc}; see {log_path}")
    text = log_path.read_text(errors="replace")
    faults = [int(x) for x in re.findall(r"^STUDENT_GPU_DEVICE_STATUS fault=(\d+) busy=0$", text, re.M)]
    perf_m = re.search(r"^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$", text, re.M)
    complete_m = re.search(r"^STUDENT_GPU_COMPLETE start=(\d+) count=(\d+)$", text, re.M)
    if not complete_m or int(complete_m[1]) != start or int(complete_m[2]) != count:
        raise RuntimeError(f"Incomplete shard {name}: {log_path}")
    if not faults:
        raise RuntimeError(f"Missing STUDENT_GPU_DEVICE_STATUS in {log_path}")
    max_fault = max(faults)
    if expect_fault and max_fault != 1:
        raise RuntimeError(f"Expected fault=1 on {name}, got {faults}")
    if (not expect_fault) and max_fault != 0:
        raise RuntimeError(f"Unexpected spurious fault=1 on non-fault shard {name}: {faults}")

    parsed = {}
    for line in text.splitlines():
        if not line.startswith("STUDENT_GPU "):
            continue
        m = PATTERN.fullmatch(line)
        if not m:
            raise ValueError(f"Malformed GPU record in {log_path}: {line}")
        ordinal, status_code, primitive, bits, selected = m.groups()
        ordinal = int(ordinal)
        status_code = int(status_code)
        actual_status = STATUS[status_code]
        if expect_fault:
            if status_code != 6:
                raise ValueError(f"Fault ordinal {ordinal} expected kernel status=6, got {status_code}")
            actual_status = "BUS_ERROR"
        values = [int(v, 16) for v in bits.split(",") if v]
        parsed[ordinal] = dict(
            ordinal=ordinal,
            actual_status=actual_status,
            kernel_status=status_code,
            device_fault=max_fault,
            primitive=int(primitive),
            actual_bits=values,
            actual=[struct.unpack("<f", struct.pack("<I", v << 16))[0] for v in values],
            selected=[int(v) for v in selected.split(",") if v],
        )
    if set(parsed.keys()) != set(range(start, start + count)):
        raise RuntimeError(f"Missing ordinals in shard {name}")
    return {
        "name": name,
        "start": start,
        "count": count,
        "expect_fault": expect_fault,
        "device_fault": max_fault,
        "instrs": int(perf_m[1]) if perf_m else 0,
        "cycles": int(perf_m[2]) if perf_m else 0,
        "ipc": float(perf_m[3]) if perf_m else 0.0,
        "elapsed_s": round(elapsed, 2),
        "log": str(log_path),
        "records": parsed,
    }


def main() -> int:
    t_start = time.monotonic()
    HERE.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    logs_dir = HERE / "shard_logs"
    logs_dir.mkdir(exist_ok=True)

    # 1. Load vectors.jsonl (oracle/input corpus) and generate fresh inputs.bin
    goldens = [json.loads(line) for line in VECTORS.read_text().splitlines()]
    assert len(goldens) == 1000, f"expected 1000 vectors, got {len(goldens)}"
    inputs_bin = HERE / "inputs.bin"
    inputs_bin.write_bytes(b"".join(encode(item, i) for i, item in enumerate(goldens)))
    print(f"[1/4] Generated fresh inputs.bin ({inputs_bin.stat().st_size} bytes, sha256={sha256(inputs_bin)[:16]}...)", flush=True)

    # Identify exact fault ordinals from input flags (inject_dma_error == True)
    fault_ordinals = sorted(i for i, item in enumerate(goldens) if item["inputs"]["protocol"]["inject_dma_error"])
    print(f"      Fault-injection ordinals ({len(fault_ordinals)}): {fault_ordinals}", flush=True)

    # 2. Prepare overlay & build fresh Vortex RTLSIM + student_mini
    overlay_dir = WORK / "vortex-overlay"
    vbuild = WORK / "vortex-build"
    kdir = WORK / "student_mini"
    print("[2/4] Building fresh Vortex 3.0 RTLSIM + student_mini binary...", flush=True)
    prepare_overlay_vortex(overlay_dir)
    build_vortex_and_kernel(overlay_dir, vbuild, kdir)
    print(f"      Build complete in {time.monotonic() - t_start:.1f}s", flush=True)

    # 3. Partition 0..999 into non-fault shards (<=80 cases each) + 30 individual fault runs
    fault_set = set(fault_ordinals)
    jobs: list[tuple[str, int, int, bool]] = []
    i = 0
    while i < len(goldens):
        if i in fault_set:
            jobs.append((f"fault_{i:03d}", i, 1, True))
            i += 1
        else:
            j = i
            while j < len(goldens) and j not in fault_set and (j - i) < 80:
                j += 1
            jobs.append((f"shard_{i:03d}_{j-1:03d}", i, j - i, False))
            i = j

    print(f"[3/4] Running {len(jobs)} RTLSIM jobs (covering all 1000 cases) with 16 parallel workers...", flush=True)
    all_records: dict[int, dict] = {}
    shard_summaries: list[dict] = []
    with ThreadPoolExecutor(max_workers=16) as pool:
        futs = {
            pool.submit(run_shard, name, start, count, exp_f, overlay_dir, vbuild, kdir, inputs_bin, logs_dir): name
            for name, start, count, exp_f in jobs
        }
        done = 0
        for fut in as_completed(futs):
            res = fut.result()
            done += 1
            all_records.update(res.pop("records"))
            shard_summaries.append(res)
            print(
                f"      [{done:02d}/{len(jobs)}] {res['name']} ({res['count']} cases, fault={res['device_fault']}): "
                f"cycles={res['cycles']:,} instrs={res['instrs']:,} ({res['elapsed_s']}s)",
                flush=True,
            )

    # 4. Join & validate all 1000 records against vectors.jsonl goldens
    actuals = [all_records[idx] for idx in range(len(goldens))]
    joined = gpu_join(goldens, actuals)
    obs = [r["observation"] for r in joined["records"]]
    n_pass = sum(o.get("numeric_match") is True for o in obs)
    n_fail = sum(o.get("numeric_match") is False for o in obs)
    n_unsup = sum(o.get("actual_status") == "UNSUPPORTED_BUS_INJECTION" for o in obs)
    by_status = Counter(o["actual_status"] for o in obs)
    by_op = {}
    for op in ("p1", "p2", "p3"):
        op_obs = [o for o in obs if o["operator"] == op]
        by_op[op] = {
            "total": len(op_obs),
            "pass": sum(o.get("numeric_match") is True for o in op_obs),
            "fail": sum(o.get("numeric_match") is False for o in op_obs),
            "bus_error": sum(o.get("actual_status") == "BUS_ERROR" for o in op_obs),
        }

    total_cycles = sum(s["cycles"] for s in shard_summaries)
    total_instrs = sum(s["instrs"] for s in shard_summaries)
    nonfault_cycles = sum(s["cycles"] for s in shard_summaries if not s["expect_fault"])
    nonfault_instrs = sum(s["instrs"] for s in shard_summaries if not s["expect_fault"])
    fault_cycles = sum(s["cycles"] for s in shard_summaries if s["expect_fault"])
    fault_instrs = sum(s["instrs"] for s in shard_summaries if s["expect_fault"])
    total_elapsed = time.monotonic() - t_start

    summary = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "platform": "gpu",
        "backend": "vortex-3.0-rtlsim-fresh",
        "config": {"cores": 1, "warps": 2, "threads": 4, "l2": False, "fpu": "STD", "xlen": 32},
        "total_cases": len(goldens),
        "passed": n_pass,
        "failed": n_fail,
        "unsupported": n_unsup,
        "strict_1000_pass": (n_pass == 1000 and n_fail == 0 and n_unsup == 0),
        "by_operator": by_op,
        "by_status": dict(sorted(by_status.items())),
        "perf_total": {
            "cycles": total_cycles,
            "instrs": total_instrs,
            "ipc": round(total_instrs / total_cycles, 4) if total_cycles else 0.0,
        },
        "perf_nonfault_970": {
            "cycles": nonfault_cycles,
            "instrs": nonfault_instrs,
            "ipc": round(nonfault_instrs / nonfault_cycles, 4) if nonfault_cycles else 0.0,
        },
        "perf_fault_30": {
            "cycles": fault_cycles,
            "instrs": fault_instrs,
            "ipc": round(fault_instrs / fault_cycles, 4) if fault_cycles else 0.0,
        },
        "wall_seconds": round(total_elapsed, 2),
        "inputs_bin_sha256": sha256(inputs_bin),
        "vectors_sha256": sha256(VECTORS),
        "shards": sorted(shard_summaries, key=lambda x: x["start"]),
    }

    (HERE / "test1000_gpu_results.json").write_text(json.dumps(summary, indent=2) + "\n")

    log_lines = [
        "=== Fresh Vortex 3.0 GPU RTL (RTLSIM) 1000-Case Verification ===",
        f"Timestamp: {summary['generated_at']}",
        f"Config: 1 core / 2 warps / 4 threads / STD FPU / no L2 (RV32IMAF)",
        f"Summary: PASS={n_pass}, FAIL={n_fail}, UNSUPPORTED={n_unsup} (Total={n_pass}/{len(goldens)})",
        f"Strict 1000/1000: {summary['strict_1000_pass']}",
        f"By operator: P1({by_op['p1']['pass']}/{by_op['p1']['total']}, bus_err={by_op['p1']['bus_error']}), "
        f"P2({by_op['p2']['pass']}/{by_op['p2']['total']}, bus_err={by_op['p2']['bus_error']}), "
        f"P3({by_op['p3']['pass']}/{by_op['p3']['total']}, bus_err={by_op['p3']['bus_error']})",
        f"By status: {dict(sorted(by_status.items()))}",
        f"Non-fault 970 cases (all fault=0): cycles={nonfault_cycles:,}, instrs={nonfault_instrs:,}, IPC={summary['perf_nonfault_970']['ipc']}",
        f"Fault-injected 30 cases (all fault=1, status=6->BUS_ERROR): cycles={fault_cycles:,}, instrs={fault_instrs:,}, IPC={summary['perf_fault_30']['ipc']}",
        f"Total 1000 cases: cycles={total_cycles:,}, instrs={total_instrs:,}, IPC={summary['perf_total']['ipc']}",
        f"Wall time: {total_elapsed:.1f}s",
    ]
    log_out = "\n".join(log_lines) + "\n"
    (HERE / "test1000_gpu_rtl.log").write_text(log_out)
    print("\n" + log_out, flush=True)
    return 0 if summary["strict_1000_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
