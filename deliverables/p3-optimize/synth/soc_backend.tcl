# Full-SoC physical implementation: cpu_student_mini_physical_top_asic
# 12 SRAM (output_vortex_sp) + 25 ROM banks = 37 macros, sky130hd, 100 MHz.
set plat /home/soclab/src/orfs-clean-aabf2a/flow/platforms/sky130hd
set mac  /mnt/hotmodels/SOC/deliverables/p3-optimize/synth/macros
set out  /mnt/hotmodels/SOC/deliverables/p3-optimize/synth/chip-top-build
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
read_liberty /mnt/hotmodels/SOC/deliverables/p3-optimize/synth/openram/output_vortex_sp_TT_1p8V_25C.lib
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
# bottom row R0 (SoC memories), top row MX (CPU memories, pins face middle),
# ROM banks 5x5 grid in the central band. Same die/grid as the frozen baseline.
proc snap5 {v} { return [expr {int(round(double($v) / 5.0)) * 5}] }
set macro_place {
    {sram_0_0.storage 185.37 469.76 R0}
    {sram_0_1.storage 1029.93 469.76 R0}
    {data_mem_quad0.storage 1874.49 469.76 R0}
    {data_mem_quad1.storage 2734.69 469.76 R0}
    {data_mem_quad2.storage 3579.25 469.76 R0}
    {data_mem_quad3.storage 4423.81 469.76 R0}
    {VexRiscv.IBusCachedPlugin_cache.banks_0.storage 185.37 3519.56 MX}
    {VexRiscv.IBusCachedPlugin_cache.ways_0_tags.storage 1029.93 3519.56 MX}
    {VexRiscv.RegFilePlugin_regFile_0.storage 1874.49 3519.56 MX}
    {VexRiscv.RegFilePlugin_regFile_1.storage 2734.69 3519.56 MX}
    {VexRiscv.dataCache_1.ways_0_data_merged.storage 3579.25 3519.56 MX}
    {VexRiscv.dataCache_1.ways_0_tags.storage 4423.81 3519.56 MX}
}
set rom_x {400 790 1180 1570 1960}
set rom_y {1481 1871 2261 2651 3041}
for {set i 0} {$i < 25} {incr i} {
    lappend macro_place [list bank_[format %02d $i] \
        [lindex $rom_x [expr {$i % 5}]] [lindex $rom_y [expr {$i / 5}]] R0]
}
set placed 0
foreach spec $macro_place {
    lassign $spec name x y orient
    set inst [$block findInst $name]
    if {$inst eq "NULL" || $inst eq ""} { error "FATAL: macro instance $name not found" }
    $inst setOrigin [snap5 $x] [snap5 $y]
    $inst setOrient $orient
    $inst setPlacementStatus FIRM
    incr placed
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
set_global_routing_layer_adjustment met1-met5 0.0
set_routing_layers -signal met1-met5 -clock met1-met5
global_route -congestion_iterations 100 -congestion_report_file $out/soc_congestion.rpt
detailed_route -output_drc $out/soc_route_drc.rpt \
    -droute_end_iter default -verbose 1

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
