# Signoff v5 1R1W Stage 1: Floorplan -> PDN -> Placement -> CTS -> Timing Repair -> Global Route (64 threads)
set repo_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] .. .. .. .. ..]]}]
set orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat      $orfs_flow/platforms/sky130hd
set p3_dir    $repo_root/deliverables/p3-optimize
set mac       $p3_dir/synth/macros
set sram_dir  $repo_root/deliverables/gpu-signoff/openram/staged/vortex_sp_32x1024_w4
set build_dir [file normalize [file dirname [info script]]]
set clean_sdc $build_dir/constraint.sdc
set pin_tcl   $p3_dir/synth/pincmp/pin_placement.tcl
set rccal_tcl $repo_root/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl

set_thread_count 64

read_lef $plat/lef/sky130_fd_sc_hd.tlef
read_lef $plat/lef/sky130_fd_sc_hd_merged.lef
read_lef $sram_dir/vortex_sp_32x1024_w4.lef
for {set i 0} {$i < 25} {incr i} {
  read_lef $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i].lef
}

read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty $sram_dir/vortex_sp_32x1024_w4_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
  read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}

read_verilog $build_dir/soc_pincmp_v5_mapped.v
link_design cpu_student_mini_physical_top_asic
read_sdc $clean_sdc

set block [ord::get_db_block]
set nsram 0; set nrom 0
foreach inst [$block getInsts] {
  set m [[$inst getMaster] getName]
  if {$m eq "vortex_sp_32x1024_w4"} { incr nsram }
  if {[string match "student_mini_cpu_rom_bank_*" $m]} { incr nrom }
}
puts "V5_MACRO_COUNT sram=$nsram rom=$nrom"
if {$nsram != 12 || $nrom != 25} { error "FATAL: expected 12 SRAM + 25 ROM macros" }

set_dont_use {
  sky130_fd_sc_hd__probe_p_8 sky130_fd_sc_hd__probec_p_8
  sky130_fd_sc_hd__lpflow_bleeder_1
  sky130_fd_sc_hd__lpflow_clkbufkapwr_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_2
  sky130_fd_sc_hd__lpflow_clkbufkapwr_4 sky130_fd_sc_hd__lpflow_clkbufkapwr_8
  sky130_fd_sc_hd__lpflow_clkbufkapwr_16
  sky130_fd_sc_hd__lpflow_clkinvkapwr_1 sky130_fd_sc_hd__lpflow_clkinvkapwr_2
  sky130_fd_sc_hd__lpflow_clkinvkapwr_4 sky130_fd_sc_hd__lpflow_clkinvkapwr_8
  sky130_fd_sc_hd__lpflow_clkinvkapwr_16
  sky130_fd_sc_hd__lpflow_decapkapwr_3 sky130_fd_sc_hd__lpflow_decapkapwr_4
  sky130_fd_sc_hd__lpflow_decapkapwr_6 sky130_fd_sc_hd__lpflow_decapkapwr_8
  sky130_fd_sc_hd__lpflow_decapkapwr_12
  sky130_fd_sc_hd__lpflow_inputiso0n_1 sky130_fd_sc_hd__lpflow_inputiso0p_1
  sky130_fd_sc_hd__lpflow_inputiso1n_1 sky130_fd_sc_hd__lpflow_inputiso1p_1
  sky130_fd_sc_hd__lpflow_inputisolatch_1
  sky130_fd_sc_hd__lpflow_isobufsrc_1 sky130_fd_sc_hd__lpflow_isobufsrc_2
  sky130_fd_sc_hd__lpflow_isobufsrc_4 sky130_fd_sc_hd__lpflow_isobufsrc_8
  sky130_fd_sc_hd__lpflow_isobufsrc_16 sky130_fd_sc_hd__lpflow_isobufsrckapwr_16
  sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_4
  sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_1
  sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_2
  sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4
}

initialize_floorplan -die_area {0 0 5200 4600} -core_area {20 20 5180 4580} -site unithd
source $plat/make_tracks.tcl
source $plat/setRC.tcl
source $rccal_tcl

place_macro -macro_name {sram_0_0} -location {185.37 469.76} -orientation R0 -exact
place_macro -macro_name {sram_0_1} -location {1029.93 469.76} -orientation R0 -exact
place_macro -macro_name {data_mem_quad0} -location {1874.49 469.76} -orientation R0 -exact
place_macro -macro_name {data_mem_quad1} -location {2734.69 469.76} -orientation R0 -exact
place_macro -macro_name {data_mem_quad2} -location {3579.25 469.76} -orientation R0 -exact
place_macro -macro_name {data_mem_quad3} -location {4423.81 469.76} -orientation R0 -exact

