#!/bin/bash
set -e
P=/home/stu3/Desktop/student-mini-v1-cpu-gpu/build/v12-rebuild
cd "$P/output"
gzip -9 -c 6_final.def  > 6_final.def.gz
gzip -9 -c 6_final.v    > 6_final.v.gz
gzip -9 -c 6_final.spef > 6_final.spef.gz
cd "$P/reports"
gzip -9 -c signoff_drc.rpt > signoff_drc.rpt.gz
{
  grep -A10 "Begin Summary" signoff_drc.rpt | tail -12
  echo
  echo COUNTS
  for pat in "^SHORT:" "^SPACING:" "^NSMETAL:" "^ANTENNA: Special" "^ANTENNA: Regular" "^ANTENNA: Pin" "^OVERLAP:"; do
    printf "%6d  %s\n" "$(grep -c "$pat" signoff_drc.rpt)" "$pat"
  done
} > signoff_drc.summary.txt
grep -A32 "Final Non-SI Timing Summary" "$P/logs/opt_final.log" | tail -34 > opt_final.summary.txt
grep -A10 "Begin Summary" floorplan2/floorplan2_viafix4_drc.rpt | tail -12 > floorplan2_pg_summary.txt
ls -l "$P/output"/*.gz signoff_drc.rpt.gz
echo GZIP_DONE
