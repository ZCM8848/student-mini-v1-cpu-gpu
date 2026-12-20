"""Execute the OPTIMISED native Nano image on the real VexRiscv + LiteX SoC RTL.

import shutil
Identical flow to ask-1plus1-cpu-gpu/rtl/run_cpu_rtl.py but with COURSE_ROOT
pointing at the overlay tree (rtl/overlay) whose software/student_mini_native_nano.c
has the algorithm-optimised P3 expert injected (see tools/build_optimized_nano_source.py).
The image (weights + prompt) is the delivered input-only sqrt5 image, unchanged.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import queue
import signal
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE / "overlay"                       # <- overlay tree (optimised expert)
OUT = HERE / "work-cpu-opt"
sys.path.insert(0, str(ROOT))
from scripts.student_mini import sha  # noqa: E402


def build_child(work, image_dir):
    os.cpu_count = lambda: min(2, len(os.sched_getaffinity(0)))
    from litex.soc.integration.builder import Builder
    from integration.litex.soc import build_soc
    original = Builder.add_software_package
    def add_package(self, name, *args, **kwargs):
        if name == 'bios':
            return original(self, name, str(HERE/'bios-opt'))
        return original(self, name, *args, **kwargs)
    Builder.add_software_package = add_package
    os.environ.update(COURSE_ROOT=str(ROOT), COURSE_NATIVE_IMAGE_DIR=str(image_dir))
    image = work/'loader.bin'
    build_soc(output_dir=work/'soc', run=False, cpu_b0=True, control_smoke=True,
              cpu_variant='full', student_mini_image=image,
              student_mini_count=image.stat().st_size//1936)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image-dir', type=Path,
                        default=Path('../../ask-1plus1-cpu-gpu/rtl/image-sqrt5').resolve())
    parser.add_argument('--build-child', type=Path)
    args = parser.parse_args()
    image_dir = args.image_dir.resolve()
    if args.build_child:
        build_child(args.build_child.resolve(), image_dir)
        return 0
    import fcntl
    manifest_path = image_dir/'manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if manifest.get('contains_expected_tokens') is not False or sha(image_dir/'image.bin') != manifest['image_sha256']:
        raise ValueError('input-only image binding required')
    for name, digest in manifest['bindings'].items():
        if sha(ROOT/name) != digest:
            raise ValueError('image source changed: '+name)
    paths = [Path(__file__), manifest_path, image_dir/'image.bin', image_dir/'student_mini_native_image.h',
        ROOT/'integration/litex/soc.py', ROOT/'integration/litex/bios/Makefile',
        ROOT/'software/student_mini_native_nano.c', ROOT/'software/operator_scalar.c',
        ROOT/'build/vexriscv-profiles/VexRiscv_Full_4k.v',
        HERE/'bios-opt'/'Makefile', HERE/'bios-opt'/'expert_algo.c',
        HERE/'bios-opt'/'student_mini_native_session.c']
    paths += list((HERE/'bios-opt').glob('*'))
    paths += list((ROOT/'software/include').glob('*.h'))
    paths += list((ROOT/'shared/rtl').glob('*.sv'))+list((ROOT/'shared/rtl').glob('*.svh'))
    paths += [ROOT/'exercises/05-integration/05.01-ibex-accelerator/solution/rtl/accelerator_shell.sv']
    bindings = {str(p): sha(p) for p in paths if p.is_file()}
    identity = hashlib.sha256(json.dumps(bindings, sort_keys=True).encode()).hexdigest()
    work = OUT / identity
    work.mkdir(parents=True, exist_ok=False)
    (work/'inputs.json').write_text(json.dumps(dict(bindings=bindings,
        runtime_input_contains_golden=False, loader_block_bytes=1936,
        note='optimised P3 expert (algo) via overlay'), indent=2)+'\n')
    blob = (image_dir/'image.bin').read_bytes()
    (work/'loader.bin').write_bytes(blob+bytes((-len(blob)) % 1936))
    result = dict(status='HOLD', formal_baseline=False, accepted_nano_session=False,
                  bindings=bindings, target='VexRiscv_Full_4k + LiteX SoC RTL (optimised P3 expert)',
                  target_run_complete=False)
    started = time.monotonic()
    child = None
    def heartbeat(stage):
        (work/'heartbeat.json').write_text(json.dumps(dict(stage=stage,
            updated_at=datetime.now(timezone.utc).isoformat(), elapsed_seconds=time.monotonic()-started))+'\n')
    env = dict(os.environ, COURSE_ROOT=str(ROOT), COURSE_NATIVE_IMAGE_DIR=str(image_dir),
        COURSE_VERILATOR_BIN=(os.environ.get('VERILATOR_BIN') or shutil.which('verilator') or '/home/soclab/tools/verilator-5.040/bin/verilator'),
        MAKEFLAGS='-j2', PYTHONUNBUFFERED='1', CUDA_VISIBLE_DEVICES='', HIP_VISIBLE_DEVICES='')
    env.pop('COURSE_STUDENT_MINI', None)
    try:
        with (OUT / "matrix.lock").open("a") as lock:
            heartbeat('WAITING_FOR_SERIAL_QUEUE')
            print(json.dumps(dict(work=str(work), stage='WAITING_FOR_SERIAL_QUEUE')), flush=True)
            fcntl.flock(lock, fcntl.LOCK_EX)
            heartbeat('BUILDING')
            with (work/'build.log').open('x') as log:
                child = subprocess.Popen([sys.executable, str(Path(__file__)), '--image-dir', str(image_dir),
                    '--build-child', str(work)], cwd=ROOT, env=env, stdout=log,
                    stderr=subprocess.STDOUT, start_new_session=True)
                code = child.wait(timeout=1500)
                if code:
                    raise RuntimeError('CPU build failed: '+str(code))
            heartbeat('VEXRISCV_EXECUTING')
            child = subprocess.Popen([str(work/'soc/gateware/obj_dir/Vsim')], cwd=work/'soc/gateware',
                env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                errors='replace', bufsize=1, start_new_session=True)
            messages = queue.Queue()
            def drain():
                for line in child.stdout:
                    messages.put(line)
                messages.put(None)
            threading.Thread(target=drain, daemon=True).start()
            deadline = time.monotonic()+3600
            complete = False
            with (work/'console.log').open('x', buffering=1) as log:
                while time.monotonic() < deadline:
                    try:
                        line = messages.get(timeout=1)
                    except queue.Empty:
                        continue
                    if line is None:
                        break
                    log.write(line)
                    if line.startswith('STUDENT_NATIVE_CPU '):
                        complete = True
            if not complete:
                raise RuntimeError('missing real CPU completion marker')
    except Exception as error:
        result['reason'] = f'{type(error).__name__}: {error}'
    finally:
        if child and child.poll() is None:
            os.killpg(child.pid, signal.SIGTERM)
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait(timeout=5)
        result['elapsed_seconds'] = time.monotonic()-started
        heartbeat('TARGET_TRANSCRIPT_READY' if result['target_run_complete'] else 'HOLD')
        files = [p for p in work.iterdir() if p.is_file()]
        files += [work/'soc/software/bios/bios.bin', work/'soc/gateware/obj_dir/Vsim',
                  work/'soc/gateware/sim.v', work/'soc/csr.csv']
        result['artifacts'] = {p.relative_to(work).as_posix(): sha(p) for p in files if p.is_file()}
        (work/'completion.json').write_text(json.dumps(result, indent=2)+'\n')
        print(json.dumps(dict(work=str(work), complete=result.get('target_run_complete'),
                              reason=result.get('reason','target transcript collected')), flush=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
