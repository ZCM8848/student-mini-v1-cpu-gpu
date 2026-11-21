from openram import OPTS
OPTS.use_nix = False
word_size = 32
num_words = 1024
write_size = 8
num_spare_cols = 1
num_spare_rows = 1  # make num_rows odd so +dummy_row = even
tech_name = "sky130"
nominal_corner_only = True
check_lvsdrc = False
spice_name = "ngspice"
output_name = "vortex_sp_32x1024_w4"
