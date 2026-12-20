# Pin-compatible full CPU SoC backend (baseline 321-pin pinout + dot4 on dBus).
# Adapted from soc_backend_v3.tcl: reads pincmp mapped netlist, outputs to
# pincmp/build/, uses baseline-matching 0.5ns IO delays.
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set mac  ${_soc_root}/deliverables/p3-optimize/synth/macros
set out  ${_soc_root}/deliverables/p3-optimize/synth/pincmp/build
file mkdir $out
set_thread_count 64

# ---- LEF + Liberty -----------------------------------------------------------
read_lef $plat/lef/sky130_fd_sc_hd.tlef
read_lef $plat/lef/sky130_fd_sc_hd_merged.lef
read_lef $mac/sram_sky130.lef
for {set i 0} {$i < 25} {incr i} {
    read_lef $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i].lef
}
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty ${_soc_root}/deliverables/p3-optimize/synth/openram/output_vortex_sp_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
    read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}

# ---- netlist (pin-compatible: 25 ports = baseline 321-bit pinout) -------------
read_verilog $out/soc_pincmp_mapped.v
link_design cpu_student_mini_physical_top_asic

# ---- verify macros + pinout --------------------------------------------------
set block [ord::get_db_block]
set nsram 0 ; set nrom 0
foreach inst [$block getInsts] {
    set m [[$inst getMaster] getName]
    if {$m eq "output_vortex_sp"} { incr nsram }
    if {[string match "student_mini_cpu_rom_bank_*" $m]} { incr nrom }
}
puts "MACRO_COUNT sram=$nsram rom=$nrom total=[expr {$nsram+$nrom}]"
if {$nsram != 12 || $nrom != 25} { error "FATAL: expected 12+25 macros" }

# verify baseline pinout (25 ports, 321 bits)
set nports 0
foreach bt [$block getBTerms] {
    incr nports
    set n [$bt getName]
    if {[string match "build_soc_coursesimsoc_dfi_p0_*" $n]} { puts "  DFI port: $n ([$bt getIoType])" }
}
puts "TOP_PORTS=$nports (expect 25)"

# ---- SDC (baseline-matching: clock 10ns, 0.5ns IO delay) ---------------------
create_clock -name clk -period 10.0 [get_ports sys_clk]
set_input_delay  0.5 -clock clk [get_ports -filter "direction==input"]
set_output_delay 0.5 -clock clk [get_ports -filter "direction==output"]

# ---- floorplan (baseline die/core) -------------------------------------------
initialize_floorplan -die_area {0 0 5200 4600} -core_area {20 20 5180 4580} -site unithd
source $plat/make_tracks.tcl
source $plat/setRC.tcl

# ---- macro placement (baseline coordinates: 12 SRAM rows + 25 ROM 5x5 grid) --
place_macro -macro_name {sram_0_0.storage} -location {100 900} -orientation R0
place_macro -macro_name {sram_0_1.storage} -location {940 900} -orientation R0
place_macro -macro_name {data_mem_quad0.storage} -location {1780 900} -orientation R0
place_macro -macro_name {data_mem_quad1.storage} -location {2620 900} -orientation R0
place_macro -macro_name {data_mem_quad2.storage} -location {3460 900} -orientation R0
place_macro -macro_name {data_mem_quad3.storage} -location {4300 900} -orientation R0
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
foreach inst [$block getInsts] {
    set m [[$inst getMaster] getName]
    if {$m eq "output_vortex_sp" || [string match "student_mini_cpu_rom_bank_*" $m]} {
        $inst setPlacementStatus FIRM
    }
}
puts "MACRO_GRID_DONE"

# ---- PDN + tapcell + pins (exact baseline coordinates for physical pin-compat) ----
source $plat/pdn.tcl
tapcell -distance 14 -tapcell_master sky130_fd_sc_hd__tapvpwrvgnd_1
# Place all 321 signal pins at exact baseline DEF coordinates (physical pin-compatible).
# VDD/VSS come from pdn.tcl. pin_placement.tcl has one place_pin per signal pin.
source ${_soc_root}/deliverables/p3-optimize/synth/pincmp/pin_placement.tcl

# ---- placement (block below macros → force cells above → no macro crossings) ---
# All cells in y=20-1300 strip (above top SRAM macros). This eliminates the
# root cause of congestion: no route needs to cross macro obstructions (met1-met4 OBS).
# 77k cells × ~1.5µm² = 0.12mm² in 6.76mm² region = 1.8% util (very sparse).
create_blockage -region {0 1300 5200 4580} -max_density 0.0
global_placement -density 0.30
detailed_placement

# ---- CTS ---------------------------------------------------------------------
set_wire_rc -clock -layer met3
clock_tree_synthesis -root_buf sky130_fd_sc_hd__clkbuf_1 \
    -buf_list sky130_fd_sc_hd__clkbuf_1 -sink_clustering_enable
set_propagated_clock [all_clocks]
detailed_placement

# ---- repair ------------------------------------------------------------------
repair_design -max_wire_length 400
detailed_placement
estimate_parasitics -placement
repair_timing -setup -setup_margin 0.3 -skip_buffering -verbose
detailed_placement
repair_timing -hold -hold_margin 0.05
detailed_placement
write_db $out/pre_route.odb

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
puts "NET_ANOMALY_COUNT=$anomalies"

# ---- routing (met5 100% overflow = only layer over macros; allow congestion) ----
set_global_routing_layer_adjustment met1-met4 0.0
set_global_routing_layer_adjustment met5 -1.0
set_routing_layers -signal met1-met5 -clock met1-met5
pin_access
global_route -congestion_iterations 500 -allow_congestion -congestion_report_file $out/congestion.rpt
detailed_route -output_drc $out/drc.rpt -droute_end_iter 256 -verbose 1
write_db $out/post_route.odb

# ---- antenna repair (NO detailed_route after — avoids new violations) ----
repair_antennas sky130_fd_sc_hd__diode_2
check_antennas -report_file $out/antenna.rpt
write_db $out/post_antenna.odb

# ---- RCX + STA ---------------------------------------------------------------
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file $plat/rcx_patterns.rules -lef_res $plat/lef/sky130_fd_sc_hd.tlef
write_spef $out/cpu_soc_pincmp.spef
read_spef $out/cpu_soc_pincmp.spef
report_checks -path_delay min_max -format summary
puts "WNS=[sta::worst_slack -max] TNS=[sta::total_negative_slack -max]"
report_wns
report_tns
report_design_area

# ---- outputs -----------------------------------------------------------------
filler_placement "sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8"
write_def $out/cpu_soc_pincmp.def
write_verilog $out/cpu_soc_pincmp_final.v
write_sdc -no_timestamp $out/cpu_soc_pincmp.sdc
puts "BACKEND_PINCMP_DONE"
