from openram import OPTS
OPTS.use_nix = False
tech_name = "sky130"
word_size = 32
num_words = 1024
write_size = 8
num_rw_ports = 0
num_w_ports = 1
num_r_ports = 1
nominal_corner_only = True
check_lvsdrc = False
route_supplies = "ring"
uniquify = True
output_name = "vortex_sp_32x1024_w4"
import os
output_path = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(os.environ.get("SOC_ROOT", os.getcwd()), "deliverables/gpu-signoff/openram/vortex_sp_32x1024_w4")
