#!/usr/bin/env python3
"""Verify the P3-optimised release package: recompute SHA-256 of every file in
MANIFEST.sha256 and check the evidence-index bindings.  Python 3 only."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def sha(p: Path) -> str:
    """Compute raw binary SHA-256 digest of file `p`."""
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 16), b""):
            h.update(c)
    return h.hexdigest()


def sha_lf(p: Path) -> tuple[str, bool]:
    """Compute SHA-256 after normalizing CRLF -> LF; returns (digest, had_crlf)."""
    h = hashlib.sha256()
    carry_cr = False
    had_crlf = False
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            if carry_cr:
                chunk = b"\r" + chunk
                carry_cr = False
            if chunk.endswith(b"\r"):
                chunk = chunk[:-1]
                carry_cr = True
            if b"\r\n" in chunk:
                had_crlf = True
                chunk = chunk.replace(b"\r\n", b"\n")
            if chunk:
                h.update(chunk)
    if carry_cr:
        h.update(b"\r")
    return h.hexdigest(), had_crlf


def verify_file(p: Path, expected: str, strict: bool) -> tuple[bool, bool, str]:
    """Verify `p` against `expected` SHA-256, with optional CRLF->LF text fallback."""
    got = sha(p)
    if got == expected:
        return True, False, got
    if not strict:
        with open(p, "rb") as f:
            head = f.read(8192)
        if b"\x00" not in head:
            lf_got, had_crlf = sha_lf(p)
            if had_crlf and lf_got == expected:
                return True, True, lf_got
    return False, False, got


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Require raw byte-for-byte SHA-256 match (disable CRLF->LF text fallback).",
    )
    args = parser.parse_args(argv)

    bad = 0
    normalized_paths = set()
    manifest = [
        line
        for line in (ROOT / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    for line in manifest:
        exp, _, rel = line.partition("  ")
        rel_s = rel.strip()
        p = ROOT / rel_s
        if not p.exists():
            print(f"MISSING {rel}")
            bad += 1
            continue
        ok, used_lf, got = verify_file(p, exp, args.strict)
        if not ok:
            print(f"SHA MISMATCH {rel}: {got} != {exp}")
            bad += 1
        elif used_lf:
            normalized_paths.add(rel_s)

    idx = json.loads((ROOT / "evidence-index.json").read_text(encoding="utf-8"))
    for e in idx["files"]:
        rel_s = e["path"]
        p = ROOT / rel_s
        if not p.exists():
            print(f"EVIDENCE MISMATCH {rel_s}")
            bad += 1
            continue
        ok, used_lf, _ = verify_file(p, e["sha256"], args.strict)
        if not ok:
            print(f"EVIDENCE MISMATCH {rel_s}")
            bad += 1
        elif used_lf:
            normalized_paths.add(rel_s)

    print(f"verified {len(manifest)} manifest + {len(idx['files'])} evidence entries; {bad} bad")
    if normalized_paths:
        print(
            f"NOTE: {len(normalized_paths)} text file(s) had Windows CRLF line endings and matched "
            "after LF normalization. To restore native LF in git: "
            "git config core.autocrlf false && git rm --cached -r . && git reset --hard HEAD "
            "(pass --strict to enforce raw byte equality)."
        )
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
