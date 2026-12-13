#!/usr/bin/env python3
"""Extract the VexRiscv RTL Nano session transcript into stable JSON."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NANO_RUN_SOURCES = Path(os.environ.get("NANO_RUN_SOURCES", "/home/casey/nano-run/sources"))
VERILATOR_BIN = os.environ.get("COURSE_VERILATOR_BIN", shutil.which("verilator") or "/home/soclab/tools/verilator-5.040/bin/verilator")
IMAGE = ROOT / "rtl/image-sqrt5"
EVIDENCE = ROOT / "rtl/evidence"
WORK = ROOT / "rtl/work-cpu"
RTL_SRC = ROOT / "rtl/rtl-src"

TOKEN = re.compile(
    r"^STUDENT_NATIVE_TOKEN step=(\d+) token=(\d+) elapsed_cycles=(\d+):(\d+) "
    r"hidden=([0-9a-f,]+) logits=([0-9a-f,]+)$"
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def find_run() -> Path:
    runs = []
    for log in WORK.glob("*/console.log"):
        text = log.read_text(errors="replace")
        if "STUDENT_NATIVE_CPU_COMPLETE" in text:
            runs.append(log.parent)
    if len(runs) != 1:
        raise SystemExit(f"expected exactly one completed CPU run, got {len(runs)}")
    return runs[0]


def main() -> None:
    run = find_run()
    text = (run / "console.log").read_text(errors="replace")
    begin = re.search(r"^STUDENT_NATIVE_CPU_BEGIN prompt_tokens=(\d+) max_tokens=(\d+)$", text, re.M)
    status = re.search(
        r"^STUDENT_NATIVE_CPU status=(\d+) count=(\d+) cycles=(\d+):(\d+) "
        r"instructions=(\d+):(\d+) ibus_bytes=(\d+):(\d+) dbus_bytes=(\d+):(\d+) dma_bytes=(\d+):(\d+)$",
        text,
        re.M,
    )
    complete = re.search(
        r"^STUDENT_NATIVE_CPU_COMPLETE count=(\d+) p1=(\d+) p2=(\d+) p3=(\d+)$", text, re.M
    )
    if not (begin and status and complete):
        raise SystemExit("missing CPU RTL markers")
    steps = []
    for line in text.splitlines():
        match = TOKEN.match(line)
        if match:
            steps.append(
                {
                    "step": int(match[1]),
                    "token": int(match[2]),
                    "elapsed_cycles": int(match[3]) * 2**32 + int(match[4]),
                    "final_hidden_bf16": match[5].split(","),
                    "logits_bf16": match[6].split(","),
                }
            )
    tokens = [row["token"] for row in steps]
    reverse = {
        "PAD": 0,
        "BOS": 1,
        "USER": 2,
        "ASSISTANT": 3,
        "EOS": 4,
        "UNK": 5,
    }
    # Character table from the delivered tokenizer: only the characters needed by
    # the answer are mapped here; the full table lives in the image header.
    chars = {
        92: "等", 16: "于", 15: "二", 8: "。",
        67: "我", 69: "无", 84: "法", 97: "获", 90: "知",
        56: "实", 71: "时", 51: "天", 82: "气",
    }
    answer = "".join(chars.get(token, "[UNK]") for token in tokens if token != 4)
    header = IMAGE / "student_mini_native_image.h"
    image = IMAGE / "image.bin"
    sim_v = run / "soc/gateware/sim.v"
    vsim = run / "soc/gateware/obj_dir/Vsim"
    completion = json.loads((run / "completion.json").read_text(encoding="utf-8"))
    RTL_SRC.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(sim_v, RTL_SRC / "sim.v")
    shutil.copyfile(
        NANO_RUN_SOURCES / "build/vexriscv-profiles/VexRiscv_Full_4k.v",
        RTL_SRC / "VexRiscv_Full_4k.v",
    )
    shutil.copyfile(run / "soc/gateware/build_sim.sh", RTL_SRC / "build_sim.sh")
    for name in ("sim_rom.init", "sim_mem.init", "sim_mem_1.init", "sim_mem_2.init",
                 "sim_mem_3.init", "sim_mem_4.init"):
        source = run / "soc/gateware" / name
        if source.exists():
            shutil.copyfile(source, RTL_SRC / name)
    for name in ("csr.csv", "csr.json"):
        source = run / "soc" / name
        if source.exists():
            shutil.copyfile(source, RTL_SRC / name)
    sim_v = RTL_SRC / "sim.v"
    vexriscv = RTL_SRC / "VexRiscv_Full_4k.v"
    try:
        verilator = subprocess.check_output(
            [VERILATOR_BIN, "--version"],
            text=True,
            stderr=subprocess.STDOUT,
        ).strip()
    except Exception as error:  # pragma: no cover - evidence best effort
        verilator = f"unavailable: {error}"
    vexriscv_header = (RTL_SRC / "VexRiscv_Full_4k.v").read_text(encoding="utf-8").splitlines()[:4]
    vexriscv_hash = ""
    for line in vexriscv_header:
        if "Git hash" in line:
            vexriscv_hash = line.split(":", 1)[1].strip()
            break
    payload = {
        "schema_version": 1,
        "platform": "cpu",
        "simulation": "VexRiscv_Full_4k RTL + LiteX SoC sim.v (Verilator)",
        "question": "根号五等于几",
        "prompt_tokens": [1, 2, 5, 5, 5, 92, 16, 27, 3],
        "prompt_tokens_count": int(begin[1]),
        "max_tokens": int(begin[2]),
        "tokens": tokens,
        "text": answer,
        "steps": steps,
        "status": {
            "exit": int(status[1]),
            "count": int(status[2]),
            "cycles": int(status[3]) * 2**32 + int(status[4]),
            "instructions": int(status[5]) * 2**32 + int(status[6]),
            "ibus_bytes": int(status[7]) * 2**32 + int(status[8]),
            "dbus_bytes": int(status[9]) * 2**32 + int(status[10]),
            "dma_bytes": int(status[11]) * 2**32 + int(status[12]),
        },
        "complete": {
            "count": int(complete[1]),
            "p1": int(complete[2]),
            "p2": int(complete[3]),
            "p3": int(complete[4]),
        },
        "bindings": {
            "run_directory": "rtl/work-cpu (build artifact, not committed)",
            "image_bin": str(image),
            "image_sha256": sha(image),
            "image_header": str(header),
            "image_header_sha256": sha(header),
            "sim_v": str(sim_v),
            "sim_v_sha256": sha(sim_v),
            "vexriscv_rtl": str(vexriscv),
            "vexriscv_rtl_sha256": sha(vexriscv),
            "vexriscv_git_hash": vexriscv_hash,
            "vsim_binary_sha256": sha(vsim),
            "vsim_binary": "rtl/work-cpu/.../soc/gateware/obj_dir/Vsim (build artifact, not committed)",
            "verilator": verilator,
            "completion_status": completion.get("status"),
        },
        "boundary": (
            "Real VexRiscv RV32IM RTL + LiteX SoC RTL simulation (Verilator), "
            "cold start, native-only BIOS; not gate-level/physical sign-off."
        ),
    }
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "cpu-rtl.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    shutil.copyfile(run / "console.log", EVIDENCE / "cpu-rtl-console.log")
    shutil.copyfile(run / "completion.json", EVIDENCE / "cpu-rtl-completion.json")
    shutil.copyfile(run / "build.log", EVIDENCE / "cpu-rtl-build.log")
    print(json.dumps({"run": str(run), "tokens": tokens, "text": answer,
                      "cycles": payload["status"]["cycles"],
                      "p1": payload["complete"]["p1"],
                      "p2": payload["complete"]["p2"],
                      "p3": payload["complete"]["p3"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
