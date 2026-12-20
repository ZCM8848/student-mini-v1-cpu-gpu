# Full route from 4_cts.odb: multi-stage repair + antenna BEFORE DRT (no ECO needed)
# Key: repair_timing + repair_antennas BEFORE detailed_route -> DRT computes fresh
# pin access for ALL cells (including buffers + diodes) -> no stale AP crashes
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set mac  ${_soc_root}/deliverables/p3-optimize/synth/macros
set out  ${_soc_root}/deliverables/p3-optimize/synth/orfs_run/results/sky130hd/cpu_soc/base
set_thread_count 64

read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty ${_soc_root}/deliverables/p3-optimize/synth/openram/output_vortex_sp_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
    read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}
read_db $out/4_cts.odb
set block [ord::get_db_block]
source $plat/setRC.tcl
read_sdc $out/4_cts.sdc
set_propagated_clock [all_clocks]

# Stage 1: placement-based repair
estimate_parasitics -placement
repair_timing -setup -setup_margin 0.3 -verbose
repair_timing -hold -hold_margin 0.05
detailed_placement
puts "=== AFTER STAGE1 REPAIR (placement) ==="
report_wns
report_tns

# Stage 2: GRT + GRT-based repair
set_global_routing_layer_adjustment met1-met5 0.0
set_routing_layers -signal met1-met5 -clock met1-met5
pin_access
global_route -congestion_iterations 100 -congestion_report_file $out/v4_congestion.rpt

# GRT-based repair (more accurate parasitics than placement)
estimate_parasitics -global_routing
repair_timing -setup -setup_margin 0.3 -verbose
detailed_placement
puts "=== AFTER STAGE2 REPAIR (GRT parasitics) ==="
report_wns
report_tns

# update guides for resized/buffered cells
global_route -start_incremental
global_route -end_incremental -congestion_report_file $out/v4_congestion2.rpt

# disconnect single-pin nets
set anomalies 0
foreach net [$block getNets] {
    if {[$net getSigType] ne "SIGNAL"} { continue }
    set iterms {}
    set nb 0
    foreach it [$net getITerms] { lappend iterms $it }
    foreach bt [$net getBTerms] { incr nb }
    if {[llength $iterms] + $nb < 2 && [llength $iterms] >= 1} {
        foreach it $iterms { catch { $it disconnect } }
        incr anomalies
    }
}
puts "DISCONNECTED=$anomalies"

# antenna repair BEFORE DRT (diodes inserted; DRT will compute fresh pin access)
repair_antennas sky130_fd_sc_hd__diode_2
detailed_placement

# DRT: fresh pin access for ALL cells (original + buffers + diodes) -> no ECO crash
detailed_route -output_drc $out/v4_drc.rpt -droute_end_iter 64 -verbose 1
write_db $out/v4_route.odb

# check results
check_antennas -report_file $out/v4_antenna.rpt

define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file $plat/rcx_patterns.rules -lef_res $plat/lef/sky130_fd_sc_hd.tlef
write_spef $out/6_final.spef
read_spef $out/6_final.spef
report_checks -path_delay min_max -format summary
puts "WNS=[sta::worst_slack -max] TNS=[sta::total_negative_slack -max]"
report_wns
report_tns
report_design_area

filler_placement "sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8"
write_def $out/6_final.def
write_verilog $out/6_final.v
write_sdc -no_timestamp $out/6_final.sdc
puts "V4_DONE"
