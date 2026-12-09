`define MAKE_ROM_BANK_PLUSARG(NN, IDX) \
module student_mini_cpu_rom_bank_``NN ( \
    input  wire        sys_clk, \
    input  wire [8:0]  address, \
    output reg  [31:0] data \
); \
    reg [31:0] mem [0:511] /* verilator public */; \
    string romdir, fname; \
    integer k; \
    initial begin \
        for (k = 0; k < 512; k = k + 1) mem[k] = 32'h0; \
        data = 32'h0; \
        if ($value$plusargs("ROMDIR=%s", romdir)) begin \
            fname = $sformatf("%s/rom_bank_%02d.hex", romdir, IDX); \
        end else begin \
            fname = $sformatf("rom_bank_%02d.hex", IDX); \
        end \
        $readmemh(fname, mem); \
    end \
    always @(posedge sys_clk) begin \
        data <= mem[address]; \
    end \
endmodule

`MAKE_ROM_BANK_PLUSARG(00, 0)
`MAKE_ROM_BANK_PLUSARG(01, 1)
`MAKE_ROM_BANK_PLUSARG(02, 2)
`MAKE_ROM_BANK_PLUSARG(03, 3)
`MAKE_ROM_BANK_PLUSARG(04, 4)
`MAKE_ROM_BANK_PLUSARG(05, 5)
`MAKE_ROM_BANK_PLUSARG(06, 6)
`MAKE_ROM_BANK_PLUSARG(07, 7)
`MAKE_ROM_BANK_PLUSARG(08, 8)
`MAKE_ROM_BANK_PLUSARG(09, 9)
`MAKE_ROM_BANK_PLUSARG(10, 10)
`MAKE_ROM_BANK_PLUSARG(11, 11)
`MAKE_ROM_BANK_PLUSARG(12, 12)
`MAKE_ROM_BANK_PLUSARG(13, 13)
`MAKE_ROM_BANK_PLUSARG(14, 14)
`MAKE_ROM_BANK_PLUSARG(15, 15)
`MAKE_ROM_BANK_PLUSARG(16, 16)
`MAKE_ROM_BANK_PLUSARG(17, 17)
`MAKE_ROM_BANK_PLUSARG(18, 18)
`MAKE_ROM_BANK_PLUSARG(19, 19)
`MAKE_ROM_BANK_PLUSARG(20, 20)
`MAKE_ROM_BANK_PLUSARG(21, 21)
`MAKE_ROM_BANK_PLUSARG(22, 22)
`MAKE_ROM_BANK_PLUSARG(23, 23)
`MAKE_ROM_BANK_PLUSARG(24, 24)
