# Stage 12: final sign-off reports and 6_final text outputs (clean rerun).
if {[info exists ::env(PROJ)]} {
    set PROJ $::env(PROJ)
} else {
    set PROJ "/home/stu3/Desktop/student-mini-v1-cpu-gpu"
}
set V12 "$PROJ/build/v12-rebuild"
file mkdir "$V12/output"
file mkdir "$V12/reports/timing_signoff"

restoreDesign "$V12/work/pnr2.enc.dat" cpu_student_mini_physical_top_asic
source "$PROJ/deliverables/p3-optimize/synth/innovus/v12/scripts/v12_multicycle.tcl"
catch {globalNetConnect VDD -type pgpin -pin KAPWR -inst *}

setExtractRCMode -engine postRoute -effortLevel low
extractRC
setAnalysisMode -analysisType onChipVariation -cppr both
report_timing -max_paths 1 > /dev/null
setDelayCalMode -SIAware false

timeDesign -postRoute -outDir "$V12/reports/timing_signoff" -prefix signoff
puts "TIMING_DONE"
report_timing -max_paths 20 > "$V12/reports/signoff.paths.rpt"
report_timing -max_paths 20 -early > "$V12/reports/signoff.hold.paths.rpt"

verifyGeometry -noOverlap -antenna -error 100000 \
    -report "$V12/reports/signoff_drc.rpt"
puts "DRC_DONE"
catch {report_area > "$V12/reports/signoff.area.rpt"}

defOut "$V12/output/6_final.def" -floorplan -netlist -routing
puts "DEF_DONE"
saveNetlist -includePowerGround "$V12/output/6_final.v"
puts "NETLIST_DONE"
write_sdc -view av_tt "$V12/output/6_final.sdc"
puts "SDC_DONE"
rcOut -spef "$V12/output/6_final.spef" -view av_tt
puts "SPEF_DONE"

foreach f {6_final.def 6_final.v 6_final.sdc 6_final.spef} {
    if {![file exists "$V12/output/$f"] || [file size "$V12/output/$f"] == 0} {
        error "missing or empty output $f"
    }
    puts "OUT $f [file size "$V12/output/$f"]"
}
saveDesign "$V12/work/pnr2.enc"
puts "FINAL_DONE"
exit
