# Stage 1c: remove the remaining 3 VDD met3 special-via NSMETAL violations at
# the top-row macro right edges.  Larger area, no -layer filter (via arrays can
# span met3/met4 and extend past the violation bbox).
if {[info exists ::env(PROJ)]} {
    set PROJ $::env(PROJ)
} else {
    set PROJ "/home/stu3/Desktop/student-mini-v1-cpu-gpu"
}
set V12 "$PROJ/build/v12-rebuild"
file mkdir "$V12/reports/floorplan2"

restoreDesign "$V12/work/floorplan2.enc.dat" cpu_student_mini_physical_top_asic
puts "RESTORE_DONE"

set areas {
    {2587.0 3519.0 2590.0 3524.0}
    {1747.0 3519.0 1750.0 3524.0}
    {907.0 3519.0 910.0 3524.0}
}
foreach a $areas {
    editDelete -net VDD -type Special -object_type Via -area $a
    puts "DELETED $a"
}
puts "VIAS_DELETED"

verifyGeometry -noOverlap -antenna -error 100000 \
    -report "$V12/reports/floorplan2/floorplan2_viafix4_drc.rpt"
puts "DRC_DONE"
catch {verifyPowerVia} pv
puts "POWERVIA_DONE"
saveDesign "$V12/work/floorplan2.enc"
puts "VIAFIX_SAVED"
exit
