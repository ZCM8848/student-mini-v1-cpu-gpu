###############################################################################
# Created by write_sdc
###############################################################################
current_design cpu_student_mini_physical_top_asic
###############################################################################
# Timing Constraints
###############################################################################
create_clock -name clk -period 10.0000 [get_ports {sys_clk}]
set_propagated_clock [get_clocks {clk}]
set_input_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_sink_data[0]}]
set_input_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_sink_data[1]}]
set_input_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_sink_data[2]}]
set_input_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_sink_data[3]}]
set_input_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_sink_data[4]}]
set_input_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_sink_data[5]}]
set_input_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_sink_data[6]}]
set_input_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_sink_data[7]}]
set_input_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_sink_valid}]
set_input_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_source_ready}]
set_output_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_sink_ready}]
set_output_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_source_data[0]}]
set_output_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_source_data[1]}]
set_output_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_source_data[2]}]
set_output_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_source_data[3]}]
set_output_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_source_data[4]}]
set_output_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_source_data[5]}]
set_output_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_source_data[6]}]
set_output_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_source_data[7]}]
set_output_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {serial_source_valid}]
set_output_delay 2.0000 -clock [get_clocks {clk}] -add_delay [get_ports {sim_trace}]
set_false_path\
    -to [list [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[0]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[10]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[11]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[12]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[13]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[14]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[15]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[16]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[17]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[18]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[19]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[1]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[20]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[21]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[22]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[23]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[24]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[25]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[26]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[27]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[28]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[29]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[2]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[30]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[31]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[3]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[4]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[5]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[6]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[7]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[8]$_DFF_P_/D}]\
           [get_pins {VexRiscv.dBusWishbone_DAT_MISO_regNext[9]$_DFF_P_/D}]]
set_false_path\
    -through [list [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[10]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[11]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[12]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[13]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[14]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[15]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[16]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[17]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[18]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[19]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[20]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[21]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[22]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[23]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[24]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[25]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[26]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[27]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[28]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[29]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[30]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[31]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[5]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[6]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[7]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[8]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_address[9]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_cmdSent}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_flushCounter[0]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_flushCounter[1]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_flushCounter[2]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_flushCounter[3]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_flushCounter[4]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_flushCounter[5]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_flushCounter[6]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_flushCounter[7]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_flushPending}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_valid}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_wordIndex[0]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_wordIndex[1]}]\
           [get_nets {VexRiscv.IBusCachedPlugin_cache.lineLoader_wordIndex[2]}]\
           [get_nets {build_soc_uncached_port_new_port_cmd_payload_addr[23]}]\
           [get_nets {net13362}]\
           [get_nets {net13363}]\
           [get_nets {net13364}]\
           [get_nets {net13365}]\
           [get_nets {net13366}]\
           [get_nets {net17460}]\
           [get_nets {net17478}]\
           [get_nets {net17585}]\
           [get_nets {net17587}]\
           [get_nets {net17589}]\
           [get_nets {net17590}]\
           [get_nets {net18177}]\
           [get_nets {net19101}]\
           [get_nets {net19102}]]
###############################################################################
# Environment
###############################################################################
###############################################################################
# Design Rules
###############################################################################
