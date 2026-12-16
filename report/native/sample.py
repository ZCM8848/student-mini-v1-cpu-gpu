import sys, os, json
sys.path.insert(0, r"C:/Users/Casey/Documents/student-mini-v1-cpu-gpu/report/.figdeps")
sys.path.insert(0, r"C:/Users/Casey/Documents/student-mini-v1-cpu-gpu/report/native")
from plot_style import apply_style, C, style_axes, save, panel_label
import matplotlib.pyplot as plt
apply_style()
fig, ax = plt.subplots(figsize=(6.5, 3.1))
x = ["CPU 基线", "CPU 优化", "GPU 基线", "GPU 优化"]
y = [1.0, 1.85, 1.0, 1.24]
cols = [C["cpu_base"], C["cpu_opt"], C["gpu_base"], C["gpu_opt"]]
ax.bar(x, y, color=cols, width=0.58)
ax.set_ylim(0, 2.0)
ax.set_ylabel("加速比（×）")
style_axes(ax)
for i, v in enumerate(y):
    ax.text(i, v + 0.05, f"{v:.2f}×", ha="center", va="bottom", fontsize=9, color=C["ink"])
ax.set_yticks([0,0.5,1.0,1.5,2.0])
fig.tight_layout()
save(fig, r"C:/Users/Casey/Documents/student-mini-v1-cpu-gpu/report/native/sample.png")
print("saved sample")
