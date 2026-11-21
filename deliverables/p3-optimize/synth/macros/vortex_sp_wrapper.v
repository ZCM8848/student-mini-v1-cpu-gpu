// vortex_sp_32x1024_w4: adapter wrapper matching the shipped blackbox interface
// (1W + 1R ports) to the OpenRAM-generated 1RW macro (output_vortex_sp).
// Write has priority; when not writing, the port is used for read.
// The spare row/col from OpenRAM (num_spare_cols=1, num_spare_rows=1) is unused.
module vortex_sp_32x1024_w4 (
    input wire clk0,
    input wire csb0,
    input wire [3:0] wmask0,
    input wire [9:0] addr0,
    input wire [31:0] din0,
    input wire clk1,
    input wire csb1,
    input wire [9:0] addr1,
    output wire [31:0] dout1
);
  wire write_active = ~csb0;
  wire read_active = ~csb1;
  wire [32:0] dout_full;

  output_vortex_sp storage (
    .clk0(write_active ? clk0 : clk1),
    .csb0(write_active ? csb0 : csb1),
    .web0(~write_active),           // 0=write, 1=read
    .wmask0(write_active ? wmask0 : 4'b0000),
    .spare_wen0(1'b0),
    .addr0(write_active ? {1'b0, addr0} : {1'b0, addr1}),
    .din0(write_active ? {1'b0, din0} : 33'b0),
    .dout0(dout_full)
  );
  assign dout1 = dout_full[31:0];
endmodule
