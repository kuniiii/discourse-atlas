"""Design round 4, board 20 (3 Dec 2026): map conventions, within reason. The same terrain as r5-direction, with
index contours (every fifth line heavier, warm grey-brown) and a search state where only the small marks carry
strong colour (Latte mauve) and the regions that hold hits get a pastel fill on their label (set in the board).

  .venv/bin/python -I design/round-4/render_v4.py   # img/r7-*.png into the round-2 canvas, data_v4.json here
"""
import collections, json, pathlib

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("render4", HERE / "render.py")
R4 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(R4)
R2 = R4.R2

PANEL = "#EEEAE0"
CONT = "#D2C6AC"      # ordinary contour
INDEX = "#A8946E"     # every fifth contour
EDGE = "#3A362E"
INK = "#2B2925"
HIT = "#EA76CB"       # Catppuccin Latte pink: deep, for small marks only (mauve is YC's)
W, H = 1360, 760


def carto(name, hit_ids=None, xlim=(-R4.PAD, 1 + R4.PAD), ylim=(1 + R4.PAD, -R4.PAD), dot_s=0.35, hi=None):
    fig, ax = R4.new_map(W, H, bg=PANEL, xlim=xlim, ylim=ylim)
    tot = ndimage.gaussian_filter(R4.TOT, 2.0)
    lv = np.quantile(tot[tot > tot.max() * 0.01], np.linspace(0.08, 0.98, 15))
    idx = [4, 9, 14]
    ax.contour(R4.gxs, R4.gys, tot, levels=[v for i, v in enumerate(lv) if i not in idx], colors=[CONT],
               linewidths=0.45, zorder=1)
    ax.contour(R4.gxs, R4.gys, tot, levels=[lv[i] for i in idx], colors=[INDEX], linewidths=1.0, zorder=1)
    for k in range(R4.K):
        m = ndimage.gaussian_filter(((R4.DOM == k) & R4.INSIDE).astype(float), 1.4)
        if m.max() >= 0.5:
            strong = hi is None or k in hi
            ax.contour(R4.gxs, R4.gys, m, levels=[0.5], colors=[EDGE], linewidths=0.8 if strong else 0.45,
                       alpha=0.75 if strong else 0.35, zorder=2)
    ax.scatter(R4.X, R4.Y, s=dot_s, c=INK, alpha=0.25 if hit_ids else 0.42, linewidths=0, zorder=3)
    if hit_ids:
        sel = [R4.idx[i] for i in hit_ids if i in R4.idx]
        ax.scatter(R4.X[sel], R4.Y[sel], s=120, c=HIT, linewidths=2.2, edgecolors=PANEL, zorder=6)
    R2.save(fig, name)
    return len(lv), [round(float(lv[i]), 5) for i in idx]


q = R4.q_fuzzy("multiplayer")
n_lv, idx_lv = carto("r7-carto")
carto("r7-carto-hits", hit_ids=q["ids"])
# zoomed: the same frame as r5-zoom in render_v2.py (AI coding and agent products)
zk = [k for k in range(R4.K) if R4.rname[k].startswith(("AI coding", "Agent products"))]
sel = np.isin(R4.REG, zk)
x0, x1 = np.percentile(R4.X[sel], [2, 98]); y0, y1 = np.percentile(R4.Y[sel], [2, 98])
w = max((x1 - x0) * 1.3, (y1 - y0) * 1.3 * W / H); h = w * H / W
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
carto("r7-carto-zoom", xlim=(cx - w / 2, cx + w / 2), ylim=(cy + h / 2, cy - h / 2), dot_s=1.6, hi=zk)
regc = collections.Counter(R4.rname[R4.REG[R4.idx[i]]] for i in q["ids"]).most_common()
data = {"made": "design/round-4/render_v4.py on corpus/ of 3 Dec 2026 (full-text map)",
        "contours": {"levels": n_lv, "index_every": 5, "note": "levels are density quantiles 0.08 to 0.98"},
        "query": {"q": "multiplayer", "n": q["n"], "regions": [{"name": a, "n": b} for a, b in regc]}}
json.dump(data, open(HERE / "data_v4.json", "w"), indent=1)
print(json.dumps(data, indent=1))

# fourth tier for the zoomed state: a few work titles at their own dots, spaced apart and clear of the other labels
Z2 = json.load(open(HERE / "data_v2.json"))["zoom"]
taken = [(d["left"], d["top"]) for k in ("regions", "clusters", "phrases") for d in Z2[k]]
fx = lambda x: (x - (cx - w / 2)) / w * 100
fy = lambda y: ((cy + h / 2) - y) / h * 100
cand = []
for i in np.where(sel)[0]:
    r = R4.works[i]
    t = r.get("title", "")
    if not (12 <= len(t) <= 38):
        continue
    L, T = fx(R4.X[i]), fy(R4.Y[i])
    if 8 < L < 80 and 8 < T < 92:
        cand.append((L, T, t, R4.LENS_LABEL[r["lens"]]))
rng = np.random.default_rng(7)
rng.shuffle(cand)
picked, per_lens = [], collections.Counter()
for L, T, t, lens in cand:
    if per_lens[lens] >= 2:
        continue
    box = (L - 0.6, T - 2.2, L + len(t) * 0.62 + 1.2, T + 2.2)   # label sits right of its dot, ~12px italic
    near = [(a, b) for a, b in taken if box[0] - 6 < a < box[2] + 6 and box[1] - 3.5 < b < box[3] + 3.5]
    clash = [p for p in picked if not (box[2] < p["box"][0] or box[0] > p["box"][2] or box[3] < p["box"][1] or box[1] > p["box"][3])]
    if near or clash:
        continue
    picked.append({"t": t, "lens": lens, "left": round(L, 2), "top": round(T, 2), "box": box})
    per_lens[lens] += 1
    if len(picked) == 7:
        break
data["zoom_works"] = [{k: p[k] for k in ("t", "lens", "left", "top")} for p in picked]
json.dump(data, open(HERE / "data_v4.json", "w"), indent=1)
print(json.dumps(data["zoom_works"], indent=1))
