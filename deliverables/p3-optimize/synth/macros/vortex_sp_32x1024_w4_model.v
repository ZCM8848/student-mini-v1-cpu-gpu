// Behavioural SRAM model for synthesis: drives dout1 so yosys preserves the
// cache/regfile logic. The memory is kept as a $mem and mapped to the hard
// macro vortex_sp_32x1024_w4 (LEF/LIB under synth/macros/) for physical.
(* keep_hierarchy, keep *)
module vortex_sp_32x1024_w4 (
  input wire clk0,
  input wire csb0,
  input wire [3:0] wmask0,
  input wire [9:0] addr0,
  input wire [31:0] din0,
  input wire clk1,
  input wire csb1,
  input wire [9:0] addr1,
  output reg [31:0] dout1
);
  (* ram_style = "block" *) reg [31:0] mem [0:1023];
  always @(posedge clk0) if (!csb0) begin
    if (wmask0[0]) mem[addr0][7:0]   <= din0[7:0];
    if (wmask0[1]) mem[addr0][15:8]  <= din0[15:8];
    if (wmask0[2]) mem[addr0][23:16] <= din0[23:16];
    if (wmask0[3]) mem[addr0][31:24] <= din0[31:24];
  end
  always @(posedge clk1) if (!csb1) dout1 <= mem[addr1];
endmodule
