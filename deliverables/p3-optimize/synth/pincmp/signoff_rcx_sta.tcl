# Read-only OpenRCX parasitic extraction + CLEAN ZERO-FALSE-PATH post-route sign-off STA.
# Does NOT modify or write back the input ODB (OpenRCX reorders dbWires).
# Env: SIGNOFF_ODB, SIGNOFF_SPEF (output spef path), SIGNOFF_SDC (optional; defaults to clean constraint.sdc)
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set mac  ${_soc_root}/deliverables/p3-optimize/synth/macros
set clean_sdc ${_soc_root}/deliverables/p3-optimize/synth/pincmp/orfs_flow/designs/sky130hd/cpu_soc_pincmp/constraint.sdc

set_thread_count 32
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty ${_soc_root}/deliverables/p3-optimize/synth/openram/output_vortex_sp_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
  read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}

read_db $env(SIGNOFF_ODB)
set sdc_file [expr {[info exists env(SIGNOFF_SDC)] ? $env(SIGNOFF_SDC) : $clean_sdc}]
puts "SIGNOFF_STA_SDC $sdc_file"
read_sdc $sdc_file
set_propagated_clock [all_clocks]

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
puts "=== TOP 10 OUTPUT SETUP ==="
report_checks -path_delay max -to [all_outputs] -group_path_count 10 -format summary
puts "=== DOT4 SETUP ==="
report_checks -path_delay max -from [get_cells dot4_inst.*] -group_path_count 5 -format summary
report_checks -path_delay max -to   [get_cells dot4_inst.*] -group_path_count 5 -format summary
puts "=== WORST SETUP FULL ==="
report_checks -path_delay max -fields {slew cap input_pins} -digits 3
puts "=== WORST HOLD FULL ==="
report_checks -path_delay min -fields {slew cap input_pins} -digits 3
puts "SIGNOFF_RCX_STA_DONE"
