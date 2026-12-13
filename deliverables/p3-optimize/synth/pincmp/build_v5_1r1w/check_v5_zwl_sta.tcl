set repo_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] .. .. .. .. ..]]}]
set orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat $orfs_flow/platforms/sky130hd
set mac  $repo_root/deliverables/p3-optimize/synth/macros
set v5   [file normalize [file dirname [info script]]]
set sram $repo_root/deliverables/gpu-signoff/openram/staged/vortex_sp_32x1024_w4

set_thread_count 32
read_lef $plat/lef/sky130_fd_sc_hd.tlef
read_lef $plat/lef/sky130_fd_sc_hd_merged.lef
read_lef $sram/vortex_sp_32x1024_w4.lef
for {set i 0} {$i < 25} {incr i} {
    read_lef [format "%s/rom_banks/student_mini_cpu_rom_bank_%02d.lef" $mac $i]
}
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty $sram/vortex_sp_32x1024_w4_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
    read_liberty [format "%s/rom_banks/student_mini_cpu_rom_bank_%02d_typ.lib" $mac $i]
}
read_verilog $v5/soc_pincmp_v5_mapped.v
link_design cpu_student_mini_physical_top_asic
read_sdc $v5/constraint.sdc

puts "=== ZWL WORST SLACK & TNS ==="
report_worst_slack -max -digits 3
report_tns -max -digits 3
puts "=== ZWL TOP SETUP PATHS ==="
report_checks -path_delay max -group_count 5 -sort_by_slack -fields {slew cap input_pins nets} -digits 3
puts "=== ZWL DOT4 TO MISO ==="
report_checks -through [get_pins *dot4*/*] -to [get_pins *dBusWishbone_DAT_MISO_regNext*/D] -fields {slew cap input_pins nets} -digits 3
puts "=== ZWL IBUS_COUNT ==="
report_checks -to [get_pins *ibus_count*/D] -fields {slew cap input_pins nets} -digits 3
