# Wrapper: run import_phy.tcl and exit on any Tcl error (no prompt hang).
if {[catch {
    source deliverables/p3-optimize/synth/innovus/import_phy.tcl
} msg]} {
    puts "FATAL: $msg"
    exit 1
}
exit
