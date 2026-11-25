# MMMC objects for the V12 rebuild (no set_analysis_view here; the active
# views are passed to init_design -setup/-hold).
if {[info exists ::env(PROJ)]} {
    set PROJ $::env(PROJ)
} else {
    set PROJ "/home/stu3/Desktop/student-mini-v1-cpu-gpu"
}
set V12 "$PROJ/build/v12-rebuild"
set PDK  "$PROJ/pdk/sky130A/libs.ref/sky130_fd_sc_hd"
set MAC  "$PROJ/deliverables/p3-optimize/synth"

set libs [list \
    "$PDK/lib/sky130_fd_sc_hd__tt_025C_1v80.lib" \
    "$V12/tech/output_vortex_sp_innovus.lib" ]
foreach f [glob -nocomplain "$MAC/macros/rom_banks/*_typ.lib"] {
    lappend libs $f
}

create_library_set -name libs_tt -timing $libs
create_rc_corner -name rc_tt -T 25
create_delay_corner -name dc_tt -library_set libs_tt -rc_corner rc_tt
create_constraint_mode -name cm -sdc_files [list "$V12/input/6_final_base.sdc"]
create_analysis_view -name av_tt -constraint_mode cm -delay_corner dc_tt
