// Closed-loop Verilator SoC testbench top connecting cpu_student_mini_physical_top_asic
// directly to external LiteDRAM behavioral DFI SDRAM model (dfi_sdram_model).
// Optional -DTRACE_PORTS records cycle-accurate port-trace.txt (matching gatesim.cpp
// and scripts/student_mini_cpu_port_trace.py) on Candidate Full-SoC RTL.
module full_soc_tb_top (
    input  wire       sys_clk,
    input  wire       asic_reset_i,
    input  wire       serial_sink_valid,
    input  wire [7:0] serial_sink_data,
    input  wire       serial_source_ready,
    output wire       serial_sink_ready,
    output wire       serial_source_valid,
    output wire [7:0] serial_source_data,
    output wire       sim_trace
);
    wire         dfi_act_n;
    wire [12:0]  dfi_address;
    wire [1:0]   dfi_bank;
    wire         dfi_cas_n;
    wire         dfi_cke;
    wire         dfi_cs_n;
    wire         dfi_odt;
    wire         dfi_ras_n;
    wire         dfi_rddata_en;
    wire [127:0] dfi_rddata;
    wire         dfi_rddata_valid;
    wire         dfi_reset_n;
    wire         dfi_we_n;
    wire [127:0] dfi_wrdata;
    wire         dfi_wrdata_en;
    wire [15:0]  dfi_wrdata_mask;

    cpu_student_mini_physical_top_asic actual (
        .sys_clk                                  (sys_clk),
        .asic_reset_i                             (asic_reset_i),
        .build_soc_coursesimsoc_dfi_p0_act_n      (dfi_act_n),
        .build_soc_coursesimsoc_dfi_p0_address    (dfi_address),
        .build_soc_coursesimsoc_dfi_p0_bank       (dfi_bank),
        .build_soc_coursesimsoc_dfi_p0_cas_n      (dfi_cas_n),
        .build_soc_coursesimsoc_dfi_p0_cke        (dfi_cke),
        .build_soc_coursesimsoc_dfi_p0_cs_n       (dfi_cs_n),
        .build_soc_coursesimsoc_dfi_p0_odt        (dfi_odt),
        .build_soc_coursesimsoc_dfi_p0_ras_n      (dfi_ras_n),
        .build_soc_coursesimsoc_dfi_p0_rddata_en  (dfi_rddata_en),
        .build_soc_coursesimsoc_dfi_p0_rddata     (dfi_rddata),
        .build_soc_coursesimsoc_dfi_p0_rddata_valid(dfi_rddata_valid),
        .build_soc_coursesimsoc_dfi_p0_reset_n    (dfi_reset_n),
        .build_soc_coursesimsoc_dfi_p0_we_n       (dfi_we_n),
        .build_soc_coursesimsoc_dfi_p0_wrdata     (dfi_wrdata),
        .build_soc_coursesimsoc_dfi_p0_wrdata_en  (dfi_wrdata_en),
        .build_soc_coursesimsoc_dfi_p0_wrdata_mask(dfi_wrdata_mask),
        .serial_sink_ready                        (serial_sink_ready),
        .serial_sink_valid                        (serial_sink_valid),
        .serial_sink_data                         (serial_sink_data),
        .serial_source_ready                      (serial_source_ready),
        .serial_source_valid                      (serial_source_valid),
        .serial_source_data                       (serial_source_data),
        .sim_trace                                (sim_trace)
    );

    dfi_sdram_model u_sdram (
        .sys_clk            (sys_clk),
        .dfi_p0_act_n       (dfi_act_n),
        .dfi_p0_address     (dfi_address),
        .dfi_p0_bank        (dfi_bank),
        .dfi_p0_cas_n       (dfi_cas_n),
        .dfi_p0_cke         (dfi_cke),
        .dfi_p0_cs_n        (dfi_cs_n),
        .dfi_p0_odt         (dfi_odt),
        .dfi_p0_ras_n       (dfi_ras_n),
        .dfi_p0_rddata_en   (dfi_rddata_en),
        .dfi_p0_rddata      (dfi_rddata),
        .dfi_p0_rddata_valid(dfi_rddata_valid),
        .dfi_p0_reset_n     (dfi_reset_n),
        .dfi_p0_we_n        (dfi_we_n),
        .dfi_p0_wrdata      (dfi_wrdata),
        .dfi_p0_wrdata_en   (dfi_wrdata_en),
        .dfi_p0_wrdata_mask (dfi_wrdata_mask)
    );

