"""Step 1b of alternative E, the second route: HDBSCAN on the baseline's own 10D UMAP.

The baseline cuts a Ward tree at 14. HDBSCAN instead keeps the clusters that live longest in the density hierarchy
(excess of mass) and calls the rest noise. Same reduction as build_map.py (UMAP 10D, cosine, 30 neighbours,
min_dist 0, on the fitted items), so the comparison isolates the choice of groups. Runs: ref (seed 42), S1 UMAP
seeds 1..3, S2 draws d1..d3, S3 90% samples 1..3 (as the harness). Items outside the fit take the weighted
majority of their 15 nearest fitted items in the embedding (noise counts as a label there). sklearn's HDBSCAN has
no public condensed tree or soft membership vectors (those are in the separate hdbscan package, not installed); for
the reference run the condensed tree is rebuilt from sklearn's private _condense_tree to count its clusters and leaves.

  OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 nice -n 10 .venv/bin/python -I \
      research/map-stability/alternatives/E-persistent-granularity/explore_hdbscan.py

UMAP coordinates are kept in work/umap10-RUN.npy (scratch, re-used on a second run). Writes explore_hdbscan.json.
"""
import itertools, json, os, sys, time
import numpy as np
from sklearn.metrics import adjusted_rand_score

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
from harness import data, metrics  # noqa: E402
import common as C  # noqa: E402

SETTINGS = [("eom", 50), ("eom", 100), ("eom", 200), ("eom", 400), ("leaf", 100), ("leaf", 200)]
MIN_SAMPLES = 10
WORK = os.path.join(HERE, "work")


def runs_plan():
    p = [("ref", {"seed": 42})]
    p += [(f"S1-seed{s}", {"seed": s}) for s in (1, 2, 3)]
    p += [(f"S2-draw{d}", {"seed": 42, "draw": f"d{d}"}) for d in (1, 2, 3)]
    p += [(f"S3-sample{r}", {"seed": 42, "sample": r}) for r in (1, 2, 3)]
    return p


