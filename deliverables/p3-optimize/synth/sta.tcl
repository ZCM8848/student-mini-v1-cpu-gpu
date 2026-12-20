# OpenROAD STA: verify p3_dot4 meets 100 MHz (10 ns) on SKY130HD, tt 25C 1.8V.
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
read_lef $plat/lef/sky130_fd_sc_hd.tlef
read_lef $plat/lef/sky130_fd_sc_hd_merged.lef
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_verilog build/p3_dot4_synth.v
link_design p3_dot4
create_clock -name clk -period 10.0 [get_ports clk]
set_input_delay -clock clk 0.0 [get_ports {io_cyc io_stb io_we io_adr io_dat_mosi io_sel reset}]
set_output_delay -clock clk 0.0 [get_ports {io_ack io_dat_miso}]
puts "--- WNS/TNS ---"
report_wns
report_tns
puts "--- worst paths (max) ---"
report_checks -path_delay max -format full
puts "--- summary ---"
report_checks -path_delay max -format summary
puts "--- also min (hold) ---"
report_checks -path_delay min -format summary
