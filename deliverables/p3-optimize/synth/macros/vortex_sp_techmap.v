// techmap: map the yosys memory_libmap cell $__VORTEX_SP_32x1024_ to the
// vortex_sp_32x1024_w4 hard macro instance. Port names follow the memlib
// sw+sr port layout (CLK, EN, ADDR, DATA, [WMASK] for write; CLK, EN, ADDR, DATA for read).
(* techmap_simplemap *)
module \$__VORTEX_SP_32x1024_ (
    input CLK0,
    input EN0,
    input [9:0] ADDR0,
    input [31:0] DIN0,
    input [3:0] BE0,
    input CLK1,
    input EN1,
    input [9:0] ADDR1,
    output [31:0] DOUT1
);
  vortex_sp_32x1024_w4 _TECHMAP_REPLACE_ (
    .clk0(CLK0), .csb0(~EN0), .wmask0(BE0), .addr0(ADDR0), .din0(DIN0),
    .clk1(CLK1), .csb1(~EN1), .addr1(ADDR1), .dout1(DOUT1)
  );
endmodule
