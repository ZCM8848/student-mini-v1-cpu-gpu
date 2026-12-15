#!/usr/bin/env python3
"""Starfield duotone grade + downscale the four real silicon images. Writes only demo/assets/."""
import json, pathlib
import numpy as np
from PIL import Image

root = pathlib.Path(__file__).resolve().parents[2]
out = pathlib.Path(__file__).resolve().parent.parent / "assets"
out.mkdir(exist_ok=True)

PAL = {
    "ice": ["#04030f", "#101743", "#274fb0", "#6fe9ff", "#f2ffff"],
    "violet": ["#05030f", "#170f3f", "#4b2a9c", "#b06bff", "#ffe9ff"],
    "duo": ["#05050f", "#121a46", "#2f5fd0", "#8f7bff", "#f6ecff"],
    "teal": ["#02050f", "#062a45", "#0b6f8e", "#4fe6da", "#efffff"],
}


def hex2rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def duotone(im, stops, gamma=0.9, chroma=0.10):
    a = np.asarray(im.convert("RGB"), np.float32) / 255
    lum = (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2])
    lo, hi = np.percentile(lum, 1), np.percentile(lum, 99)
    t = np.clip((lum - lo) / max(hi - lo, 1e-6), 0, 1) ** gamma
    P = np.array([hex2rgb(c) for c in stops], np.float32)
    pos = np.linspace(0, 1, len(P))
    out = np.stack([np.interp(t, pos, P[:, i]) for i in range(3)], -1)
    mx = a.max(2); mn = a.min(2)
    sat = (mx - mn) / np.maximum(mx, 1e-6)
    tint = (a / np.maximum(mx[..., None], 1e-6)) * mx[..., None]
    out = out * (1 - chroma * sat[..., None]) + tint * (chroma * sat[..., None])
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))


jobs = [
    ("cpu_v5_klayout_full_die.png", "cpu_die", 1400, "ice", 86, 1.02),
    ("cpu_v5_klayout_core_closeup.png", "cpu_core", 1200, "ice", 84, 1.06),
    ("gpu_vortex_3d_preview.jpg", "gpu_3d", 1400, "violet", 88, 1.0),
    ("gpu_closeup_met2_routing.png", "gpu_met2", 1500, "violet", 84, 1.02),
]
fig_jobs = [
    ("fig35_commercial_crossval.png", "fig35", 1500, 88),
    ("fig36_hand_models_vs_eda.png", "fig36", 1500, 88),
    ("fig37_gpu_p3_sw_opt_and_ablation.png", "fig37", 1500, 88),
]
manifest = []
for name, key, maxw, pal, q, val in jobs:
    p = root / "visualizations" / "assets" / name
    im = Image.open(p).convert("RGB")
    if im.width > maxw:
        im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
    im = duotone(im, PAL[pal])
    if val != 1:
        a = np.asarray(im, np.float32) * val
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    dst = out / f"{key}.webp"
    im.save(dst, "WEBP", quality=q, method=6)
    manifest.append({"key": key, "src": str(p.relative_to(root)), "w": im.width, "h": im.height,
                     "bytes": dst.stat().st_size, "grade": pal})
    print(key, im.size, dst.stat().st_size)
# newly added report figures: keep original figure colours (charts must stay readable)
for name, key, maxw, q in fig_jobs:
    p = root / "visualizations" / "figures" / name
    im = Image.open(p).convert("RGB")
    if im.width > maxw:
        im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
    dst = out / f"{key}.webp"
    im.save(dst, "WEBP", quality=q, method=6)
    manifest.append({"key": key, "src": str(p.relative_to(root)), "w": im.width, "h": im.height,
                     "bytes": dst.stat().st_size, "grade": "original"})
    print(key, im.size, dst.stat().st_size)
(out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
print("total", sum(m["bytes"] for m in manifest) / 1024, "KB")
