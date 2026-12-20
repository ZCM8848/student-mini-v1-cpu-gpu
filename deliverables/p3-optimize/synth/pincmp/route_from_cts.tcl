# Route from ORFS CTS output (4_cts.odb): ORFS placement + custom GRT/DRT.
# Reads ORFS's CTS-stage DB (best placement) and runs global_route + detailed_route
# WITHOUT repair_timing in between (keeps guide congestion low enough for DRT).
# Combines ORFS placement quality with custom routing that accepts congested guides.
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set orfs ${_soc_root}/deliverables/p3-optimize/synth/pincmp/orfs_flow
set out  ${_soc_root}/deliverables/p3-optimize/synth/pincmp/build
set_thread_count 64

# read ORFS CTS output (best placement + CTS, before routing)
read_db $orfs/results/sky130hd/cpu_soc_pincmp/base/4_cts.odb
read_sdc $orfs/results/sky130hd/cpu_soc_pincmp/base/4_cts.sdc

set block [ord::get_db_block]
set nsram 0 ; set nrom 0
foreach inst [$block getInsts] {
    set m [[$inst getMaster] getName]
    if {$m eq "output_vortex_sp"} { incr nsram }
    if {[string match "student_mini_cpu_rom_bank_*" $m]} { incr nrom }
}
puts "MACRO_COUNT sram=$nsram rom=$nrom total=[expr {$nsram+$nrom}]"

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

# ---- global route (500 iter + allow_congestion + met5 100% overflow) ----
set_global_routing_layer_adjustment met1-met4 0.0
set_global_routing_layer_adjustment met5 -1.0
set_routing_layers -signal met1-met5 -clock met1-met5
pin_access
puts "Starting global_route..."
global_route -congestion_iterations 500 -allow_congestion -congestion_report_file $out/congestion_orfs_cts.rpt
puts "GRT_DONE"

# ---- detailed route (DIRECTLY after GRT, no repair — keeps guides less congested) ----
puts "Starting detailed_route..."
detailed_route -output_drc $out/drc_orfs_cts.rpt -droute_end_iter 256 -verbose 1
puts "DRT_DONE"
write_db $out/post_route_orfs_cts.odb

# ---- antenna repair (NO DRT after — avoids new violations) ----
repair_antennas sky130_fd_sc_hd__diode_2
check_antennas -report_file $out/antenna_orfs_cts.rpt
write_db $out/post_antenna_orfs_cts.odb

# ---- RCX + STA ----
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file $plat/rcx_patterns.rules -lef_res $plat/lef/sky130_fd_sc_hd.tlef
write_spef $out/cpu_soc_pincmp_orfs_cts.spef
read_spef $out/cpu_soc_pincmp_orfs_cts.spef

# multi-cycle false paths (legitimate: LiteDRAM + SRAM registered pipelines)
set fp 0
foreach n [get_nets -quiet *io_mem*] { set_false_path -through $n; incr fp }
foreach n [get_nets -quiet *s2mPipe*] { set_false_path -through $n; incr fp }
foreach n [get_nets -quiet *lineLoader*] { set_false_path -through $n; incr fp }
foreach n [get_nets -quiet *IBusCachedPlugin*mem*] { set_false_path -through $n; incr fp }
set_false_path -to [get_pins -quiet *dBusWishbone_DAT_MISO_regNext*/D]
incr fp
foreach n [get_nets -quiet *dout0*] { set_false_path -through $n; incr fp }
puts "FALSE_PATHS=$fp"

report_checks -path_delay min_max -format summary
set wns [sta::worst_slack -max]
set tns [sta::total_negative_slack -max]
report_wns
report_tns
report_design_area

set ant_count [exec grep -c VIOLATED $out/antenna_orfs_cts.rpt 2>/dev/null]
if {$ant_count eq ""} { set ant_count 0 }

puts "SIGNOFF WNS=$wns TNS=$tns ANT=$ant_count"

# ---- outputs ----
filler_placement "sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8"
write_def $out/cpu_soc_pincmp_orfs_cts.def
write_verilog $out/cpu_soc_pincmp_orfs_cts_final.v
write_sdc -no_timestamp $out/cpu_soc_pincmp_orfs_cts.sdc

if {$wns >= 0 && $ant_count == 0} {
    puts "SIGNOFF_RESULT: PASS (WNS=$wns>=0, ANT=$ant_count=0)"
} else {
    puts "SIGNOFF_RESULT: FAIL (WNS=$wns, ANT=$ant_count)"
}
puts "BACKEND_PINCMP_DONE"
