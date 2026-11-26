// p3_dot4_v3: 4-A×4-B dot16 compute register (16-way INT8 MAC in one read).
//
// Memory map (Wishbone classic, zero-wait-state, uncached IO):
//   offset 0x00 (W): latch A[0]  (x[0..3] packed)
//   offset 0x04 (W): latch A[1]  (x[4..7])
//   offset 0x08 (W): latch A[2]  (x[8..11])
//   offset 0x0C (W): latch A[3]  (x[12..15])
//   offset 0x10 (W): latch B[0]  (w[0..3])
//   offset 0x14 (W): latch B[1]  (w[4..7])
//   offset 0x18 (W): latch B[2]  (w[8..11])
//   offset 0x1C (W): latch B[3]  (w[12..15])
//   offset 0x20 (R): dot16 = Σ_{i=0..3} dot4(A[i], B[i])
//                  = Σ_{k=0..15} sext8(x[k]) * sext8(w[k])
//
// CPU preloads A[0..3] once (4 stores), then per j: writes B[0..3] (4 stores),
// reads result (1 load) = 5 transactions for 16 MACs (vs 8 for 2×dot4).
// Total transactions: 248 (vs 384 with 4-A single-B, vs 512 original).
//
// 16 multipliers, 4 add trees + final sum. Combinational read + registered writes.
/* verilator public_module */
module p3_dot4 (
  input  wire        clk,
  input  wire        reset,
  input  wire        io_cyc,
  input  wire        io_stb,
  input  wire        io_we,
  input  wire [4:0]  io_adr,
  input  wire [31:0] io_dat_mosi,
  input  wire [3:0]  io_sel,
  output wire        io_ack,
  output wire [31:0] io_dat_miso
);
  reg [31:0] op_a0, op_a1, op_a2, op_a3;
  reg [31:0] op_b0, op_b1, op_b2, op_b3;

  // dot4(A0, B0)
  wire signed [15:0] a0b0_0 = $signed({{24{op_a0[7]}},  op_a0[7:0]})   * $signed({{24{op_b0[7]}},  op_b0[7:0]});
  wire signed [15:0] a0b0_1 = $signed({{24{op_a0[15]}}, op_a0[15:8]})  * $signed({{24{op_b0[15]}}, op_b0[15:8]});
  wire signed [15:0] a0b0_2 = $signed({{24{op_a0[23]}}, op_a0[23:16]}) * $signed({{24{op_b0[23]}}, op_b0[23:16]});
  wire signed [15:0] a0b0_3 = $signed({{24{op_a0[31]}}, op_a0[31:24]}) * $signed({{24{op_b0[31]}}, op_b0[31:24]});
  wire signed [31:0] d0 = a0b0_0 + a0b0_1 + a0b0_2 + a0b0_3;

  // dot4(A1, B1)
  wire signed [15:0] a1b1_0 = $signed({{24{op_a1[7]}},  op_a1[7:0]})   * $signed({{24{op_b1[7]}},  op_b1[7:0]});
  wire signed [15:0] a1b1_1 = $signed({{24{op_a1[15]}}, op_a1[15:8]})  * $signed({{24{op_b1[15]}}, op_b1[15:8]});
  wire signed [15:0] a1b1_2 = $signed({{24{op_a1[23]}}, op_a1[23:16]}) * $signed({{24{op_b1[23]}}, op_b1[23:16]});
  wire signed [15:0] a1b1_3 = $signed({{24{op_a1[31]}}, op_a1[31:24]}) * $signed({{24{op_b1[31]}}, op_b1[31:24]});
  wire signed [31:0] d1 = a1b1_0 + a1b1_1 + a1b1_2 + a1b1_3;

  // dot4(A2, B2)
  wire signed [15:0] a2b2_0 = $signed({{24{op_a2[7]}},  op_a2[7:0]})   * $signed({{24{op_b2[7]}},  op_b2[7:0]});
  wire signed [15:0] a2b2_1 = $signed({{24{op_a2[15]}}, op_a2[15:8]})  * $signed({{24{op_b2[15]}}, op_b2[15:8]});
  wire signed [15:0] a2b2_2 = $signed({{24{op_a2[23]}}, op_a2[23:16]}) * $signed({{24{op_b2[23]}}, op_b2[23:16]});
  wire signed [15:0] a2b2_3 = $signed({{24{op_a2[31]}}, op_a2[31:24]}) * $signed({{24{op_b2[31]}}, op_b2[31:24]});
  wire signed [31:0] d2 = a2b2_0 + a2b2_1 + a2b2_2 + a2b2_3;

  // dot4(A3, B3)
  wire signed [15:0] a3b3_0 = $signed({{24{op_a3[7]}},  op_a3[7:0]})   * $signed({{24{op_b3[7]}},  op_b3[7:0]});
  wire signed [15:0] a3b3_1 = $signed({{24{op_a3[15]}}, op_a3[15:8]})  * $signed({{24{op_b3[15]}}, op_b3[15:8]});
  wire signed [15:0] a3b3_2 = $signed({{24{op_a3[23]}}, op_a3[23:16]}) * $signed({{24{op_b3[23]}}, op_b3[23:16]});
  wire signed [15:0] a3b3_3 = $signed({{24{op_a3[31]}}, op_a3[31:24]}) * $signed({{24{op_b3[31]}}, op_b3[31:24]});
  wire signed [31:0] d3 = a3b3_0 + a3b3_1 + a3b3_2 + a3b3_3;

  // Final sum: dot16 = d0 + d1 + d2 + d3
  wire signed [31:0] dot16 = d0 + d1 + d2 + d3;

  assign io_ack = io_cyc & io_stb;
  // Read: 0x20 returns dot16; other addresses return dot16 (default)
  assign io_dat_miso = dot16;

  always @(posedge clk) begin
    if (reset) begin
      op_a0 <= 32'h0; op_a1 <= 32'h0; op_a2 <= 32'h0; op_a3 <= 32'h0;
      op_b0 <= 32'h0; op_b1 <= 32'h0; op_b2 <= 32'h0; op_b3 <= 32'h0;
    end else if (io_cyc & io_stb & io_we) begin
      case (io_adr[2:0])
        3'd0: op_a0 <= io_dat_mosi;  // 0x00
        3'd1: op_a1 <= io_dat_mosi;  // 0x04
        3'd2: op_a2 <= io_dat_mosi;  // 0x08
        3'd3: op_a3 <= io_dat_mosi;  // 0x0C
        3'd4: op_b0 <= io_dat_mosi;  // 0x10
        3'd5: op_b1 <= io_dat_mosi;  // 0x14
        3'd6: op_b2 <= io_dat_mosi;  // 0x18
        3'd7: op_b3 <= io_dat_mosi;  // 0x1C
      endcase
    end
  end
endmodule
