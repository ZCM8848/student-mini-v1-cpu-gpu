# Signoff v5 1R1W Closed-Loop CPU SoC Backend (ORFS/OpenROAD):
# - Native 1R1W vortex_sp_32x1024_w4 (fixes historical v4 1RW wrapper simultaneous R+W failure)
# - Includes student_mini_native_dma_bridge + dma_bytes CSR (hardware BUS_ERROR on fault)
# - Clean SDC (10ns / 100MHz, 0 false paths), rc_calibrated.tcl, Baseline macro + pin coords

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

file mkdir $build_dir
set_thread_count 10

# 1. LEF + Liberty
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

# 2. Design + SDC
read_verilog $build_dir/soc_pincmp_v5_mapped.v
link_design cpu_student_mini_physical_top_asic
read_sdc $clean_sdc

# Verify macros + pins
set block [ord::get_db_block]
set nsram 0; set nrom 0
foreach inst [$block getInsts] {
  set m [[$inst getMaster] getName]
  if {$m eq "vortex_sp_32x1024_w4"} { incr nsram }
  if {[string match "student_mini_cpu_rom_bank_*" $m]} { incr nrom }
}
puts "V5_MACRO_COUNT sram=$nsram rom=$nrom total=[expr {$nsram + $nrom}]"
if {$nsram != 12 || $nrom != 25} { error "FATAL: expected 12 SRAM + 25 ROM macros" }

# Don't-use cells matching sky130hd platform + signoff_v4_qclk.tcl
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

# 3. Floorplan + tracks + RC
initialize_floorplan -die_area {0 0 5200 4600} -core_area {20 20 5180 4580} -site unithd
source $plat/make_tracks.tcl
source $plat/setRC.tcl
source $rccal_tcl

# 4. Macro placement (Baseline macro-placement.tcl coordinates)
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

cut_rows -halo_width_x 10 -halo_width_y 10
tapcell -distance 14 -tapcell_master sky130_fd_sc_hd__tapvpwrvgnd_1

# 5. Pin placement + OpenRAM vccd1/vssd1 binding + PDN
source $pin_tcl
add_global_connection -net {VDD} -inst_pattern {.*} -pin_pattern {^vccd1$} -power
add_global_connection -net {VSS} -inst_pattern {.*} -pin_pattern {^vssd1$} -ground
source $plat/pdn.tcl
pdngen

# 6. Global + Detailed Placement
source $rccal_tcl
global_placement -density 0.30 -routability_driven -timing_driven
detailed_placement

# 7. CTS
set_routing_layers -signal met1-met5 -clock met3-met5
source $rccal_tcl
clock_tree_synthesis \
  -root_buf sky130_fd_sc_hd__clkbuf_16 \
  -buf_list {sky130_fd_sc_hd__clkbuf_1 sky130_fd_sc_hd__clkbuf_2 sky130_fd_sc_hd__clkbuf_4 sky130_fd_sc_hd__clkbuf_8 sky130_fd_sc_hd__clkbuf_16} \
  -sink_clustering_enable
set_propagated_clock [all_clocks]
detailed_placement

# 8. Repair design & timing
estimate_parasitics -placement
repair_design
detailed_placement
repair_timing -setup -verbose
repair_timing -hold -verbose
detailed_placement
write_db $build_dir/pre_route_v5.odb

# 9. Global & Detailed Route + Antenna Repair Loop
set_routing_layers -signal met1-met5 -clock met1-met5
set_global_routing_layer_adjustment met1-met5 0.2
pin_access
global_route -congestion_iterations 100 -congestion_report_file $build_dir/congestion_v5.rpt
detailed_route -output_drc $build_dir/drc_v5.rpt -droute_end_iter 64 -verbose 1

set ant [check_antennas -report_file $build_dir/antenna_v5.rpt]
puts "V5_POST_DRT_ANTENNA=$ant"
for {set r 1} {$r <= 4 && $ant != 0} {incr r} {
  repair_antennas sky130_fd_sc_hd__diode_2
  detailed_route -output_drc $build_dir/drc_v5.rpt -droute_end_iter 64 -verbose 1
  set ant [check_antennas -report_file $build_dir/antenna_v5.rpt]
  puts "V5_ANT_ROUND_${r}=$ant"
}

# 10. Post-route GRT parasitic timing check & repair if needed
estimate_parasitics -global_routing
set swns [sta::worst_slack -max]
set hwns [sta::worst_slack -min]
puts "V5_POST_ROUTE_EST SETUP_WNS=$swns HOLD_WNS=$hwns"
if {$swns < 0.0 || $hwns < 0.0} {
  if {$swns < 0.0} { repair_timing -setup -verbose }
  if {$hwns < 0.0} { repair_timing -hold -verbose }
  detailed_placement
  global_route -congestion_iterations 100
  detailed_route -output_drc $build_dir/drc_v5.rpt -droute_end_iter 64 -verbose 1
  set ant [check_antennas -report_file $build_dir/antenna_v5.rpt]
  for {set r 1} {$r <= 4 && $ant != 0} {incr r} {
    repair_antennas sky130_fd_sc_hd__diode_2
    detailed_route -output_drc $build_dir/drc_v5.rpt -droute_end_iter 64 -verbose 1
    set ant [check_antennas -report_file $build_dir/antenna_v5.rpt]
  }
}

# 11. Fillers + PDN check + clean pre-RCX ODB
filler_placement {sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8}
check_placement
global_connect
set final_ant [check_antennas -report_file $build_dir/antenna_v5_final.rpt]
foreach net {VDD VSS} {
  check_power_grid -net $net
  puts "V5_PDN_$net PASS"
}

write_db $build_dir/post_signoff_v5.odb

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
write_verilog -remove_cells $phys_cells $build_dir/cpu_soc_pincmp_v5_final.v
write_def $build_dir/cpu_soc_pincmp_v5.def
write_sdc -no_timestamp $build_dir/cpu_soc_pincmp_v5.sdc

# 12. OpenRCX SPEF extraction + Signoff STA
define_process_corner -ext_model_index 0 X
set_extraction_rules_file $plat/rcx_patterns.rules
extract_parasitics
write_spef $build_dir/cpu_soc_pincmp_v5.spef
read_spef $build_dir/cpu_soc_pincmp_v5.spef

set swns [sta::worst_slack -max]
set stns [sta::total_negative_slack -max]
set hwns [sta::worst_slack -min]
set htns [sta::total_negative_slack -min]
puts "V5_FINAL_STA SETUP_WNS=$swns SETUP_TNS=$stns HOLD_WNS=$hwns HOLD_TNS=$htns FINAL_ANT=$final_ant"
report_design_area
report_cell_usage
puts "=== TOP 10 SETUP ==="
report_checks -path_delay max -group_path_count 10 -endpoint_path_count 1 -format summary
puts "=== TOP 10 HOLD ==="
report_checks -path_delay min -group_path_count 10 -endpoint_path_count 1 -format summary
puts "=== WORST SETUP ==="
report_checks -path_delay max -fields {slew cap input_pins} -digits 3
puts "=== WORST HOLD ==="
report_checks -path_delay min -fields {slew cap input_pins} -digits 3
puts "V5_SIGNOFF_COMPLETE"
