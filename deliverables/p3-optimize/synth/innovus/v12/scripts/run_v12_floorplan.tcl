# Wrapper: run the V12 floorplan stage and exit on any Tcl error.
if {[catch {
    source deliverables/p3-optimize/synth/innovus/v12/scripts/v12_floorplan.tcl
} msg]} {
    puts "FATAL: $msg"
    exit 1
}
exit
