# DRC/antenna check on the working netlist+DEF import (functional netlist).
# NOTE: the antenna diodes are physical-only cells not present in the
# functional netlist, so defIn reports IMPDF-138 for them; the antenna result
# from this flow is therefore not a complete diode-aware sign-off.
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
read_netlist "$BASE/6_final.v"
defIn $DEF_FILE
puts "DEF_DONE"

verifyGeometry -noOverlap -antenna -error 100000 -report "$OUT/drc_routing.rpt"
puts "DRC_DONE"

redirect "$OUT/area_netlist.rpt" { report_area }
puts "NETLIST_SIGNOFF_DONE"
exit
