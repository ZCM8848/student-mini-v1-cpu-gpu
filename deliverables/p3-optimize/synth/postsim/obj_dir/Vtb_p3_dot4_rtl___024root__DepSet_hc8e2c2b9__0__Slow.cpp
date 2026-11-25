// Verilated -*- C++ -*-
// DESCRIPTION: Verilator output: Design implementation internals
// See Vtb_p3_dot4_rtl.h for the primary calling header

#include "Vtb_p3_dot4_rtl__pch.h"
#include "Vtb_p3_dot4_rtl__Syms.h"
#include "Vtb_p3_dot4_rtl___024root.h"

VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___eval_initial__TOP(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval_initial__TOP\n"); );
    // Init
    VlWide<4>/*127:0*/ __Vtemp_1;
    // Body
    __Vtemp_1[0U] = 0x2e766364U;
    __Vtemp_1[1U] = 0x5f72746cU;
    __Vtemp_1[2U] = 0x646f7434U;
    __Vtemp_1[3U] = 0x70335fU;
    vlSymsp->_vm_contextp__->dumpfile(VL_CVT_PACK_STR_NW(4, __Vtemp_1));
    VL_PRINTF_MT("-Info: postsim/tb_p3_dot4_rtl.v:173: $dumpvar ignored, as Verilated without --trace\n");
}

#ifdef VL_DEBUG
VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___dump_triggers__stl(Vtb_p3_dot4_rtl___024root* vlSelf);
#endif  // VL_DEBUG

VL_ATTR_COLD void Vtb_p3_dot4_rtl___024root___eval_triggers__stl(Vtb_p3_dot4_rtl___024root* vlSelf) {
    if (false && vlSelf) {}  // Prevent unused
    Vtb_p3_dot4_rtl__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_p3_dot4_rtl___024root___eval_triggers__stl\n"); );
    // Body
    vlSelf->__VstlTriggered.set(0U, (IData)(vlSelf->__VstlFirstIteration));
#ifdef VL_DEBUG
    if (VL_UNLIKELY(vlSymsp->_vm_contextp__->debug())) {
        Vtb_p3_dot4_rtl___024root___dump_triggers__stl(vlSelf);
    }
#endif
}
