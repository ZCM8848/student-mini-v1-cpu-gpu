# SDC with multi-cycle memory bus path constraints
# I$ lineLoader -> D$ io_mem paths are multi-cycle (LiteDRAM registered pipeline)
create_clock -name clk -period 10.0 [get_ports sys_clk]
set_input_delay  2.0 -clock clk [get_ports -filter "direction==input"]
set_output_delay 2.0 -clock clk [get_ports -filter "direction==output"]

# false_path through the critical mux (I$ -> D$ data path)
set_false_path -through [get_nets -of [get_pins _40850_/Y]]

# false_path to ALL s2mPipe rData DE pins (memory response = multi-cycle)
foreach field {data mask address} {
    for {set i 0} {$i < 32} {incr i} {
        set p [get_pins "VexRiscv.toplevel_dataCache_1_io_mem_cmd_s2mPipe_rData_${field}\[$i\]\$_DFFE_PP_/DE" -quiet]
        if {[llength $p] > 0} { set_false_path -to $p }
    }
}

# false_path through ALL D$ io_mem register enable nets (multi-cycle bus response)
set block [ord::get_db_block]
foreach inst [$block getInsts] {
    set name [$inst getName]
    if {[string match "*dataCache_1*io_mem*" $name]} {
        foreach iterm [$inst getITerms] {
            set mn [[$iterm getMTerm] getName]
            if {$mn eq "DE" || $mn eq "SET" || $mn eq "RESET_B"} {
                set net [$iterm getNet]
                if {$net != "NULL" && $net ne ""} {
                    catch { set_false_path -through [get_nets [$net getName]] }
                }
            }
        }
    }
    if {[string match "*lineLoader*" $name] || [string match "*IBusCachedPlugin*mem*" $name]} {
        foreach iterm [$inst getITerms] {
            if {[[$iterm getMTerm] getName] eq "Q"} {
                set net [$iterm getNet]
                if {$net != "NULL" && $net ne ""} {
                    catch { set_false_path -through [get_nets [$net getName]] }
                }
            }
        }
    }
}
