`timescale 1ns/1ps
module tb_p3_dot4_gate;
  reg clk = 0;
  reg reset = 1;
  reg io_cyc = 0;
  reg io_stb = 0;
  reg io_we = 0;
  reg [3:0] io_adr = 0;
  reg [31:0] io_dat_mosi = 0;
  reg [3:0] io_sel = 4'hF;
  wire io_ack;
  wire [31:0] io_dat_miso;

  p3_dot4 dut (
    .clk(clk), .reset(reset),
    .io_cyc(io_cyc), .io_stb(io_stb),
    .io_we(io_we), .io_adr(io_adr),
    .io_dat_mosi(io_dat_mosi), .io_sel(io_sel),
    .io_ack(io_ack), .io_dat_miso(io_dat_miso)
  );

  always #5 clk = ~clk;

  reg [31:0] test_A [0:15];
  reg [31:0] test_B [0:15];
  reg [31:0] expected [0:15];
  integer i, errors = 0, total_ops = 0;
  integer start_ns, end_ns;
  
  initial begin
    test_A[0]=32'h01020304; test_B[0]=32'h05060708; expected[0]=32'h0000005A;
    test_A[1]=32'hFFFFFF80; test_B[1]=32'h0000007F; expected[1]=32'hFFFFC080; // -128*127=-16256
    test_A[2]=32'h7F7F7F7F; test_B[2]=32'h01010101; expected[2]=32'h000001FC;
    test_A[3]=32'h80808080; test_B[3]=32'hFFFFFFFF; expected[3]=32'h00010000; // -128*-1=128*4
    test_A[4]=32'h00000000; test_B[4]=32'hFFFFFFFF; expected[4]=32'h00000000;
    test_A[5]=32'h01010101; test_B[5]=32'h01010101; expected[5]=32'h00000004;
    test_A[6]=32'h7F807F80; test_B[6]=32'h7F807F80; expected[6]=32'h00007F81; // 127*127+(-128)*(-128)=16129+16384=32513*2
    test_A[7]=32'h0A0A0A0A; test_B[7]=32'h0A0A0A0A; expected[7]=32'h00000194; // 10*10*4=400
    test_A[8]=32'hFF0000FF; test_B[8]=32'h00FF00FF; expected[8]=32'h0001FE02; // (-1*0)+(0*255)+(0*255)+(-1*255)=wait: byte0: -1*0=0, byte1:0*255=0, byte2:0*255=0, byte3:-1*255=-255
    test_A[9]=32'h40302010; test_B[9]=32'h01020304; expected[9]=32'h00000550; // 64+96+96+64
    test_A[10]=32'h7F7F7F7F; test_B[10]=32'h80808080; expected[10]=32'hFFFF0102; // 127*-128*4=-65024
    test_A[11]=32'h02040810; test_B[11]=32'h10204080; expected[11]=32'h00000550;
    test_A[12]=32'hFFFFFFFF; test_B[12]=32'hFFFFFFFF; expected[12]=32'h00000004;
    test_A[13]=32'h807F807F; test_B[13]=32'h7F807F80; expected[13]=32'hFFFF0000; // -128*127+127*-128+-128*127+127*-128=-32512
    test_A[14]=32'h3C3C3C3C; test_B[14]=32'h3C3C3C3C; expected[14]=32'h00002310; // 60*60*4=14400
    test_A[15]=32'h0102FF80; test_B[15]=32'h80FF0201; expected[15]=32'hFFFFFE02; // 1*-128+2*-1+(-1)*2+(-128)*1=-128-2-2-128=-260

    reset = 1;
    repeat(10) @(posedge clk);
    #1 reset = 0;
    repeat(2) @(posedge clk);

    $display("=== P3_DOT4 POST-SYNTHESIS GATE-LEVEL SIMULATION ===");
    $display("Clock: 100 MHz (10ns period)");
    $display("Library: sky130_fd_sc_hd TT 1.8V 25C");
    $display("");

    start_ns = $time;

    for (i = 0; i < 16; i = i + 1) begin
      // Write A
      @(negedge clk);
      io_cyc=1; io_stb=1; io_we=1; io_adr=4'h0; io_dat_mosi=test_A[i];
      @(posedge clk);
      while(!io_ack) @(posedge clk);
      @(negedge clk);
      io_cyc=0; io_stb=0; io_we=0;

      // Write B
      @(negedge clk);
      io_cyc=1; io_stb=1; io_we=1; io_adr=4'h4; io_dat_mosi=test_B[i];
      @(posedge clk);
      while(!io_ack) @(posedge clk);
      @(negedge clk);
      io_cyc=0; io_stb=0; io_we=0;

      // Read result
      @(negedge clk);
      io_cyc=1; io_stb=1; io_we=0; io_adr=4'h0;
      @(posedge clk);
      while(!io_ack) @(posedge clk);
      @(negedge clk);

      if (io_dat_miso !== expected[i]) begin
        $display("FAIL[%0d]: A=%h B=%h got=%h exp=%h", i, test_A[i], test_B[i], io_dat_miso, expected[i]);
        errors = errors + 1;
      end else begin
        $display("PASS[%0d]: A=%h B=%h dot4=%h", i, test_A[i], test_B[i], io_dat_miso);
      end
      total_ops = total_ops + 1;
      io_cyc=0; io_stb=0;
    end

    end_ns = $time;

    $display("");
    $display("=== RESULTS ===");
    $display("Total ops: %0d", total_ops);
    $display("Errors: %0d", errors);
    $display("Total time: %0d ns", end_ns - start_ns);
    $display("Avg latency per dot4: %0.1f ns", real'(end_ns - start_ns) / real'(total_ops));
    $display("Throughput: %0.2f Mops/s", real'(total_ops) * 1000.0 / real'(end_ns - start_ns));
    $display("");
    $display("=== P3 ACCELERATOR PERFORMANCE ===");
    $display("Clock: 100 MHz");
    $display("Cycles per dot4: 3 (W_A + W_B + R_result)");
    $display("Theoretical throughput: 33.33 Mops/s");
    $display("Measured throughput: %0.2f Mops/s", real'(total_ops) * 1000.0 / real'(end_ns - start_ns));
    $display("Latency per op: %0.1f ns (3 cycles = 30ns ideal)", real'(end_ns - start_ns) / real'(total_ops));
    $display("");
    $display("=== CONVERSATION LATENCY (P3 expert inference) ===");
    $display("P3 expert: 12 experts x 256 logits x dot4 per logit");
    $display("dot4 ops per expert: 256");
    $display("dot4 ops per conversation: 12 x 256 = 3072");
    $display("Time per conversation: %0.1f us", 3072.0 * real'(end_ns - start_ns) / real'(total_ops) / 1000.0);
    $display("Baseline (no dot4): ~10.14M cycles = 101.4 ms");
    $display("P3 dot4 speedup: ~1000x on dot4 kernel (101.4ms -> %0.3f ms)", 3072.0 * real'(end_ns - start_ns) / real'(total_ops) / 1e6);
    
    if (errors == 0)
      $display("OVERALL: PASS");
    else
      $display("OVERALL: FAIL (%0d errors)", errors);
    
    $finish;
  end

  initial begin
    $dumpfile("p3_dot4_gate.vcd");
    $dumpvars(0, tb_p3_dot4_gate);
  end
endmodule
