# Wrapper: run tempus_timing.tcl and exit on any Tcl error.
if {[catch {
    source deliverables/p3-optimize/synth/innovus/tempus_timing.tcl
} msg]} {
    puts "FATAL: $msg"
    exit 1
}
exit
