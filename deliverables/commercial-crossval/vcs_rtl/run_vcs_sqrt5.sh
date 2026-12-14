cd /home/stu3/Desktop/commercial-signoff
RTL=inputs/cpu_rtl
# 1. generate zero-filled sim_sram.init (2048 x 32-bit) - not in repo
python -c "import sys; sys.stdout.write('\n'.join(['00000000']*2048)+'\n')" > $RTL/sim_sram.init
echo "sim_sram.init lines: $(wc -l < $RTL/sim_sram.init)"

# 2. VCS compile
vcs -full64 -sverilog -licwait 10 -timescale=1ns/1ps +neg_tchk -debug_access+all \
    -suppress=TFIPC -CFLAGS "-w" +error+200 \
    $RTL/sim.v $RTL/VexRiscv_Full_4k.v \
    $RTL/course_csr.sv $RTL/litex_wishbone_csr_bridge.sv \
    $RTL/litex_descriptor_engine.sv $RTL/litex_native_dma_bridge.sv \
    $RTL/student_mini_native_dma_bridge.sv $RTL/accelerator_shell.sv \
    vcs_rtl/tb_rtl_sqrt5.v \
    -o vcs_rtl/simv_sqrt5 > vcs_rtl/vcs_compile.log 2>&1
echo "VCS_COMPILE_EXIT=$?"
if [ ! -x vcs_rtl/simv_sqrt5 ]; then echo "NO_SIMV"; grep -nE 'Error' vcs_rtl/vcs_compile.log | head -15; exit 1; fi

# 3. run from $RTL so $readmemh finds the .init files
cd $RTL
for i in 1 2 3 4 5; do
  ../../vcs_rtl/simv_sqrt5 +vcs+lic+wait > ../../vcs_rtl/vcs_sim.log 2>&1
  if grep -qi 'Cannot connect\|Failed to obtain license' ../../vcs_rtl/vcs_sim.log; then
    echo "sim attempt $i lic-down"; sleep 20
  else echo "sim attempt $i ran"; break; fi
done
echo "VCS_SIM_EXIT=$?"
echo "=== sim markers ==="
grep -nE 'VCS_MATCH_COMPLETE|VCS_SIM_DONE|VCS_SIM_TIMEOUT' ../../vcs_rtl/vcs_sim.log | head
echo "=== uart_output.log size ==="
ls -l uart_output.log 2>/dev/null
echo "=== golden marker in uart output ==="
grep -a 'STUDENT_NATIVE_CPU' uart_output.log 2>/dev/null | head -5
