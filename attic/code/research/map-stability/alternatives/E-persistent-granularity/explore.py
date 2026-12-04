"""Step 1 of alternative E: which granularity does the data support?

Louvain on the kNN graph of the fitted items across a range of resolutions, refitted under perturbation:
  ref   seed 42, the corpus's draw
  S1    Louvain seeds 1, 2, 3 (same graph)
  S2    five other capped draws of arXiv and HN (the harness's d1..d3 plus d4, d5)
  S3    three 90% samples of all items (the harness's samples: numpy seeds 101..103)
Every item gets a hard label per run (fitted items their community, others their 15 nearest fitted items' weighted
majority, a preprint its venue paper's group). Per resolution: k, ARI against the reference and between every pair
of runs, and each reference group's best Jaccard partner in every run (persistence).

  OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 nice -n 10 .venv/bin/python -I \
      research/map-stability/alternatives/E-persistent-granularity/explore.py [--graphs cos,fuzzy]

Labels per graph and run are checkpointed in work/explore/; numbers go to explore-GRAPHS.json next to this file.
"""
import argparse, itertools, json, os, sys, time
import numpy as np
from sklearn.metrics import adjusted_rand_score

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))        # research/map-stability
sys.path.insert(0, HERE)
from harness import data, metrics  # noqa: E402
import common as C  # noqa: E402

GAMMAS = [0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.7, 0.85, 1.0, 1.2, 1.5, 2.0, 3.0, 4.5]
WORK = os.path.join(HERE, "work", "explore")


def runs_plan():
    p = [("ref", {"seed": 42})]
    p += [(f"S1-seed{s}", {"seed": s}) for s in (1, 2, 3)]
    p += [(f"S2-draw{d}", {"seed": 42, "draw": f"d{d}"}) for d in (1, 2, 3, 4, 5)]
    p += [(f"S3-sample{r}", {"seed": 42, "sample": r}) for r in (1, 2, 3)]
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--graphs", default="cos,fuzzy")
    a = ap.parse_args()
    graphs = a.graphs.split(",")
    base = data.load("now")
    N = base.n
    labels = {g: {} for g in graphs}                    # graph -> run -> gamma -> labels over base rows (-1 absent)
    ks, secs = {}, {}
    os.makedirs(WORK, exist_ok=True)
    for rid, how in runs_plan():
        todo = [g for g in graphs if not os.path.exists(os.path.join(WORK, f"{g}-{rid}.npz"))]
        if todo:                                         # checkpoint per graph and run: a crash loses one run only
            ctx = base
            if "sample" in how:
                rng = np.random.default_rng(100 + how["sample"])
                ctx = base.subset(np.sort(rng.choice(base.n, int(round(0.9 * base.n)), replace=False)))
            fit = ctx.redraw(how["draw"]) if "draw" in how else ctx.default_fit()
            E = ctx.embedding(fit)
            P = C.Placer(E, fit, ctx.twin)
            for gname in todo:
                t = time.time()
                G = C.build_graph(E[fit], gname)
                blob = {}
                for gamma in GAMMAS:
                    lf = C.louvain(G, gamma, how["seed"])
                    lab, _ = P.hard(lf)
                    full = np.full(N, -1, dtype=np.int16)
                    full[ctx.rows] = lab
                    blob[f"lab|{gamma}"] = full
                    blob[f"k|{gamma}"] = np.array(int(lf.max() + 1))
                blob["secs"] = np.array(time.time() - t)
                np.savez_compressed(os.path.join(WORK, f"{gname}-{rid}.npz"), **blob)
                del G
            del ctx, E, P
        for gname in graphs:
            z = np.load(os.path.join(WORK, f"{gname}-{rid}.npz"))
            for gamma in GAMMAS:
                labels[gname].setdefault(rid, {})[gamma] = z[f"lab|{gamma}"]
                ks.setdefault(gname, {}).setdefault(str(gamma), {})[rid] = int(z[f"k|{gamma}"])
            secs[f"{gname}/{rid}"] = round(float(z["secs"]), 1)
            print(rid, gname, secs[f"{gname}/{rid}"], "s", [ks[gname][str(g)][rid] for g in GAMMAS], flush=True)
    out = {"gammas": GAMMAS, "runs": [r for r, _ in runs_plan()], "seconds": secs, "graphs": {}}
    for gname in graphs:
        out["graphs"][gname] = summarise(labels[gname], ks[gname], base)
    json.dump(out, open(os.path.join(HERE, f"explore-{a.graphs.replace(',', '-')}.json"), "w"), indent=1)
    for gname, S in out["graphs"].items():
        print(f"\n== {gname}")
        print("gamma  k_ref  k_range  ARIref S1/S2/S3   pairARI mean/min  jac06  persist80 cover80")
        for r in S:
            print(f"{r['gamma']:5}  {r['k_ref']:4}  {r['k_min']}-{r['k_max']}  "
                  f"{r['ari_ref']['S1']:.3f}/{r['ari_ref']['S2']:.3f}/{r['ari_ref']['S3']:.3f}   "
                  f"{r['ari_pairs_mean']:.3f}/{r['ari_pairs_min']:.3f}  {r['jac06_mean']:.3f}  "
                  f"{r['n_persist80']}/{r['k_ref']}  {r['cover_persist80']:.3f}")


