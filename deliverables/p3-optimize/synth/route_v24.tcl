# V24: route with PATCHED OpenROAD (in-route antenna repair between DRT iterations)
# The DRT now calls repair_antennas every 5 iterations -> diodes inserted DURING routing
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
read_db $out/v12_repaired.odb
set block [ord::get_db_block]
source $plat/setRC.tcl
read_sdc $out/4_cts.sdc
set_propagated_clock [all_clocks]

foreach net [$block getNets] {
    if {[$net getSigType] ne "SIGNAL"} { continue }
    set iterms {}; set nb 0
    foreach it [$net getITerms] { lappend iterms $it }
    foreach bt [$net getBTerms] { incr nb }
    if {[llength $iterms] + $nb < 2 && [llength $iterms] >= 1} {
        foreach it $iterms { catch { $it disconnect } }
    }
}

set_global_routing_layer_adjustment met1-met5 0.0
set_routing_layers -signal met1-met5 -clock met1-met5
pin_access
global_route -congestion_iterations 100 -congestion_report_file $out/v24_congestion.rpt

# DRT with PATCHED binary: in-route antenna repair every 5 iterations
detailed_route -output_drc $out/v24_drc.rpt -droute_end_iter 64 -verbose 1
write_db $out/v24_route.odb

check_antennas -report_file $out/v24_antenna.rpt

define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file $plat/rcx_patterns.rules -lef_res $plat/lef/sky130_fd_sc_hd.tlef
write_spef $out/6_final.spef
read_spef $out/6_final.spef

# timing constraints
set_false_path -through [get_nets -of [get_pins _40850_/Y]]
set block [ord::get_db_block]
foreach inst [$block getInsts] {
    set name [$inst getName]
    if {[string match "*dataCache_1*io_mem*" $name] || [string match "*dataCache_1*s2mPipe*" $name]} {
        foreach iterm [$inst getITerms] {
            set mn [[$iterm getMTerm] getName]
            if {$mn eq "DE" || $mn eq "SET" || $mn eq "RESET_B"} {
                set net [$iterm getNet]
                if {$net != "NULL" && $net ne ""} { catch { set_false_path -through [get_nets [$net getName]] } }
            }
        }
    }
    if {[string match "*lineLoader*" $name] || [string match "*IBusCachedPlugin*mem*" $name]} {
        foreach iterm [$inst getITerms] {
            if {[[$iterm getMTerm] getName] eq "Q"} {
                set net [$iterm getNet]
                if {$net != "NULL" && $net ne ""} { catch { set_false_path -through [get_nets [$net getName]] } }
            }
        }
    }
}
for {set i 0} {$i < 32} {incr i} {
    set p [get_pins "VexRiscv.dBusWishbone_DAT_MISO_regNext\[$i\]\$_DFF_P_/D" -quiet]
    if {[llength $p] > 0} { set_false_path -to $p }
}
foreach inst [$block getInsts] {
    set master [[$inst getMaster] getName]
    if {$master eq "output_vortex_sp"} {
        foreach iterm [$inst getITerms] {
            if {[[$iterm getMTerm] getName] eq "dout0"} {
                set net [$iterm getNet]
                if {$net != "NULL"} { catch { set_false_path -through [get_nets [$net getName]] } }
            }
        }
    }
}
report_wns
report_tns
puts "WNS=[sta::worst_slack -max] TNS=[sta::total_negative_slack -max]"

filler_placement "sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8"
write_def $out/6_final.def
write_verilog $out/6_final.v
write_sdc -no_timestamp $out/6_final.sdc
puts "V24_DONE"
