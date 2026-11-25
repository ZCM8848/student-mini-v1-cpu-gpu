# Wrapper: run signoff_netlist.tcl and exit on any Tcl error.
if {[catch {
    source deliverables/p3-optimize/synth/innovus/signoff_netlist.tcl
} msg]} {
    puts "FATAL: $msg"
    exit 1
}
exit
