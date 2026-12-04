"""Design round 3: time and reading views borrowed from digital methods. Read-only on corpus/.

Computes, on the full-text map of 3 Dec 2026 (corpus/map.json, space-gemma-rich-full-coral0.3):
  A  meaning shift: for a few phrases, per half-year, the phrases nearest the mean vector of that half's items
  B  rank flow: pooled share of each phrase per quarter, its rank, and the phrases that moved most
  C  spheres: per phrase, share of each source's items per half-year
  D  currents over time: pooled share of each current per half-year, as stream paths
  E  reading guide: the map as a PNG, plus a centre, an edge, a bridge and a gap found by code

  .venv/bin/python -I design/round-3/compute.py      # writes design/round-3/data.json and canvas/project/img/map.png

Pooled share: each item weighted by its pool_weight (arXiv and Hacker News capped at 1,500 each, a preprint of a venue
paper 0), as in the atlas. Source shares count every item in its own source.
"""
import collections, json, math, pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
C = ROOT / "corpus"
OUT = pathlib.Path(__file__).resolve().parent
LENSES = ["research", "talks", "news", "yc", "podcasts"]
LENS_LABEL = {"research": "Papers", "talks": "Talks", "news": "Hacker News", "yc": "YC companies", "podcasts": "Podcasts"}
HALVES = ["2025-H1", "2025-H2", "2026-H1", "2026-H2"]
HALF_LABEL = ["Jan to Jun 2025", "Jul to Dec 2025", "Jan to Jun 2026", "Jul to Nov 2026"]
QUARTERS = [f"{y} Q{q}" for y in (2025, 2026) for q in (1, 2, 3, 4)]

items = [json.loads(l) for l in open(C / "items.jsonl")]
by_id = {r["id"]: r for r in items}
ip = json.load(open(C / "item_phrases.json"))
M = json.load(open(C / "map.json"))
pos = {d["id"]: d for d in M["items"]}
names_map = json.load(open(C / "work" / "names-map.json"))
names_cur = json.load(open(C / "work" / "names-currents.json"))["currents"]
cur = json.load(open(C / "currents.json"))


def half(m):
    return f"{m[:4]}-H{1 if int(m[5:7]) <= 6 else 2}"


def quarter(m):
    return f"{m[:4]} Q{(int(m[5:7]) - 1) // 3 + 1}"


out = {"made": "design/round-3/compute.py on corpus/ of 3 Dec 2026 (full-text map)", "halves": HALF_LABEL,
       "quarters": QUARTERS}

# ---------- B: rank flow (pooled share per quarter) ----------
wq = collections.Counter()
pq = collections.defaultdict(collections.Counter)
ntot = collections.Counter()
for r in items:
    w = r.get("pool_weight") or 0
    q = quarter(r["month"])
    wq[q] += w
    for p in set(ip.get(r["id"], [])):
        pq[p][q] += w
        ntot[p] += 1
cands = [p for p in pq if ntot[p] >= 40]
share = {p: [pq[p][q] / wq[q] for q in QUARTERS] for p in cands}
ranks = {}
for i, q in enumerate(QUARTERS):
    order = sorted(cands, key=lambda p: -share[p][i])
    for k, p in enumerate(order):
        ranks.setdefault(p, [0] * len(QUARTERS))[i] = k + 1
TOP = 30
# movement: mean log rank over 2026 against 2025 (a single-quarter spike, such as a proceedings date, moves it little);
# a phrase counts only when it is in the top 30 in at least two quarters
early = {p: sum(math.log(r) for r in ranks[p][:4]) / 4 for p in cands}
late = {p: sum(math.log(r) for r in ranks[p][4:]) / 4 for p in cands}
inband = [p for p in cands if sum(r <= TOP for r in ranks[p]) >= 2]
risers = sorted(inband, key=lambda p: late[p] - early[p])[:7]
fallers = sorted(inband, key=lambda p: early[p] - late[p])[:6]
steady = [p for p in sorted(inband, key=lambda p: max(ranks[p])) if p not in risers + fallers][:3]
out["rankflow"] = {
    "top": TOP, "note": "rank among the 1,%03d phrases in 40+ items by pooled share per quarter; 2026 Q4 is Oct and Nov" % 0,
    "n_phrases": len(cands),
    "lines": [{"phrase": p, "kind": kind, "ranks": ranks[p], "share": [round(s * 100, 2) for s in share[p]],
               "items": ntot[p]}
              for kind, ps in (("rise", risers), ("fall", fallers), ("steady", steady)) for p in ps],
}
out["rankflow"]["note"] = (f"rank among the {len(cands):,} phrases found in 40 or more items, by pooled share per "
                           "quarter; 2026 Q4 holds October and November only")

