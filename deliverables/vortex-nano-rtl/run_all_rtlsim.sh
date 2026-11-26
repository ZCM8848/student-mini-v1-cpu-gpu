#!/bin/bash
# Run all 12 NanoChat sessions on Vortex RTLSIM
# Uses original RTLSIM libraries + -mllvm -vortex-branch-divergence=0 flag
set -e

ORIG_RT=/home/soclab/work/student-mini-v1-cpu-gpu-I2/build/student-mini/gpu/7b34c735d172525619b0b1f620f720c05e6dabfad538fa50b056647f939588c7/vortex-build/sw/runtime
TOOLS=/mnt/d/open-soc-ai-labs-vortex-tools
VS=/home/soclab/src/vortex
RT=/home/soclab/work/student-mini-v1-cpu-gpu-I2/build/student-mini/gpu/7b34c735d172525619b0b1f620f720c05e6dabfad538fa50b056647f939588c7/vortex-build
LIBVORTEX2=$RT/sw/kernel/libvortex2.a
NANO_NANO=/mnt/hotmodels/SOC/deliverables/ask-1plus1-cpu-gpu/rtl/gpu-rtlsim/native_nano
IMG_DIR=/mnt/hotmodels/SOC/deliverables/ask-1plus1-cpu-gpu/rtl/image-sqrt5

# Questions and their image directories (using source tree's prepare script)
SOURCE=/mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/sources
NPZ=$SOURCE/build/student-mini/native-nano/876398eac822028468e275044f350988a847429d5c3a2f3aed2be1e74ca47572/ptq.npz
CANDIDATE=$SOURCE/build/student-mini/native-nano/876398eac822028468e275044f350988a847429d5c3a2f3aed2be1e74ca47572

echo "$TOOLS/pocl/lib/libpocl.so.2" > /tmp/opencode/ocl-vendors/pocl.icd
export CUDA_VISIBLE_DEVICES='' HIP_VISIBLE_DEVICES=''
export OCL_ICD_VENDORS=/tmp/opencode/ocl-vendors
export LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu:$TOOLS/chipstar/lib:$TOOLS/pocl/lib:$ORIG_RT:$TOOLS/llvm-vortex/lib
export POCL_IGNORE_CL_STD=1 POCL_VORTEX_XLEN=32 LLVM_PREFIX=$TOOLS/llvm-vortex
export POCL_PATH_LLVM_SPIRV=$TOOLS/llvm-vortex/bin/llvm-spirv
export VORTEX_CP_POLL_TIMEOUT_S=600 VORTEX_DRIVER=rtlsim
export POCL_VORTEX_BINTOOL="OBJCOPY=$TOOLS/llvm-vortex/bin/llvm-objcopy $VS/sw/kernel/scripts/vxbin.py"
export POCL_VORTEX_CFLAGS="-O2 -ffp-contract=off -I$RT/sw --target=riscv32-unknown-elf -O3 -mcmodel=medany --sysroot=$TOOLS/riscv32-gnu-toolchain/riscv32-unknown-elf --gcc-toolchain=$TOOLS/riscv32-gnu-toolchain -fno-rtti -fno-exceptions -nostartfiles -nostdlib -fdata-sections -ffunction-sections -I$RT/sw -I$RT/hw -I$VS/sw/kernel/include -DVX_CFG_XLEN=32 -DVX_CFG_XLEN_32 -DNDEBUG -D__VORTEX__ -Xclang -target-feature -Xclang +xvortex -Xclang -target-feature -Xclang +zicond -mllvm -disable-loop-idiom-all -mllvm -vortex-branch-divergence=0 -march=rv32imaf -mabi=ilp32f"
export POCL_VORTEX_LDFLAGS="$LIBVORTEX2 -fuse-ld=lld -Wl,-z,norelro -Wl,-Bstatic,--gc-sections,-T$VS/sw/kernel/scripts/link32.ld,--defsym=STARTUP_ADDR=0x80000000 -L$TOOLS/libc32/lib -lm -lc $TOOLS/libcrt32/lib/baremetal/libclang_rt.builtins-riscv32.a"

QUESTIONS=("你好呀" "早上好" "嗨" "你叫什么" "你是谁呀" "介绍自己" "今天天气怎么样？" "今天会下雨吗？" "现在冷不冷？" "一加一等于几？" "1+1是多少？" "一加一？")
GOLDEN=("[23,52,109,4]" "[23,52,109,4]" "[23,52,109,4]" "[67,73,58,30,68,8,4]" "[67,73,58,30,68,8,4]" "[67,73,58,30,68,8,4]" "[67,69,84,97,90,56,71,51,82,8,4]" "[67,69,84,97,90,56,71,51,82,8,4]" "[67,69,84,97,90,56,71,51,82,8,4]" "[92,16,15,8,4]" "[92,16,15,8,4]" "[92,16,15,8,4]")

OUT_DIR=deliverables/vortex-nano-rtl/sessions
mkdir -p "$OUT_DIR"

PASS=0
FAIL=0

for i in $(seq 0 11); do
    Q="${QUESTIONS[$i]}"
    G="${GOLDEN[$i]}"
    
    # Prepare image for this question using source tree's export script
    IMG_WORK=$SOURCE/build/student-mini/selected-native-image
    IMG_DIR=$(python3 $SOURCE/scripts/export_student_mini_native_image.py --candidate $CANDIDATE/candidate.json --question "$Q" 2>/dev/null | grep -o '"work":"[^"]*"' | cut -d'"' -f4)
    if [ -z "$IMG_DIR" ]; then
        # Try to find existing image
        IMG_DIR=$(find $IMG_WORK -name "manifest.json" -exec python3 -c "import json,sys; m=json.load(open(sys.argv[1])); print(sys.argv[1].replace('/manifest.json','')) if m.get('question')=='$Q' else None" {} \; 2>/dev/null | head -1)
    fi
    
    if [ -z "$IMG_DIR" ] || [ ! -f "$IMG_DIR/image.bin" ]; then
        echo "FAIL q$i: cannot find image for '$Q'"
        FAIL=$((FAIL+1))
        continue
    fi
    
    echo "=== q$i: $Q ==="
    cd /mnt/hotmodels/SOC/deliverables/ask-1plus1-cpu-gpu/rtl/gpu-rtlsim
    timeout 600 ./native_nano "$IMG_DIR/image.bin" > "$OUT_DIR/q$i.log" 2>&1
    EXIT=$?
    
    # Parse tokens
    TOKENS=$(grep "STUDENT_NATIVE_TOKEN" "$OUT_DIR/q$i.log" | grep -o 'token=[0-9]*' | cut -d= -f2 | tr '\n' ',')
    TOKENS="[${TOKENS%,}]"
    
    if [ "$TOKENS" = "$G" ]; then
        echo "  PASS: $TOKENS"
        PASS=$((PASS+1))
    else
        echo "  FAIL: expected $G, got $TOKENS"
        FAIL=$((FAIL+1))
    fi
done

echo ""
echo "=== Results: $PASS/12 PASS, $FAIL FAIL ==="
