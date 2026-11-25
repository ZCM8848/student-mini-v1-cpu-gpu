# Legal multicycle constraints for the V12 memory buses, applied after
# init_design so the real (pre-P&R) net names are available.
#
# 2-cycle setup / 1-cycle hold basis:
#   - SRAM endpoint FSM IDLE -> READ_WAIT -> READ_RSP (address cycle N, data
#     captured cycle N+2);
#   - LiteDRAM/uncached response is a registered pipeline.
# Only flop D endpoints on the Wishbone DAT_MISO buses and the lineLoader /
# uncached memory-bus nets are relaxed.

set miso_nets [get_nets -hier *DAT_MISO*]
set pins [get_pins -of_objects $miso_nets -filter "direction==in"]
set dpins {}
foreach_in_collection p $pins {
    set c [get_cells -of_objects $p -filter "ref_name == sky130_fd_sc_hd__dfxtp_1"]
    if {[sizeof_collection $c] == 0} {
        set c [get_cells -of_objects $p -filter "ref_name == sky130_fd_sc_hd__edfxtp_1"]
    }
    if {[sizeof_collection $c] > 0} {
        lappend dpins [get_object_name $p]
    }
}

if {[llength $dpins] == 0} {
    # Fallback: the D leaf pins on the memory data buses.
    foreach_in_collection p $pins {
        if {[string match "*/D" [get_object_name $p]]} {
            lappend dpins [get_object_name $p]
        }
    }
}

set line_nets [get_nets -hier *lineLoader*]
set unc_nets  [get_nets -hier *uncached*]

puts "MULTICYCLE: dpins=[llength $dpins] line_nets=[sizeof_collection $line_nets] unc_nets=[sizeof_collection $unc_nets]"
puts "MULTICYCLE: first_dpins=[lrange $dpins 0 3]"

set_interactive_constraint_modes [list cm]

if {[llength $dpins] > 0} {
    set_multicycle_path 2 -setup -to $dpins
    set_multicycle_path 1 -hold  -to $dpins
}
set_multicycle_path 2 -setup -through $line_nets
set_multicycle_path 1 -hold  -through $line_nets
set_multicycle_path 2 -setup -through $unc_nets
set_multicycle_path 1 -hold  -through $unc_nets
puts "MULTICYCLE_DONE"
