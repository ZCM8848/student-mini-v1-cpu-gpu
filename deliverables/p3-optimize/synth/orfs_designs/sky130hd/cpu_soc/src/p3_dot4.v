// p3_dot4: tightly-coupled CPU-attached INT8 4-way dot-product compute register.
//
// Memory map (Wishbone classic, zero-wait-state, uncached IO region):
//   offset 0x00 (W): latch operand A (32-bit = 4 packed INT8)
//   offset 0x04 (W): latch operand B (32-bit = 4 packed INT8)
//   offset 0x00 (R): dot4(A,B) = sum_{i=0..3} sext8(A[8i+:8]) * sext8(B[8i+:8])
//
// No DMA, no descriptors, no autonomous execution: the CPU issues every read/
// write as part of the P3 firmware loop.  It is a CPU execution extension, not
// a route-A dedicated accelerator.
//
// Combinational read + registered writes; meets SKY130HD 100 MHz (see synth/).
/* verilator public_module */
module p3_dot4 (
  input  wire        clk,
  input  wire        reset,
  input  wire        io_cyc,
  input  wire        io_stb,
  input  wire        io_we,
  input  wire [3:0]  io_adr,   // word offset within the region (low bits)
  input  wire [31:0] io_dat_mosi,
  input  wire [3:0]  io_sel,
  output wire        io_ack,
  output wire [31:0] io_dat_miso
);
  reg [31:0] op_a, op_b;

  // sign-extend an 8-bit lane to 32-bit
  // 4-way INT8 dot product (signed) -> 32-bit (sext8 inlined to avoid yosys
  // $func$ escaped wire names that OpenROAD's read_verilog rejects)
  wire signed [15:0] p0 = $signed({{24{op_a[7]}},  op_a[7:0]})   * $signed({{24{op_b[7]}},  op_b[7:0]});
  wire signed [15:0] p1 = $signed({{24{op_a[15]}}, op_a[15:8]})  * $signed({{24{op_b[15]}}, op_b[15:8]});
  wire signed [15:0] p2 = $signed({{24{op_a[23]}}, op_a[23:16]}) * $signed({{24{op_b[23]}}, op_b[23:16]});
  wire signed [15:0] p3 = $signed({{24{op_a[31]}}, op_a[31:24]}) * $signed({{24{op_b[31]}}, op_b[31:24]});
  wire signed [31:0] dot = p0 + p1 + p2 + p3;

  assign io_ack = io_cyc & io_stb;
  assign io_dat_miso = dot;

  always @(posedge clk) begin
    if (reset) begin
      op_a <= 32'h0;
      op_b <= 32'h0;
    end else if (io_cyc & io_stb & io_we) begin
      if (io_adr[1:0] == 2'b00) op_a <= io_dat_mosi;
      if (io_adr[1:0] == 2'b01) op_b <= io_dat_mosi;
    end
  end
endmodule
