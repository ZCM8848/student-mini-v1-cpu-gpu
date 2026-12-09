#!/usr/bin/env python3
"""Verify staged OpenRAM macros and write openram/staged_manifest.json with SHA-256 bindings."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

BASE = Path("/mnt/hotmodels/SOC/deliverables/gpu-hier-signoff")
STAGED = BASE / "openram/staged"
OUT = BASE / "openram/staged_manifest.json"
MACROS = (
    "vortex_dp_80x64_w4",
    "vortex_sp_32x256_w1",
    "vortex_sp_64x128_w8",
    "vortex_sp_32x1024_w4",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    records = []
    for name in MACROS:
        mdir = STAGED / name
        req = {
            f"{name}.lef": mdir / f"{name}.lef",
            f"{name}_TT_1p8V_25C.lib": mdir / f"{name}_TT_1p8V_25C.lib",
            f"{name}.gds": mdir / f"{name}.gds",
            f"{name}.v": mdir / f"{name}.v",
            "dogbones.json": mdir / "dogbones.json",
            "lef_dbu_audit.json": mdir / "lef_dbu_audit.json",
        }
        for k, p in req.items():
            if not p.is_file() or p.stat().st_size == 0:
                raise FileNotFoundError(f"Missing or empty staged macro file: {p}")

        db_audit = json.loads(req["lef_dbu_audit.json"].read_text())
        if db_audit.get("target_dbu_per_micron") != 1000:
            raise ValueError(f"{name}: LEF DBU is not 1000: {db_audit}")

        dogbones = json.loads(req["dogbones.json"].read_text())
        if dogbones.get("macro_origin_um") != [15.64, 62.56]:
            raise ValueError(f"{name}: unexpected macro_origin_um: {dogbones.get('macro_origin_um')}")

        lef_txt = req[f"{name}.lef"].read_text()
        m_size = re.search(r"^\s*SIZE\s+([0-9.]+)\s+BY\s+([0-9.]+)\s*;", lef_txt, re.M)
        assert m_size, f"No SIZE in {req[f'{name}.lef']}"

        records.append({
            "macro_name": name,
            "size_um": [float(m_size.group(1)), float(m_size.group(2))],
            "macro_origin_um": dogbones["macro_origin_um"],
            "artifacts": {
                k: {"path": str(p), "bytes": p.stat().st_size, "sha256": sha256(p)}
                for k, p in req.items()
            },
        })

    manifest = {
        "schema_version": 1,
        "status": "PASS",
        "macros": records,
    }
    OUT.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Wrote {OUT} ({len(records)} staged macros verified)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
