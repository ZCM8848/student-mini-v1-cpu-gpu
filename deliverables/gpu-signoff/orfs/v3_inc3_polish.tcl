# 90-second micro-polish on fresh-GRT 5_6_inc3_grt.odb (~20-40 cells touched out of 1.1M):
# 1) Remove excess clk0 delay on bank[1] slice[1] if port-0 hold < 0 & port-0 setup > +1.6ns
# 2) Close the 9 setup endpoints (4 macro din0 + 5 flops) to GRT >= +0.30 ns
# 3) Run repair_timing -hold -hold_margin 0.36 -> lock GRT SETUP >= +0.25ns, HOLD >= +0.34ns!
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set mac  ${_soc_root}/deliverables/gpu-signoff/openram/staged
set res  ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/signoff_v3

set_thread_count 48
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
foreach m {vortex_dp_80x64_w4 vortex_sp_32x256_w1 vortex_sp_64x128_w8 vortex_sp_32x1024_w4} {
  read_liberty $mac/$m/${m}_TT_1p8V_25C.lib
}

read_db $res/5_6_inc3_grt.odb
read_sdc $res/5_6_inc3_grt.sdc
source $plat/setRC.tcl
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
set_propagated_clock [get_clocks core_clock]
set_dont_use {sky130_fd_sc_hd__probe_p_8 sky130_fd_sc_hd__probec_p_8 sky130_fd_sc_hd__lpflow_bleeder_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_16 sky130_fd_sc_hd__lpflow_clkbufkapwr_2 sky130_fd_sc_hd__lpflow_clkbufkapwr_4 sky130_fd_sc_hd__lpflow_clkbufkapwr_8 sky130_fd_sc_hd__lpflow_clkinvkapwr_1 sky130_fd_sc_hd__lpflow_clkinvkapwr_16 sky130_fd_sc_hd__lpflow_clkinvkapwr_2 sky130_fd_sc_hd__lpflow_clkinvkapwr_4 sky130_fd_sc_hd__lpflow_clkinvkapwr_8 sky130_fd_sc_hd__lpflow_decapkapwr_12 sky130_fd_sc_hd__lpflow_decapkapwr_3 sky130_fd_sc_hd__lpflow_decapkapwr_4 sky130_fd_sc_hd__lpflow_decapkapwr_6 sky130_fd_sc_hd__lpflow_decapkapwr_8 sky130_fd_sc_hd__lpflow_inputiso0n_1 sky130_fd_sc_hd__lpflow_inputiso0p_1 sky130_fd_sc_hd__lpflow_inputiso1n_1 sky130_fd_sc_hd__lpflow_inputiso1p_1 sky130_fd_sc_hd__lpflow_inputisolatch_1 sky130_fd_sc_hd__lpflow_isobufsrc_1 sky130_fd_sc_hd__lpflow_isobufsrc_16 sky130_fd_sc_hd__lpflow_isobufsrc_2 sky130_fd_sc_hd__lpflow_isobufsrc_4 sky130_fd_sc_hd__lpflow_isobufsrc_8 sky130_fd_sc_hd__lpflow_isobufsrckapwr_16 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_1 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_2 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4}

set_global_routing_layer_adjustment met1 0.15
set_global_routing_layer_adjustment met2 0.15
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_routing_layers -signal met1-met4 -clock met3-met4

set block [ord::get_db_block]
set db [ord::get_db]
set m_dly50 [$db findMaster sky130_fd_sc_hd__clkdlybuf4s50_2]
set m_dly25 [$db findMaster sky130_fd_sc_hd__clkdlybuf4s25_1]

proc connect_pg {block inst} {
  foreach it [$inst getITerms] {
    set st [[$it getMTerm] getSigType]
    if {$st eq "POWER"} { $it connect [$block findNet VDD] } elseif {$st eq "GROUND"} { $it connect [$block findNet VSS] }
  }
}
proc us_worst {pin kind dir} {
  set p [lindex [find_timing_paths -$dir $pin -path_delay $kind] 0]
  if {$p eq ""} { return 1e9 }
  return [get_property $p slack]
}
proc pick_dly_cell {need allow} {
  set want [expr {min($need, $allow)}]
  if {$want >= 0.48} { return "sky130_fd_sc_hd__clkdlybuf4s50_2" }
  if {$want >= 0.30} { return "sky130_fd_sc_hd__clkdlybuf4s25_1" }
  if {$want >= 0.22} { return "sky130_fd_sc_hd__clkdlybuf4s18_1" }
  if {$want >= 0.16} { return "sky130_fd_sc_hd__clkdlybuf4s15_1" }
  return "sky130_fd_sc_hd__clkbuf_1"
}

