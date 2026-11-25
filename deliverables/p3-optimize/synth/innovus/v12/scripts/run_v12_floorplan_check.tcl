# Wrapper: floorplan PG/geometry check.
if {[catch {
    source deliverables/p3-optimize/synth/innovus/v12/scripts/v12_floorplan_check.tcl
} msg]} {
    puts "FATAL: $msg"
    exit 1
}
exit
