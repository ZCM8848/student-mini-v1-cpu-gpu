// Functional modules replacing sky130_fd_sc_hd UDP primitives for simulation.
`timescale 1ns / 1ps

module sky130_fd_sc_hd__udp_dff$NSR (
    output reg Q,
    input SET,
    input RESET,
    input CLK_N,
    input D
);
    always @(posedge CLK_N or posedge SET or posedge RESET) begin
        if (SET) Q <= 1'b1;
        else if (RESET) Q <= 1'b0;
        else Q <= D;
    end
endmodule

module sky130_fd_sc_hd__udp_dff$NSR_pp$PG$N (
    output reg Q,
    input SET,
    input RESET,
    input CLK_N,
    input D,
    input NOTIFIER,
    input VPWR,
    input VGND
);
    always @(posedge CLK_N or posedge SET or posedge RESET) begin
        if (SET) Q <= 1'b1;
        else if (RESET) Q <= 1'b0;
        else Q <= D;
    end
endmodule

module sky130_fd_sc_hd__udp_dff$P (
    output reg Q,
    input D,
    input CLK
);
    always @(posedge CLK) Q <= D;
endmodule

module sky130_fd_sc_hd__udp_dff$P_pp$PG$N (
    output reg Q,
    input D,
    input CLK,
    input NOTIFIER,
    input VPWR,
    input VGND
);
    always @(posedge CLK) Q <= D;
endmodule

module sky130_fd_sc_hd__udp_dff$PR (
    output reg Q,
    input D,
    input CLK,
    input RESET
);
    always @(posedge CLK or posedge RESET) begin
        if (RESET) Q <= 1'b0;
        else Q <= D;
    end
endmodule

module sky130_fd_sc_hd__udp_dff$PR_pp$PG$N (
    output reg Q,
    input D,
    input CLK,
    input RESET,
    input NOTIFIER,
    input VPWR,
    input VGND
);
    always @(posedge CLK or posedge RESET) begin
        if (RESET) Q <= 1'b0;
        else Q <= D;
    end
endmodule

module sky130_fd_sc_hd__udp_dff$PS (
    output reg Q,
    input D,
    input CLK,
    input SET
);
    always @(posedge CLK or posedge SET) begin
        if (SET) Q <= 1'b1;
        else Q <= D;
    end
endmodule

module sky130_fd_sc_hd__udp_dff$PS_pp$PG$N (
    output reg Q,
    input D,
    input CLK,
    input SET,
    input NOTIFIER,
    input VPWR,
    input VGND
);
    always @(posedge CLK or posedge SET) begin
        if (SET) Q <= 1'b1;
        else Q <= D;
    end
endmodule

module sky130_fd_sc_hd__udp_dlatch$lP (
    output reg Q,
    input D,
    input GATE
);
    /* verilator lint_off LATCH */
    always @(*) if (GATE) Q = D;
    /* verilator lint_on LATCH */
endmodule

module sky130_fd_sc_hd__udp_dlatch$lP_pp$PG$N (
    output reg Q,
    input D,
    input GATE,
    input NOTIFIER,
    input VPWR,
    input VGND
);
    /* verilator lint_off LATCH */
    always @(*) if (GATE) Q = D;
    /* verilator lint_on LATCH */
endmodule

module sky130_fd_sc_hd__udp_dlatch$P (
    output reg Q,
    input D,
    input GATE
);
    /* verilator lint_off LATCH */
    always @(*) if (GATE) Q = D;
    /* verilator lint_on LATCH */
endmodule

module sky130_fd_sc_hd__udp_dlatch$P_pp$PG$N (
    output reg Q,
    input D,
    input GATE,
    input NOTIFIER,
    input VPWR,
    input VGND
);
    /* verilator lint_off LATCH */
    always @(*) if (GATE) Q = D;
    /* verilator lint_on LATCH */
endmodule

module sky130_fd_sc_hd__udp_dlatch$PR (
    output reg Q,
    input D,
    input GATE,
    input RESET
);
    /* verilator lint_off LATCH */
    always @(*) begin
        if (RESET) Q = 1'b0;
        else if (GATE) Q = D;
    end
    /* verilator lint_on LATCH */
endmodule

module sky130_fd_sc_hd__udp_dlatch$PR_pp$PG$N (
    output reg Q,
    input D,
    input GATE,
    input RESET,
    input NOTIFIER,
    input VPWR,
    input VGND
);
    /* verilator lint_off LATCH */
    always @(*) begin
        if (RESET) Q = 1'b0;
        else if (GATE) Q = D;
    end
    /* verilator lint_on LATCH */
endmodule

module sky130_fd_sc_hd__udp_mux_2to1 (
    output X,
    input A0,
    input A1,
    input S
);
    assign X = S ? A1 : A0;
endmodule

module sky130_fd_sc_hd__udp_mux_2to1_N (
    output Y,
    input A0,
    input A1,
    input S
);
    assign Y = S ? ~A1 : ~A0;
endmodule

module sky130_fd_sc_hd__udp_mux_4to2 (
    output X,
    input A0,
    input A1,
    input A2,
    input A3,
    input S0,
    input S1
);
    assign X = S1 ? (S0 ? A3 : A2) : (S0 ? A1 : A0);
endmodule

module sky130_fd_sc_hd__udp_pwrgood$l_pp$G (
    output UDP_OUT,
    input UDP_IN,
    input VGND
);
    assign UDP_OUT = UDP_IN;
endmodule

module sky130_fd_sc_hd__udp_pwrgood$l_pp$PG (
    output UDP_OUT,
    input UDP_IN,
    input VPWR,
    input VGND
);
    assign UDP_OUT = UDP_IN;
endmodule

module sky130_fd_sc_hd__udp_pwrgood$l_pp$PG$S (
    output UDP_OUT,
    input UDP_IN,
    input VPWR,
    input VGND,
    input SLEEP
);
    assign UDP_OUT = SLEEP ? 1'b0 : UDP_IN;
endmodule

module sky130_fd_sc_hd__udp_pwrgood_pp$G (
    output UDP_OUT,
    input UDP_IN,
    input VGND
);
    assign UDP_OUT = UDP_IN;
endmodule

module sky130_fd_sc_hd__udp_pwrgood_pp$P (
    output UDP_OUT,
    input UDP_IN,
    input VPWR
);
    assign UDP_OUT = UDP_IN;
endmodule

module sky130_fd_sc_hd__udp_pwrgood_pp$PG (
    output UDP_OUT,
    input UDP_IN,
    input VPWR,
    input VGND
);
    assign UDP_OUT = UDP_IN;
endmodule
