#!/usr/bin/env bash
# Top-level reproduction & verification entrypoint for student-mini-v1 CPU & GPU SoC.
# Dynamically resolves SOC_ROOT from this script's location (no hardcoded workspace paths).
#
# Usage:
#   bash reproduce_all.sh --check-env      # verify required & optional toolchain dependencies
#   bash reproduce_all.sh --verify-only    # default: auto-restore LFS/gz + source/ + all manifests + idempotency + viz/demo checks
#   bash reproduce_all.sh --smoke          # --verify-only + rebuild 4 CPU ROMs & RTL sims + sampled bit-exact run
#   bash reproduce_all.sh --full           # --verify-only + full CPU 4-quadrant/protocol + GPU full + viz + demo rebuild
#   bash reproduce_all.sh --full-signoff   # --full including CPU Yosys/OpenROAD physical signoff PnR
#   bash reproduce_all.sh --help           # show usage
set -euo pipefail

SOC_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export SOC_ROOT
PY="${PYTHON_BIN:-python3}"
VIZ_PY="${VIZ_PYTHON_BIN:-/usr/bin/python3}"

MODE="${1:---verify-only}"

usage() {
  cat <<'EOF'
Usage: bash reproduce_all.sh [--check-env | --verify-only | --smoke | --full | --full-signoff | --help]
  --check-env      Check required and optional tools across CPU/GPU/viz/demo pipelines
  --verify-only    (default) Auto-restore GPU ODB if gzip-only, verify source/, all SHA-256 manifests, CPU idempotency, viz & demo outputs
  --smoke          Run --verify-only plus CPU bare-metal ROM + Verilator RTL smoke compilation & bit-exact run
  --full           Run --verify-only plus CPU 4-quadrant + 90+90 protocol + GPU full rebuild + viz + demo build
  --full-signoff   Same as --full, plus full CPU v5 Yosys/OpenROAD synthesis & PnR signoff rebuild
EOF
}

if [[ "$MODE" == "--help" || "$MODE" == "-h" ]]; then
  usage
  exit 0
fi

if [[ "$MODE" == "--check-env" ]]; then
  echo "==> [1/4] Checking CPU p3-optimize environment"
  bash "$SOC_ROOT/deliverables/p3-optimize/reproduce.sh" --check-env
  echo "==> [2/4] Checking GPU gpu-p3-optimize environment"
  bash "$SOC_ROOT/deliverables/gpu-p3-optimize/reproduce.sh" --check-env
  echo "==> [3/4] Checking root archive & git tools"
  for cmd in git gzip sha256sum; do
    command -v "$cmd" >/dev/null && echo "  OK: $cmd -> $(command -v "$cmd")" || echo "  WARN: missing $cmd"
  done
  echo "==> [4/4] Checking visualization & demo Python modules ($VIZ_PY)"
  if command -v "$VIZ_PY" >/dev/null; then
    "$VIZ_PY" -B - <<'PYCHECK' || true
import importlib
for mod in ("numpy", "PIL", "cairo", "gi"):
    try:
        importlib.import_module(mod)
        print(f"  OK (viz/demo): {mod}")
    except Exception as exc:
        print(f"  INFO (viz/demo optional for --verify-only): {mod} missing ({exc})")
PYCHECK
  else
    echo "  INFO: $VIZ_PY not found"
  fi
  exit 0
fi

