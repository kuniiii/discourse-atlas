"""Design round 4, second look (3 Dec 2026): no region colours. A khaki terrain with thin contour lines (after State
of Neuroscience), hairline region outlines, ink dots; every label is set in the board's HTML, placed here by code.

  .venv/bin/python -I design/round-4/render_v2.py   # img/r5-*.png into the round-2 canvas, data_v2.json here
"""
import collections, json, math, pathlib, sys

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("render4", HERE / "render.py")  # round 4's render.py (it imports round 2's as "render")
R4 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(R4)
R2 = R4.R2

PANEL = "#EEEAE0"
LINE = "#C9C0AA"
EDGE = "#3A362E"
INK = "#2B2925"
W, H = 1360, 760


def to_px(x, y, xlim=(-R4.PAD, 1 + R4.PAD), ylim=(-R4.PAD, 1 + R4.PAD)):
    return ((x - xlim[0]) / (xlim[1] - xlim[0]) * W, (y - ylim[0]) / (ylim[1] - ylim[0]) * H)


def terrain(name, xlim=(-R4.PAD, 1 + R4.PAD), ylim=(1 + R4.PAD, -R4.PAD), dot_s=0.35, dot_a=0.42, hi=None, hi_ids=None,
            hi_col="#C4583A"):
    fig, ax = R4.new_map(W, H, bg=PANEL, xlim=xlim, ylim=ylim)
    tot = ndimage.gaussian_filter(R4.TOT, 2.0)
    lv = np.quantile(tot[tot > tot.max() * 0.01], np.linspace(0.12, 0.98, 11))
    ax.contour(R4.gxs, R4.gys, tot, levels=lv, colors=[LINE], linewidths=0.45, zorder=1)
    for k in range(R4.K):
        m = ndimage.gaussian_filter(((R4.DOM == k) & R4.INSIDE).astype(float), 1.4)
        if m.max() < 0.5:
            continue
        strong = hi is None or k in hi
        ax.contour(R4.gxs, R4.gys, m, levels=[0.5], colors=[EDGE], linewidths=0.8 if strong else 0.45,
                   alpha=0.75 if strong else 0.35, zorder=2)
    ax.scatter(R4.X, R4.Y, s=dot_s, c=INK, alpha=dot_a, linewidths=0, zorder=3)
    if hi_ids:
        sel = [R4.idx[i] for i in hi_ids if i in R4.idx]
        ax.scatter(R4.X[sel], R4.Y[sel], s=10, c=hi_col, linewidths=0.7, edgecolors=PANEL, zorder=6)
    R2.save(fig, name)


def place(cands, boxes=None, alts=((0, 0), (0, 16), (0, -16), (28, 0), (-28, 0), (0, 30), (0, -30), (40, 18), (-40, -18))):
    """greedy placement in board px: cands have x, y (centre), w, h; returns the placed ones with their final centre"""
    boxes = list(boxes or [])
    out = []
    for c in cands:
        for dx, dy in alts:
            cx, cy = c["x"] + dx, c["y"] + dy
            x0, y0, x1, y1 = cx - c["w"] / 2 - 3, cy - c["h"] / 2 - 2, cx + c["w"] / 2 + 3, cy + c["h"] / 2 + 2
            if x0 < 4 or y0 < 4 or x1 > W - 4 or y1 > H - 4:
                continue
            if any(not (x1 < b[0] or x0 > b[2] or y1 < b[1] or y0 > b[3]) for b in boxes):
                continue
            boxes.append((x0, y0, x1, y1))
            out.append(dict(c, x=round(cx, 1), y=round(cy, 1), left=round(cx / W * 100, 2), top=round(cy / H * 100, 2)))
            break
    return out, boxes


def region_boxes(regions, lp, sub):
    c = []
    for k in sorted(regions, key=lambda k: -R4.NREG[k]):
        x, y = lp(k)
        name = R4.rname[k].upper()
        w = max(len(name) * 7.0, len(sub(k)) * 5.6) + 22
        c.append(dict(k=k, name=name, sub=sub(k), x=x, y=y, w=min(w, 300), h=40 if len(name) * 7.0 <= 278 else 54))
    return c


def phrase_cands(regions, per_region, min_in, xy, size_lo=10.5, size_hi=17):
    c = []
    ns = []
    for k in regions:
        for p in R4.region_phrases(k, n=per_region, min_in=min_in):
            sel = [i for i, r in enumerate(R4.works) if R4.REG[i] == k and p in R4.ip.get(r["id"], [])]
            ns.append(len(sel))
            x, y = xy(float(np.median(R4.X[sel])), float(np.median(R4.Y[sel])))
            c.append(dict(p=p, n=len(sel), x=x, y=y))
    mx = max(ns)
    for d in c:
        d["size"] = round(size_lo + (size_hi - size_lo) * math.sqrt(d["n"] / mx), 1)
        d["w"] = len(d["p"]) * d["size"] * 0.53
        d["h"] = d["size"] * 1.25
    return sorted(c, key=lambda d: -d["n"])


data = {"made": "design/round-4/render_v2.py on corpus/ of 3 Dec 2026 (full-text map)"}

# ---------- the direction, full view
terrain("r5-direction")
marks = R4.reading_marks()
mk = []
for key, n in (("middle", 1), ("knot", 2), ("edge", 3), ("bridge", 4), ("gap", 5)):
    lx, ly = marks[key]
    mk.append(dict(n=n, left=lx, top=ly, x=lx / 100 * W, y=ly / 100 * H))
