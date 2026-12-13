#!/usr/bin/env python3
"""Pack shared base Nano DRAM image + 13 session prompt table for Full-SoC DRAM preload."""
import json
import os
import struct
from pathlib import Path

SOC_ROOT = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[4])).resolve()
SELECTED_DIR = SOC_ROOT / "source/student-mini-v1-cpu-gpu/sources/build/student-mini/selected-native-image"
SESSIONS_JSON = SOC_ROOT / "source/student-mini-v1-cpu-gpu/data/nano/sessions.json"
OUT_BIN = SOC_ROOT / "deliverables/p3-optimize/cpu_evidence/scratch/nano_dram.bin"


def main():
    sessions = json.loads(SESSIONS_JSON.read_text(encoding="utf-8"))["cpu"]["sessions"]
    by_q = {}
    base_img = None
    for d in sorted(SELECTED_DIR.iterdir()):
        if not d.is_dir():
            continue
        m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
        by_q[m["question"]] = m["prompt_tokens"]
        if base_img is None:
            base_img = (d / "image.bin").read_bytes()
    assert len(by_q) == 12
    prompts = [by_q[s["question"]] for s in sessions]
    # Session 12: "根号5等于几？" matching deliverables/p3-optimize/synth/pincmp/rtl_verify/golden_sessions.h
    prompts.append([1, 2, 5, 5, 5, 92, 16, 27, 3])
    assert len(prompts) == 13

    buf = bytearray(0x201000)
    buf[0:len(base_img)] = base_img
    off = 0x200000
    struct.pack_into("<I", buf, off, len(prompts))
    off += 4
    for p in prompts:
        assert len(p) <= 32
        padded = list(p) + [0] * (32 - len(p))
        struct.pack_into("<32I", buf, off, *padded)
        off += 128

    OUT_BIN.parent.mkdir(parents=True, exist_ok=True)
    OUT_BIN.write_bytes(buf)
    print(f"Wrote {OUT_BIN} ({len(buf)} bytes, base_img={len(base_img)} bytes, 13 prompts @ 0x200000)")


if __name__ == "__main__":
    main()
