#!/usr/bin/env python3
"""Aggregate closed-loop Full-SoC 1,000-test & 13-session Nano results into JSON."""
import argparse
import hashlib
import json
import math
import os
import re
import statistics
from pathlib import Path

SOC_ROOT = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[4])).resolve()
VECTORS = SOC_ROOT / "source/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl"
SESSIONS = SOC_ROOT / "source/student-mini-v1-cpu-gpu/data/nano/sessions.json"
MODEL_CARD = SOC_ROOT / "source/student-mini-v1-cpu-gpu/data/nano/model-card.json"
PTQ_NPZ = (
    SOC_ROOT
    / "source/student-mini-v1-cpu-gpu/sources/build/student-mini/native-nano/"
    "876398eac822028468e275044f350988a847429d5c3a2f3aed2be1e74ca47572/ptq.npz"
)
CLOCK_HZ = 100_000_000.0
US_PER_CYC = 1e6 / CLOCK_HZ
MS_PER_CYC = 1e3 / CLOCK_HZ


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rel_to_root(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(SOC_ROOT))
    except ValueError:
        return str(path)


def geomean(vals):
    return math.exp(sum(math.log(x) for x in vals) / len(vals)) if vals else 0.0


def load_ops(path):
    probe = None
    rows = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s.startswith("{"):
            continue
        obj = json.loads(s)
        if "probe_status" in obj:
            probe = obj
        elif "ordinal" in obj:
            rows[obj["ordinal"]] = obj
    assert len(rows) == 1000, f"{path}: expected 1000 rows, got {len(rows)}"
    return probe, rows


def load_nano(path):
    rows = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s.startswith("{"):
            continue
        obj = json.loads(s)
        if "session" in obj:
            rows[obj["session"]] = obj
    assert len(rows) == 13, f"{path}: expected 13 sessions, got {len(rows)}"
    return [rows[i] for i in range(13)]


def parse_walls(path):
    walls = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = re.search(r"wall_seconds=([0-9.]+)", line)
        if m:
            walls.append(float(m.group(1)))
    return walls


