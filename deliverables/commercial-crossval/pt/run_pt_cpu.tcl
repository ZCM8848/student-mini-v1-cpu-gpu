###############################################################################
# PrimeTime STA signoff v4 - CPU SoC sky130_fd_sc_hd (explicit .db link_path)
###############################################################################
set ROOT    "/home/stu3/Desktop/commercial-signoff"
set DBDIR   "$ROOT/pdk/db"
set NETLIST "$ROOT/inputs/cpu/cpu_soc_pincmp_v5_final.v"
set SPEF    "$ROOT/inputs/cpu/cpu_soc_pincmp_v5.spef"
set SDC_RAW "$ROOT/inputs/cpu/cpu_soc_pincmp_v5.sdc"
set SDC     "$ROOT/inputs/cpu/cpu_soc_pincmp_v5.pt.sdc"
set OUT     "$ROOT/pt"
file mkdir $OUT

set_app_var sh_continue_on_error true
set_host_options -max_cores 8

# sanitize SDC (drop current_design line)
set fi [open $SDC_RAW r]; set fo [open $SDC w]
while {[gets $fi line] >= 0} {
  if {[string match "current_design*" [string trim $line]]} { continue }
  puts $fo $line
}
close $fi; close $fo

# explicit .db link_path (compiled by lc_shell; avoids PT read_lib/LC child)
set link_path "*"
foreach db [lsort [glob -nocomplain $DBDIR/*.db]] { append link_path " $db" }

read_verilog $NETLIST
current_design cpu_student_mini_physical_top_asic
link_design

read_sdc $SDC
set_propagated_clock [get_clocks core_clock]
read_parasitics -format SPEF $SPEF
update_timing -full

redirect $OUT/global.rpt      { report_global_timing }
redirect $OUT/setup.rpt       { report_timing -delay_type max -max_paths 20 -nworst 1 -sort_by slack -slack_lesser_than 100 -path_type full }
redirect $OUT/hold.rpt        { report_timing -delay_type min -max_paths 20 -nworst 1 -sort_by slack -slack_lesser_than 100 -path_type full }
redirect $OUT/clock_qor.rpt   { report_clock_timing -type summary }
redirect $OUT/constraints.rpt { report_constraint -all_violators -max_delay -min_delay }

set su [get_attribute [get_timing_paths -delay_type max -max_paths 1 -nworst 1] slack]
set ho [get_attribute [get_timing_paths -delay_type min -max_paths 1 -nworst 1] slack]
puts "PT_RESULT SETUP_WNS=$su HOLD_WNS=$ho"
puts "PT_DONE reports in $OUT"
exit
