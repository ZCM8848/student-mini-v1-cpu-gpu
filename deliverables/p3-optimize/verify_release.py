#!/usr/bin/env python3
"""Verify the P3-optimised release package: recompute SHA-256 of every file in
MANIFEST.sha256 and check the evidence-index bindings.  Python 3 only."""
import hashlib, sys, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 16), b""):
            h.update(c)
    return h.hexdigest()

def main():
    bad = 0
    manifest = (ROOT / "MANIFEST.sha256").read_text().splitlines()
    for line in manifest:
        if not line.strip():
            continue
        exp, _, rel = line.partition("  ")
        p = ROOT / rel.strip()
        if not p.exists():
            print(f"MISSING {rel}"); bad += 1; continue
        got = sha(p)
        if got != exp:
            print(f"SHA MISMATCH {rel}: {got} != {exp}"); bad += 1
    idx = json.loads((ROOT / "evidence-index.json").read_text())
    for e in idx["files"]:
        p = ROOT / e["path"]
        if not p.exists() or sha(p) != e["sha256"]:
            print(f"EVIDENCE MISMATCH {e['path']}"); bad += 1
    print(f"verified {len(manifest)} manifest + {len(idx['files'])} evidence entries; {bad} bad")
    return 1 if bad else 0

if __name__ == "__main__":
    raise SystemExit(main())
