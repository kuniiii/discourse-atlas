"""Step 4: the map. A 2D layout of every item, two nested levels of clusters found by code, and a phrase map.

  .venv/bin/python -I scripts/corpus/build_map.py EMB.npy [--centre]
  .venv/bin/python -I scripts/corpus/build_map.py --space SPACE.npy      the map since 3 Dec 2026 (see below)

Space: the given embedding (free local model, see embed_rich.py); --centre subtracts each lens's mean vector first, so
the layout groups by subject more than by the kind of text. --space takes a space made by make_space.py (full text,
each lens centred and CORAL-mapped, unit length; its sidecar SPACE.json says how) and uses it as it is. Row ids come
from <stem>.ids.json next to the file, or work/emb-ids.json. Layout: UMAP 2D (cosine). Clusters: UMAP 10D, then
Ward linkage cut at 14 regions and 64 clusters (nested by construction). Each cluster is described by code: size,
lens mix, half-year mix, the phrases that set it apart (log-odds against the rest, kept phrases only) and the items
nearest its centre. Names come later from a model and are labelled so. Writes corpus/map.json and
corpus/phrase_map.json, and corpus/work/cluster-brief.json (the groups with their central titles) for the naming step.

Size cap (sources-history.md): the centring, the layout and the clusters are fitted on the items with in_fit (every
source, with arXiv and Hacker News capped at a fixed quarter-balanced sample); every other item is then placed on that
map (UMAP transform; its cluster is the majority of its 10 nearest fitted items in the 10D layout). An arXiv preprint
of a venue paper takes its venue paper's place. Neighbours are computed over all items, in chunks.
"""
import hashlib, json, os, sys, collections, math, time
import numpy as np
import umap
from scipy.cluster.hierarchy import linkage, fcluster

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from logodds import log_odds  # noqa: E402  (Monroe et al. style, flat prior)
import paths  # noqa: E402  the area config (area.yaml)
W = paths.out("work")

MAP = paths.config()["map"]
U2, U10, GROUPING = MAP["umap2"], MAP["umap10"], MAP["grouping"]
assert GROUPING["kind"] == "ward", "only Ward grouping is written so far (a codebook is planned: DESIGN.md section 3)"
LEVELS = dict(GROUPING["levels"])   # {"region": 14, "cluster": 64}: coarse to fine
LAYOUT = f"UMAP 2D, {U2['metric']}, n_neighbors {U2['n_neighbors']}, min_dist {U2['min_dist']:g}, seed {U2['seed']}"
GROUPS = (f"UMAP {U10['n_components']}D then Ward linkage, cut at "
          + " and ".join(f"{k} {lv}s" if not lv.endswith("s") else f"{k} {lv}" for lv, k in LEVELS.items())
          + "; found by code, named later by a model")


