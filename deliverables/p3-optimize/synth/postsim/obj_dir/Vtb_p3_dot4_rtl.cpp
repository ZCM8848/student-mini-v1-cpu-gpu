// Verilated -*- C++ -*-
// DESCRIPTION: Verilator output: Model implementation (design independent parts)

#include "Vtb_p3_dot4_rtl__pch.h"

//============================================================
// Constructors

Vtb_p3_dot4_rtl::Vtb_p3_dot4_rtl(VerilatedContext* _vcontextp__, const char* _vcname__)
    : VerilatedModel{*_vcontextp__}
    , vlSymsp{new Vtb_p3_dot4_rtl__Syms(contextp(), _vcname__, this)}
    , rootp{&(vlSymsp->TOP)}
{
    // Register model with the context
    contextp()->addModel(this);
}

Vtb_p3_dot4_rtl::Vtb_p3_dot4_rtl(const char* _vcname__)
    : Vtb_p3_dot4_rtl(Verilated::threadContextp(), _vcname__)
{
}

//============================================================
// Destructor

Vtb_p3_dot4_rtl::~Vtb_p3_dot4_rtl() {
    delete vlSymsp;
}

//============================================================
// Evaluation function

#ifdef VL_DEBUG
void Vtb_p3_dot4_rtl___024root___eval_debug_assertions(Vtb_p3_dot4_rtl___024root* vlSelf);
#endif  // VL_DEBUG
void Vtb_p3_dot4_rtl___024root___eval_static(Vtb_p3_dot4_rtl___024root* vlSelf);
void Vtb_p3_dot4_rtl___024root___eval_initial(Vtb_p3_dot4_rtl___024root* vlSelf);
void Vtb_p3_dot4_rtl___024root___eval_settle(Vtb_p3_dot4_rtl___024root* vlSelf);
void Vtb_p3_dot4_rtl___024root___eval(Vtb_p3_dot4_rtl___024root* vlSelf);

void Vtb_p3_dot4_rtl::eval_step() {
    VL_DEBUG_IF(VL_DBG_MSGF("+++++TOP Evaluate Vtb_p3_dot4_rtl::eval_step\n"); );
#ifdef VL_DEBUG
    // Debug assertions
    Vtb_p3_dot4_rtl___024root___eval_debug_assertions(&(vlSymsp->TOP));
#endif  // VL_DEBUG
    vlSymsp->__Vm_deleter.deleteAll();
    if (VL_UNLIKELY(!vlSymsp->__Vm_didInit)) {
        vlSymsp->__Vm_didInit = true;
        VL_DEBUG_IF(VL_DBG_MSGF("+ Initial\n"););
        Vtb_p3_dot4_rtl___024root___eval_static(&(vlSymsp->TOP));
        Vtb_p3_dot4_rtl___024root___eval_initial(&(vlSymsp->TOP));
        Vtb_p3_dot4_rtl___024root___eval_settle(&(vlSymsp->TOP));
    }
    VL_DEBUG_IF(VL_DBG_MSGF("+ Eval\n"););
    Vtb_p3_dot4_rtl___024root___eval(&(vlSymsp->TOP));
    // Evaluate cleanup
    Verilated::endOfEval(vlSymsp->__Vm_evalMsgQp);
}

//============================================================
// Events and timing
bool Vtb_p3_dot4_rtl::eventsPending() { return !vlSymsp->TOP.__VdlySched.empty(); }

uint64_t Vtb_p3_dot4_rtl::nextTimeSlot() { return vlSymsp->TOP.__VdlySched.nextTimeSlot(); }

//============================================================
// Utilities

const char* Vtb_p3_dot4_rtl::name() const {
    return vlSymsp->name();
}

//============================================================
// Invoke final blocks

void Vtb_p3_dot4_rtl___024root___eval_final(Vtb_p3_dot4_rtl___024root* vlSelf);

VL_ATTR_COLD void Vtb_p3_dot4_rtl::final() {
    Vtb_p3_dot4_rtl___024root___eval_final(&(vlSymsp->TOP));
}

//============================================================
// Implementations of abstract methods from VerilatedModel

const char* Vtb_p3_dot4_rtl::hierName() const { return vlSymsp->name(); }
const char* Vtb_p3_dot4_rtl::modelName() const { return "Vtb_p3_dot4_rtl"; }
unsigned Vtb_p3_dot4_rtl::threads() const { return 1; }
void Vtb_p3_dot4_rtl::prepareClone() const { contextp()->prepareClone(); }
void Vtb_p3_dot4_rtl::atClone() const {
    contextp()->threadPoolpOnClone();
}

//============================================================
// Trace configuration

VL_ATTR_COLD void Vtb_p3_dot4_rtl::trace(VerilatedVcdC* tfp, int levels, int options) {
    vl_fatal(__FILE__, __LINE__, __FILE__,"'Vtb_p3_dot4_rtl::trace()' called on model that was Verilated without --trace option");
}
