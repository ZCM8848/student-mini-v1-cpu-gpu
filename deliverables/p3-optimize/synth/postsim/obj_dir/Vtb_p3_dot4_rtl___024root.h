// Verilated -*- C++ -*-
// DESCRIPTION: Verilator output: Design internal header
// See Vtb_p3_dot4_rtl.h for the primary calling header

#ifndef VERILATED_VTB_P3_DOT4_RTL___024ROOT_H_
#define VERILATED_VTB_P3_DOT4_RTL___024ROOT_H_  // guard

#include "verilated.h"
#include "verilated_timing.h"


class Vtb_p3_dot4_rtl__Syms;

class alignas(VL_CACHE_LINE_BYTES) Vtb_p3_dot4_rtl___024root final : public VerilatedModule {
  public:

    // DESIGN SPECIFIC STATE
    CData/*0:0*/ tb_p3_dot4_rtl__DOT__clk;
    CData/*0:0*/ tb_p3_dot4_rtl__DOT__reset;
    CData/*0:0*/ tb_p3_dot4_rtl__DOT__io_cyc;
    CData/*0:0*/ tb_p3_dot4_rtl__DOT__io_stb;
    CData/*0:0*/ tb_p3_dot4_rtl__DOT__io_we;
    CData/*3:0*/ tb_p3_dot4_rtl__DOT__io_adr;
    CData/*0:0*/ tb_p3_dot4_rtl__DOT__io_ack;
    CData/*0:0*/ __VstlFirstIteration;
    CData/*0:0*/ __Vtrigprevexpr___TOP__tb_p3_dot4_rtl__DOT__clk__0;
    CData/*0:0*/ __VactContinue;
    IData/*31:0*/ tb_p3_dot4_rtl__DOT__io_dat_mosi;
    IData/*31:0*/ tb_p3_dot4_rtl__DOT__io_dat_miso;
    IData/*31:0*/ tb_p3_dot4_rtl__DOT__errors;
    IData/*31:0*/ tb_p3_dot4_rtl__DOT__total_ops;
    IData/*31:0*/ tb_p3_dot4_rtl__DOT__dut__DOT__op_a;
    IData/*31:0*/ tb_p3_dot4_rtl__DOT__dut__DOT__op_b;
    IData/*31:0*/ __VactIterCount;
    VlUnpacked<IData/*31:0*/, 16> tb_p3_dot4_rtl__DOT__test_A;
    VlUnpacked<IData/*31:0*/, 16> tb_p3_dot4_rtl__DOT__test_B;
    VlUnpacked<IData/*31:0*/, 16> tb_p3_dot4_rtl__DOT__expected;
    VlDelayScheduler __VdlySched;
    VlTriggerScheduler __VtrigSched_h4172079e__0;
    VlTriggerScheduler __VtrigSched_h4172085b__0;
    VlTriggerVec<1> __VstlTriggered;
    VlTriggerVec<3> __VactTriggered;
    VlTriggerVec<3> __VnbaTriggered;

    // INTERNAL VARIABLES
    Vtb_p3_dot4_rtl__Syms* const vlSymsp;

    // CONSTRUCTORS
    Vtb_p3_dot4_rtl___024root(Vtb_p3_dot4_rtl__Syms* symsp, const char* v__name);
    ~Vtb_p3_dot4_rtl___024root();
    VL_UNCOPYABLE(Vtb_p3_dot4_rtl___024root);

    // INTERNAL METHODS
    void __Vconfigure(bool first);
};


#endif  // guard
