#!/usr/bin/env bash
# Reproduce and verify the GPU P3 pure-software optimization deliverable package
# (on unmodified 100 MHz SKY130HD vortex_physical_top signoff_v3 + inc4).
# Usage:
#   bash reproduce.sh                 # default: --verify-only
#   bash reproduce.sh --check-env     # verify required/optional tools on this host
#   bash reproduce.sh --verify-only   # verify source/, manifests, numeric unit test, and JSON/report parity
#   bash reproduce.sh --full          # run full end-to-end rebuild & re-simulation
#   bash reproduce.sh --help          # show full end-to-end rebuild instructions
set -euo pipefail

OPT_DIR="$(cd "$(dirname "$0")" && pwd)"
export SOC_ROOT="${SOC_ROOT:-$(cd "$OPT_DIR/../.." && pwd)}"
export VORTEX_TOOLDIR="${VORTEX_TOOLDIR:-/home/soclab/tools/vortex-prefix}"
export OCL_ICD_VENDORS="${OCL_ICD_VENDORS:-/home/casey/nano-run/opencl/vendors}"
PY="${PYTHON_BIN:-python3}"

MODE="${1:---verify-only}"

check_env() {
  local require_full="${1:-0}"
  local missing_full=0
  echo "==> Checking GPU P3 optimization environment (SOC_ROOT=$SOC_ROOT)"
  for cmd in "$PY" g++ sha256sum; do
    if command -v "$cmd" >/dev/null; then
      echo "  OK (required): $cmd -> $(command -v "$cmd")"
    else
      echo "  MISSING (required): $cmd" >&2
      return 1
    fi
  done
  local or_bin="${OPENROAD_BIN:-$(command -v openroad || echo /home/soclab/.local/OpenROAD/bin/openroad)}"
  if [[ -x "$or_bin" ]]; then
    echo "  OK (full rebuild): openroad -> $or_bin"
  else
    echo "  INFO (optional for --verify-only): openroad not found ($or_bin)"
    missing_full=1
  fi
  for p in "$VORTEX_TOOLDIR" "$OCL_ICD_VENDORS"; do
    if [[ -d "$p" ]]; then
      echo "  OK (full rebuild): $p"
    else
      echo "  INFO (optional for --verify-only): directory missing: $p"
      missing_full=1
    fi
  done
  for cmd in verilator make; do
    if command -v "$cmd" >/dev/null; then
      echo "  OK (full rebuild): $cmd -> $(command -v "$cmd")"
    else
      echo "  INFO (optional for --verify-only): $cmd not on PATH"
      missing_full=1
    fi
  done
  if [[ "$require_full" == "1" && "$missing_full" != "0" ]]; then
    echo "ERROR: full rebuild requires Vortex/OpenCL/OpenROAD/Verilator toolchains (see README.md / --help)." >&2
    return 2
  fi
  return 0
}

if [[ "$MODE" == "--check-env" ]]; then
  check_env 0
  exit $?
fi

if [[ "$MODE" == "--help" || "$MODE" == "-h" ]]; then
  cat <<'EOF'
GPU P3 Pure-Software Optimization Reproduction Guide
====================================================
Quick verification (no long simulation):
  bash reproduce.sh --verify-only

Full end-to-end rebuild & re-simulation:
  1. Build optimized student_mini kernel:
       make -C work/student_mini clean all
  2. Run exact host numeric unit test:
       g++ -O2 -std=c++17 -I "$SOC_ROOT/source/student-mini-v1-cpu-gpu/sources/software/include" \
         harness/test_p3_numeric_exact.cpp -o work/test_p3_numeric_exact && work/test_p3_numeric_exact
  3. Run 1,000-case traced RTL + post-route gate replay + MPM traffic:
       python3 -B harness/run_opt_1000_rtl_gate_mpm.py --workers 64
  4. Run 9-variant cumulative & leave-one-out P3 ablation (330 cases x 9 variants):
       python3 -B harness/run_opt_ablation.py --workers 64
  5. Run 13-session NanoChat RTL (prefix TTFT/TPOT/E2E) + post-route gate replay:
       python3 -B harness/run_opt_nano_13.py
       python3 -B harness/run_opt_nano_13_gate.py
  6. Run 30-workload gate SAIF power & energy (OpenROAD on unmodified signoff_v3+inc4):
       python3 -B harness/run_opt_30_power_saif.py
  7. Run 90-case GPU pin-level protocol/recovery qualification (MINI-31/32/33):
       python3 -B harness/run_opt_gpu_protocol.py --workers 48
  8. Package unified summary/candidates/toolchain:
       python3 -B harness/package_gpu_opt_evidence.py
EOF
  exit 0
fi

if [[ "$MODE" == "--full" ]]; then
  check_env 1
  WORKERS="${WORKERS:-$(nproc)}"
  echo "==> Running full GPU P3 pure-software rebuild & simulation (workers=$WORKERS)"
  make -C "$OPT_DIR/work/student_mini" clean all
  g++ -O2 -std=c++17 -I "$SOC_ROOT/source/student-mini-v1-cpu-gpu/sources/software/include" \
    "$OPT_DIR/harness/test_p3_numeric_exact.cpp" -o "$OPT_DIR/work/test_p3_numeric_exact"
  "$OPT_DIR/work/test_p3_numeric_exact"
  "$PY" -B "$OPT_DIR/harness/run_opt_1000_rtl_gate_mpm.py" --workers "$WORKERS"
  "$PY" -B "$OPT_DIR/harness/run_opt_ablation.py" --workers "$WORKERS"
  "$PY" -B "$OPT_DIR/harness/run_opt_nano_13.py"
  "$PY" -B "$OPT_DIR/harness/run_opt_nano_13_gate.py"
  "$PY" -B "$OPT_DIR/harness/run_opt_30_power_saif.py"
  "$PY" -B "$OPT_DIR/harness/run_opt_gpu_protocol.py" --workers "$WORKERS"
  "$PY" -B "$OPT_DIR/harness/package_gpu_opt_evidence.py"
  exit 0
