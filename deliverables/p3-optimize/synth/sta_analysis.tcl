# Timing analysis on the routed design (post_antenna.odb + SPEF)
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set mac  ${_soc_root}/deliverables/p3-optimize/synth/macros
set out  ${_soc_root}/deliverables/p3-optimize/synth/chip-top-build

read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty ${_soc_root}/deliverables/p3-optimize/synth/openram/output_vortex_sp_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
    read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}
read_db $out/post_antenna.odb

create_clock -name clk -period 10.0 [get_ports sys_clk]
set_input_delay  2.0 -clock clk [get_ports -filter "direction==input"]
set_output_delay 2.0 -clock clk [get_ports -filter "direction==output"]
set_propagated_clock [all_clocks]
read_spef $out/cpu_soc.spef

puts "================= WORST SETUP PATH ================="
report_checks -path_delay max -format full_clock_expanded -digits 3 \
    -group_count 1 -endpoint_count 1 > $out/sta_worst_path.rpt
puts "================= TOP 30 FAILING ENDPOINTS ================="
report_checks -path_delay max -format end -digits 3 -group_count 30 > $out/sta_top_endpoints.rpt
puts "================= SETUP SUMMARY ================="
report_wns
report_tns
report_worst_slack -max
puts "================= CHECK DESIGN ================="
check_setup -verbose
puts "STA_ANALYSIS_DONE"
