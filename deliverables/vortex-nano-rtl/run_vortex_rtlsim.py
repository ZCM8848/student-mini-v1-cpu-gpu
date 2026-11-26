"""Vortex RTLSIM NanoChat session runner.

Independent implementation: runs the 12 frozen NanoChat questions on Vortex RTL
(RTLSIM backend), not SimX. No operator optimization — full autoregressive
generation with scalar attention (P1/P2) and expert (P3) on the Vortex device.

Phases:
  1. prepare   — pack 12 images (one per frozen question) + prepare device kernel
  2. build     — configure Vortex, compile kernel, build RTLSIM runtime
  3. run       — execute each session on Vortex RTLSIM
  4. verify    — compare output tokens against frozen golden tokens
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import time
from pathlib import Path

# Add this directory to path for local imports.
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from image_pack import (
    pack_image, write_header_h, load_checkpoint, load_tokenizer,
    encode_prompt, WEIGHT_TENSORS, HEADER_MAGIC,
)
from kernel_project import prepare_kernel

# Source tree paths.
SOURCE_ROOT = Path('/mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu')
SOURCES = SOURCE_ROOT / 'sources'
NANO_NPZ = SOURCES / 'build/student-mini/native-nano/876398eac822028468e275044f350988a847429d5c3a2f3aed2be1e74ca47572/ptq.npz'
CANDIDATE_DIR = NANO_NPZ.parent
SESSIONS_JSON = SOURCE_ROOT / 'data/nano/sessions.json'

# Vortex paths.
VORTEX_SOURCE = Path('/tmp/opencode/vortex-b8c5a243')
VORTEX_TOOLS = Path('/mnt/d/open-soc-ai-labs-vortex-tools')

# Vortex configuration (matches SPEC.json: 1 core / 2 warps / 4 threads / FPU=STD).
VORTEX_CONFIGS = '-DVX_CFG_NUM_CORES=1 -DVX_CFG_NUM_WARPS=2 -DVX_CFG_NUM_THREADS=4 -DVX_CFG_FPU_TYPE=STD -DVX_CFG_LMEM_LOG_SIZE=16'

# Output structure.
WORK_DIR = HERE / 'build'
SESSIONS_DIR = HERE / 'sessions'
EVIDENCE_DIR = HERE / 'evidence'


def sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def load_frozen_sessions():
    """Load the 12 frozen NanoChat questions and golden tokens."""
    data = json.loads(SESSIONS_JSON.read_text(encoding='utf-8'))
    sessions = data.get('gpu', {}).get('sessions', [])
    if len(sessions) != 12:
        raise ValueError(f'expected 12 GPU sessions, got {len(sessions)}')
    return sessions


def vortex_env():
    """Build the environment for Vortex build/run commands."""
    env = dict(os.environ)
    env.update(
        CUDA_VISIBLE_DEVICES='',
        HIP_VISIBLE_DEVICES='',
        CHIP_BE='opencl',
        HIP_CLANG_PATH=str(VORTEX_TOOLS / 'llvm-vortex/bin'),
        MAKEFLAGS='-j2',
        THREADS='2',
        # Use the bank DRAM model (avoids Ramulator runtime dependency).
        VORTEX_DRAM_MODEL='bank',
        # POCL discovery: point at our corrected ICD file.
        OCL_ICD_VENDORS='/tmp/opencode/ocl-vendors',
        # Increase POCL memory limit (default is too small for NanoChat weights).
        POCL_MEMORY_LIMIT='1',
        # POCL Vortex device configuration.
        POCL_IGNORE_CL_STD='1',
        POCL_VORTEX_XLEN='32',
        LLVM_PREFIX=str(VORTEX_TOOLS / 'llvm-vortex'),
        POCL_PATH_LLVM_SPIRV=str(VORTEX_TOOLS / 'llvm-vortex/bin/llvm-spirv'),
        VORTEX_CP_POLL_TIMEOUT_S='600',
    )
    env['PATH'] = str(VORTEX_TOOLS / 'verilator/bin') + ':' + env.get('PATH', '')

    # Ensure the OCL ICD file points to the correct POCL library.
    ocl_dir = Path('/tmp/opencode/ocl-vendors')
    ocl_dir.mkdir(parents=True, exist_ok=True)
    (ocl_dir / 'pocl.icd').write_text(
        str(VORTEX_TOOLS / 'pocl/lib/libpocl.so.2') + '\n')

    # Library path: stub (for old Ramulator symbols) + real ramulator (for YAML)
    # + pre-built RTLSIM runtime + all toolchain libs.
    rt_lib = str(WORK_DIR / 'kernel/vortex-build/sw/runtime')
    ram_dir = str(VORTEX_SOURCE / 'third_party/ramulator')
    ram_ext = str(VORTEX_SOURCE / 'third_party/ramulator_ext')
    env['LD_LIBRARY_PATH'] = ':'.join([
        '/usr/lib/x86_64-linux-gnu',
        str(VORTEX_TOOLS / 'chipstar/lib'),
        str(VORTEX_TOOLS / 'pocl/lib'),
        rt_lib,
        str(VORTEX_TOOLS / 'llvm-vortex/lib'),
        ram_dir,
        ram_ext,
        env.get('LD_LIBRARY_PATH', ''),
    ])
    # Pre-load the Ramulator stub library so its symbols are globally visible
    # to the pre-built librtlsim.so (which expects the old Ramulator API).
    stub = Path(rt_lib) / 'libramulator_stub.so'
    if stub.is_file():
        env['LD_PRELOAD'] = str(stub)

    # POCL Vortex toolchain flags.
    vxbin = f'OBJCOPY={VORTEX_TOOLS}/llvm-vortex/bin/llvm-objcopy {VORTEX_SOURCE}/sw/kernel/scripts/vxbin.py'
    env['POCL_VORTEX_BINTOOL'] = vxbin
    env['POCL_VORTEX_CFLAGS'] = (
        f'--target=riscv32-unknown-elf -O0 -fno-inline -mcmodel=medany '
        f'--sysroot={VORTEX_TOOLS}/riscv32-gnu-toolchain/riscv32-unknown-elf '
        f'--gcc-toolchain={VORTEX_TOOLS}/riscv32-gnu-toolchain '
        f'-fno-rtti -fno-exceptions -nostartfiles -nostdlib '
        f'-fdata-sections -ffunction-sections '
        f'-I{VORTEX_SOURCE}/sw -I{VORTEX_SOURCE}/hw '
        f'-I{VORTEX_SOURCE}/sw/kernel/include '
        f'-I{WORK_DIR}/kernel/vortex-build/sw '  # generated VX_types.h, VX_config.h
        f'-I{WORK_DIR}/kernel/vortex-build/hw '  # generated VX_types.vh, VX_config.vh
        f'-DVX_CFG_XLEN=32 -DVX_CFG_XLEN_32 -DNDEBUG -D__VORTEX__ '
        f'-Xclang -target-feature -Xclang +xvortex '
        f'-Xclang -target-feature -Xclang +zicond '
        f'-mllvm -disable-loop-idiom-all '
        f'-march=rv32imaf -mabi=ilp32f')
    env['POCL_VORTEX_LDFLAGS'] = (
        f'-fuse-ld=lld -Wl,-z,norelro '
        f'-Wl,-Bstatic,--gc-sections,'
        f'-T{VORTEX_SOURCE}/sw/kernel/scripts/link32.ld,'
        f'--defsym=STARTUP_ADDR=0x80000000 '
        f'{WORK_DIR}/kernel/kernel_compat/libvortex2.a '
        f'-L{VORTEX_TOOLS}/libc32/lib -lm -lc '
        f'{VORTEX_TOOLS}/libcrt32/lib/baremetal/libclang_rt.builtins-riscv32.a')
    return env


def run_command(command, log_path, cwd=None, timeout=3600, env=None):
    """Run a command, streaming output to a log file. Returns exit code."""
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    if env is None:
        env = os.environ
    with log_path.open('w') as log:
        proc = subprocess.Popen(
            command, cwd=cwd, env=env,
            stdout=log, stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            return proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, 9)
            proc.wait()
            return 'timeout'


def phase_prepare():
    """Phase 1: Pack 12 images and prepare the device kernel."""
    print('=== Phase 1: Prepare ===', flush=True)
    arrays, scales, metadata = load_checkpoint(NANO_NPZ)
    characters = load_tokenizer(CANDIDATE_DIR)
    sessions = load_frozen_sessions()

    images_dir = WORK_DIR / 'images'
    images_dir.mkdir(parents=True, exist_ok=True)

    manifests = []
    for s in sessions:
        question = s['question']
        image, manifest = pack_image(arrays, scales, question, characters)
        out_dir = images_dir / f'q{s["index"]:02d}'
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / 'image.bin').write_bytes(image)
        (out_dir / 'manifest.json').write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + '\n')
        manifests.append(manifest)
        print(f'  q{s["index"]:02d}: {question!r} prompt={manifest["prompt_tokens"]} '
              f'image_sha256={sha256(out_dir / "image.bin")[:16]}...', flush=True)

    # Prepare kernel ONCE (all images have identical weight offsets).
    kernel_dir = WORK_DIR / 'kernel'
    files = prepare_kernel(kernel_dir, manifests[0], VORTEX_SOURCE)
    print(f'  kernel prepared: {files["native_nano_cu"].name}', flush=True)

    # Verify all images have the same size (fixed-size format).
    sizes = {m['size_bytes'] for m in manifests}
    if len(sizes) != 1:
        raise ValueError(f'image sizes differ: {sizes}')
    print(f'  image size: {sizes.pop()} bytes (uniform)', flush=True)

    return manifests, sessions


def build_third_party(vortex_source):
    """Build Vortex third_party dependencies (softfloat, ramulator, cocogfx).

    These are git submodules that must be present and built before the
    RTLSIM runtime can compile (dram_sim.cpp needs ramulator's base/base.h).
    """
    third_party = vortex_source / 'third_party'
    if not (third_party / 'ramulator/src/ramulator/base/base.h').is_file():
        raise ValueError(
            'ramulator submodule not populated. Download submodules first:\n'
            '  cd <vortex_source>/third_party && git submodule update --init')
    # Check if already built.
    if (third_party / 'ramulator/libramulator.so').is_file() and \
       (third_party / 'softfloat/build/Linux-x86_64-GCC/softfloat.a').is_file():
        return 'cached'
    env = dict(os.environ)
    code = run_command(
        ['make', '-j2', 'all'],
        WORK_DIR / 'third_party.log',
        cwd=third_party, timeout=600, env=env,
    )
    if code != 0:
        raise RuntimeError(f'third_party build failed (exit {code})')
    return 'built'


def phase_build():
    """Phase 2: Configure Vortex, compile kernel, build RTLSIM runtime."""
    print('=== Phase 2: Build ===', flush=True)

    # Build third_party dependencies first.
    try:
        status = build_third_party(VORTEX_SOURCE)
        print(f'  [third_party] {status}', flush=True)
    except Exception as e:
        print(f'  [third_party] WARNING: {e}', flush=True)

    kernel_dir = WORK_DIR / 'kernel'
    vortex_build = kernel_dir / 'vortex-build'
    vortex_build.mkdir(parents=True, exist_ok=True)
    env = vortex_env()

    steps = [
        ('configure', [
            str(VORTEX_SOURCE / 'configure'),
            '--xlen=32',
            f'--tooldir={VORTEX_TOOLS}',
            '--osversion=ubuntu/focal',
            f'--prefix={kernel_dir}/install',
        ], vortex_build, 300),
        ('kernel-lib', [
            'make', '-j2', '-C', str(vortex_build / 'sw/kernel'),
            f'CONFIGS={VORTEX_CONFIGS}', 'THREADS=2',
        ], kernel_dir, 900),
        ('compile', [
            'make', '-j2', '-C', str(kernel_dir), 'all', 'THREADS=2',
        ], kernel_dir, 1800),
        ('rtlsim-runtime', [
            'make', '-j2', '-C', str(vortex_build / 'sw/runtime/rtlsim'),
            f'DESTDIR={vortex_build}/sw/runtime',
            f'CONFIGS={VORTEX_CONFIGS} -DVORTEX_NO_RAMULATOR', 'THREADS=2',
        ], kernel_dir, 7200),
    ]

    # Patch VX_config.vh to force 64KB LMEM (matches original machine config).
    vh = vortex_build / 'hw' / 'VX_config.vh'
    if vh.is_file():
        text = vh.read_text()
        if 'VX_CFG_LMEM_LOG_SIZE `__CLOG2' in text:
            text = text.replace(
                '`define VX_CFG_LMEM_LOG_SIZE `__CLOG2(`__MAX(16384, ((`VX_CFG_LMEM_NUM_BANKS) * (2048))))',
                '`define VX_CFG_LMEM_LOG_SIZE 16')
            vh.write_text(text)

    # Ensure the output directory exists (Verilator won't create it).
    (vortex_build / 'sw/runtime').mkdir(parents=True, exist_ok=True)

    # Ensure common.h exists (make clean removes it, but it's our file).
    common_h = kernel_dir / 'common.h'
    if not common_h.is_file():
        common_h.write_text('// Independent Vortex RTLSIM NanoChat.\n')

    results = []
    for name, cmd, cwd, timeout in steps:
        print(f'  [{name}] ...', flush=True)
        t0 = time.monotonic()
        code = run_command(cmd, WORK_DIR / f'{name}.log', cwd=cwd, timeout=timeout, env=env)
        elapsed = time.monotonic() - t0
        print(f'  [{name}] exit={code} ({elapsed:.1f}s)', flush=True)
        results.append(dict(step=name, exit_code=code, seconds=elapsed))
        if code != 0:
            # Print last few lines of log for debugging.
            log = (WORK_DIR / f'{name}.log').read_text(errors='replace')
            for line in log.splitlines()[-10:]:
                print(f'    | {line}', flush=True)
            raise RuntimeError(f'{name} failed (exit {code})')

    return results


def parse_session_output(text):
    """Parse the RTLSIM transcript for NanoChat session results."""
    lines = text.splitlines()
    header = None
    tokens = []
    complete = None
    for line in lines:
        if line.startswith('STUDENT_NATIVE_GPU '):
            m = re.match(r'STUDENT_NATIVE_GPU status=(\d+) count=(\d+)', line)
            if m:
                header = dict(status=int(m.group(1)), count=int(m.group(2)))
        elif line.startswith('STUDENT_NATIVE_TOKEN '):
            m = re.match(r'STUDENT_NATIVE_TOKEN step=(\d+) token=(\d+)', line)
            if m:
                tokens.append(int(m.group(2)))
        elif line.startswith('STUDENT_NATIVE_GPU_COMPLETE '):
            m = re.match(r'STUDENT_NATIVE_GPU_COMPLETE count=(\d+) p1=(\d+) p2=(\d+) p3=(\d+)', line)
            if m:
                complete = dict(
                    count=int(m.group(1)),
                    p1=int(m.group(2)), p2=int(m.group(3)), p3=int(m.group(4)),
                )
    return dict(header=header, tokens=tokens, complete=complete)


def phase_run(sessions, manifests):
    """Phase 3: Run each of the 12 sessions on Vortex RTLSIM."""
    print('=== Phase 3: Run (RTLSIM) ===', flush=True)
    kernel_dir = WORK_DIR / 'kernel'
    vortex_build = kernel_dir / 'vortex-build'
    env = vortex_env()

    # The run command (extracted from common.mk's run-rtlsim target).
    # We run the binary directly with the right environment to avoid
    # re-invoking make (which would re-check the rtlsim runtime).
    ocl_vendors = str(VORTEX_TOOLS / 'pocl/etc/OpenCL/vendors')
    ld_path = ':'.join([
        '/usr/lib/x86_64-linux-gnu',
        str(VORTEX_TOOLS / 'chipstar/lib'),
        str(VORTEX_TOOLS / 'pocl/lib'),
        str(vortex_build / 'sw/runtime'),
        str(VORTEX_TOOLS / 'llvm-vortex/lib'),
        os.environ.get('LD_LIBRARY_PATH', ''),
    ])
    pocl_flags = ' '.join([
        f'POCL_IGNORE_CL_STD=1',
        f'POCL_VORTEX_XLEN=32',
        f'LLVM_PREFIX={VORTEX_TOOLS}/llvm-vortex',
        f'POCL_PATH_LLVM_SPIRV={VORTEX_TOOLS}/llvm-vortex/bin/llvm-spirv',
        f'POCL_VORTEX_BINTOOL="OBJCOPY={VORTEX_TOOLS}/llvm-vortex/bin/llvm-objcopy {VORTEX_SOURCE}/sw/kernel/scripts/vxbin.py"',
        f'POCL_VORTEX_CFLAGS="--target=riscv32-unknown-elf -O3 -mcmodel=medany --sysroot={VORTEX_TOOLS}/riscv32-gnu-toolchain/riscv32-unknown-elf --gcc-toolchain={VORTEX_TOOLS}/riscv32-gnu-toolchain -fno-rtti -fno-exceptions -nostartfiles -nostdlib -fdata-sections -ffunction-sections -I{VORTEX_SOURCE}/sw -I{VORTEX_SOURCE}/hw -I{VORTEX_SOURCE}/sw/kernel/include -DVX_CFG_XLEN=32 -DVX_CFG_XLEN_32 -DNDEBUG -D__VORTEX__ -Xclang -target-feature -Xclang +xvortex -Xclang -target-feature -Xclang +zicond -mllvm -disable-loop-idiom-all -march=rv32imaf -mabi=ilp32f"',
        f'POCL_VORTEX_LDFLAGS="-fuse-ld=lld -Wl,-z,norelro -Wl,-Bstatic,--gc-sections,-T{VORTEX_SOURCE}/sw/kernel/scripts/link32.ld,--defsym=STARTUP_ADDR=0x80000000 {kernel_dir}/kernel_compat/libvortex2.a -L{VORTEX_TOOLS}/libc32/lib -lm -lc {VORTEX_TOOLS}/libcrt32/lib/baremetal/libclang_rt.builtins-riscv32.a"',
    ])

    results = []
    for i, s in enumerate(sessions):
        question = s['question']
        image_path = WORK_DIR / 'images' / f'q{s["index"]:02d}' / 'image.bin'
        session_dir = SESSIONS_DIR / f'q{s["index"]:02d}'
        session_dir.mkdir(parents=True, exist_ok=True)

        print(f'  q{s["index"]:02d}: {question!r} ...', flush=True)
        t0 = time.monotonic()

        # Run via make run-rtlsim (simpler than reconstructing the env).
        code = run_command(
            ['make', '-j2', '-C', str(kernel_dir), 'run-rtlsim',
             f'OPTS={image_path}', 'THREADS=2'],
            session_dir / 'transcript.log',
            cwd=kernel_dir, timeout=7200, env=env,
        )
        elapsed = time.monotonic() - t0

        text = (session_dir / 'transcript.log').read_text(errors='replace')
        parsed = parse_session_output(text)

        result = dict(
            index=s['index'], question=question, domain=s['domain'],
            exit_code=code, seconds=elapsed,
            expected_tokens=s['expected_tokens'],
            actual_tokens=parsed['tokens'],
            header=parsed['header'],
            complete=parsed['complete'],
            transcript_sha256=sha256(session_dir / 'transcript.log'),
        )
        result['tokens_match'] = (
            parsed['tokens'] == s['expected_tokens']
            if parsed['tokens'] else False
        )
        results.append(result)

        status = 'PASS' if result['tokens_match'] else 'FAIL'
        print(f'    {status}: expected={s["expected_tokens"]} actual={parsed["tokens"]} '
              f'({elapsed:.1f}s)', flush=True)

    return results


def phase_verify(results, sessions):
    """Phase 4: Verify all sessions against golden tokens and write evidence."""
    print('=== Phase 4: Verify ===', flush=True)
    passed = sum(1 for r in results if r['tokens_match'])
    total = len(results)

    summary = dict(
        backend='vortex-rtlsim',
        timestamp=datetime.now(timezone.utc).isoformat(),
        total=total,
        passed=passed,
        failed=total - passed,
        sessions=results,
    )

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    (EVIDENCE_DIR / 'summary.json').write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + '\n')

    # Write per-session evidence.
    for r in results:
        sdir = SESSIONS_DIR / f'q{r["index"]:02d}'
        (sdir / 'result.json').write_text(
            json.dumps(r, indent=2, ensure_ascii=False) + '\n')

    # Write human-readable comparison.
    lines = [
        '# Vortex RTLSIM NanoChat — Token Verification',
        '',
        f'Backend: vortex-rtlsim',
        f'Sessions: {passed}/{total} PASS',
        '',
        '| # | Question | Domain | Expected | Actual | Match |',
        '|---|---|---|---|---|---|',
    ]
    for r in results:
        match = '✓' if r['tokens_match'] else '✗'
        lines.append(
            f'| {r["index"]} | {r["question"]} | {r["domain"]} | '
            f'{r["expected_tokens"]} | {r["actual_tokens"]} | {match} |'
        )
    (EVIDENCE_DIR / 'comparison.md').write_text('\n'.join(lines) + '\n')

    print(f'\n  Result: {passed}/{total} sessions PASS', flush=True)
    if passed == total:
        print('  ALL 12 frozen sessions match golden tokens on Vortex RTLSIM!', flush=True)
    return passed == total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', choices=['prepare', 'build', 'run', 'verify', 'all'],
                        default='all')
    parser.add_argument('--check', action='store_true', help='only verify existing evidence')
    args = parser.parse_args()

    if args.check:
        # Load existing results and verify.
        results = []
        for i in range(12):
            sdir = SESSIONS_DIR / f'q{i:02d}'
            rpath = sdir / 'result.json'
            if rpath.is_file():
                results.append(json.loads(rpath.read_text()))
        if len(results) != 12:
            print(f'Only {len(results)}/12 session results found', file=sys.stderr)
            return 1
        sessions = load_frozen_sessions()
        ok = phase_verify(results, sessions)
        return 0 if ok else 1

    if args.phase in ('all', 'prepare'):
        manifests, sessions = phase_prepare()
    else:
        sessions = load_frozen_sessions()
        manifests = None

    if args.phase in ('all', 'build'):
        phase_build()

    if args.phase in ('all', 'run'):
        if manifests is None:
            # Reload manifests from disk.
            manifests = []
            for i in range(12):
                mpath = WORK_DIR / 'images' / f'q{i:02d}' / 'manifest.json'
                manifests.append(json.loads(mpath.read_text()))
        results = phase_run(sessions, manifests)
    else:
        # Load existing results.
        results = []
        for i in range(12):
            sdir = SESSIONS_DIR / f'q{i:02d}'
            rpath = sdir / 'result.json'
            if rpath.is_file():
                results.append(json.loads(rpath.read_text()))

    if args.phase in ('all', 'verify'):
        ok = phase_verify(results, sessions)
        return 0 if ok else 1

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
