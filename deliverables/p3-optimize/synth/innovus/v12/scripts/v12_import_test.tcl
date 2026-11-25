# Import the V12 44,967-cell netlist through the documented init_design globals
# flow (inline MMMC objects + -setup/-hold).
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

report_timing -max_paths 5
report_area
puts "IMPORT_TEST_DONE"
exit
