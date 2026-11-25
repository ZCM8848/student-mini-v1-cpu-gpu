# Stage 3 (clean rerun): two post-route passes, SI disabled, low-effort RC.
if {[info exists ::env(PROJ)]} {
    set PROJ $::env(PROJ)
} else {
    set PROJ "/home/stu3/Desktop/student-mini-v1-cpu-gpu"
}
set V12 "$PROJ/build/v12-rebuild"
file mkdir "$V12/reports/timing_final"

restoreDesign "$V12/work/routed2.enc.dat" cpu_student_mini_physical_top_asic
source "$PROJ/deliverables/p3-optimize/synth/innovus/v12/scripts/v12_multicycle.tcl"

setExtractRCMode -engine postRoute -effortLevel low
extractRC
puts "EXTRACT_DONE"
setAnalysisMode -analysisType onChipVariation -cppr both
report_timing -max_paths 1 > /dev/null
setDelayCalMode -SIAware false
puts "SI_OFF"

optDesign -postRoute -drv -outDir "$V12/reports/timing_final" -prefix p1drv
puts "PASS1_DRV_DONE"
optDesign -postRoute -outDir "$V12/reports/timing_final" -prefix p1
puts "PASS1_SETUP_DONE"
optDesign -postRoute -hold -outDir "$V12/reports/timing_final" -prefix p1hold
puts "PASS1_HOLD_DONE"

optDesign -postRoute -outDir "$V12/reports/timing_final" -prefix p2
puts "PASS2_SETUP_DONE"
optDesign -postRoute -hold -outDir "$V12/reports/timing_final" -prefix p2hold
puts "PASS2_HOLD_DONE"

saveDesign "$V12/work/pnr2.enc"
puts "PNR2_SAVED"
exit
