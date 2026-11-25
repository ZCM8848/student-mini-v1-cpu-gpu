# Wrapper: clean place/CTS/route.
if {[catch {
    source deliverables/p3-optimize/synth/innovus/v12/scripts/v12_place_route.tcl
} msg]} {
    puts "FATAL: $msg"
    exit 1
}
exit
