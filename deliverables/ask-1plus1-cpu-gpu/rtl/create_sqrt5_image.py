#!/usr/bin/env python3
"""Build the input-only native image for the exact question 根号五等于几.

This patches a delivered input-only image (prompt segment and user string only)
so the same PTQ weights, tokenizer, LUTs and scratch layout are preserved.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
from pathlib import Path

SRC = Path(os.environ.get("IMAGE_SQRT3_DIR", "/home/casey/nano-run/image-sqrt3"))
DST = Path(__file__).resolve().parent / "image-sqrt5"
QUESTION = "根号五等于几"
PROMPT = [1, 2, 5, 5, 5, 92, 16, 27, 3]
PROMPT_OFFSET = 15424
PROMPT_SIZE = 40
USER_OFFSET = 15360
USER_SIZE = 19


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    DST.mkdir(parents=True, exist_ok=True)
    image = bytearray((SRC / "image.bin").read_bytes())
    if len(image) != 1066432:
        raise ValueError(f"unexpected image size {len(image)}")
    image[PROMPT_OFFSET : PROMPT_OFFSET + PROMPT_SIZE] = struct.pack(
        "<10I", *PROMPT, *([0] * (10 - len(PROMPT)))
    )
    user = QUESTION.encode("utf-8")
    if len(user) > USER_SIZE:
        raise ValueError("question UTF-8 exceeds the frozen user segment")
    image[USER_OFFSET : USER_OFFSET + USER_SIZE] = user + bytes(USER_SIZE - len(user))
    (DST / "image.bin").write_bytes(image)

    header = (SRC / "student_mini_native_image.h").read_text(encoding="utf-8")
    header, count = re.subn(
        r"#define COURSE_NANO_PROMPT_TOKENS \d+u",
        f"#define COURSE_NANO_PROMPT_TOKENS {len(PROMPT)}u",
        header,
    )
    if count != 1:
        raise ValueError("prompt-token header seam changed")
    (DST / "student_mini_native_image.h").write_text(header, encoding="utf-8")

    manifest = json.loads((SRC / "manifest.json").read_text(encoding="utf-8"))
    manifest["question"] = QUESTION
    manifest["prompt_tokens"] = PROMPT
    manifest["image_sha256"] = sha(bytes(image))
    manifest["size_bytes"] = len(image)
    manifest["bindings"] = dict(manifest["bindings"])
    (DST / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"dir": str(DST), "sha256": manifest["image_sha256"],
                      "prompt": PROMPT, "header_prompt": len(PROMPT)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
