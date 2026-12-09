#!/usr/bin/env python3
"""Split a bare-metal firmware binary (<=51,200 bytes) into 25 ROM bank hex files."""
import argparse
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bin_path", type=Path)
    ap.add_argument("out_dir", type=Path)
    args = ap.parse_args()
    data = args.bin_path.read_bytes()
    max_bytes = 25 * 512 * 4
    if len(data) > max_bytes:
        raise SystemExit(f"ERROR: {args.bin_path} is {len(data)} bytes > 51200 byte 25-bank ROM limit")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    padded = data + b"\x00" * (max_bytes - len(data))
    for bank in range(25):
        lines = []
        base = bank * 512 * 4
        for w in range(512):
            off = base + w * 4
            word = int.from_bytes(padded[off:off + 4], "little")
            lines.append(f"{word:08x}\n")
        (args.out_dir / f"rom_bank_{bank:02d}.hex").write_text("".join(lines), encoding="ascii")
    print(f"Wrote 25 ROM banks ({len(data)} / {max_bytes} bytes used) -> {args.out_dir}")


if __name__ == "__main__":
    main()