# ---------- A: meaning shift ----------
E = np.load(C / "work" / "space-gemma-rich-full-coral0.3.npy")
ids = json.load(open(C / "work" / "space-gemma-rich-full-coral0.3.ids.json"))
row = {i: k for k, i in enumerate(ids)}
E = E / np.linalg.norm(E, axis=1, keepdims=True)
work_items = [r for r in items if not r.get("twin_of") and r["id"] in row]
ph_items = collections.defaultdict(list)
for r in work_items:
    for p in set(ip.get(r["id"], [])):
        ph_items[p].append(r)
ref = [p for p, rs in ph_items.items() if len(rs) >= 20]
R = np.stack([E[[row[r["id"]] for r in ph_items[p]]].mean(0) for p in ref])
R /= np.linalg.norm(R, axis=1, keepdims=True)
SEEDS = [("ai agent", ["agent"]), ("harness", ["harness"]), ("vibe coding", ["vibe"]),
         ("human-ai collaboration", ["collaborat"])]
shift = []
for seed, drop in SEEDS:
    periods, vecs = [], []
    for h, lab in zip(HALVES, HALF_LABEL):
        rs = [r for r in ph_items[seed] if half(r["month"]) == h]
        if not rs:
            periods.append({"half": lab, "n": 0, "near": []}); vecs.append(None); continue
        v = E[[row[r["id"]] for r in rs]].mean(0); v /= np.linalg.norm(v); vecs.append(v)
        sims = R @ v
        near = []
        for k in np.argsort(-sims):
            p = ref[k]
            if p == seed or any(d in p for d in drop):
                continue
            near.append({"phrase": p, "cos": round(float(sims[k]), 3)})
            if len(near) == 7:
                break
        lens_n = collections.Counter(r["lens"] for r in rs)
        periods.append({"half": lab, "n": len(rs), "thin": len(rs) < 15, "near": near,
                        "lens": {LENS_LABEL[l]: lens_n[l] for l in LENSES if lens_n[l]}})
    ok = [v for v in vecs if v is not None]
    drift = round(float(ok[0] @ ok[-1]), 3) if len(ok) >= 2 else None
    shift.append({"phrase": seed, "excluded": drop, "items": len(ph_items[seed]), "first_last_cos": drift,
                  "periods": periods})
out["shift"] = {"note": ("nearest of the %d phrases in 20+ works to the mean of the half-year's works carrying the "
                         "phrase (full-text space); phrases sharing the seed's own word are left out") % len(ref),
                "seeds": shift}

# ---------- C: spheres ----------
den = collections.Counter((r["lens"], half(r["month"])) for r in items)
num = collections.Counter()
SPH = ["ai agent", "coding agent", "mcp", "harness", "vibe coding", "human-ai collaboration"]
for r in items:
    ps = set(ip.get(r["id"], []))
    for p in SPH:
        if p in ps:
            num[(p, r["lens"], half(r["month"]))] += 1
out["spheres"] = {"note": "share of each source's items in the half-year that carry the phrase (every item counts in its own source)",
                  "lenses": [LENS_LABEL[l] for l in LENSES],
                  "denominators": {LENS_LABEL[l]: [den[(l, h)] for h in HALVES] for l in LENSES},
                  "rows": [{"phrase": p, "cells": {LENS_LABEL[l]: [{"n": num[(p, l, h)], "of": den[(l, h)],
                                                                    "pct": round(100 * num[(p, l, h)] / den[(l, h)], 1) if den[(l, h)] else None}
                                                                   for h in HALVES] for l in LENSES}}
                           for p in SPH]}

