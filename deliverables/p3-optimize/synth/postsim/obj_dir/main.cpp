#include "Vtb_p3_dot4_rtl.h"
#include "verilated.h"
int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    Vtb_p3_dot4_rtl* tb = new Vtb_p3_dot4_rtl;
    tb->eval();
    delete tb;
    return 0;
}
