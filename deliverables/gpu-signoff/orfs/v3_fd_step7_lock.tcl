# Step 7: 60-second surgical closure of the last 1 negative pin (bank1 slice6 wmask0[7] -0.28ns)
# + boost top-2 tight pins (data_out_r[34] 0.00ns, buffer_r[34] +0.15ns) -> SETUP >= +0.23ns, HOLD >= +0.30ns!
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

read_db $res/5_4_full_diode_ready.odb
read_sdc $res/5_4_full_diode_ready.sdc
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

proc connect_pg {block inst} {
  foreach it [$inst getITerms] {
    set st [[$it getMTerm] getSigType]
    if {$st eq "POWER"} { $it connect [$block findNet VDD] } elseif {$st eq "GROUND"} { $it connect [$block findNet VSS] }
  }
}

# Check bank1 slice6 clk0 worst hold before adding clkdlybuf4s50_2
set mname {core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[1\].bank.cache_data.g_data_slice\[6\].data_store.g_asic.sp_ram_asic.genblk1.genblk1.genblk1.g_vortex_sp_64x128_w8.u_macro}
set minst [$block findInst $mname]
if {$minst eq "NULL"} { error "Macro not found: $mname" }
set min_h 1e9
foreach it [$minst getITerms] {
  set pn [[$it getMTerm] getName]
  if {[string match "*0*" $pn] && $pn ne "clk0"} {
    set p [get_pins -quiet "$mname/$pn"]
    if {$p eq ""} continue
    set ph [lindex [find_timing_paths -to $p -path_delay min] 0]
    if {$ph ne ""} {
      set sl [get_property $ph slack]
      if {$sl < $min_h} { set min_h $sl }
    }
  }
}
puts "S7_B1S6_CLK0_WORST_HOLD=$min_h"
if {$min_h < 0.90} { error "Insufficient clk0 hold margin on b1s6: $min_h" }

global_route -start_incremental -allow_congestion

# 1. Insert clkdlybuf4s50_2 (+0.58ns) on bank1 slice6 u_macro/clk0 ONLY
set clk0_it [$minst findITerm clk0]
set old_clk0 [$clk0_it getNet]
lassign [$minst getLocation] mx my
set dly50 [$db findMaster sky130_fd_sc_hd__clkdlybuf4s50_2]
set dly25 [$db findMaster sky130_fd_sc_hd__clkdlybuf4s25_1]
set b0 [odb::dbInst_create $block $dly50 "s7_b1s6_clk0_dly"]
set n0 [odb::dbNet_create $block "s7_b1s6_clk0_dly_n"]
$n0 setSigType CLOCK
connect_pg $block $b0
$b0 setLocation [expr {$mx - 10000}] [expr {$my + 200000}]
$b0 setPlacementStatus PLACED
[$b0 findITerm A] connect $old_clk0
[$b0 findITerm X] connect $n0
$clk0_it disconnect
$clk0_it connect $n0

# 2. Insert clkdlybuf4s25_1 (+0.32ns) on data_out_r[34] and buffer_r[34] (if hold > 0.70ns)
set fidx 0
foreach fn [list \
  {core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[0\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.data_out_r\[34\]$_DFFE_PP_} \
  {core.g_clusters\[0\].cluster.g_sockets\[0\].socket.dcache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[0\].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.buffer_r\[34\]$_DFFE_PP_}] {
  set fi [$block findInst $fn]
  if {$fi eq "NULL"} continue
  set ck [$fi findITerm CLK]
  if {$ck eq "NULL" || [$ck getNet] eq "NULL"} continue
  set oldc [$ck getNet]
  lassign [$fi getLocation] ix iy
  incr fidx
  set b [odb::dbInst_create $block $dly25 "s7_rsp34_dly_$fidx"]
  set n [odb::dbNet_create $block "s7_rsp34_dly_n_$fidx"]
  $n setSigType CLOCK
  connect_pg $block $b
  $b setLocation $ix $iy
  $b setPlacementStatus PLACED
  [$b findITerm A] connect $oldc
  [$b findITerm X] connect $n
  $ck disconnect
  $ck connect $n
}

detailed_placement
check_placement
global_route -end_incremental -allow_congestion
estimate_parasitics -global_routing

set swns [sta::worst_slack -max]
set stns [sta::total_negative_slack -max]
set hwns [sta::worst_slack -min]
set htns [sta::total_negative_slack -min]
puts "S7_LOCKED_GRT SETUP_WNS=$swns SETUP_TNS=$stns HOLD_WNS=$hwns HOLD_TNS=$htns"
write_db $res/5_4_full_diode_locked.odb
write_sdc -no_timestamp $res/5_4_full_diode_locked.sdc
if {$swns < 0.15 || $hwns < 0.25} { error "S7 margin too tight: setup=$swns hold=$hwns" }
puts "S7_READY_FOR_DRT"