# ---------- D: currents over time ----------
comm = cur["communities"]
def pooled(c):
    s = c["share"] if isinstance(c["share"], dict) else json.loads(c["share"])
    return [sum(s.get(f"{l}|{h}", 0) for l in LENSES) / len(LENSES) for h in HALVES]
top = sorted(comm, key=lambda c: -c["n_items"])[:10]
series = [{"id": c["id"], "name": names_cur[str(c["id"])]["name"], "items": c["n_items"],
           "pooled": [round(v * 100, 2) for v in pooled(c)]} for c in top]
# stream layout: silhouette (centred) stack, x at the four half-years, smooth curves
Wc, Hc, PADX = 1180, 430, 20
xs = [PADX + i * (Wc - 2 * PADX) / 3 for i in range(4)]
tot = [sum(s["pooled"][i] for s in series) for i in range(4)]
scale = (Hc - 40) / max(tot)
base = [Hc / 2 - t * scale / 2 for t in tot]
def curve(pts):
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        mx = (x0 + x1) / 2
        d += f" C{mx:.1f},{y0:.1f} {mx:.1f},{y1:.1f} {x1:.1f},{y1:.1f}"
    return d
acc = base[:]
for s in series:
    top_pts = [(xs[i], acc[i]) for i in range(4)]
    bot = [acc[i] + s["pooled"][i] * scale for i in range(4)]
    bot_pts = [(xs[i], bot[i]) for i in range(4)][::-1]
    d = curve(top_pts) + " L" + curve(bot_pts)[1:] + " Z"
    s["path"] = d
    j = max(range(4), key=lambda i: s["pooled"][i])
    s["label"] = {"x": round(xs[j] + (-60 if j == 3 else 8), 1), "y": round((acc[j] + bot[j]) / 2 + 4, 1),
                  "thick": round(s["pooled"][j] * scale, 1)}
    acc = bot
out["currents"] = {"note": "pooled share per half-year: the mean over the five sources of the share of each source's items in the current",
                   "w": Wc, "h": Hc, "xs": xs, "series": series, "n_currents": len(comm)}

# ---------- E: reading guide ----------
dots = [(pos[r["id"]]["x"], pos[r["id"]]["y"], pos[r["id"]]["region"]) for r in work_items if r["id"] in pos]
X = np.array([d[0] for d in dots]); Y = np.array([d[1] for d in dots]); G = np.array([d[2] for d in dots])
IW, IH, PAD = 1200, 820, 30
def px(x, y):
    return (PAD + (x - X.min()) / (X.max() - X.min()) * (IW - 2 * PAD), PAD + (y - Y.min()) / (Y.max() - Y.min()) * (IH - 2 * PAD))
# density grid
gx, gy = 60, 41
H2, xe, ye = np.histogram2d(X, Y, bins=[gx, gy])
ci, cj = np.unravel_index(np.argmax(H2), H2.shape)
centre = px((xe[ci] + xe[ci + 1]) / 2, (ye[cj] + ye[cj + 1]) / 2)
centre_n = int(H2[ci, cj])
# edge: the map cluster farthest from the overall centroid, among clusters of 40+ works
clusters = [c for c in M["clusters"] if c["level"] == "cluster" and c["n"] >= 40]
mx, my = X.mean(), Y.mean()
edge_c = max(clusters, key=lambda c: (c["x"] - mx) ** 2 + (c["y"] - my) ** 2)
edge_name = names_map.get("clusters", {}).get(str(edge_c["id"]), {}).get("name", f"cluster {edge_c['id']}")
# bridge: a phrase (40+ works) split between two regions, each 30%+; favours big, even splits between far regions
reg_c = {c["id"]: (c["x"], c["y"]) for c in M["clusters"] if c["level"] == "region"}
# the board shows one bridge, picked from the qualifying list for the use case (collaborating with AI); the list is
# printed so the pick can be checked against the alternatives
BRIDGE = "human-ai team"
best, bridges = None, []
for p, rs in ph_items.items():
    rs = [r for r in rs if r["id"] in pos]
    if len(rs) < 40:
        continue
    cnt = collections.Counter(pos[r["id"]]["region"] for r in rs)
    (a, na), (b, nb) = (cnt.most_common(2) + [(None, 0)])[:2]
    if b is None or na / len(rs) < 0.3 or nb / len(rs) < 0.3:
        continue
    (ax_, ay_), (bx_, by_) = reg_c[a], reg_c[b]
    score = len(rs) * min(na, nb) / max(na, nb) * math.hypot(ax_ - bx_, ay_ - by_)
    bridges.append((score, p, a, b, na, nb, len(rs), rs))