fi

if [[ "$MODE" != "--verify-only" ]]; then
  echo "Unknown option: $MODE (expected --check-env, --verify-only, --full, or --help)" >&2
  exit 2
fi

echo "==> 1. Verify read-only source/ baseline package"
"$PY" -B "$SOC_ROOT/source/student-mini-v1-cpu-gpu/verify_release.py"

echo "==> 2. Verify unmodified GPU physical signoff manifest (auto-restoring ODB if needed)"
GPU_ODB="$SOC_ROOT/deliverables/gpu-signoff/build/post_signoff_final.odb"
GPU_ODB_GZ="$SOC_ROOT/deliverables/gpu-signoff/build/post_signoff_final.odb.gz"
if [[ ! -f "$GPU_ODB" ]]; then
  if [[ -f "$GPU_ODB_GZ" ]]; then
    if [[ $(wc -c < "$GPU_ODB_GZ") -lt 1024 ]] && head -c 30 "$GPU_ODB_GZ" | grep -q '^version https://git-lfs\.'; then
      if [[ -d "$SOC_ROOT/.git" ]] && command -v git >/dev/null; then
        echo "  Pulling Git LFS object: deliverables/gpu-signoff/build/post_signoff_final.odb.gz"
        git -C "$SOC_ROOT" lfs pull --include="deliverables/gpu-signoff/build/post_signoff_final.odb.gz"
      else
        echo "ERROR: $GPU_ODB_GZ is an un-hydrated Git LFS pointer and no .git repo is available." >&2
        exit 1
      fi
    fi
    echo "  Decompressing post_signoff_final.odb.gz -> post_signoff_final.odb"
    gzip -dk "$GPU_ODB_GZ"
  else
    echo "ERROR: Both $GPU_ODB and $GPU_ODB_GZ are missing." >&2
    exit 1
  fi
fi
(cd "$SOC_ROOT/deliverables/gpu-signoff" && sha256sum -c build/SIGNOFF_MANIFEST.sha256 | tail -n 5)

echo "==> 3. Verify GPU P3 optimization evidence manifest"
(cd "$OPT_DIR" && sha256sum -c GPU_OPT_EVIDENCE_MANIFEST.sha256)

echo "==> 4. Compile & run exact host numeric unit test"
TMP_BIN="$(mktemp)"
trap 'rm -f "$TMP_BIN"' EXIT
g++ -O2 -std=c++17 \
  -I "$SOC_ROOT/source/student-mini-v1-cpu-gpu/sources/software/include" \
  "$OPT_DIR/harness/test_p3_numeric_exact.cpp" -o "$TMP_BIN"
"$TMP_BIN"

echo "==> 5. Cross-check JSON summaries & OPTIMIZATION_REPORT.md consistency"
"$PY" -B - "$OPT_DIR" <<'PY'
import json, sys
from pathlib import Path

opt = Path(sys.argv[1])
summary = json.loads((opt / "results/summary.json").read_text())
rtl_1000 = json.loads((opt / "results/optimized/rtl/gpu.json").read_text())
gate_1000 = json.loads((opt / "results/optimized/gate/gpu.json").read_text())
nano_rtl = json.loads((opt / "results/optimized/rtl/gpu_nano.json").read_text())
nano_gate = json.loads((opt / "results/optimized/gate/gpu_nano_13.json").read_text())
power = json.loads((opt / "results/optimized/power/gpu_workload.json").read_text())
proto = json.loads((opt / "results/optimized/protocol/gpu_protocol.json").read_text())
report = (opt / "OPTIMIZATION_REPORT.md").read_text()

assert summary["hardware_re_signoff_required"] is False
assert rtl_1000["passed"] == 1000 and gate_1000["passed"] == 1000
assert gate_1000["total_mismatched_cycles"] == 0 and gate_1000["total_races"] == 0
assert nano_rtl["token_mismatches"] == 0 and nano_gate["all_pass"]
assert power["workloads_count"] == 30 and power["all_zero_mismatches"]
assert proto["passed"] == 90 and proto["total_stability_violations"] == 0
assert summary["rubric_auto_gpu"]["optimization_gpu_max_10"]["subtotal"] == 10

# Spot-check key headline figures appear in OPTIMIZATION_REPORT.md
checks = [
    f"{rtl_1000['overall_geomean_speedup']:.4f}",
    f"{rtl_1000['total_cycles_opt']:,}",
    f"{nano_rtl['aggregate']['total_cycles']:,}",
    f"{nano_gate['total_gate_checked_cycles']:,}",
    f"{power['overall_mean_total_mw']:.2f}",
]
for token in checks:
    assert token in report, f"Missing {token!r} in OPTIMIZATION_REPORT.md"
print("ALL VERIFY-ONLY CHECKS PASSED: 1000/1000 RTL+Gate, 90/90 Protocol, 13/13 Nano RTL+Gate, 30/30 SAIF, 10/10 GPU Opt")
PY
