"""Design round 4, board 25 (3 Dec 2026): stronger washes, and washes from the five source colours. Ink dots on top.
Two-pole washes use the pooled research share (pool_weight). Five-source washes compare each source with itself:
a cell's value for a source is that source's smoothed works there divided by the source's total (rule 1), so arXiv
and Hacker News do not win by volume and podcasts are not lost.

  .venv/bin/python -I design/round-4/render_v7.py   # img/r10-*.png into the round-2 canvas, data_v7.json here
"""
import json, pathlib

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("render6", HERE / "render_v6.py")
R6 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(R6)   # renders r9-* again, cheap; gives base()
R4, R2 = R6.R4, R6.R2

hexrgb = R6.hexrgb
P = hexrgb(R6.PANEL)
MOCHA = {"research": "#89B4FA", "talks": "#FAB387", "news": "#A6E3A1", "yc": "#CBA6F7", "podcasts": "#94E2D5"}
LATTE = R6.DEEP
ORDER = ["research", "talks", "news", "yc", "podcasts"]
inside = ndimage.gaussian_filter(R4.INSIDE.astype(float), 1.4) > 0.5
rng_ = [[-R4.PAD, 1 + R4.PAD], [-R4.PAD, 1 + R4.PAD]]


def finish(name, img):
    img = np.where(inside[..., None], img, P)
    fig, ax = R6.base(wash=np.clip(img, 0, 1))
    ax.scatter(R4.X, R4.Y, s=0.35, c=R6.INK, alpha=0.42, linewidths=0, zorder=3)
    R2.save(fig, name)


# ---- two poles, stronger: the same pooled share, more colour sooner
d = np.clip((R6.share - 0.5) * 2, -1, 1)
t = (np.abs(d) ** 0.6 * 0.92)[..., None]
A, B = hexrgb("#89B4FA"), hexrgb("#FAB387")
finish("r10-two-strong", np.where(d[..., None] > 0, P * (1 - t) + A * t, P * (1 - t) + B * t))
# ---- two poles, deep hues at half strength (Latte blue and peach)
t2 = (np.abs(d) ** 0.7 * 0.5)[..., None]
A2, B2 = hexrgb(LATTE["research"]), hexrgb(LATTE["talks"])
finish("r10-two-deep", np.where(d[..., None] > 0, P * (1 - t2) + A2 * t2, P * (1 - t2) + B2 * t2))

# ---- five sources: each source against its own total
lens = R6.lens
S, RAW = [], []
for l in ORDER:
    sel = lens == l
    Hh, _, _ = np.histogram2d(R4.Y[sel], R4.X[sel], bins=[R4.GY, R4.GX], range=rng_)
    g = ndimage.gaussian_filter(Hh, 4.0)
    RAW.append(g); S.append(g / sel.sum())
S, RAW = np.stack(S), np.stack(RAW)
# support: a source may colour a place only with enough of its own works there. One work adds at most
# 1 / (2 pi 4^2) = 0.0099 to a cell; 0.04 is about four works close together.
SUPPORT = 0.04                                   # 5 x GY x GX, each sums to ~1
lift = S / np.maximum(S.sum(0, keepdims=True), 1e-12)   # share of the cell among the five normalised sources
lead = lift.argmax(0)
top = lift.max(0)
dens = ndimage.gaussian_filter(R4.TOT, 2.0)
dn = np.clip(dens / np.quantile(dens[inside], 0.6), 0, 1) ** 0.5     # thin places stay paler
support = np.clip(np.take_along_axis(RAW, lead[None], 0)[0] / SUPPORT, 0, 1)
strength = np.clip((top - 0.2) / 0.45, 0, 1) * dn * support                   # 0.2 = even among five
C = np.stack([hexrgb(MOCHA[l]) for l in ORDER])
col = C[lead]
finish("r10-five-lead", P * (1 - strength[..., None] * 0.95) + col * (strength[..., None] * 0.95))
# crisp: only where one source clearly leads (its share of the cell at least 0.4, twice even), flat fill
crisp = (top >= 0.4) & (dn > 0.15) & (support >= 1)
crisp = ndimage.binary_opening(crisp, iterations=2)
img = np.where(crisp[..., None], P * 0.25 + col * 0.75, P)
finish("r10-five-crisp", img)
# blend: the five colours mixed by share, sharpened so it does not turn to mud
w = (lift * np.clip(RAW / SUPPORT, 0, 1)) ** 3; w = w / np.maximum(w.sum(0, keepdims=True), 1e-12)
sup_any = np.clip(RAW.max(0) / SUPPORT, 0, 1)
mix = np.tensordot(w.transpose(1, 2, 0), C, axes=([2], [0]))
k = (dn * sup_any)[..., None] * 0.85
finish("r10-five-blend", P * (1 - k) + mix * k)

cells = inside & (dens > 0)
lead_share = {l: round(float(((lead == i) & crisp).sum() / max(cells.sum(), 1)), 3) for i, l in enumerate(ORDER)}
data = {"made": "design/round-4/render_v7.py on corpus/ of 3 Dec 2026 (full-text map)",
        "crisp_area_share_by_source": {R4.LENS_LABEL[k]: v for k, v in lead_share.items()},
        "support_works_about": 4, "crisp_area_share_any": round(float((crisp & cells).sum() / cells.sum()), 3)}
json.dump(data, open(HERE / "data_v7.json", "w"), indent=1)
print(json.dumps(data))
