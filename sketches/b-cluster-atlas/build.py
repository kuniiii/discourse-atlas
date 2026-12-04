#!/usr/bin/env python3
"""Sketch B, Cluster Atlas: data for the page. Run with the project venv (numpy, scipy, contourpy).

  .venv/bin/python sketches/b-cluster-atlas/build.py

Reads   corpus/items.jsonl, corpus/map.json, corpus/phrases.json, corpus/counts.json, corpus/work/names-map.json
Writes  sketches/b-cluster-atlas/data.json

What it computes
- Every item: its map position, cluster, source, and a bit mask of the sources and venues it belongs to
  (the "light up" choices), plus the few fields an item row needs (title, link, date, signal), its weight in
  pooled views (pool_weight: arXiv and Hacker News count 1,500 / stream size, a preprint of a venue paper 0, every
  other item 1) and whether it is in the capped set the map was fitted on (in_fit). A preprint of a venue paper sits
  on its venue paper (one dot); it ships without a title and is listed in `twins` next to its venue paper.
  Links are stored as a prefix index and a suffix.
- Cluster territories: each cluster's items, weighted by pool_weight, are binned on a grid over the 2D map and
  smoothed with a Gaussian;
  a grid cell belongs to the cluster with the highest smoothed density there, if the total density is above a
  floor (else it is open sea). Each cluster's cells are smoothed once more and traced at 0.5 (contourpy), so the
  outlines of two neighbours meet. Regions are the union of their clusters, traced the same way.
- Per cluster: a code ("4b" = region 4, its second largest cluster), its top phrases by code (log-odds from
  map.json), how many of its items sit inside its own outline, a label anchor (the deepest cell of its largest
  piece), central items per source, item counts per stream (venue papers and arXiv apart), the pooled weight per
  lens, and the model's name and line from work/names-map.json.

Guards: every count is checked against corpus/counts.json (total, lenses, the venue and source rows), the pooled
weights against the cap (1,500 per capped stream), the fitted set against map.json's "fit" flags.
"""
import base64, collections, json, math, pathlib, re

import numpy as np
from scipy import ndimage
import contourpy

ROOT = pathlib.Path(__file__).resolve().parents[2]
C = ROOT / "corpus"
OUT = pathlib.Path(__file__).resolve().parent / "data.json"

LENSES = ["talks", "research", "news", "yc", "podcasts"]  # index order used by the page

# grid for territories: covers the unit square plus a margin, cell ~0.005 of the map
PAD, G = 0.03, 212
SIGMA = 2.0          # cells, smoothing of each cluster's item histogram
FLOOR = 0.012        # total smoothed density below this is open sea (one lone item peaks near 0.04)
SMOOTH_MASK = 1.1    # cells, smoothing of each owner mask before tracing at 0.5
MIN_RING = 6.0       # cells^2: smaller rings (specks, pin holes) are dropped
SIMPLIFY = 0.35      # cells, Douglas-Peucker tolerance


def load():
    items = {}
    for line in open(C / "items.jsonl"):
        it = json.loads(line)
        items[it["id"]] = it
    m = json.load(open(C / "map.json"))
    ph = json.load(open(C / "phrases.json"))
    names = json.load(open(C / "work" / "names-map.json"))
    counts = json.load(open(C / "counts.json"))
    return items, m, ph, names, counts


# ---------------- light-up groups: (key, label, optgroup, rule) ----------------
def is_aie(it):
    return it["lens"] == "talks" and it["source_group"] not in ("Figma Config", "Hatch")


is_venue = lambda it: it["lens"] == "research" and it["source_group"] != "arXiv"
is_arxiv = lambda it: it["lens"] == "research" and it["source_group"] == "arXiv"
is_uist = lambda it: it["lens"] == "research" and it["source_group"] == "UIST"

