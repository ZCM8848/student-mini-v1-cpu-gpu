# Combined antenna + timing ECO on 5_route.odb (0-DRC route)
# repair_antennas: ADDS diode cells only (existing cells unchanged -> APs valid)
# repair_timing -skip_buffering -skip_buffer_removal: PURE resize (same footprint -> APs valid)
# -> -no_pin_access safe for both
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set mac  ${_soc_root}/deliverables/p3-optimize/synth/macros
set out  ${_soc_root}/deliverables/p3-optimize/synth/orfs_run/results/sky130hd/cpu_soc/base
set_thread_count 64

read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty ${_soc_root}/deliverables/p3-optimize/synth/openram/output_vortex_sp_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
    read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}
read_db $out/5_route.odb
set block [ord::get_db_block]
source $plat/setRC.tcl
read_sdc $out/4_cts.sdc
set_propagated_clock [all_clocks]
read_spef $out/6_final.spef

# 1. antenna repair (adds diodes, no existing cell changes)
repair_antennas sky130_fd_sc_hd__diode_2
# 2. timing repair (pure resize, no buffer insert/remove -> no connectivity change)
repair_timing -setup -setup_margin 0.3 -skip_buffering -skip_buffer_removal -verbose
detailed_placement
write_db $out/5_eco.odb

puts "=== POST-ECO (no reroute) ==="
report_wns
report_tns

# 3. reroute with -no_pin_access (existing APs valid; route new diode connections + fix spacing)
set_global_routing_layer_adjustment met1-met5 0.0
set_routing_layers -signal met1-met5 -clock met1-met5
global_route -congestion_iterations 100 -congestion_report_file $out/eco_congestion.rpt
detailed_route -output_drc $out/eco_drc.rpt -no_pin_access -droute_end_iter 64 -verbose 1
write_db $out/5_eco_routed.odb

# 4. check results
check_antennas -report_file $out/eco_antenna.rpt

define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file $plat/rcx_patterns.rules -lef_res $plat/lef/sky130_fd_sc_hd.tlef
write_spef $out/6_final.spef
read_spef $out/6_final.spef
report_checks -path_delay min_max -format summary
puts "WNS=[sta::worst_slack -max] TNS=[sta::total_negative_slack -max]"
report_wns
report_tns
report_design_area

filler_placement "sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8"
write_def $out/6_final.def
write_verilog $out/6_final.v
write_sdc -no_timestamp $out/6_final.sdc
puts "ECO_COMBINED_DONE"
