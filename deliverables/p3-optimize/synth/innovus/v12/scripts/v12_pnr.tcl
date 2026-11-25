# Stage 2: place / CTS / route / post-route opt / DRC+antenna / STA / outputs.
if {[info exists ::env(PROJ)]} {
    set PROJ $::env(PROJ)
} else {
    set PROJ "/home/stu3/Desktop/student-mini-v1-cpu-gpu"
}
set V12 "$PROJ/build/v12-rebuild"
set PDK  "$PROJ/pdk/sky130A/libs.ref/sky130_fd_sc_hd"
set MAC  "$PROJ/deliverables/p3-optimize/synth"
file mkdir "$V12/reports/timing"
file mkdir "$V12/output"

restoreDesign "$V12/work/floorplan.enc.dat" cpu_student_mini_physical_top_asic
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
saveDesign "$V12/work/routed.enc"
puts "ROUTED_SAVED"

# AAE-SI optimization requires OCV timing analysis mode in this build.
setAnalysisMode -analysisType onChipVariation
puts "OCV_MODE"
optDesign -postRoute
optDesign -postRoute -hold
puts "OPT_DONE"

verifyGeometry -noOverlap -antenna -error 100000 -report "$V12/reports/drc_antenna.rpt"
puts "DRC_DONE"

timeDesign -postRoute -outDir "$V12/reports/timing" -prefix postRoute
puts "TIMING_DONE"

if {[catch {
    setExtractRCMode -engine postRoute -effort high
    extractRC
    write_spef "$V12/output/6_final.spef"
} emsg]} {
    puts "SPEF_SKIP: $emsg"
} else {
    puts "SPEF_DONE"
}

write_def "$V12/output/6_final.def"
write_netlist "$V12/output/6_final.v"
write_sdc "$V12/output/6_final.sdc"
saveDesign "$V12/work/pnr.enc"
puts "PNR_DONE"
exit
