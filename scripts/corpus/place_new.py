"""Place items added after the map was fitted onto that map, without fitting it again (5 Dec 2026, the podcasts).

  .venv/bin/python -I scripts/corpus/place_new.py      (after build_corpus.py, build_phrases.py and embed_rich.py --add-new;
                                                       then fix_stranded.py, build_currents.py; run inside the memory cap)

Why: build_map.py fits UMAP and the Ward groups on the items with in_fit; a refit with new items would move every dot
and every group, and the model-given names of regions and clusters (names_guard.py) would no longer fit. The fitted
UMAP models are not stored, so the UMAP transform that build_map.py uses for its own non-fit items is not available.
Instead each new item goes where fix_stranded.py sends a stranded work:

1. Its vector in the map's space: the saved lens centre and CORAL map of its lens (make_space.py's -tf.npz, fitted on
   the 3 Dec fit set) applied to its embedding row, so it is in the same space the map was fitted in. The rows of the
   items already in the space are kept as they are (a sample is recomputed from the tf file and must agree).
2. Its K = 15 nearest fitted items in that space (cosine); its cluster is the one most of them are in (its region is
   that cluster's region); its spot is the median spot of those of the 15 in that cluster, plus a small fixed offset
   seeded by its id (as fix_stranded.py does), so placed items do not sit on one pixel.

Every item already on the map keeps its spot, region and cluster from the map as build_map.py wrote it
(corpus/work/map.before-stranded.json, checked against the sha256 that fix_stranded.py recorded); items that left the
corpus leave the map. Then, as build_map.py does, every item's 8 nearest items and 3 nearest of each other lens are
computed again over all items, and every group's description (size, sources, half-years, distinctive phrases of its
fitted items by log-odds, central items) is recomputed. Writes corpus/map.json without meta.stranded, so
fix_stranded.py runs next on it as on a fresh map; the space file gains the new rows (its old files are kept).
"""
import collections
import hashlib
import json
import os
import shutil
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
from logodds import log_odds  # noqa: E402
W = paths.out("work")
K = 15
LEVELS = list(paths.config()["map"]["grouping"]["levels"])   # region, cluster


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def space_rows(items, space_name):
    """The map's space for every current item: saved rows by id, new rows by the saved tf (lens centre, CORAL map)."""
    stem = os.path.join(W, space_name[:-4])
    sp_ids = json.load(open(stem + ".ids.json"))
    S0 = np.load(stem + ".npy")
    meta = json.load(open(stem + ".json"))
    tf = np.load(stem + "-tf.npz")
    L = [str(x) for x in tf["lenses"]]
    mu, M = {l: tf["mu"][k] for k, l in enumerate(L)}, {l: tf["M"][k] for k, l in enumerate(L)}
    emb = meta["emb"]
    e_ids = json.load(open(os.path.join(W, emb[:-4] + ".ids.json")))
    E = np.load(os.path.join(W, emb))
    erow, srow = {i: n for n, i in enumerate(e_ids)}, {i: n for n, i in enumerate(sp_ids)}

    def apply(i, lens):
        y = (E[erow[i]].astype(np.float32) - mu[lens]) @ M[lens]
        return y / np.linalg.norm(y)

    # the tf file must reproduce the saved rows (same embedding rows, same maps)
    probe = [r for r in items if r["id"] in srow][::997][:16]
    cos = [float(apply(r["id"], r["lens"]) @ S0[srow[r["id"]]]) for r in probe]
    assert min(cos) > 0.9999, f"the saved tf does not reproduce the saved space rows (min cosine {min(cos):.6f})"
    S = np.zeros((len(items), S0.shape[1]), dtype=np.float32)
    new = []
    for n, r in enumerate(items):
        if r["id"] in srow:
            S[n] = S0[srow[r["id"]]]
        else:
            S[n] = apply(r["id"], r["lens"]); new.append(n)
    if new:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        for ext in (".npy", ".ids.json", ".json"):
            shutil.copy2(stem + ext, f"{stem}.before-add-{stamp}{ext}")
        meta.setdefault("added", []).append({"date": time.strftime("%Y-%m-%d"), "rows": len(new),
                                             "how": "the saved tf (lens centre and CORAL map, fitted on in_fit of the fit) applied to the new embedding rows; not refitted",
                                             "dropped": len(set(sp_ids) - {r["id"] for r in items}), "tf_check_min_cosine": round(min(cos), 6)})
        meta["rows"] = len(items)
        np.save(stem + ".npy", S)
        json.dump([r["id"] for r in items], open(stem + ".ids.json", "w"))
        json.dump(meta, open(stem + ".json", "w"), indent=1)
    return S, new, min(cos)


