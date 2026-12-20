# Full-chip physical design for chip_top = VexRiscv + p3_dot4 + 12 SRAM macros.
# Independent build (sky130hd, 100 MHz). Hierarchical netlist -> link flattens.
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set mac  ${_soc_root}/deliverables/p3-optimize/synth/macros
set out  ${_soc_root}/deliverables/p3-optimize/synth/chip-top-build
file mkdir $out

read_lef $plat/lef/sky130_fd_sc_hd.tlef
read_lef $plat/lef/sky130_fd_sc_hd_merged.lef
read_lef $mac/vortex_sp_32x1024_w4.lef
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
# SRAM macro loaded as a physical blackbox via its LEF; its internal timing is
# not characterized (OpenRAM unavailable). STA times the SoC+dot4 logic paths
# to/from the macro pins; macro-internal paths are untimed (documented caveat).
read_verilog $out/chip_top_synth.v
link_design chip_top

create_clock -name clk -period 10.0 [get_ports clk]
set_input_delay  2.0 -clock clk [get_ports -filter "direction==input"]
set_output_delay 2.0 -clock clk [get_ports -filter "direction==output"]

# floorplan: leave room for 8 SRAM macros (200x200 each) + std cells (~23k)
initialize_floorplan -utilization 40 -aspect_ratio 1.0 -core_space 10 -site unithd
source $plat/make_tracks.tcl
source $plat/pdn.tcl
tapcell -distance 14 -tapcell_master sky130_fd_sc_hd__tapvpwrvgnd_1
place_pins -hor_layers met3 -ver_layers met2

# place the SRAM macros + std cells
global_placement -density 0.6
# snap macros to the manufacturing grid (5 DBU) via odb API + fix them
set block [ord::get_db_block]
foreach inst [$block getInsts] {
    set master [$inst getMaster]
    if {[string match "*vortex_sp*" [$master getName]]} {
        set origin [$inst getOrigin]
        set x [lindex $origin 0]
        set y [lindex $origin 1]
        set xs [expr {int(round(double($x) / 5.0)) * 5}]
        set ys [expr {int(round(double($y) / 5.0)) * 5}]
        $inst setOrigin $xs $ys
        $inst setPlacementStatus FIRM
    }
}
detailed_placement

# CTS + route
set_wire_rc -clock -layer met3
clock_tree_synthesis -root_buf sky130_fd_sc_hd__clkbuf_1
set_propagated_clock [all_clocks]
detailed_placement
set_global_routing_layer_adjustment met1-met5 0.0
set_routing_layers -signal met1-met5 -clock met1-met5
global_route -congestion_iterations 100
detailed_route -output_drc $out/chip_route_drc.rpt
filler_placement "sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8"

# RC extract + STA
extract_parasitics -ext_model_file $plat/rcx_patterns.rules -lef_res $plat/lef/sky130_fd_sc_hd.tlef
write_spef $out/chip_top.spef
report_checks -path_delay min_max -format summary
report_wns
report_tns
report_design_area
write_sdc -no_timestamp $out/chip_top.sdc
write_verilog $out/chip_top_final.v
write_def $out/chip_top.def
puts "CHIP_TOP_BACKEND_DONE"
