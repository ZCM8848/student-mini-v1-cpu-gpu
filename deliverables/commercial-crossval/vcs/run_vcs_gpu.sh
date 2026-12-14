cd /home/stu3/Desktop/commercial-signoff/vcs
# prepare escaped copies of sky130 cell Verilog (avoid $-in-UDP-name VCS lexer issue)
python /home/stu3/Desktop/commercial-signoff/vcs/prep_models.py \
   ../pdk/sky130/libs.ref/sky130_fd_sc_hd/verilog/primitives.v \
   ../pdk/sky130/libs.ref/sky130_fd_sc_hd/verilog/sky130_fd_sc_hd.v 2>&1
# patch bleeder cell specify referencing undeclared VPWR (cell unused by netlist)
sed -i 's/(SHORT => VPWR)/(SHORT => SHORT)/g' ../pdk/sky130/libs.ref/sky130_fd_sc_hd/verilog/sky130_fd_sc_hd.v.esc
echo "=== compile with escaped models (UDP-based, no NO_PRIMITIVES) ==="
vcs -full64 -licwait 10 +vcs+initreg+random -timescale=1ns/1ps +neg_tchk +negdelays \
    -debug_access+all -suppress=TFIPC -CFLAGS "-w" +error+100 \
    ../inputs/gpu/gpu_vortex_pincmp_final.v \
    ../pdk/sky130/libs.ref/sky130_fd_sc_hd/verilog/primitives.v.esc \
    ../pdk/sky130/libs.ref/sky130_fd_sc_hd/verilog/sky130_fd_sc_hd.v.esc \
    ../pdk/macros_v/vortex_sp_32x1024_w4.v \
    ../pdk/macros_v/vortex_sp_32x256_w1.v \
    ../pdk/macros_v/vortex_sp_64x128_w8.v \
    ../pdk/macros_v/vortex_dp_80x64_w4.v \
    tb_gate_gpu.v \
    -o simv_gpu > vcs_compile.log 2>&1
echo "VCS_COMPILE_EXIT=$?"
if [ ! -x simv_gpu ]; then echo "NO_SIMV"; grep -nE 'Error' vcs_compile.log | head -15; exit 1; fi
echo "=== run sim ==="
for i in 1 2 3 4 5; do
  ./simv_gpu +vcs+initreg+0 +vcs+lic+wait > vcs_sim.log 2>&1
  if grep -qi 'Cannot connect\|Failed to obtain license' vcs_sim.log; then echo "sim attempt $i lic-down"; sleep 20; else echo "sim attempt $i ran"; break; fi
done
echo "VCS_SIM_EXIT=$?"
grep -nE 'VCS_SIM_DONE|VCS_SIM_TIMEOUT|X_DETECTED' vcs_sim.log | head -20
echo "X_DETECTED count:"; grep -cE 'X_DETECTED' vcs_sim.log
grep -nE 'SDF|Annotate|Warning.*Delay|Error' vcs_sim.log | head -10
