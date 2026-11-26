# Verilated -*- Makefile -*-
# DESCRIPTION: Verilator output: Makefile for building Verilated archive or executable
#
# Execute this makefile from the object directory:
#    make -f Vrtlsim_shim.mk

default: /home/casey/.local/share/opencode/worktree/b9b688/gpu-nano-rtlsim/deliverables/vortex-nano-rtl/build/kernel/vortex-build/sw/runtime/librtlsim.so

### Constants...
# Perl executable (from $PERL, defaults to 'perl' if not set)
PERL = perl
# Python3 executable (from $PYTHON3, defaults to 'python3' if not set)
PYTHON3 = python3
# Path to Verilator kit (from $VERILATOR_ROOT)
VERILATOR_ROOT = /home/soclab/tools/vortex-prefix/verilator/share/verilator
# SystemC include directory with systemc.h (from $SYSTEMC_INCLUDE)
SYSTEMC_INCLUDE ?=
# SystemC library directory with libsystemc.a (from $SYSTEMC_LIBDIR)
SYSTEMC_LIBDIR ?=

### Switches...
# C++ code coverage  0/1 (from --prof-c)
VM_PROFC = 0
# SystemC output mode?  0/1 (from --sc)
VM_SC = 0
# Legacy or SystemC output mode?  0/1 (from --sc)
VM_SP_OR_SC = $(VM_SC)
# Deprecated
VM_PCLI = 1
# Deprecated: SystemC architecture to find link library path (from $SYSTEMC_ARCH)
VM_SC_TARGET_ARCH = linux

### Vars...
# Design prefix (from --prefix)
VM_PREFIX = Vrtlsim_shim
# Module prefix (from --prefix)
VM_MODPREFIX = Vrtlsim_shim
# User CFLAGS (from -CFLAGS on Verilator command line)
VM_USER_CFLAGS = \
  -std=c++17 -Wall -Wextra -Wfatal-errors -Wno-array-bounds -fPIC -Wno-maybe-uninitialized -fno-tree-loop-distribute-patterns -I/home/casey/.local/share/opencode/worktree/b9b688/gpu-nano-rtlsim/deliverables/vortex-nano-rtl/build/kernel/vortex-build/sw -I/home/casey/.local/share/opencode/worktree/b9b688/gpu-nano-rtlsim/deliverables/vortex-nano-rtl/build/kernel/vortex-build/hw -I/tmp/opencode/vortex-b8c5a243/sim/common -I/tmp/opencode/vortex-b8c5a243/sw/common -I/tmp/opencode/vortex-b8c5a243/third_party/softfloat/source/include -I/tmp/opencode/vortex-b8c5a243/third_party/ramulator/ext/spdlog/include -I/tmp/opencode/vortex-b8c5a243/third_party/ramulator/ext/yaml-cpp/include -I/tmp/opencode/vortex-b8c5a243/third_party/ramulator/src -DVX_CFG_XLEN=32 -DVX_CFG_XLEN_32 -DVX_CFG_NUM_CORES=1 -DVX_CFG_NUM_WARPS=2 -DVX_CFG_NUM_THREADS=4 -DVX_CFG_FPU_TYPE=STD -DVX_CFG_LMEM_LOG_SIZE=16 -DSIMULATION -DSV_DPI -O2 -DNDEBUG \

# User LDLIBS (from -LDFLAGS on Verilator command line)
VM_USER_LDLIBS = \
  -shared /tmp/opencode/vortex-b8c5a243/third_party/softfloat/build/Linux-x86_64-GCC/softfloat.a -Wl,-rpath,/tmp/opencode/vortex-b8c5a243/third_party/ramulator  -L/tmp/opencode/vortex-b8c5a243/third_party/ramulator -lramulator \

# User .cpp files (from .cpp's on Verilator command line)
VM_USER_CLASSES = \
  dpi_float \
  dpi_util \
  cout_drainer \
  dram_sim \
  elf_loader \
  host_monitor \
  mem \
  processor \
  rvfloats \
  softfloat_ext \
  util \

