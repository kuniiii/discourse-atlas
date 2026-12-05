"""How much the map's groups move when only the random seed changes (for the Method page, 5 Dec 2026).

  systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \
    .venv/bin/python -I scripts/launch/seed_stability.py [--work DIR] [--seeds 42,7,13,101,2026]

It repeats the grouping step of scripts/corpus/build_map.py exactly (UMAP 10D, cosine, n_neighbors 30, min_dist 0,
fitted on the in_fit items; Ward linkage cut at 14 regions and 64 clusters; every other item takes the majority group
of its 10 nearest fitted items; a preprint of a venue paper takes its paper's group) once per seed, with nothing else
changed. The 2D picture is not refitted: the groups come from the 10D layout, so they are what can move.

It compares every pair of seeds over the works (a venue paper and its preprint count once):
  ari          adjusted Rand index of the two groupings (1 = the same, 0 = chance)
  same_share   the share of works that land in the matching group, after the groups of the two seeds are paired
               one to one so that the most works agree (Hungarian assignment on the overlap table)
and checks that seed 42 gives back the groups in corpus/work/map.before-stranded.json (the map before the stranded fix).

Writes method/data/seed-stability.json. Reads corpus/items.jsonl and, from --work (default corpus/work), the space
named in corpus/map.json meta.
"""
import json, os, sys, time, collections, itertools
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LEVELS = {"region": 14, "cluster": 64}


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def groups_for(seed, E, fit, twin_pos):
    import umap
    from scipy.cluster.hierarchy import linkage, fcluster
    fi, ri = np.where(fit)[0], np.where(~fit)[0]
    u10 = umap.UMAP(n_components=10, n_neighbors=30, min_dist=0.0, metric="cosine", random_state=seed).fit(E[fi])
    z = np.zeros((len(E), 10))
    z[fi] = u10.embedding_
    Z = linkage(z[fi], method="ward")
    labs = {lv: np.zeros(len(E), dtype=int) for lv in LEVELS}
    for lv, k in LEVELS.items():
        labs[lv][fi] = fcluster(Z, k, criterion="maxclust") - 1
    if len(ri):
        z[ri] = u10.transform(E[ri])
        zf = z[fi]
        for a in range(0, len(ri), 500):
            part = ri[a:a + 500]
            d = ((z[part][:, None, :] - zf[None, :, :]) ** 2).sum(-1)
            near = np.argsort(d, axis=1)[:, :10]
            for lv in LEVELS:
                for row, j in zip(near, part):
                    labs[lv][j] = collections.Counter(labs[lv][fi[row]].tolist()).most_common(1)[0][0]
    for i, j in twin_pos:
        for lv in LEVELS:
            labs[lv][i] = labs[lv][j]
    return labs


def compare(a, b):
    from sklearn.metrics import adjusted_rand_score
    from scipy.optimize import linear_sum_assignment
    ka, kb = a.max() + 1, b.max() + 1
    T = np.zeros((ka, kb), dtype=int)
    np.add.at(T, (a, b), 1)
    r, c = linear_sum_assignment(-T)
    return {"ari": round(float(adjusted_rand_score(a, b)), 3), "same_share": round(float(T[r, c].sum() / len(a)), 3)}


def main():
    work = arg("--work", os.path.join(ROOT, "corpus", "work"))
    seeds = [int(s) for s in arg("--seeds", "42,7,13,101,2026").split(",")]
    items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
    meta = json.load(open(os.path.join(ROOT, "corpus", "map.json")))["meta"]
    space = meta["space"]
    E = np.load(os.path.join(work, space)).astype(np.float64)
    ids = json.load(open(os.path.join(work, space[:-4] + ".ids.json")))
    row = {i: n for n, i in enumerate(ids)}
    E = E[[row[r["id"]] for r in items]]
    fit = np.array([bool(r.get("in_fit", True)) for r in items])
    pos = {r["id"]: i for i, r in enumerate(items)}
    twin_pos = [(i, pos[r["twin_of"]]) for i, r in enumerate(items) if r.get("twin_of") in pos]
    works = np.array([not r.get("twin_of") or r["twin_of"] not in pos for r in items])
    runs, secs = {}, {}
    for s in seeds:
        t = time.time()
        runs[s] = groups_for(s, E, fit, twin_pos)
        secs[s] = round(time.time() - t, 1)
        print(f"seed {s}: {secs[s]} s", flush=True)
    pairs = {lv: [] for lv in LEVELS}
    for s, t in itertools.combinations(seeds, 2):
        for lv in LEVELS:
            pairs[lv].append({"seeds": [s, t], **compare(runs[s][lv][works], runs[t][lv][works])})
    summary = {}
    for lv in LEVELS:
        A = [p["ari"] for p in pairs[lv]]; S = [p["same_share"] for p in pairs[lv]]
        summary[lv] = {"ari_mean": round(float(np.mean(A)), 3), "ari_min": min(A), "ari_max": max(A),
                       "same_mean": round(float(np.mean(S)), 3), "same_min": min(S), "same_max": max(S)}
    repro = None
    before = os.path.join(work, "map.before-stranded.json")
    if 42 in runs and os.path.exists(before):
        old = {r["id"]: r for r in json.load(open(before))["items"]}
        if all(r["id"] in old for r in items):
            repro = {lv: compare(np.array([old[r["id"]][lv] for r in items])[works], runs[42][lv][works]) for lv in LEVELS}
    out = {"what": "the map's groups refitted with only the UMAP seed changed (scripts/launch/seed_stability.py)",
           "space": space, "seeds": seeds, "works": int(works.sum()), "fitted": int(fit.sum()),
           "summary": summary, "pairs": pairs, "seed42_vs_shipped_before_stranded": repro, "seconds": secs}
    dst = os.path.join(ROOT, "method", "data", "seed-stability.json")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    json.dump(out, open(dst, "w"), indent=1)
    print(json.dumps(summary), json.dumps(repro))


if __name__ == "__main__":
    main()
