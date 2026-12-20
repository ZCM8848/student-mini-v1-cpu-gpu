#!/usr/bin/env bash
# Multi-round fresh-process antenna repair + incremental DRT loop for GPU vortex_physical_top.
# Accepts a round ONLY when DRC == 0 AND antenna count strictly improves (or hits 0).
# Usage: run_antenna_loop.sh <in_odb> <out_odb> <out_drc> <out_ant> <work_dir>
set -euo pipefail

IN_ODB="$1"
OUT_ODB="$2"
OUT_DRC="$3"
OUT_ANT="$4"
WORK_DIR="$5"

SOC_ROOT="${SOC_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)}"
OPENROAD="${OPENROAD_BIN:-$(command -v openroad 2>/dev/null || echo /home/soclab/.local/OpenROAD/bin/openroad)}"
ROUND_TCL="$SOC_ROOT/deliverables/gpu-signoff/orfs/signoff_antenna_round.tcl"

export TMPDIR="${TMPDIR:-$SOC_ROOT/deliverables/gpu-signoff/work/tmp}"
mkdir -p "$WORK_DIR" "$TMPDIR"

count_drc() {
  local f="$1"
  if [[ ! -f "$f" ]]; then echo 999999; return; fi
  grep -c "violation type:" "$f" || true
}

CUR_ODB="$IN_ODB"
INIT_LOG="$WORK_DIR/init_check.log"
"$OPENROAD" -exit /dev/stdin <<EOF 2>&1 | tee "$INIT_LOG"
read_db "$CUR_ODB"
set a [check_antennas -report_file "$WORK_DIR/ant_r0.rpt"]
puts "SIGNOFF_ANTENNA_INIT \$a"
EOF
CUR_ANT=$(grep "SIGNOFF_ANTENNA_INIT" "$INIT_LOG" | awk '{print $2}' | tail -1)
echo "=== GPU Antenna loop start: initial_ant=$CUR_ANT ==="

if [[ "$CUR_ANT" -eq 0 ]]; then
  cp -f "$CUR_ODB" "$OUT_ODB"
  cp -f "$WORK_DIR/ant_r0.rpt" "$OUT_ANT"
  : > "$OUT_DRC"
  echo "=== Already ANT=0! ==="
  exit 0
fi

MODES=("" "" "" "diode" "jumper" "diode" "upsize" "split" "" "diode" "split" "upsize" "")
ROUND=0
for MODE in "${MODES[@]}"; do
  ROUND=$((ROUND + 1))
  TAG="r${ROUND}_${MODE:-both}"
  TRY_ODB="$WORK_DIR/${TAG}.odb"
  TRY_DRC="$WORK_DIR/${TAG}.drc"
  TRY_ANT="$WORK_DIR/${TAG}.ant"
  TRY_LOG="$WORK_DIR/${TAG}.log"
  echo "--- Round $ROUND (mode=${MODE:-both}, cur_ant=$CUR_ANT) ---"
  if ! SIGNOFF_ODB="$CUR_ODB" SIGNOFF_OUT="$TRY_ODB" SIGNOFF_DRC="$TRY_DRC" \
       SIGNOFF_ANT="$TRY_ANT" SIGNOFF_ANTENNA_MODE="$MODE" \
       "$OPENROAD" -exit "$ROUND_TCL" > "$TRY_LOG" 2>&1; then
    echo "  Round $ROUND FAILED (OpenROAD error), keeping previous ODB."
    tail -10 "$TRY_LOG" || true
    continue
  fi
  DRC=$(count_drc "$TRY_DRC")
  ANT=$(grep "SIGNOFF_ANTENNA_AFTER" "$TRY_LOG" | awk '{print $2}' | tail -1)
  echo "  Round $ROUND result: DRC=$DRC, ANT=$ANT (prev=$CUR_ANT)"
  if [[ "$DRC" -eq 0 && "$ANT" -lt "$CUR_ANT" ]]; then
    CUR_ODB="$TRY_ODB"
    CUR_ANT="$ANT"
    cp -f "$TRY_DRC" "$OUT_DRC"
    cp -f "$TRY_ANT" "$OUT_ANT"
    echo "  ACCEPTED! new cur_ant=$CUR_ANT"
    if [[ "$CUR_ANT" -eq 0 ]]; then
      cp -f "$CUR_ODB" "$OUT_ODB"
      echo "=== CONVERGED: DRC=0, ANT=0 in $ROUND rounds! ==="
      exit 0
    fi
  else
    echo "  REJECTED (DRC=$DRC, ANT=$ANT vs prev=$CUR_ANT), rolling back."
  fi
done

cp -f "$CUR_ODB" "$OUT_ODB"
echo "=== Loop ended after $ROUND rounds: final_ant=$CUR_ANT ==="
[[ "$CUR_ANT" -eq 0 ]]
