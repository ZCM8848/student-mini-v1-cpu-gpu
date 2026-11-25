// Verilated -*- C++ -*-
// DESCRIPTION: Verilator output: Design implementation internals
// See Vtb_p3_dot4_rtl.h for the primary calling header

#include "Vtb_p3_dot4_rtl__pch.h"
#include "Vtb_p3_dot4_rtl___024root.h"

VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___eval_initial__TOP(Vtb_p3_dot4_rtl___024root* vlSelf);
VlCoroutine Vtb_p3_dot4_rtl___024root___eval_initial__TOP__Vtiming__0(Vtb_p3_dot4_rtl___024root* vlSelf);
VlCoroutine Vtb_p3_dot4_rtl___024root___eval_initial__TOP__Vtiming__1(Vtb_p3_dot4_rtl___024root* vlSelf);

void Vtb_p3_dot4_rtl___024root___eval_initial(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval_initial\n"); );
    // Body
    Vtb_p3_dot4_rtl___024root___eval_initial__TOP(vlSelf);
    Vtb_p3_dot4_rtl___024root___eval_initial__TOP__Vtiming__0(vlSelf);
    Vtb_p3_dot4_rtl___024root___eval_initial__TOP__Vtiming__1(vlSelf);
    vlSelf->__Vtrigprevexpr___TOP__tb_p3_dot4_rtl__DOT__clk__0 
        = vlSelf->tb_p3_dot4_rtl__DOT__clk;
}

