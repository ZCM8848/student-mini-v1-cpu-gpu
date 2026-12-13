# Final sign-off finish: fillers, PDN check, clean ODB, Verilog/DEF/SDC export, OpenRCX SPEF, STA (64 threads)
set repo_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] .. .. .. .. ..]]}]
set orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat      $orfs_flow/platforms/sky130hd
set p3_dir    $repo_root/deliverables/p3-optimize
set mac       $p3_dir/synth/macros
set sram_dir  $repo_root/deliverables/gpu-signoff/openram/staged/vortex_sp_32x1024_w4
set build_dir [file normalize [file dirname [info script]]]
set clean_sdc $build_dir/constraint.sdc

set_thread_count 64
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty $sram_dir/vortex_sp_32x1024_w4_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
  read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}

read_db $env(IN_ODB)
read_sdc $clean_sdc
set_propagated_clock [all_clocks]

filler_placement {sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8}
check_placement
global_connect
report_design_area

set ant [check_antennas -report_file $build_dir/antenna_v5_final.rpt]
puts "V5_FINAL_ANTENNA_NETS=$ant"
if {$ant != 0} {
  error "Final antenna count after filler is non-zero: $ant"
}

foreach net {VDD VSS} {
  check_power_grid -net $net
  puts "V5_FINAL_PDN $net PASS"
}

write_db $build_dir/post_signoff_v5.odb
write_def $build_dir/cpu_soc_pincmp_v5.def

set phys_cells {}
foreach lib [[ord::get_db] getLibs] {
  foreach m [$lib getMasters] {
    set mname [$m getName]
    set mtype [$m getType]
    if {$mtype in {ENDCAP ENDCAP_PRE ENDCAP_POST ENDCAP_TOPLEFT ENDCAP_TOPRIGHT ENDCAP_BOTTOMLEFT ENDCAP_BOTTOMRIGHT CORE_SPACER CORE_WELLTAP CORE_ANTENNACELL} ||
        [string match "*__fill_*" $mname] ||
        [string match "*__tapvpwrvgnd_*" $mname] ||
        [string match "*__decap_*" $mname] ||
        [string match "*__diode_*" $mname]} {
      lappend phys_cells $mname
    }
  }
}
write_verilog -remove_cells $phys_cells $build_dir/cpu_soc_pincmp_v5_final.v
write_sdc -no_timestamp $build_dir/cpu_soc_pincmp_v5.sdc

define_process_corner -ext_model_index 0 X
set_extraction_rules_file $plat/rcx_patterns.rules
extract_parasitics
write_spef $build_dir/cpu_soc_pincmp_v5.spef
read_spef $build_dir/cpu_soc_pincmp_v5.spef

set swns [sta::worst_slack -max]
set stns [sta::total_negative_slack -max]
set hwns [sta::worst_slack -min]
set htns [sta::total_negative_slack -min]
puts "V5_FINAL_STA SETUP_WNS=$swns SETUP_TNS=$stns HOLD_WNS=$hwns HOLD_TNS=$htns"
report_checks -path_delay max -group_path_count 15 -endpoint_path_count 1 -format summary
report_checks -path_delay min -group_path_count 15 -endpoint_path_count 1 -format summary
report_checks -path_delay max -fields {slew cap input_pins} -digits 3
report_checks -path_delay min -fields {slew cap input_pins} -digits 3
report_cell_usage
puts "V5_FINISH_COMPLETE"
