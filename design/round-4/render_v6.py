"""Design round 4, board 24 (3 Dec 2026): sources on the map, full size. Four ways to show papers, talks, Hacker News,
YC and podcasts on the same terrain: ink dots; five source colours; research against builders in two colours; ink dots
over a quiet wash of the pooled research share (pool_weight: arXiv and Hacker News at 1,500 each, preprint twins 0).

  .venv/bin/python -I design/round-4/render_v6.py   # img/r9-*.png into the round-2 canvas, data_v6.json here
"""
import json, pathlib

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("render4", HERE / "render.py")
R4 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(R4)
R2 = R4.R2

PANEL, CONT, INDEX, EDGE, INK = "#EEEAE0", "#D2C6AC", "#A8946E", "#3A362E", "#2B2925"
DEEP = {"research": "#1E66F5", "talks": "#FE640B", "news": "#40A02B", "yc": "#8839EF", "podcasts": "#179299"}
RES, BLD = "#1E66F5", "#FE640B"            # Latte blue and peach: dots
RES_P, BLD_P = "#89B4FA", "#FAB387"        # Mocha blue and peach: the wash
W, H = 1360, 760


def base(wash=None):
    fig, ax = R4.new_map(W, H, bg=PANEL)
    if wash is not None:
        ax.imshow(wash, extent=(-R4.PAD, 1 + R4.PAD, -R4.PAD, 1 + R4.PAD), origin="lower", zorder=0, interpolation="bilinear", aspect="auto")
        ax.set_xlim(-R4.PAD, 1 + R4.PAD); ax.set_ylim(1 + R4.PAD, -R4.PAD)
    tot = ndimage.gaussian_filter(R4.TOT, 2.0)
    lv = np.quantile(tot[tot > tot.max() * 0.01], np.linspace(0.08, 0.98, 15))
    ax.contour(R4.gxs, R4.gys, tot, levels=[v for i, v in enumerate(lv) if i not in (4, 9, 14)], colors=[CONT], linewidths=0.45, zorder=1)
    ax.contour(R4.gxs, R4.gys, tot, levels=[lv[i] for i in (4, 9, 14)], colors=[INDEX], linewidths=1.0, zorder=1)
    for k in range(R4.K):
        m = ndimage.gaussian_filter(((R4.DOM == k) & R4.INSIDE).astype(float), 1.4)
        if m.max() >= 0.5:
            ax.contour(R4.gxs, R4.gys, m, levels=[0.5], colors=[EDGE], linewidths=0.8, alpha=0.75, zorder=2)
    return fig, ax


lens = np.array([r["lens"] for r in R4.works])
pw = np.array([float(r.get("pool_weight", 1.0)) for r in R4.works])
order = np.random.default_rng(3).permutation(len(lens))   # random draw order, so no source sits on top by rule

fig, ax = base()
ax.scatter(R4.X[order], R4.Y[order], s=2.2, c=[DEEP[l] for l in lens[order]], alpha=0.8, linewidths=0, zorder=3)
R2.save(fig, "r9-dots-five")

is_res = lens == "research"
fig, ax = base()
ax.scatter(R4.X[order], R4.Y[order], s=2.2, c=[RES if r else BLD for r in is_res[order]], alpha=0.8, linewidths=0, zorder=3)
R2.save(fig, "r9-dots-two")

# the wash: pooled research share per grid cell, smoothed; only where works are; paler the closer to even
rng_ = [[-R4.PAD, 1 + R4.PAD], [-R4.PAD, 1 + R4.PAD]]
Hr, _, _ = np.histogram2d(R4.Y[is_res], R4.X[is_res], bins=[R4.GY, R4.GX], range=rng_, weights=pw[is_res])
Hb, _, _ = np.histogram2d(R4.Y[~is_res], R4.X[~is_res], bins=[R4.GY, R4.GX], range=rng_, weights=pw[~is_res])
Sr, Sb = ndimage.gaussian_filter(Hr, 4.0), ndimage.gaussian_filter(Hb, 4.0)
share = Sr / np.maximum(Sr + Sb, 1e-9)
hexrgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
P, A, B = hexrgb(PANEL), hexrgb(RES_P), hexrgb(BLD_P)
d = np.clip((share - 0.5) * 2, -1, 1)          # +1 all research, -1 all builders, 0 even
t = np.abs(d)[..., None] * 0.6
img = np.where(d[..., None] > 0, P * (1 - t) + A * t, P * (1 - t) + B * t)
inside = ndimage.gaussian_filter(R4.INSIDE.astype(float), 1.4) > 0.5
img = np.where(inside[..., None], img, P)
fig, ax = base(wash=img)
ax.scatter(R4.X, R4.Y, s=0.35, c=INK, alpha=0.42, linewidths=0, zorder=3)
R2.save(fig, "r9-wash")

w_res, w_bld = float(pw[is_res].sum()), float(pw[~is_res].sum())
cells = inside & ((Sr + Sb) > 0)
data = {"made": "design/round-4/render_v6.py on corpus/ of 3 Dec 2026 (full-text map)",
        "works": int(len(lens)), "research_works": int(is_res.sum()), "builder_works": int((~is_res).sum()),
        "pooled": {"research": round(w_res), "builders": round(w_bld)},
        "wash_cells_inside": int(cells.sum()),
        "wash_share_research_2x": round(float((share[cells] > 2 / 3).mean()), 3),
        "wash_share_builders_2x": round(float((share[cells] < 1 / 3).mean()), 3)}
json.dump(data, open(HERE / "data_v6.json", "w"), indent=1)
print(json.dumps(data))
