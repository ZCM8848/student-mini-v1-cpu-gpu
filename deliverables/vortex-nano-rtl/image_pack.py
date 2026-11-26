"""Pack NanoChat deployment image for Vortex RTLSIM.

Independent image format: a self-describing binary with a 64-byte header
containing offsets, so the device host launcher can read prompt length at
runtime (one kernel build serves all 12 frozen questions).

Image layout:
  [0..63]   header (magic, prompt_count, scales_offset, prompt_offset, ...)
  [64..]    weight tensors, 64-byte aligned, sorted by tensor name
  [...]     scales (fp32 array, sorted by tensor name)
  [...]     prompt tokens (u32 array)
  [...]     generated placeholder (12 * u32)
  [...]     kv_cache scratch (32*32*2 bytes)
  [...]     operator scratch (1 MiB)

No expected/golden tokens are written to the image.
"""
from dataclasses import dataclass
import hashlib
import json
import struct
from pathlib import Path
import sys

# Weight tensor names in sorted order (matches the source-tree NanoChat ABI).
# Each entry: (name, numpy-shape). The device code reads them by offset.
WEIGHT_TENSORS = [
    'attention_ckv',          # (1, 16, 8)
    'attention_index_k',      # (1, 16, 8)
    'attention_index_q',      # (1, 1, 16, 8)
    'attention_kpe',          # (1, 16, 4)
    'attention_norm',         # (1, 16)
    'attention_out',          # (1, 8, 16)
    'attention_q_nope',       # (1, 1, 16, 8)
    'attention_q_pe',         # (1, 1, 16, 4)
    'down',                   # (1, 2, 16, 16)
    'embedding',              # (256, 16)
    'final_norm',             # (16,)
    'gate',                   # (1, 2, 16, 16)
    'lm_head',                # (256, 16)
    'moe_norm',               # (1, 16)
    'router',                 # (1, 16, 2)
    'shared_down',            # (1, 16, 16)
    'shared_gate',            # (1, 16, 16)
    'shared_up',              # (1, 16, 16)
    'up',                     # (1, 2, 16, 16)
]

# Special token IDs (from the NanoChat tokenizer definition).
PAD, BOS, USER, ASSISTANT, EOS, UNK = 0, 1, 2, 3, 4, 5

# Image header: 64 bytes
#   u32 magic = 0x4F4E4156 ("VANO")
#   u32 version = 1
#   u32 prompt_count
#   u32 num_weights
#   u32 num_scales
#   u32 reserved
#   u64 scales_offset
#   u64 prompt_offset
#   u64 generated_offset
#   u64 kv_cache_offset
#   u64 scratch_offset
#   u32 total_size
#   u32 reserved2
HEADER_SIZE = 64
HEADER_MAGIC = 0x4F4E4156
HEADER_VERSION = 1

# Fixed scratch sizes.
KV_CACHE_BYTES = 0                 # NanoChat uses its own workspace, not image KV cache
GENERATED_BYTES = 12 * 4           # 12 u32 tokens
SCRATCH_BYTES = 0                  # NanoChat doesn't use image scratch
PROMPT_SLOTS = 32                  # Fixed prompt area: 32 u32 slots (max context)
PROMPT_AREA_BYTES = PROMPT_SLOTS * 4  # 128 bytes, always

# Alignment for weight segments.
ALIGN = 64


def _aligned(offset: int) -> int:
    return (offset + ALIGN - 1) // ALIGN * ALIGN


def encode_prompt(question: str, characters: dict) -> list:
    """Encode a question into NanoChat prompt tokens.

    prompt = [BOS, USER, <char tokens>, ASSISTANT]
    Characters not in the vocabulary map to UNK (5).
    """
    prompt = [BOS, USER]
    for ch in question:
        prompt.append(characters.get(ch, UNK))
    prompt.append(ASSISTANT)
    if len(prompt) + 12 > 32:
        raise ValueError(f'question too long: {len(prompt)} prompt + 12 gen > 32 context')
    return prompt


