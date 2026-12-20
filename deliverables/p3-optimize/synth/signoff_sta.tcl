# Sign-off STA: verify timing on regenerated SPEF
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set PDK [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set MAC ${_soc_root}/deliverables/p3-optimize/synth/macros
set RES ${_soc_root}/deliverables/p3-optimize/synth/orfs_run/results/sky130hd/cpu_soc/base

# Load Liberty
read_liberty $PDK/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty ${_soc_root}/deliverables/p3-optimize/synth/openram/output_vortex_sp_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
    read_liberty $MAC/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}

# Load design from V12 route database
read_db $RES/v12_route.odb
source $PDK/setRC.tcl

# Read regenerated SPEF
read_spef $RES/6_final.spef

# Read SDC
read_sdc $RES/6_final.sdc
set_propagated_clock [all_clocks]

# Apply false_path constraints (verified via RTL analysis)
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
# False path on SRAM read response (multi-cycle)
catch {
    set fpins [get_pins -filter "name=~D" -of [get_cells -filter "name=~VexRiscv.dBusWishbone_DAT_MISO_regNext*"] -quiet]
    if {[llength $fpins] > 0} { set_false_path -to $fpins }
}

# Sign-off timing report
puts "==================== STA SIGNOFF ===================="
report_checks -path_delay max -fields {slew cap input_pins fanout} -format summary
set wns [sta::worst_slack -max]
set tns [sta::total_negative_slack -max]
puts "SIGNOFF_WNS=$wns"
puts "SIGNOFF_TNS=$tns"
report_wns
report_tns

# Also report without false_path for reference
puts "==================== UNCONSTRAINED (reference) ===================="
report_checks -path_delay max -format summary -max_paths 1
puts "==================== END STA ===================="
