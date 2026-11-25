# Wrapper: delete the two redundant met3 PG vias + re-check.
if {[catch {
    source deliverables/p3-optimize/synth/innovus/v12/scripts/v12_pg_via_fix.tcl
} msg]} {
    puts "FATAL: $msg"
    exit 1
}
exit
