# Wrapper: run the V12 P&R stage and exit on a Tcl error.
if {[catch {
    source deliverables/p3-optimize/synth/innovus/v12/scripts/v12_pnr.tcl
} msg]} {
    puts "FATAL: $msg"
    exit 1
}
exit
