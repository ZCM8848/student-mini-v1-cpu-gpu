// Exact RTL wrapper combining modified VexRiscv (m2sPipe bypass) + real p3_dot4.v (16-MAC dot16)
// using the exact dBus Wishbone intercept and reset polarity from soc_macro_pincmp.v.
module p3_core_dot16_top (
  input  wire        clk,
  input  wire        reset,
  // Instruction Wishbone bus
  output wire        iBusWishbone_CYC,
  output wire        iBusWishbone_STB,
  input  wire        iBusWishbone_ACK,
  output wire        iBusWishbone_WE,
  output wire [29:0] iBusWishbone_ADR,
  input  wire [31:0] iBusWishbone_DAT_MISO,
  output wire [31:0] iBusWishbone_DAT_MOSI,
  output wire [3:0]  iBusWishbone_SEL,
  input  wire        iBusWishbone_ERR,
  output wire [2:0]  iBusWishbone_CTI,
  output wire [1:0]  iBusWishbone_BTE,
  // External Data Wishbone bus (dot4_sel transactions are intercepted & masked off external bus)
  output wire        ext_dBus_CYC,
  output wire        ext_dBus_STB,
  input  wire        ext_dBus_ACK,
  output wire        ext_dBus_WE,
  output wire [29:0] ext_dBus_ADR,
  input  wire [31:0] ext_dBus_DAT_MISO,
  output wire [31:0] ext_dBus_DAT_MOSI,
  output wire [3:0]  ext_dBus_SEL,
  input  wire        ext_dBus_ERR,
  output wire [2:0]  ext_dBus_CTI,
  output wire [1:0]  ext_dBus_BTE,
  // Observable dot4 hit strobe for testbench accounting
  output wire        dot4_hit_o
);
  wire        dbus_cyc, dbus_stb, dbus_we;
  wire [29:0] dbus_adr;
  wire [31:0] dbus_dat_mosi;
  wire [3:0]  dbus_sel;
  wire [2:0]  dbus_cti;
  wire [1:0]  dbus_bte;

  wire        dot4_sel = dbus_cyc & dbus_stb & (dbus_adr[29:4] == 26'h3C00040);
  wire [31:0] dot4_rdata;
  wire        dot4_ack;

  p3_dot4 dot4_inst (
    .clk        (clk),
    .reset      (reset),
    .io_cyc     (dot4_sel),
    .io_stb     (dot4_sel),
    .io_we      (dbus_we),
    .io_adr     ({1'b0, dbus_adr[3:0]}),
    .io_dat_mosi(dbus_dat_mosi),
    .io_sel     (dbus_sel),
    .io_ack     (dot4_ack),
    .io_dat_miso(dot4_rdata)
  );

  // Exact same masking as soc_macro_pincmp.v: dot4 transactions never leak to external Wishbone slaves
  assign ext_dBus_CYC      = dbus_cyc & (~dot4_sel);
  assign ext_dBus_STB      = dbus_stb & (~dot4_sel);
  assign ext_dBus_WE       = dbus_we;
  assign ext_dBus_ADR      = dbus_adr;
  assign ext_dBus_DAT_MOSI = dbus_dat_mosi;
  assign ext_dBus_SEL      = dbus_sel;
  assign ext_dBus_CTI      = dbus_cti;
  assign ext_dBus_BTE      = dbus_bte;
  assign dot4_hit_o        = dot4_sel;

  wire [31:0] dbus_dat_miso = dot4_sel ? dot4_rdata : ext_dBus_DAT_MISO;
  wire        dbus_ack      = dot4_sel ? dot4_ack   : ext_dBus_ACK;
  wire        dbus_err      = dot4_sel ? 1'b0       : ext_dBus_ERR;

  VexRiscv u_cpu (
    .clk                    (clk),
    .reset                  (reset),
    .externalResetVector    (32'h00000000),
    .timerInterrupt         (1'b0),
    .softwareInterrupt      (1'b0),
    .externalInterruptArray (32'h00000000),
    .iBusWishbone_CYC       (iBusWishbone_CYC),
    .iBusWishbone_STB       (iBusWishbone_STB),
    .iBusWishbone_ACK       (iBusWishbone_ACK),
    .iBusWishbone_WE        (iBusWishbone_WE),
    .iBusWishbone_ADR       (iBusWishbone_ADR),
    .iBusWishbone_DAT_MISO  (iBusWishbone_DAT_MISO),
    .iBusWishbone_DAT_MOSI  (iBusWishbone_DAT_MOSI),
    .iBusWishbone_SEL       (iBusWishbone_SEL),
    .iBusWishbone_ERR       (iBusWishbone_ERR),
    .iBusWishbone_CTI       (iBusWishbone_CTI),
    .iBusWishbone_BTE       (iBusWishbone_BTE),
    .dBusWishbone_CYC       (dbus_cyc),
    .dBusWishbone_STB       (dbus_stb),
    .dBusWishbone_ACK       (dbus_ack),
    .dBusWishbone_WE        (dbus_we),
    .dBusWishbone_ADR       (dbus_adr),
    .dBusWishbone_DAT_MISO  (dbus_dat_miso),
    .dBusWishbone_DAT_MOSI  (dbus_dat_mosi),
    .dBusWishbone_SEL       (dbus_sel),
    .dBusWishbone_ERR       (dbus_err),
    .dBusWishbone_CTI       (dbus_cti),
    .dBusWishbone_BTE       (dbus_bte)
  );
endmodule
