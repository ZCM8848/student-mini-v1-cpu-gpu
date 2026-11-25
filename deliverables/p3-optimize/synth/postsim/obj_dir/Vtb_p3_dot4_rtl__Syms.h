// Verilated -*- C++ -*-
// DESCRIPTION: Verilator output: Symbol table internal header
//
// Internal details; most calling programs do not need this header,
// unless using verilator public meta comments.

#ifndef VERILATED_VTB_P3_DOT4_RTL__SYMS_H_
#define VERILATED_VTB_P3_DOT4_RTL__SYMS_H_  // guard

#include "verilated.h"

// INCLUDE MODEL CLASS

#include "Vtb_p3_dot4_rtl.h"

// INCLUDE MODULE CLASSES
#include "Vtb_p3_dot4_rtl___024root.h"

// SYMS CLASS (contains all model state)
class alignas(VL_CACHE_LINE_BYTES)Vtb_p3_dot4_rtl__Syms final : public VerilatedSyms {
  public:
    // INTERNAL STATE
    Vtb_p3_dot4_rtl* const __Vm_modelp;
    VlDeleter __Vm_deleter;
    bool __Vm_didInit = false;

    // MODULE INSTANCE STATE
    Vtb_p3_dot4_rtl___024root      TOP;

    // CONSTRUCTORS
    Vtb_p3_dot4_rtl__Syms(VerilatedContext* contextp, const char* namep, Vtb_p3_dot4_rtl* modelp);
    ~Vtb_p3_dot4_rtl__Syms();

    // METHODS
    const char* name() { return TOP.name(); }
};

#endif  // guard