# pool: True when the group spans streams of different sizes, so the page weighs its items by pool_weight
GROUPS = [
    ("talks", "Talks", "Sources", lambda it: it["lens"] == "talks", False),
    ("research", "Research papers, venues and arXiv", "Sources", lambda it: it["lens"] == "research", True),
    ("news", "Hacker News stories, 150+ points", "Sources", lambda it: it["lens"] == "news", False),
    ("yc", "YC companies", "Sources", lambda it: it["lens"] == "yc", False),
    ("podcasts", "Podcast episodes", "Sources", lambda it: it["lens"] == "podcasts", False),
    ("uist", "UIST main track, all papers", "Research venues", is_uist, False),
    ("uist_ai", "UIST main track, about AI", "Research venues", lambda it: is_uist(it) and it["ai"], False),
    ("uist_noai", "UIST main track, not about AI", "Research venues", lambda it: is_uist(it) and not it["ai"], False),
    ("chi", "CHI", "Research venues", lambda it: it["lens"] == "research" and it["source_group"] == "CHI", False),
    ("iui", "IUI", "Research venues", lambda it: it["lens"] == "research" and it["source_group"] == "IUI", False),
    ("dis", "DIS", "Research venues", lambda it: it["lens"] == "research" and it["source_group"] == "DIS", False),
    ("cscw", "PACM HCI (CSCW and others)", "Research venues", lambda it: it["lens"] == "research" and it["source_group"] == "PACM HCI", False),
    ("cc", "C&C", "Research venues", lambda it: it["lens"] == "research" and it["source_group"] == "C&C", False),
    ("venue", "All venue papers, no arXiv", "Research venues", is_venue, False),
    ("arxiv", "arXiv cs.HC preprints, Jan 2025 to Nov 2026", "Research venues", is_arxiv, False),
    ("aie", "AI Engineer talks", "Talks and shows", is_aie, False),
    ("config", "Figma Config talks", "Talks and shows", lambda it: it["lens"] == "talks" and it["source_group"] == "Figma Config", False),
    ("hatch", "Hatch talks", "Talks and shows", lambda it: it["lens"] == "talks" and it["source_group"] == "Hatch", False),
    ("builders", "Builder sources (talks, YC, Hacker News, podcasts)", "Combined",
     lambda it: it["lens"] in ("talks", "yc", "news", "podcasts"), True),
]
assert len(GROUPS) <= 30


def dp(points, tol):
    """Douglas-Peucker on an (n, 2) array, iterative."""
    n = len(points)
    if n < 4:
        return points
    keep = np.zeros(n, bool)
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        p, q = points[a], points[b]
        seg = q - p
        L = math.hypot(*seg)
        mid = points[a + 1:b]
        if L == 0:
            d = np.hypot(*(mid - p).T)
        else:
            d = np.abs(seg[0] * (mid[:, 1] - p[1]) - seg[1] * (mid[:, 0] - p[0])) / L
        k = int(np.argmax(d))
        if d[k] > tol:
            keep[a + 1 + k] = True
            stack += [(a, a + 1 + k), (a + 1 + k, b)]
    return points[keep]


