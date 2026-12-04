"""Step 4: the map. A 2D layout of every item, two nested levels of clusters found by code, and a phrase map.

  .venv/bin/python -I scripts/corpus/build_map.py EMB.npy [--centre]

Space: the given embedding (free local model, see embed.py); --centre subtracts each lens's mean vector first, so
the layout groups by subject more than by the kind of text. Layout: UMAP 2D (cosine). Clusters: UMAP 10D, then
Ward linkage cut at 14 regions and 64 clusters (nested by construction). Each cluster is described by code: size,
lens mix, half-year mix, the phrases that set it apart (log-odds against the rest, kept phrases only) and the items
nearest its centre. Names come later from a model and are labelled so. Writes corpus/map.json and
corpus/phrase_map.json, and corpus/work/cluster-brief.json for the naming step.
"""
import json, os, sys, collections, math
import numpy as np
import umap
from scipy.cluster.hierarchy import linkage, fcluster

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W = os.path.join(ROOT, "corpus", "work")
LEVELS = {"region": 14, "cluster": 64}


def log_odds(cin, nin, cout, nout, a=0.5):
    """Log-odds ratio with a small prior and its z-score (Monroe et al. style, flat prior)."""
    l1 = math.log((cin + a) / (nin - cin + a)); l2 = math.log((cout + a) / (nout - cout + a))
    var = 1 / (cin + a) + 1 / (nin - cin + a) + 1 / (cout + a) + 1 / (nout - cout + a)
    return (l1 - l2) / math.sqrt(var)


def main():
    emb, centre = sys.argv[1], "--centre" in sys.argv
    items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
    E = np.load(os.path.join(W, emb)).astype(np.float64)
    _ids = json.load(open(os.path.join(W, "emb-ids.json"))); _row = {i: n for n, i in enumerate(_ids)}
    E = E[[_row[r["id"]] for r in items]]  # align rows to the current items by id
    lens = np.array([r["lens"] for r in items])
    if centre:
        for L in set(lens):
            E[lens == L] -= E[lens == L].mean(0)
        E /= np.linalg.norm(E, axis=1, keepdims=True)
    xy = umap.UMAP(n_components=2, n_neighbors=30, min_dist=0.08, metric="cosine", random_state=42).fit_transform(E)
    z = umap.UMAP(n_components=10, n_neighbors=30, min_dist=0.0, metric="cosine", random_state=42).fit_transform(E)
    Z = linkage(z, method="ward")
    labs = {lv: fcluster(Z, k, criterion="maxclust") - 1 for lv, k in LEVELS.items()}
    xy = (xy - xy.min(0)) / (xy.max(0) - xy.min(0))
    # neighbours in the full space
    S = E @ E.T
    np.fill_diagonal(S, -9)
    ip = json.load(open(os.path.join(ROOT, "corpus", "item_phrases.json")))
    P = {p["key"]: p for p in json.load(open(os.path.join(ROOT, "corpus", "phrases.json")))["phrases"]}
    usable = lambda k: P[k]["type"] in ("topic", "product", "method") and P[k]["df"] >= 3
    tot = collections.Counter(k for r in items for k in ip.get(r["id"], []) if usable(k))
    N = len(items)
    out_items, clusters = [], []
    for i, r in enumerate(items):
        nn = np.argsort(-S[i])[:8]
        other = {L: [items[j]["id"] for j in np.argsort(-np.where(lens == L, S[i], -9))[:3]] for L in ("talks", "research", "news", "yc", "podcasts") if L != r["lens"] and (lens == L).any()}
        out_items.append({"id": r["id"], "x": round(float(xy[i, 0]), 4), "y": round(float(xy[i, 1]), 4),
                          "region": int(labs["region"][i]), "cluster": int(labs["cluster"][i]),
                          "nn": [items[j]["id"] for j in nn], "nn_other": other})
    for lv in LEVELS:
        for c in sorted(set(labs[lv])):
            idx = np.where(labs[lv] == c)[0]
            cnt = collections.Counter(k for i in idx for k in ip.get(items[i]["id"], []) if usable(k))
            n = len(idx)
            scored = sorted(((log_odds(v, n, tot[k] - v, N - n), k, v) for k, v in cnt.items() if v >= 3), reverse=True)[:20]
            cen = E[idx].mean(0)
            near = idx[np.argsort(-(E[idx] @ cen))]
            by_lens = collections.defaultdict(list)
            for i in near:
                if len(by_lens[items[i]["lens"]]) < 6:
                    by_lens[items[i]["lens"]].append(items[i]["id"])
            clusters.append({"level": lv, "id": int(c), "n": n,
                             "parent": int(collections.Counter(labs["region"][idx]).most_common(1)[0][0]) if lv == "cluster" else None,
                             "x": round(float(xy[idx, 0].mean()), 4), "y": round(float(xy[idx, 1].mean()), 4),
                             "lens": dict(collections.Counter(lens[idx].tolist())),
                             "period": dict(collections.Counter(f"{items[i]['lens']}|{items[i]['period']}" for i in idx)),
                             "phrases": [{"key": k, "n": v, "z": round(s, 2)} for s, k, v in scored],
                             "central": dict(by_lens)})
    meta = {"space": emb, "centred_by_lens": centre, "layout": "UMAP 2D, cosine, n_neighbors 30, min_dist 0.08, seed 42",
            "clusters": "UMAP 10D then Ward linkage, cut at 14 regions and 64 clusters; found by code, named later by a model"}
    json.dump({"meta": meta, "items": out_items, "clusters": clusters}, open(os.path.join(ROOT, "corpus", "map.json"), "w"), ensure_ascii=False)
    # phrase map: each kept phrase (df >= 5) at the mean of its items' vectors, laid out with UMAP
    keys = [k for k, p in P.items() if p["keep"] and p["type"] in ("topic", "product", "method") and p["df"] >= 5]
    pos = {r["id"]: i for i, r in enumerate(items)}
    C = np.array([E[[pos[i] for i in P[k]["ids"]]].mean(0) for k in keys])
    C /= np.linalg.norm(C, axis=1, keepdims=True)
    pxy = umap.UMAP(n_components=2, n_neighbors=20, min_dist=0.15, metric="cosine", random_state=42).fit_transform(C)
    pxy = (pxy - pxy.min(0)) / (pxy.max(0) - pxy.min(0))
    json.dump({"meta": {"space": emb, "centred_by_lens": centre, "how": "each phrase at the mean vector of the items containing it; UMAP 2D"},
               "phrases": [{"key": k, "x": round(float(a), 4), "y": round(float(b), 4)} for k, (a, b) in zip(keys, pxy)]},
              open(os.path.join(ROOT, "corpus", "phrase_map.json"), "w"), ensure_ascii=False)
    print("items", len(out_items), "clusters", collections.Counter(c["level"] for c in clusters), "phrases on phrase map", len(keys))
    for c in [c for c in clusters if c["level"] == "region"]:
        print(c["id"], c["n"], c["lens"], [p["key"] for p in c["phrases"][:7]])


if __name__ == "__main__":
    main()
