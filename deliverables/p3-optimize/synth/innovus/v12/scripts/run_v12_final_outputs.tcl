# Wrapper: final sign-off + 6_final outputs.
if {[catch {
    source deliverables/p3-optimize/synth/innovus/v12/scripts/v12_final_outputs.tcl
} msg]} {
    puts "FATAL: $msg"
    exit 1
}
exit