def main():
    import umap
    from sklearn.cluster import HDBSCAN
    os.makedirs(WORK, exist_ok=True)
    base = data.load("now")
    N = base.n
    L, meta = {}, {}
    for rid, how in runs_plan():
        ctx = base
        if "sample" in how:
            rng = np.random.default_rng(100 + how["sample"])
            ctx = base.subset(np.sort(rng.choice(base.n, int(round(0.9 * base.n)), replace=False)))
        fit = ctx.redraw(how["draw"]) if "draw" in how else ctx.default_fit()
        E = ctx.embedding(fit)
        f = os.path.join(WORK, f"umap10-{rid}.npy")
        t = time.time()
        if os.path.exists(f):
            z = np.load(f)
        else:
            z = umap.UMAP(n_components=10, n_neighbors=30, min_dist=0.0, metric="cosine",
                          random_state=how["seed"]).fit(E[fit]).embedding_.astype(np.float32)
            np.save(f, z)
        tu = time.time() - t
        P = C.Placer(E, fit, ctx.twin)
        for meth, mcs in SETTINGS:
            t = time.time()
            h = HDBSCAN(min_cluster_size=mcs, min_samples=MIN_SAMPLES, cluster_selection_method=meth).fit(z)
            lf = h.labels_.copy()
            k = int(lf.max() + 1)
            lf[lf < 0] = k                               # noise as its own label "k"
            lab, _ = P.hard(lf)
            full = np.full(N, -1, dtype=np.int16)
            full[ctx.rows] = lab
            key = f"{meth}{mcs}"
            L.setdefault(key, {})[rid] = (full, k)
            meta.setdefault(key, {})[rid] = {"k": k, "noise_fit": round(float((h.labels_ < 0).mean()), 4),
                                             "secs": round(time.time() - t, 1)}
            if rid == "ref":                             # the condensed tree, from sklearn's private helpers
                from sklearn.cluster._hdbscan._tree import _condense_tree
                ct = _condense_tree(h._single_linkage_tree_, mcs)
                birth = {int(c): float(v) for c, v in zip(ct["child"], ct["value"])}
                stab = {}                                 # excess of mass: sum of (lambda - birth) * size
                for p, v, sz in zip(ct["parent"], ct["value"], ct["cluster_size"]):
                    p = int(p)
                    stab[p] = stab.get(p, 0.0) + (float(v) - birth.get(p, 0.0)) * int(sz)
                cl = ct[ct["cluster_size"] > 1]
                parents = set(cl["parent"].tolist())
                nodes = sorted(stab)
                leaves = [c for c in nodes if c not in parents]
                meta[key][rid]["tree"] = {"clusters_in_tree": len(nodes) - 1, "leaves": len(leaves),
                                          "stability_top": sorted([round(float(stab[c]), 1) for c in nodes if c != min(nodes)], reverse=True)[:20]}
        print(rid, f"umap {tu:.0f} s", {k: (v[rid]["k"], v[rid]["noise_fit"]) for k, v in meta.items()}, flush=True)
    out = {"settings": [f"{m}{s}" for m, s in SETTINGS], "min_samples": MIN_SAMPLES, "meta": meta, "summary": {}}
    w = base.pool_weight
    for key, R in L.items():
        ref, kref = R["ref"]
        others = [r for r in R if r != "ref"]
        def ari(a, b, drop_noise=False):
            (x, kx), (y, ky) = R[a], R[b]
            ok = (x >= 0) & (y >= 0)
            if drop_noise:
                ok &= (x != kx) & (y != ky)
            return float(adjusted_rand_score(x[ok], y[ok]))
        best = []
        for r in others:
            x, kx = R[r]
            ok = x >= 0
            b, _ = C.jaccard_best(ref[ok].astype(int), x[ok].astype(int))
            best.append(b[:kref])                       # leave the noise label out
        best = np.array(best)
        frac = (best >= 0.6).mean(0)
        persist = frac >= 0.8
        M = np.zeros((N, kref + 1)); M[np.arange(N), ref] = 1
        phr = metrics.top_phrases(base, M, k=3, none=kref)
        pairs = [ari(a, b) for a, b in itertools.combinations(list(R), 2)]
        out["summary"][key] = {
            "k_ref": kref, "k_range": [min(v["k"] for v in meta[key].values()), max(v["k"] for v in meta[key].values())],
            "noise_ref_all_w": round(float(w[ref == kref].sum() / w.sum()), 4),
            "noise_fit_mean": round(float(np.mean([v["noise_fit"] for v in meta[key].values()])), 4),
            "ari_ref": {s: round(float(np.mean([ari("ref", r) for r in others if r.startswith(s)])), 4) for s in ("S1", "S2", "S3")},
            "ari_ref_no_noise": {s: round(float(np.mean([ari("ref", r, True) for r in others if r.startswith(s)])), 4) for s in ("S1", "S2", "S3")},
            "ari_pairs_mean": round(float(np.mean(pairs)), 4), "ari_pairs_min": round(float(np.min(pairs)), 4),
            "n_persist80": int(persist.sum()),
            "cover_persist80_w": round(float(w[np.isin(ref, np.where(persist)[0])].sum() / w.sum()), 4),
            "groups": [{"g": g, "n": int((ref == g).sum()), "persist": round(float(frac[g]), 3),
                        "best_mean": round(float(best[:, g].mean()), 3), "phrases": [p["key"] for p in phr[g]]}
                       for g in range(kref)],
        }
    json.dump(out, open(os.path.join(HERE, "explore_hdbscan.json"), "w"), indent=1)
    print("setting  k_ref k_range noise_w  ARIref S1/S2/S3   no-noise S1/S2/S3   pairs mean/min  persist80 cover")
    for key, S in out["summary"].items():
        a, b = S["ari_ref"], S["ari_ref_no_noise"]
        print(f"{key:8} {S['k_ref']:4} {S['k_range']} {S['noise_ref_all_w']:.3f}  {a['S1']:.3f}/{a['S2']:.3f}/{a['S3']:.3f}  "
              f"{b['S1']:.3f}/{b['S2']:.3f}/{b['S3']:.3f}  {S['ari_pairs_mean']:.3f}/{S['ari_pairs_min']:.3f}  "
              f"{S['n_persist80']}/{S['k_ref']} {S['cover_persist80_w']:.3f}")


if __name__ == "__main__":
    main()
