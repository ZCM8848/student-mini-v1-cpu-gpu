#!/usr/bin/env python3
"""Generate inputs.bin (1000 x 1936 bytes) from read-only source/ vectors.jsonl."""
import os
import json, struct
from pathlib import Path

SOC_ROOT = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[6])).resolve()
VECTORS = SOC_ROOT / "source/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl"
OUT = SOC_ROOT / "deliverables/p3-optimize/synth/pincmp/rtl_verify/test1000/inputs.bin"
RECORD_BYTES = 1936

def flatten(value):
    return [v for row in value for v in flatten(row)] if isinstance(value, list) else [value]

def encode(item, ordinal):
    inp = item["inputs"]
    shape = item["case"]["shape"]
    op = item["case"]["operator"]
    s = inp["scales"]
    words = [0] * 32
    words[:14] = [
        0x31494E4D,
        int(op[-1]),
        ordinal,
        item["seed"],
        shape.get("query", shape.get("rows", 0)),
        shape.get("length", 0),
        shape.get("topk", 0),
        shape.get("splits", 0),
        shape.get("hidden", 0),
        shape.get("intermediate", 0),
        inp["layout"]["page_size"],
        int(inp["layout"]["causal"]),
        int(inp["protocol"]["inject_dma_error"]),
        len(inp["layout"]["pages"]),
    ]
    for i, v in enumerate(inp.get("expert_ids", [])):
        words[14 + i] = v
    floats = [s[k] for k in ("input", "gate", "up", "intermediate", "down", "score", "value")] + inp.get("route_weights", [0.0, 0.0])
    floats = floats + [0.0] * (9 - len(floats))
    for i, value in enumerate(floats):
        value = {"NaN": float("nan"), "+Inf": float("inf"), "-Inf": -float("inf")}.get(value, value) if isinstance(value, str) else value
        words[16 + i] = struct.unpack("<I", struct.pack("<f", value))[0]
    witness = inp.get("primitive_witness", {})
    if witness.get("kind") == "rne-integer-division":
        words[25:28] = [1, witness["numerator"] & 0xFFFFFFFF, witness["denominator"]]
    if witness.get("kind") == "int8-saturation":
        words[25] = 2
        words[28] = witness["value"] & 0xFFFFFFFF
    for i, page in enumerate(inp["layout"]["pages"]):
        words[29 + i] = page
    result = bytearray(struct.pack("<32I", *words))
    for key, size in [
        ("activations" if op == "p3" else "query", 32),
        ("keys", 96),
        ("values", 64),
        ("index_query", 16),
        ("index_keys", 64),
        ("gate", 512),
        ("up", 512),
        ("down", 512),
    ]:
        values = flatten(inp.get(key, []))
        if len(values) > size:
            raise ValueError(f"{key} exceeds mini record")
        result.extend(bytes(v & 255 for v in values) + bytes(size - len(values)))
    assert len(result) == RECORD_BYTES
    return bytes(result)

def main():
    rows = [json.loads(line) for line in VECTORS.read_text().splitlines()]
    image = b"".join(encode(item, i) for i, item in enumerate(rows))
    OUT.write_bytes(image)
    print(f"Wrote {OUT} ({len(rows)} records, {len(image)} bytes)")

if __name__ == "__main__":
    main()
