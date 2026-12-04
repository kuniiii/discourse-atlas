"""Design round 4: the chosen direction (the plate's labels on drawn region outlines, a reading guide, a query bar)
and its first alternatives. Read-only on corpus/. Renders on the full-text map of 3 Dec 2026.

  .venv/bin/python -I design/round-4/render.py      # PNGs into design/round-2/canvas/project/img/r4-*.png, data.json here

Every count a board shows is computed here and written to data.json.
"""
import collections, json, math, pathlib, re, sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import patheffects as pe
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "design" / "round-2"))
import render as R2  # noqa: E402  place_texts, wrap2, mix, darken, save helpers

C = ROOT / "corpus"
OUT = ROOT / "design" / "round-2" / "canvas" / "project" / "img"
R2.OUT = OUT
PAD = 0.03
BG = "#F4F1EA"
INK = "#24221E"
LENS_COL = {"research": "#2E5B88", "talks": "#A84A14", "news": "#6B7F2A", "yc": "#7A3F8F", "podcasts": "#2F7F79"}
LENS_LABEL = {"research": "Papers", "talks": "Talks", "news": "Hacker News", "yc": "YC companies", "podcasts": "Podcasts"}
# 14 muted region hues, ordered so neighbours on the map differ (checked by eye on the render)
HUES = ["#C98B6B", "#7FA7C9", "#9DBB7E", "#C9A3C4", "#D8B56A", "#86B8B0", "#C7906F", "#9AA0CF",
        "#B9C27A", "#D19AA0", "#7FB2C9", "#C4AD8E", "#A2C49A", "#B79AC9"]

items = [json.loads(l) for l in open(C / "items.jsonl")]
M = json.load(open(C / "map.json"))
pos = {d["id"]: d for d in M["items"]}
names = json.load(open(C / "work" / "names-map.json"))
ip = json.load(open(C / "item_phrases.json"))
works = [r for r in items if not r.get("twin_of") and r["id"] in pos]
X = np.array([pos[r["id"]]["x"] for r in works]); Y = np.array([pos[r["id"]]["y"] for r in works])
REG = np.array([pos[r["id"]]["region"] for r in works])
K = int(REG.max()) + 1
rname = [names["regions"][str(k)]["name"] for k in range(K)]
idx = {r["id"]: i for i, r in enumerate(works)}
data = {"made": "design/round-4/render.py on corpus/ of 3 Dec 2026 (full-text map)", "works": len(works)}


def pct(x, y):
    return [round((x + PAD) / (1 + 2 * PAD) * 100, 2), round((y + PAD) / (1 + 2 * PAD) * 100, 2)]


def new_map(wpx, hpx, bg=BG, xlim=(-PAD, 1 + PAD), ylim=(1 + PAD, -PAD)):
    fig = plt.figure(figsize=(wpx / 100, hpx / 100), dpi=R2.DPI)
    fig.patch.set_facecolor(bg)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.axis("off"); ax.set_facecolor(bg)
    return fig, ax


# ---------- region grounds: the dominant region of each grid cell where there are works, smoothed, outlined
GX, GY = 420, 240
def fields(sigma=2.8):
    F = []
    for k in range(K):
        H, _, _ = np.histogram2d(Y[REG == k], X[REG == k], bins=[GY, GX], range=[[-PAD, 1 + PAD], [-PAD, 1 + PAD]])
        F.append(ndimage.gaussian_filter(H, sigma))
    return np.stack(F)
F = fields()
TOT = F.sum(0); DOM = F.argmax(0); INSIDE = TOT > TOT.max() * 0.018
gxs = np.linspace(-PAD, 1 + PAD, GX); gys = np.linspace(-PAD, 1 + PAD, GY)


def grounds(ax, fade=0.0, hi=None, outline=True, tint=0.55):
    for k in range(K):
        m = ndimage.gaussian_filter(((DOM == k) & INSIDE).astype(float), 1.4)
        if m.max() < 0.5:
            continue
        a = tint if hi is None or k in hi else 0.18
        col = R2.mix(HUES[k], BG, 1 - a * (1 - fade))
        ax.contourf(gxs, gys, m, levels=[0.5, 1.01], colors=[col], zorder=1)
        if outline:
            ax.contour(gxs, gys, m, levels=[0.5], colors=[R2.darken(HUES[k], 0.45)],
                       linewidths=0.9 if hi is None or k in hi else 0.4, zorder=2)


def dots(ax, alpha=0.32, s=0.16, mask=None, c=INK):
    sel = np.ones(len(X), bool) if mask is None else mask
    ax.scatter(X[sel], Y[sel], s=s, c=c, alpha=alpha, linewidths=0, zorder=3)


