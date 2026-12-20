# Fix remaining 920 antenna violations on v4_route.odb
# Key: skip global_route (existing guides valid) -> detailed_route computes fresh
# pin access for new diode pins -> routes diode connections -> no guide conflict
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
read_db $out/v4_route.odb
source $plat/setRC.tcl
read_sdc $out/4_cts.sdc
set_propagated_clock [all_clocks]

# antenna repair (adds diodes)
repair_antennas sky130_fd_sc_hd__diode_2
detailed_placement

# detailed_route WITHOUT -no_pin_access (DRT computes fresh pin access for diodes)
# WITHOUT global_route (use existing guides from v4; DRT routes new diode nets from scratch)
detailed_route -output_drc $out/v6_drc.rpt -droute_end_iter 64 -verbose 1
write_db $out/v6_route.odb

check_antennas -report_file $out/v6_antenna.rpt

define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file $plat/rcx_patterns.rules -lef_res $plat/lef/sky130_fd_sc_hd.tlef
write_spef $out/6_final.spef
read_spef $out/6_final.spef
report_checks -path_delay min_max -format summary
puts "WNS=[sta::worst_slack -max] TNS=[sta::total_negative_slack -max]"
report_wns
report_tns

filler_placement "sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8"
write_def $out/6_final.def
write_verilog $out/6_final.v
write_sdc -no_timestamp $out/6_final.sdc
puts "V6_DONE"
