# Wrapper: final two-pass post-route optimization, SI disabled.
if {[catch {
    source deliverables/p3-optimize/synth/innovus/v12/scripts/v12_opt_final.tcl
} msg]} {
    puts "FATAL: $msg"
    exit 1
}
exit