# ---------- the plate's label hierarchy: region names in bold serif caps sized by size, place names in italic
def region_phrases(k, n=3, min_in=12):
    inr = REG == k
    cin, cout = collections.Counter(), collections.Counter()
    for i, r in enumerate(works):
        for p in set(ip.get(r["id"], [])):
            (cin if inr[i] else cout)[p] += 1
    nin, nout = inr.sum(), (~inr).sum()
    sc = []
    for p, a in cin.items():
        if a < min_in or " " not in p or p in R2.STOP:
            continue
        b = cout[p]
        lo = math.log((a + .5) / (nin - a + .5)) - math.log((b + .5) / (nout - b + .5))
        se = math.sqrt(1 / (a + .5) + 1 / (nin - a + .5) + 1 / (b + .5) + 1 / (nout - b + .5))
        sc.append((lo / se, p))
    return [p for _, p in sorted(sc, reverse=True)[:n]]


RP = {k: region_phrases(k) for k in range(K)}
NREG = collections.Counter(REG.tolist())


def label_point(k):
    """the point deepest inside the region's largest ground (pole of inaccessibility), so the name sits on it"""
    m = ndimage.gaussian_filter(((DOM == k) & INSIDE).astype(float), 1.4) > 0.5
    lab, n = ndimage.label(m)
    if n == 0:
        return float(np.median(X[REG == k])), float(np.median(Y[REG == k]))
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    big = lab == (int(np.argmax(sizes)) + 1)
    d = ndimage.distance_transform_edt(big)
    iy, ix = np.unravel_index(np.argmax(d), d.shape)
    return gxs[ix], gys[iy]


def plate_labels(fig, ax, phrases=True, fs0=8.0, fs1=3.4):
    cands = []
    for k in sorted(range(K), key=lambda k: -NREG[k]):
        lx, ly = label_point(k)
        fs = fs0 + fs1 * math.sqrt(NREG[k] / max(NREG.values()))
        cands.append(dict(x=lx, y=ly, s=R2.wrap2(rname[k].upper(), 26), kw=dict(
            fontsize=fs, family="Noto Serif", color=R2.darken(HUES[k], 0.62), ha="center", va="center",
            fontweight="bold", zorder=6, linespacing=1.05, path_effects=[pe.withStroke(linewidth=2.6, foreground=BG)])))
    placed, boxes = R2.place_texts(fig, ax, cands, margin=5, alts=R2.ALTS)
    if phrases:
        pc = []
        for k in sorted(range(K), key=lambda k: -NREG[k]):
            for p in RP[k]:
                sel = [i for i, r in enumerate(works) if REG[i] == k and p in ip.get(r["id"], [])]
                pc.append(dict(x=float(np.median(X[sel])), y=float(np.median(Y[sel])), s=p, kw=dict(
                    fontsize=7.0, family="Noto Serif", style="italic", color=R2.mix(INK, BG, 0.1), ha="center",
                    va="center", zorder=6, path_effects=[pe.withStroke(linewidth=2.2, foreground=BG)])))
        place_texts_out = R2.place_texts(fig, ax, pc, margin=3, avoid=boxes, alts=R2.ALTS_S)
        return len(placed), len(place_texts_out[0])
    return len(placed), 0


# ---------- the reading guide's five marks, found by code (same rules as design/round-3/compute.py)
def reading_marks():
    H2, xe, ye = np.histogram2d(X, Y, bins=[60, 41])
    ci, cj = np.unravel_index(np.argmax(H2), H2.shape)
    knot = ((xe[ci] + xe[ci + 1]) / 2, (ye[cj] + ye[cj + 1]) / 2)
    cl = [c for c in M["clusters"] if c["level"] == "cluster" and c["n"] >= 40]
    edge = max(cl, key=lambda c: (c["x"] - X.mean()) ** 2 + (c["y"] - Y.mean()) ** 2)
    team = [idx[r["id"]] for r in works if "human-ai team" in ip.get(r["id"], [])]
    best = None
    for i in range(3, 57):
        for j in range(3, 38):
            if H2[i - 1:i + 2, j - 1:j + 2].sum() > 0:
                continue
            ring = H2[i - 3:i + 4, j - 3:j + 4].sum()
            if best is None or ring > best[0]:
                best = (ring, i, j)
    _, gi, gj = best
    knot_cl = collections.Counter(pos[works[i]["id"]]["cluster"] for i in range(len(X))
                                  if abs(X[i] - knot[0]) < (xe[1] - xe[0]) and abs(Y[i] - knot[1]) < (ye[1] - ye[0])).most_common(1)[0][0]
    return {
        "middle": pct(X.mean(), Y.mean()),
        "knot": pct(*knot), "knot_name": names["clusters"][str(knot_cl)]["name"],
        "edge": pct(edge["x"], edge["y"]), "edge_name": names["clusters"][str(edge["id"])]["name"], "edge_n": edge["n"],
        "bridge": pct(float(np.mean(X[team])), float(np.mean(Y[team]))), "bridge_n": len(team),
        "gap": pct((xe[gi] + xe[gi + 1]) / 2, (ye[gj] + ye[gj + 1]) / 2),
    }


