// Exact LiteDRAM DFI simulation behavioral model matching sim.v (dfiphasemodel + bankmodel0..3
// + 4-stage new_banks_read0..3 pipeline) with ROW_BANK_COL address mapping verified from
// soc_macro_pincmp.v ({addr[23:11], bank[1:0]=addr[10:9], col[8:0]}).
module dfi_sdram_model #(
    parameter integer AW = 20 // 2^20 * 16B = 16 MiB (offset 0x000000..0xFFFFFF)
) (
    input  wire         sys_clk,
    input  wire         dfi_p0_act_n,
    input  wire [12:0]  dfi_p0_address,
    input  wire [1:0]   dfi_p0_bank,
    input  wire         dfi_p0_cas_n,
    input  wire         dfi_p0_cke,
    input  wire         dfi_p0_cs_n,
    input  wire         dfi_p0_odt,
    input  wire         dfi_p0_ras_n,
    input  wire         dfi_p0_rddata_en,
    output wire [127:0] dfi_p0_rddata,
    output wire         dfi_p0_rddata_valid,
    input  wire         dfi_p0_reset_n,
    input  wire         dfi_p0_we_n,
    input  wire [127:0] dfi_p0_wrdata,
    input  wire         dfi_p0_wrdata_en,
    input  wire [15:0]  dfi_p0_wrdata_mask
);
    localparam integer DEPTH = 1 << AW;
    reg [127:0] mem [0:DEPTH-1] /* verilator public */;

    reg        bank_active [0:3];
    reg [12:0] bank_row    [0:3];

    reg         read_pipe_v [0:3];
    reg [127:0] read_pipe_d [0:3];

    wire cmd_en   = ~dfi_p0_cs_n & dfi_p0_cke;
    wire do_act   = cmd_en & ~dfi_p0_ras_n &  dfi_p0_cas_n &  dfi_p0_we_n;
    wire do_pre   = cmd_en & ~dfi_p0_ras_n &  dfi_p0_cas_n & ~dfi_p0_we_n;
    wire do_read  = cmd_en &  dfi_p0_ras_n & ~dfi_p0_cas_n &  dfi_p0_we_n;
    wire do_write = cmd_en &  dfi_p0_ras_n & ~dfi_p0_cas_n & ~dfi_p0_we_n;

    wire [1:0]   b = dfi_p0_bank;
    wire [8:0]   col = dfi_p0_address[8:0];
    wire [AW-1:0] linear_idx = {bank_row[b][AW-12:0], b, col};

    wire         cur_rd_valid = do_read & bank_active[b];
    wire [127:0] cur_rd_data  = cur_rd_valid ? mem[linear_idx] : 128'd0;

    assign dfi_p0_rddata_valid = read_pipe_v[3];
    assign dfi_p0_rddata       = read_pipe_d[3];

    integer i;
    initial begin
        for (i = 0; i < 4; i = i + 1) begin
            bank_active[i] = 1'b0;
            bank_row[i]    = 13'd0;
            read_pipe_v[i] = 1'b0;
            read_pipe_d[i] = 128'd0;
        end
    end

    always @(posedge sys_clk) begin
        // 4-stage read pipeline matching sim.v new_banks_read0..3
        read_pipe_v[0] <= cur_rd_valid;
        read_pipe_d[0] <= cur_rd_data;
        read_pipe_v[1] <= read_pipe_v[0];
        read_pipe_d[1] <= read_pipe_d[0];
        read_pipe_v[2] <= read_pipe_v[1];
        read_pipe_d[2] <= read_pipe_d[1];
        read_pipe_v[3] <= read_pipe_v[2];
        read_pipe_d[3] <= read_pipe_d[2];

        // Bank activate / precharge matching sim.v
        for (i = 0; i < 4; i = i + 1) begin
            if (do_pre && (b == i[1:0] || dfi_p0_address[10])) begin
                bank_active[i] <= 1'b0;
            end else if (do_act && (b == i[1:0])) begin
                bank_active[i] <= 1'b1;
                bank_row[i]    <= dfi_p0_address;
            end
        end

        // Masked write matching sim.v bankmodel*_write_port_we
        if (do_write && bank_active[b]) begin
            for (i = 0; i < 16; i = i + 1) begin
                if (!dfi_p0_wrdata_mask[i]) begin
                    mem[linear_idx][i*8 +: 8] <= dfi_p0_wrdata[i*8 +: 8];
                end
            end
        end
    end
endmodule
