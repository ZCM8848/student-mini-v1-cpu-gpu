# Final sign-off finish: filler placement, global_connect, antenna re-check,
# pre-RCX ODB save, DEF/Verilog/SDC export, OpenRCX SPEF extraction, clean-SDC STA,
# and PDN verification.
# Env: SIGNOFF_ODB, OUT_ODB, OUT_DEF, OUT_V, OUT_SDC, OUT_SPEF, OUT_ANT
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
read_sdc $clean_sdc
set_propagated_clock [all_clocks]

# 1. Filler placement + placement check + PG global connect
filler_placement {sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8}
check_placement
global_connect
report_design_area

# 2. Verify antennas remain 0 after filler placement
set ant [check_antennas -report_file $env(OUT_ANT)]
puts "SIGNOFF_FINAL_ANTENNA_NETS $ant"
if {$ant != 0} {
  error "Final antenna count after filler is non-zero: $ant"
}

# 3. Verify PDN connectivity
foreach net {VDD VSS} {
  check_power_grid -net $net
  puts "SIGNOFF_FINAL_PDN $net PASS"
}

# 4. Save clean post-fill ODB BEFORE OpenRCX (OpenRCX reorders dbWires)
write_db $env(OUT_ODB)
puts "Saved clean ODB: $env(OUT_ODB)"

# 5. Export clean DEF, Verilog (physical-only cells removed, matching baseline 6_final.v), and clean SDC
set block [ord::get_db_block]
foreach obs [$block getObstructions] { odb::dbObstruction_destroy $obs }
write_def $env(OUT_DEF)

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
write_verilog -remove_cells $phys_cells $env(OUT_V)
write_sdc -no_timestamp $env(OUT_SDC)

# 6. Extract final OpenRCX SPEF & run clean-SDC post-fill STA
define_process_corner -ext_model_index 0 X
set_extraction_rules_file $plat/rcx_patterns.rules
extract_parasitics
write_spef $env(OUT_SPEF)
read_spef $env(OUT_SPEF)

set swns [sta::worst_slack -max]
set stns [sta::total_negative_slack -max]
set hwns [sta::worst_slack -min]
set htns [sta::total_negative_slack -min]
puts "SIGNOFF_FINAL_STA SETUP_WNS=$swns SETUP_TNS=$stns HOLD_WNS=$hwns HOLD_TNS=$htns"
puts "=== FINAL TOP 15 SETUP ==="
report_checks -path_delay max -group_path_count 15 -endpoint_path_count 1 -format summary
puts "=== FINAL TOP 15 HOLD ==="
report_checks -path_delay min -group_path_count 15 -endpoint_path_count 1 -format summary
puts "=== FINAL TOP 10 OUTPUT ==="
report_checks -path_delay max -to [all_outputs] -group_path_count 10 -format summary
puts "=== FINAL DOT4 SETUP ==="
report_checks -path_delay max -from [get_cells dot4_inst.*] -group_path_count 5 -format summary
report_checks -path_delay max -to   [get_cells dot4_inst.*] -group_path_count 5 -format summary
puts "=== FINAL WORST SETUP DETAIL ==="
report_checks -path_delay max -fields {slew cap input_pins} -digits 3
puts "=== FINAL WORST HOLD DETAIL ==="
report_checks -path_delay min -fields {slew cap input_pins} -digits 3
puts "=== DESIGN CELL USAGE ==="
report_cell_usage
puts "SIGNOFF_FINISH_COMPLETE"
