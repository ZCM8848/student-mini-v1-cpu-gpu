# MMMC setup for the imported baseline CPU database.
# Read with:  read_mmmc mmmc.tcl
# set_analysis_view must live in this file so init_design applies the timing
# libraries while building the design.
if {[info exists ::env(PROJ)]} {
    set PROJ $::env(PROJ)
} else {
    set PROJ "/home/stu3/Desktop/student-mini-v1-cpu-gpu"
}
set BASE "$PROJ/build/innovus/baseline"
set PDK  "$PROJ/pdk/sky130A/libs.ref/sky130_fd_sc_hd"
set MAC  "$PROJ/deliverables/p3-optimize/synth"

set libs [list \
    "$PDK/lib/sky130_fd_sc_hd__tt_025C_1v80.lib" \
    "$MAC/macros/vortex_sp_32x1024_w4.lib" ]
foreach f [glob -nocomplain "$MAC/macros/rom_banks/*_typ.lib"] {
    lappend libs $f
}

create_library_set -name libs_tt -timing $libs
create_rc_corner -name rc_tt -T 25
create_delay_corner -name dc_tt -library_set libs_tt -rc_corner rc_tt
create_constraint_mode -name cm -sdc_files [list "$BASE/6_final.sdc"]
create_analysis_view -name av_tt -constraint_mode cm -delay_corner dc_tt
# Active views are passed to init_design -setup {av_tt} -hold {av_tt}.
