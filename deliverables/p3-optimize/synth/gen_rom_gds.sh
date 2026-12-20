#!/bin/bash
# Generate all 25 ROM bank GDS files from the release DEFs via KLayout
set -e
SYNTH_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOC_ROOT="${SOC_ROOT:-$(cd "$SYNTH_DIR/../../.." && pwd)}"
ORFS_FLOW="${ORFS_FLOW:-/home/soclab/src/orfs-clean-aabf2a/flow}"
PDK_ROOT="${PDK_ROOT:-/home/soclab/pdk}"
cd "$SYNTH_DIR"
SRC="$SOC_ROOT/source/student-mini-v1-cpu-gpu/physical/cpu"
LEFS="$ORFS_FLOW/platforms/sky130hd/lef/sky130_fd_sc_hd.tlef,$ORFS_FLOW/platforms/sky130hd/lef/sky130_fd_sc_hd_merged.lef"
STDGDS="${SKY130_STDCELL_GDS:-$PDK_ROOT/sky130A/libs.ref/sky130_fd_sc_hd/gds/sky130_fd_sc_hd.gds}"

for i in $(seq -w 0 24); do
  OUT=macros/rom_gds/student_mini_cpu_rom_bank_${i}.gds
  if [ -s "$OUT" ]; then echo "skip bank $i (exists)"; continue; fi
  zcat "$SRC/rom-bank-$i/6_final.def.gz" > macros/rom_gds/rom${i}.def
  DEF_PATH=macros/rom_gds/rom${i}.def \
  LEF_FILES="$LEFS" \
  OUT_GDS="$OUT" \
  TOP_CELL=student_mini_cpu_rom_bank_${i} \
  EXTRA_GDS="$STDGDS" \
  klayout -zz -r klayout_def2gds.py > macros/rom_gds/bank${i}.log 2>&1
  rm -f macros/rom_gds/rom${i}.def
  echo "bank $i: $(ls -la "$OUT" | awk '{print $5}') bytes"
done
echo "ALL_ROM_GDS_DONE: $(ls macros/rom_gds/student_mini_cpu_rom_bank_*.gds | wc -l) files"