# ---------- query examples, all counted from the corpus
def q_fuzzy(s="multiplayer"):
    hits = [r for r in works if s in (r["title"] + " " + (r.get("one_liner") or "")).lower()]
    allph = collections.Counter(p for v in ip.values() for p in v)
    ph = sorted([(p, n) for p, n in allph.items() if p.startswith("multi") and n >= 10], key=lambda t: -t[1])[:4]
    by = collections.defaultdict(list)
    for r in hits:
        by[r["lens"]].append({"id": r["id"], "title": r["title"] if r["lens"] != "yc" else f"{r['title']}: {r.get('one_liner') or ''}",
                              "source": r.get("source_label") or r.get("source"), "date": r["month"]})
    return {"q": s, "n": len(hits), "phrases": [{"p": p, "n": n} for p, n in ph],
            "groups": [{"lens": LENS_LABEL[l], "items": by[l]} for l in ["yc", "talks", "news", "research", "podcasts"] if by[l]],
            "ids": [r["id"] for r in hits]}


TEAM = ["human-ai team", "human-ai teaming", "ai teammate", "agent team", "agent collaboration", "human-agent collaboration"]


def q_words():
    hits = [r for r in works if r["month"] >= "2026-01" and set(TEAM) & set(ip.get(r["id"], []))]
    cnt = collections.Counter(r["lens"] for r in hits)
    regc = collections.Counter(pos[r["id"]]["region"] for r in hits).most_common(3)
    top = {}
    for l in ["research", "yc", "talks", "news"]:
        rs = [r for r in hits if r["lens"] == l]
        rs.sort(key=lambda r: -(r.get("hn_points") or r.get("cites") or r.get("views") or 0))
        top[LENS_LABEL[l]] = [r["title"] if l != "yc" else f"{r['title']}: {r.get('one_liner') or ''}" for r in rs[:3]]
    return {"q": "who builds or studies agents working alongside people in teams, this year?",
            "phrases": TEAM, "since": "2026-01", "n": len(hits),
            "by_lens": {LENS_LABEL[l]: cnt[l] for l in LENS_LABEL},
            "regions": [{"name": rname[k], "n": n} for k, n in regc], "top": top, "ids": [r["id"] for r in hits]}


def q_console():
    hits = [r for r in works if r["month"] >= "2026-01" and r["lens"] in ("yc", "news") and "coding agent" in ip.get(r["id"], [])]
    months = collections.Counter(r["month"] for r in hits)
    ms = [f"2026-{m:02d}" for m in range(1, 12)]
    yc = sorted([r for r in hits if r["lens"] == "yc"], key=lambda r: r["month"])
    news = sorted([r for r in hits if r["lens"] == "news"], key=lambda r: -(r.get("hn_points") or 0))
    return {"query": 'phrase:"coding agent" source:yc,hn after:2026-01', "n": len(hits),
            "by_lens": {"YC companies": len(yc), "Hacker News": len(news)},
            "months": [{"m": m, "yc": sum(1 for r in yc if r["month"] == m), "hn": sum(1 for r in news if r["month"] == m)} for m in ms],
            "rows": [{"src": "YC", "title": f"{r['title']}: {r.get('one_liner') or ''}", "meta": r.get("source_label") or ""} for r in yc[:4]]
                    + [{"src": "HN", "title": r["title"], "meta": f"{r.get('hn_points')} points"} for r in news[:4]],
            "ids": [r["id"] for r in hits]}


def highlight_map(name, ids, wpx=1360, hpx=760, by_lens=True):
    fig, ax = new_map(wpx, hpx)
    grounds(ax, fade=0.55)
    dots(ax, alpha=0.18, s=0.12)
    sel = [idx[i] for i in ids if i in idx]
    cols = [LENS_COL[works[i]["lens"]] if by_lens else "#A84A14" for i in sel]
    ax.scatter(X[sel], Y[sel], s=9, c=cols, linewidths=0.6, edgecolors=BG, zorder=7)
    R2.save(fig, name)


