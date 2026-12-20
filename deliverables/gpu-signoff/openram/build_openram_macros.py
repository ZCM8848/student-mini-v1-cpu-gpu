#!/usr/bin/env python3
"""Generate all 4 unique GPU OpenRAM SKY130 macros (1W+1R) fresh in parallel."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import subprocess
import sys
import time

SOC_ROOT = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[3])).resolve()
DELIV = SOC_ROOT / "deliverables/gpu-signoff"
OUT_ROOT = DELIV / "openram"
TMP_ROOT = DELIV / "work/openram_tmp"
OPENRAM_DIR = Path(os.environ.get("OPENRAM_HOME", "/home/soclab/src/OpenRAM"))
PY = Path(os.environ.get("OPENRAM_PYTHON", "/home/soclab/venv/bin/python"))

MACROS = [
    ("vortex_dp_80x64_w4",   dict(word_size=80, num_words=64,   write_size=20)),
    ("vortex_sp_32x256_w1",  dict(word_size=32, num_words=256,  write_size=None)),
    ("vortex_sp_64x128_w8",  dict(word_size=64, num_words=128,  write_size=8)),
    ("vortex_sp_32x1024_w4", dict(word_size=32, num_words=1024, write_size=8)),
]


def build_one(name: str, spec: dict) -> dict:
    mdir = OUT_ROOT / name
    mdir.mkdir(parents=True, exist_ok=True)
    tdir = TMP_ROOT / name
    tdir.mkdir(parents=True, exist_ok=True)

    ws_line = f"write_size = {spec['write_size']}\n" if spec["write_size"] else ""
    cfg_text = f"""from openram import OPTS
OPTS.use_nix = False
tech_name = "sky130"
word_size = {spec['word_size']}
num_words = {spec['num_words']}
{ws_line}num_rw_ports = 0
num_w_ports = 1
num_r_ports = 1
nominal_corner_only = True
check_lvsdrc = False
route_supplies = "ring"
uniquify = True
output_name = "{name}"
output_path = "{mdir}"
"""
    cfg_path = mdir / f"config_{name}.py"
    cfg_path.write_text(cfg_text)

    env = dict(os.environ)
    env.update({
        "OPENRAM_HOME": str(OPENRAM_DIR / "compiler"),
        "OPENRAM_TECH": str(OPENRAM_DIR / "technology"),
        "PDK_ROOT": os.environ.get("PDK_ROOT", "/home/soclab/pdk"),
        "OPENRAM_TMP": str(tdir),
        "TMPDIR": str(tdir),
    })

    log_path = mdir / f"run_{name}.log"
    t0 = time.monotonic()
    with log_path.open("w") as f:
        rc = subprocess.run(
            [str(PY), str(OPENRAM_DIR / "sram_compiler.py"), str(cfg_path)],
            cwd=mdir, env=env, stdout=f, stderr=subprocess.STDOUT,
        ).returncode
    elapsed = time.monotonic() - t0
    if rc != 0:
        raise RuntimeError(f"OpenRAM {name} failed rc={rc}; see {log_path}")

    # Verify required outputs exist
    req = [f"{name}.lef", f"{name}_TT_1p8V_25C.lib", f"{name}.gds", f"{name}.v"]
    missing = [r for r in req if not (mdir / r).is_file()]
    if missing:
        raise RuntimeError(f"OpenRAM {name} missing outputs: {missing}")

    # Extract SIZE from LEF
    lef_txt = (mdir / f"{name}.lef").read_text()
    size_line = next((l.strip() for l in lef_txt.splitlines() if l.strip().startswith("SIZE ")), "")
    return {"name": name, "elapsed_s": round(elapsed, 1), "size": size_line, "dir": str(mdir)}


def main() -> int:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    print(f"Launching 4 OpenRAM SKY130 1W+1R compilations in parallel...", flush=True)
    results = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = {pool.submit(build_one, name, spec): name for name, spec in MACROS}
        for fut in as_completed(futs):
            res = fut.result()
            results.append(res)
            print(f"  DONE {res['name']}: {res['size']} ({res['elapsed_s']}s)", flush=True)
    summary = {"elapsed_s": round(time.monotonic() - t0, 1), "macros": sorted(results, key=lambda x: x["name"])}
    (OUT_ROOT / "openram_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("ALL 4 OPENRAM MACROS COMPLETE:", json.dumps(summary), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