bridges.sort(key=lambda t: -t[0])
best = next(t for t in bridges if t[1] == BRIDGE)
_, bp, ra, rb, na, nb, nbt, brs = best
bridge = {"phrase": bp, "regions": [names_map["regions"][str(ra)]["name"], names_map["regions"][str(rb)]["name"]],
          "n": [na, nb], "items": nbt,
          "dots": [[round(v, 1) for v in px(pos[r["id"]]["x"], pos[r["id"]]["y"])] for r in brs]}
bx = np.mean([d[0] for d in bridge["dots"]]); by = np.mean([d[1] for d in bridge["dots"]])
bridge["at"] = [round(bx, 1), round(by, 1)]
# gap: the empty grid cell with the most dots around it within 3 cells, inside the map's middle
best_gap = None
for i in range(3, gx - 3):
    for j in range(3, gy - 3):
        if H2[i, j] > 0:
            continue
        if H2[i - 1:i + 2, j - 1:j + 2].sum() > 0:
            continue
        ring = H2[i - 3:i + 4, j - 3:j + 4].sum()
        if best_gap is None or ring > best_gap[0]:
            best_gap = (ring, i, j)
_, gi, gj = best_gap
gap = px((xe[gi] + xe[gi + 1]) / 2, (ye[gj] + ye[gj + 1]) / 2)
labels = []
for rid, (x, y) in reg_c.items():
    labels.append({"name": names_map["regions"][str(rid)]["name"], "x": round(px(x, y)[0], 1), "y": round(px(x, y)[1], 1)})
out["reading"] = {"w": IW, "h": IH, "dots": len(dots),
                  "centre": {"at": [round(v, 1) for v in centre], "n": centre_n},
                  "edge": {"at": [round(v, 1) for v in px(edge_c["x"], edge_c["y"])], "name": edge_name, "n": edge_c["n"]},
                  "bridge": {k: v for k, v in bridge.items() if k != "dots"},
                  "bridge_candidates": [{"phrase": t[1], "items": t[6]} for t in bridges[:10]],
                  "gap": {"at": [round(v, 1) for v in gap]}, "regions": labels}

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig = plt.figure(figsize=(IW / 100, IH / 100), dpi=200)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, IW); ax.set_ylim(IH, 0); ax.axis("off")
fig.patch.set_facecolor("#F7F6F2")
P = np.array([px(x, y) for x, y in zip(X, Y)])
ax.scatter(P[:, 0], P[:, 1], s=1.6, c="#6F6C66", alpha=0.55, linewidths=0)
B = np.array(bridge["dots"])
ax.scatter(B[:, 0], B[:, 1], s=7, c="#B5531A", alpha=0.95, linewidths=0)
img = OUT / "canvas" / "project" / "img"
img.mkdir(parents=True, exist_ok=True)
fig.savefig(img / "map.png", dpi=200, facecolor=fig.get_facecolor())
json.dump(out, open(OUT / "data.json", "w"), indent=1)
print(json.dumps({"rank_n": len(cands), "risers": risers, "fallers": fallers, "steady": steady,
                  "bridge": [bp, bridge["regions"], na, nb], "edge": edge_name, "centre_n": centre_n}, indent=1))
for s in shift:
    print(s["phrase"], s["items"], s["first_last_cos"], [(p["half"], p["n"], [n["phrase"] for n in p["near"][:5]]) for p in s["periods"]])
for s in series:
    print(s["name"], s["pooled"])