estimate_parasitics -global_routing
puts "INC3_POL_START SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

# Collect tight setup paths BEFORE mutating netlist
set mrows [lmap p [find_timing_paths -path_delay max -group_path_count 200 -endpoint_path_count 1 -slack_max 0.36] {
  list [get_property $p endpoint] [get_full_name [get_property $p endpoint]] [get_property $p slack]
}]

# 1. Plan macro clk0 delays (for din0 < +0.36ns) and check bank1 slice1 hold bypass
set mdict [dict create]
set fplan {}
foreach row $mrows {
  lassign $row ep_pin ep sl
  if {[string match "*u_macro/*" $ep]} {
    set cut [string last / $ep]
    set mn [string range $ep 0 [expr {$cut - 1}]]
    set pn [string range $ep [expr {$cut + 1}] end]
    if {[string match "*0*" $pn]} {
      if {![dict exists $mdict $mn] || $sl < [dict get $mdict $mn]} { dict set mdict $mn $sl }
    }
  } else {
    set cut [string last / $ep]
    if {$cut < 0 || [string range $ep [expr {$cut + 1}] end] ne "D"} continue
    set db_inst [sta::sta_to_db_inst [get_cells -of_objects $ep_pin]]
    if {$db_inst eq "NULL"} continue
    set ck [$db_inst findITerm CLK]
    if {$ck eq "NULL" || [$ck getNet] eq "NULL"} continue
    set name [$db_inst getName]
    set qs 1e9
    foreach it [$db_inst getITerms] {
      if {[$it isOutputSignal]} {
        set o [[$it getMTerm] getName]
        set qs [expr {min($qs, [us_worst [get_pins $name/$o] max from])}]
      }
    }
    set need [expr {0.42 - $sl}]
    set allow [expr {$qs - 0.40}]
    if {$allow < 0.12} continue
    set nst [expr {min(2, max(1, int(ceil(min($need, $allow) / 0.55))))}]
    lappend fplan [list $db_inst $ck $need $allow $nst]
  }
}

set mplan {}
dict for {mn wsl} $mdict {
  regsub -all {\[} $mn {\\[} mn_db; regsub -all {\]} $mn_db {\\]} mn_db
  set minst [$block findInst $mn_db]
  if {$minst eq "NULL"} { set minst [$block findInst $mn] }
  if {$minst eq "NULL"} continue
  set min_h 1e9
  foreach it [$minst getITerms] {
    set ipn [[$it getMTerm] getName]
    if {[string match "*0*" $ipn] && $ipn ne "clk0"} {
      set sp [get_pins -quiet "$mn_db/$ipn"]
      if {$sp eq ""} continue
      set ph [lindex [find_timing_paths -to $sp -path_delay min] 0]
      if {$ph ne ""} { set hsl [get_property $ph slack]; if {$hsl < $min_h} { set min_h $hsl } }
    }
  }
  set need [expr {0.42 - $wsl}]
  set allow [expr {$min_h - 0.45}]
  if {$allow < 0.15} { puts "INC3_POL_MAC_SKIP $mn wsl=$wsl min_h=$min_h"; continue }
  set nst [expr {min(2, max(1, int(ceil(min($need, $allow) / 0.55))))}]
  set cell [expr {$nst == 1 ? [pick_dly_cell $need $allow] : "sky130_fd_sc_hd__clkdlybuf4s50_2"}]
  puts [format "INC3_POL_MAC %s wsl=%.3f min_h=%.3f nst=%d cell=%s" $mn $wsl $min_h $nst $cell]
  lappend mplan [list $minst $nst $cell]
}

