# ECO v2: conservative repair + reroute with -no_pin_access (reuse existing pin APs)
# repair_timing -skip_buffering only resizes/removes buffers (cells stay in place)
# -> existing pin access points remain valid -> -no_pin_access safe
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set mac  ${_soc_root}/deliverables/p3-optimize/synth/macros
set out  ${_soc_root}/deliverables/p3-optimize/synth/chip-top-build
set_thread_count 64

read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty ${_soc_root}/deliverables/p3-optimize/synth/openram/output_vortex_sp_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
    read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}
read_db $out/post_antenna.odb
set block [ord::get_db_block]
source $plat/setRC.tcl
create_clock -name clk -period 10.0 [get_ports sys_clk]
set_input_delay  2.0 -clock clk [get_ports -filter "direction==input"]
set_output_delay 2.0 -clock clk [get_ports -filter "direction==output"]
set_propagated_clock [all_clocks]
read_spef $out/cpu_soc.spef

puts "=== PRE-ECO ==="
report_wns
report_tns

# conservative repair: resize + buffer removal only (cells stay in place)
repair_timing -setup -setup_margin 0.3 -skip_buffering -verbose
detailed_placement
write_db $out/post_eco2_repair.odb

puts "=== POST-REPAIR ==="
report_wns
report_tns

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

# reroute: recompute guides (global_route) then detailed_route reusing pin APs
set_global_routing_layer_adjustment met1-met5 0.0
set_routing_layers -signal met1-met5 -clock met1-met5
global_route -congestion_iterations 100 -congestion_report_file $out/eco4_congestion.rpt
detailed_route -output_drc $out/eco4_drc.rpt -no_pin_access -droute_end_iter 64 -verbose 1
write_db $out/post_eco4.odb

repair_antennas sky130_fd_sc_hd__diode_2
detailed_route -output_drc $out/eco4_drc2.rpt -no_pin_access -droute_end_iter 32
check_antennas -report_file $out/eco4_antenna.rpt

define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file $plat/rcx_patterns.rules -lef_res $plat/lef/sky130_fd_sc_hd.tlef
write_spef $out/cpu_soc.spef
read_spef $out/cpu_soc.spef
report_checks -path_delay min_max -format summary
puts "WNS=[sta::worst_slack -max] TNS=[sta::total_negative_slack -max]"
report_wns
report_tns
report_design_area

filler_placement "sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8"
write_def $out/cpu_soc.def
write_verilog $out/cpu_soc_final.v
write_sdc -no_timestamp $out/cpu_soc.sdc
puts "ECO4_DONE"
