// iverilog testbench for p3_dot4 (dot16) hardware functional verification.
// Tests: write A[0..3] and B[0..3], read dot16 result, compare with expected.
// Usage: iverilog -o tb_dot4 p3_dot4.v tb_dot4.v && vvp tb_dot4

`timescale 1ns/1ps

module tb_dot4;
    reg clk = 0;
    reg reset = 1;
    reg io_cyc = 0, io_stb = 0, io_we = 0;
    reg [4:0] io_adr = 0;
    reg [31:0] io_dat_mosi = 0;
    reg [3:0] io_sel = 0;
    wire io_ack;
    wire [31:0] io_dat_miso;

    p3_dot4 dut(
        .clk(clk), .reset(reset),
        .io_cyc(io_cyc), .io_stb(io_stb), .io_we(io_we),
        .io_adr(io_adr), .io_dat_mosi(io_dat_mosi), .io_sel(io_sel),
        .io_ack(io_ack), .io_dat_miso(io_dat_miso)
    );

    always #5 clk = ~clk;

    // Wishbone transaction helper
    task wb_write;
        input [4:0] addr;
        input [31:0] data;
        begin
            @(negedge clk);
            io_cyc = 1; io_stb = 1; io_we = 1;
            io_adr = addr; io_dat_mosi = data; io_sel = 4'hf;
            @(posedge clk);
            while (!io_ack) @(posedge clk);
            @(negedge clk);
            io_cyc = 0; io_stb = 0; io_we = 0;
        end
    endtask

    task wb_read;
        input [4:0] addr;
        output [31:0] data;
        begin
            @(negedge clk);
            io_cyc = 1; io_stb = 1; io_we = 0;
            io_adr = addr; io_sel = 4'hf;
            @(posedge clk);
            while (!io_ack) @(posedge clk);
            data = io_dat_miso;
            @(negedge clk);
            io_cyc = 0; io_stb = 0;
        end
    endtask

    integer errors = 0;
    reg [31:0] result;

    // Test vectors: A[0..3] and B[0..3] packed as 4×INT8
    // p3_dot4 uses WORD addresses (0-8), not byte addresses
    // 0=A[0], 1=A[1], 2=A[2], 3=A[3], 4=B[0], 5=B[1], 6=B[2], 7=B[3], 8=result
    
    // Test 1: identity (A=B, all 1s) -> dot = 16
    // A[0]=0x01010101, A[1]=0x01010101, A[2]=0x01010101, A[3]=0x01010101
    // B[0..3] = same
    // Expected: 16 * (1*1) = 16

    // Test 2: simple values
    // A[0]=0x02020202 (4×2), B[0]=0x03030303 (4×3) -> each product = 6
    // A[1..3]=A[0], B[1..3]=B[0] -> 16 products of 6 = 96

    // Test 3: negative values
    // A[0]=0xFF (=-1 in sext8), B[0]=0xFF (=-1) -> product = 1
    // A[0]=0xFFFFFF00 (bytes: 0,-1,-1,-1), B[0]=0xFFFFFF00 -> products: 0,1,1,1 = 3
    
    integer i;
    reg [31:0] expected;

    initial begin
        // Reset
        reset = 1;
        repeat(4) @(posedge clk);
        reset = 0;
        repeat(2) @(posedge clk);

        $display("=== p3_dot4 (dot16) functional test ===");

        // Test 1: all 1s
        $display("Test 1: all 1s (expected dot=16)");
        wb_write(5'h00, 32'h01010101); // A[0]
        wb_write(5'h01, 32'h01010101); // A[1]
        wb_write(5'h02, 32'h01010101); // A[2]
        wb_write(5'h03, 32'h01010101); // A[3]
        wb_write(5'h04, 32'h01010101); // B[0]
        wb_write(5'h05, 32'h01010101); // B[1]
        wb_write(5'h06, 32'h01010101); // B[2]
        wb_write(5'h07, 32'h01010101); // B[3]
        wb_read(5'h08, result);
        expected = 32'd16;
        $display("  result=%0d expected=%0d %s", result, expected, (result === expected) ? "PASS" : "FAIL");
        if (result !== expected) errors = errors + 1;

        // Test 2: 2×3=6, 16 products -> 96
        $display("Test 2: 2*3*16 (expected dot=96)");
        wb_write(5'h00, 32'h02020202);
        wb_write(5'h01, 32'h02020202);
        wb_write(5'h02, 32'h02020202);
        wb_write(5'h03, 32'h02020202);
        wb_write(5'h04, 32'h03030303);
        wb_write(5'h05, 32'h03030303);
        wb_write(5'h06, 32'h03030303);
        wb_write(5'h07, 32'h03030303);
        wb_read(5'h08, result);
        expected = 32'd96;
        $display("  result=%0d expected=%0d %s", result, expected, (result === expected) ? "PASS" : "FAIL");
        if (result !== expected) errors = errors + 1;

        // Test 3: mixed positive/negative
        // A[0] = {1, -1, 2, -2} = 0x01FF02FE
        // B[0] = {1, 1, 1, 1} = 0x01010101
        // products: 1*1 + (-1)*1 + 2*1 + (-2)*1 = 0
        // A[1..3] = 0 (no contribution)
        $display("Test 3: mixed signs (expected dot=0)");
        wb_write(5'h00, 32'h01FF02FE);
        wb_write(5'h01, 32'h0);
        wb_write(5'h02, 32'h0);
        wb_write(5'h03, 32'h0);
        wb_write(5'h04, 32'h01010101);
        wb_write(5'h05, 32'h0);
        wb_write(5'h06, 32'h0);
        wb_write(5'h07, 32'h0);
        wb_read(5'h08, result);
        expected = 32'd0;
        $display("  result=%0d expected=%0d %s", result, expected, (result === expected) ? "PASS" : "FAIL");
        if (result !== expected) errors = errors + 1;

        // Test 4: max positive product
        // A[0] = {127, 127, 127, 127} = 0x7F7F7F7F
        // B[0] = {127, 127, 127, 127}
        // product per byte = 127*127 = 16129, 4 bytes = 64516
        // A[1..3]=0, so dot = 64516
        $display("Test 4: max positive (expected dot=64516)");
        wb_write(5'h00, 32'h7F7F7F7F);
        wb_write(5'h01, 32'h0);
        wb_write(5'h02, 32'h0);
        wb_write(5'h03, 32'h0);
        wb_write(5'h04, 32'h7F7F7F7F);
        wb_write(5'h05, 32'h0);
        wb_write(5'h06, 32'h0);
        wb_write(5'h07, 32'h0);
        wb_read(5'h08, result);
        expected = 32'd64516;
        $display("  result=%0d expected=%0d %s", result, expected, (result === expected) ? "PASS" : "FAIL");
        if (result !== expected) errors = errors + 1;

        // Test 5: negative product
        // A[0] = {-128, -128, -128, -128} = 0x80808080
        // B[0] = {1, 1, 1, 1} = 0x01010101
        // product per byte = (-128)*1 = -128, 4 bytes = -512
        $display("Test 5: negative product (expected dot=-512)");
        wb_write(5'h00, 32'h80808080);
        wb_write(5'h01, 32'h0);
        wb_write(5'h02, 32'h0);
        wb_write(5'h03, 32'h0);
        wb_write(5'h04, 32'h01010101);
        wb_write(5'h05, 32'h0);
        wb_write(5'h06, 32'h0);
        wb_write(5'h07, 32'h0);
        wb_read(5'h08, result);
        expected = 32'hFFFFFE00; // -512 in 32-bit two's complement
        $display("  result=%0d expected=%0d %s", result, expected, (result === expected) ? "PASS" : "FAIL");
        if (result !== expected) errors = errors + 1;

        // Summary
        $display("=== SUMMARY: %0d errors ===", errors);
        if (errors == 0)
            $display("ALL TESTS PASSED");
        else
            $display("TESTS FAILED");
        $finish;
    end
endmodule