# User .cpp directories (from .cpp's on Verilator command line)
VM_USER_DIR = \
  ../../../../../../../../../../../../../../../../tmp/opencode/vortex-b8c5a243/hw/dpi \
  ../../../../../../../../../../../../../../../../tmp/opencode/vortex-b8c5a243/sim/common \
  ../../../../../../../../../../../../../../../../tmp/opencode/vortex-b8c5a243/sim/rtlsim \
  ../../../../../../../../../../../../../../../../tmp/opencode/vortex-b8c5a243/sw/common \
  ../../../sim/rtlsim \

### Default rules...
# Include list of all generated classes
include Vrtlsim_shim_classes.mk
# Include global rules
include $(VERILATOR_ROOT)/include/verilated.mk

### Executable rules... (from --exe)
VPATH += $(VM_USER_DIR)

dpi_float.o: /tmp/opencode/vortex-b8c5a243/hw/dpi/dpi_float.cpp 
	$(OBJCACHE) $(CXX) $(CXXFLAGS) $(CPPFLAGS) $(OPT_FAST)  -c -o $@ $<
dpi_util.o: /tmp/opencode/vortex-b8c5a243/hw/dpi/dpi_util.cpp 
	$(OBJCACHE) $(CXX) $(CXXFLAGS) $(CPPFLAGS) $(OPT_FAST)  -c -o $@ $<
cout_drainer.o: /tmp/opencode/vortex-b8c5a243/sim/common/cout_drainer.cpp 
	$(OBJCACHE) $(CXX) $(CXXFLAGS) $(CPPFLAGS) $(OPT_FAST)  -c -o $@ $<
dram_sim.o: /tmp/opencode/vortex-b8c5a243/sim/common/dram_sim.cpp 
	$(OBJCACHE) $(CXX) $(CXXFLAGS) $(CPPFLAGS) $(OPT_FAST)  -c -o $@ $<
elf_loader.o: /tmp/opencode/vortex-b8c5a243/sim/common/elf_loader.cpp 
	$(OBJCACHE) $(CXX) $(CXXFLAGS) $(CPPFLAGS) $(OPT_FAST)  -c -o $@ $<
host_monitor.o: /tmp/opencode/vortex-b8c5a243/sim/common/host_monitor.cpp 
	$(OBJCACHE) $(CXX) $(CXXFLAGS) $(CPPFLAGS) $(OPT_FAST)  -c -o $@ $<
mem.o: /tmp/opencode/vortex-b8c5a243/sim/common/mem.cpp 
	$(OBJCACHE) $(CXX) $(CXXFLAGS) $(CPPFLAGS) $(OPT_FAST)  -c -o $@ $<
processor.o: /tmp/opencode/vortex-b8c5a243/sim/rtlsim/processor.cpp 
	$(OBJCACHE) $(CXX) $(CXXFLAGS) $(CPPFLAGS) $(OPT_FAST)  -c -o $@ $<
rvfloats.o: /tmp/opencode/vortex-b8c5a243/sw/common/rvfloats.cpp 
	$(OBJCACHE) $(CXX) $(CXXFLAGS) $(CPPFLAGS) $(OPT_FAST)  -c -o $@ $<
softfloat_ext.o: /tmp/opencode/vortex-b8c5a243/sw/common/softfloat_ext.cpp 
	$(OBJCACHE) $(CXX) $(CXXFLAGS) $(CPPFLAGS) $(OPT_FAST)  -c -o $@ $<
util.o: /tmp/opencode/vortex-b8c5a243/sw/common/util.cpp 
	$(OBJCACHE) $(CXX) $(CXXFLAGS) $(CPPFLAGS) $(OPT_FAST)  -c -o $@ $<

### Link rules... (from --exe)
/home/casey/.local/share/opencode/worktree/b9b688/gpu-nano-rtlsim/deliverables/vortex-nano-rtl/build/kernel/vortex-build/sw/runtime/librtlsim.so: $(VK_USER_OBJS) $(VK_GLOBAL_OBJS) $(VM_PREFIX)__ALL.a
	$(LINK) $(LDFLAGS) $^ $(LOADLIBES) $(LDLIBS) $(LIBS) $(SC_LIBS) -o $@

# Verilated -*- Makefile -*-