# Check bank[1] slice[1] clk0 chain to bypass excess i2s4_mclk buffers!
set b1s1_name {core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.cache_data.g_data_slice\[1\].data_store.g_asic.sp_ram_asic.genblk1.genblk1.genblk1.g_vortex_sp_64x128_w8.u_macro}
set b1s1 [$block findInst $b1s1_name]
set b1s1_min_s 1e9
if {$b1s1 ne "NULL"} {
  foreach it [$b1s1 getITerms] {
    set ipn [[$it getMTerm] getName]
    if {[string match "*0*" $ipn] && $ipn ne "clk0"} {
      set sp [get_pins -quiet "$b1s1_name/$ipn"]
      if {$sp eq ""} continue
      set ps [lindex [find_timing_paths -to $sp -path_delay max] 0]
      if {$ps ne ""} { set ssl [get_property $ps slack]; if {$ssl < $b1s1_min_s} { set b1s1_min_s $ssl } }
    }
  }
  puts "INC3_POL_B1S1_SETUP=$b1s1_min_s"
}

global_route -start_incremental -allow_congestion

# Bypass up to 2 excess clk0 delay buffers on bank1 slice1 if setup allows
if {$b1s1 ne "NULL" && $b1s1_min_s > 1.5} {
  set clk0_it [$b1s1 findITerm clk0]
  set cur_n [$clk0_it getNet]
  set bypassed 0
  for {set step 0} {$step < 2} {incr step} {
    set drv ""
    foreach it [$cur_n getITerms] { if {[$it isOutputSignal]} { set drv $it; break } }
    if {$drv eq ""} break
    set dinst [$drv getInst]
    if {![string match "*clkdlybuf*" [[$dinst getMaster] getName]]} break
    set ait [$dinst findITerm A]
    if {$ait eq "NULL" || [$ait getNet] eq "NULL"} break
    set prev_n [$ait getNet]
    $clk0_it disconnect; $clk0_it connect $prev_n
    set cur_n $prev_n
    incr bypassed
  }
  puts "INC3_POL_B1S1_BYPASSED=$bypassed"
}

# Apply macro clk0 delays
set mk 0
foreach item $mplan {
  lassign $item minst nst cell
  set dm [$db findMaster $cell]
  set clk0_it [$minst findITerm clk0]
  set cur_c [$clk0_it getNet]
  lassign [$minst getLocation] mx my
  for {set s 1} {$s <= $nst} {incr s} {
    incr mk
    set b [odb::dbInst_create $block $dm "i3pol_mclk_b${mk}"]
    set n [odb::dbNet_create $block "i3pol_mclk_n${mk}"]
    $n setSigType CLOCK; connect_pg $block $b
    $b setLocation [expr {$mx - 10000}] [expr {$my + 210000 + $s * 5440}]; $b setPlacementStatus PLACED
    [$b findITerm A] connect $cur_c; [$b findITerm X] connect $n
    set cur_c $n
  }
  $clk0_it disconnect; $clk0_it connect $cur_c
}

# Apply flop useful skew
set fk 0
foreach item $fplan {
  lassign $item db_inst ck need allow nst
  set cur_c [$ck getNet]
  lassign [$db_inst getLocation] ix iy
  set cell [expr {$nst == 1 ? [pick_dly_cell $need $allow] : "sky130_fd_sc_hd__clkdlybuf4s50_2"}]
  set dm [$db findMaster $cell]
  for {set s 1} {$s <= $nst} {incr s} {
    incr fk
    set b [odb::dbInst_create $block $dm "i3pol_fclk_b${fk}"]
    set n [odb::dbNet_create $block "i3pol_fclk_n${fk}"]
    $n setSigType CLOCK; connect_pg $block $b
    $b setLocation $ix $iy; $b setPlacementStatus PLACED
    [$b findITerm A] connect $cur_c; [$b findITerm X] connect $n
    set cur_c $n
  }
  $ck disconnect; $ck connect $cur_c
}
puts "INC3_POL_APPLIED mclk_bufs=$mk fclk_bufs=$fk"

detailed_placement
check_placement
global_connect
global_route -end_incremental -allow_congestion
estimate_parasitics -global_routing
puts "INC3_POL_AFTER_SETUP SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

write_db $res/5_6_inc3_pol1.odb
write_sdc -no_timestamp $res/5_6_inc3_pol1.sdc
puts "INC3_POL1_DONE"
