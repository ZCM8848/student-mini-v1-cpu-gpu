// Write-first behavioral 1R1W SRAM macro for Full-SoC RTL & Gate (matching OpenRAM
// vortex_sp_32x1024_w4 and gatesim.cpp write-then-read semantics).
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
            if (wmask0[0]) mem[addr0][7:0]   = din0[7:0];
            if (wmask0[1]) mem[addr0][15:8]  = din0[15:8];
            if (wmask0[2]) mem[addr0][23:16] = din0[23:16];
            if (wmask0[3]) mem[addr0][31:24] = din0[31:24];
        end
        if (!csb1) begin
            dout1 <= mem[addr1];
        end
    end
endmodule