def pack_image(arrays: dict, scales: dict, question: str, characters: dict) -> tuple:
    """Pack weights, scales, and prompt into a self-describing image.

    Args:
        arrays: dict of tensor_name -> numpy int8 array
        scales: dict of tensor_name -> float32 scale
        question: the question string
        characters: dict of char -> token_id

    Returns:
        (image_bytes, manifest_dict)
    """
    import numpy as np

    prompt = encode_prompt(question, characters)

    # Verify all required tensors are present.
    for name in WEIGHT_TENSORS:
        if name not in arrays:
            raise ValueError(f'missing weight tensor: {name}')
        if name not in scales:
            raise ValueError(f'missing scale: {name}')

    image = bytearray()
    segments = {}

    # Reserve header space.
    image.extend(bytes(HEADER_SIZE))

    # Pack weight tensors in sorted order.
    weight_offsets = []
    for name in WEIGHT_TENSORS:
        arr = np.ascontiguousarray(arrays[name])
        if arr.dtype != np.int8:
            raise ValueError(f'tensor {name} is not int8: {arr.dtype}')
        payload = arr.tobytes()
        offset = _aligned(len(image))
        image.extend(bytes(offset - len(image)))  # padding
        image.extend(payload)
        segments['weight.' + name] = dict(offset=offset, size=len(payload))
        weight_offsets.append(offset)

    # Pack scales (fp32, in WEIGHT_TENSORS order).
    scales_offset = _aligned(len(image))
    image.extend(bytes(scales_offset - len(image)))
    scales_bytes = b''.join(struct.pack('<f', float(scales[name])) for name in WEIGHT_TENSORS)
    image.extend(scales_bytes)
    segments['scales.fp32'] = dict(offset=scales_offset, size=len(scales_bytes))

    # Pack prompt tokens (fixed 32 u32 slots; actual count in header).
    prompt_offset = _aligned(len(image))
    image.extend(bytes(prompt_offset - len(image)))
    prompt_bytes = struct.pack(f'<{PROMPT_SLOTS}I', *prompt, *([0] * (PROMPT_SLOTS - len(prompt))))
    image.extend(prompt_bytes)
    segments['prompt.tokens.u32'] = dict(offset=prompt_offset, size=len(prompt_bytes))

    # Pack generated tokens placeholder (12 u32, initialized to 0).
    generated_offset = _aligned(len(image))
    image.extend(bytes(generated_offset - len(image)))
    image.extend(struct.pack('<12I', *([0] * 12)))
    segments['generated.tokens.u32'] = dict(offset=generated_offset, size=GENERATED_BYTES)

    # KV cache scratch (zeroed).
    kv_offset = _aligned(len(image))
    image.extend(bytes(kv_offset - len(image)))
    image.extend(bytes(KV_CACHE_BYTES))
    segments['kv_cache'] = dict(offset=kv_offset, size=KV_CACHE_BYTES)

    # Operator scratch (1 MiB, zeroed).
    scratch_offset = _aligned(len(image))
    image.extend(bytes(scratch_offset - len(image)))
    image.extend(bytes(SCRATCH_BYTES))
    segments['operator_scratch'] = dict(offset=scratch_offset, size=SCRATCH_BYTES)

    # Pad image to 64-byte boundary.
    image.extend(bytes((-len(image)) % ALIGN))
    total_size = len(image)

    # Write header (64 bytes total).
    # [0..23]  6 u32: magic, version, prompt_count, num_weights, num_scales, reserved
    # [24..63] 5 u64: scales_offset, prompt_offset, generated_offset, kv_offset, scratch_offset
    struct.pack_into('<IIIIII', image, 0,
                     HEADER_MAGIC, HEADER_VERSION, len(prompt), len(WEIGHT_TENSORS),
                     len(WEIGHT_TENSORS), 0)
    struct.pack_into('<QQQQQ', image, 24,
                     scales_offset, prompt_offset, generated_offset,
                     kv_offset, scratch_offset)

    manifest = dict(
        magic=HEADER_MAGIC,
        version=HEADER_VERSION,
        size_bytes=total_size,
        prompt_tokens=prompt,
        prompt_count=len(prompt),
        question=question,
        segments=segments,
        weight_order=WEIGHT_TENSORS,
        weight_offsets=weight_offsets,
        scales_offset=scales_offset,
        prompt_offset=prompt_offset,
        generated_offset=generated_offset,
        kv_cache_offset=kv_offset,
        scratch_offset=scratch_offset,
        contains_expected_tokens=False,
    )
    return bytes(image), manifest


