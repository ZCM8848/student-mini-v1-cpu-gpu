# Quick PG/geometry check on the pin-placed floorplan before committing to P&R.
if {[info exists ::env(PROJ)]} {
    set PROJ $::env(PROJ)
} else {
    set PROJ "/home/stu3/Desktop/student-mini-v1-cpu-gpu"
}
set V12 "$PROJ/build/v12-rebuild"
file mkdir "$V12/reports/floorplan2"

restoreDesign "$V12/work/floorplan2.enc.dat" cpu_student_mini_physical_top_asic
verifyGeometry -noOverlap -antenna -error 100000 \
    -report "$V12/reports/floorplan2/floorplan2_drc.rpt"
puts "FP_DRC_DONE"
exit
