#!/usr/bin/env bash
# Micro-batch antenna closure loop driving DRC=0 routed GPU all the way to strictly DRC=0, ANT=0!
# Each round repairs up to MAX_NETS (with spatial separation inside dcache corridor), accepts ONLY if
# DRC == 0 AND ANT strictly decreases (or reaches 0), and halves MAX_NETS automatically if a round fails DRC.
set -euo pipefail

CUR_ODB="$1"
CUR_ANT_RPT="$2"
OUT_ODB="$3"
OUT_DRC="$4"
OUT_ANT="$5"
WORK_DIR="$6"

SOC_ROOT="${SOC_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)}"
export TMPDIR="${TMPDIR:-$SOC_ROOT/deliverables/gpu-signoff/work/tmp}"
OPENROAD="${OPENROAD_BIN:-$(command -v openroad 2>/dev/null || echo /home/soclab/.local/OpenROAD/bin/openroad)}"
ORFS="$SOC_ROOT/deliverables/gpu-signoff/orfs"
mkdir -p "$WORK_DIR" "$TMPDIR"

count_drc() {
  local f="$1"
  if [[ ! -f "$f" ]]; then echo 999999; return; fi
  grep -c "violation type:" "$f" || true
}
count_ant() {
  local f="$1"
  if [[ ! -f "$f" ]]; then echo 999999; return; fi
  grep -c "^Net: " "$f" || true
}

CUR_ANT=$(count_ant "$CUR_ANT_RPT")
echo "=== MICRO_ANT_LOOP START: cur_ant=$CUR_ANT ==="
if [[ "$CUR_ANT" -eq 0 ]]; then
  cp -f "$CUR_ODB" "$OUT_ODB"
  cp -f "$CUR_ANT_RPT" "$OUT_ANT"
  : > "$OUT_DRC"
  exit 0
fi

MAX_NETS=28
SEP_UM=25.0
ROUND=0
while [[ "$CUR_ANT" -gt 0 && "$ROUND" -lt 30 ]]; do
  ROUND=$((ROUND + 1))
  TAG="c${ROUND}"
  TSV="$WORK_DIR/${TAG}_plan.tsv"
  PLOG="$WORK_DIR/${TAG}_plan.log"
  RLOG="$WORK_DIR/${TAG}_drt.log"
  RODB="$WORK_DIR/${TAG}.odb"
  RDRC="$WORK_DIR/${TAG}.drc"
  RANT="$WORK_DIR/${TAG}.ant"

  # On small tail, gradually relax separation so every last corridor net is cleaned
  if [[ "$CUR_ANT" -le 25 ]]; then
    SEP_UM=0.0
  elif [[ "$CUR_ANT" -le 50 ]]; then
    SEP_UM=10.0
  fi
  echo "--- Micro Round $ROUND (cur_ant=$CUR_ANT, max_nets=$MAX_NETS, sep=${SEP_UM}um) ---"

  IN_ODB="$CUR_ODB" IN_ANT="$CUR_ANT_RPT" OUT_TSV="$TSV" MAX_NETS="$MAX_NETS" MIN_CORR_SEP_UM="$SEP_UM" \
    "$OPENROAD" -python -exit "$ORFS/v3_inc3_micro_plan.py" > "$PLOG" 2>&1
  grep "MICRO_PLAN" "$PLOG" || tail -n 5 "$PLOG"

  if [[ ! -s "$TSV" ]]; then
    echo "  Empty plan TSV! Stopping."
    break
  fi

  if ! IN_ODB="$CUR_ODB" PLAN_TSV="$TSV" OUT_ODB="$RODB" OUT_DRC="$RDRC" OUT_ANT="$RANT" TAG="$TAG" \
       "$OPENROAD" -exit "$ORFS/v3_inc3_micro_round.tcl" > "$RLOG" 2>&1; then
    echo "  Round $ROUND OpenROAD error (tail):"
    tail -n 15 "$RLOG" || true
    MAX_NETS=$(( MAX_NETS > 25 ? MAX_NETS / 2 : 15 ))
    continue
  fi

  DRC=$(count_drc "$RDRC")
  ANT=$(grep "^${TAG}_AFTER=" "$RLOG" | cut -d= -f2 | tail -n 1)
  ELAP=$(grep "elapsed time =" "$RLOG" | tail -n 1 || true)
  echo "  Round $ROUND result: DRC=$DRC, ANT=$ANT (prev=$CUR_ANT) | $ELAP"

  if [[ "$DRC" -eq 0 && "$ANT" -lt "$CUR_ANT" ]]; then
    PREV_ODB="$CUR_ODB"
    CUR_ODB="$RODB"
    CUR_ANT_RPT="$RANT"
    CUR_ANT="$ANT"
    cp -f "$RDRC" "$OUT_DRC"
    cp -f "$RANT" "$OUT_ANT"
    if [[ "$PREV_ODB" == "$WORK_DIR/"*.odb ]]; then rm -f "$PREV_ODB"; fi
    echo "  ACCEPTED! new cur_ant=$CUR_ANT"
    MAX_NETS=28
    SEP_UM=25.0
    if [[ "$CUR_ANT" -eq 0 ]]; then
      cp -f "$CUR_ODB" "$OUT_ODB"
      echo "=== MICRO_ANT_LOOP CONVERGED: DRC=0, ANT=0 in $ROUND rounds! ==="
      exit 0
    fi
  else
    rm -f "$RODB"
    echo "  REJECTED (DRC=$DRC, ANT=$ANT vs prev=$CUR_ANT), halving MAX_NETS and retrying."
    MAX_NETS=$(( MAX_NETS > 12 ? MAX_NETS / 2 : 8 ))
    SEP_UM=35.0
  fi
done

cp -f "$CUR_ODB" "$OUT_ODB"
echo "=== MICRO_ANT_LOOP ENDED: final_ant=$CUR_ANT ==="
[[ "$CUR_ANT" -eq 0 ]]
