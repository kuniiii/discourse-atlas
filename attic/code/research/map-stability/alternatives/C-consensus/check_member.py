"""Is the cheaper member faithful to the baseline pipeline? Timing and agreement, written to check_member.json.

Compares, on the current corpus and its own draw:
  A  the baseline's own UMAP call (NN-descent, 500 epochs) with my placement
  B  exact kNN, 500 epochs
  C  exact kNN, 200 epochs (the member used in the ensembles), two seeds
against the baseline's saved reference (seed 42) and its saved seed runs (S1), with ARI at 14 and 64.
The baseline's own seed-to-seed ARI is the yardstick: a faithful cheap member should agree with the reference
about as well as another seed of the baseline does.
Also: my 768D placement of unfitted items against the baseline's (UMAP transform + 10D nearest), given the
baseline's reference groups on the fitted items.
"""
import json, os, sys, time
import numpy as np
from sklearn.metrics import adjusted_rand_score as ari

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, STUDY)
sys.path.insert(0, HERE)
from harness import data  # noqa: E402
import member  # noqa: E402

ctx = data.load("now")
fit = ctx.default_fit()
runs = os.path.join(STUDY, "results", "runs", "baseline")
B = {r: np.load(os.path.join(runs, r + ".npz")) for r in ("ref", "S1-seed1", "S1-seed2", "S1-seed3")}
for r, z in B.items():
    assert (z["keys"] == ctx.keys).all()
lab = {r: {14: z["M_region"].argmax(1), 64: z["M_cluster"].argmax(1)} for r, z in B.items()}
out = {"n": int(ctx.n), "n_fit": int(len(fit)), "variants": {}}
fitm = np.zeros(ctx.n, bool); fitm[fit] = True
# yardstick: baseline seeds against the reference, all items and fitted items
out["baseline_seed_ari"] = {str(k): {"all": [round(ari(lab["ref"][k], lab[r][k]), 4) for r in ("S1-seed1", "S1-seed2", "S1-seed3")],
                                     "fit": [round(ari(lab["ref"][k][fitm], lab[r][k][fitm]), 4) for r in ("S1-seed1", "S1-seed2", "S1-seed3")]}
                            for k in (14, 64)}
# placement check: baseline reference groups on fitted items, my placement for the rest
E = ctx.embedding(fitm).astype(np.float32)
others = np.where(~fitm)[0]
others_nt = others[ctx.twin[others] < 0]
near = member.nearest_fitted(E, fit, others_nt, 10)
pl = {}
for k in (14, 64):
    mine = member.majority(lab["ref"][k][fit][near])
    pl[str(k)] = {"agree_unfitted": round(float((mine == lab["ref"][k][others_nt]).mean()), 4),
                  "n_unfitted_not_twin": int(len(others_nt))}
    full = lab["ref"][k].copy(); full[others_nt] = mine
    pl[str(k)]["ari_all_items"] = round(ari(lab["ref"][k], full), 4)
out["placement_check"] = pl
print(json.dumps(out, indent=1), flush=True)
KS = [14, 64]
variants = [("A_baseline_umap", dict(epochs=None, precomputed=False), 1001),
            ("B_exactknn_500", dict(epochs=500, precomputed=True), 1001),
            ("C_exactknn_200", dict(epochs=200, precomputed=True), 1001),
            ("C_exactknn_200_seed2", dict(epochs=200, precomputed=True), 1002)]
for name, kw, seed in variants:
    t = time.time()
    L = member.fit_member(ctx, fit, seed, ks=KS, **kw)
    secs = time.time() - t
    v = {"secs": round(secs, 1), "seed": seed}
    for a, k in enumerate(KS):
        v[str(k)] = {"ari_vs_ref_all": round(ari(lab["ref"][k], L[a]), 4),
                     "ari_vs_ref_fit": round(ari(lab["ref"][k][fitm], L[a][fitm]), 4),
                     "ari_vs_S1": [round(ari(lab[r][k], L[a]), 4) for r in ("S1-seed1", "S1-seed2", "S1-seed3")]}
    out["variants"][name] = v
    np.save(os.path.join(HERE, "cache", f"check-{name}.npy"), L)
    print(name, json.dumps(v), flush=True)
json.dump(out, open(os.path.join(HERE, "check_member.json"), "w"), indent=1)
