#!/usr/bin/env python3
"""Step 4: GPU kernel bottleneck profiling using SimX commit-PC histogram mapped to kernel ELF symbols.
Profiles P1 (ord 0, 10), P2 (ord 330, 340), and P3 (ord 660, 670, 700, 800).
Writes: gpu_evidence/results/baseline/profiling/gpu_profiling.json
"""
from __future__ import annotations

from collections import defaultdict
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

SOC = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[4])).resolve()
VECTORS = SOC / "source/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl"
VORTEX_SRC = Path(os.environ.get("VORTEX_SRC", "/home/soclab/src/vortex"))
TOOLDIR = Path(os.environ.get("VORTEX_TOOLDIR", "/home/soclab/tools/vortex-prefix"))
OCL_VENDORS = Path(os.environ.get("OCL_ICD_VENDORS", "/home/casey/nano-run/opencl/vendors"))

DELIV = SOC / "deliverables/gpu-signoff"
EVID = DELIV / "gpu_evidence"
WORK = EVID / "work"
TMP = EVID / "tmp/prof"
INPUTS_BIN = DELIV / "rtl_verify/test1000/inputs.bin"

CONFIGS = "-DVX_CFG_NUM_CORES=1 -DVX_CFG_NUM_WARPS=2 -DVX_CFG_NUM_THREADS=4 -DVX_CFG_FPU_TYPE=STD"
PROF_CASES = [0, 10, 330, 340, 660, 670, 700, 800]