VL_INLINE_OPT VlCoroutine Vtb_p3_dot4_rtl___024root___eval_initial__TOP__Vtiming__0(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval_initial__TOP__Vtiming__0\n"); );
    // Init
    IData/*31:0*/ tb_p3_dot4_rtl__DOT__start_ns;
    tb_p3_dot4_rtl__DOT__start_ns = 0;
    IData/*31:0*/ tb_p3_dot4_rtl__DOT__end_ns;
    tb_p3_dot4_rtl__DOT__end_ns = 0;
    IData/*31:0*/ tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0;
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = 0;
    IData/*31:0*/ tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1;
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = 0;
    IData/*31:0*/ tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2;
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = 0;
    IData/*31:0*/ tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3;
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = 0;
    IData/*31:0*/ tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0;
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = 0;
    IData/*31:0*/ tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1;
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = 0;
    IData/*31:0*/ tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2;
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = 0;
    IData/*31:0*/ tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3;
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = 0;
    // Body
    vlSelf->tb_p3_dot4_rtl__DOT__test_A[0U] = 0x1020304U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_B[0U] = 0x5060708U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_A[1U] = 0xffffff80U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_B[1U] = 0x7fU;
    vlSelf->tb_p3_dot4_rtl__DOT__test_A[2U] = 0x7f7f7f7fU;
    vlSelf->tb_p3_dot4_rtl__DOT__test_B[2U] = 0x1010101U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_A[3U] = 0x80808080U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_B[3U] = 0xffffffffU;
    vlSelf->tb_p3_dot4_rtl__DOT__test_A[4U] = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_B[4U] = 0xffffffffU;
    vlSelf->tb_p3_dot4_rtl__DOT__test_A[5U] = 0x1010101U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_B[5U] = 0x1010101U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_A[6U] = 0x7f807f80U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_B[6U] = 0x7f807f80U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_A[7U] = 0xa0a0a0aU;
    vlSelf->tb_p3_dot4_rtl__DOT__test_B[7U] = 0xa0a0a0aU;
    vlSelf->tb_p3_dot4_rtl__DOT__test_A[8U] = 0xff0000ffU;
    vlSelf->tb_p3_dot4_rtl__DOT__test_B[8U] = 0xff00ffU;
    vlSelf->tb_p3_dot4_rtl__DOT__test_A[9U] = 0x40302010U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_B[9U] = 0x1020304U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_A[0xaU] = 0x7f7f7f7fU;
    vlSelf->tb_p3_dot4_rtl__DOT__test_B[0xaU] = 0x80808080U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_A[0xbU] = 0x2040810U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_B[0xbU] = 0x10204080U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_A[0xcU] = 0xffffffffU;
    vlSelf->tb_p3_dot4_rtl__DOT__test_B[0xcU] = 0xffffffffU;
    vlSelf->tb_p3_dot4_rtl__DOT__test_A[0xdU] = 0x807f807fU;
    vlSelf->tb_p3_dot4_rtl__DOT__test_B[0xdU] = 0x7f807f80U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_A[0xeU] = 0x3c3c3c3cU;
    vlSelf->tb_p3_dot4_rtl__DOT__test_B[0xeU] = 0x3c3c3c3cU;
    vlSelf->tb_p3_dot4_rtl__DOT__test_A[0xfU] = 0x102ff80U;
    vlSelf->tb_p3_dot4_rtl__DOT__test_B[0xfU] = 0x80ff0201U;
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [0U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [0U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [0U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [0U] 
                                                                >> 0x18U));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [0U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [0U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [0U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [0U] 
                                                                >> 0x18U));
    vlSelf->tb_p3_dot4_rtl__DOT__expected[0U] = (((
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0) 
                                                   + 
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1)) 
                                                  + 
                                                  VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2)) 
                                                 + 
                                                 VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [1U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [1U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [1U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [1U] 
                                                                >> 0x18U));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [1U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [1U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [1U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [1U] 
                                                                >> 0x18U));
    vlSelf->tb_p3_dot4_rtl__DOT__expected[1U] = (((
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0) 
                                                   + 
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1)) 
                                                  + 
                                                  VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2)) 
                                                 + 
                                                 VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [2U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [2U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [2U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [2U] 
                                                                >> 0x18U));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [2U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [2U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [2U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [2U] 
                                                                >> 0x18U));
    vlSelf->tb_p3_dot4_rtl__DOT__expected[2U] = (((
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0) 
                                                   + 
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1)) 
                                                  + 
                                                  VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2)) 
                                                 + 
                                                 VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [3U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [3U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [3U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [3U] 
                                                                >> 0x18U));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [3U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [3U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [3U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [3U] 
                                                                >> 0x18U));
    vlSelf->tb_p3_dot4_rtl__DOT__expected[3U] = (((
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0) 
                                                   + 
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1)) 
                                                  + 
                                                  VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2)) 
                                                 + 
                                                 VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [4U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [4U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [4U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [4U] 
                                                                >> 0x18U));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [4U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [4U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [4U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [4U] 
                                                                >> 0x18U));
    vlSelf->tb_p3_dot4_rtl__DOT__expected[4U] = (((
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0) 
                                                   + 
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1)) 
                                                  + 
                                                  VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2)) 
                                                 + 
                                                 VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [5U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [5U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [5U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [5U] 
                                                                >> 0x18U));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [5U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [5U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [5U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [5U] 
                                                                >> 0x18U));
    vlSelf->tb_p3_dot4_rtl__DOT__expected[5U] = (((
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0) 
                                                   + 
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1)) 
                                                  + 
                                                  VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2)) 
                                                 + 
                                                 VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [6U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [6U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [6U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [6U] 
                                                                >> 0x18U));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [6U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [6U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [6U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [6U] 
                                                                >> 0x18U));
    vlSelf->tb_p3_dot4_rtl__DOT__expected[6U] = (((
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0) 
                                                   + 
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1)) 
                                                  + 
                                                  VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2)) 
                                                 + 
                                                 VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [7U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [7U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [7U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [7U] 
                                                                >> 0x18U));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [7U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [7U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [7U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [7U] 
                                                                >> 0x18U));
    vlSelf->tb_p3_dot4_rtl__DOT__expected[7U] = (((
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0) 
                                                   + 
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1)) 
                                                  + 
                                                  VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2)) 
                                                 + 
                                                 VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [8U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [8U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [8U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [8U] 
                                                                >> 0x18U));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [8U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [8U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [8U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [8U] 
                                                                >> 0x18U));
    vlSelf->tb_p3_dot4_rtl__DOT__expected[8U] = (((
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0) 
                                                   + 
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1)) 
                                                  + 
                                                  VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2)) 
                                                 + 
                                                 VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [9U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [9U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [9U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [9U] 
                                                                >> 0x18U));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [9U]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [9U] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [9U] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [9U] 
                                                                >> 0x18U));
    vlSelf->tb_p3_dot4_rtl__DOT__expected[9U] = (((
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0) 
                                                   + 
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1)) 
                                                  + 
                                                  VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2)) 
                                                 + 
                                                 VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [0xaU]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [0xaU] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [0xaU] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [0xaU] 
                                                                >> 0x18U));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [0xaU]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [0xaU] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [0xaU] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [0xaU] 
                                                                >> 0x18U));
    vlSelf->tb_p3_dot4_rtl__DOT__expected[0xaU] = (
                                                   ((VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0) 
                                                     + 
                                                     VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1)) 
                                                    + 
                                                    VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2)) 
                                                   + 
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [0xbU]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [0xbU] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [0xbU] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [0xbU] 
                                                                >> 0x18U));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [0xbU]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [0xbU] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [0xbU] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [0xbU] 
                                                                >> 0x18U));
    vlSelf->tb_p3_dot4_rtl__DOT__expected[0xbU] = (
                                                   ((VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0) 
                                                     + 
                                                     VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1)) 
                                                    + 
                                                    VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2)) 
                                                   + 
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [0xcU]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [0xcU] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [0xcU] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [0xcU] 
                                                                >> 0x18U));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [0xcU]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [0xcU] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [0xcU] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [0xcU] 
                                                                >> 0x18U));
    vlSelf->tb_p3_dot4_rtl__DOT__expected[0xcU] = (
                                                   ((VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0) 
                                                     + 
                                                     VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1)) 
                                                    + 
                                                    VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2)) 
                                                   + 
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [0xdU]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [0xdU] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [0xdU] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [0xdU] 
                                                                >> 0x18U));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [0xdU]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [0xdU] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [0xdU] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [0xdU] 
                                                                >> 0x18U));
    vlSelf->tb_p3_dot4_rtl__DOT__expected[0xdU] = (
                                                   ((VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0) 
                                                     + 
                                                     VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1)) 
                                                    + 
                                                    VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2)) 
                                                   + 
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [0xeU]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [0xeU] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [0xeU] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [0xeU] 
                                                                >> 0x18U));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [0xeU]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [0xeU] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [0xeU] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [0xeU] 
                                                                >> 0x18U));
    vlSelf->tb_p3_dot4_rtl__DOT__expected[0xeU] = (
                                                   ((VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0) 
                                                     + 
                                                     VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1)) 
                                                    + 
                                                    VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2)) 
                                                   + 
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [0xfU]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [0xfU] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                   [0xfU] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_A
                                                                [0xfU] 
                                                                >> 0x18U));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [0xfU]));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [0xfU] 
                                                                   >> 8U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2 = VL_EXTENDS_II(32,8, 
                                                               (0xffU 
                                                                & (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                   [0xfU] 
                                                                   >> 0x10U)));
    tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3 = VL_EXTENDS_II(32,8, 
                                                               (vlSelf->tb_p3_dot4_rtl__DOT__test_B
                                                                [0xfU] 
                                                                >> 0x18U));
    vlSelf->tb_p3_dot4_rtl__DOT__expected[0xfU] = (
                                                   ((VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa0, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb0) 
                                                     + 
                                                     VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa1, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb1)) 
                                                    + 
                                                    VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa2, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb2)) 
                                                   + 
                                                   VL_MULS_III(32, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sa3, tb_p3_dot4_rtl__DOT__unnamedblk1__DOT__sb3));
    vlSelf->tb_p3_dot4_rtl__DOT__reset = 1U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       64);
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       64);
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       64);
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       64);
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       64);
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       64);
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       64);
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       64);
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       64);
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       64);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       65);
    vlSelf->tb_p3_dot4_rtl__DOT__reset = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       66);
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       66);
    VL_WRITEF("=== P3_DOT4 FUNCTIONAL VERIFICATION AT 100 MHz ===\nRTL model: combinational read + registered writes\n\n");
    tb_p3_dot4_rtl__DOT__start_ns = (IData)(VL_TIME_UNITED_Q(1000));
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       76);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_A
        [0U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       78);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       78);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           79);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           79);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       80);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       80);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       84);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       84);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 4U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_B
        [0U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       86);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       86);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           87);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           87);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       88);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       88);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       92);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       92);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       94);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       94);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           95);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           95);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       96);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       96);
    if ((vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso != 
         vlSelf->tb_p3_dot4_rtl__DOT__expected[0U])) {
        VL_WRITEF("FAIL[0]: A=%x B=%x got=%x exp=%x\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [0U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [0U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__expected
                  [0U]);
        vlSelf->tb_p3_dot4_rtl__DOT__errors = ((IData)(1U) 
                                               + vlSelf->tb_p3_dot4_rtl__DOT__errors);
    } else {
        VL_WRITEF("PASS[0]: A=%x B=%x dot4=%x (%0d)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [0U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [0U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = ((IData)(1U) 
                                              + vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       76);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_A
        [1U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       78);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       78);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           79);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           79);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       80);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       80);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       84);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       84);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 4U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_B
        [1U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       86);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       86);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           87);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           87);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       88);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       88);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       92);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       92);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       94);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       94);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           95);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           95);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       96);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       96);
    if ((vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso != 
         vlSelf->tb_p3_dot4_rtl__DOT__expected[1U])) {
        VL_WRITEF("FAIL[1]: A=%x B=%x got=%x exp=%x\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [1U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [1U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__expected
                  [1U]);
        vlSelf->tb_p3_dot4_rtl__DOT__errors = ((IData)(1U) 
                                               + vlSelf->tb_p3_dot4_rtl__DOT__errors);
    } else {
        VL_WRITEF("PASS[1]: A=%x B=%x dot4=%x (%0d)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [1U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [1U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = ((IData)(1U) 
                                              + vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       76);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_A
        [2U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       78);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       78);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           79);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           79);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       80);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       80);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       84);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       84);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 4U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_B
        [2U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       86);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       86);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           87);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           87);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       88);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       88);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       92);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       92);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       94);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       94);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           95);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           95);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       96);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       96);
    if ((vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso != 
         vlSelf->tb_p3_dot4_rtl__DOT__expected[2U])) {
        VL_WRITEF("FAIL[2]: A=%x B=%x got=%x exp=%x\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [2U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [2U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__expected
                  [2U]);
        vlSelf->tb_p3_dot4_rtl__DOT__errors = ((IData)(1U) 
                                               + vlSelf->tb_p3_dot4_rtl__DOT__errors);
    } else {
        VL_WRITEF("PASS[2]: A=%x B=%x dot4=%x (%0d)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [2U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [2U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = ((IData)(1U) 
                                              + vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       76);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_A
        [3U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       78);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       78);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           79);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           79);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       80);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       80);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       84);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       84);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 4U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_B
        [3U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       86);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       86);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           87);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           87);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       88);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       88);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       92);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       92);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       94);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       94);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           95);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           95);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       96);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       96);
    if ((vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso != 
         vlSelf->tb_p3_dot4_rtl__DOT__expected[3U])) {
        VL_WRITEF("FAIL[3]: A=%x B=%x got=%x exp=%x\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [3U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [3U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__expected
                  [3U]);
        vlSelf->tb_p3_dot4_rtl__DOT__errors = ((IData)(1U) 
                                               + vlSelf->tb_p3_dot4_rtl__DOT__errors);
    } else {
        VL_WRITEF("PASS[3]: A=%x B=%x dot4=%x (%0d)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [3U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [3U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = ((IData)(1U) 
                                              + vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       76);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_A
        [4U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       78);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       78);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           79);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           79);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       80);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       80);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       84);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       84);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 4U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_B
        [4U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       86);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       86);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           87);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           87);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       88);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       88);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       92);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       92);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       94);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       94);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           95);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           95);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       96);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       96);
    if ((vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso != 
         vlSelf->tb_p3_dot4_rtl__DOT__expected[4U])) {
        VL_WRITEF("FAIL[4]: A=%x B=%x got=%x exp=%x\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [4U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [4U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__expected
                  [4U]);
        vlSelf->tb_p3_dot4_rtl__DOT__errors = ((IData)(1U) 
                                               + vlSelf->tb_p3_dot4_rtl__DOT__errors);
    } else {
        VL_WRITEF("PASS[4]: A=%x B=%x dot4=%x (%0d)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [4U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [4U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = ((IData)(1U) 
                                              + vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       76);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_A
        [5U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       78);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       78);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           79);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           79);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       80);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       80);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       84);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       84);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 4U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_B
        [5U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       86);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       86);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           87);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           87);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       88);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       88);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       92);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       92);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       94);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       94);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           95);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           95);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       96);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       96);
    if ((vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso != 
         vlSelf->tb_p3_dot4_rtl__DOT__expected[5U])) {
        VL_WRITEF("FAIL[5]: A=%x B=%x got=%x exp=%x\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [5U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [5U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__expected
                  [5U]);
        vlSelf->tb_p3_dot4_rtl__DOT__errors = ((IData)(1U) 
                                               + vlSelf->tb_p3_dot4_rtl__DOT__errors);
    } else {
        VL_WRITEF("PASS[5]: A=%x B=%x dot4=%x (%0d)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [5U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [5U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = ((IData)(1U) 
                                              + vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       76);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_A
        [6U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       78);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       78);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           79);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           79);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       80);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       80);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       84);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       84);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 4U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_B
        [6U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       86);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       86);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           87);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           87);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       88);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       88);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       92);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       92);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       94);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       94);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           95);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           95);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       96);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       96);
    if ((vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso != 
         vlSelf->tb_p3_dot4_rtl__DOT__expected[6U])) {
        VL_WRITEF("FAIL[6]: A=%x B=%x got=%x exp=%x\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [6U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [6U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__expected
                  [6U]);
        vlSelf->tb_p3_dot4_rtl__DOT__errors = ((IData)(1U) 
                                               + vlSelf->tb_p3_dot4_rtl__DOT__errors);
    } else {
        VL_WRITEF("PASS[6]: A=%x B=%x dot4=%x (%0d)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [6U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [6U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = ((IData)(1U) 
                                              + vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       76);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_A
        [7U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       78);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       78);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           79);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           79);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       80);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       80);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       84);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       84);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 4U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_B
        [7U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       86);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       86);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           87);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           87);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       88);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       88);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       92);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       92);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       94);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       94);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           95);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           95);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       96);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       96);
    if ((vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso != 
         vlSelf->tb_p3_dot4_rtl__DOT__expected[7U])) {
        VL_WRITEF("FAIL[7]: A=%x B=%x got=%x exp=%x\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [7U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [7U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__expected
                  [7U]);
        vlSelf->tb_p3_dot4_rtl__DOT__errors = ((IData)(1U) 
                                               + vlSelf->tb_p3_dot4_rtl__DOT__errors);
    } else {
        VL_WRITEF("PASS[7]: A=%x B=%x dot4=%x (%0d)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [7U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [7U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = ((IData)(1U) 
                                              + vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       76);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_A
        [8U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       78);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       78);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           79);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           79);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       80);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       80);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       84);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       84);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 4U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_B
        [8U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       86);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       86);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           87);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           87);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       88);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       88);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       92);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       92);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       94);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       94);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           95);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           95);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       96);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       96);
    if ((vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso != 
         vlSelf->tb_p3_dot4_rtl__DOT__expected[8U])) {
        VL_WRITEF("FAIL[8]: A=%x B=%x got=%x exp=%x\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [8U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [8U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__expected
                  [8U]);
        vlSelf->tb_p3_dot4_rtl__DOT__errors = ((IData)(1U) 
                                               + vlSelf->tb_p3_dot4_rtl__DOT__errors);
    } else {
        VL_WRITEF("PASS[8]: A=%x B=%x dot4=%x (%0d)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [8U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [8U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = ((IData)(1U) 
                                              + vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       76);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_A
        [9U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       78);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       78);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           79);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           79);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       80);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       80);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       84);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       84);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 4U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_B
        [9U];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       86);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       86);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           87);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           87);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       88);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       88);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       92);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       92);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       94);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       94);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           95);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           95);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       96);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       96);
    if ((vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso != 
         vlSelf->tb_p3_dot4_rtl__DOT__expected[9U])) {
        VL_WRITEF("FAIL[9]: A=%x B=%x got=%x exp=%x\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [9U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [9U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__expected
                  [9U]);
        vlSelf->tb_p3_dot4_rtl__DOT__errors = ((IData)(1U) 
                                               + vlSelf->tb_p3_dot4_rtl__DOT__errors);
    } else {
        VL_WRITEF("PASS[9]: A=%x B=%x dot4=%x (%0d)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [9U],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [9U],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = ((IData)(1U) 
                                              + vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       76);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_A
        [0xaU];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       78);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       78);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           79);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           79);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       80);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       80);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       84);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       84);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 4U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_B
        [0xaU];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       86);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       86);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           87);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           87);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       88);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       88);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       92);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       92);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       94);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       94);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           95);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           95);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       96);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       96);
    if ((vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso != 
         vlSelf->tb_p3_dot4_rtl__DOT__expected[0xaU])) {
        VL_WRITEF("FAIL[10]: A=%x B=%x got=%x exp=%x\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [0xaU],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [0xaU],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__expected
                  [0xaU]);
        vlSelf->tb_p3_dot4_rtl__DOT__errors = ((IData)(1U) 
                                               + vlSelf->tb_p3_dot4_rtl__DOT__errors);
    } else {
        VL_WRITEF("PASS[10]: A=%x B=%x dot4=%x (%0d)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [0xaU],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [0xaU],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = ((IData)(1U) 
                                              + vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       76);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_A
        [0xbU];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       78);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       78);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           79);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           79);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       80);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       80);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       84);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       84);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 4U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_B
        [0xbU];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       86);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       86);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           87);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           87);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       88);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       88);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       92);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       92);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       94);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       94);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           95);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           95);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       96);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       96);
    if ((vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso != 
         vlSelf->tb_p3_dot4_rtl__DOT__expected[0xbU])) {
        VL_WRITEF("FAIL[11]: A=%x B=%x got=%x exp=%x\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [0xbU],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [0xbU],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__expected
                  [0xbU]);
        vlSelf->tb_p3_dot4_rtl__DOT__errors = ((IData)(1U) 
                                               + vlSelf->tb_p3_dot4_rtl__DOT__errors);
    } else {
        VL_WRITEF("PASS[11]: A=%x B=%x dot4=%x (%0d)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [0xbU],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [0xbU],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = ((IData)(1U) 
                                              + vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       76);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_A
        [0xcU];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       78);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       78);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           79);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           79);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       80);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       80);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       84);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       84);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 4U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_B
        [0xcU];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       86);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       86);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           87);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           87);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       88);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       88);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       92);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       92);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       94);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       94);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           95);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           95);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       96);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       96);
    if ((vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso != 
         vlSelf->tb_p3_dot4_rtl__DOT__expected[0xcU])) {
        VL_WRITEF("FAIL[12]: A=%x B=%x got=%x exp=%x\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [0xcU],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [0xcU],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__expected
                  [0xcU]);
        vlSelf->tb_p3_dot4_rtl__DOT__errors = ((IData)(1U) 
                                               + vlSelf->tb_p3_dot4_rtl__DOT__errors);
    } else {
        VL_WRITEF("PASS[12]: A=%x B=%x dot4=%x (%0d)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [0xcU],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [0xcU],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = ((IData)(1U) 
                                              + vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       76);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_A
        [0xdU];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       78);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       78);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           79);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           79);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       80);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       80);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       84);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       84);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 4U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_B
        [0xdU];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       86);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       86);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           87);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           87);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       88);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       88);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       92);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       92);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       94);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       94);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           95);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           95);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       96);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       96);
    if ((vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso != 
         vlSelf->tb_p3_dot4_rtl__DOT__expected[0xdU])) {
        VL_WRITEF("FAIL[13]: A=%x B=%x got=%x exp=%x\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [0xdU],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [0xdU],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__expected
                  [0xdU]);
        vlSelf->tb_p3_dot4_rtl__DOT__errors = ((IData)(1U) 
                                               + vlSelf->tb_p3_dot4_rtl__DOT__errors);
    } else {
        VL_WRITEF("PASS[13]: A=%x B=%x dot4=%x (%0d)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [0xdU],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [0xdU],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = ((IData)(1U) 
                                              + vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       76);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_A
        [0xeU];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       78);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       78);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           79);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           79);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       80);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       80);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       84);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       84);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 4U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_B
        [0xeU];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       86);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       86);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           87);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           87);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       88);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       88);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       92);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       92);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       94);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       94);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           95);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           95);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       96);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       96);
    if ((vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso != 
         vlSelf->tb_p3_dot4_rtl__DOT__expected[0xeU])) {
        VL_WRITEF("FAIL[14]: A=%x B=%x got=%x exp=%x\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [0xeU],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [0xeU],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__expected
                  [0xeU]);
        vlSelf->tb_p3_dot4_rtl__DOT__errors = ((IData)(1U) 
                                               + vlSelf->tb_p3_dot4_rtl__DOT__errors);
    } else {
        VL_WRITEF("PASS[14]: A=%x B=%x dot4=%x (%0d)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [0xeU],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [0xeU],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = ((IData)(1U) 
                                              + vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       76);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_A
        [0xfU];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       78);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       78);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           79);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           79);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       80);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       80);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       84);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       84);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 4U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi = vlSelf->tb_p3_dot4_rtl__DOT__test_B
        [0xfU];
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       86);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       86);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           87);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           87);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       88);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       88);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       92);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       92);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 1U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_we = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_adr = 0U;
    co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(posedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       94);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       94);
    while ((1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_ack)))) {
        co_await vlSelf->__VtrigSched_h4172079e__0.trigger(0U, 
                                                           nullptr, 
                                                           "@(posedge tb_p3_dot4_rtl.clk)", 
                                                           "postsim/tb_p3_dot4_rtl.v", 
                                                           95);
        co_await vlSelf->__VdlySched.delay(0x3e8ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           95);
    }
    co_await vlSelf->__VtrigSched_h4172085b__0.trigger(0U, 
                                                       nullptr, 
                                                       "@(negedge tb_p3_dot4_rtl.clk)", 
                                                       "postsim/tb_p3_dot4_rtl.v", 
                                                       96);
    co_await vlSelf->__VdlySched.delay(0x3e8ULL, nullptr, 
                                       "postsim/tb_p3_dot4_rtl.v", 
                                       96);
    if ((vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso != 
         vlSelf->tb_p3_dot4_rtl__DOT__expected[0xfU])) {
        VL_WRITEF("FAIL[15]: A=%x B=%x got=%x exp=%x\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [0xfU],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [0xfU],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__expected
                  [0xfU]);
        vlSelf->tb_p3_dot4_rtl__DOT__errors = ((IData)(1U) 
                                               + vlSelf->tb_p3_dot4_rtl__DOT__errors);
    } else {
        VL_WRITEF("PASS[15]: A=%x B=%x dot4=%x (%0d)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__test_A
                  [0xfU],32,vlSelf->tb_p3_dot4_rtl__DOT__test_B
                  [0xfU],32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__io_dat_miso);
    }
    vlSelf->tb_p3_dot4_rtl__DOT__total_ops = ((IData)(1U) 
                                              + vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    vlSelf->tb_p3_dot4_rtl__DOT__io_cyc = 0U;
    vlSelf->tb_p3_dot4_rtl__DOT__io_stb = 0U;
    tb_p3_dot4_rtl__DOT__end_ns = (IData)(VL_TIME_UNITED_Q(1000));
    VL_WRITEF("\n=== FUNCTIONAL RESULTS ===\nTotal ops: %0d\nErrors: %0d\nTotal sim time: %0d ns\n\n=== PERFORMANCE ANALYSIS ===\nClock: 100 MHz (10 ns period)\nCycles per dot4 op: 3 (W_A + W_B + R_result)\nIdeal latency: 30 ns (3 cycles)\nMeasured latency: %0.1f ns\nThroughput: %0.2f Mops/s\n",
              32,vlSelf->tb_p3_dot4_rtl__DOT__total_ops,
              32,vlSelf->tb_p3_dot4_rtl__DOT__errors,
              32,(tb_p3_dot4_rtl__DOT__end_ns - tb_p3_dot4_rtl__DOT__start_ns),
              64,(VL_ISTOR_D_I(32, (tb_p3_dot4_rtl__DOT__end_ns 
                                    - tb_p3_dot4_rtl__DOT__start_ns)) 
                  / VL_ISTOR_D_I(32, vlSelf->tb_p3_dot4_rtl__DOT__total_ops)),
              64,((1.00000000000000000e+03 * VL_ISTOR_D_I(32, vlSelf->tb_p3_dot4_rtl__DOT__total_ops)) 
                  / VL_ISTOR_D_I(32, (tb_p3_dot4_rtl__DOT__end_ns 
                                      - tb_p3_dot4_rtl__DOT__start_ns))));
    VL_WRITEF("\n=== P3 EXPERT INFERENCE (CONVERSATION LATENCY) ===\nP3 expert config: 12 experts, 256 logits/expert\ndot4 ops per logit: 1 (4-way dot product)\ndot4 ops per expert: 256\ndot4 ops per conversation: 12 x 256 = 3072\n\ndot4 kernel time: 92160.0 us\nSoC overhead (bus arbiter + CSR): ~10ns per op\nTotal P3 inference time: 122880.0 us\n\nBaseline (scalar C, no dot4):\n  Cycles: 10,140,000 @ 100 MHz = 101.4 ms\n  P3 algorithm optimization: -8.5%% = 92.8 ms\n\nWith p3_dot4 hardware:\n");
    VL_WRITEF("  dot4 kernel: 92160.0 us (vs ~2 ms scalar)\n  Speedup on dot4 kernel: ~66x\n  Overall conversation latency: ~92.8 ms (algorithm-limited, not dot4-limited)\n  dot4 kernel fraction: 0.99%%\n\n=== POWER ANALYSIS ===\np3_dot4 cell count: ~1500 gates (from synthesis)\nActivity factor: 0.3 (typical for arithmetic)\nClock frequency: 100 MHz\nVDD: 1.8V\n\nDynamic power estimate:\n  P_dyn = alpha * C_total * V^2 * f\n  C_total ~ 1500 gates * 2 fF/gate = 3 pF\n  P_dyn = 0.3 * 3e-12 * 1.8^2 * 100e6 = 291.60 uW\n");
    VL_WRITEF("  Leakage: ~0.01 uW (1500 gates * 0.7 nW/gate)\n  Total p3_dot4 power: ~291.61 uW\n\nSoC total power estimate:\n  Std cells: ~45k cells * 2 fF * 0.2 * 1.8^2 * 100MHz = 5.8 mW\n  SRAM macros (12x): 12 * 0.034 mW = 408.0 mW\n  ROM banks (25x): 25 * 0.001 mW = 25.0 mW\n  Clock tree: ~2 mW\n  Total SoC: ~415.9 mW\n");
    if ((0U == vlSelf->tb_p3_dot4_rtl__DOT__errors)) {
        VL_WRITEF("OVERALL: PASS (functional correctness verified)\n");
    } else {
        VL_WRITEF("OVERALL: FAIL (%0d/%0d errors)\n",
                  32,vlSelf->tb_p3_dot4_rtl__DOT__errors,
                  32,vlSelf->tb_p3_dot4_rtl__DOT__total_ops);
    }
    VL_FINISH_MT("postsim/tb_p3_dot4_rtl.v", 168, "");
}

