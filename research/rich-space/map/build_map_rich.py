"""COPY of scripts/corpus/build_map.py (3 Dec 2026) for the rich-text space test. Changed only in what it reads and
where it writes: it reads research/rich-space/map/space.npy (made by map/make_space.py: gemma full text, each lens
centred, then CORAL, unit length; so no centring here) with the row order in research/rich-space/emb/ids.json, and
writes map.json, phrase_map.json and cluster-brief.json into research/rich-space/map/. corpus/ is only read.
The original never wrote cluster-brief.json (its docstring names it); here it is the clusters of map.json with the
titles of their central items, for a naming step. Run from the project root, inside the memory cap:
  systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \
      .venv/bin/python -I research/rich-space/map/build_map_rich.py

The original docstring follows.

Step 4: the map. A 2D layout of every item, two nested levels of clusters found by code, and a phrase map.

  .venv/bin/python -I scripts/corpus/build_map.py EMB.npy [--centre]

Space: the given embedding (free local model, see embed.py); --centre subtracts each lens's mean vector first, so
the layout groups by subject more than by the kind of text. Layout: UMAP 2D (cosine). Clusters: UMAP 10D, then
Ward linkage cut at 14 regions and 64 clusters (nested by construction). Each cluster is described by code: size,
lens mix, half-year mix, the phrases that set it apart (log-odds against the rest, kept phrases only) and the items
nearest its centre. Names come later from a model and are labelled so. Writes corpus/map.json and
corpus/phrase_map.json, and corpus/work/cluster-brief.json for the naming step.

Size cap (sources-history.md): the centring, the layout and the clusters are fitted on the items with in_fit (every
source, with arXiv and Hacker News capped at a fixed quarter-balanced sample); every other item is then placed on that
map (UMAP transform; its cluster is the majority of its 10 nearest fitted items in the 10D layout). An arXiv preprint
of a venue paper takes its venue paper's place. Neighbours are computed over all items, in chunks.
"""
import json, os, sys, collections, math
import numpy as np
import umap
from scipy.cluster.hierarchy import linkage, fcluster

OUT = os.path.dirname(os.path.abspath(__file__))  # research/rich-space/map
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(OUT)))
W = os.path.join(ROOT, "research", "rich-space", "emb")
LEVELS = {"region": 14, "cluster": 64}


def log_odds(cin, nin, cout, nout, a=0.5):
    """Log-odds ratio with a small prior and its z-score (Monroe et al. style, flat prior)."""
    l1 = math.log((cin + a) / (nin - cin + a)); l2 = math.log((cout + a) / (nout - cout + a))
    var = 1 / (cin + a) + 1 / (nin - cin + a) + 1 / (cout + a) + 1 / (nout - cout + a)
    return (l1 - l2) / math.sqrt(var)


