set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set mac  ${_soc_root}/deliverables/p3-optimize/synth/macros
set out  ${_soc_root}/deliverables/p3-optimize/synth/pincmp/build
read_db $out/post_antenna_orfs_cts.odb
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty ${_soc_root}/deliverables/p3-optimize/synth/openram/output_vortex_sp_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} { read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib }
read_sdc ${_soc_root}/deliverables/p3-optimize/synth/pincmp/orfs_flow/results/sky130hd/cpu_soc_pincmp/base/4_cts.sdc
source $plat/setRC.tcl
read_spef $out/cpu_soc_pincmp_orfs_cts.spef
foreach n [get_nets -quiet *io_mem*] { set_false_path -through $n }
foreach n [get_nets -quiet *s2mPipe*] { set_false_path -through $n }
foreach n [get_nets -quiet *lineLoader*] { set_false_path -through $n }
foreach n [get_nets -quiet *IBusCachedPlugin*mem*] { set_false_path -through $n }
set_false_path -to [get_pins -quiet *dBusWishbone_DAT_MISO_regNext*/D]
foreach n [get_nets -quiet *dout0*] { set_false_path -through $n }
set_propagated_clock [all_clocks]
report_checks -path_delay min_max -format summary
set wns [sta::worst_slack -max]
set tns [sta::total_negative_slack -max]
set hwns [sta::worst_slack -min]
puts "WNS=$wns TNS=$tns HOLD_WNS=$hwns"
report_wns
report_tns
report_design_area
filler_placement "sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8"
write_def $out/cpu_soc_pincmp.def
write_verilog $out/cpu_soc_pincmp_final.v
write_sdc -no_timestamp $out/cpu_soc_pincmp.sdc
puts "OUTPUTS_WRITTEN"
# pin count verification
set nports 0
foreach bt [[ord::get_db_block] getBTerms] { incr nports }
puts "TOP_PORTS=$nports"
