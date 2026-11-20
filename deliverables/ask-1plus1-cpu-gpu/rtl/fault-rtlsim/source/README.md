# RTLSIM source overlay (modified files)

`sim/rtlsim/rtlsim_shim.sv` and `sim/rtlsim/processor.cpp` are the two files changed
to add the bus-fault witness:

- `rtlsim_shim.sv`: adds `fault_o`; detects a read to the reserved line window
  `0x03800000..0x0380003F` (byte `0xE0000000`); sticky `fault_q` cleared by `start`.
- `processor.cpp`: after each launch, prints
  `STUDENT_GPU_DEVICE_STATUS fault=<0|1> busy=<0|1>`.

The other RTLSIM sources are not duplicated here; the build overlay used
`/home/soclab/src/vortex/sim/rtlsim` for them. The full build overlay was assembled
from `/home/soclab/src/vortex` with symlinks for `sw`, `hw`, `third_party`, `ci`,
`tests`, and `VX_config.toml`; those symlinks are not committed because they point
outside this delivery.
