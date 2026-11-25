// Verilated -*- C++ -*-
// DESCRIPTION: Verilator output: Design implementation internals
// See Vtb_p3_dot4_rtl.h for the primary calling header

#include "Vtb_p3_dot4_rtl__pch.h"
#include "Vtb_p3_dot4_rtl___024root.h"

VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___eval_static__TOP(Vtb_p3_dot4_rtl___024root* vlSelf);

VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___eval_static(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval_static\n"); );
    // Body
    Vtb_p3_dot4_rtl___024root___eval_static__TOP(vlSelf);
}

VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___eval_static__TOP(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval_static__TOP\n"); );
    // Body
    vlSelf->tb_p3_dot4_rtl__DOT__clk = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__reset = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__errors = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = 0U;
}

VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___eval_final(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval_final\n"); );
}

#ifdef VL_DEBUG
VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___dump_triggers__stl(Vtb_p3_dot4_rtl___024root* vlSelf);
#endif  // VL_DEBUG
VL_ATTR_COLD bool Vtb_p3_dot4_rtl___024root___eval_phase__stl(Vtb_p3_dot4_rtl___024root* vlSelf);

VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___eval_settle(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval_settle\n"); );
    // Init
    IData/*31:0*/ __VstlIterCount;
    CData/*0:0*/ __VstlContinue;
    // Body
    __VstlIterCount = 0U;
    vlSelf->__VstlFirstIteration = 1U;
    __VstlContinue = 1U;
    while (__VstlContinue) {
        if (VL_UNLIKELY((0x64U < __VstlIterCount))) {
#ifdef VL_DEBUG
            Vtb_p3_dot4_rtl___024root___dump_triggers__stl(vlSelf);
#endif
            VL_FATAL_MT("postsim/tb_p3_dot4_rtl.v", 2, "", "Settle region did not converge.");
        }
        __VstlIterCount = ((IData)(1U) + __VstlIterCount);
        __VstlContinue = 0U;
        if (Vtb_p3_dot4_rtl___024root___eval_phase__stl(vlSelf)) {
            __VstlContinue = 1U;
        }
        vlSelf->__VstlFirstIteration = 0U;
    }
}

#ifdef VL_DEBUG
VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___dump_triggers__stl(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___dump_triggers__stl\n"); );
    // Body
    if ((1U & (~ (IData)(vlSelf->__VstlTriggered.any())))) {
        VL_DBG_MSGF("         No triggers active\n");
    }
    if ((1ULL & vlSelf->__VstlTriggered.word(0U))) {
        VL_DBG_MSGF("         'stl' region trigger index 0 is active: Internal 'stl' trigger - first iteration\n");
    }
}
#endif  // VL_DEBUG

VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___stl_sequent__TOP__0(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___stl_sequent__TOP__0\n"); );
    // Body
    vlSelf->tb_p3_dot4_rtl__DOT__io_ack = ((IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_cyc) 
                                           & (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_stb));
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso = (VL_EXTENDS_II(32,16, 
                                                              (0xffffU 
                                                               & VL_MULS_III(32, 
                                                                             (((- (IData)(
                                                                                (1U 
                                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_a 
                                                                                >> 7U)))) 
                                                                               << 8U) 
                                                                              | (0xffU 
                                                                                & vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_a)), 
                                                                             (((- (IData)(
                                                                                (1U 
                                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_b 
                                                                                >> 7U)))) 
                                                                               << 8U) 
                                                                              | (0xffU 
                                                                                & vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_b))))) 
                                                + (
                                                   VL_EXTENDS_II(32,16, 
                                                                 (0xffffU 
                                                                  & VL_MULS_III(32, 
                                                                                (((- (IData)(
                                                                                (1U 
                                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_a 
                                                                                >> 0xfU)))) 
                                                                                << 8U) 
                                                                                | (0xffU 
                                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_a 
                                                                                >> 8U))), 
                                                                                (((- (IData)(
                                                                                (1U 
                                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_b 
                                                                                >> 0xfU)))) 
                                                                                << 8U) 
                                                                                | (0xffU 
                                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_b 
                                                                                >> 8U)))))) 
                                                   + 
                                                   (VL_EXTENDS_II(32,16, 
                                                                  (0xffffU 
                                                                   & VL_MULS_III(32, 
                                                                                (((- (IData)(
                                                                                (1U 
                                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_a 
                                                                                >> 0x17U)))) 
                                                                                << 8U) 
                                                                                | (0xffU 
                                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_a 
                                                                                >> 0x10U))), 
                                                                                (((- (IData)(
                                                                                (1U 
                                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_b 
                                                                                >> 0x17U)))) 
                                                                                << 8U) 
                                                                                | (0xffU 
                                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_b 
                                                                                >> 0x10U)))))) 
                                                    + 
                                                    VL_EXTENDS_II(32,16, 
                                                                  (0xffffU 
                                                                   & VL_MULS_III(32, 
                                                                                (((- (IData)(
                                                                                (vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_a 
                                                                                >> 0x1fU))) 
                                                                                << 8U) 
                                                                                | (vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_a 
                                                                                >> 0x18U)), 
                                                                                (((- (IData)(
                                                                                (vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_b 
                                                                                >> 0x1fU))) 
                                                                                << 8U) 
                                                                                | (vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_b 
                                                                                >> 0x18U))))))));
}

VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___eval_stl(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval_stl\n"); );
    // Body
    if ((1ULL & vlSelf->__VstlTriggered.word(0U))) {
        Vtb_p3_dot4_rtl___024root___stl_sequent__TOP__0(vlSelf);
    }
}

VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___eval_triggers__stl(Vtb_p3_dot4_rtl___024root* vlSelf);

VL_ATTR_COLD bool Vtb_p3_dot4_rtl___024root___eval_phase__stl(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval_phase__stl\n"); );
    // Init
    CData/*0:0*/ __VstlExecute;
    // Body
    Vtb_p3_dot4_rtl___024root___eval_triggers__stl(vlSelf);
    __VstlExecute = vlSelf->__VstlTriggered.any();
    if (__VstlExecute) {
        Vtb_p3_dot4_rtl___024root___eval_stl(vlSelf);
    }
    return (__VstlExecute);
}

#ifdef VL_DEBUG
VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___dump_triggers__act(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___dump_triggers__act\n"); );
    // Body
    if ((1U & (~ (IData)(vlSelf->__VactTriggered.any())))) {
        VL_DBG_MSGF("         No triggers active\n");
    }
    if ((1ULL & vlSelf->__VactTriggered.word(0U))) {
        VL_DBG_MSGF("         'act' region trigger index 0 is active: @(posedge tb_p3_dot4_rtl.clk)\n");
    }
    if ((2ULL & vlSelf->__VactTriggered.word(0U))) {
        VL_DBG_MSGF("         'act' region trigger index 1 is active: @([true] __VdlySched.awaitingCurrentTime())\n");
    }
    if ((4ULL & vlSelf->__VactTriggered.word(0U))) {
        VL_DBG_MSGF("         'act' region trigger index 2 is active: @(negedge tb_p3_dot4_rtl.clk)\n");
    }
}
#endif  // VL_DEBUG

#ifdef VL_DEBUG
VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___dump_triggers__nba(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___dump_triggers__nba\n"); );
    // Body
    if ((1U & (~ (IData)(vlSelf->__VnbaTriggered.any())))) {
        VL_DBG_MSGF("         No triggers active\n");
    }
    if ((1ULL & vlSelf->__VnbaTriggered.word(0U))) {
        VL_DBG_MSGF("         'nba' region trigger index 0 is active: @(posedge tb_p3_dot4_rtl.clk)\n");
    }
    if ((2ULL & vlSelf->__VnbaTriggered.word(0U))) {
        VL_DBG_MSGF("         'nba' region trigger index 1 is active: @([true] __VdlySched.awaitingCurrentTime())\n");
    }
    if ((4ULL & vlSelf->__VnbaTriggered.word(0U))) {
        VL_DBG_MSGF("         'nba' region trigger index 2 is active: @(negedge tb_p3_dot4_rtl.clk)\n");
    }
}
#endif  // VL_DEBUG

VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___ctor_var_reset(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___ctor_var_reset\n"); );
    // Body
    vlSelf->tb_p3_dot4_rtl__DOT__clk = VL_RAND_RESET_I(1);
    vlSelf->tb_p3_dot4_rtl__DOT__reset = VL_RAND_RESET_I(1);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = VL_RAND_RESET_I(1);
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = VL_RAND_RESET_I(1);
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = VL_RAND_RESET_I(1);
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = VL_RAND_RESET_I(4);
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = VL_RAND_RESET_I(32);
    vlSelf->tb_p3_dot4_rtl__DOT__io_ack = VL_RAND_RESET_I(1);
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso = VL_RAND_RESET_I(32);
    for (int __Vi0 = 0; __Vi0 < 16; ++__Vi0) {
        vlSelf->tb_p3_dot4_rtl__DOT__test_A[__Vi0] = VL_RAND_RESET_I(32);
    }
    for (int __Vi0 = 0; __Vi0 < 16; ++__Vi0) {
        vlSelf->tb_p3_dot4_rtl__DOT__test_B[__Vi0] = VL_RAND_RESET_I(32);
    }
    for (int __Vi0 = 0; __Vi0 < 16; ++__Vi0) {
        vlSelf->tb_p3_dot4_rtl__DOT__expected[__Vi0] = VL_RAND_RESET_I(32);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__errors = VL_RAND_RESET_I(32);
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = VL_RAND_RESET_I(32);
    vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_a = VL_RAND_RESET_I(32);
    vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_b = VL_RAND_RESET_I(32);
    vlSelf->__Vtrigprevexpr___TOP__tb_p3_dot4_rtl__DOT__clk__0 = VL_RAND_RESET_I(1);
}
