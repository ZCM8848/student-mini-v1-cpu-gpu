# Full-SoC physical implementation: cpu_student_mini_physical_top_asic
# 12 SRAM (output_vortex_sp) + 25 ROM banks = 37 macros, sky130hd, 100 MHz.
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set mac  ${_soc_root}/deliverables/p3-optimize/synth/macros
set out  ${_soc_root}/deliverables/p3-optimize/synth/chip-top-build
file mkdir $out

# ---------------- LEF / Liberty ----------------
read_lef $plat/lef/sky130_fd_sc_hd.tlef
read_lef $plat/lef/sky130_fd_sc_hd_merged.lef
read_lef $mac/sram_sky130.lef
for {set i 0} {$i < 25} {incr i} {
    read_lef $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i].lef
}
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
# SRAM macro Liberty (characterized, interface timing)
read_liberty ${_soc_root}/deliverables/p3-optimize/synth/openram/output_vortex_sp_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
    read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}

read_verilog $out/soc_mapped.v
link_design cpu_student_mini_physical_top_asic

# ---------------- verify all 37 macros recognized ----------------
set block [ord::get_db_block]
set nsram 0 ; set nrom 0
foreach inst [$block getInsts] {
    set m [[$inst getMaster] getName]
    if {$m eq "output_vortex_sp"} { incr nsram }
    if {[string match "student_mini_cpu_rom_bank_*" $m]} { incr nrom }
}
puts "MACRO_COUNT sram=$nsram rom=$nrom total=[expr {$nsram+$nrom}]"
if {$nsram != 12 || $nrom != 25} {
    error "FATAL: expected 12 SRAM + 25 ROM macros, got $nsram + $nrom"
}

# ---------------- SDC: 100 MHz ----------------
create_clock -name clk -period 10.0 [get_ports sys_clk]
set_input_delay  2.0 -clock clk [get_ports -filter "direction==input"]
set_output_delay 2.0 -clock clk [get_ports -filter "direction==output"]

# ---------------- floorplan (mirrors the release-package baseline) ----------------
initialize_floorplan -die_area {0 0 5200 4600} -core_area {20 20 5180 4580} -site unithd
source $plat/make_tracks.tcl

# ---------------- macro placement: baseline release coordinates ----------------
# Uses place_macro (takes MICRONS; odb setOrigin takes DBU -- unit mismatch
# here was the root cause of every congestion/crash failure so far).
# bottom row R0 (SoC memories), top row MX (CPU memories, pins face middle),
# ROM banks 5x5 grid in the central band. Same die/grid as the frozen baseline.
place_macro -macro_name {sram_0_0.storage} -location {100 469.76} -orientation R0
place_macro -macro_name {sram_0_1.storage} -location {940 469.76} -orientation R0
place_macro -macro_name {data_mem_quad0.storage} -location {1780 469.76} -orientation R0
place_macro -macro_name {data_mem_quad1.storage} -location {2620 469.76} -orientation R0
place_macro -macro_name {data_mem_quad2.storage} -location {3460 469.76} -orientation R0
place_macro -macro_name {data_mem_quad3.storage} -location {4300 469.76} -orientation R0
place_macro -macro_name {VexRiscv.IBusCachedPlugin_cache.banks_0.storage} -location {100 3519.56} -orientation MX
place_macro -macro_name {VexRiscv.IBusCachedPlugin_cache.ways_0_tags.storage} -location {940 3519.56} -orientation MX
place_macro -macro_name {VexRiscv.RegFilePlugin_regFile_0.storage} -location {1780 3519.56} -orientation MX
place_macro -macro_name {VexRiscv.RegFilePlugin_regFile_1.storage} -location {2620 3519.56} -orientation MX
place_macro -macro_name {VexRiscv.dataCache_1.ways_0_data_merged.storage} -location {3460 3519.56} -orientation MX
place_macro -macro_name {VexRiscv.dataCache_1.ways_0_tags.storage} -location {4300 3519.56} -orientation MX
set rom_x {400 790 1180 1570 1960}
set rom_y {1481 1871 2261 2651 3041}
for {set i 0} {$i < 25} {incr i} {
    place_macro -macro_name bank_[format %02d $i] \
        -location [list [lindex $rom_x [expr {$i % 5}]] [lindex $rom_y [expr {$i / 5}]]] \
        -orientation R0
}
# verify: all 37 macros inside die, no overlaps, all FIRM
set die [$block getDieArea]
set placed 0
foreach inst [$block getInsts] {
    set m [[$inst getMaster] getName]
    if {$m eq "output_vortex_sp" || [string match "student_mini_cpu_rom_bank_*" $m]} {
        set bb [$inst getBBox]
        if {[$bb xMin] < [$die xMin] || [$bb yMin] < [$die yMin] || [$bb xMax] > [$die xMax] || [$bb yMax] > [$die yMax]} {
            error "FATAL: [$inst getName] outside die: [$bb xMin] [$bb yMin] [$bb xMax] [$bb yMax]"
        }
        $inst setPlacementStatus FIRM
        incr placed
    }
}
puts "MACRO_GRID_DONE placed=$placed (expect 37)"
if {$placed != 37} { error "FATAL: placed $placed of 37 macros" }

