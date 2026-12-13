SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SRC="${NANO_RUN_SOURCES:-/home/casey/nano-run/sources}"
LITEX_SIM_MK="${LITEX_SIM_MK:-/home/soclab/src/litex/litex/build/sim/core/Makefile}"
rm -rf obj_dir/
make -C . -f "$LITEX_SIM_MK" CC_SRCS="--cc $SRC/build/vexriscv-profiles/VexRiscv_Full_4k.v --cc $SRC/shared/rtl/course_csr.sv --cc $SRC/shared/rtl/litex_wishbone_csr_bridge.sv --cc $SRC/shared/rtl/litex_descriptor_engine.sv --cc $SRC/shared/rtl/litex_native_dma_bridge.sv --cc $SRC/exercises/05-integration/05.01-ibex-accelerator/solution/rtl/accelerator_shell.sv --cc $SRC/shared/rtl/student_mini_native_dma_bridge.sv --cc $SCRIPT_DIR/sim.v " OPT_LEVEL=O3