mark_boxes = [(m["x"] - 16, m["y"] - 16, m["x"] + 16, m["y"] + 16) for m in mk]
RALTS = [(0, 0)] + [(dx, dy) for r in (24, 48, 72) for dx, dy in ((0, r), (0, -r), (r, 0), (-r, 0), (r, r), (-r, -r), (r, -r), (-r, r))]
reg, boxes = place(region_boxes(range(R4.K), lambda k: to_px(*R4.label_point(k)),
                                lambda k: f"{R4.NREG[k]:,} works"), boxes=mark_boxes, alts=RALTS)
ph, boxes = place(phrase_cands(range(R4.K), 6, 12, to_px), boxes=boxes)
data["direction"] = {"regions": [{k: r[k] for k in ("name", "sub", "left", "top")} for r in reg],
                     "phrases": [{k: r[k] for k in ("p", "n", "size", "left", "top")} for r in ph],
                     "marks": [{k: m[k] for k in ("n", "left", "top")} for m in mk], "marks_meta": marks,
                     "regions_total": R4.K}

# ---------- zoomed: three tiers on AI coding and agent products
zk = [k for k in range(R4.K) if R4.rname[k].startswith(("AI coding", "Agent products"))]
sel = np.isin(R4.REG, zk)
x0, x1 = np.percentile(R4.X[sel], [2, 98]); y0, y1 = np.percentile(R4.Y[sel], [2, 98])
w = max((x1 - x0) * 1.3, (y1 - y0) * 1.3 * W / H); h = w * H / W
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
zx, zy = (cx - w / 2, cx + w / 2), (cy - h / 2, cy + h / 2)
terrain("r5-zoom", xlim=zx, ylim=(zy[1], zy[0]), dot_s=1.6, dot_a=0.5, hi=zk)
zpx = lambda x, y: to_px(x, y, zx, zy)
reg_z, boxes = place(region_boxes(zk, lambda k: zpx(*R4.label_point(k)), lambda k: f"{R4.NREG[k]:,} works"))
cl = []
for c in R4.M["clusters"]:
    if c["level"] == "cluster" and c["parent"] in zk:
        nm = R4.names["clusters"][str(c["id"])]["name"]
        x, y = zpx(c["x"], c["y"])
        cl.append(dict(name=nm, n=c["n"], x=x, y=y, w=len(nm) * 7.6 + 8, h=20))
cl_p, boxes = place(sorted(cl, key=lambda d: -d["n"]), boxes=boxes)
ph_z, boxes = place(phrase_cands(zk, 14, 8, zpx, 11, 18), boxes=boxes)
data["zoom"] = {"regions": [{k: r[k] for k in ("name", "sub", "left", "top")} for r in reg_z],
                "clusters": [{"name": c["name"], "n": c["n"], "left": c["left"], "top": c["top"]} for c in cl_p],
                "phrases": [{k: r[k] for k in ("p", "n", "size", "left", "top")} for r in ph_z],
                "works": int(sel.sum())}

# ---------- query: "multiplayer", with the terms around it (nearest phrases to the hits in the full-text space)
q = R4.q_fuzzy("multiplayer")
E = np.load(R4.C / "work" / "space-gemma-rich-full-coral0.3.npy")
ids = json.load(open(R4.C / "work" / "space-gemma-rich-full-coral0.3.ids.json"))
row = {i: n for n, i in enumerate(ids)}
E = E / np.linalg.norm(E, axis=1, keepdims=True)
ph_items = collections.defaultdict(list)
for r in R4.works:
    for p in set(R4.ip.get(r["id"], [])):
        ph_items[p].append(r["id"])
ref = [p for p, v in ph_items.items() if len(v) >= 15 and " " in p]
Rv = np.stack([E[[row[i] for i in ph_items[p]]].mean(0) for p in ref]); Rv /= np.linalg.norm(Rv, axis=1, keepdims=True)
qv = E[[row[i] for i in q["ids"]]].mean(0); qv /= np.linalg.norm(qv)
sims = Rv @ qv
around = [{"p": ref[j], "n": len(ph_items[ref[j]]), "cos": round(float(sims[j]), 3)} for j in np.argsort(-sims)[:12]]
regc = collections.Counter(R4.rname[R4.REG[R4.idx[i]]] for i in q["ids"]).most_common()
terrain("r5-q-fuzzy", hi_ids=q["ids"])
data["query"] = {"q": "multiplayer", "n": q["n"], "groups": q["groups"], "around": around,
                 "regions": [{"name": a, "n": b} for a, b in regc],
                 "note": "terms around: the phrases (in 15+ works, two words or more) nearest the mean of the 11 hits in the full-text space"}
# one hop: the user clicks the first term around; what lights up then
hop = around[0]["p"]
hop_ids = ph_items[hop]
data["hop"] = {"p": hop, "n": len(hop_ids),
               "by_lens": dict(collections.Counter(R4.LENS_LABEL[R4.works[R4.idx[i]]["lens"]] for i in hop_ids))}
terrain("r5-q-hop", hi_ids=hop_ids, hi_col="#5A6FD6")
json.dump(data, open(HERE / "data_v2.json", "w"), indent=1)
print(json.dumps({"regions_placed": len(reg), "phrases_placed": len(ph), "zoom": [len(reg_z), len(cl_p), len(ph_z)],
                  "around": around, "regions_q": regc, "hop": data["hop"]}, indent=1))