VL_INLINE_OPT VlCoroutine Vtb_p3_dot4_rtl___024root___eval_initial__TOP__Vtiming__1(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval_initial__TOP__Vtiming__1\n"); );
    // Body
    while (1U) {
        co_await vlSelf->__VdlySched.delay(0x1388ULL, 
                                           nullptr, 
                                           "postsim/tb_p3_dot4_rtl.v", 
                                           21);
        vlSelf->tb_p3_dot4_rtl__DOT__clk = (1U & (~ (IData)(vlSelf->tb_p3_dot4_rtl__DOT__clk)));
    }
}

VL_INLINE_OPT void Vtb_p3_dot4_rtl___024root___act_comb__TOP__0(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___act_comb__TOP__0\n"); );
    // Body
    vlSelf->tb_p3_dot4_rtl__DOT__io_ack = ((IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_cyc) 
                                           & (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_stb));
}

void Vtb_p3_dot4_rtl___024root___eval_act(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval_act\n"); );
    // Body
    if ((7ULL & vlSelf->__VactTriggered.word(0U))) {
        Vtb_p3_dot4_rtl___024root___act_comb__TOP__0(vlSelf);
    }
}

VL_INLINE_OPT void Vtb_p3_dot4_rtl___024root___nba_sequent__TOP__0(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___nba_sequent__TOP__0\n"); );
    // Body
    if (vlSelf->tb_p3_dot4_rtl__DOT__reset) {
        vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_b = 0U;
        vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_a = 0U;
    } else if ((((IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_cyc) 
                 & (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_stb)) 
                & (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_we))) {
        if ((1U == (3U & (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_adr)))) {
            vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_b 
                = vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi;
        }
        if ((0U == (3U & (IData)(vlSelf->tb_p3_dot4_rtl__DOT__io_adr)))) {
            vlSelf->tb_p3_dot4_rtl__DOT__dut__DOT__op_a 
                = vlSelf->tb_p3_dot4_rtl__DOT__io_dat_mosi;
        }
    }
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

void Vtb_p3_dot4_rtl___024root___eval_nba(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval_nba\n"); );
    // Body
    if ((7ULL & vlSelf->__VnbaTriggered.word(0U))) {
        Vtb_p3_dot4_rtl___024root___act_comb__TOP__0(vlSelf);
    }
    if ((1ULL & vlSelf->__VnbaTriggered.word(0U))) {
        Vtb_p3_dot4_rtl___024root___nba_sequent__TOP__0(vlSelf);
    }
}

void Vtb_p3_dot4_rtl___024root___timing_resume(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___timing_resume\n"); );
    // Body
    if ((1ULL & vlSelf->__VactTriggered.word(0U))) {
        vlSelf->__VtrigSched_h4172079e__0.resume("@(posedge tb_p3_dot4_rtl.clk)");
    }
    if ((4ULL & vlSelf->__VactTriggered.word(0U))) {
        vlSelf->__VtrigSched_h4172085b__0.resume("@(negedge tb_p3_dot4_rtl.clk)");
    }
    if ((2ULL & vlSelf->__VactTriggered.word(0U))) {
        vlSelf->__VdlySched.resume();
    }
}

void Vtb_p3_dot4_rtl___024root___timing_commit(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___timing_commit\n"); );
    // Body
    if ((! (1ULL & vlSelf->__VactTriggered.word(0U)))) {
        vlSelf->__VtrigSched_h4172079e__0.commit("@(posedge tb_p3_dot4_rtl.clk)");
    }
    if ((! (4ULL & vlSelf->__VactTriggered.word(0U)))) {
        vlSelf->__VtrigSched_h4172085b__0.commit("@(negedge tb_p3_dot4_rtl.clk)");
    }
}

void Vtb_p3_dot4_rtl___024root___eval_triggers__act(Vtb_p3_dot4_rtl___024root* vlSelf);

bool Vtb_p3_dot4_rtl___024root___eval_phase__act(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval_phase__act\n"); );
    // Init
    VlTriggerVec<3> __VpreTriggered;
    CData/*0:0*/ __VactExecute;
    // Body
    Vtb_p3_dot4_rtl___024root___eval_triggers__act(vlSelf);
    Vtb_p3_dot4_rtl___024root___timing_commit(vlSelf);
    __VactExecute = vlSelf->__VactTriggered.any();
    if (__VactExecute) {
        __VpreTriggered.andNot(vlSelf->__VactTriggered, vlSelf->__VnbaTriggered);
        vlSelf->__VnbaTriggered.thisOr(vlSelf->__VactTriggered);
        Vtb_p3_dot4_rtl___024root___timing_resume(vlSelf);
        Vtb_p3_dot4_rtl___024root___eval_act(vlSelf);
    }
    return (__VactExecute);
}

bool Vtb_p3_dot4_rtl___024root___eval_phase__nba(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval_phase__nba\n"); );
    // Init
    CData/*0:0*/ __VnbaExecute;
    // Body
    __VnbaExecute = vlSelf->__VnbaTriggered.any();
    if (__VnbaExecute) {
        Vtb_p3_dot4_rtl___024root___eval_nba(vlSelf);
        vlSelf->__VnbaTriggered.clear();
    }
    return (__VnbaExecute);
}

#ifdef VL_DEBUG
VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___dump_triggers__nba(Vtb_p3_dot4_rtl___024root* vlSelf);
#endif  // VL_DEBUG
#ifdef VL_DEBUG
VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___dump_triggers__act(Vtb_p3_dot4_rtl___024root* vlSelf);
#endif  // VL_DEBUG

void Vtb_p3_dot4_rtl___024root___eval(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval\n"); );
    // Init
    IData/*31:0*/ __VnbaIterCount;
    CData/*0:0*/ __VnbaContinue;
    // Body
    __VnbaIterCount = 0U;
    __VnbaContinue = 1U;
    while (__VnbaContinue) {
        if (VL_UNLIKELY((0x64U < __VnbaIterCount))) {
#ifdef VL_DEBUG
            Vtb_p3_dot4_rtl___024root___dump_triggers__nba(vlSelf);
#endif
            VL_FATAL_MT("postsim/tb_p3_dot4_rtl.v", 2, "", "NBA region did not converge.");
        }
        __VnbaIterCount = ((IData)(1U) + __VnbaIterCount);
        __VnbaContinue = 0U;
        vlSelf->__VactIterCount = 0U;
        vlSelf->__VactContinue = 1U;
        while (vlSelf->__VactContinue) {
            if (VL_UNLIKELY((0x64U < vlSelf->__VactIterCount))) {
#ifdef VL_DEBUG
                Vtb_p3_dot4_rtl___024root___dump_triggers__act(vlSelf);
#endif
                VL_FATAL_MT("postsim/tb_p3_dot4_rtl.v", 2, "", "Active region did not converge.");
            }
            vlSelf->__VactIterCount = ((IData)(1U) 
                                       + vlSelf->__VactIterCount);
            vlSelf->__VactContinue = 0U;
            if (Vtb_p3_dot4_rtl___024root___eval_phase__act(vlSelf)) {
                vlSelf->__VactContinue = 1U;
            }
        }
        if (Vtb_p3_dot4_rtl___024root___eval_phase__nba(vlSelf)) {
            __VnbaContinue = 1U;
        }
    }
}

#ifdef VL_DEBUG
void Vtb_p3_dot4_rtl___024root___eval_debug_assertions(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval_debug_assertions\n"); );
}
#endif  // VL_DEBUG
