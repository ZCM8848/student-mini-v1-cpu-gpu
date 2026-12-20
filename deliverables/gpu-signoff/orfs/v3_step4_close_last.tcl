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

read_db $res/5_1_grt.odb
read_sdc $res/5_1_grt.sdc
source $plat/setRC.tcl
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
set_propagated_clock [get_clocks core_clock]
set_global_routing_layer_adjustment met1 0.15
set_global_routing_layer_adjustment met2 0.15
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_routing_layers -signal met1-met4 -clock met3-met4

set block [ord::get_db_block]
set db [ord::get_db]
set ep_esc {core.g_clusters\[0\].cluster.g_sockets\[0\].socket.g_cores\[0\].core.execute.fpu_unit.g_blocks\[0\].fpu_std.g_fdivsqrt.g_units\[3\].fdiv_sqrt_unit.conv_reg.g_pipe.genblk1.g_no_reset.pipe\[20\]$_DFFE_PP_}
set inst [$block findInst $ep_esc]
if {$inst eq "NULL"} { error "Inst not found: $ep_esc" }
set ck [$inst findITerm CLK]
set old_net [$ck getNet]
lassign [$inst getLocation] ix iy

global_route -start_incremental -allow_congestion

# Insert 1 clkdlybuf4s50_2 + 1 clkdlybuf4s18_1 (+0.83 ns) on this single flop CLK (Q slack is +6.74 ns!)
set m1 [$db findMaster sky130_fd_sc_hd__clkdlybuf4s50_2]
set m2 [$db findMaster sky130_fd_sc_hd__clkdlybuf4s18_1]
set b1 [odb::dbInst_create $block $m1 "v3_last_clkdly_1"]
set b2 [odb::dbInst_create $block $m2 "v3_last_clkdly_2"]
set n1 [odb::dbNet_create $block "v3_last_clkdly_n1"]
set n2 [odb::dbNet_create $block "v3_last_clkdly_n2"]
$n1 setSigType CLOCK
$n2 setSigType CLOCK
foreach b [list $b1 $b2] {
  foreach it [$b getITerms] {
    set st [[$it getMTerm] getSigType]
    if {$st eq "POWER"} { $it connect [$block findNet VDD] } elseif {$st eq "GROUND"} { $it connect [$block findNet VSS] }
  }
  $b setLocation $ix $iy
  $b setPlacementStatus PLACED
}
[$b1 findITerm A] connect $old_net
[$b1 findITerm X] connect $n1
[$b2 findITerm A] connect $n1
[$b2 findITerm X] connect $n2
$ck disconnect
$ck connect $n2

detailed_placement
check_placement
global_route -end_incremental -allow_congestion
estimate_parasitics -global_routing
puts "V3_STEP4A_AFTER_SKEW SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
write_db $res/5_1a_skewed.odb
write_sdc -no_timestamp $res/5_1a_skewed.sdc
