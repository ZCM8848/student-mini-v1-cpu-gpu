# Wrapper: run signoff_phy.tcl and exit on any Tcl error.
if {[catch {
    source deliverables/p3-optimize/synth/innovus/signoff_phy.tcl
} msg]} {
    puts "FATAL: $msg"
    exit 1
}
exit
