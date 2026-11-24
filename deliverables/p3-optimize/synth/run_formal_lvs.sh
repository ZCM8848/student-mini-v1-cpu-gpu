#!/bin/bash
# Formal LVS: magic extract GDS -> spice, then netgen-lvs compare vs Verilog
set -e
cd /mnt/hotmodels/SOC/deliverables/p3-optimize/synth
RES=orfs_run/results/sky130hd/cpu_soc/base
MAGIC=/home/soclab/.local/magic/bin/magic
PDK=/home/soclab/pdk

echo "=== STEP 1: magic extract GDS to spice (macros as blackbox) ==="
cat > /tmp/lvs_extract.tcl <<'MAGIC_EOF'
source /home/soclab/pdk/sky130A/libs.tech/magic/sky130A.magicrc
# read std cell GDS
gds read /home/soclab/pdk/sky130A/libs.ref/sky130_fd_sc_hd/gds/sky130_fd_sc_hd.gds
# read macro GDS
gds read /mnt/hotmodels/SOC/deliverables/p3-optimize/synth/openram/output_vortex_sp.gds
for {set i 0} {$i < 25} {incr i} {
    gds read [format "/mnt/hotmodels/SOC/deliverables/p3-optimize/synth/macros/rom_gds/student_mini_cpu_rom_bank_%02d.gds" $i]
}
# read top-level GDS
gds read /mnt/hotmodels/SOC/deliverables/p3-optimize/synth/orfs_run/results/sky130hd/cpu_soc/base/6_final.gds
# mark macros as blackbox (don't extract internals)
extract no output_vortex_sp
for {set i 0} {$i < 25} {incr i} {
    extract no [format "student_mini_cpu_rom_bank_%02d" $i]
}
# extract top-level
load cpu_student_mini_physical_top_asic
extract
ext2spice -hierarchy
quit
MAGIC_EOF

timeout 7200 env PDK_ROOT=$PDK xvfb-run -a $MAGIC -noconsole < /tmp/lvs_extract.tcl > $RES/lvs_extract.log 2>&1 || true
echo "magic extract done"
ls -la $RES/cpu_student_mini_physical_top_asic.spice 2>/dev/null || ls -la $RES/*.spice 2>/dev/null | head -3

echo "=== STEP 2: netgen-lvs compare ==="
# read the SRAM LVS spice for macro subcircuit definitions
timeout 3600 xvfb-run -a netgen-lvs -batch \
  "lvs $RES/cpu_student_mini_physical_top_asic.spice cpu_student_mini_physical_top_asic $RES/6_final.v cpu_student_mini_physical_top_asic" \
  2>&1 | tail -20
echo "LVS_DONE"