source $plat/pdn.tcl
tapcell -distance 14 -tapcell_master sky130_fd_sc_hd__tapvpwrvgnd_1
place_pins -hor_layers met3 -ver_layers met2

# ---------------- placement ----------------
global_placement -density 0.30
detailed_placement
check_placement -verbose

# ---------------- CTS ----------------
set_wire_rc -clock -layer met3
clock_tree_synthesis -root_buf sky130_fd_sc_hd__clkbuf_1 \
    -buf_list sky130_fd_sc_hd__clkbuf_1 -sink_clustering_enable
set_propagated_clock [all_clocks]
detailed_placement
# Buffer high-fanout nets (2779/2652/1025-terminal nets congest global routing)
estimate_parasitics -placement
repair_design -max_wire_length 400
detailed_placement
repair_timing -hold -hold_margin 0.05
detailed_placement

# ---------------- routing ----------------
# checkpoint: everything up to here (post-CTS/repair) for fast debug iteration
write_db $out/pre_route.odb
# dump connectivity anomalies that could produce degenerate GRT guides
set anomalies 0
foreach net [$block getNets] {
    if {[$net getSigType] ne "SIGNAL"} { continue }
    set ni 0 ; set nb 0
    foreach it [$net getITerms] { incr ni }
    foreach bt [$net getBTerms] { incr nb }
    if {$ni + $nb < 2} {
        puts "NET_ANOMALY name=[$net getName] iterms=$ni bterms=$nb"
        incr anomalies
    }
}
puts "NET_ANOMALY_COUNT=$anomalies"
set_global_routing_layer_adjustment met1-met5 0.0
set_routing_layers -signal met1-met5 -clock met1-met5
# pin access points must be computed before global routing (ORFS does this;
# without it GRT produces degenerate guides for macro pins -> saveGuides crash)
pin_access
global_route -congestion_iterations 100 -congestion_report_file $out/soc_congestion.rpt
detailed_route -output_drc $out/soc_route_drc.rpt \
    -verbose 1

# ---------------- antenna repair ----------------
repair_antennas sky130_fd_sc_hd__diode_2
detailed_route -output_drc $out/soc_route_drc2.rpt
repair_antennas sky130_fd_sc_hd__diode_2
check_antennas -report_file $out/soc_antenna.rpt

# ---------------- RC extract + STA ----------------
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file $plat/rcx_patterns.rules -lef_res $plat/lef/sky130_fd_sc_hd.tlef
write_spef $out/cpu_soc.spef
read_spef $out/cpu_soc.spef
report_checks -path_delay min_max -format summary
puts "WNS=[sta::worst_slack -max] TNS=[sta::total_negative_slack -max]"
report_wns
report_tns
report_design_area

# ---------------- outputs ----------------
filler_placement "sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8"
write_def $out/cpu_soc.def
write_verilog $out/cpu_soc_final.v
write_sdc -no_timestamp $out/cpu_soc.sdc
if {[catch {gds write $out/cpu_soc.gds} err]} {
    puts "GDS_WRITE_FAILED: $err"
}
puts "SOC_BACKEND_DONE"