place_macro -macro_name {VexRiscv.IBusCachedPlugin_cache.banks_0} -location {185.37 3519.56} -orientation MX -exact
place_macro -macro_name {VexRiscv.IBusCachedPlugin_cache.ways_0_tags} -location {1029.93 3519.56} -orientation MX -exact
place_macro -macro_name {VexRiscv.RegFilePlugin_regFile_0} -location {1874.49 3519.56} -orientation MX -exact
place_macro -macro_name {VexRiscv.RegFilePlugin_regFile_1} -location {2734.69 3519.56} -orientation MX -exact
place_macro -macro_name {VexRiscv.dataCache_1.ways_0_data_merged} -location {3579.25 3519.56} -orientation MX -exact
place_macro -macro_name {VexRiscv.dataCache_1.ways_0_tags} -location {4423.81 3519.56} -orientation MX -exact

set rom_x {400.00 790.00 1180.00 1570.00 1960.00}
set rom_y {1481.00 1871.00 2261.00 2651.00 3041.00}
for {set i 0} {$i < 25} {incr i} {
  place_macro -macro_name bank_[format %02d $i] \
    -location [list [lindex $rom_x [expr {$i % 5}]] [lindex $rom_y [expr {$i / 5}]]] \
    -orientation R0 -exact
}
foreach inst [$block getInsts] {
  set m [[$inst getMaster] getName]
  if {$m eq "vortex_sp_32x1024_w4" || [string match "student_mini_cpu_rom_bank_*" $m]} {
    $inst setPlacementStatus FIRM
  }
}

cut_rows -halo_width_x 35 -halo_width_y 35
tapcell -distance 14 -tapcell_master sky130_fd_sc_hd__tapvpwrvgnd_1

source $pin_tcl
add_global_connection -net {VDD} -inst_pattern {.*} -pin_pattern {^vccd1$} -power
add_global_connection -net {VSS} -inst_pattern {.*} -pin_pattern {^vssd1$} -ground
source $plat/pdn.tcl
pdngen

source $rccal_tcl
global_placement -density 0.30 -routability_driven -timing_driven
detailed_placement

set_routing_layers -signal met1-met5 -clock met3-met5
estimate_parasitics -placement
repair_design -verbose
estimate_parasitics -placement
repair_timing -setup -skip_last_gasp -verbose
detailed_placement

repair_clock_inverters
source $rccal_tcl
clock_tree_synthesis \
  -root_buf sky130_fd_sc_hd__clkbuf_16 \
  -buf_list {sky130_fd_sc_hd__clkbuf_16} \
  -sink_clustering_enable \
  -repair_clock_nets
set_propagated_clock [all_clocks]
detailed_placement

estimate_parasitics -placement
repair_timing -setup -setup_margin 0.15 -skip_last_gasp -match_cell_footprint -verbose
repair_timing -hold -hold_margin 0.08 -verbose
detailed_placement
write_db $build_dir/4_1_cts_v5.odb

set_global_routing_layer_adjustment met1-met5 0.2
set_routing_layers -signal met1-met5 -clock met3-met5
global_route -congestion_iterations 100 -allow_congestion -verbose
estimate_parasitics -global_routing
repair_timing -setup -setup_margin 0.15 -skip_last_gasp -skip_buffer_removal -skip_gate_cloning -verbose
repair_timing -hold -hold_margin 0.08 -verbose
detailed_placement
global_route -congestion_iterations 100 -allow_congestion -verbose
estimate_parasitics -global_routing

write_db $build_dir/5_1_grt_v5.odb
write_sdc -no_timestamp $build_dir/5_1_grt_v5.sdc

set swns [sta::worst_slack -max]
set stns [sta::total_negative_slack -max]
set hwns [sta::worst_slack -min]
set htns [sta::total_negative_slack -min]
puts "V5_STAGE1_STA SETUP_WNS=$swns SETUP_TNS=$stns HOLD_WNS=$hwns HOLD_TNS=$htns"
puts "=== STAGE1 TOP 15 SETUP ==="
report_checks -path_delay max -group_path_count 15 -endpoint_path_count 1 -format summary
puts "=== STAGE1 TOP 10 HOLD ==="
report_checks -path_delay min -group_path_count 10 -endpoint_path_count 1 -format summary
puts "=== STAGE1 DOT4 SETUP ==="
catch { report_checks -path_delay max -from [get_cells *dot4*] -group_path_count 5 -format summary }
catch { report_checks -path_delay max -to   [get_cells *dot4*] -group_path_count 5 -format summary }
puts "=== STAGE1 OUTPUT SETUP ==="
report_checks -path_delay max -to [all_outputs] -group_path_count 8 -format summary
puts "V5_STAGE1_COMPLETE"
