`timescale 1ns/1ps
// Minimal gate-level SDF sanity testbench for GPU vortex_physical_top
// Purpose: prove Synopsys VCS + PrimeTime SDF can simulate the post-route
// gate netlist (timing-annotated) without compile/SDF errors, and the design
// exits reset without catastrophic X-propagation.
module tb_gate_gpu;
  reg         clk_i = 1'b0;
  reg         rst_ni = 1'b0;
  reg         host_cmd_valid_i = 1'b0;
  reg         host_rsp_ready_i = 1'b1;
  reg  [11:0] host_cmd_addr_i = 12'b0;
  reg  [31:0] host_cmd_data_i = 32'b0;
  reg  [1:0]  host_cmd_kind_i = 2'b0;
  reg  [0:1]  mem_req_ready_i = 2'b11;
  reg  [1023:0] mem_rsp_data_i = 1024'b0;
  reg  [0:1]  mem_rsp_error_i = 2'b0;
  reg  [19:0] mem_rsp_tag_i = 20'b0;
  reg  [0:1]  mem_rsp_valid_i = 2'b0;

  wire        busy_o;
  wire        host_cmd_ready_o;
  wire        host_rsp_error_o;
  wire        host_rsp_valid_o;
  wire [31:0] host_rsp_data_o;
  wire [51:0] mem_req_addr_o;
  wire [127:0] mem_req_byteen_o;
  wire [1023:0] mem_req_data_o;
  wire [0:1]  mem_req_rw_o;
  wire [19:0] mem_req_tag_o;
  wire [0:1]  mem_req_valid_o;
  wire [0:1]  mem_rsp_ready_o;

  integer xcount = 0;

  vortex_physical_top dut (
    .busy_o(busy_o), .clk_i(clk_i), .host_cmd_ready_o(host_cmd_ready_o),
    .host_cmd_valid_i(host_cmd_valid_i), .host_rsp_error_o(host_rsp_error_o),
    .host_rsp_ready_i(host_rsp_ready_i), .host_rsp_valid_o(host_rsp_valid_o),
    .rst_ni(rst_ni), .host_cmd_addr_i(host_cmd_addr_i),
    .host_cmd_data_i(host_cmd_data_i), .host_cmd_kind_i(host_cmd_kind_i),
    .host_rsp_data_o(host_rsp_data_o), .mem_req_addr_o(mem_req_addr_o),
    .mem_req_byteen_o(mem_req_byteen_o), .mem_req_data_o(mem_req_data_o),
    .mem_req_ready_i(mem_req_ready_i), .mem_req_rw_o(mem_req_rw_o),
    .mem_req_tag_o(mem_req_tag_o), .mem_req_valid_o(mem_req_valid_o),
    .mem_rsp_data_i(mem_rsp_data_i), .mem_rsp_error_i(mem_rsp_error_i),
    .mem_rsp_ready_o(mem_rsp_ready_o), .mem_rsp_tag_i(mem_rsp_tag_i),
    .mem_rsp_valid_i(mem_rsp_valid_i)
  );

  // clock 100 MHz
  always #5 clk_i = ~clk_i;

  // X-monitor on key outputs after reset deassert
  always @(busy_o or host_rsp_valid_o or host_cmd_ready_o) begin
    if (rst_ni && ((busy_o === 1'bx) || (host_rsp_valid_o === 1'bx) || (host_cmd_ready_o === 1'bx))) begin
      xcount = xcount + 1;
      if (xcount <= 5) $display("X_DETECTED t=%0t busy=%b rsp_valid=%b cmd_ready=%b", $time, busy_o, host_rsp_valid_o, host_cmd_ready_o);
    end
  end

  initial begin
    $sdf_annotate("/home/stu3/Desktop/commercial-signoff/vcs/gpu_vortex_pincmp.sdf", dut);
    #23 rst_ni = 1'b1;            // deassert reset after ~2 cycles
    #2000;                        // run ~200 cycles
    $display("VCS_SIM_DONE t=%0t busy_o=%b host_rsp_valid_o=%b host_cmd_ready_o=%b xcount=%0d",
             $time, busy_o, host_rsp_valid_o, host_cmd_ready_o, xcount);
    $finish;
  end

  initial begin
    #50000 $display("VCS_SIM_TIMEOUT"); $finish;   // safety timeout
  end
endmodule
