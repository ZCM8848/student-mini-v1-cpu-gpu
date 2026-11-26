// p3_dot4_v2: 4-A-register INT8 4-way dot-product compute register.
//
// Memory map (Wishbone classic, zero-wait-state, uncached IO region):
//   offset 0x00 (W): latch A[0]
//   offset 0x04 (W): latch A[1]
//   offset 0x08 (W): latch A[2]
//   offset 0x0C (W): latch A[3]
//   offset 0x10 (W): latch B
//   offset 0x10 (R): dot4(A[0], B)
//   offset 0x14 (R): dot4(A[1], B)
//   offset 0x18 (R): dot4(A[2], B)
//   offset 0x1C (R): dot4(A[3], B)
//
// 4 A registers allow preloading x[16] (4 words) once, eliminating per-iteration
// AW writes in the P3 expert hot loop.  Transaction count drops from 512→392.
//
// Combinational read + registered writes; 16 multipliers (4 per A register).
/* verilator public_module */
module p3_dot4 (
  input  wire        clk,
  input  wire        reset,
  input  wire        io_cyc,
  input  wire        io_stb,
  input  wire        io_we,
  input  wire [3:0]  io_adr,
  input  wire [31:0] io_dat_mosi,
  input  wire [3:0]  io_sel,
  output wire        io_ack,
  output wire [31:0] io_dat_miso
);
  reg [31:0] op_a0, op_a1, op_a2, op_a3;
  reg [31:0] op_b;

  // A0 dot products
  wire signed [15:0] a0p0 = $signed({{24{op_a0[7]}},  op_a0[7:0]})   * $signed({{24{op_b[7]}},  op_b[7:0]});
  wire signed [15:0] a0p1 = $signed({{24{op_a0[15]}}, op_a0[15:8]})  * $signed({{24{op_b[15]}}, op_b[15:8]});
  wire signed [15:0] a0p2 = $signed({{24{op_a0[23]}}, op_a0[23:16]}) * $signed({{24{op_b[23]}}, op_b[23:16]});
  wire signed [15:0] a0p3 = $signed({{24{op_a0[31]}}, op_a0[31:24]}) * $signed({{24{op_b[31]}}, op_b[31:24]});
  wire signed [31:0] dot0 = a0p0 + a0p1 + a0p2 + a0p3;

  // A1 dot products
  wire signed [15:0] a1p0 = $signed({{24{op_a1[7]}},  op_a1[7:0]})   * $signed({{24{op_b[7]}},  op_b[7:0]});
  wire signed [15:0] a1p1 = $signed({{24{op_a1[15]}}, op_a1[15:8]})  * $signed({{24{op_b[15]}}, op_b[15:8]});
  wire signed [15:0] a1p2 = $signed({{24{op_a1[23]}}, op_a1[23:16]}) * $signed({{24{op_b[23]}}, op_b[23:16]});
  wire signed [15:0] a1p3 = $signed({{24{op_a1[31]}}, op_a1[31:24]}) * $signed({{24{op_b[31]}}, op_b[31:24]});
  wire signed [31:0] dot1 = a1p0 + a1p1 + a1p2 + a1p3;

  // A2 dot products
  wire signed [15:0] a2p0 = $signed({{24{op_a2[7]}},  op_a2[7:0]})   * $signed({{24{op_b[7]}},  op_b[7:0]});
  wire signed [15:0] a2p1 = $signed({{24{op_a2[15]}}, op_a2[15:8]})  * $signed({{24{op_b[15]}}, op_b[15:8]});
  wire signed [15:0] a2p2 = $signed({{24{op_a2[23]}}, op_a2[23:16]}) * $signed({{24{op_b[23]}}, op_b[23:16]});
  wire signed [15:0] a2p3 = $signed({{24{op_a2[31]}}, op_a2[31:24]}) * $signed({{24{op_b[31]}}, op_b[31:24]});
  wire signed [31:0] dot2 = a2p0 + a2p1 + a2p2 + a2p3;

  // A3 dot products
  wire signed [15:0] a3p0 = $signed({{24{op_a3[7]}},  op_a3[7:0]})   * $signed({{24{op_b[7]}},  op_b[7:0]});
  wire signed [15:0] a3p1 = $signed({{24{op_a3[15]}}, op_a3[15:8]})  * $signed({{24{op_b[15]}}, op_b[15:8]});
  wire signed [15:0] a3p2 = $signed({{24{op_a3[23]}}, op_a3[23:16]}) * $signed({{24{op_b[23]}}, op_b[23:16]});
  wire signed [15:0] a3p3 = $signed({{24{op_a3[31]}}, op_a3[31:24]}) * $signed({{24{op_b[31]}}, op_b[31:24]});
  wire signed [31:0] dot3 = a3p0 + a3p1 + a3p2 + a3p3;

  assign io_ack = io_cyc & io_stb;

  // Read: select dot4 result by io_adr[1:0] (0=dot0, 1=dot1, 2=dot2, 3=dot3)
  assign io_dat_miso = (io_adr[1:0] == 2'd0) ? dot0 :
                       (io_adr[1:0] == 2'd1) ? dot1 :
                       (io_adr[1:0] == 2'd2) ? dot2 : dot3;

  always @(posedge clk) begin
    if (reset) begin
      op_a0 <= 32'h0; op_a1 <= 32'h0; op_a2 <= 32'h0; op_a3 <= 32'h0;
      op_b  <= 32'h0;
    end else if (io_cyc & io_stb & io_we) begin
      case (io_adr[2:0])
        3'd0: op_a0 <= io_dat_mosi;
        3'd1: op_a1 <= io_dat_mosi;
        3'd2: op_a2 <= io_dat_mosi;
        3'd3: op_a3 <= io_dat_mosi;
        3'd4: op_b  <= io_dat_mosi;
        default: ;
      endcase
    end
  end
endmodule
