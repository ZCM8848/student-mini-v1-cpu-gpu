"""Loader for the delivered ``ptq.npz`` deployment checkpoint.

The checkpoint is a NumPy ``.npz`` archive.  This parser reads the archive with
the Python standard library only and converts every tensor to a row-major flat
list, which is the layout consumed by both target backends.
"""
from __future__ import annotations

import ast
import hashlib
import json
import struct
import zipfile
from dataclasses import dataclass
from pathlib import Path

# SHA-256 of the accepted PTQ deployment recorded in data/nano/model-card.json.
EXPECTED_PTQ_SHA256 = (
    "809472c0b65cab930dbf05254f23bf6dd4a13f3b6b6ee76f08e4c086a9446b74"
)

SHAPES: dict[str, tuple[int, ...]] = {
    "embedding": (256, 16),
    "lm_head": (256, 16),
    "final_norm": (16,),
    "attention_norm": (1, 16),
    "moe_norm": (1, 16),
    "attention_q_nope": (1, 1, 16, 8),
    "attention_q_pe": (1, 1, 16, 4),
    "attention_index_q": (1, 1, 16, 8),
    "attention_ckv": (1, 16, 8),
    "attention_kpe": (1, 16, 4),
    "attention_index_k": (1, 16, 8),
    "attention_out": (1, 8, 16),
    "router": (1, 16, 2),
    "gate": (1, 2, 16, 16),
    "up": (1, 2, 16, 16),
    "down": (1, 2, 16, 16),
    "shared_gate": (1, 16, 16),
    "shared_up": (1, 16, 16),
    "shared_down": (1, 16, 16),
}

# C enum order, kept for documentation / evidence.
TENSOR_ORDER = [
    "embedding",
    "lm_head",
    "final_norm",
    "attention_norm",
    "moe_norm",
    "attention_q_nope",
    "attention_q_pe",
    "attention_index_q",
    "attention_ckv",
    "attention_kpe",
    "attention_index_k",
    "attention_out",
    "router",
    "gate",
    "up",
    "down",
    "shared_gate",
    "shared_up",
    "shared_down",
]


@dataclass(frozen=True)
class Checkpoint:
    path: Path
    sha256: str
    arrays: dict[str, list[int]]
    scales: dict[str, float]
    metadata: dict
    metadata_sha256: str

    def tensor(self, name: str) -> list[int]:
        return self.arrays[name]

    def scale(self, name: str) -> float:
        return self.scales[name]

    @classmethod
    def load(
        cls, path: Path, *, expected_sha256: str = EXPECTED_PTQ_SHA256
    ) -> "Checkpoint":
        path = Path(path).resolve()
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if expected_sha256 and digest != expected_sha256:
            raise ValueError(
                f"checkpoint SHA-256 mismatch: expected {expected_sha256}, got {digest}"
            )
        arrays: dict[str, list[int]] = {}
        metadata: dict | None = None
        with zipfile.ZipFile(path) as archive:
            for member in archive.namelist():
                blob = archive.read(member)
                name = member[:-4] if member.endswith(".npy") else member
                flat, shape, dtype = _parse_npy(blob)
                if name == "metadata_utf8":
                    metadata = json.loads(bytes(flat).decode("utf-8"))
                    continue
                if name not in SHAPES:
                    raise ValueError(f"unexpected tensor in checkpoint: {name}")
                if tuple(shape) != SHAPES[name]:
                    raise ValueError(f"{name}: shape {shape} != {SHAPES[name]}")
                if dtype != "|i1":
                    raise ValueError(f"{name}: dtype {dtype} != int8")
                if len(flat) != _size(SHAPES[name]):
                    raise ValueError(f"{name}: ragged tensor")
                arrays[name] = [int(value) for value in flat]
        if metadata is None:
            raise ValueError("checkpoint has no metadata_utf8")
        if set(arrays) != set(SHAPES):
            missing = sorted(set(SHAPES) - set(arrays))
            extra = sorted(set(arrays) - set(SHAPES))
            raise ValueError(f"tensor set mismatch: missing={missing} extra={extra}")
        if metadata.get("runtime_semantics") != "student-mini-native-int8-bf16-v1":
            raise ValueError("unsupported runtime semantics")
        if metadata.get("prefill_topk") != 4:
            raise ValueError("unsupported prefill top-k")
        profile = metadata.get("profile")
        if not isinstance(profile, dict) or profile.get("hidden") != 16:
            raise ValueError("unsupported model profile")
        scales = {name: float(value) for name, value in metadata["scales"].items()}
        if set(scales) != set(SHAPES):
            raise ValueError("scale set does not match tensor set")
        metadata_sha256 = hashlib.sha256(
            json.dumps(metadata, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        return cls(
            path=path,
            sha256=digest,
            arrays=arrays,
            scales=scales,
            metadata=metadata,
            metadata_sha256=metadata_sha256,
        )


def _size(shape: tuple[int, ...]) -> int:
    size = 1
    for dimension in shape:
        size *= dimension
    return size


def _parse_npy(raw: bytes) -> tuple[list, tuple[int, ...], str]:
    """Parse the subset of the NPY format used by the delivered checkpoint."""
    if raw[:6] != b"\x93NUMPY":
        raise ValueError("not an NPY payload")
    major = raw[6]
    if major == 1:
        header_size = struct.unpack("<H", raw[8:10])[0]
        header_start = 10
    elif major in (2, 3):
        header_size = struct.unpack("<I", raw[8:12])[0]
        header_start = 12
    else:
        raise ValueError(f"unsupported NPY version {major}")
    header = raw[header_start : header_start + header_size].decode("latin1")
    info = ast.literal_eval(header)
    data = raw[header_start + header_size :]
    descr = info["descr"]
    shape = tuple(int(value) for value in info["shape"])
    fortran = bool(info["fortran_order"])
    if descr == "|i1":
        code, item_size = "b", 1
    elif descr == "|u1":
        code, item_size = "B", 1
    else:
        raise ValueError(f"unsupported NPY dtype {descr}")
    count = _size(shape)
    flat = list(struct.unpack("<" + code * count, data[: count * item_size])) if count else []
    if fortran and len(shape) > 1:
        flat = _fortran_to_row_major(flat, shape)
    return flat, shape, descr


def _fortran_to_row_major(flat: list[int], shape: tuple[int, ...]) -> list[int]:
    strides: list[int] = []
    stride = 1
    for dimension in shape:
        strides.append(stride)
        stride *= dimension

    def lookup(index: tuple[int, ...]) -> int:
        return flat[sum(i * s for i, s in zip(index, strides))]

    def build(prefix: tuple[int, ...], dimensions: tuple[int, ...]) -> list:
        if not dimensions:
            return [lookup(prefix)]
        return [
            build(prefix + (i,), dimensions[1:]) for i in range(dimensions[0])
        ]

    nested = build((), shape)
    result: list[int] = []

    def flatten(node: list) -> None:
        for item in node:
            if isinstance(item, list):
                flatten(item)
            else:
                result.append(item)

    flatten(nested)
    return result
