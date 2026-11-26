#!/usr/bin/env python3
"""Generate pre-packed uint32_t weight arrays from the transposed _t arrays
in vectors/weights.h, and append them as a new section.

This eliminates runtime pack4() calls in the P3 expert hot loop (S2 optimization).
The packing is a pure byte rearrangement — bit-identical to runtime pack4().
"""
import re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WH = HERE.parent / "vectors" / "weights.h"

def parse_int8_array(text, name):
    """Extract an int8_t array from the C source."""
    m = re.search(rf'static const int8_t {name}\[(\d+)\]\s*=\s*\{{([^}}]+)\}}', text)
    if not m:
        raise ValueError(f"array {name} not found")
    vals = [int(x.strip()) for x in m.group(2).split(",")]
    return vals

def pack4(b0, b1, b2, b3):
    """Pack 4 int8 into a uint32 (little-endian), matching firmware pack4()."""
    return (b0 & 0xFF) | ((b1 & 0xFF) << 8) | ((b2 & 0xFF) << 16) | ((b3 & 0xFF) << 24)

def pack_transposed(arr, count):
    """Pack a transposed (out-major) int8 array into uint32 words.
    
    Layout: arr[j*16 + k] for j in 0..count-1, k in 0..15
    Packed: packed[j*4 + w] = pack4(arr[j*16+w*4], arr[j*16+w*4+1], arr[j*16+w*4+2], arr[j*16+w*4+3])
    for w in 0..3
    """
    words = []
    for j in range(count):
        for w in range(4):
            base = j * 16 + w * 4
            words.append(pack4(arr[base], arr[base+1], arr[base+2], arr[base+3]))
    return words

def emit_packed(name, words):
    body = ",".join(f"0x{w:08x}u" for w in words)
    return f"static const uint32_t {name}[{len(words)}] = {{{body}}};"

def main():
    text = WH.read_text()
    
    # Check if already has packed section
    if "/* Pre-packed" in text:
        print("weights.h already has packed section, skipping")
        return 0
    
    arrays = {
        "p3_gate_w_t": 512,
        "p3_up_w_t": 512,
        "p3_down_w_t": 512,
        "p3_shared_gate_w_t": 256,
        "p3_shared_up_w_t": 256,
        "p3_shared_down_w_t": 256,
    }
    
    lines = ["\n/* Pre-packed uint32_t weight arrays (S2 optimization).",
             " * Generated from the _t arrays above by tools/gen_packed_weights.py.",
             " * Each uint32 packs 4 int8 weights (little-endian), matching pack4().",
             " * Bit-identical byte rearrangement — no semantic change. */"]
    
    for name, size in arrays.items():
        arr = parse_int8_array(text, name)
        assert len(arr) == size, f"{name}: expected {size}, got {len(arr)}"
        count = size // 16  # number of output rows
        words = pack_transposed(arr, count)
        packed_name = name + "_p"
        lines.append(emit_packed(packed_name, words))
    
    # Also pack the full model weights for end-to-end generation
    full_arrays = {
        "p3_full_gate": 512,
        "p3_full_up": 512,
        "p3_full_down": 512,
        "p3_full_shared_gate": 256,
        "p3_full_shared_up": 256,
        "p3_full_shared_down": 256,
    }
    for name, size in full_arrays.items():
        arr = parse_int8_array(text, name)
        assert len(arr) == size, f"{name}: expected {size}, got {len(arr)}"
        count = size // 16
        words = pack_transposed(arr, count)
        packed_name = name + "_t_p"
        lines.append(emit_packed(packed_name, words))
    
    with open(WH, "a") as f:
        f.write("\n".join(lines) + "\n")
    
    print(f"Appended {len(arrays)+len(full_arrays)} packed arrays to {WH}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
