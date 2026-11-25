# Import the validated baseline CPU DEF/netlist/SPEF into Innovus and report
# basic design statistics.  This is a smoke test for the sign-off script.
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

# --- MMMC: must be read before init_design ---
read_mmmc "$PROJ/deliverables/p3-optimize/synth/innovus/mmmc.tcl"

# --- Physical libraries ---
set lefs [list \
    "$PROJ/build/innovus/tech/sky130_fd_sc_hd__nom_innovus.tlef" \
    "$PDK/lef/sky130_fd_sc_hd.lef" \
    "$MAC/macros/vortex_sp_32x1024_w4.lef" ]
foreach f [glob -nocomplain "$MAC/macros/rom_banks/*.lef"] {
    lappend lefs $f
}
read_physical -lef $lefs

# --- Netlist + routed DEF ---
read_netlist "$BASE/6_final.v"
init_design
puts "INIT_DONE"
defIn $DEF_FILE
puts "DEF_DONE"

# --- Parasitics ---
read_spef "$BASE/6_final.spef"
puts "SPEF_DONE"

report_area
exit
