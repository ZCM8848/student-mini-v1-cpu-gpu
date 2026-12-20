#!/usr/bin/env bash
# Reproduce and verify the CPU P3 optimization & signoff_v5_1r1w deliverable package.
# Works on a clean clone without scratch/ intermediates.
# Usage:
#   bash reproduce.sh                     # default: --verify-only
#   bash reproduce.sh --check-env         # verify required/optional tools on this host
#   bash reproduce.sh --verify-only       # verify all SHA-256 manifests + structural LVS + regenerate summaries from tracked JSONL
#   bash reproduce.sh --smoke             # --verify-only + rebuild 4 ROMs & RTL sims and run sampled bit-exact verification
#   bash reproduce.sh --protocol          # also rebuild & run 90+90 MINI-31/32/33 RTL+Gate protocol tests
#   bash reproduce.sh --full              # --verify-only + full 4-quadrant CPU RTL/Gate rebuild + 90+90 protocol + power
#   bash reproduce.sh --full-with-signoff # --full + full Yosys/OpenROAD CPU v5 physical signoff rebuild
#   bash reproduce.sh --help              # show usage
set -euo pipefail

P3_DIR="$(cd "$(dirname "$0")" && pwd)"
export SOC_ROOT="${SOC_ROOT:-$(cd "$P3_DIR/../.." && pwd)}"
PY="${PYTHON_BIN:-python3}"
H="$P3_DIR/cpu_evidence/harness"
R="$P3_DIR/cpu_evidence/results"

MODE="${1:---verify-only}"

if [[ "$MODE" == "--help" || "$MODE" == "-h" ]]; then
  sed -n '2,12p' "$0"
  exit 0
fi

if [[ "$MODE" == "--check-env" ]]; then
  echo "==> Checking CPU p3-optimize environment (SOC_ROOT=$SOC_ROOT)"
  for cmd in "$PY" sha256sum; do
    command -v "$cmd" >/dev/null && echo "  OK: $cmd -> $(command -v "$cmd")" || { echo "  MISSING required: $cmd"; exit 1; }
  done
  for opt in verilator riscv64-unknown-elf-gcc yosys sta; do
    if command -v "$opt" >/dev/null; then
      echo "  OK (full rebuild): $opt -> $(command -v "$opt")"
    else
      echo "  INFO (optional for --verify-only): $opt not on PATH"
    fi
  done
  OR_BIN="${OPENROAD_BIN:-$(command -v openroad 2>/dev/null || echo /home/soclab/.local/OpenROAD/bin/openroad)}"
  if [[ -x "$OR_BIN" ]]; then
    echo "  OK (full rebuild): openroad -> $OR_BIN"
  else
    echo "  INFO (optional for --verify-only): openroad not found ($OR_BIN)"
  fi
  exit 0
fi

echo "==> 1. Verify read-only source/ baseline package"
"$PY" -B "$SOC_ROOT/source/student-mini-v1-cpu-gpu/verify_release.py"

echo "==> 2. Verify signoff_v5_1r1w physical & CPU evidence SHA-256 manifests"
(cd "$P3_DIR/synth/pincmp/build_v5_1r1w" && sha256sum -c SIGNOFF_MANIFEST.sha256)
(cd "$P3_DIR/cpu_evidence" && sha256sum -c CPU_EVIDENCE_MANIFEST.sha256)
"$PY" -B "$P3_DIR/verify_release.py" --strict

echo "==> 2b. Verify CPU v5 structural LVS (DEF <-> post-route Verilog instance/master parity)"
"$PY" -B "$H/verify_structural_lvs_cpu.py" | diff -u "$R/candidate/physical/structural_lvs_audit.log" -
echo "STRUCTURAL_LVS_AUDIT_MATCH: OK"

if [[ "$MODE" == "--protocol" ]]; then
  echo "==> 3. Run full MINI-31/32/33 protocol qualification (90 RTL + 90 Gate)"
  "$PY" -B "$H/run_cpu_protocol_v5.py" --mode both
elif [[ "$MODE" == "--smoke" ]]; then
  echo "==> 3. Run full CPU rebuild smoke test (4 ROMs + RTL sims + sampled bit-exact)"
  "$PY" -B "$H/run_cpu_full_rebuild.py" --stage smoke
elif [[ "$MODE" == "--full" ]]; then
  echo "==> 3. Run full 4-quadrant CPU rebuild + 90+90 protocol + OpenROAD vectorless power check"
  "$PY" -B "$H/run_cpu_full_rebuild.py" --stage 4quad
  "$PY" -B "$H/run_cpu_protocol_v5.py" --mode both
  OR_BIN="${OPENROAD_BIN:-$(command -v openroad 2>/dev/null || echo /home/soclab/.local/OpenROAD/bin/openroad)}"
  "$OR_BIN" -exit "$H/run_pincmp_v5_vectorless.tcl" >/dev/null
elif [[ "$MODE" == "--full-with-signoff" ]]; then
  echo "==> 3. Run full CPU physical signoff + 4-quadrant rebuild + 90+90 protocol"
  "$PY" -B "$H/run_cpu_full_rebuild.py" --stage all
elif [[ "$MODE" != "--verify-only" ]]; then
  echo "Unknown option: $MODE (expected --check-env, --verify-only, --smoke, --protocol, --full, or --full-with-signoff)" >&2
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
if [[ "$MODE" == "--full" || "$MODE" == "--full-with-signoff" ]]; then
  "$PY" -B "$H/build_cpu_summary.py"
else
  "$PY" -B "$H/build_cpu_summary.py" --preserve-toolchain
fi

echo "==> Done. See cpu_evidence/CPU_FINAL_REPORT.md and cpu_evidence/results/summary.json"
