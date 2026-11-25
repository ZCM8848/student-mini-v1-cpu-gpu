# Wrapper: run the post-P&R check and exit on a Tcl error.
if {[catch {
    source deliverables/p3-optimize/synth/innovus/v12/scripts/v12_check.tcl
} msg]} {
    puts "FATAL: $msg"
    exit 1
}
exit
