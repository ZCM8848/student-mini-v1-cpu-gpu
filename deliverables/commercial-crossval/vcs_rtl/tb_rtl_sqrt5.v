`timescale 1ns/1ps
// VCS RTL functional sim of CPU "根号五等于几" (LiteX CourseSimSoC sim.v).
// Firmware (BIOS + sqrt5 native image) is preloaded via sim.v $readmemh
// (sim_rom.init + sim_mem_1..4.init). Prompt is baked into the image.
// TB only: generate sys_clk, capture UART output, detect "COMPLETE" marker.
module tb_rtl_sqrt5;
  reg         sys_clk = 0;
  reg  [7:0]  serial_sink_data = 8'h0;
  wire        serial_sink_ready;
  reg         serial_sink_valid = 1'b0;
  wire [7:0]  serial_source_data;
  reg         serial_source_ready = 1'b1;
  wire        serial_source_valid;
  wire        sim_trace;

  integer fd;
  integer cyc = 0;
  integer nbytes = 0;

  // 7-byte history for "COMPLETE" detection (C O M P L E T E)
  // when newest byte=E and hist = T E L P M O C (hist[0]=newest..hist[6]=oldest)
  reg [7:0] h0,h1,h2,h3,h4,h5,h6;
  reg       done = 0;

  sim dut (
    .serial_sink_data(serial_sink_data), .serial_sink_ready(serial_sink_ready),
    .serial_sink_valid(serial_sink_valid), .serial_source_data(serial_source_data),
    .serial_source_ready(serial_source_ready), .serial_source_valid(serial_source_valid),
    .sim_trace(sim_trace), .sys_clk(sys_clk)
  );

  always #5 sys_clk = ~sys_clk;   // 100 MHz, 10 ns period

  initial fd = $fopen("uart_output.log", "wb");

  always @(posedge sys_clk) begin
    cyc = cyc + 1;
    if (!done && serial_source_valid && serial_source_ready) begin
      $fwrite(fd, "%c", serial_source_data);
      nbytes = nbytes + 1;
      // shift history (newest = serial_source_data)
      h6 <= h5; h5 <= h4; h4 <= h3; h3 <= h2; h2 <= h1; h1 <= h0; h0 <= serial_source_data;
      // detect "COMPLETE" = C(43) O(4F) M(4D) P(50) L(4C) E(45) T(54) E(45)
      if (h6==8'h43 && h5==8'h4F && h4==8'h4D && h3==8'h50 &&
          h2==8'h4C && h1==8'h45 && h0==8'h54 && serial_source_data==8'h45) begin
        $display("VCS_MATCH_COMPLETE t=%0t cycles=%0d bytes=%0d", $time, cyc, nbytes);
        done <= 1;
      end
    end
  end

  initial begin
    #280000000;   // 28M cycles max (~280 ms) - let UART drain all 11 token lines
    $display("VCS_SIM_TIMEOUT t=%0t cycles=%0d bytes=%0d done=%0d", $time, cyc, nbytes, done);
    $fclose(fd);
    $finish;
  end

  always @(posedge done) begin
    // let a few more bytes flush after COMPLETE marker
    #50000;
    $display("VCS_SIM_DONE t=%0t cycles=%0d bytes=%0d", $time, cyc, nbytes);
    $fclose(fd);
    $finish;
  end
endmodule
