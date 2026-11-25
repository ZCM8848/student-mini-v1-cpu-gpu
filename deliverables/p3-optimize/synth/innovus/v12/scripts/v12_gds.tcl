# Stage 3: stream out the merged GDS from the routed V12 database.
if {[info exists ::env(PROJ)]} {
    set PROJ $::env(PROJ)
} else {
    set PROJ "/home/stu3/Desktop/student-mini-v1-cpu-gpu"
}
set V12 "$PROJ/build/v12-rebuild"
set PDK  "$PROJ/pdk/sky130A/libs.ref/sky130_fd_sc_hd"
set MAC  "$PROJ/deliverables/p3-optimize/synth"

restoreDesign "$V12/work/pnr2.enc.dat" cpu_student_mini_physical_top_asic
set merge [list \
    "$PDK/gds/sky130_fd_sc_hd.gds" \
    "$V12/tech/output_vortex_sp.gds" ]
foreach f [glob -nocomplain "$MAC/macros/rom_gds/*.gds"] {
    lappend merge $f
}
puts "MERGE_N=[llength $merge]"
streamOut -mapFile "$V12/tech/sky130A_cadence.map" \
    -merge $merge \
    -output "$V12/output/6_final.gds"
puts "GDS_DONE"
exit
