# Clean 100 MHz (10.0 ns) GPU sign-off constraint for vortex_physical_top.
# Matches baseline source/physical/gpu/top/6_final.sdc: ZERO set_false_path.
set clk_period 10.000
create_clock -name core_clock -period $clk_period [get_ports clk_i]
create_clock -name io_clock -period $clk_period
# Virtual io_clock latency is updated post-CTS to match the measured core_clock
# insertion delay (default 0.0 pre-CTS while core_clock is ideal).
set io_lat [expr {[info exists ::env(GPU_IO_CLOCK_LATENCY)] ? $::env(GPU_IO_CLOCK_LATENCY) : 0.0}]
if {$io_lat != 0.0} {
  set_clock_latency $io_lat [get_clocks io_clock]
}
set data_inputs [get_ports -filter "direction == input && name != clk_i" *]
set_input_delay 0.5 -clock io_clock $data_inputs
set_output_delay 0.5 -clock io_clock [all_outputs]