def ring_area(r):
    x, y = r[:, 0], r[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def to_map(v):
    """grid coordinate (cell centres at i) -> map unit coordinate"""
    return -PAD + (v + 0.5) * (1 + 2 * PAD) / G


def trace(mask):
    """smoothed 0.5 contour of a boolean grid mask -> list of rings in map units (ints x10000, flat)"""
    z = ndimage.gaussian_filter(mask.astype(float), SMOOTH_MASK)
    z = np.pad(z, 1)  # closes every contour
    gen = contourpy.contour_generator(z=z.T)  # z.T: first axis is x
    rings = []
    for line in gen.lines(0.5):
        if len(line) < 4 or ring_area(line) < MIN_RING:
            continue
        line = dp(line, SIMPLIFY)
        if len(line) < 4:
            continue
        pts = to_map(line - 1)  # undo the pad
        rings.append([int(round(v * 10000)) for v in pts.ravel()])
    return rings


def deepest(mask):
    """the cell of the largest connected piece furthest from its edge, in map units"""
    lab, n = ndimage.label(mask)
    if n == 0:
        return None
    sizes = ndimage.sum(mask, lab, range(1, n + 1))
    big = lab == (int(np.argmax(sizes)) + 1)
    d = ndimage.distance_transform_edt(np.pad(big, 1))[1:-1, 1:-1]
    i, j = np.unravel_index(int(np.argmax(d)), d.shape)
    return [round(float(to_map(i)), 4), round(float(to_map(j)), 4)], round(float(d[i, j]), 1)


def stems(key):
    return {w[:5] for w in re.split(r"[\s\-/]+", key.lower()) if w}


def pick_label(phr, disp, k=3):
    """top phrase by log-odds, then the next ones that share no word stem with those picked, multi-word first"""
    if not phr:
        return []
    out = [phr[0]["key"]]
    used = set(stems(phr[0]["key"]))
    for multi in (True, False):
        for p in phr[1:12]:
            if len(out) >= k:
                break
            if p["key"] in out or (multi and " " not in p["key"] and "-" not in p["key"]):
                continue
            s = stems(p["key"])
            if s & used:
                continue
            out.append(p["key"])
            used |= s
    return [disp.get(x, x) for x in out]


URL_PREFIXES = ["https://arxiv.org/abs/", "https://news.ycombinator.com/item?id=", "https://doi.org/",
                "https://www.youtube.com/watch?v=", "https://www.ycombinator.com/companies/", "https://", "http://"]
STREAMS = ["talks", "venue", "arxiv", "news", "yc", "podcasts"]  # the panel's per-source rows: research split in two


def stream_of(it):
    if it["lens"] == "research":
        return "arxiv" if it["source_group"] == "arXiv" else "venue"
    return it["lens"]


def split_url(u):
    for k, p in enumerate(URL_PREFIXES):
        if u.startswith(p):
            return k, u[len(p):]
    raise ValueError(u)


def main():
    items, m, ph, names, counts = load()
    disp = {p["key"]: p["display"] for p in ph["phrases"]}
    mitems = m["items"]
    TOTAL = counts["total"]
    assert len(mitems) == len(items) == TOTAL, (len(mitems), len(items), TOTAL)
    regs = sorted([c for c in m["clusters"] if c["level"] == "region"], key=lambda c: c["id"])
    clus = sorted([c for c in m["clusters"] if c["level"] == "cluster"], key=lambda c: c["id"])
    assert len(regs) == 14 and len(clus) == 64
    assert sum(c["n"] for c in clus) == TOTAL
    K = len(clus)

    # cluster codes: region number (1..14) and a letter by size within the region
    code = {}
    for r in regs:
        kids = sorted([c for c in clus if c["parent"] == r["id"]], key=lambda c: -c["n"])
        for k, c in enumerate(kids):
            code[c["id"]] = f"{r['id'] + 1}{'abcdefghijklmnop'[k]}"

    # ---------------- pooled weights and the fitted set ----------------
    # weight codes: 0 = a preprint of a venue paper (counted once, as its venue paper), 1 = one item,
    # 2 = an arXiv paper (1,500 / arXiv size), 3 = a Hacker News story (1,500 / HN size)
    wvals = {0: 0.0, 1: 1.0}
    for code_, src in ((2, "arXiv"), (3, "Hacker News")):
        vals = {it["pool_weight"] for it in items.values() if it["source_group"] == src and not it.get("twin_of")}
        assert len(vals) == 1, (src, vals)
        wvals[code_] = vals.pop()

    def wcode(it):
        if it.get("twin_of"):
            assert it["pool_weight"] == 0
            return 0
        if it["source_group"] == "arXiv":
            return 2
        if it["source_group"] == "Hacker News":
            return 3
        assert it["pool_weight"] == 1, it["id"]
        return 1
    for src, lens in (("arXiv", "research"), ("Hacker News", "news")):
        w = sum(wvals[wcode(it)] for it in items.values() if it["source_group"] == src)
        assert abs(w - 1500) < 1, (src, w)  # the cap: each large stream pools as 1,500 items
    fit_n = sum(1 for mi in mitems if mi["fit"])
    assert fit_n == sum(1 for it in items.values() if it["in_fit"]), fit_n
    assert all(mi["fit"] == items[mi["id"]]["in_fit"] for mi in mitems)
    for src in ("arXiv", "Hacker News"):
        assert sum(1 for it in items.values() if it["source_group"] == src and it["in_fit"]) == 1500, src

    # ---------------- items ----------------
    lens_n = collections.Counter(items[mi["id"]]["lens"] for mi in mitems)
    assert dict(lens_n) == counts["lens"], (lens_n, counts["lens"])
    idx = {mi["id"]: k for k, mi in enumerate(mitems)}
    src_labels, src_index = [], {}
    cols = {k: [] for k in ("id", "x", "y", "c", "l", "m", "t", "p", "u", "d", "s", "sg", "w")}
    gcount, gweight = collections.Counter(), collections.Counter()
    twins = []
    for mi in mitems:
        it = items[mi["id"]]
        lab = it["source_label"]
        if lab not in src_index:
            src_index[lab] = len(src_labels)
            src_labels.append(lab)
        wc = wcode(it)
        mask = 0
        for b, (gk, _, _, rule, _) in enumerate(GROUPS):
            if rule(it):
                mask |= 1 << b
                gcount[gk] += 1
                gweight[gk] += wvals[wc]
        title = it["title"]
        if it["lens"] == "yc" and it.get("one_liner"):
            title = f"{it['title']}: {it['one_liner']}"
        if len(title) > 150:
            title = title[:147].rstrip() + "..."
        if it.get("twin_of"):
            # one dot: the preprint sits on its venue paper and is drawn and listed as that paper
            v = mitems[idx[it["twin_of"]]]
            assert (v["x"], v["y"], v["cluster"]) == (mi["x"], mi["y"], mi["cluster"]), it["id"]
            assert items[it["twin_of"]].get("twin") == it["id"], it["id"]
            twins.append([idx[it["id"]], idx[it["twin_of"]]])
            title = ""
        sig = it["views"] if it["lens"] == "talks" else it["cites"] if it["lens"] == "research" else it["hn_points"] if it["lens"] == "news" else None
        pk, rest = split_url(it["url"])
        cols["id"].append(it["id"]); cols["x"].append(int(round(mi["x"] * 10000))); cols["y"].append(int(round(mi["y"] * 10000)))
        cols["c"].append(mi["cluster"]); cols["l"].append(LENSES.index(it["lens"])); cols["m"].append(mask)
        cols["t"].append(title); cols["p"].append(pk); cols["u"].append(rest); cols["d"].append(it["date"] or it["month"])
        cols["s"].append(src_index[lab]); cols["sg"].append(sig); cols["w"].append(wc + (4 if mi["fit"] else 0))
    # group counts against counts.json rows
    rows, lensc = counts["rows"], counts["lens"]
    venue_rows = {"uist": "UIST", "chi": "CHI", "iui": "IUI", "dis": "DIS", "cscw": "PACM HCI", "cc": "C&C"}
    for gk, v in venue_rows.items():
        assert gcount[gk] == rows[f"research|{v}|main"]["n"], (gk, gcount[gk])
    assert gcount["uist_ai"] == rows["research|UIST|main"]["ai"]
    assert gcount["uist_noai"] == rows["research|UIST|main"]["n"] - rows["research|UIST|main"]["ai"]
    assert gcount["venue"] == sum(rows[f"research|{v}|main"]["n"] for v in venue_rows.values())
    assert gcount["arxiv"] == rows["research|arXiv cs.HC|preprint"]["n"]
    assert gcount["news"] == rows["news|Hacker News"]["n"] == lensc["news"]
    assert gcount["yc"] == lensc["yc"] == sum(v["n"] for k, v in rows.items() if k.startswith("yc|"))
    assert gcount["podcasts"] == lensc["podcasts"] == sum(v["n"] for k, v in rows.items() if k.startswith("podcasts|"))
    assert gcount["talks"] == lensc["talks"] == gcount["aie"] + gcount["config"] + gcount["hatch"]
    assert gcount["config"] == sum(v["n"] for k, v in rows.items() if k.startswith("talks|") and ("Config" in k or "Schema" in k))
    assert gcount["hatch"] == sum(v["n"] for k, v in rows.items() if k.startswith("talks|Hatch"))
    assert gcount["venue"] + gcount["arxiv"] == gcount["research"] == lensc["research"]
    assert gcount["builders"] == TOTAL - lensc["research"]
    assert len(twins) == sum(1 for it in items.values() if it.get("twin")), len(twins)
    assert abs(gweight["research"] - (gcount["venue"] + 1500)) < 1 and abs(gweight["news"] - 1500) < 1
    assert abs(sum(gweight[g] for g in ("research", "builders")) - fit_n) < 1  # pooled, every item weighs the capped set

    # ---------------- territories (weighted like the pooled views, so stream size does not set a ground's size) ----------------
    X = np.array([mi["x"] for mi in mitems]); Y = np.array([mi["y"] for mi in mitems])
    CI = np.array([mi["cluster"] for mi in mitems])
    WT = np.array([wvals[w & 3] for w in cols["w"]])
    TW = np.array([w & 3 == 0 for w in cols["w"]])  # twin preprints: not a dot of their own
    gi = np.clip(((X + PAD) / (1 + 2 * PAD) * G).astype(int), 0, G - 1)
    gj = np.clip(((Y + PAD) / (1 + 2 * PAD) * G).astype(int), 0, G - 1)
    dens = np.zeros((K, G, G))
    for c in range(K):
        h = np.zeros((G, G))
        sel = CI == c
        np.add.at(h, (gi[sel], gj[sel]), WT[sel])
        dens[c] = ndimage.gaussian_filter(h, SIGMA)
    total = dens.sum(0)
    owner = np.where(total > FLOOR, dens.argmax(0), -1)
    region_of = {c["id"]: c["parent"] for c in clus}
    rowner = np.where(owner >= 0, np.vectorize(lambda o: region_of.get(o, -1))(owner), -1)
    cell_owner = owner[gi, gj]
    dots = ~TW
    in_sea = int(((cell_owner < 0) & dots).sum())

    out_clusters = []
    for c in clus:
        cid = c["id"]
        mask = owner == cid
        members = CI == cid
        inside = int(((cell_owner == cid) & members & dots).sum())
        inside_w = float(WT[(cell_owner == cid) & members].sum())
        anc = deepest(mask)
        lens = [c["lens"].get(l, 0) for l in LENSES]  # map.json counts a twin preprint once, as its venue paper
        ntw = int((members & TW).sum())
        assert sum(lens) + ntw == c["n"] == int(members.sum()), (cid, lens, ntw, c["n"])
        st_n = collections.Counter(stream_of(items[mitems[k]["id"]]) for k in np.where(members)[0])
        lensw = [0.0] * len(LENSES)
        for k in np.where(members)[0]:
            lensw[cols["l"][k]] += WT[k]
        assert c["n_fit"] == sum(1 for k in np.where(members)[0] if mitems[k]["fit"])
        central = {}
        for l in LENSES:
            ids = (c.get("central") or {}).get(l) or []
            if ids:
                central[l] = ids[:3]
        nm = names["clusters"][str(cid)]
        out_clusters.append({
            "id": cid, "code": code[cid], "region": c["parent"], "n": c["n"], "works": int((members & dots).sum()),
            "twins": ntw, "n_fit": c["n_fit"], "lens": lens, "streams": [st_n.get(s_, 0) for s_ in STREAMS],
            "lensw": [round(v, 2) for v in lensw],
            "label": pick_label(c["phrases"], disp),
            "phrases": [[disp.get(p["key"], p["key"]), p["n"], p["z"]] for p in c["phrases"][:14]],
            "name": nm["name"], "line": nm["line"],
            "inside": inside, "inside_w": round(inside_w, 1), "cells": int(mask.sum()),
            "anchor": anc[0] if anc else [c["x"], c["y"]], "depth": anc[1] if anc else 0,
            "centre": [c["x"], c["y"]],
            "central": central, "rings": trace(mask),
        })
    out_regions = []
    for r in regs:
        mask = rowner == r["id"]
        anc = deepest(mask)
        nm = names["regions"][str(r["id"])]
        out_regions.append({
            "id": r["id"], "code": str(r["id"] + 1), "n": r["n"],
            "lens": [r["lens"].get(l, 0) for l in LENSES],
            "label": pick_label(r["phrases"], disp, 2),
            "name": nm["name"], "line": nm["line"],
            "anchor": anc[0] if anc else [r["x"], r["y"]], "rings": trace(mask),
        })

    stream_tot = collections.Counter(stream_of(it) for it in items.values())
    assert stream_tot["venue"] == gcount["venue"] and stream_tot["arxiv"] == gcount["arxiv"]
    works = int(dots.sum())
    inside_total = int(sum(c["inside"] for c in out_clusters))
    owner_bytes = bytes(int(v) + 1 for v in owner.T.ravel())  # row-major by y, then x; 0 = sea
    data = {
        "meta": {
            "made": "sketches/b-cluster-atlas/build.py from corpus/map.json, items.jsonl, phrases.json, counts.json, work/names-map.json",
            "space": m["meta"]["space"], "layout": m["meta"]["layout"], "clusters": m["meta"]["clusters"],
            "names_by": names.get("made_by", ""),
            "grid": {"pad": PAD, "n": G, "sigma": SIGMA, "floor": FLOOR, "smooth": SMOOTH_MASK},
            "in_sea": in_sea, "inside_total": inside_total, "works": works, "total": TOTAL, "fit_n": fit_n,
            "cap": 1500, "weights": [wvals[0], wvals[1], wvals[2], wvals[3]],
            "stream_n": [stream_tot[s_] for s_ in STREAMS], "twins_n": len(twins),
            "window": [min(k.split("|")[1] for k in counts["months"]), max(k.split("|")[1] for k in counts["months"])],
        },
        "lenses": LENSES,
        "lens_n": [lens_n[l] for l in LENSES],
        "streams": STREAMS,
        "groups": [{"key": k, "label": lab, "og": og, "n": gcount[k], "pool": pool, "wn": round(gweight[k], 1)}
                   for k, lab, og, _, pool in GROUPS],
        "builders": ["talks", "yc", "news", "podcasts"],
        "sources": src_labels,
        "url_prefixes": URL_PREFIXES,
        "items": cols,
        "twins": twins,
        "clusters": out_clusters,
        "regions": out_regions,
        "owner": base64.b64encode(owner_bytes).decode(),
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    nring = sum(len(c["rings"]) for c in out_clusters)
    npts = sum(len(r) // 2 for c in out_clusters for r in c["rings"]) + sum(len(r) // 2 for g in out_regions for r in g["rings"])
    print(f"data.json {OUT.stat().st_size / 1e6:.2f} MB; {nring} cluster rings, {npts} outline points; "
          f"{in_sea} dots in open sea; {inside_total} of {works} dots inside their own cluster outline "
          f"({TOTAL} items, {len(twins)} preprints sit on their venue paper); fitted set {fit_n}")
    for c in out_clusters[:3]:
        print(c["code"], c["label"], c["name"], f"inside {c['inside']}/{c['works']}", len(c["rings"]), "rings")
    # the cluster the page opens on, computed the same way as the page (pooled shares, half an item smoothing)
    def shares(key):
        b = [g[0] for g in GROUPS].index(key)
        cnt = np.zeros(K)
        for k in range(len(mitems)):
            if cols["m"][k] >> b & 1:
                cnt[cols["c"][k]] += WT[k]
        return (cnt + 0.5) / (cnt.sum() + 0.5 * K)
    ra, rb = shares("research"), shares("builders")
    lr = np.log2(ra / rb)
    even = [c for c in out_clusters if abs(lr[c["id"]]) < math.log2(1.3)]
    print("research against builders, pooled: within 1.3 times in", len(even), "of", K, "clusters:",
          [(c["code"], c["n"], round(float(2 ** lr[c["id"]]), 2)) for c in even],
          "; 8 times or more one way:", int((np.abs(lr) >= 3).sum()))


if __name__ == "__main__":
    main()