def main():
    from preflight import need
    need("place_new.py", [(paths.out_rel("items.jsonl"), "make corpus"), (paths.out_rel("map.json"), "make map"),
                          (paths.out_rel("work", "map.before-stranded.json"), "make map, then make stranded")])
    items = [json.loads(l) for l in open(paths.out("items.jsonl"))]
    ids = [r["id"] for r in items]
    pos = {i: n for n, i in enumerate(ids)}
    cur = json.load(open(paths.out("map.json")))
    keep = os.path.join(W, "map.before-stranded.json")
    rec = os.path.join(W, "stranded.json")
    if "stranded" in cur["meta"]:
        want = json.load(open(rec))["meta"].get("input_sha256")
        assert want == sha256(keep), "map.before-stranded.json is not the map fix_stranded.py read: rerun build_map.py"
        base = json.load(open(keep))
    else:
        base = cur   # a map as build_map.py or this script wrote it
    prior = base   # the placed map this run repeats, when it is one
    if "placed" in base["meta"]:   # this script made it: start again from the fitted map it started from
        bp = os.path.join(ROOT, base["meta"]["placed"]["base"])
        assert sha256(bp) == base["meta"]["placed"]["base_sha256"], f"{bp} changed since the items were placed on it"
        base_rel, base = base["meta"]["placed"]["base"], json.load(open(bp))
    else:   # a map as build_map.py wrote it: keep a copy as the base every later placement starts from
        base_rel = paths.rel(os.path.join(W, "map.fit-" + time.strftime("%Y%m%d-%H%M%S") + ".json"))
        json.dump(base, open(os.path.join(ROOT, base_rel), "w"), ensure_ascii=False)
    assert "placed" not in base["meta"] and "stranded" not in base["meta"], "the base must be a map as build_map.py wrote it"
    space = base["meta"]["space"]
    S, new_rows, tfcos = space_rows(items, space)
    old = {o["id"]: o for o in base["items"]}
    left = sorted(set(old) - set(ids))
    new = [n for n, i in enumerate(ids) if i not in old]   # not on the fitted map (their space rows may exist from a rerun)
    fit = np.array([bool(r.get("in_fit")) for r in items])
    assert all(old[i]["fit"] == fit[pos[i]] for i in ids if i in old), "an item's fit flag differs from the map's"
    assert not any(fit[n] for n in new), "a new item has in_fit: the map was not fitted on it (area.yaml map.fit_keys)"
    X = np.zeros((len(items), 2)); lab = {lv: np.zeros(len(items), dtype=int) for lv in LEVELS}
    for n, i in enumerate(ids):
        if i in old:
            X[n] = old[i]["x"], old[i]["y"]
            for lv in LEVELS:
                lab[lv][n] = old[i][lv]
    parent = {c["id"]: c["parent"] for c in base["clusters"] if c["level"] == "cluster"}
    fi = np.where(fit)[0]
    twin = np.array([bool(r.get("twin_of")) for r in items])
    placed = []
    for a in range(0, len(new), 500):
        part = new[a:a + 500]
        sim = S[part] @ S[fi].T
        near = np.argsort(-sim, axis=1)[:, :K]
        for n, row in zip(part, near):
            nb = fi[row]
            c = collections.Counter(lab["cluster"][nb].tolist()).most_common(1)[0][0]
            at = np.median(X[[j for j in nb if lab["cluster"][j] == c]], axis=0)
            h = hashlib.sha1(ids[n].encode()).digest()
            X[n] = at + (np.array([h[0], h[1]]) / 255.0 - 0.5) * 0.006
            lab["cluster"][n], lab["region"][n] = c, parent[c]
            share = float(np.mean(lab["cluster"][nb] == c))
            placed.append({"id": ids[n], "key": items[n]["key"], "source": items[n]["source"], "title": items[n]["title"][:120],
                           "x": round(float(X[n, 0]), 4), "y": round(float(X[n, 1]), 4), "region": int(parent[c]),
                           "cluster": int(c), "cluster_share_of_15": round(share, 2),
                           "nearest": [ids[j] for j in nb[:5]]})
    # neighbours over all items (as build_map.py: a preprint on its venue paper is never a neighbour)
    lens = np.array([r["lens"] for r in items])
    out_items = []
    for a in range(0, len(items), 1000):
        B = S[a:a + 1000] @ S.T
        B[:, twin] = -9
        for k in range(B.shape[0]):
            n = a + k
            B[k, n] = -9
            nn = np.argpartition(-B[k], 8)[:8]
            nn = nn[np.argsort(-B[k][nn])]
            other = {}
            for L in paths.config()["lenses"]:
                if L != lens[n] and (lens == L).any():
                    v = np.where(lens == L, B[k], -9)
                    t = np.argpartition(-v, 3)[:3]
                    other[L] = [ids[j] for j in t[np.argsort(-v[t])]]
            out_items.append({"id": ids[n], "x": round(float(X[n, 0]), 4), "y": round(float(X[n, 1]), 4),
                              "region": int(lab["region"][n]), "cluster": int(lab["cluster"][n]), "fit": bool(fit[n]),
                              "nn": [ids[j] for j in nn], "nn_other": other})
    # group descriptions as build_map.py writes them
    ip = json.load(open(paths.out("item_phrases.json")))
    P = {p["key"]: p for p in json.load(open(paths.out("phrases.json")))["phrases"]}
    usable = lambda k: k in P and P[k]["type"] in ("topic", "product", "method") and P[k]["df"] >= 3
    tot = collections.Counter(k for r, f in zip(items, fit) if f for k in ip.get(r["id"], []) if usable(k))
    N = int(fit.sum())
    clusters = []
    for c0 in base["clusters"]:
        lv, cid = c0["level"], c0["id"]
        idx = np.where(lab[lv] == cid)[0]
        fidx = idx[fit[idx]]
        cnt = collections.Counter(k for i in fidx for k in ip.get(ids[i], []) if usable(k))
        scored = sorted(((log_odds(v, len(fidx), tot[k] - v, N - len(fidx)), k, v) for k, v in cnt.items() if v >= 3), reverse=True)[:20]
        cen = S[fidx].mean(0) if len(fidx) else S[idx].mean(0)
        n_all = len(idx)
        idx = idx[~twin[idx]]
        near = idx[np.argsort(-(S[idx] @ cen))]
        by_lens = collections.defaultdict(list)
        for i in near:
            if len(by_lens[items[i]["lens"]]) < 6:
                by_lens[items[i]["lens"]].append(ids[i])
        clusters.append({"level": lv, "id": cid, "n": n_all, "n_fit": int(len(fidx)),
                         "parent": c0["parent"] if lv == "cluster" else None,
                         "x": round(float(X[idx, 0].mean()), 4) if len(idx) else c0["x"],
                         "y": round(float(X[idx, 1].mean()), 4) if len(idx) else c0["y"],
                         "lens": dict(collections.Counter(lens[idx].tolist())),
                         "period": dict(collections.Counter(f"{items[i]['lens']}|{items[i]['period']}" for i in idx)),
                         "phrases": [{"key": k, "n": v, "z": round(s, 2)} for s, k, v in scored],
                         "central": dict(by_lens)})
    meta = {k: v for k, v in base["meta"].items() if k != "stranded"}
    # a rerun that puts every item on the spot and in the group it had (only counts changed, such as a month put right)
    # keeps the date of the placement it repeats
    spots = lambda L: [(o["id"], o["x"], o["y"], o["region"], o["cluster"]) for o in L]
    was = prior["meta"].get("placed")
    same = bool(was) and was["placed"] == len(placed) and was["left"] == len(left) and spots(prior["items"]) == spots(out_items)
    meta["placed"] = {"how": f"items not in the fit are placed without refitting: the saved lens centre and CORAL map put "
                             f"each in the map's space; it takes the cluster most of its {K} nearest fitted items are in, "
                             f"and the median spot of those of them in that cluster (scripts/corpus/place_new.py)",
                      "date": was["date"] if same else time.strftime("%Y-%m-%d"), "placed": len(placed), "left": len(left),
                      "fitted_on": N, "script": "scripts/corpus/place_new.py",
                      "base": base_rel, "base_sha256": sha256(os.path.join(ROOT, base_rel))}
    if os.path.exists(keep):   # fix_stranded.py will copy this map there; keep the old base beside it
        shutil.copy2(keep, keep[:-5] + ".before-place-" + time.strftime("%Y%m%d-%H%M%S") + ".json")
    json.dump({"meta": meta, "items": out_items, "clusters": clusters}, open(paths.out("map.json"), "w"), ensure_ascii=False)
    json.dump({"meta": {**meta["placed"], "tf_check_min_cosine": round(tfcos, 6), "left_ids": left}, "placed": placed},
              open(os.path.join(W, "placed.json"), "w"), ensure_ascii=False, indent=1)
    by = collections.Counter((p["source"], p["region"]) for p in placed)
    print(f"placed {len(placed)} new items, {len(left)} left the map; fitted items {N}; tf check min cosine {tfcos:.6f}")
    print("placed per source:", dict(collections.Counter(p["source"] for p in placed)))
    print("share of the 15 in the chosen cluster: median",
          float(np.median([p["cluster_share_of_15"] for p in placed])) if placed else None)


if __name__ == "__main__":
    main()