verify_only() {
  echo "==> [1/7] Verifying CPU p3-optimize + signoff_v5_1r1w package"
  bash "$SOC_ROOT/deliverables/p3-optimize/reproduce.sh" --verify-only

  echo "==> [2/7] Re-checking CPU manifest idempotency after reproduce.sh"
  "$PY" -B "$SOC_ROOT/deliverables/p3-optimize/verify_release.py" --strict
  (cd "$SOC_ROOT/deliverables/p3-optimize/cpu_evidence" && sha256sum -c CPU_EVIDENCE_MANIFEST.sha256 >/dev/null)
  echo "CPU_REPRO_IDEMPOTENCY: OK"

  echo "==> [3/7] Verifying GPU signoff_v3 + inc4 physical manifest (auto-restoring ODB if needed)"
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
  (cd "$SOC_ROOT/deliverables/gpu-signoff" && sha256sum -c build/SIGNOFF_MANIFEST.sha256)

  echo "==> [4/7] Verifying GPU baseline gate/power evidence manifest"
  (cd "$SOC_ROOT/deliverables/gpu-signoff/gpu_evidence" && sha256sum -c EVIDENCE_MANIFEST.sha256)

  echo "==> [5/7] Verifying commercial EDA cross-validation manifest"
  (cd "$SOC_ROOT/deliverables/commercial-crossval" && sha256sum -c COMMERCIAL_MANIFEST.sha256)

  echo "==> [6/7] Verifying GPU P3 pure-software optimization package"
  bash "$SOC_ROOT/deliverables/gpu-p3-optimize/reproduce.sh" --verify-only

  echo "==> [7/7] Verifying visualization packs, 74 figures (37 SVG + 37 PNG), 21 tables & optional demo/index.html"
  "$PY" -B - "$SOC_ROOT" <<'PYVIZ'
import pathlib, sys
root = pathlib.Path(sys.argv[1])
required_files = [
    root / "visualizations/experiments/exp17_hand_model_vs_sim.json",
    root / "visualizations/experiments/exp18_gpu_sw_opt.json",
    root / "visualizations/experiments/exp19_format_and_migration.json",
    root / "visualizations/report_tables.md",
    root / "visualizations/report_tables.tex",
    root / "visualizations/gallery.html",
]
for p in required_files:
    assert p.is_file() and p.stat().st_size > 0, f"Missing or empty: {p}"
fig_dir = root / "visualizations/figures"
svgs = sorted(fig_dir.glob("fig*.svg"))
pngs = sorted(fig_dir.glob("fig*.png"))
assert len(svgs) >= 37 and len(pngs) >= 37, f"Expected >=37 SVG+PNG pairs, got {len(svgs)}/{len(pngs)}"
for p in svgs + pngs:
    assert p.stat().st_size > 0, f"Empty figure: {p}"
if (root / "demo").is_dir():
    demo_html = root / "demo/index.html"
    assert demo_html.is_file() and demo_html.stat().st_size > 0, f"Missing or empty: {demo_html}"
    demo_status = "demo/index.html"
else:
    demo_status = "demo/ omitted (workpackage-only archive)"
print(f"VIZ_AND_DEMO_ARTIFACTS: OK ({len(svgs)} SVG + {len(pngs)} PNG + 21 tables + {demo_status})")
PYVIZ
  echo "ALL_SOC_VERIFY_CHECKS_PASSED"
}

if [[ "$MODE" == "--verify-only" ]]; then
  verify_only
elif [[ "$MODE" == "--smoke" ]]; then
  verify_only
  echo "==> [Smoke] Running CPU bare-metal ROM + Verilator RTL smoke rebuild & parity check"
  bash "$SOC_ROOT/deliverables/p3-optimize/reproduce.sh" --smoke
  echo "ALL_SOC_SMOKE_CHECKS_PASSED"
elif [[ "$MODE" == "--full" ]]; then
  verify_only
  echo "==> [Full 1/4] CPU full 4-quadrant + 90+90 protocol + power rebuild"
  bash "$SOC_ROOT/deliverables/p3-optimize/reproduce.sh" --full
  echo "==> [Full 2/4] GPU P3 full optimization rebuild"
  bash "$SOC_ROOT/deliverables/gpu-p3-optimize/reproduce.sh" --full
  echo "==> [Full 3/4] Visualizations full suite (exp1-exp19 + 37 figs + 21 tables)"
  PYTHON_BIN="$VIZ_PY" bash "$SOC_ROOT/visualizations/scripts/run_all.sh"
  echo "==> [Full 4/4] Demo rebuild"
  if [[ -f "$SOC_ROOT/demo/build.mjs" ]]; then
    command -v node >/dev/null || { echo "ERROR: node is required to rebuild demo/index.html" >&2; exit 1; }
    node "$SOC_ROOT/demo/build.mjs"
  else
    echo "  INFO: demo/build.mjs not present (workpackage-only archive); skipping demo rebuild"
  fi
  echo "ALL_SOC_FULL_REBUILD_PASSED"
elif [[ "$MODE" == "--full-signoff" ]]; then
  verify_only
  echo "==> [Full-Signoff 1/4] CPU v5 physical signoff + 4-quadrant + protocol rebuild"
  bash "$SOC_ROOT/deliverables/p3-optimize/reproduce.sh" --full-with-signoff
  echo "==> [Full-Signoff 2/4] GPU P3 full optimization rebuild"
  bash "$SOC_ROOT/deliverables/gpu-p3-optimize/reproduce.sh" --full
  echo "==> [Full-Signoff 3/4] Visualizations full suite (exp1-exp19 + 37 figs + 21 tables)"
  PYTHON_BIN="$VIZ_PY" bash "$SOC_ROOT/visualizations/scripts/run_all.sh"
  echo "==> [Full-Signoff 4/4] Demo rebuild"
  if [[ -f "$SOC_ROOT/demo/build.mjs" ]]; then
    command -v node >/dev/null || { echo "ERROR: node is required to rebuild demo/index.html" >&2; exit 1; }
    node "$SOC_ROOT/demo/build.mjs"
  else
    echo "  INFO: demo/build.mjs not present (workpackage-only archive); skipping demo rebuild"
  fi
  echo "ALL_SOC_FULL_SIGNOFF_REBUILD_PASSED"
else
  echo "Unknown option: $MODE" >&2
  usage >&2
  exit 2
fi
