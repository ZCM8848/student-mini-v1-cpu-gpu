# Stage 2 (clean rerun): place / CTS / route from the pin-placed floorplan.
# Post-route optimization is a separate stage (v12_opt_final.tcl) because the
# AAE-SI post-route optimizer is unusable on this installation.
if {[info exists ::env(PROJ)]} {
    set PROJ $::env(PROJ)
} else {
    set PROJ "/home/stu3/Desktop/student-mini-v1-cpu-gpu"
}
set V12 "$PROJ/build/v12-rebuild"

restoreDesign "$V12/work/floorplan2.enc.dat" cpu_student_mini_physical_top_asic
source "$PROJ/deliverables/p3-optimize/synth/innovus/v12/scripts/v12_multicycle.tcl"
puts "RESTORE_DONE"

setMultiCpuUsage -localCpu 8
setPlaceMode -place_global_place_io_pins false
place_opt_design
puts "PLACE_DONE"

ccopt_design
puts "CTS_DONE"

setNanoRouteMode -drouteFixAntenna true
setNanoRouteMode -routeWithTimingDriven true
setNanoRouteMode -routeWithSiDriven true
setNanoRouteMode -drouteEndIteration 20
routeDesign
puts "ROUTE_DONE"

saveDesign "$V12/work/routed2.enc"
puts "ROUTED2_SAVED"
exit
