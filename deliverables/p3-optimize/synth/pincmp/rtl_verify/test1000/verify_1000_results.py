#!/usr/bin/env python3
"""Compare 1000 RTL execution outputs against source/ golden vectors.jsonl (read-only)."""
import os
import json, sys
from collections import Counter
from pathlib import Path

VECTORS = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[6])).resolve() / "source/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl"
STATUSES = {"OK": 0, "BAD_DESCRIPTOR": 1, "BAD_LENGTH": 2, "BAD_PAGE": 3, "NUMERIC_ERROR": 4, "BUS_ERROR": 5}

def main():
    if len(sys.argv) < 2:
        print("usage: verify_1000_results.py <rtl_out.jsonl>")
        return 2
    golden_rows = [json.loads(l) for l in VECTORS.read_text().splitlines()]
    actual_rows = [json.loads(l) for l in Path(sys.argv[1]).read_text().splitlines()]
    assert len(golden_rows) == 1000, f"expected 1000 golden rows, got {len(golden_rows)}"
    assert len(actual_rows) == 1000, f"expected 1000 actual rows, got {len(actual_rows)}"

    counts = Counter()
    by_op = Counter()
    by_status = Counter()
    p3_ok_cycles = []
    total_cycles = 0
    failures = []

    for i, (g, a) in enumerate(zip(golden_rows, actual_rows)):
        assert a["ordinal"] == i
        op = g["case"]["operator"]
        exp = g["golden"]
        exp_st = STATUSES[exp["expected_status"]]
        total_cycles += a["cycles"]

        if a["status"] == 6 and exp_st == 5 and g["inputs"]["protocol"]["inject_dma_error"]:
            counts["DMA_INJECT_WITNESS"] += 1
            by_op[(op, "DMA_INJECT_WITNESS")] += 1
            by_status["BUS_ERROR(dma_witness)"] += 1
            continue

        ok = (a["status"] == exp_st) and (a["bits"] == exp["output_bits"])
        if "primitive_witness_result" in exp:
            ok = ok and (a["primitive"] == exp["primitive_witness_result"])
        if op == "p1" and exp["output_bits"]:
            exp_sel = [x for ids in exp["selected_token_ids"] for x in ids]
            ok = ok and (a["selected"] == exp_sel)

        if ok:
            counts["PASS"] += 1
            by_op[(op, "PASS")] += 1
            by_status[exp["expected_status"]] += 1
            if op == "p3" and exp_st == 0:
                p3_ok_cycles.append(a["cycles"])
        else:
            counts["FAIL"] += 1
            by_op[(op, "FAIL")] += 1
            if len(failures) < 10:
                failures.append((i, g["case"]["id"], op, exp_st, a["status"], exp["output_bits"][:4], a["bits"][:4]))

    print(f"File: {sys.argv[1]}")
    print(f"Summary: PASS={counts['PASS']}, DMA_INJECT_WITNESS={counts['DMA_INJECT_WITNESS']}, FAIL={counts['FAIL']} (Total={sum(counts.values())}/1000)")
    print(f"By operator: P1(pass={by_op[('p1','PASS')]}, dma={by_op[('p1','DMA_INJECT_WITNESS')]}, fail={by_op[('p1','FAIL')]}), "
          f"P2(pass={by_op[('p2','PASS')]}, dma={by_op[('p2','DMA_INJECT_WITNESS')]}, fail={by_op[('p2','FAIL')]}), "
          f"P3(pass={by_op[('p3','PASS')]}, dma={by_op[('p3','DMA_INJECT_WITNESS')]}, fail={by_op[('p3','FAIL')]})")
    print(f"By status: {dict(by_status)}")
    if p3_ok_cycles:
        print(f"P3 OK ({len(p3_ok_cycles)} cases): total={sum(p3_ok_cycles):,} cyc, avg={sum(p3_ok_cycles)/len(p3_ok_cycles):.1f} cyc")
    print(f"All 1000 cases sum cycles: {total_cycles:,}")
    if failures:
        print("FIRST FAILURES:", failures)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