def write_header_h(manifest: dict, path: Path):
    """Write the C header with compile-time constants for the image layout.

    The host launcher uses these macros to locate data in the image at runtime.
    """
    macro = lambda s: ''.join(c if c.isalnum() else '_' for c in s.upper())
    lines = [
        '// Generated by image_pack.py — independent Vortex RTLSIM NanoChat image header.',
        '#ifndef VORTEX_NANO_IMAGE_H',
        '#define VORTEX_NANO_IMAGE_H',
        '',
        f'#define VORTEX_NANO_IMAGE_MAGIC 0x{manifest["magic"]:08X}u',
        f'#define VORTEX_NANO_IMAGE_VERSION {manifest["version"]}u',
        f'#define VORTEX_NANO_IMAGE_BYTES {manifest["size_bytes"]}u',
        f'#define VORTEX_NANO_NUM_WEIGHTS {len(manifest["weight_order"])}u',
        f'#define VORTEX_NANO_NUM_SCALES {len(manifest["weight_order"])}u',
        '',
    ]
    for name, seg in manifest['segments'].items():
        m = macro(name)
        lines.append(f'#define VORTEX_NANO_SEGMENT_{m}_OFFSET {seg["offset"]}u')
        lines.append(f'#define VORTEX_NANO_SEGMENT_{m}_SIZE {seg["size"]}u')
    lines += [
        '',
        f'#define VORTEX_NANO_MAX_PROMPT 32u',
        f'#define VORTEX_NANO_MAX_TOKENS 12u',
        f'#define VORTEX_NANO_VOCAB 256u',
        f'#define VORTEX_NANO_HIDDEN 16u',
        f'#define VORTEX_NANO_CONTEXT 32u',
        '',
        '// Prompt count is read at runtime from image header offset 8.',
        '// Weight offsets are stored sequentially in the image after the header.',
        '#endif',
        '',
    ]
    path.write_text('\n'.join(lines))


def load_checkpoint(npz_path: Path) -> tuple:
    """Load NanoChat weights and scales from ptq.npz.

    Returns (arrays, scales, tokenizer_characters).
    """
    import numpy as np

    with np.load(npz_path, allow_pickle=False) as archive:
        metadata = json.loads(bytes(archive['metadata_utf8']).decode('utf-8'))
        expected_semantics = 'student-mini-native-int8-bf16-v1'
        if metadata.get('runtime_semantics') != expected_semantics:
            raise ValueError(f'incompatible checkpoint semantics: {metadata.get("runtime_semantics")}')
        arrays = {name: archive[name].copy() for name in archive.files if name != 'metadata_utf8'}
        scales = metadata['scales']

    return arrays, scales, metadata


def load_tokenizer(candidate_dir: Path) -> dict:
    """Load the character tokenizer from the candidate's inputs.json."""
    inputs = json.loads((candidate_dir / 'inputs.json').read_text(encoding='utf-8'))
    tokenizer = inputs['tokenizer']
    special = tokenizer['special']
    if special != dict(PAD=0, BOS=1, USER=2, ASSISTANT=3, EOS=4, UNK=5):
        raise ValueError('unexpected tokenizer special IDs')
    characters = tokenizer['characters']
    return characters


if __name__ == '__main__':
    # Quick self-test: pack one image and verify structure.
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--npz', type=Path, required=True, help='Path to ptq.npz')
    parser.add_argument('--candidate', type=Path, required=True, help='Candidate directory with inputs.json')
    parser.add_argument('--question', default='你好呀')
    parser.add_argument('--out', type=Path, required=True, help='Output directory')
    args = parser.parse_args()

    arrays, scales, metadata = load_checkpoint(args.npz)
    characters = load_tokenizer(args.candidate)
    image, manifest = pack_image(arrays, scales, args.question, characters)

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'image.bin').write_bytes(image)
    (args.out / 'manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n')
    write_header_h(manifest, args.out / 'vortex_nano_image.h')

    print(json.dumps(dict(
        out=str(args.out),
        size_bytes=len(image),
        prompt=manifest['prompt_tokens'],
        prompt_count=manifest['prompt_count'],
        image_sha256=hashlib.sha256(image).hexdigest(),
    )))
