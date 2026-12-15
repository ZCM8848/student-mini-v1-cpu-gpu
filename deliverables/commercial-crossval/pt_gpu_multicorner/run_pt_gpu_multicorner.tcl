###############################################################################
# Synopsys PrimeTime — GPU Multi-Corner PVT Timing Sensitivity (Partial Macro)
# Runs sky130_fd_sc_hd TT / FF / SS standard-cell corners paired with TT
# OpenRAM macro .db (documented partial-corner methodology matching CPU exp5).
#
# Environment variables:
#   PT_CORNER_NAME : tt_025C_1v80 | ff_n40C_1v95 | ss_100C_1v60
#   PT_STD_DB      : full path to the chosen sky130 stdcell corner .db
#   PT_MACRO_DBDIR : dir containing ONLY the 4 OpenRAM timing .db
###############################################################################
set ROOT       [expr {[info exists ::env(HANDOFF_ROOT)] ? $::env(HANDOFF_ROOT) : [file normalize [file join [file dirname [info script]] ..]]}]
set CORNER     [expr {[info exists ::env(PT_CORNER_NAME)] ? $::env(PT_CORNER_NAME) : "tt_025C_1v80"}]
set STD_DB     $::env(PT_STD_DB)
set MACRO_DIR  [expr {[info exists ::env(PT_MACRO_DBDIR)] ? $::env(PT_MACRO_DBDIR) : "$ROOT/work/db_macros_timing"}]
set NETLIST    "$ROOT/gate/gpu_vortex_pincmp_final.v"
set SPEF       "$ROOT/gate/gpu_vortex_pincmp.spef"
set SDC_RAW    "$ROOT/gate/gpu_vortex_pincmp.sdc"
set SDC_PT     "$ROOT/work/gpu_vortex_pincmp.pt.sdc"
set OUT        [expr {[info exists ::env(OUT_DIR)] ? "$::env(OUT_DIR)/$CORNER" : "$ROOT/out/pt_gpu_multicorner/$CORNER"}]
file mkdir "$ROOT/work"
file mkdir $OUT

set_app_var sh_continue_on_error true
set_host_options -max_cores 8

set fi [open $SDC_RAW r]; set fo [open $SDC_PT w]
while {[gets $fi line] >= 0} {
  if {[string match "current_design*" [string trim $line]]} { continue }
  puts $fo $line
}
close $fi; close $fo

set link_path "* $STD_DB"
foreach db [lsort [glob -nocomplain $MACRO_DIR/*.db]] { append link_path " $db" }

read_verilog $NETLIST
current_design vortex_physical_top
link_design

read_sdc $SDC_PT
set_propagated_clock [get_clocks core_clock]
read_parasitics -format SPEF $SPEF
update_timing -full

redirect $OUT/global.rpt      { report_global_timing }
redirect $OUT/clock_qor.rpt   { report_clock_timing -type summary }
redirect $OUT/constraints.rpt { report_constraint -all_violators -max_delay -min_delay }
redirect $OUT/setup.rpt       { report_timing -delay_type max -max_paths 10 -nworst 1 -sort_by slack -path_type full }
redirect $OUT/hold.rpt        { report_timing -delay_type min -max_paths 10 -nworst 1 -sort_by slack -path_type full }

set su [get_attribute [get_timing_paths -delay_type max -max_paths 1 -nworst 1] slack]
set ho [get_attribute [get_timing_paths -delay_type min -max_paths 1 -nworst 1] slack]
set fmax [expr {1000.0 / (10.0 - $su)}]
puts [format "PT_GPU_CORNER=%s SETUP_WNS=%.6f HOLD_WNS=%.6f FMAX_MHZ=%.2f" $CORNER $su $ho $fmax]
exit