def summarize_ops(ops_path, base_ops_path=None):
    vecs = [json.loads(l) for l in VECTORS.read_text(encoding="utf-8").splitlines() if l.strip()]
    probe, rows = load_ops(ops_path)
    base_rows = load_ops(base_ops_path)[1] if base_ops_path else None

    status_map = {0: "OK", 1: "BAD_DESCRIPTOR", 2: "BAD_LENGTH", 4: "NUMERIC_ERROR", 5: "BUS_ERROR"}
    passed = 0
    hw_bus_err = 0
    row_passed = [False] * 1000
    for i in range(1000):
        r = rows[i]
        g = vecs[i]["golden"]
        exp_st = g["expected_status"]
        got_st = status_map.get(r["status"], f"UNK({r['status']})")
        bits = [int(x, 16) for x in r["bits"].split(",") if x] if r.get("bits") else []
        exp_sel = [t for row in g.get("selected_token_ids", []) for t in row]
        sel_ok = (r.get("selected", []) == exp_sel) if vecs[i]["case"]["operator"] == "p1" else True
        if got_st == exp_st and (exp_st != "OK" or (bits == g.get("output_bits", []) and sel_ok)):
            if exp_st != "BUS_ERROR" or r.get("dma_bytes", 0) > 0:
                passed += 1
                row_passed[i] = True
                if exp_st == "BUS_ERROR":
                    hw_bus_err += 1

    def case_no(i):
        return int(vecs[i]["case"]["id"].split("-")[-1])

    categories = {
        "basic_01_12": [i for i in range(1000) if 1 <= case_no(i) <= 12],
        "numeric_13_24": [i for i in range(1000) if 13 <= case_no(i) <= 24],
        "layout_invalid_25_30": [i for i in range(1000) if 25 <= case_no(i) <= 30],
        "protocol_recovery_31_34": [i for i in range(1000) if case_no(i) >= 31],
    }

    by_category = {}
    for cname, idxs in categories.items():
        cycs = [rows[i]["cycles"] for i in idxs]
        inst = [rows[i]["instructions"] for i in idxs]
        ibus = [rows[i]["ibus_bytes"] for i in idxs]
        dbus = [rows[i]["dbus_bytes"] for i in idxs]
        dma = [rows[i]["dma_bytes"] for i in idxs]
        c_pass = sum(1 for i in idxs if row_passed[i])
        entry = {
            "count": len(idxs),
            "passed": c_pass,
            "failed": len(idxs) - c_pass,
            "cycles_sum": sum(cycs),
            "cycles_avg": sum(cycs) / len(cycs),
            "cycles_geomean": geomean(cycs),
            "latency_us_avg": (sum(cycs) / len(cycs)) * US_PER_CYC,
            "instructions_sum": sum(inst),
            "ibus_bytes_sum": sum(ibus),
            "dbus_bytes_sum": sum(dbus),
            "dma_bytes_sum": sum(dma),
        }
        if base_rows:
            sp = [base_rows[i]["cycles"] / rows[i]["cycles"] for i in idxs]
            b_sum = sum(base_rows[i]["cycles"] for i in idxs)
            entry["speedup_vs_baseline_geomean"] = geomean(sp)
            entry["speedup_vs_baseline_sum"] = b_sum / sum(cycs)
        by_category[cname] = entry

    groups = {
        "all": list(range(1000)),
        "ok": [i for i in range(1000) if vecs[i]["golden"]["expected_status"] == "OK"],
        "p1": [i for i in range(1000) if vecs[i]["case"]["operator"] == "p1"],
        "p1_ok": [i for i in range(1000) if vecs[i]["case"]["operator"] == "p1" and vecs[i]["golden"]["expected_status"] == "OK"],
        "p2": [i for i in range(1000) if vecs[i]["case"]["operator"] == "p2"],
        "p2_ok": [i for i in range(1000) if vecs[i]["case"]["operator"] == "p2" and vecs[i]["golden"]["expected_status"] == "OK"],
        "p3": [i for i in range(1000) if vecs[i]["case"]["operator"] == "p3"],
        "p3_ok": [i for i in range(1000) if vecs[i]["case"]["operator"] == "p3" and vecs[i]["golden"]["expected_status"] == "OK"],
        "bus_error": [i for i in range(1000) if vecs[i]["golden"]["expected_status"] == "BUS_ERROR"],
    }

    by_group = {}
    for gname, idxs in groups.items():
        cycs = [rows[i]["cycles"] for i in idxs]
        inst = [rows[i]["instructions"] for i in idxs]
        ibus = [rows[i]["ibus_bytes"] for i in idxs]
        dbus = [rows[i]["dbus_bytes"] for i in idxs]
        dma  = [rows[i]["dma_bytes"] for i in idxs]
        entry = {
            "count": len(idxs),
            "cycles_sum": sum(cycs),
            "cycles_avg": sum(cycs) / len(cycs),
            "cycles_geomean": geomean(cycs),
            "latency_us_avg": (sum(cycs) / len(cycs)) * US_PER_CYC,
            "instructions_sum": sum(inst),
            "ibus_bytes_sum": sum(ibus),
            "dbus_bytes_sum": sum(dbus),
            "dma_bytes_sum": sum(dma),
        }
        if base_rows:
            sp = [base_rows[i]["cycles"] / rows[i]["cycles"] for i in idxs]
            b_sum = sum(base_rows[i]["cycles"] for i in idxs)
            entry["speedup_vs_baseline_geomean"] = geomean(sp)
            entry["speedup_vs_baseline_sum"] = b_sum / sum(cycs)
        by_group[gname] = entry

    records = []
    for i in range(1000):
        r = rows[i]
        v = vecs[i]
        g = v["golden"]
        rec = {
            "ordinal": i,
            "case_id": v["case"]["id"],
            "operator": v["case"]["operator"],
            "seed": v["seed"],
            "status": r["status"],
            "expected_status": g["expected_status"],
            "passed": row_passed[i],
            "cycles": r["cycles"],
            "instructions": r["instructions"],
            "ibus_bytes": r["ibus_bytes"],
            "dbus_bytes": r["dbus_bytes"],
            "dma_bytes": r["dma_bytes"],
        }
        if base_rows:
            rec["speedup_vs_baseline"] = base_rows[i]["cycles"] / r["cycles"]
        records.append(rec)

    ops_p = Path(ops_path)
    out = {
        "schema_version": 2,
        "vectors_sha256": sha256_file(VECTORS),
        "input_jsonl": rel_to_root(ops_p),
        "input_jsonl_sha256": sha256_file(ops_p),
        "seeds": sorted({v["seed"] for v in vecs}),
        "seed_count": len({v["seed"] for v in vecs}),
        "total_cases": 1000,
        "passed": passed,
        "failed": 1000 - passed,
        "hw_bus_error_cases": hw_bus_err,
        "dma_probe": probe,
        "clock_hz": int(CLOCK_HZ),
        "categories": by_category,
        "groups": by_group,
        "records": records,
    }
    if base_rows:
        base_p = Path(base_ops_path)
        out["base_input_jsonl"] = rel_to_root(base_p)
        out["base_input_jsonl_sha256"] = sha256_file(base_p)
        ratios = [(rows[i]["cycles"] / base_rows[i]["cycles"], i, vecs[i]["case"]["id"],
                   base_rows[i]["cycles"], rows[i]["cycles"]) for i in range(1000)]
        regs = [x for x in ratios if x[0] > 1.05]
        slowed = sum(1 for x in ratios if x[0] > 1.0)
        improved = sum(1 for x in ratios if x[0] < 1.0)
        equal = sum(1 for x in ratios if x[0] == 1.0)
        ratios.sort(reverse=True)
        out["regression_gate"] = {
            "threshold": 1.05,
            "reg_gt_5pct_count": len(regs),
            "slowed_count": slowed,
            "improved_count": improved,
            "equal_count": equal,
            "max_cand_over_base_ratio": ratios[0][0],
            "worst_case": {"ordinal": ratios[0][1], "id": ratios[0][2],
                           "seed": vecs[ratios[0][1]]["seed"],
                           "base_cycles": ratios[0][3], "cand_cycles": ratios[0][4]},
            "passed": len(regs) == 0,
        }
    return out


