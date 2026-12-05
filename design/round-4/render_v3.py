"""Design round 4, third look: ink and pastel on paper. Renders the map in each Catppuccin flavour (small, for the
flavour board) and copies the lineage pictures (earlier rounds, Peter's references) into the canvas, resized.

  .venv/bin/python -I design/round-4/render_v3.py
"""
import importlib.util, pathlib, sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("render4", HERE / "render.py")
R4 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(R4)
R2 = R4.R2
IMG = ROOT / "design" / "round-2" / "canvas" / "project" / "img"

# Catppuccin: base, contour line, outline (ink), dot colour, highlight (pink)
FLAVOURS = {
    "latte": ("#EFF1F5", "#BCC0CC", "#1E1E2E", "#4C4F69", "#EA76CB"),
    "frappe": ("#303446", "#51576D", "#C6D0F5", "#A5ADCE", "#F4B8E4"),
    "macchiato": ("#24273A", "#494D64", "#CAD3F5", "#A5ADCB", "#F5BDE6"),
    "mocha": ("#1E1E2E", "#45475A", "#CDD6F4", "#A6ADC8", "#F5C2E7"),
}
TEAM = set(R4.TEAM)
hi = [i for i, r in enumerate(R4.works) if r["month"] >= "2026-01" and TEAM & set(R4.ip.get(r["id"], []))]


def flavour_map(name, base, line, edge, dot, pink, w=680, h=380):
    fig, ax = R4.new_map(w, h, bg=base)
    tot = ndimage.gaussian_filter(R4.TOT, 2.0)
    lv = np.quantile(tot[tot > tot.max() * 0.01], np.linspace(0.12, 0.98, 9))
    ax.contour(R4.gxs, R4.gys, tot, levels=lv, colors=[line], linewidths=0.4, zorder=1)
    for k in range(R4.K):
        m = ndimage.gaussian_filter(((R4.DOM == k) & R4.INSIDE).astype(float), 1.4)
        if m.max() >= 0.5:
            ax.contour(R4.gxs, R4.gys, m, levels=[0.5], colors=[edge], linewidths=0.7, alpha=0.85, zorder=2)
    ax.scatter(R4.X, R4.Y, s=0.12, c=dot, alpha=0.45, linewidths=0, zorder=3)
    ax.scatter(R4.X[hi], R4.Y[hi], s=7, c=pink, linewidths=0.5, edgecolors=edge, zorder=6)
    R2.save(fig, name)


for k, v in FLAVOURS.items():
    flavour_map(f"r6-map-{k}", *v)
# the full-size light map for the brief
flavour_map("r6-map-latte-large", *FLAVOURS["latte"], w=1360, h=760)

# screenshots pasted into the design talk; they are not in the repo (set ROUND4_UPLOADS to their folder)
UP = pathlib.Path(__import__("os").environ.get("ROUND4_UPLOADS", "uploads"))
COPIES = {
    "lin-r1-field.png": ROOT / "proposals" / "06-field-by-meaning" / "screenshot.png",
    "lin-atlas.png": UP / "0e312e99-3f3c-4955-8bb3-60958dc667ba" / "rex-clipboard-ABD0A79E-9A5B-4B68-8182-423790DF2872.png",
    "lin-r3-reading.png": ROOT / "design" / "round-3" / "canvas" / "project" / "img" / "map.png",
    "lin-khaki.png": UP / "e3c8f7ce-d211-48cf-b683-6efc24608e57" / "rex-clipboard-9EAC5260-28E7-43EF-853A-FF16EA52AC75.png",
    "lin-ref-cartography.png": UP / "17e8b2c7-693e-4c5f-9481-e3f784d2771a" / "rex-clipboard-28092B60-A9B0-47CC-98C7-558E6E7DD085.png",
    "lin-ref-mobile.png": UP / "af62b238-95c1-46a4-9ee7-8080f2290321" / "rex-clipboard-ADAAF5D1-A9C4-4A99-BA62-9884AD4ED562.png",
}
for out, src in COPIES.items():
    im = Image.open(src).convert("RGB")
    im.thumbnail((900, 900))
    im.save(IMG / out, optimize=True)
    print(out, im.size, round((IMG / out).stat().st_size / 1e6, 2), "MB")
print("highlighted (human-AI teams query, 2026):", len(hi))
