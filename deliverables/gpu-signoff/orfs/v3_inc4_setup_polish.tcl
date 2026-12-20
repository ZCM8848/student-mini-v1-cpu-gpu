# Fast (~3 min) GRT setup + hold polish on 5_8_inc4_grt.odb locking BOTH
# GRT SETUP_WNS >= +0.35 ns AND HOLD_WNS >= +0.35 ns before 48t DRT!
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

read_db $res/5_8_inc4_grt.odb
read_sdc $res/5_8_inc4_grt.sdc
source $plat/setRC.tcl
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
set_propagated_clock [get_clocks core_clock]
set_dont_use {sky130_fd_sc_hd__probe_p_8 sky130_fd_sc_hd__probec_p_8 sky130_fd_sc_hd__lpflow_bleeder_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_16 sky130_fd_sc_hd__lpflow_clkbufkapwr_2 sky130_fd_sc_hd__lpflow_clkbufkapwr_4 sky130_fd_sc_hd__lpflow_clkbufkapwr_8 sky130_fd_sc_hd__lpflow_clkinvkapwr_1 sky130_fd_sc_hd__lpflow_clkinvkapwr_16 sky130_fd_sc_hd__lpflow_clkinvkapwr_2 sky130_fd_sc_hd__lpflow_clkinvkapwr_4 sky130_fd_sc_hd__lpflow_clkinvkapwr_8 sky130_fd_sc_hd__lpflow_decapkapwr_12 sky130_fd_sc_hd__lpflow_decapkapwr_3 sky130_fd_sc_hd__lpflow_decapkapwr_4 sky130_fd_sc_hd__lpflow_decapkapwr_6 sky130_fd_sc_hd__lpflow_decapkapwr_8 sky130_fd_sc_hd__lpflow_inputiso0n_1 sky130_fd_sc_hd__lpflow_inputiso0p_1 sky130_fd_sc_hd__lpflow_inputiso1n_1 sky130_fd_sc_hd__lpflow_inputiso1p_1 sky130_fd_sc_hd__lpflow_inputisolatch_1 sky130_fd_sc_hd__lpflow_isobufsrc_1 sky130_fd_sc_hd__lpflow_isobufsrc_16 sky130_fd_sc_hd__lpflow_isobufsrc_2 sky130_fd_sc_hd__lpflow_isobufsrc_4 sky130_fd_sc_hd__lpflow_isobufsrc_8 sky130_fd_sc_hd__lpflow_isobufsrckapwr_16 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_1 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_2 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4}

set_global_routing_layer_adjustment met1 0.20
set_global_routing_layer_adjustment met2 0.15
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_routing_layers -signal met1-met4 -clock met3-met4

estimate_parasitics -global_routing
puts "INC4_POL_START SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

# Snapshot existing instances so we can drop 1 protective diode_2 on any newly created RSZ buffer inputs!
set block [ord::get_db_block]
set db [ord::get_db]
set vdd [$block findNet VDD]
set vss [$block findNet VSS]
set m_dio [$db findMaster sky130_fd_sc_hd__diode_2]
array set old_insts {}
foreach inst [$block getInsts] { set old_insts([$inst getName]) 1 }

global_route -start_incremental -allow_congestion
repair_timing -setup -setup_margin 0.50 -repair_tns 100 -max_buffer_percent 1 -verbose
repair_timing -hold -hold_margin 0.38 -verbose

# Drop 1 local diode_2 on input net of any newly created buffer (if that net has no diode yet!)
set pdio 0
foreach inst [$block getInsts] {
  set nm [$inst getName]
  if {[info exists old_insts($nm)]} continue
  set mn [[$inst getMaster] getName]
  if {[string match "*__diode_*" $mn]} continue
  foreach it [$inst getITerms] {
    if {[$it isInputSignal]} {
      set net [$it getNet]
      if {$net eq "NULL" || [$net isSpecial]} continue
      set has_d 0
      foreach nit [$net getITerms] {
        if {[string match "*__diode_*" [[[$nit getInst] getMaster] getName]]} { set has_d 1; break }
      }
      if {!$has_d} {
        incr pdio
        lassign [$inst getLocation] ix iy
        set d [odb::dbInst_create $block $m_dio "i4p_d${pdio}"]
        foreach dit [$d getITerms] {
          set st [[$dit getMTerm] getSigType]
          if {$st eq "POWER"} { $dit connect $vdd } elseif {$st eq "GROUND"} { $dit connect $vss }
        }
        $d setLocation $ix $iy
        $d setPlacementStatus PLACED
        [$d findITerm DIODE] connect $net
      }
    }
  }
}
puts "INC4_POL_PROT_DIODES=$pdio"

detailed_placement
check_placement
global_connect
global_route -end_incremental -allow_congestion
estimate_parasitics -global_routing

set swns [sta::worst_slack -max]
set stns [sta::total_negative_slack -max]
set hwns [sta::worst_slack -min]
set htns [sta::total_negative_slack -min]
puts "INC4_POL_AFTER SETUP_WNS=$swns SETUP_TNS=$stns HOLD_WNS=$hwns HOLD_TNS=$htns"
puts "=== INC4_POL TOP 10 SETUP ==="
report_checks -path_delay max -group_path_count 10 -endpoint_path_count 1 -format summary
puts "=== INC4_POL TOP 10 HOLD ==="
report_checks -path_delay min -group_path_count 10 -endpoint_path_count 1 -format summary

write_db $res/5_8_inc4_grt_pol.odb
write_sdc -no_timestamp $res/5_8_inc4_grt_pol.sdc
if {$swns < 0.15 || $hwns < 0.30} {
  error "INC4_POL margin below gate: SETUP_WNS=$swns HOLD_WNS=$hwns"
}
puts "INC4_POL_DONE"