def summarize_nano(nano_path, wall_path, base_nano_path=None):
    sess = list(json.loads(SESSIONS.read_text(encoding="utf-8"))["cpu"]["sessions"])
    sess.append({"question": "根号5等于几？", "domain": "math_sqrt5", "tokens": [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]})
    rows = load_nano(nano_path)
    base_rows = load_nano(base_nano_path) if base_nano_path else None
    walls = parse_walls(wall_path) if wall_path and Path(wall_path).exists() else []

    per_session = []
    all_itls = []
    tot_cyc = 0
    tot_gen = 0
    mismatches = 0
    for i, r in enumerate(rows):
        if r["tokens"] != sess[i]["tokens"]:
            mismatches += 1
        sc = r["step_cycles"]
        ttft_cyc = sc[0]
        itls = [sc[j] - sc[j - 1] for j in range(1, len(sc))]
        all_itls.extend(itls)
        tpot_cyc = (sc[-1] - sc[0]) / max(1, len(sc) - 1) if len(sc) > 1 else sc[0]
        cyc = r["cycles"]
        tot_cyc += cyc
        gen_tok = r["output_tokens"]
        gen_tok_no_eos = gen_tok - (1 if r["tokens"] and r["tokens"][-1] == 4 else 0)
        prompt_tok = int(r["prompt_tokens"])
        prompt_tok_no_sp = max(0, prompt_tok - 3)
        tot_gen += gen_tok
        e2e_s = cyc / CLOCK_HZ
        s_out = {
            "session": i,
            "question": sess[i]["question"],
            "domain": sess[i]["domain"],
            "input_tokens_with_special": prompt_tok,
            "input_tokens_without_special": prompt_tok_no_sp,
            "tokens": r["tokens"],
            "token_match": r["tokens"] == sess[i]["tokens"],
            "gen_tokens": gen_tok,
            "output_tokens_with_eos": gen_tok,
            "output_tokens_without_eos": gen_tok_no_eos,
            "cycles": cyc,
            "e2e_ms": e2e_s * 1e3,
            "ttft_cycles": ttft_cyc,
            "ttft_ms": ttft_cyc * MS_PER_CYC,
            "tpot_cycles": tpot_cyc,
            "tpot_ms": tpot_cyc * MS_PER_CYC,
            "step_cumulative_cycles": sc,
            "itl_cycles": itls,
            "itl_ms": [x * MS_PER_CYC for x in itls],
            "itl_avg_cycles": sum(itls) / len(itls) if itls else 0.0,
            "itl_mean_ms": (sum(itls) / len(itls)) * MS_PER_CYC if itls else 0.0,
            "itl_median_ms": statistics.median(itls) * MS_PER_CYC if itls else 0.0,
            "itl_max_ms": max(itls) * MS_PER_CYC if itls else 0.0,
            "prefill_tok_per_s": prompt_tok / (ttft_cyc / CLOCK_HZ),
            "decode_tok_per_s": 1.0 / (tpot_cyc / CLOCK_HZ),
            "output_tok_per_s": gen_tok / e2e_s,
            "tok_per_s": gen_tok / e2e_s,
            "instructions": r["instructions"],
            "ibus_bytes": r["ibus_bytes"],
            "dbus_bytes": r["dbus_bytes"],
            "op_cycles": {
                "attn_prefill": r["op_cycles"][0],
                "attn_decode": r["op_cycles"][1],
                "moe_ffn": r["op_cycles"][2],
            },
        }
        if base_rows:
            b = base_rows[i]
            s_out["speedup_vs_baseline_e2e"] = b["cycles"] / cyc
            s_out["speedup_vs_baseline_ffn"] = b["op_cycles"][2] / max(1, r["op_cycles"][2])
        per_session.append(s_out)

    all_itls_sorted = sorted(all_itls)
    p50_idx = len(all_itls_sorted) // 2
    p95_idx = min(len(all_itls_sorted) - 1, int(0.95 * len(all_itls_sorted)))
    tot_s = tot_cyc / CLOCK_HZ

    nano_p = Path(nano_path)
    out = {
        "schema_version": 2,
        "sessions_sha256": sha256_file(SESSIONS),
        "model_card_sha256": sha256_file(MODEL_CARD),
        "ptq_npz_sha256": sha256_file(PTQ_NPZ),
        "input_jsonl": rel_to_root(nano_p),
        "input_jsonl_sha256": sha256_file(nano_p),
        "deterministic_greedy": True,
        "sessions_total": 13,
        "token_mismatches": mismatches,
        "bit_identical": mismatches == 0,
        "clock_hz": int(CLOCK_HZ),
        "aggregate": {
            "total_cycles": tot_cyc,
            "total_e2e_ms": tot_s * 1e3,
            "total_gen_tokens": tot_gen,
            "total_gen_tokens_with_eos": sum(s["output_tokens_with_eos"] for s in per_session),
            "total_gen_tokens_without_eos": sum(s["output_tokens_without_eos"] for s in per_session),
            "throughput_tok_per_s": tot_gen / tot_s,
            "ttft_avg_ms": sum(s["ttft_ms"] for s in per_session) / 13.0,
            "tpot_avg_ms": sum(s["tpot_ms"] for s in per_session) / 13.0,
            "itl_p50_cycles": all_itls_sorted[p50_idx],
            "itl_p50_ms": all_itls_sorted[p50_idx] * MS_PER_CYC,
            "itl_p95_cycles": all_itls_sorted[p95_idx],
            "itl_p95_ms": all_itls_sorted[p95_idx] * MS_PER_CYC,
            "itl_max_ms": all_itls_sorted[-1] * MS_PER_CYC if all_itls_sorted else 0.0,
            "total_instructions": sum(s["instructions"] for s in per_session),
            "total_ibus_bytes": sum(s["ibus_bytes"] for s in per_session),
            "total_dbus_bytes": sum(s["dbus_bytes"] for s in per_session),
            "op_cycles_sum": {
                "attn_prefill": sum(s["op_cycles"]["attn_prefill"] for s in per_session),
                "attn_decode": sum(s["op_cycles"]["attn_decode"] for s in per_session),
                "moe_ffn": sum(s["op_cycles"]["moe_ffn"] for s in per_session),
            },
        },
        "sqrt5_wall_clock_5runs_s": {
            "runs": walls,
            "median": statistics.median(walls) if walls else None,
            "min": min(walls) if walls else None,
            "max": max(walls) if walls else None,
        },
        "sessions": per_session,
    }
    if base_rows:
        base_nano_p = Path(base_nano_path)
        out["base_input_jsonl"] = rel_to_root(base_nano_p)
        out["base_input_jsonl_sha256"] = sha256_file(base_nano_p)
        b_tot = sum(r["cycles"] for r in base_rows)
        b_ffn = sum(r["op_cycles"][2] for r in base_rows)
        c_ffn = out["aggregate"]["op_cycles_sum"]["moe_ffn"]
        out["aggregate"]["speedup_vs_baseline_e2e"] = b_tot / tot_cyc
        out["aggregate"]["speedup_vs_baseline_geomean"] = geomean([s["speedup_vs_baseline_e2e"] for s in per_session])
        out["aggregate"]["speedup_vs_baseline_moe_ffn"] = b_ffn / max(1, c_ffn)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ops", required=True)
    ap.add_argument("--nano", required=True)
    ap.add_argument("--wall", required=True)
    ap.add_argument("--base-ops", default=None)
    ap.add_argument("--base-nano", default=None)
    ap.add_argument("--out-ops", required=True)
    ap.add_argument("--out-nano", required=True)
    args = ap.parse_args()

    out_ops = Path(args.out_ops)
    out_nano = Path(args.out_nano)
    out_ops.parent.mkdir(parents=True, exist_ok=True)
    out_nano.parent.mkdir(parents=True, exist_ok=True)

    ops_res = summarize_ops(args.ops, args.base_ops)
    nano_res = summarize_nano(args.nano, args.wall, args.base_nano)

    out_ops.write_text(json.dumps(ops_res, indent=2) + "\n", encoding="utf-8")
    out_nano.write_text(json.dumps(nano_res, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_ops} (PASS={ops_res['passed']}/1000) & {out_nano} (mismatches={nano_res['token_mismatches']})")


if __name__ == "__main__":
    main()
