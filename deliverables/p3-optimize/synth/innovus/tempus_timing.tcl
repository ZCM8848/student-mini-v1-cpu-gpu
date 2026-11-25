# Tempus timing sign-off of the imported baseline CPU database.
if {[info exists ::env(PROJ)]} {
    set PROJ $::env(PROJ)
} else {
    set PROJ "/home/stu3/Desktop/student-mini-v1-cpu-gpu"
}
set BASE "$PROJ/build/innovus/baseline"
set DEF_FILE "$BASE/6_final_nofill.def"
if {![file exists $DEF_FILE]} { set DEF_FILE "$BASE/6_final.def" }
set PDK  "$PROJ/pdk/sky130A/libs.ref/sky130_fd_sc_hd"
set MAC  "$PROJ/deliverables/p3-optimize/synth"
set OUT  "$PROJ/build/innovus/signoff"
file mkdir $OUT

source "$PROJ/deliverables/p3-optimize/synth/innovus/mmmc.tcl"

read_verilog "$BASE/6_final.v"
init_design -setup {av_tt} -hold {av_tt}
read_spef "$BASE/6_final.spef"

redirect "$OUT/tempus_timing.rpt" {
    report_timing -max_paths 30 -nworst 10
}
redirect "$OUT/tempus_constraints.rpt" {
    report_constraint -all_violators
}
redirect "$OUT/tempus_qor.rpt" {
    report_qor
}
puts "TEMPUS_DONE"
exit
