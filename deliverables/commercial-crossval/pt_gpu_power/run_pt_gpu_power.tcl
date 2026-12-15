###############################################################################
# Synopsys PrimeTime PX — GPU Vectorless + 3 Real SAIF Power Cross-Validation
#
# CRITICAL: PT_POWER_DBDIR MUST contain .db compiled from openram/power_libs/*.lib
# (NOT raw openram/timing_libs/*.lib, whose analytical internal_power hits 3e10..2e11)!
# Include sky130_fd_sc_hd__tt_025C_1v80.db + the 4 power-sanitized OpenRAM .db.
#
# Pre-step: decompress the 3 SAIFs into $ROOT/work/saif_unzipped/ or $SAIF_DIR:
#   mkdir -p work/saif_unzipped
#   for id in 0000 0330 0660; do gzip -dkc saif/ord_${id}.saif.gz > work/saif_unzipped/ord_${id}.saif; done
###############################################################################
set ROOT     [expr {[info exists ::env(HANDOFF_ROOT)] ? $::env(HANDOFF_ROOT) : [file normalize [file join [file dirname [info script]] ..]]}]
set DBDIR    [expr {[info exists ::env(PT_POWER_DBDIR)] ? $::env(PT_POWER_DBDIR) : "$ROOT/work/db_power"}]
set NETLIST  "$ROOT/gate/gpu_vortex_pincmp_final.v"
set SPEF     "$ROOT/gate/gpu_vortex_pincmp.spef"
set SDC_RAW  "$ROOT/gate/gpu_vortex_pincmp.sdc"
set SDC_PT   "$ROOT/work/gpu_vortex_pincmp.pt.sdc"
set SAIFDIR  [expr {[info exists ::env(SAIF_DIR)] ? $::env(SAIF_DIR) : "$ROOT/work/saif_unzipped"}]
set OUT      [expr {[info exists ::env(OUT_DIR)] ? $::env(OUT_DIR) : "$ROOT/out/pt_gpu_power"}]
file mkdir "$ROOT/work"
file mkdir $OUT

set_app_var sh_continue_on_error true
set_host_options -max_cores 8
set_app_var power_enable_analysis true
set_app_var power_analysis_mode averaged

# Strip leading `current_design ...` from OpenROAD SDC
set fi [open $SDC_RAW r]; set fo [open $SDC_PT w]
while {[gets $fi line] >= 0} {
  if {[string match "current_design*" [string trim $line]]} { continue }
  puts $fo $line
}
close $fi; close $fo

set link_path "*"
foreach db [lsort [glob -nocomplain $DBDIR/*.db]] { append link_path " $db" }

read_verilog $NETLIST
current_design vortex_physical_top
link_design

read_sdc $SDC_PT
set_propagated_clock [get_clocks core_clock]
read_parasitics -format SPEF $SPEF
update_timing -full

# 1) Vectorless baseline (compare vs OpenSTA 1,381.48 mW)
set_switching_activity -type registers -toggle_rate 0.1 -static_probability 0.5 -base_clock core_clock
update_power
redirect $OUT/power_vectorless.rpt { report_power -hierarchy -levels 1 }
puts "PT_POWER_VECTORLESS_DONE"

# 2) Three real 0-mismatch gate SAIF workloads (compare vs OpenSTA ~1,304.96 mW)
foreach wid {0000 0330 0660} {
  set sf "$SAIFDIR/ord_${wid}.saif"
  if {![file exists $sf]} {
    puts "ERROR: missing unzipped SAIF $sf"
    continue
  }
  reset_switching_activity
  read_saif -strip_path TOP/vortex_physical_top $sf
  redirect $OUT/saif_annot_ord_${wid}.rpt { report_switching_activity -list_not_annotated }
  update_power
  redirect $OUT/power_ord_${wid}.rpt { report_power -hierarchy -levels 1 }
  puts "PT_POWER_SAIF_DONE ord_${wid}"
}

exit