def main():
    emb, centre = os.path.join(OUT, "space.npy"), False  # the space is centred and CORAL-mapped already
    items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
    E = np.load(os.path.join(W, emb)).astype(np.float64)
    _ids = json.load(open(os.path.join(W, "ids.json"))); _row = {i: n for n, i in enumerate(_ids)}
    E = E[[_row[r["id"]] for r in items]]  # align rows to the current items by id
    lens = np.array([r["lens"] for r in items])
    fit = np.array([bool(r.get("in_fit", True)) for r in items])
    if centre:
        for L in set(lens):
            E[lens == L] -= E[(lens == L) & fit].mean(0)  # the centre comes from the fitted items
        E /= np.linalg.norm(E, axis=1, keepdims=True)
    fi, ri = np.where(fit)[0], np.where(~fit)[0]
    u2 = umap.UMAP(n_components=2, n_neighbors=30, min_dist=0.08, metric="cosine", random_state=42).fit(E[fi])
    u10 = umap.UMAP(n_components=10, n_neighbors=30, min_dist=0.0, metric="cosine", random_state=42).fit(E[fi])
    xy, z = np.zeros((len(items), 2)), np.zeros((len(items), 10))
    xy[fi], z[fi] = u2.embedding_, u10.embedding_
    Z = linkage(z[fi], method="ward")
    labs = {lv: np.zeros(len(items), dtype=int) for lv in LEVELS}
    for lv, k in LEVELS.items():
        labs[lv][fi] = fcluster(Z, k, criterion="maxclust") - 1
    if len(ri):
        xy[ri], z[ri] = u2.transform(E[ri]), u10.transform(E[ri])
        zf = z[fi]
        for a in range(0, len(ri), 500):
            part = ri[a:a + 500]
            d = ((z[part][:, None, :] - zf[None, :, :]) ** 2).sum(-1)
            near = np.argsort(d, axis=1)[:, :10]
            for lv in LEVELS:
                for row, j in zip(near, part):
                    labs[lv][j] = collections.Counter(labs[lv][fi[row]].tolist()).most_common(1)[0][0]
    pos = {r["id"]: i for i, r in enumerate(items)}
    for i, r in enumerate(items):  # a preprint sits on its venue paper
        if r.get("twin_of") in pos:
            j = pos[r["twin_of"]]
            xy[i], z[i] = xy[j], z[j]
            for lv in LEVELS:
                labs[lv][i] = labs[lv][j]
    xy = (xy - xy.min(0)) / (xy.max(0) - xy.min(0))
    E = E.astype(np.float32)
    ip = json.load(open(os.path.join(ROOT, "corpus", "item_phrases.json")))
    P = {p["key"]: p for p in json.load(open(os.path.join(ROOT, "corpus", "phrases.json")))["phrases"]}
    usable = lambda k: P[k]["type"] in ("topic", "product", "method") and P[k]["df"] >= 3
    tot = collections.Counter(k for r, f in zip(items, fit) if f for k in ip.get(r["id"], []) if usable(k))
    N = int(fit.sum())
    out_items, clusters = [], []
    twin = np.array([bool(r.get("twin_of")) for r in items])
    for a in range(0, len(items), 1000):  # neighbours over all items, in chunks (a full matrix would not fit)
        S = E[a:a + 1000] @ E.T
        S[:, twin] = -9  # a preprint never shows as a neighbour; its venue paper does
        for k in range(S.shape[0]):
            i = a + k
            S[k, i] = -9
            r = items[i]
            nn = np.argpartition(-S[k], 8)[:8]
            nn = nn[np.argsort(-S[k][nn])]
            other = {}
            for L in ("talks", "research", "news", "yc", "podcasts"):
                if L != r["lens"] and (lens == L).any():
                    v = np.where(lens == L, S[k], -9)
                    t = np.argpartition(-v, 3)[:3]
                    other[L] = [items[j]["id"] for j in t[np.argsort(-v[t])]]
            out_items.append({"id": r["id"], "x": round(float(xy[i, 0]), 4), "y": round(float(xy[i, 1]), 4),
                              "region": int(labs["region"][i]), "cluster": int(labs["cluster"][i]), "fit": bool(fit[i]),
                              "nn": [items[j]["id"] for j in nn], "nn_other": other})
    for lv in LEVELS:
        for c in sorted(set(labs[lv])):
            idx = np.where(labs[lv] == c)[0]
            fidx = idx[fit[idx]]
            cnt = collections.Counter(k for i in fidx for k in ip.get(items[i]["id"], []) if usable(k))
            n = len(idx)
            scored = sorted(((log_odds(v, len(fidx), tot[k] - v, N - len(fidx)), k, v) for k, v in cnt.items() if v >= 3), reverse=True)[:20]
            cen = E[fidx].mean(0) if len(fidx) else E[idx].mean(0)
            idx = idx[~twin[idx]]
            near = idx[np.argsort(-(E[idx] @ cen))]
            by_lens = collections.defaultdict(list)
            for i in near:
                if len(by_lens[items[i]["lens"]]) < 6:
                    by_lens[items[i]["lens"]].append(items[i]["id"])
            clusters.append({"level": lv, "id": int(c), "n": n, "n_fit": int(len(fidx)),
                             "parent": int(collections.Counter(labs["region"][idx]).most_common(1)[0][0]) if lv == "cluster" else None,
                             "x": round(float(xy[idx, 0].mean()), 4), "y": round(float(xy[idx, 1].mean()), 4),
                             "lens": dict(collections.Counter(lens[idx].tolist())),
                             "period": dict(collections.Counter(f"{items[i]['lens']}|{items[i]['period']}" for i in idx)),
                             "phrases": [{"key": k, "n": v, "z": round(s, 2)} for s, k, v in scored],
                             "central": dict(by_lens)})
    meta = {"space": os.path.relpath(emb, ROOT), "transform": json.load(open(os.path.join(OUT, "space.json")))["tf"], "centred_by_lens": centre, "layout": "UMAP 2D, cosine, n_neighbors 30, min_dist 0.08, seed 42",
            "clusters": "UMAP 10D then Ward linkage, cut at 14 regions and 64 clusters; found by code, named later by a model"}
    json.dump({"meta": meta, "items": out_items, "clusters": clusters}, open(os.path.join(OUT, "map.json"), "w"), ensure_ascii=False)
    # phrase map: each kept phrase (df >= 5) at the mean of its items' vectors, laid out with UMAP
    keys = [k for k, p in P.items() if p["keep"] and p["type"] in ("topic", "product", "method") and p["df"] >= 5]
    pos = {r["id"]: i for i, r in enumerate(items)}
    wt = np.maximum(np.array([float(r.get("pool_weight", 1.0)) for r in items], dtype=np.float32), 1e-3)
    C = np.array([(E[[pos[i] for i in P[k]["ids"]]] * wt[[pos[i] for i in P[k]["ids"]]][:, None]).sum(0) for k in keys])  # weighted like the floor
    C /= np.linalg.norm(C, axis=1, keepdims=True)
    pxy = umap.UMAP(n_components=2, n_neighbors=20, min_dist=0.15, metric="cosine", random_state=42).fit_transform(C)
    pxy = (pxy - pxy.min(0)) / (pxy.max(0) - pxy.min(0))
    json.dump({"meta": {"space": os.path.relpath(emb, ROOT), "centred_by_lens": "centred and CORAL in space.npy", "how": "each phrase at the mean vector of the items containing it; UMAP 2D"},
               "phrases": [{"key": k, "x": round(float(a), 4), "y": round(float(b), 4)} for k, (a, b) in zip(keys, pxy)]},
              open(os.path.join(OUT, "phrase_map.json"), "w"), ensure_ascii=False)
    title = {r["id"]: r["title"] + (": " + r["one_liner"] if r.get("one_liner") else "") for r in items}
    brief = [{"level": c["level"], "id": c["id"], "n": c["n"], "parent": c["parent"], "lens": c["lens"],
              "phrases": [p["key"] for p in c["phrases"][:12]],
              "central": {L: [{"id": i, "title": title[i][:160]} for i in ids] for L, ids in c["central"].items()}} for c in clusters]
    json.dump({"meta": {**meta, "note": "for a naming step; names come later from a model and are labelled so"}, "clusters": brief},
              open(os.path.join(OUT, "cluster-brief.json"), "w"), ensure_ascii=False, indent=1)
    print("items", len(out_items), "clusters", collections.Counter(c["level"] for c in clusters), "phrases on phrase map", len(keys))
    for c in [c for c in clusters if c["level"] == "region"]:
        print(c["id"], c["n"], c["lens"], [p["key"] for p in c["phrases"][:7]])


if __name__ == "__main__":
    main()
