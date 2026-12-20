#!/usr/bin/env bash
# Multi-round fresh-process antenna repair + incremental detailed route loop.
# Accepts a round ONLY when DRC == 0 AND antenna count strictly improves (or hits 0).
# Usage: run_antenna_loop.sh <in_odb> <out_odb> <out_drc> <out_ant> <work_dir>
set -euo pipefail

IN_ODB="$1"
OUT_ODB="$2"
OUT_DRC="$3"
OUT_ANT="$4"
WORK_DIR="$5"

SOC_ROOT="${SOC_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)}"
OPENROAD="${OPENROAD_BIN:-$(command -v openroad 2>/dev/null || echo /home/soclab/.local/OpenROAD/bin/openroad)}"
ROUND_TCL="$SOC_ROOT/deliverables/p3-optimize/synth/pincmp/signoff_antenna_round.tcl"

mkdir -p "$WORK_DIR"

count_drc() {
  local f="$1"
  if [[ ! -f "$f" ]]; then echo 999999; return; fi
  grep -c "^  violation type:" "$f" || true
}

CUR_ODB="$IN_ODB"
# Measure initial antennas
INIT_LOG="$WORK_DIR/init_check.log"
"$OPENROAD" -exit /dev/stdin <<EOF 2>&1 | tee "$INIT_LOG"
read_db "$CUR_ODB"
set a [check_antennas -report_file "$WORK_DIR/ant_r0.rpt"]
puts "SIGNOFF_ANTENNA_INIT \$a"
EOF
CUR_ANT=$(grep "SIGNOFF_ANTENNA_INIT" "$INIT_LOG" | awk '{print $2}' | tail -1)
echo "=== Antenna loop start: initial_ant=$CUR_ANT ==="

if [[ "$CUR_ANT" -eq 0 ]]; then
  cp -f "$CUR_ODB" "$OUT_ODB"
  cp -f "$WORK_DIR/ant_r0.rpt" "$OUT_ANT"
  : > "$OUT_DRC"
  echo "=== Already ANT=0! ==="
  exit 0
fi

for round in $(seq 1 12); do
  echo "=== Round $round (current ant=$CUR_ANT) ==="
  ACCEPTED=0
  if [[ "$CUR_ANT" -gt 200 ]]; then
    MODES=("" "upsize" "split")
  else
    MODES=("" "diode" "jumper" "upsize" "split")
  fi
  for mode in "${MODES[@]}"; do
    tag="${mode:-default}"
    cand_odb="$WORK_DIR/r${round}_${tag}.odb"
    cand_drc="$WORK_DIR/r${round}_${tag}.drc"
    cand_ant="$WORK_DIR/r${round}_${tag}.ant"
    cand_log="$WORK_DIR/r${round}_${tag}.log"

    echo "--- Round $round try mode=$tag ---"
    if ! timeout 4800 env SIGNOFF_ODB="$CUR_ODB" \
             SIGNOFF_OUT="$cand_odb" \
             SIGNOFF_DRC="$cand_drc" \
             SIGNOFF_ANT="$cand_ant" \
             SIGNOFF_ANTENNA_MODE="$mode" \
             "$OPENROAD" -exit "$ROUND_TCL" > "$cand_log" 2>&1; then
      echo "  mode=$tag FAILED or TIMED OUT, see $cand_log"
      continue
    fi

    drc_cnt=$(count_drc "$cand_drc")
    ant_cnt=$(grep "SIGNOFF_ANTENNA_AFTER" "$cand_log" | awk '{print $2}' | tail -1)
    ant_cnt="${ant_cnt:-999999}"
    echo "  mode=$tag -> DRC=$drc_cnt ANT=$ant_cnt (was $CUR_ANT)"

    if [[ "$drc_cnt" -eq 0 && "$ant_cnt" -lt "$CUR_ANT" ]]; then
      CUR_ODB="$cand_odb"
      CUR_ANT="$ant_cnt"
      cp -f "$cand_drc" "$OUT_DRC"
      cp -f "$cand_ant" "$OUT_ANT"
      ACCEPTED=1
      echo "  ACCEPTED round $round ($tag): DRC=0 ANT=$CUR_ANT"
      break
    fi
  done

  if [[ "$ACCEPTED" -eq 0 ]]; then
    echo "ERROR: No mode reduced antennas with DRC=0 in round $round (remaining ANT=$CUR_ANT)"
    exit 1
  fi

  if [[ "$CUR_ANT" -eq 0 ]]; then
    cp -f "$CUR_ODB" "$OUT_ODB"
    echo "=== SUCCESS: DRC=0 AND ANT=0 after round $round! ==="
    exit 0
  fi
done

echo "ERROR: Did not reach ANT=0 within 12 rounds (remaining ANT=$CUR_ANT)"
exit 1
