# Stage 1: import + floorplan + macro placement + PDN for the V12 rebuild.
if {[info exists ::env(PROJ)]} {
    set PROJ $::env(PROJ)
} else {
    set PROJ "/home/stu3/Desktop/student-mini-v1-cpu-gpu"
}
set V12 "$PROJ/build/v12-rebuild"
set PDK  "$PROJ/pdk/sky130A/libs.ref/sky130_fd_sc_hd"
set MAC  "$PROJ/deliverables/p3-optimize/synth"
source "$PROJ/deliverables/p3-optimize/synth/innovus/v12/scripts/v12_mmmc.tcl"

set lefs [list \
    "$V12/tech/sky130_fd_sc_hd__nom_innovus.tlef" \
    "$PDK/lef/sky130_fd_sc_hd.lef" \
    "$V12/tech/output_vortex_sp_innovus.lef" ]
foreach f [glob -nocomplain "$MAC/macros/rom_banks/*.lef"] {
    lappend lefs $f
}

set init_verilog "$V12/input/soc_mapped.v"
set init_design_settop 1
set init_top_cell cpu_student_mini_physical_top_asic
set init_design_netlisttype Verilog
set init_lef_file $lefs
set init_power_nets VDD
set init_gnd_net VSS
init_design -setup {av_tt} -hold {av_tt}
puts "INIT_DONE"
source "$PROJ/deliverables/p3-optimize/synth/innovus/v12/scripts/v12_multicycle.tcl"

# Power nets (the netlist has no power ports; create the PG nets explicitly).
addNet VDD -power
addNet GND -ground
puts "PG_NETS_DONE"

# V12 die/core
floorPlan -d 5200 4600 20 20 20 20 -site unithd
puts "FLOORPLAN_DONE"

# Macro placement (V12 coordinates).  Names come from the flat netlist and
# are escaped Verilog identifiers; get_cells resolves them.
proc place_macro {name x y orient} {
    set c [get_cells -quiet $name]
    if {[llength $c] == 0} {
        set c [get_cells -quiet "\\$name"]
    }
    if {[llength $c] == 0} {
        puts "WARN: macro not found: $name"
        return
    }
    placeInstance $c $x $y $orient
}

foreach {name x y orient} {
    sram_0_0.storage                     100  469.76 R0
    sram_0_1.storage                     940  469.76 R0
    data_mem_quad0.storage              1780  469.76 R0
    data_mem_quad1.storage              2620  469.76 R0
    data_mem_quad2.storage              3460  469.76 R0
    data_mem_quad3.storage              4300  469.76 R0
    VexRiscv.IBusCachedPlugin_cache.banks_0.storage          100 3519.56 MX
    VexRiscv.dataCache_1.ways_0_data_merged.storage          940 3519.56 MX
    VexRiscv.IBusCachedPlugin_cache.ways_0_tags.storage     1780 3519.56 MX
    VexRiscv.dataCache_1.ways_0_tags.storage                2620 3519.56 MX
    VexRiscv.RegFilePlugin_regFile_0.storage                3460 3519.56 MX
    VexRiscv.RegFilePlugin_regFile_1.storage                4300 3519.56 MX
} {
    place_macro $name $x $y $orient
}

set rom_x {400 790 1180 1570 1960}
set rom_y {1481 1871 2261 2651 3041}
for {set i 0} {$i < 25} {incr i} {
    set name [format "bank_%02d" $i]
    set x [lindex $rom_x [expr {$i % 5}]]
    set y [lindex $rom_y [expr {$i / 5}]]
    place_macro $name $x $y R0
}
puts "MACROS_DONE"

# Power/ground: std cells (VPWR/VGND/VPB/VNB), ROM (VDD/VSS),
# OpenRAM SRAM (vccd1/vssd1).  All are tied to the chip VDD/VSS grid.
globalNetConnect VDD -type pgpin -pin VPWR -inst *
globalNetConnect VDD -type pgpin -pin VDD -inst *
globalNetConnect VDD -type pgpin -pin vccd1 -inst *
globalNetConnect GND -type pgpin -pin VGND -inst *
globalNetConnect GND -type pgpin -pin VSS -inst *
globalNetConnect GND -type pgpin -pin vssd1 -inst *
globalNetConnect VDD -type pgpin -pin VPB -inst *
globalNetConnect GND -type pgpin -pin VNB -inst *

addRing -nets {VDD GND} -type core_rings \
    -layer {top met5 bottom met5 left met4 right met4} \
    -width 2 -spacing 2 -offset 5
addStripe -nets {VDD GND} -layer met4 -direction vertical \
    -width 1.0 -spacing 1.0 -set_to_set_distance 30 -start_from left -start_offset 10
addStripe -nets {VDD GND} -layer met5 -direction horizontal \
    -width 2.0 -spacing 2.0 -set_to_set_distance 60 -start_from bottom -start_offset 10
sroute -connect {corePin} -layerChangeRange {met1 met5} \
    -nets {VDD GND} -allowLayerChange 1
puts "PDN_DONE"

saveDesign "$V12/work/floorplan.enc"
puts "FLOORPLAN_STAGE_DONE"
exit
