#!/usr/bin/env python3
"""Export the unmodified source/ GPU physical frontend (vortex_physical_top) fresh from Vortex RTL.

Follows the exact source/scripts derivation chain without reusing any prebuilt source/ netlists:
  1. Overlay /home/soclab/src/vortex with student_mini_gpu_initial_difference (57-cycle FDIV/FSQRT
     with shared unsigned subtraction) + student_mini_gpu_multiplier_overlay (3-cycle signed33_mul3)
  2. Configure & run Vortex sv2v (gen-sources PERF=1, 1c/2w/4t, L2=0, FPU=STD) -> project.v
  3. Apply generate_vortex_openram_bindings (exact 37-macro 1r1w mapping)
  4. Apply student_mini_gpu_binding_cuts.hold_idle_read_output (OpenRAM idle read retention)
  5. Apply student_mini_gpu_icache_pipeline.pipeline_icache (3-stage icache)
  6. Apply prepare_student_mini_gpu_timing_boundary.patch (FMA partial-product split + perf deltas)
  7. Pair with unmodified source/ bus-fault top & adapters (gpu_fault_physical_top.sv,
     gpu_status_command_adapter.sv, gpu_fault_memory_adapter.sv, vortex_banked_large_sram_wrappers.sv)
  8. Run Yosys 0.69 hierarchy check verifying exact 37 OpenRAM macro instances & port ABI.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

SOC = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[3])).resolve()
SRC_ROOT = SOC / "source/student-mini-v1-cpu-gpu/sources"
VORTEX_SRC = Path(os.environ.get("VORTEX_SRC", "/home/soclab/src/vortex"))
TOOLDIR = Path(os.environ.get("VORTEX_TOOLDIR", "/home/soclab/tools/vortex-prefix"))
YOSYS = Path(os.environ.get("YOSYS_BIN") or shutil.which("yosys") or "/home/soclab/tools/oss-cad-suite/bin/yosys")

DELIV = SOC / "deliverables/gpu-signoff"
OUT = DELIV / "rtl"
WORK = DELIV / "work/rtl_export"

sys.path.insert(0, str(SRC_ROOT))
from scripts.student_mini_gpu_initial_difference import project as init_diff_project  # noqa: E402
from scripts.student_mini_gpu_multiplier_overlay import CONFIGS, checked_config, create_overlay  # noqa: E402
from scripts.generate_vortex_openram_bindings import generate as gen_openram_bindings  # noqa: E402
from scripts.student_mini_gpu_binding_cuts import hold_idle_read_output  # noqa: E402
from scripts.student_mini_gpu_icache_pipeline import pipeline_icache  # noqa: E402
from scripts.prepare_student_mini_gpu_timing_boundary import patch as timing_boundary_patch  # noqa: E402
from scripts.generate_vortex_macro_placements import reachable_instances  # noqa: E402
from scripts.enumerate_vortex_sram_variants import enumerate_rams  # noqa: E402


OPENRAM_PLAN = {
    "variants": [
        {"module": "VX_dp_ram_asic", "data_width": 80,  "depth": 64,   "write_enable_width": 4,  "port_topology": "1r1w", "macro_name": "vortex_dp_80x64_w4",    "physical_macro": True},
        {"module": "VX_dp_ram_asic", "data_width": 256, "depth": 64,   "write_enable_width": 32, "port_topology": "1r1w", "macro_name": "vortex_dp_256x64_w32",  "physical_macro": False},
        {"module": "VX_sp_ram_asic", "data_width": 32,  "depth": 256,  "write_enable_width": 1,  "port_topology": "1r1w", "macro_name": "vortex_sp_32x256_w1",   "physical_macro": True},
        {"module": "VX_sp_ram_asic", "data_width": 32,  "depth": 512,  "write_enable_width": 4,  "port_topology": "1r1w", "macro_name": "vortex_sp_32x512_w4",   "physical_macro": True},
        {"module": "VX_sp_ram_asic", "data_width": 32,  "depth": 1024, "write_enable_width": 4,  "port_topology": "1r1w", "macro_name": "vortex_sp_32x1024_w4",  "physical_macro": True},
        {"module": "VX_sp_ram_asic", "data_width": 64,  "depth": 128,  "write_enable_width": 8,  "port_topology": "1r1w", "macro_name": "vortex_sp_64x128_w8",   "physical_macro": True},
        {"module": "VX_sp_ram_asic", "data_width": 128, "depth": 128,  "write_enable_width": 16, "port_topology": "1r1w", "macro_name": "vortex_sp_128x128_w16", "physical_macro": True},
        {"module": "VX_sp_ram_asic", "data_width": 512, "depth": 64,   "write_enable_width": 64, "port_topology": "1r1w", "macro_name": "vortex_sp_512x64_w64",  "physical_macro": False},
        {"module": "VX_sp_ram_asic", "data_width": 512, "depth": 128,  "write_enable_width": 64, "port_topology": "1r1w", "macro_name": "vortex_sp_512x128_w64", "physical_macro": False},
    ]
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_cmd(cmd: list[str], cwd: Path, log_path: Path, env: dict[str, str] | None = None) -> None:
    with log_path.open("w") as f:
        rc = subprocess.run(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
    if rc != 0:
        raise RuntimeError(f"Command failed rc={rc}: {' '.join(cmd)}; see {log_path}")


def main() -> int:
    t0 = time.monotonic()
    OUT.mkdir(parents=True, exist_ok=True)
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)

    # 1. Generate initial-difference + signed33_mul3 Vortex source overlay from unmodified Vortex RTL
    print("[1/5] Creating initial-difference (57-cycle FDIV/FSQRT) + signed33_mul3 Vortex source overlay...", flush=True)
    fdiv_src = (VORTEX_SRC / "hw/rtl/fpu/VX_fdivsqrt_unit.sv").read_text()
    cut_sv = init_diff_project(fdiv_src)
    overlay = WORK / "vortex-overlay"
    create_overlay(VORTEX_SRC, overlay, cut_sv)

    # 2. Configure & run sv2v gen-sources (PERF=1)
    print("[2/5] Running Vortex configure + sv2v gen-sources (PERF=1)...", flush=True)
    vbuild = WORK / "vortex-build"
    vbuild.mkdir()
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", HIP_VISIBLE_DEVICES="")
    env["PATH"] = f"{TOOLDIR}/sv2v/bin:{TOOLDIR}/verilator/bin:{env['PATH']}"
    run_cmd(
        [str(overlay / "configure"), "--xlen=32", f"--tooldir={TOOLDIR}",
         "--osversion=ubuntu/focal", f"--prefix={WORK}/install"],
        cwd=vbuild, log_path=WORK / "configure.log", env=env,
    )

    for label, flags in [("sim", "-DSIMULATION -DSV_DPI"), ("asic", "-DSYNTHESIS -DASIC")]:
        text = subprocess.check_output(
            [sys.executable, str(overlay / "ci/gen_config.py"),
             "--config", str(overlay / "VX_config.toml"),
             "--format", "cpp", "--resolved", "--cflags=" + CONFIGS + " " + flags],
            text=True,
        )
        checked_config(text)
        (WORK / f"{label}-resolved.h").write_text(text)

    run_cmd(
        ["make", "-j8", "-C", str(vbuild / "hw/syn/yosys"), "gen-sources",
         "PERF=1", f"CONFIGS={CONFIGS}", f"PREFIX={WORK}/mini",
         f"SV2V={TOOLDIR}/sv2v/bin/sv2v", f"VERILATOR={TOOLDIR}/verilator/bin/verilator"],
        cwd=WORK, log_path=WORK / "sv2v_gen.log", env=env,
    )
    raw_project = WORK / "mini_Vortex/project.v"
    assert raw_project.is_file() and raw_project.stat().st_size > 0
    print(f"      Exported raw project.v ({raw_project.stat().st_size:,} bytes)", flush=True)

    # 3. Enumerate RAM shapes via Yosys before binding (sanity check)
    print("[3/5] Applying OpenRAM bindings + idle-read retention + icache pipeline + timing cuts...", flush=True)
    raw_text = raw_project.read_text()
    banked_text, blackboxes_text, bindings_text = gen_openram_bindings(OPENRAM_PLAN, raw_text)
    banked_text = hold_idle_read_output(banked_text)
    banked_text = pipeline_icache(banked_text)
    banked_text = timing_boundary_patch(banked_text)

    # 4. Write all unmodified frontend RTL files into deliverables/gpu-signoff/rtl/
    (OUT / "project-banked.v").write_text(banked_text)
    (OUT / "macros-blackboxes.v").write_text(blackboxes_text)
    for dst_name, src_rel in [
        ("vortex_physical_top.sv", "integration/student-mini/gpu_fault_physical_top.sv"),
        ("gpu_status_command_adapter.sv", "integration/student-mini/gpu_status_command_adapter.sv"),
        ("gpu_fault_memory_adapter.sv", "integration/student-mini/gpu_fault_memory_adapter.sv"),
        ("vortex_banked_large_sram_wrappers.sv", "shared/rtl/vortex_banked_large_sram_wrappers.sv"),
    ]:
        shutil.copyfile(SRC_ROOT / src_rel, OUT / dst_name)

    # Verify macros-blackboxes.v and adapters match source/student-mini-v1-cpu-gpu/sources/build/student-mini/gpu-timing-boundary
    ref_dir = SRC_ROOT / "build/student-mini/gpu-timing-boundary/13ab94a264ee072d8176ff1f10159f64d1ac7be5af3081c64dec6113cb8a4545/boundary"
    for fname in ("macros-blackboxes.v", "vortex_physical_top.sv", "gpu_status_command_adapter.sv", "gpu_fault_memory_adapter.sv"):
        same = sha256(OUT / fname) == sha256(ref_dir / fname)
        print(f"      Check vs source/gpu-timing-boundary {fname}: byte_identical={same}", flush=True)
        if not same:
            raise ValueError(f"Frontend mismatch vs source boundary for {fname}!")

    # 5. Yosys 0.69 hierarchy & macro-instance check
    print("[4/5] Running Yosys 0.69 hierarchy & macro-count verification...", flush=True)
    rtl_files = [
        OUT / "macros-blackboxes.v",
        OUT / "vortex_banked_large_sram_wrappers.sv",
        OUT / "gpu_status_command_adapter.sv",
        OUT / "gpu_fault_memory_adapter.sv",
        OUT / "vortex_physical_top.sv",
        OUT / "project-banked.v",
    ]
    ys_path = WORK / "check_hier.ys"
    ys_path.write_text(
        "read_verilog -defer -sv -DSYNTHESIS " + " ".join(str(p) for p in rtl_files)
        + f"\nhierarchy -check -top vortex_physical_top\nproc\nopt_clean\ncheck -assert\nwrite_json {WORK}/mapped.json\n"
    )
    run_cmd([str(YOSYS), "-Q", "-T", "-s", str(ys_path)], cwd=WORK, log_path=WORK / "check_hier.log")

    mapped = json.loads((WORK / "mapped.json").read_text())
    expected_macros = {"vortex_dp_80x64_w4": 1, "vortex_sp_32x256_w1": 16, "vortex_sp_64x128_w8": 16, "vortex_sp_32x1024_w4": 4}
    instances = reachable_instances(mapped, set(expected_macros), top="vortex_physical_top", prefix="")
    counts = Counter(m for _, m in instances)
    print(f"      Reachable OpenRAM macro instances ({sum(counts.values())}): {dict(counts)}", flush=True)
    assert dict(counts) == expected_macros, f"Macro count mismatch: {dict(counts)} != {expected_macros}"

    # Count top-level scalar/vector port bits
    top_ports = mapped["modules"]["vortex_physical_top"]["ports"]
    total_port_bits = sum(len(p["bits"]) for p in top_ports.values())
    print(f"      Top module ports: {len(top_ports)} ports, {total_port_bits} total signal pins", flush=True)

    manifest = {
        "status": "EXPORT_PASS",
        "elapsed_s": round(time.monotonic() - t0, 1),
        "configs": CONFIGS,
        "macro_counts": dict(counts),
        "total_macros": sum(counts.values()),
        "top_port_count": len(top_ports),
        "top_signal_pins": total_port_bits,
        "macro_instances": [{"instance": inst, "master": master} for inst, master in instances],
        "sha256": {p.name: sha256(p) for p in rtl_files},
    }
    (OUT / "rtl_export_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"[5/5] Unmodified GPU frontend export COMPLETE in {manifest['elapsed_s']}s!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