def laid_out(E, fi, ri):
    """The 2D and the 10D layout of every row: fitted on the rows fi, the rows ri placed on them. An area other than the
    AI one keeps its layout (work/layout.npz), so a change to its phrases or its levels does not fit it again."""
    keep = os.path.join(W, "layout.npz") if paths.out_dir() != os.path.join(ROOT, "corpus") else None
    key = hashlib.sha256(json.dumps([U2, U10, umap.__version__], sort_keys=True).encode() + E.tobytes() + fi.tobytes()).hexdigest()
    if keep and os.path.exists(keep):
        old = np.load(keep)
        if str(old["key"]) == key:
            print("map: the layout of the same vectors is kept")
            return old["xy"], old["z"]
    u2 = umap.UMAP(n_components=2, n_neighbors=U2["n_neighbors"], min_dist=U2["min_dist"], metric=U2["metric"], random_state=U2["seed"]).fit(E[fi])
    u10 = umap.UMAP(n_components=U10["n_components"], n_neighbors=U10["n_neighbors"], min_dist=U10["min_dist"],
                    metric=U10["metric"], random_state=U10["seed"]).fit(E[fi])
    xy, z = np.zeros((len(E), 2)), np.zeros((len(E), 10))
    xy[fi], z[fi] = u2.embedding_, u10.embedding_
    if len(ri):
        xy[ri], z[ri] = u2.transform(E[ri]), u10.transform(E[ri])
    if keep:
        np.savez(keep, key=key, xy=xy, z=z)
    return xy, z


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    emb, centre, is_space = args[0], "--centre" in sys.argv, "--space" in sys.argv
    assert not (centre and is_space), "a --space is centred already"
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from preflight import need
    need("build_map.py", [(paths.out_rel("items.jsonl"), "make corpus"), (paths.out_rel("work", emb), "make space"),
                          (paths.out_rel("phrases.json"), "make phrases"), (paths.out_rel("item_phrases.json"), "make phrases")])
    space_meta = json.load(open(os.path.join(W, emb[:-4] + ".json"))) if is_space else None
    items = [json.loads(l) for l in open(paths.out("items.jsonl"))]
    E = np.load(os.path.join(W, emb)).astype(np.float64)
    _idf = os.path.join(W, emb[:-4] + ".ids.json")
    _ids = json.load(open(_idf if os.path.exists(_idf) else os.path.join(W, "emb-ids.json"))); _row = {i: n for n, i in enumerate(_ids)}
    E = E[[_row[r["id"]] for r in items]]  # align rows to the current items by id
    lens = np.array([r["lens"] for r in items])
    fit = np.array([bool(r.get("in_fit", True)) for r in items])
    if centre:
        for L in set(lens):
            E[lens == L] -= E[(lens == L) & fit].mean(0)  # the centre comes from the fitted items
        E /= np.linalg.norm(E, axis=1, keepdims=True)
    fi, ri = np.where(fit)[0], np.where(~fit)[0]
    xy, z = laid_out(E, fi, ri)
    Z = linkage(z[fi], method="ward")
    labs = {lv: np.zeros(len(items), dtype=int) for lv in LEVELS}
    for lv, k in LEVELS.items():
        labs[lv][fi] = fcluster(Z, k, criterion="maxclust") - 1
    if len(ri):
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
    ip = json.load(open(paths.out("item_phrases.json")))
    P = {p["key"]: p for p in json.load(open(paths.out("phrases.json")))["phrases"]}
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
            for L in paths.config()["lenses"]:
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
    meta = {"space": emb, "centred_by_lens": centre or is_space,
            **({"transform": space_meta["tf"], "embedding": space_meta["emb"], "model": space_meta["emb_meta"]["model"],
                "text": "full text per item (scripts/corpus/rich_text.py)"} if is_space else {}),
            "layout": LAYOUT, "clusters": GROUPS}
    # a new fit makes the old pre-stranded backup stale: move it aside (never delete), so fix_stranded.py starts
    # from this map and cannot fall back to the old one
    keep = os.path.join(W, "map.before-stranded.json")
    if os.path.exists(keep):
        aside = keep[:-5] + time.strftime(".%Y%m%d-%H%M%S.json", time.localtime(os.path.getmtime(keep)))
        os.replace(keep, aside)
        print("old map.before-stranded.json moved aside to", aside, "- run fix_stranded.py next")
    json.dump({"meta": meta, "items": out_items, "clusters": clusters}, open(paths.out("map.json"), "w"), ensure_ascii=False)
    # phrase map: each kept phrase (df >= 5) at the mean of its items' vectors, laid out with UMAP
    keys = [k for k, p in P.items() if p["keep"] and p["type"] in ("topic", "product", "method") and p["df"] >= 5]
    pos = {r["id"]: i for i, r in enumerate(items)}
    wt = np.maximum(np.array([float(r.get("pool_weight", 1.0)) for r in items], dtype=np.float32), 1e-3)
    C = np.array([(E[[pos[i] for i in P[k]["ids"]]] * wt[[pos[i] for i in P[k]["ids"]]][:, None]).sum(0) for k in keys])  # weighted like the floor
    C /= np.linalg.norm(C, axis=1, keepdims=True)
    pxy = umap.UMAP(n_components=2, n_neighbors=20, min_dist=0.15, metric="cosine", random_state=42).fit_transform(C)
    pxy = (pxy - pxy.min(0)) / (pxy.max(0) - pxy.min(0))
    json.dump({"meta": {"space": emb, "centred_by_lens": centre or is_space, "how": "each phrase at the mean vector of the items containing it; UMAP 2D"},
               "phrases": [{"key": k, "x": round(float(a), 4), "y": round(float(b), 4)} for k, (a, b) in zip(keys, pxy)]},
              open(paths.out("phrase_map.json"), "w"), ensure_ascii=False)
    title = {r["id"]: r["title"] + (": " + r["one_liner"] if r.get("one_liner") else "") for r in items}
    brief = [{"level": c["level"], "id": c["id"], "n": c["n"], "parent": c["parent"], "lens": c["lens"],
              "phrases": [p["key"] for p in c["phrases"][:12]],
              "central": {L: [{"id": i, "title": title[i][:160]} for i in ids] for L, ids in c["central"].items()}} for c in clusters]
    json.dump({"meta": {**meta, "note": "for a naming step; names come later from a model and are labelled so"}, "clusters": brief},
              open(os.path.join(W, "cluster-brief.json"), "w"), ensure_ascii=False, indent=1)
    print("items", len(out_items), "clusters", collections.Counter(c["level"] for c in clusters), "phrases on phrase map", len(keys))
    for c in [c for c in clusters if c["level"] == "region"]:
        print(c["id"], c["n"], c["lens"], [p["key"] for p in c["phrases"][:7]])


if __name__ == "__main__":
    main()