def patch_and_build_simx_profiler() -> tuple[Path, Path]:
    overlay = WORK / "vortex_phys_trace/vortex-overlay"
    vbuild = WORK / "vortex_phys_trace/vortex-build"
    core_cpp = overlay / "sim/simx/core.cpp"
    orig_text = (VORTEX_SRC / "sim/simx/core.cpp").read_text()

    text = orig_text
    if "<cstdio>" not in text:
        text = text.replace("#include <cstring>\n", "#include <cstring>\n#include <cstdio>\n#include <cstdlib>\n", 1)

    old_instr = "        // track committed instructions\n        perf_stats_.instrs += 1;"
    new_instr = (
        "        // track committed instructions + commit-PC histogram\n"
        "        perf_stats_.instrs += 1;\n"
        "        auto &pc_entry = pc_hist_[trace->PC];\n"
        "        pc_entry.first += 1;\n"
        "        pc_entry.second += trace->tmask.count();"
    )
    assert text.count(old_instr) == 1
    text = text.replace(old_instr, new_instr, 1)

    old_end_impl = "  PoolAllocator<instr_trace_t, 64> trace_pool_;\n"
    new_end_impl = (
        "  PoolAllocator<instr_trace_t, 64> trace_pool_;\n"
        "  std::unordered_map<uint64_t, std::pair<uint64_t, uint64_t>> pc_hist_;\n"
        "public:\n"
        "  ~Impl() {\n"
        "    if (const char *out_p = std::getenv(\"SIMX_PC_HIST_OUT\")) {\n"
        "      if (FILE *fp = std::fopen(out_p, \"w\")) {\n"
        "        for (const auto &kv : pc_hist_) {\n"
        "          std::fprintf(fp, \"0x%llx %llu %llu\\n\", (unsigned long long)kv.first,\n"
        "                       (unsigned long long)kv.second.first, (unsigned long long)kv.second.second);\n"
        "        }\n"
        "        std::fclose(fp);\n"
        "      }\n"
        "    }\n"
        "  }\n"
        "private:\n"
    )
    assert text.count(old_end_impl) == 1
    text = text.replace(old_end_impl, new_end_impl, 1)

    if core_cpp.is_symlink() or core_cpp.exists():
        core_cpp.unlink()
    core_cpp.write_text(text)

    env = dict(os.environ, TMPDIR=str(EVID / "tmp"), CUDA_VISIBLE_DEVICES="", HIP_VISIBLE_DEVICES="")
    env["PATH"] = f"{TOOLDIR}/verilator/bin:{TOOLDIR}/riscv32-gnu-toolchain/bin:{env['PATH']}"
    rc = subprocess.run(
        ["make", "-j16", "-C", str(vbuild / "sw/runtime/simx"),
         f"VORTEX_HOME={overlay}", f"CONFIGS={CONFIGS}", "PERF=1", f"DESTDIR={vbuild}/sw/runtime"],
        cwd=vbuild, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    assert rc.returncode == 0, f"simx rebuild failed:\n{rc.stdout}"
    return overlay, vbuild


def parse_elf_symbols(elf_path: Path) -> list[tuple[int, int, str]]:
    llvm_nm = TOOLDIR / "llvm-vortex/bin/llvm-nm"
    out = subprocess.check_output([str(llvm_nm), "-n", "-S", "--defined-only", "-C", str(elf_path)], text=True)
    syms = []
    for line in out.splitlines():
        parts = line.split(None, 3)
        if len(parts) < 4:
            continue
        addr_s, size_s, stype, name = parts
        if stype not in ("t", "T", "W", "w"):
            continue
        addr = int(addr_s, 16)
        size = int(size_s, 16)
        if size > 0:
            syms.append((addr, addr + size, name))
    syms.sort()
    return syms


def lookup_symbol_dwarf(pcs: list[int], elf_path: Path, syms: list[tuple[int, int, str]]) -> dict[int, str]:
    sym_tool = TOOLDIR / "llvm-vortex/bin/llvm-symbolizer"
    if sym_tool.is_file():
        inp = "\n".join(f"0x{pc:x}" for pc in pcs) + "\n"
        out = subprocess.check_output(
            [str(sym_tool), "--obj", str(elf_path), "--inlines", "--demangle", "--output-style=JSON"],
            input=inp, text=True,
        )
        res = {}
        for line in out.splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            pc = int(item["Address"], 16)
            frames = item.get("Symbol", [])
            # Pick innermost non-empty function name, skip STL/builtins if caller in student_mini exists
            fn = frames[0]["FunctionName"] if frames else ""
            if not fn or fn == "??":
                fn = lookup_symbol(pc, syms)
            res[pc] = fn
        return res
    return {pc: lookup_symbol(pc, syms) for pc in pcs}


def lookup_symbol(pc: int, syms: list[tuple[int, int, str]]) -> str:
    # Binary search over (start, end, name)
    lo, hi = 0, len(syms) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        s, e, name = syms[mid]
        if s <= pc < e:
            return name
        if pc < s:
            hi = mid - 1
        else:
            lo = mid + 1
    # Fallback to nearest preceding symbol within 4 KiB
    best = None
    for s, _, name in syms:
        if s <= pc:
            best = (s, name)
        else:
            break
    if best and (pc - best[0]) < 4096:
        return best[1]
    return f"unknown_0x{pc:x}"


def build_prof_binary(overlay: Path, vbuild: Path) -> Path:
    bdir = TMP / "bin_build"
    if bdir.exists():
        shutil.rmtree(bdir)
    bdir.mkdir(parents=True)
    kdir = WORK / "student_mini"
    for name in ("student_mini.cu", "device_compat.cc", "common.h", "device_compat.o"):
        shutil.copy2(kdir / name, bdir / name)
    shutil.copytree(kdir / "kernel_compat", bdir / "kernel_compat")
    mf = (kdir / "Makefile").read_text().replace(
        "HIPCC_FLAGS += -O2",
        "HIPCC_FLAGS += -O2 -g",
    )
    (bdir / "Makefile").write_text(mf)
    env = dict(os.environ, TMPDIR=str(EVID / "tmp"), CUDA_VISIBLE_DEVICES="", HIP_VISIBLE_DEVICES="")
    env["PATH"] = f"{TOOLDIR}/verilator/bin:{TOOLDIR}/riscv32-gnu-toolchain/bin:{env['PATH']}"
    rc = subprocess.run(["make", "-j4", "student_mini"], cwd=bdir, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    assert rc.returncode == 0, f"prof binary build failed:\n{rc.stdout}"
    return bdir / "student_mini"


def profile_case(ordinal: int, overlay: Path, vbuild: Path, prof_bin: Path) -> dict:
    rdir = TMP / f"ord_{ordinal:04d}"
    if rdir.exists():
        shutil.rmtree(rdir)
    rdir.mkdir(parents=True)
    cache = rdir / "cache"
    cache.mkdir()

    kdir = WORK / "student_mini"
    llvm = TOOLDIR / "llvm-vortex"
    chip = TOOLDIR / "chipstar"
    pocl = TOOLDIR / "pocl"
    rv = TOOLDIR / "riscv32-gnu-toolchain"
    sysroot = rv / "riscv32-unknown-elf"
    libc = TOOLDIR / "libc32"
    libcrt = TOOLDIR / "libcrt32"

    elf_out = rdir / "kernel.elf"
    hist_out = rdir / "pc_hist.txt"
    wrapper = rdir / "vxbin_wrap.sh"
    wrapper.write_text(f"""#!/bin/bash
cp -f "$1" "{elf_out}"
export OBJCOPY="{llvm}/bin/llvm-objcopy"
exec "{overlay}/sw/kernel/scripts/vxbin.py" "$@"
""")
    wrapper.chmod(0o755)

    vx_cflags = (
        f"-O2 -g -ffp-contract=off -I{vbuild}/sw -mllvm -vortex-branch-divergence=0 "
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
    env = dict(os.environ, TMPDIR=str(EVID / "tmp"), CUDA_VISIBLE_DEVICES="", HIP_VISIBLE_DEVICES="")
    env["PATH"] = f"{rv}/bin:{env['PATH']}"
    env.update({
        "CHIP_BE": "opencl", "CHIP_MODULE_CACHE_DIR": str(cache), "POCL_CACHE_DIR": str(cache / "pocl"),
        "OCL_ICD_VENDORS": str(OCL_VENDORS), "HIP_CLANG_PATH": str(llvm / "bin"),
        "POCL_IGNORE_CL_STD": "1", "POCL_VORTEX_XLEN": "32", "LLVM_PREFIX": str(llvm),
        "POCL_PATH_LLVM_SPIRV": str(llvm / "bin/llvm-spirv"),
        "POCL_VORTEX_BINTOOL": str(wrapper),
        "POCL_VORTEX_CFLAGS": vx_cflags, "POCL_VORTEX_LDFLAGS": vx_ldflags,
        "LD_LIBRARY_PATH": f"/usr/lib/x86_64-linux-gnu:{chip}/lib:{pocl}/lib:{vbuild}/sw/runtime:{llvm}/lib",
        "VORTEX_DRIVER": "simx", "VORTEX_PROFILING": "0",
        "SIMX_PC_HIST_OUT": str(hist_out),
    })

    log_p = rdir / "simx.log"
    with log_p.open("w") as f:
        rc = subprocess.run([str(prof_bin), str(INPUTS_BIN), str(ordinal), "1"],
                            cwd=rdir, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=300).returncode
    assert rc == 0, f"SimX failed ord={ordinal}: {(log_p.read_text()[-500:])}"
    assert elf_out.is_file() and hist_out.is_file(), f"Missing elf/hist ord={ordinal}"

    syms = parse_elf_symbols(elf_out)
    raw_entries = []
    for line in hist_out.read_text().splitlines():
        parts = line.split()
        if len(parts) == 3:
            raw_entries.append((int(parts[0], 16), int(parts[1]), int(parts[2])))
    pc_map = lookup_symbol_dwarf([pc for pc, _, _ in raw_entries], elf_out, syms)
    by_fn_warp = defaultdict(int)
    by_fn_thr = defaultdict(int)
    total_warp = total_thr = 0
    for pc, w_cnt, t_cnt in raw_entries:
        fn = pc_map[pc]
        by_fn_warp[fn] += w_cnt
        by_fn_thr[fn] += t_cnt
        total_warp += w_cnt
        total_thr += t_cnt

    funcs = []
    for fn, w_cnt in sorted(by_fn_warp.items(), key=lambda x: -x[1]):
        funcs.append({
            "name": fn,
            "warp_instrs": w_cnt,
            "warp_pct": round(100.0 * w_cnt / total_warp, 3) if total_warp else 0.0,
            "thread_instrs": by_fn_thr[fn],
            "thread_pct": round(100.0 * by_fn_thr[fn] / total_thr, 3) if total_thr else 0.0,
        })

    shutil.rmtree(rdir)
    return {
        "ordinal": ordinal,
        "total_warp_instrs": total_warp,
        "total_thread_instrs": total_thr,
        "functions": funcs,
    }


def main() -> int:
    t0 = time.monotonic()
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True)

    goldens = [json.loads(l) for l in VECTORS.read_text().splitlines() if l.strip()]
    print("[1/2] Patching and rebuilding SimX commit-PC profiler...", flush=True)
    overlay, vbuild = patch_and_build_simx_profiler()
    prof_bin = build_prof_binary(overlay, vbuild)

    print(f"[2/2] Profiling {len(PROF_CASES)} GPU cases ({PROF_CASES})...", flush=True)
    case_reports = []
    for o in PROF_CASES:
        r = profile_case(o, overlay, vbuild, prof_bin)
        g = goldens[o]
        r["case_id"] = g["case"]["id"]
        r["operator"] = g["case"]["operator"]
        r["seed"] = g["seed"]
        case_reports.append(r)
        top3 = [(f["name"], f["warp_pct"]) for f in r["functions"][:4]]
        print(f"  ord={o:3d} ({r['case_id']}): warp_instrs={r['total_warp_instrs']:,} top={top3}", flush=True)

    # Aggregate per operator
    by_op = {}
    for op in ("p1", "p2", "p3"):
        sub = [r for r in case_reports if r["operator"] == op]
        agg_w = defaultdict(int)
        agg_t = defaultdict(int)
        tot_w = sum(r["total_warp_instrs"] for r in sub)
        tot_t = sum(r["total_thread_instrs"] for r in sub)
        for r in sub:
            for f in r["functions"]:
                agg_w[f["name"]] += f["warp_instrs"]
                agg_t[f["name"]] += f["thread_instrs"]
        funcs = [
            {
                "name": fn,
                "warp_instrs": cnt,
                "warp_pct": round(100.0 * cnt / tot_w, 3) if tot_w else 0.0,
                "thread_instrs": agg_t[fn],
                "thread_pct": round(100.0 * agg_t[fn] / tot_t, 3) if tot_t else 0.0,
            }
            for fn, cnt in sorted(agg_w.items(), key=lambda x: -x[1])
        ]
        by_op[op] = {
            "ordinals": [r["ordinal"] for r in sub],
            "total_warp_instrs": tot_w,
            "total_thread_instrs": tot_t,
            "functions": funcs,
        }

    shutil.rmtree(TMP)
    out_doc = {
        "schema_version": 1,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "platform": "gpu",
        "method": "Exact Vortex SimX commit-PC histogram (eop committed instructions) mapped to compiled kernel ELF symbol table",
        "by_operator": by_op,
        "cases": case_reports,
        "wall_seconds": round(time.monotonic() - t0, 2),
    }
    out_path = EVID / "results/baseline/profiling/gpu_profiling.json"
    out_path.write_text(json.dumps(out_doc, indent=2) + "\n")
    print(f"GPU_PROFILING_DONE -> {out_path} (wall={time.monotonic() - t0:.1f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
