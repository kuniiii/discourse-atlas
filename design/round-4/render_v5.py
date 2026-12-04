"""Design round 4, board 23 (3 Dec 2026): real thumbnails for the open questions. Dots by source in Latte's deep
accents (small marks), one small map per source, and one per year. Same terrain as r7-carto.

  .venv/bin/python -I design/round-4/render_v5.py   # img/r8-*.png into the round-2 canvas, data_v5.json here
"""
import collections, json, pathlib

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("render4", HERE / "render.py")
R4 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(R4)
R2 = R4.R2

PANEL, CONT, INDEX, EDGE, INK = "#EEEAE0", "#D2C6AC", "#A8946E", "#3A362E", "#2B2925"
DEEP = {"research": "#1E66F5", "talks": "#FE640B", "news": "#40A02B", "yc": "#8839EF", "podcasts": "#179299"}


def base(w, h, lw=1.0):
    fig, ax = R4.new_map(w, h, bg=PANEL)
    tot = ndimage.gaussian_filter(R4.TOT, 2.0)
    lv = np.quantile(tot[tot > tot.max() * 0.01], np.linspace(0.08, 0.98, 15))
    ax.contour(R4.gxs, R4.gys, tot, levels=[v for i, v in enumerate(lv) if i not in (4, 9, 14)], colors=[CONT], linewidths=0.4 * lw, zorder=1)
    ax.contour(R4.gxs, R4.gys, tot, levels=[lv[i] for i in (4, 9, 14)], colors=[INDEX], linewidths=0.9 * lw, zorder=1)
    for k in range(R4.K):
        m = ndimage.gaussian_filter(((R4.DOM == k) & R4.INSIDE).astype(float), 1.4)
        if m.max() >= 0.5:
            ax.contour(R4.gxs, R4.gys, m, levels=[0.5], colors=[EDGE], linewidths=0.7 * lw, alpha=0.7, zorder=2)
    return fig, ax


lens = np.array([r["lens"] for r in R4.works])
fig, ax = base(1360, 760)
order = np.argsort([{"research": 0, "talks": 1, "news": 2, "yc": 3, "podcasts": 4}[l] for l in lens])
ax.scatter(R4.X[order], R4.Y[order], s=1.4, c=[DEEP[l] for l in lens[order]], alpha=0.85, linewidths=0, zorder=3)
R2.save(fig, "r8-src-colour")
counts = collections.Counter(lens)
for l in DEEP:
    fig, ax = base(680, 380, lw=0.8)
    sel = lens == l
    ax.scatter(R4.X[sel], R4.Y[sel], s=0.9, c=INK, alpha=0.7, linewidths=0, zorder=3)
    R2.save(fig, f"r8-src-{l}")
years = np.array([str(r.get("date") or "")[:4] for r in R4.works])
for y in ("2025", "2026"):
    fig, ax = base(680, 380, lw=0.8)
    sel = years == y
    ax.scatter(R4.X[sel], R4.Y[sel], s=0.9, c=INK, alpha=0.7, linewidths=0, zorder=3)
    R2.save(fig, f"r8-year-{y}")
data = {"made": "design/round-4/render_v5.py on corpus/ of 3 Dec 2026 (full-text map)",
        "by_source": {R4.LENS_LABEL[k]: int(v) for k, v in counts.items()},
        "by_year": dict(collections.Counter(years)), "works": len(R4.works)}
json.dump(data, open(HERE / "data_v5.json", "w"), indent=1)
print(json.dumps(data))
