#!/bin/bash
# Top-level GDS merge via KLayout: DEF + all LEFs + std cell GDS + SRAM GDS + 25 ROM GDS
set -e
cd /mnt/hotmodels/SOC/deliverables/p3-optimize/synth
OUT=chip-top-build/cpu_soc.gds
DEF=chip-top-build/cpu_soc.def

# LEF list (tech + std cells + SRAM + 25 ROM)
LEFS=/home/soclab/src/orfs-clean-aabf2a/flow/platforms/sky130hd/lef/sky130_fd_sc_hd.tlef
LEFS=$LEFS,/home/soclab/src/orfs-clean-aabf2a/flow/platforms/sky130hd/lef/sky130_fd_sc_hd_merged.lef
LEFS=$LEFS,macros/sram_sky130.lef
for i in $(seq -w 0 24); do LEFS=$LEFS,macros/rom_banks/student_mini_cpu_rom_bank_${i}.lef; done

# GDS list (std cells + SRAM + 25 ROM)
GDS=/home/soclab/pdk/sky130A/libs.ref/sky130_fd_sc_hd/gds/sky130_fd_sc_hd.gds
GDS=$GDS,openram/output_vortex_sp.gds
for i in $(seq -w 0 24); do GDS=$GDS,macros/rom_gds/student_mini_cpu_rom_bank_${i}.gds; done

echo "=== KLayout top-level GDS merge ==="
env DEF_PATH=$DEF LEF_FILES=$LEFS OUT_GDS=$OUT \
    TOP_CELL=cpu_student_mini_physical_top_asic EXTRA_GDS=$GDS \
    klayout -zz -r klayout_def2gds.py 2>&1 | tail -8
echo "=== result ==="
ls -la $OUT
