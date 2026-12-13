# Read-only OpenRCX parasitic extraction + CLEAN ZERO-FALSE-PATH post-route sign-off STA
# for flat full-chip GPU vortex_physical_top.
# Env: SIGNOFF_ODB, SIGNOFF_SPEF, SIGNOFF_SDC (clean constraint.sdc)
set repo_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] .. .. ..]]}]
set orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat $orfs_flow/platforms/sky130hd
set mac  $repo_root/deliverables/gpu-signoff/openram/staged

set_thread_count 32
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
foreach m {vortex_dp_80x64_w4 vortex_sp_32x256_w1 vortex_sp_64x128_w8 vortex_sp_32x1024_w4} {
  read_liberty $mac/$m/${m}_TT_1p8V_25C.lib
}

read_db $env(SIGNOFF_ODB)
read_sdc $env(SIGNOFF_SDC)
set_propagated_clock [get_clocks core_clock]

define_process_corner -ext_model_index 0 X
set_extraction_rules_file $plat/rcx_patterns.rules
extract_parasitics
write_spef $env(SIGNOFF_SPEF)
read_spef $env(SIGNOFF_SPEF)

set swns [sta::worst_slack -max]
set stns [sta::total_negative_slack -max]
set hwns [sta::worst_slack -min]
set htns [sta::total_negative_slack -min]
puts "SIGNOFF_RCX_STA SETUP_WNS=$swns SETUP_TNS=$stns HOLD_WNS=$hwns HOLD_TNS=$htns"
puts "=== TOP 15 SETUP ==="
report_checks -path_delay max -group_path_count 15 -endpoint_path_count 1 -format summary
puts "=== TOP 15 HOLD ==="
report_checks -path_delay min -group_path_count 15 -endpoint_path_count 1 -format summary
puts "=== WORST SETUP FULL ==="
report_checks -path_delay max -fields {slew cap input_pins} -digits 3
puts "=== WORST HOLD FULL ==="
report_checks -path_delay min -fields {slew cap input_pins} -digits 3
puts "SIGNOFF_RCX_STA_DONE"