def pair_ari(x, y):
    ok = (x >= 0) & (y >= 0)
    return float(adjusted_rand_score(x[ok], y[ok]))


def summarise(L, ks, ctx):
    rows = []
    runs = list(L)
    others = [r for r in runs if r != "ref"]
    for gamma in GAMMAS:
        ref = L["ref"][gamma]
        by_suite = {"S1": [], "S2": [], "S3": []}
        best = []                                        # per other run: best Jaccard of each ref group
        for r in others:
            x = L[r][gamma]
            ok = x >= 0
            by_suite[r[:2]].append(pair_ari(ref, x))
            b, _ = C.jaccard_best(ref[ok].astype(int), x[ok].astype(int))
            best.append(b)
        best = np.array(best)                            # runs x ref groups
        pairs = [pair_ari(L[a][gamma], L[b][gamma]) for a, b in itertools.combinations(runs, 2)]
        kref = int(ref.max() + 1)
        frac = (best >= 0.6).mean(0)                     # share of runs in which each ref group keeps a partner
        persist = frac >= 0.8
        w = ctx.pool_weight
        cover = float(w[np.isin(ref, np.where(persist)[0])].sum() / w.sum())
        M = np.zeros((len(ref), kref)); M[np.arange(len(ref)), ref] = 1
        phr = metrics.top_phrases(ctx, M, k=3)
        rows.append({
            "gamma": gamma, "k_ref": kref,
            "k_min": int(min(ks[str(gamma)].values())), "k_max": int(max(ks[str(gamma)].values())),
            "ari_ref": {s: round(float(np.mean(v)), 4) for s, v in by_suite.items()},
            "ari_ref_runs": {r: round(pair_ari(ref, L[r][gamma]), 4) for r in others},
            "ari_pairs_mean": round(float(np.mean(pairs)), 4), "ari_pairs_min": round(float(np.min(pairs)), 4),
            "ari_pairs_median": round(float(np.median(pairs)), 4),
            "jac06_mean": round(float((best >= 0.6).mean()), 4),
            "n_persist80": int(persist.sum()), "cover_persist80": round(cover, 4),
            "groups": [{"g": g, "n": int((ref == g).sum()), "persist": round(float(frac[g]), 3),
                        "best_mean": round(float(best[:, g].mean()), 3), "best_min": round(float(best[:, g].min()), 3),
                        "phrases": [p["key"] for p in phr[g]]} for g in range(kref)],
        })
    return rows


if __name__ == "__main__":
    main()
