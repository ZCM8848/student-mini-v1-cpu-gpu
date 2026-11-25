// Verilated -*- C++ -*-
// DESCRIPTION: Verilator output: Design implementation internals
// See Vtb_p3_dot4_rtl.h for the primary calling header

#include "Vtb_p3_dot4_rtl__pch.h"
#include "Vtb_p3_dot4_rtl__Syms.h"
#include "Vtb_p3_dot4_rtl___024root.h"

void Vtb_p3_dot4_rtl___024root___ctor_var_reset(Vtb_p3_dot4_rtl___024root* vlSelf);

Vtb_p3_dot4_rtl___024root::Vtb_p3_dot4_rtl___024root(Vtb_p3_dot4_rtl__Syms* symsp, const char* v__name)
    : VerilatedModule{v__name}
    , __VdlySched{*symsp->_vm_contextp__}
    , vlSymsp{symsp}
 {
    // Reset structure values
    Vtb_p3_dot4_rtl___024root___ctor_var_reset(this);
}

void Vtb_p3_dot4_rtl___024root::__Vconfigure(bool first) {
    if (false && first) {}  // Prevent unused
}

Vtb_p3_dot4_rtl___024root::~Vtb_p3_dot4_rtl___024root() {
}