`ifdef TRACE_PORTS
    wire [139:0] trace_in = {
        asic_reset_i,
        dfi_rddata_valid,
        dfi_rddata,
        serial_sink_valid,
        serial_sink_data,
        serial_source_ready
    };
    wire [179:0] trace_out = {
        dfi_act_n,
        dfi_cas_n,
        dfi_cke,
        dfi_cs_n,
        dfi_odt,
        dfi_ras_n,
        dfi_rddata_en,
        dfi_reset_n,
        dfi_we_n,
        dfi_wrdata_en,
        dfi_address,
        dfi_bank,
        dfi_wrdata,
        dfi_wrdata_mask,
        serial_sink_ready,
        serial_source_valid,
        serial_source_data,
        sim_trace
    };
    integer trace_fd;
    longint trace_cycle;
    reg [139:0] trace_in_q;
    reg [179:0] trace_out_q;
    reg trace_started, trace_reset_q, trace_capture_q;
    reg [1023:0] trace_path;
    initial begin
        if ($value$plusargs("PORTTRACE=%s", trace_path)) begin
            trace_fd = $fopen(trace_path, "w");
        end else begin
            trace_fd = $fopen("port-trace.txt", "w");
        end
        $fwrite(trace_fd, "L C sys_clk 1\n");
        $fwrite(trace_fd, "L I asic_reset_i 1\n");
        $fwrite(trace_fd, "L I build_soc_coursesimsoc_dfi_p0_rddata_valid 1\n");
        $fwrite(trace_fd, "L I build_soc_coursesimsoc_dfi_p0_rddata 128\n");
        $fwrite(trace_fd, "L I serial_sink_valid 1\n");
        $fwrite(trace_fd, "L I serial_sink_data 8\n");
        $fwrite(trace_fd, "L I serial_source_ready 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_act_n 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_cas_n 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_cke 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_cs_n 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_odt 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_ras_n 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_rddata_en 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_reset_n 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_we_n 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_wrdata_en 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_address 13\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_bank 2\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_wrdata 128\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_wrdata_mask 16\n");
        $fwrite(trace_fd, "L O serial_sink_ready 1\n");
        $fwrite(trace_fd, "L O serial_source_valid 1\n");
        $fwrite(trace_fd, "L O serial_source_data 8\n");
        $fwrite(trace_fd, "L O sim_trace 1\n");
        trace_cycle = 0;
        trace_started = 1'b0;
        trace_reset_q = 1'b0;
        trace_capture_q = 1'b0;
    end
    always @(posedge sys_clk) begin
        if (trace_started && trace_reset_q && !actual.build_soc_cpu_traffic_reset_storage)
            $fwrite(trace_fd, "W %0d B\n", trace_cycle);
        if (trace_started && !trace_capture_q && actual.build_soc_cpu_traffic_capture_storage)
            $fwrite(trace_fd, "W %0d E\n", trace_cycle);
        if (!trace_started || trace_in != trace_in_q)
            $fwrite(trace_fd, "I %0d %h\n", trace_cycle, trace_in);
        if (!trace_started || trace_out != trace_out_q)
            $fwrite(trace_fd, "O %0d %h\n", trace_cycle, trace_out);
        trace_in_q      <= trace_in;
        trace_out_q     <= trace_out;
        trace_reset_q   <= actual.build_soc_cpu_traffic_reset_storage;
        trace_capture_q <= actual.build_soc_cpu_traffic_capture_storage;
        trace_started   <= 1'b1;
        trace_cycle     <= trace_cycle + 1;
    end
    final begin
        $fwrite(trace_fd, "E %0d\n", trace_cycle);
        $fclose(trace_fd);
    end
`endif
endmodule
