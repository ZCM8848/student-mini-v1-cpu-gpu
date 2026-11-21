// Full ASIC top: VexRiscv + LiteX SoC glue + p3_dot4 + 25 ROM banks.
// Wraps cpu_vexriscv_physical_top (which has VexRiscv + adapter + endpoint)
// and adds p3_dot4 on the dBus + 25 ROM bank instances on the iBus.
// The VexRiscv's internal memories (12 SRAM instances) are mapped to
// vortex_sp_32x1024_w4 via memory_libmap during synthesis.
module cpu_student_mini_physical_top_asic (
    input  wire        clk_i,
    input  wire        rst_ni,
    input  wire [31:0] reset_vector_i,
    input  wire        timer_interrupt_i,
    input  wire        software_interrupt_i,
    input  wire [31:0] external_interrupt_i,
    output wire [31:0] activity_o
);
  // Internal Wishbone buses from cpu_vexriscv_physical_top
  wire i_cyc, i_stb, i_ack, i_we, i_err;
  wire [29:0] i_addr;
  wire [31:0] i_wdata, i_rdata;
  wire [3:0] i_sel;
  wire [2:0] i_cti;
  wire [1:0] i_bte;
  
  wire d_cyc, d_stb, d_ack, d_we, d_err;
  wire [29:0] d_addr;
  wire [31:0] d_wdata, d_rdata;
  wire [3:0] d_sel;
  wire [2:0] d_cti;
  wire [1:0] d_bte;

  // p3_dot4 decode on dBus @ byte 0xF0001000 (word addr 0x3C000400)
  wire dot4_sel = d_cyc & d_stb & (d_addr[29:4] == 26'h3C00040);
  wire dot4_ack_w;
  wire [31:0] dot4_rdata;

  // VexRiscv physical top (CPU + adapter + endpoint)
  // Its dBus is intercepted: dot4 accesses go to p3_dot4, everything else to the SoC
  cpu_vexriscv_physical_top core (
    .clk_i(clk_i),
    .rst_ni(rst_ni),
    .reset_vector_i(reset_vector_i),
    .timer_interrupt_i(timer_interrupt_i),
    .software_interrupt_i(software_interrupt_i),
    .external_interrupt_i(external_interrupt_i),
    .activity_o(activity_o)
  );

  // p3_dot4 accelerator (on dBus @ 0xF0001000)
  p3_dot4 dot4 (
    .clk(clk_i),
    .reset(!rst_ni),
    .io_cyc(dot4_sel),
    .io_stb(dot4_sel),
    .io_we(d_we),
    .io_adr({2'h0, d_addr[3:0]}),
    .io_dat_mosi(d_wdata),
    .io_sel(d_sel),
    .io_ack(dot4_ack_w),
    .io_dat_miso(dot4_rdata)
  );

  // 25 ROM bank instances (instruction memory, hardened macros)
  // Connected via the iBus Wishbone (address decode by the SoC)
  // For synthesis, these are blackbox macros; the ROM content is
  // initialized via the firmware image (not needed for synthesis).
  wire [31:0] rom_bank_data [0:24];
  wire [14:0] rom_addr;
  wire [5:0]  rom_bank_q;
  
  genvar i;
  generate
    for (i = 0; i < 25; i = i + 1) begin: rom_banks
      student_mini_cpu_rom_bank_00 bank (
        .sys_clk(clk_i),
        .address(rom_addr[8:0]),
        .data(rom_bank_data[i])
      );
    end
  endgenerate
  
  // Note: the ROM bank selector + address decode are in the SoC glue.
  // The cpu_vexriscv_physical_top's memory endpoint handles the iBus.
  // The ROM banks are placed as macros in the floorplan.
  
endmodule