if __name__ == "__main__":
    # the direction: plate labels on drawn grounds
    fig, ax = new_map(1360, 760); grounds(ax); dots(ax)
    nreg, nph = plate_labels(fig, ax)
    R2.save(fig, "r4-direction")
    data["direction"] = {"regions_labelled": nreg, "phrases_labelled": nph, "regions": K}
    data["marks"] = reading_marks()
    # alternative A2: numbered regions with a key beside the map
    fig, ax = new_map(1000, 760); grounds(ax); dots(ax)
    for k in range(K):
        lx, ly = label_point(k)
        ax.text(lx, ly, str(k + 1), fontsize=11, family="Noto Serif", fontweight="bold", ha="center", va="center",
                color=R2.darken(HUES[k], 0.62), zorder=6, path_effects=[pe.withStroke(linewidth=3, foreground=BG)])
    R2.save(fig, "r4-numbered")
    data["key"] = [{"n": k + 1, "name": rname[k], "works": NREG[k], "hue": HUES[k]} for k in range(K)]
    # alternative A3: one corner zoomed in, three tiers (region, cluster, place names)
    zk = [k for k in range(K) if rname[k].startswith(("AI coding", "Agent products"))]
    sel = np.isin(REG, zk)
    x0, x1 = np.percentile(X[sel], [1, 99]); y0, y1 = np.percentile(Y[sel], [1, 99])
    mx, my = (x1 - x0) * 0.12, (y1 - y0) * 0.12
    w = max(x1 - x0 + 2 * mx, (y1 - y0 + 2 * my) * 1360 / 760); h = w * 760 / 1360
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    fig, ax = new_map(1360, 760, xlim=(cx - w / 2, cx + w / 2), ylim=(cy + h / 2, cy - h / 2))
    grounds(ax, hi=zk); dots(ax, alpha=0.5, s=1.6)
    cands = []
    for k in zk:
        lx, ly = label_point(k)
        cands.append(dict(x=lx, y=ly, s=rname[k].upper(), kw=dict(fontsize=15, family="Noto Serif", fontweight="bold",
                     color=R2.darken(HUES[k], 0.62), ha="center", va="center", zorder=7,
                     path_effects=[pe.withStroke(linewidth=3.4, foreground=BG)])))
    _, boxes = R2.place_texts(fig, ax, cands, margin=6, alts=R2.ALTS)
    cc = []
    for c in M["clusters"]:
        if c["level"] == "cluster" and c["parent"] in zk:
            cc.append(dict(x=c["x"], y=c["y"], s=R2.wrap2(names["clusters"][str(c["id"])]["name"], 30), kw=dict(
                fontsize=9.2, family="Noto Sans", fontweight="medium", color=INK, ha="center", va="center", zorder=7,
                linespacing=1.1, path_effects=[pe.withStroke(linewidth=2.6, foreground=BG)])))
    _, boxes2 = R2.place_texts(fig, ax, cc, margin=4, avoid=boxes, alts=R2.ALTS)
    pc = []
    for k in zk:
        for p in region_phrases(k, n=8, min_in=8):
            s2 = [i for i, r in enumerate(works) if REG[i] == k and p in ip.get(r["id"], [])]
            pc.append(dict(x=float(np.median(X[s2])), y=float(np.median(Y[s2])), s=p, kw=dict(
                fontsize=7.6, family="Noto Serif", style="italic", color=R2.mix(INK, BG, 0.15), ha="center",
                va="center", zorder=7, path_effects=[pe.withStroke(linewidth=2.2, foreground=BG)])))
    R2.place_texts(fig, ax, pc, margin=3, avoid=boxes2, alts=R2.ALTS_S)
    R2.save(fig, "r4-zoom")
    data["zoom"] = {"regions": [rname[k] for k in zk], "works": int(sel.sum()),
                    "clusters": sum(1 for c in M["clusters"] if c["level"] == "cluster" and c["parent"] in zk)}
    # query examples
    data["q_fuzzy"] = q_fuzzy(); highlight_map("r4-q-fuzzy", data["q_fuzzy"]["ids"])
    data["q_words"] = q_words(); highlight_map("r4-q-words", data["q_words"]["ids"])
    data["q_console"] = q_console(); highlight_map("r4-q-console", data["q_console"]["ids"])
    json.dump(data, open(HERE / "data.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in data.items() if k not in ("q_fuzzy", "q_words", "q_console", "key")}, indent=1))
    for k in ("q_fuzzy", "q_words", "q_console"):
        print(k, json.dumps({a: b for a, b in data[k].items() if a != "ids"})[:1500])
    print([(d["n"], d["name"], d["works"]) for d in data["key"]])
