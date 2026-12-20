# 35-second final polish on 5_4_lean_locked.odb:
# Add clkdlybuf4s25_1 (+0.32ns) to bank[0] slice[5]/clk0 and bank[0] slice[6]/clk0
# (checking clk0 min hold > 1.0 ns first!) -> GRT SETUP_WNS >= +0.30 ns, HOLD_WNS >= +0.38 ns!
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

read_db $res/5_4_lean_locked.odb
read_sdc $res/5_4_lean_locked.sdc
source $plat/setRC.tcl
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
set_propagated_clock [get_clocks core_clock]
set_global_routing_layer_adjustment met1 0.15
set_global_routing_layer_adjustment met2 0.15
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_routing_layers -signal met1-met4 -clock met3-met4

estimate_parasitics -global_routing
set block [ord::get_db_block]
set db [ord::get_db]
set dbu [$block getDbUnitsPerMicron]
set dly25 [$db findMaster sky130_fd_sc_hd__clkdlybuf4s25_1]

proc connect_pg {block inst} {
  foreach it [$inst getITerms] {
    set st [[$it getMTerm] getSigType]
    if {$st eq "POWER"} { $it connect [$block findNet VDD] } elseif {$st eq "GROUND"} { $it connect [$block findNet VSS] }
  }
}

set targets [list \
  {core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[0\].bank.cache_data.g_data_slice\[5\].data_store.g_asic.sp_ram_asic.genblk1.genblk1.genblk1.g_vortex_sp_64x128_w8.u_macro} \
  {core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[0\].bank.cache_data.g_data_slice\[6\].data_store.g_asic.sp_ram_asic.genblk1.genblk1.genblk1.g_vortex_sp_64x128_w8.u_macro}]

set plan {}
foreach mn $targets {
  set minst [$block findInst $mn]
  if {$minst eq "NULL"} { error "Macro not found: $mn" }
  set min_h 1e9
  foreach it [$minst getITerms] {
    set ipn [[$it getMTerm] getName]
    if {[string match "*0*" $ipn] && $ipn ne "clk0"} {
      set sp [get_pins -quiet "$mn/$ipn"]
      if {$sp eq ""} continue
      set ph [lindex [find_timing_paths -to $sp -path_delay min] 0]
      if {$ph ne ""} {
        set hsl [get_property $ph slack]
        if {$hsl < $min_h} { set min_h $hsl }
      }
    }
  }
  puts "LEAN_S5_CHECK $mn min_h=$min_h"
  if {$min_h < 1.0} { error "Insufficient hold margin on $mn: $min_h" }
  lappend plan $minst
}

global_route -start_incremental -allow_congestion
set k 0
foreach minst $plan {
  incr k
  set clk0_it [$minst findITerm clk0]
  set old_c [$clk0_it getNet]
  lassign [$minst getLocation] mx my
  set bx [expr {$mx - 10000}]
  set by [expr {$my + 200000}]
  if {$bx >= [expr {1350 * $dbu}] && $bx <= [expr {3200 * $dbu}] && $by >= [expr {880 * $dbu}] && $by <= [expr {1155 * $dbu}]} {
    set by [expr {860 * $dbu}]
  }
  set b [odb::dbInst_create $block $dly25 "ls5_b0clk_b${k}"]
  set n [odb::dbNet_create $block "ls5_b0clk_n${k}"]
  $n setSigType CLOCK
  connect_pg $block $b; $b setLocation $bx $by; $b setPlacementStatus PLACED
  [$b findITerm A] connect $old_c
  [$b findITerm X] connect $n
  $clk0_it disconnect
  $clk0_it connect $n
}
detailed_placement
check_placement
global_connect
global_route -end_incremental -allow_congestion
estimate_parasitics -global_routing

set swns [sta::worst_slack -max]
set stns [sta::total_negative_slack -max]
set hwns [sta::worst_slack -min]
set htns [sta::total_negative_slack -min]
puts "LEAN_S5_FINAL SETUP_WNS=$swns SETUP_TNS=$stns HOLD_WNS=$hwns HOLD_TNS=$htns"
write_db $res/5_4_lean_locked.odb
write_sdc -no_timestamp $res/5_4_lean_locked.sdc
if {$swns < 0.28 || $hwns < 0.35} { error "LEAN_S5 margin check failed: setup=$swns hold=$hwns" }
puts "LEAN_S5_READY_FOR_DRT"
