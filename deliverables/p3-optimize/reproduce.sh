#!/usr/bin/env bash
# Reproduce and verify the CPU P3 optimization & signoff_v5_1r1w deliverable package.
# Works on a clean clone without scratch/ intermediates.
# Usage:
#   bash reproduce.sh                 # default: --verify-only
#   bash reproduce.sh --verify-only   # verify all SHA-256 manifests + regenerate summaries from tracked JSONL
#   bash reproduce.sh --protocol      # also rebuild & run 90+90 MINI-31/32/33 RTL+Gate protocol tests
set -euo pipefail

P3_DIR="$(cd "$(dirname "$0")" && pwd)"
export SOC_ROOT="${SOC_ROOT:-$(cd "$P3_DIR/../.." && pwd)}"
PY="${PYTHON_BIN:-python3}"
H="$P3_DIR/cpu_evidence/harness"
R="$P3_DIR/cpu_evidence/results"

MODE="${1:---verify-only}"

echo "==> 1. Verify read-only source/ baseline package"
"$PY" -B "$SOC_ROOT/source/student-mini-v1-cpu-gpu/verify_release.py"

echo "==> 2. Verify signoff_v5_1r1w physical & CPU evidence SHA-256 manifests"
(cd "$P3_DIR/synth/pincmp/build_v5_1r1w" && sha256sum -c SIGNOFF_MANIFEST.sha256)
(cd "$P3_DIR/cpu_evidence" && sha256sum -c CPU_EVIDENCE_MANIFEST.sha256)
"$PY" -B "$P3_DIR/verify_release.py"

if [[ "$MODE" == "--protocol" ]]; then
  echo "==> 3. Run full MINI-31/32/33 protocol qualification (90 RTL + 90 Gate)"
  "$PY" -B "$H/run_cpu_protocol_v5.py" --mode both
elif [[ "$MODE" != "--verify-only" ]]; then
  echo "Unknown option: $MODE (expected --verify-only or --protocol)" >&2
  exit 2
fi

echo "==> 4. Regenerate 4-quadrant CPU summaries from tracked raw JSONL evidence"
"$PY" -B "$H/analyze_soc_grid.py" \
  --ops "$R/baseline/rtl/base_rtl_ops_all.jsonl" \
  --nano "$R/baseline/rtl/base_rtl_nano_all.jsonl" \
  --wall "$R/baseline/rtl/base_rtl_sqrt5_walls.log" \
  --out-ops "$R/baseline/rtl/cpu.json" \
  --out-nano "$R/baseline/rtl/cpu_nano.json"

"$PY" -B "$H/analyze_soc_grid.py" \
  --ops "$R/candidate/rtl/cand_rtl_ops_all.jsonl" \
  --nano "$R/candidate/rtl/cand_rtl_nano_all.jsonl" \
  --wall "$R/candidate/rtl/cand_rtl_sqrt5_walls.log" \
  --base-ops "$R/baseline/rtl/base_rtl_ops_all.jsonl" \
  --base-nano "$R/baseline/rtl/base_rtl_nano_all.jsonl" \
  --out-ops "$R/candidate/rtl/cpu.json" \
  --out-nano "$R/candidate/rtl/cpu_nano.json"

"$PY" -B "$H/analyze_soc_grid.py" \
  --ops "$R/baseline/gate/base_gate_ops_all.jsonl" \
  --nano "$R/baseline/gate/base_gate_nano_all.jsonl" \
  --wall "$R/baseline/gate/base_gate_sqrt5_walls.log" \
  --out-ops "$R/baseline/gate/cpu.json" \
  --out-nano "$R/baseline/gate/cpu_nano.json"

"$PY" -B "$H/analyze_soc_grid.py" \
  --ops "$R/candidate/gate/cand_gate_ops_all.jsonl" \
  --nano "$R/candidate/gate/cand_gate_nano_all.jsonl" \
  --wall "$R/candidate/gate/cand_gate_sqrt5_walls.log" \
  --base-ops "$R/baseline/gate/base_gate_ops_all.jsonl" \
  --base-nano "$R/baseline/gate/base_gate_nano_all.jsonl" \
  --out-ops "$R/candidate/gate/cpu.json" \
  --out-nano "$R/candidate/gate/cpu_nano.json"
cp -f "$R/candidate/gate/cpu.json" "$R/candidate/gate/cpu_ops.json"

echo "==> 5. Reparse vectorless & 30-SAIF power logs (clean-clone safe)"
"$PY" -B "$H/parse_v5_power.py"

echo "==> 6. Rebuild consolidated rubric/toolchain/candidates/summary JSONs"
"$PY" -B "$H/build_cpu_summary.py"

echo "==> Done. See cpu_evidence/CPU_FINAL_REPORT.md and cpu_evidence/results/summary.json"
