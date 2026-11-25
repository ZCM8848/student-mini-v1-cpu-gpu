# Innovus sign-off of the imported baseline CPU physical database.
# - 100 MHz constraint from the delivered 6_final.sdc (no false paths)
# - routed DEF + OpenROAD SPEF
# - DRC (verifyGeometry), antenna (verifyAntenna), setup/hold (timeDesign)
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
file mkdir "$OUT/timing"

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

# --- Routed netlist + DEF + SPEF ---
read_netlist "$BASE/6_final.v"
init_design
puts "INIT_DONE"
defIn $DEF_FILE
read_spef "$BASE/6_final.spef"
puts "IMPORT_DONE"

# --- Structural / connectivity checks ---
redirect "$OUT/checkDesign.rpt" { checkDesign -all }

# --- Timing sign-off (Tempus engine inside Innovus) ---
timeDesign -postRoute -outDir "$OUT/timing" -prefix postRoute
redirect "$OUT/timing_paths.rpt" { report_timing -max_paths 30 -nworst 10 }

# --- DRC / antenna ---
verifyGeometry -report "$OUT/drc.rpt"
verifyAntenna  -report "$OUT/antenna.rpt"

redirect "$OUT/area.rpt" { report_area }

# Keep the imported database for a possible ECO pass.
saveDesign "$OUT/cpu_baseline.enc"
puts "SIGNOFF_DONE"
exit
