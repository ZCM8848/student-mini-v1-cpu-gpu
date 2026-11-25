# Wrapper: exit on a Tcl error instead of leaving an Innovus prompt.
if {[catch {
    source deliverables/p3-optimize/synth/innovus/v12/scripts/v12_import_test.tcl
} msg]} {
    puts "FATAL: $msg"
    exit 1
}
exit
