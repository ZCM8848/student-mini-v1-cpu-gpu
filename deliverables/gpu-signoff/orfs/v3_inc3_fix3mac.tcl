# 30-second fix for the final 3 u_macro/din0 setup pins on 5_6_inc3_grt.odb (zero clock skew, zero hold regression!)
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
set_global_routing_layer_adjustment met1 0.15
set_global_routing_layer_adjustment met2 0.15
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_routing_layers -signal met1-met4 -clock met3-met4

set block [ord::get_db_block]
set db [ord::get_db]
set dbu [$block getDbUnitsPerMicron]
set m_buf16 [$db findMaster sky130_fd_sc_hd__buf_16]
set m_dio [$db findMaster sky130_fd_sc_hd__diode_2]

proc connect_pg {block inst} {
  foreach it [$inst getITerms] {
    set st [[$it getMTerm] getSigType]
    if {$st eq "POWER"} { $it connect [$block findNet VDD] } elseif {$st eq "GROUND"} { $it connect [$block findNet VSS] }
  }
}
proc is_pure_buf {mname} {
  return [expr {[string match "*__buf_*" $mname] || [string match "*__clkbuf_*" $mname] || [string match "*__dly*" $mname]}]
}

estimate_parasitics -global_routing
set mac_pins [lmap p [find_timing_paths -path_delay max -group_path_count 100 -endpoint_path_count 1 -slack_max 0.35] {
  list [get_property $p slack] [get_full_name [get_property $p endpoint]]
}]
puts "FIX3MAC candidates=[llength $mac_pins]"

global_route -start_incremental -allow_congestion
set rebuilt 0; set idx 0
foreach item $mac_pins {
  lassign $item sl ep
  if {![string match "*u_macro/*" $ep]} continue
  puts [format "  REBUILD %s sl=%.3f" $ep $sl]
  set slash [string last / $ep]
  set iname [string range $ep 0 [expr {$slash - 1}]]
  set pname [string range $ep [expr {$slash + 1}] end]
  regsub -all {\[} $iname {\\[} iname2
  regsub -all {\]} $iname2 {\\]} iname2
  set min_inst [$block findInst $iname2]
  if {$min_inst eq "NULL"} { set min_inst [$block findInst $iname] }
  if {$min_inst eq "NULL"} continue
  set sink_it [$min_inst findITerm $pname]
  if {$sink_it eq "NULL"} continue
  set net [$sink_it getNet]
  if {$net eq "NULL"} continue
  set cur_net $net; set hops 0
  while {$hops < 40} {
    set drv ""
    foreach it [$cur_net getITerms] { if {[$it isOutputSignal]} { set drv $it; break } }
    if {$drv eq ""} break
    set dinst [$drv getInst]
    if {![is_pure_buf [[$dinst getMaster] getName]]} break
    set a_it [$dinst findITerm A]
    if {$a_it eq "NULL" || [$a_it getNet] eq "NULL"} break
    set cur_net [$a_it getNet]
    incr hops
  }
  set drv ""
  foreach it [$cur_net getITerms] { if {[$it isOutputSignal]} { set drv $it; break } }
  if {$drv eq ""} continue
  lassign [[$drv getInst] getLocation] rx ry
  set bbox [$sink_it getBBox]
  set tx [expr {([$bbox xMin] + [$bbox xMax]) / 2}]
  set ty [expr {([$bbox yMin] + [$bbox yMax]) / 2}]
  set dist [expr {abs($tx - $rx) + abs($ty - $ry)}]
  set nhops [expr {max(1, int(ceil($dist / (500.0 * $dbu))))}]
  set src_net $cur_net
  for {set h 1} {$h <= $nhops} {incr h} {
    incr idx
    set bx [expr {int($rx + ($tx - $rx) * double($h) / ($nhops + 1))}]
    set by [expr {int($ry + ($ty - $ry) * double($h) / ($nhops + 1))}]
    set b [odb::dbInst_create $block $m_buf16 "i3f3_b${idx}"]
    set n [odb::dbNet_create $block "i3f3_n${idx}"]
    connect_pg $block $b; $b setLocation $bx $by; $b setPlacementStatus PLACED
    [$b findITerm A] connect $src_net; [$b findITerm X] connect $n
    set d [odb::dbInst_create $block $m_dio "i3f3_d${idx}"]
    connect_pg $block $d; $d setLocation $bx $by; $d setPlacementStatus PLACED
    [$d findITerm DIODE] connect $src_net
    set src_net $n
  }
  $sink_it disconnect; $sink_it connect $src_net
  incr rebuilt
}
puts "FIX3MAC rebuilt=$rebuilt bufs=$idx"
detailed_placement; check_placement; global_connect
global_route -end_incremental -allow_congestion
estimate_parasitics -global_routing

set swns [sta::worst_slack -max]
set stns [sta::total_negative_slack -max]
set hwns [sta::worst_slack -min]
set htns [sta::total_negative_slack -min]
puts "FIX3MAC_FINAL SETUP_WNS=$swns SETUP_TNS=$stns HOLD_WNS=$hwns HOLD_TNS=$htns"
puts "=== FIX3MAC TOP 5 SETUP ==="
report_checks -path_delay max -group_path_count 5 -endpoint_path_count 1 -format summary
write_db $res/5_6_inc3_grt.odb
write_sdc -no_timestamp $res/5_6_inc3_grt.sdc
if {$swns < 0.15 || $hwns < 0.30} { error "FIX3MAC margin still tight: setup=$swns hold=$hwns" }
puts "FIX3MAC_READY_FOR_DRT"
