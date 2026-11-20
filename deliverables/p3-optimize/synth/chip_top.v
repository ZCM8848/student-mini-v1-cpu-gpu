// chip_top: optimized P3 chip = VexRiscv CPU core + p3_dot4 (on dBus @ 0xF0001000).
// The VexRiscv's internal caches/regfile use the vortex_sp_32x1024_w4 SRAM macros
// (blackbox). The dot4 is decoded on the dBus at byte address 0xF0001000
// (Wishbone word address 0x3C000000>>2). iBus and the non-dot4 dBus go to chip
// pins (SoC glue / external memory). clk+reset common.
module chip_top (
  input  wire        clk,
  input  wire        reset,
  // instruction bus (to external instruction memory / SoC)
  output wire        iBus_CYC, iBus_STB, iBus_WE,
  output wire [29:0] iBus_ADR,
  input  wire [31:0] iBus_DAT_MISO,
  output wire [3:0]  iBus_SEL,
  input  wire        iBus_ACK,
  input  wire        iBus_ERR,
  // data bus (to external data memory / SoC) -- what isn't decoded to dot4
  output wire        dBus_CYC, dBus_STB, dBus_WE,
  output wire [29:0] dBus_ADR,
  input  wire [31:0] dBus_DAT_MISO,
  output wire [31:0] dBus_DAT_MOSI,
  output wire [3:0]  dBus_SEL,
  input  wire        dBus_ACK,
  input  wire        dBus_ERR,
  // timer/external interrupts
  input  wire        timerInterrupt,
  input  wire        softwareInterrupt,
  input  wire [31:0] externalInterruptArray
);
  // VexRiscv internal iBus/dBus nets
  wire        v_iCYC, v_iSTB, v_iWE, v_iACK, v_iERR;
  wire [29:0] v_iADR; wire [31:0] v_iDAT_MISO, v_iDAT_MOSI; wire [3:0] v_iSEL;
  wire        v_dCYC, v_dSTB, v_dWE, v_dACK, v_dERR;
  wire [29:0] v_dADR; wire [31:0] v_dDAT_MISO, v_dDAT_MOSI; wire [3:0] v_dSEL;

  VexRiscv cpu (
    .clk(clk), .reset(reset),
    .timerInterrupt(timerInterrupt), .softwareInterrupt(softwareInterrupt),
    .externalInterruptArray(externalInterruptArray),
    .iBusWishbone_CYC(v_iCYC), .iBusWishbone_STB(v_iSTB), .iBusWishbone_ACK(v_iACK),
    .iBusWishbone_WE(v_iWE), .iBusWishbone_ADR(v_iADR),
    .iBusWishbone_DAT_MISO(v_iDAT_MISO), .iBusWishbone_DAT_MOSI(v_iDAT_MOSI),
    .iBusWishbone_SEL(v_iSEL), .iBusWishbone_ERR(v_iERR),
    .iBusWishbone_CTI(/*nc*/), .iBusWishbone_BTE(/*nc*/),
    .dBusWishbone_CYC(v_dCYC), .dBusWishbone_STB(v_dSTB), .dBusWishbone_ACK(v_dACK),
    .dBusWishbone_WE(v_dWE), .dBusWishbone_ADR(v_dADR),
    .dBusWishbone_DAT_MISO(v_dDAT_MISO), .dBusWishbone_DAT_MOSI(v_dDAT_MOSI),
    .dBusWishbone_SEL(v_dSEL), .dBusWishbone_ERR(v_dERR),
    .dBusWishbone_CTI(/*nc*/), .dBusWishbone_BTE(/*nc*/)
  );

  // dot4 decode: byte addr 0xF0001000 => Wishbone word addr 0x3C000400
  wire dot4_sel = v_dCYC & v_dSTB & (v_dADR[29:4] == 26'h3C00040);

  // mux dBus between dot4 and external
  wire dBus_to_ext = v_dCYC & ~dot4_sel;

  wire dot4_ack; wire [31:0] dot4_read;
  p3_dot4 dot4 (
    .clk(clk), .reset(reset),
    .io_cyc(dot4_sel),
    .io_stb(dot4_sel),
    .io_we(v_dWE),
    .io_adr({2'h0, v_dADR[3:0]}),
    .io_dat_mosi(v_dDAT_MOSI),
    .io_sel(v_dSEL),
    .io_ack(dot4_ack),
    .io_dat_miso(dot4_read)
  );

  // external dBus (non-dot4)
  assign dBus_CYC = v_dCYC & ~dot4_sel;
  assign dBus_STB = v_dSTB & ~dot4_sel;
  assign dBus_WE = v_dWE;
  assign dBus_ADR = v_dADR;
  assign dBus_DAT_MOSI = v_dDAT_MOSI;
  assign dBus_SEL = v_d_SEL;
  // VexRiscv dBus DAT_MISO/ACK: from external dBus OR dot4
  assign v_dDAT_MISO = dot4_sel ? dot4_read : dBus_DAT_MISO;
  assign v_dACK = dot4_sel ? dot4_ack : dBus_ACK;
  assign v_dERR = dot4_sel ? 1'b0 : dBus_ERR;

  // iBus straight to external
  assign iBus_CYC = v_iCYC; assign iBus_STB = v_iSTB; assign iBus_WE = v_iWE;
  assign iBus_ADR = v_iADR; assign iBus_SEL = v_iSEL; assign iBus_DAT_MOSI = v_iDAT_MOSI;
  assign v_iDAT_MISO = iBus_DAT_MISO; assign v_iACK = iBus_ACK; assign v_iERR = iBus_ERR;
endmodule
