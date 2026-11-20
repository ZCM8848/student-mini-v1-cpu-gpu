#!/usr/bin/env bash
# Reproduce the P3 optimization measurement end-to-end.
# Uses only workspace files + the documented work-package tools (absolute paths).
set -euo pipefail
cd "$(dirname "$0")"

VRL=/home/soclab/tools/verilator-5.040/bin/verilator
OR=/home/soclab/.local/bin/openroad
PY=python3

echo "==> 1. regenerate real P3 I/O vectors + weights (read-only on source/)"
$PY tools/extract_vectors.py
$PY tools/extract_weights.py

echo "==> 2. build & measure isolated P3 (baseline / algo / circuit) on VexRiscv RTL"
cd rtl
for v in baseline algo circuit; do
  rm -rf build/vobj-$v build/Vp3-$v build/firmware-$v.*
  make run P3_IMPL=$v 2>&1 | grep "^SUMMARY" | sed "s/^/[$v] /"
done

echo "==> 3. build & measure full sqrt5 generation (baseline / algo / circuit)"
# one sim binary serves all (same RTL; tb models dot4 for all)
test -f build/Vp3-baseline || make sim P3_IMPL=baseline
for v in baseline algo circuit; do
  rm -f build/full-$v.* build/full_*-$v.o build/start-$v.o
  make full-firmware P3_IMPL=$v 2>&1 | grep "full firmware"
  echo -n "[$v] "
  build/Vp3-baseline build/full-$v.bin 2>&1 | grep "^SUMMARY"
done
cd ..

echo "==> 4. synthesise p3_dot4 (gate-level) and verify 100 MHz timing"
cd synth
yosys -s synth_dot4.ys >/dev/null 2>&1 || yosys -s synth_dot4.ys
$OR -exit sta.tcl 2>&1 | grep -E "slack|wns|tns" | head
cd ..

echo "==> 5. complete physical design (front-end ORFS synth + back-end OpenROAD + GDS)"
YE=/home/soclab/tools/oss-cad-suite/bin/yosys
FLOW=/home/soclab/src/orfs-clean-aabf2a/flow
WH=$PWD/synth/orfs/work
rm -rf $WH; mkdir -p $WH
# front-end: ORFS synth (yosys 0.69) -> 1_synth.odb (with tie cells / special nets)
make -C $FLOW synth DESIGN_CONFIG=$PWD/synth/orfs/config.mk WORK_HOME=$WH \
    YOSYS_EXE=$YE OPENROAD_EXE=$OR -j1 2>&1 | tail -3
# back-end: floorplan -> PDN -> place -> CTS -> route -> filler -> RCX -> STA -> DEF
$OR -exit $PWD/synth/orfs/backend.tcl 2>&1 | tee $WH/backend.log | grep -E "DRT-0199|wns|tns|Design area|BACKEND_DONE" | tail -6
# GDS via klayout def2stream (from 6_final.def produced by backend.tcl)
klayout -zz -rd design_name=p3_dot4 -rd in_def=$WH/6_final.def \
    -rd in_files="$FLOW/platforms/sky130hd/gds/sky130_fd_sc_hd.gds" \
    -rd config_file= -rd seal_file= -rd out_file=$WH/6_final.gds \
    -rd tech_file=$FLOW/platforms/sky130hd/sky130hd.lyt -rd layer_map= \
    -rm $FLOW/util/def2stream.py 2>&1 | tail -3
ls -la $WH/6_final.{def,sdc,spef,v,gds} $WH/completion.json

echo "==> done. See evidence/SUMMARY.md and evidence/phys/physical-design.md"
