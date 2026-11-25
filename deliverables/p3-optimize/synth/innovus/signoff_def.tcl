# DRC/antenna sign-off using the DEF flat-netlist flow.
# The DEF contains physical-only cells (tap, antenna diodes) that are not in
# the functional Verilog netlist; -verilog_from_def_netlist_flow keeps them so
# antenna checking sees the inserted diodes.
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

set lefs [list \
    "$PROJ/build/innovus/tech/sky130_fd_sc_hd__nom_innovus.tlef" \
    "$PDK/lef/sky130_fd_sc_hd.lef" \
    "$MAC/macros/vortex_sp_32x1024_w4.lef" ]
foreach f [glob -nocomplain "$MAC/macros/rom_banks/*.lef"] {
    lappend lefs $f
}
read_physical -lef $lefs
puts "LEF_DONE"

defIn -verilog_from_def_netlist_flow $DEF_FILE
puts "DEF_NETLIST_DONE"

verifyGeometry -report "$OUT/drc.rpt"
puts "DRC_DONE"

verifyAntenna -report "$OUT/antenna.rpt"
puts "ANTENNA_DONE"

redirect "$OUT/area.rpt" { report_area }
puts "DEF_SIGNOFF_DONE"
exit
