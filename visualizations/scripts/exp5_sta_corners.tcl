# Read-only OpenROAD post-route RCX STA inspection + multi-corner Fmax sensitivity
# Reads deliverables/p3-optimize/synth/pincmp/build_v5_1r1w/{post_signoff_v5.odb,cpu_soc_pincmp_v5.spef,cpu_soc_pincmp_v5.sdc}
set repo_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] .. ..]]}]
set orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat_lib  [expr {[info exists ::env(PDK_SC_LIB_DIR)] ? $::env(PDK_SC_LIB_DIR) : "/home/soclab/pdk/volare/sky130/versions/c6d73a35f524070e85faff4a6a9eef49553ebc2b/sky130A/libs.ref/sky130_fd_sc_hd/lib"}]
set p3_dir    $repo_root/deliverables/p3-optimize
set mac       $p3_dir/synth/macros
set sram_dir  $repo_root/deliverables/gpu-signoff/openram/staged/vortex_sp_32x1024_w4
set build_dir $p3_dir/synth/pincmp/build_v5_1r1w
set out_dir   $repo_root/visualizations/experiments

set mode  [expr {[info exists ::env(STA_MODE)] ? $::env(STA_MODE) : "part1"}]
set cname [expr {[info exists ::env(STA_CORNER_NAME)] ? $::env(STA_CORNER_NAME) : "tt_025C_1v80"}]
set clib  [expr {[info exists ::env(STA_CORNER_LIB)] ? $::env(STA_CORNER_LIB) : ""}]

set_thread_count 32

proc load_macros {} {
  global sram_dir mac
  read_liberty $sram_dir/vortex_sp_32x1024_w4_TT_1p8V_25C.lib
  for {set i 0} {$i < 25} {incr i} {
    read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
  }
}

if {$mode eq "part1"} {
  read_liberty $orfs_flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
  load_macros
  read_db $build_dir/post_signoff_v5.odb
  read_sdc $build_dir/cpu_soc_pincmp_v5.sdc
  set_propagated_clock [all_clocks]
  read_spef $build_dir/cpu_soc_pincmp_v5.spef

  set setup_wns [sta::worst_slack -max]
  set setup_tns [sta::total_negative_slack -max]
  set hold_wns  [sta::worst_slack -min]
  set hold_tns  [sta::total_negative_slack -min]
  puts [format "PART1_TT SETUP_WNS=%.6f SETUP_TNS=%.6f HOLD_WNS=%.6f HOLD_TNS=%.6f" $setup_wns $setup_tns $hold_wns $hold_tns]

  report_checks -path_delay max -path_group core_clock -group_path_count 1000 -format end > $out_dir/_cpu_setup_end.rpt
  report_checks -path_delay min -path_group core_clock -group_path_count 1000 -format end > $out_dir/_cpu_hold_end.rpt
  report_checks -path_delay max -path_group core_clock -fields {slew cap input_pins fanout} -format full_clock_expanded -group_path_count 3 > $out_dir/_cpu_crit_core.rpt
  puts "PART1_SLACKS_WRITTEN"
} else {
  set lib_path "$plat_lib/$clib"
  if {![file exists $lib_path]} {
    puts "ERROR_MISSING_LIB $lib_path"
    exit 2
  }
  read_liberty $lib_path
  load_macros
  read_db $build_dir/post_signoff_v5.odb
  read_sdc $build_dir/cpu_soc_pincmp_v5.sdc
  set_propagated_clock [all_clocks]
  read_spef $build_dir/cpu_soc_pincmp_v5.spef
  set sw [sta::worst_slack -max]
  set st [sta::total_negative_slack -max]
  set hw [sta::worst_slack -min]
  set ht [sta::total_negative_slack -min]
  set min_period [expr {10.0 - $sw}]
  set fmax [expr {1000.0 / $min_period}]
  puts [format "CORNER_RESULT %s %.6f %.6f %.6f %.6f %.4f" $cname $sw $st $hw $ht $fmax]
}
exit 0
