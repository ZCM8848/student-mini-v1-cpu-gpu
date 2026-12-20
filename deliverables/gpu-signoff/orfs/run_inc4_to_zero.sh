#!/usr/bin/env bash
# Autonomous zone-isolated DRC=0, ANT=0 closure loop on timing-closed 5_8_inc4_routed.odb!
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

count_drc() { [[ -f "$1" ]] && (grep -c "violation type:" "$1" || true) || echo 999999; }
count_ant() { [[ -f "$1" ]] && (grep -c "^Net: " "$1" || true) || echo 999999; }

CUR_ANT=$(count_ant "$CUR_ANT_RPT")
DO_INIT="${START_DO_INIT:-0}"
TAG_PFX="${TAG_PREFIX:-z}"
DEFER_FILE="$WORK_DIR/deferred_nets.txt"
touch "$DEFER_FILE"
SCALE=1.0
ROUND=0

echo "=== INC4_TO_ZERO START: cur_ant=$CUR_ANT ==="
while [[ "$CUR_ANT" -gt 0 && "$ROUND" -lt 45 ]]; do
  ROUND=$((ROUND + 1))
  TAG="${TAG_PFX}${ROUND}"
  TSV="$WORK_DIR/${TAG}_plan.tsv"
  META="$WORK_DIR/${TAG}_meta.env"
  PLOG="$WORK_DIR/${TAG}_plan.log"
  RLOG="$WORK_DIR/${TAG}_drt.log"
  RODB="$WORK_DIR/${TAG}.odb"
  RDRC="$WORK_DIR/${TAG}.drc"
  RANT="$WORK_DIR/${TAG}.ant"

  echo "--- Round $ROUND (cur_ant=$CUR_ANT, scale=$SCALE, init_fix=$DO_INIT) ---"
  IN_ODB="$CUR_ODB" IN_ANT="$CUR_ANT_RPT" OUT_TSV="$TSV" OUT_META="$META" \
    DO_INIT_FIX="$DO_INIT" BATCH_SCALE="$SCALE" DEFER_FILE="$DEFER_FILE" \
    "$OPENROAD" -python -exit "$ORFS/v3_inc4_zone_plan.py" > "$PLOG" 2>&1
  grep "ZONE_PLAN" "$PLOG" || tail -n 5 "$PLOG"

  source "$META"
  if [[ ! -s "$TSV" || "$ACTIVE_ZONE" -lt 0 ]]; then
    echo "  Empty plan TSV! Stopping."
    break
  fi

  if ! IN_ODB="$CUR_ODB" PLAN_TSV="$TSV" OUT_ODB="$RODB" OUT_DRC="$RDRC" OUT_ANT="$RANT" \
       TAG="$TAG" ZONE="$ACTIVE_ZONE" \
       "$OPENROAD" -exit "$ORFS/v3_inc4_inc_round.tcl" > "$RLOG" 2>&1; then
    echo "  Round $ROUND OpenROAD error (tail):"
    tail -n 15 "$RLOG" || true
    rm -f "$RODB"
    SCALE=$(python3 -c "print(max(0.25, round($SCALE * 0.5, 2)))")
    continue
  fi

  DRC=$(count_drc "$RDRC")
  ANT=$(grep "^${TAG}_AFTER=" "$RLOG" | cut -d= -f2 | tail -n 1)
  ELAP=$(grep "elapsed time =" "$RLOG" | tail -n 1 || true)
  echo "  Round $ROUND (zone=$ACTIVE_ZONE) result: DRC=$DRC, ANT=$ANT (prev=$CUR_ANT) | $ELAP"

  if [[ "$DRC" -eq 0 && "$ANT" -lt "$CUR_ANT" ]]; then
    PREV_ODB="$CUR_ODB"
    CUR_ODB="$RODB"
    CUR_ANT_RPT="$RANT"
    CUR_ANT="$ANT"
    DO_INIT=0
    SCALE=1.0
    cp -f "$RDRC" "$OUT_DRC"
    cp -f "$RANT" "$OUT_ANT"
    if [[ "$PREV_ODB" == "$WORK_DIR/"*.odb ]]; then rm -f "$PREV_ODB"; fi
    echo "  ACCEPTED! new cur_ant=$CUR_ANT"
    if [[ "$CUR_ANT" -eq 0 ]]; then
      cp -f "$CUR_ODB" "$OUT_ODB"
      echo "=== INC4_TO_ZERO CONVERGED: STRICT DRC=0, ANT=0 in $ROUND rounds! ==="
      exit 0
    fi
  else
    rm -f "$RODB"
    # Auto-quarantine any planned nets that directly appeared in RDRC (moves them to Zone 3!)
    NEW_DEF=0
    if [[ "$ACTIVE_ZONE" -lt 3 && -s "$RDRC" ]]; then
      NEW_DEF=$(python3 - "$TSV" "$RDRC" "$DEFER_FILE" <<'PY'
import re, sys
tsv, drc, df = sys.argv[1], sys.argv[2], sys.argv[3]
planned = {l.split("\t")[1] for l in open(tsv) if l.strip()}
drc_nets = set(re.findall(r"net:(\S+)", open(drc).read()))
existing = {l.strip() for l in open(df) if l.strip()}
# Match exact or unescaped
hits = [n for n in planned if n in drc_nets and n not in existing]
if hits:
    with open(df, "a") as f:
        for h in hits: f.write(h + "\n")
print(len(hits))
PY
)
    fi
    if [[ "$NEW_DEF" -gt 0 ]]; then
      echo "  REJECTED (DRC=$DRC, ANT=$ANT vs prev=$CUR_ANT) -> quarantined $NEW_DEF offending net(s) to Zone 3, retrying clean batch!"
    else
      echo "  REJECTED (DRC=$DRC, ANT=$ANT vs prev=$CUR_ANT), halving scale and retrying."
      SCALE=$(python3 -c "print(max(0.25, round($SCALE * 0.5, 2)))")
    fi
  fi
done

cp -f "$CUR_ODB" "$OUT_ODB"
echo "=== INC4_TO_ZERO ENDED: final_ant=$CUR_ANT ==="
[[ "$CUR_ANT" -eq 0 ]]
