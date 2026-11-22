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
###############################################################################
# Environment
###############################################################################
###############################################################################
# Design Rules
###############################################################################
