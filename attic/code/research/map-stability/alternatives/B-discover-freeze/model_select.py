"""Step 3b of B: which frozen assignment model reproduces the consensus best? Regions only (and clusters for the
chosen few), 5-fold on the discovery set D of an edition, the same folds as freeze.py.

Two kinds of calibration, because the target is graded:
  ece_hard   the usual: confidence of the top group against how often it is the consensus's hard label
  ece_soft   every (item, group) pair binned by predicted membership p; per bin |mean p - mean consensus share|,
             weighted by the bin's size: does "0.3 in voice agents" mean 30% of fits put it there?

  .venv/bin/python -I .../model_select.py EDITION  -> work/model-select-EDITION.json
"""
import json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, STUDY)
sys.path.insert(0, HERE)
import freeze  # noqa: E402


def ece_soft(P, m, bins=15):
    p, t = P.ravel(), m.ravel()
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, bins - 1)
    e = 0.0
    for b in range(bins):
        s = idx == b
        if s.any():
            e += s.mean() * abs(p[s].mean() - t[s].mean())
    return float(e) * P.shape[1]      # per item: summed over groups (so it is on the scale of a TV)


def score(P, cD, m):
    s = freeze.scores(P, cD, m)
    s["ece_soft"] = round(ece_soft(P, m), 4)
    return s


def main(ed, levels=("region", "cluster")):
    from sklearn.model_selection import StratifiedKFold
    from sklearn.linear_model import LogisticRegression
    import ensemble
    cons = np.load(os.path.join(HERE, "work", f"cons-{ed}.npz"))
    ctx = ensemble.context(ed)
    D = cons["D"]
    raw = ctx.raw()
    X = freeze.featurise(raw, ctx.lens, freeze.lens_means(raw, ctx.lens, D))[D]
    out = {"edition": ed}
    for lv in levels:
        cD, m = cons[f"cD_{lv}"], cons[f"m_{lv}"].astype(np.float64)[D]
        K = m.shape[1]
        n = len(cD)
        skf = list(StratifiedKFold(5, shuffle=True, random_state=0).split(X, cD))
        P, secs = {}, {}
        Cs = (1.0, 8.0, 64.0) if lv == "region" else (8.0,)
        for C in Cs:
            t = time.time()
            Z = np.zeros((n, K))
            for tr, te in skf:
                lr = LogisticRegression(C=C, max_iter=3000, tol=1e-5).fit(X[tr], cD[tr])
                Zt = np.full((len(te), K), -30.0)
                Zt[:, lr.classes_] = X[te] @ lr.coef_.T + lr.intercept_
                Z[te] = Zt
            P[f"lr_hard_C{C:g}"] = freeze.softmax(Z)
            T = freeze.fit_temperature(Z, m)
            P[f"lr_hard_C{C:g}_Tsoft"] = freeze.softmax(Z / T)
            secs[f"lr_hard_C{C:g}"] = round(time.time() - t, 1)
        for k in (10, 15, 30, 60):
            t = time.time()
            Q = np.zeros((n, K))
            for tr, te in skf:
                Q[te] = freeze.knn_predict(X[te], X[tr], m[tr], k=k)
            P[f"knn{k}_soft"] = Q
            Q = np.zeros((n, K))
            for tr, te in skf:
                Q[te] = freeze.knn_predict(X[te], X[tr], np.eye(K)[cD[tr]], k=k)
            P[f"knn{k}_vote"] = Q
            secs[f"knn{k}"] = round(time.time() - t, 1)
        out[lv] = {"n_D": int(n), "secs": secs, "models": {k: score(v, cD, m) for k, v in P.items()}}
        # the consensus itself, scored the same way (its own soft memberships against its hard labels): the ceiling
        out[lv]["consensus_soft_itself"] = score(m, cD, m)
        print(lv, json.dumps(out[lv]["models"], indent=0)[:4000], flush=True)
    json.dump(out, open(os.path.join(HERE, "work", f"model-select-{ed}.json"), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
