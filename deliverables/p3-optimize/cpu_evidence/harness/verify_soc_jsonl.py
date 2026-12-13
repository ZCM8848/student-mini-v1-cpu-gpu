#!/usr/bin/env python3
"""Verify closed-loop Full-SoC 1000-test JSONL output against source/data/golden/vectors.jsonl."""
import json
import os
import sys
from pathlib import Path

SOC_ROOT = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[4])).resolve()
VECTORS = SOC_ROOT / "source/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl"
STATUS_MAP = {
    0: "OK",
    1: "BAD_DESCRIPTOR",
    2: "BAD_LENGTH",
    4: "NUMERIC_ERROR",
    5: "BUS_ERROR",
    6: "DMA_INJECT_UNHANDLED",
}


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Usage: verify_soc_jsonl.py <out.jsonl>")
    out_path = Path(sys.argv[1])
    rows = []
    probe = None
    for line in out_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or not s.startswith("{"):
            continue
        obj = json.loads(s)
        if "probe_status" in obj:
            probe = obj
        elif "ordinal" in obj:
            rows.append(obj)

    vecs = [json.loads(l) for l in VECTORS.read_text(encoding="utf-8").splitlines() if l.strip()]
    fail = 0
    passed = 0
    dma_hw_pass = 0
    for r in rows:
        idx = r["ordinal"]
        g = vecs[idx]["golden"]
        st_str = STATUS_MAP.get(r["status"], f"UNK({r['status']})")
        exp_st = g["expected_status"]
        bits = [int(x, 16) for x in r["bits"].split(",") if x] if r.get("bits") else []
        exp_sel = [tok for row in g.get("selected_token_ids", []) for tok in row]
        ok = True
        if st_str != exp_st:
            ok = False
        elif exp_st == "OK":
            sel_ok = (r.get("selected", []) == exp_sel) if vecs[idx]["case"]["operator"] == "p1" else True
            if bits != g.get("output_bits", []) or not sel_ok:
                ok = False
        if exp_st == "BUS_ERROR":
            if r["status"] != 5 or r.get("dma_bytes", 0) <= 0:
                ok = False
            else:
                dma_hw_pass += 1
        if ok:
            passed += 1
        else:
            fail += 1
            if fail <= 10:
                print(f"FAIL ordinal={idx} id={vecs[idx]['case']['id']} got_st={st_str}({r['status']}) exp={exp_st} dma={r.get('dma_bytes')} len={len(bits)}/{len(g.get('output_bits',[]))}")

    print(f"File: {out_path} | Probe={probe} | Rows={len(rows)} | PASS={passed} (HW_BUS_ERROR={dma_hw_pass}) | FAIL={fail}")
    return 1 if fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
