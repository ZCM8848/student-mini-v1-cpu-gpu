// Behavioral simulation models for hard macros in cpu_student_mini_physical_top_asic
// Used ONLY for Verilator top-level RTL verification of soc_macro_pincmp.v + VexRiscv_macro.v + p3_dot4.v.
module vortex_sp_32x1024_w4 (
  input  wire        clk0,
  input  wire        csb0,
  input  wire [3:0]  wmask0,
  input  wire [9:0]  addr0,
  input  wire [31:0] din0,
  input  wire        clk1,
  input  wire        csb1,
  input  wire [9:0]  addr1,
  output reg  [31:0] dout1
);
  reg [31:0] mem [0:1023];
  integer k;
  initial begin
    for (k = 0; k < 1024; k = k + 1) mem[k] = 32'h0;
    dout1 = 32'h0;
  end
  always @(posedge clk0) begin
    if (!csb0) begin
      if (wmask0[0]) mem[addr0][7:0]   <= din0[7:0];
      if (wmask0[1]) mem[addr0][15:8]  <= din0[15:8];
      if (wmask0[2]) mem[addr0][23:16] <= din0[23:16];
      if (wmask0[3]) mem[addr0][31:24] <= din0[31:24];
    end
  end
  always @(posedge clk1) begin
    if (!csb1) begin
      dout1 <= mem[addr1];
    end
  end
endmodule

`define MAKE_ROM_BANK(NN) \
module student_mini_cpu_rom_bank_``NN ( \
  input  wire        sys_clk, \
  input  wire [8:0]  address, \
  output reg  [31:0] data \
); \
  reg [31:0] mem [0:511] /* verilator public */; \
  integer k; \
  initial begin \
    for (k = 0; k < 512; k = k + 1) mem[k] = 32'h0; \
    $readmemh(`"rom_bank_``NN``.hex`", mem); \
    data = 32'h0; \
  end \
  always @(posedge sys_clk) begin \
    data <= mem[address]; \
  end \
endmodule

`MAKE_ROM_BANK(00)
`MAKE_ROM_BANK(01)
`MAKE_ROM_BANK(02)
`MAKE_ROM_BANK(03)
`MAKE_ROM_BANK(04)
`MAKE_ROM_BANK(05)
`MAKE_ROM_BANK(06)
`MAKE_ROM_BANK(07)
`MAKE_ROM_BANK(08)
`MAKE_ROM_BANK(09)
`MAKE_ROM_BANK(10)
`MAKE_ROM_BANK(11)
`MAKE_ROM_BANK(12)
`MAKE_ROM_BANK(13)
`MAKE_ROM_BANK(14)
`MAKE_ROM_BANK(15)
`MAKE_ROM_BANK(16)
`MAKE_ROM_BANK(17)
`MAKE_ROM_BANK(18)
`MAKE_ROM_BANK(19)
`MAKE_ROM_BANK(20)
`MAKE_ROM_BANK(21)
`MAKE_ROM_BANK(22)
`MAKE_ROM_BANK(23)
`MAKE_ROM_BANK(24)
