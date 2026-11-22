#!/bin/bash
# LVS: magic extract top GDS -> spice, then netgen vs final Verilog netlist.
# Macros treated as blackboxes on both sides (pin-level connectivity match).
set -e
cd /mnt/hotmodels/SOC/deliverables/p3-optimize/synth
OUT=chip-top-build
MAGIC=/home/soclab/.local/magic/bin/magic
PDK=/home/soclab/pdk

echo "=== STEP 1: magic extract top-level GDS to spice (macros as blackbox) ==="
# magic script: read GDS libs, mark macros as blackbox, extract top, write spice
cat > $OUT/lvs_extract.tcl <<'MAGIC_EOF'
source /home/soclab/pdk/sky130A/libs.tech/magic/sky130A.magicrc
# read std cell GDS
gds read /home/soclab/pdk/sky130A/libs.ref/sky130_fd_sc_hd/gds/sky130_fd_sc_hd.gds
# read SRAM macro GDS
gds read /mnt/hotmodels/SOC/deliverables/p3-optimize/synth/openram/output_vortex_sp.gds
# read 25 ROM bank GDS
for {set i 0} {$i < 25} {incr i} {
    set fn [format "/mnt/hotmodels/SOC/deliverables/p3-optimize/synth/macros/rom_gds/student_mini_cpu_rom_bank_%02d.gds" $i]
    gds read $fn
}
# read top-level GDS (DEF-based merge output)
gds read /mnt/hotmodels/SOC/deliverables/p3-optimize/synth/chip-top-build/cpu_soc.gds
# mark macros as blackbox (don't extract their internals)
extract no output_vortex_sp
for {set i 0} {$i < 25} {incr i} {
    set nm [format "student_mini_cpu_rom_bank_%02d" $i]
    extract no $nm
}
# load top cell and extract
load cpu_student_mini_physical_top_asic
extract
ext2spice -hierarchy
quit
MAGIC_EOF

timeout 7200 env PDK_ROOT=$PDK xvfb-run -a $MAGIC -noconsole < $OUT/lvs_extract.tcl > $OUT/lvs_extract.log 2>&1 || true
echo "extract exit: $?"
ls -la $OUT/cpu_student_mini_physical_top_asic.spice 2>/dev/null || ls -la $OUT/*.spice 2>/dev/null | head -3

echo "=== STEP 2: netgen LVS (spice vs verilog, macros as blackbox) ==="
cat > $OUT/lvs_setup.tcl <<'NETGEN_EOF'
# netgen setup: treat undeclared subcircuits/modules as blackboxes
set blackbox_model 1
lvs lvs
NETGEN_EOF

# read SRAM LVS spice for the macro subcircuit definition
timeout 1800 netgen -batch source $OUT/lvs_setup.tcl \
    "lvs /mnt/hotmodels/SOC/deliverables/p3-optimize/synth/openram/output_vortex_sp.lvs.sp output_vortex_sp" \
    "$OUT/cpu_soc_final.v cpu_student_mini_physical_top_asic" \
    $OUT/lvs_result.out 2>&1 | tail -20 || true

echo "=== LVS RESULT ==="
tail -15 $OUT/lvs_result.out 2>/dev/null
grep -iE "match|mismatch|correct|fail|pass" $OUT/lvs_result.out 2>/dev/null | tail -5
