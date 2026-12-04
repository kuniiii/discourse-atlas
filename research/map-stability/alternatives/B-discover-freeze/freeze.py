"""Step 3 of B: freeze an edition. Train a fixed assignment model on the consensus, check it held out, save the frame.

The frame (work/frozen-EDITION.npz) is everything needed to place any item, now or later, from its own one-line
vector alone: the lens means used for centring (frozen), and per level the model's weights, bias and temperature,
plus the group names (top phrases of the consensus). Membership = softmax((W x + b) / T) with x = the item's raw
bge-base vector minus its lens mean, normalised. It never depends on other items, seeds or draws.

Models compared held out (5-fold on the discovery set D, stratified by consensus group):
  lr_soft   multinomial logistic regression on soft targets (the consensus memberships), then a temperature
  lr_hard   the same on the consensus's hard labels
  centroid  cosine to each group's centroid, softmax with a fitted temperature
  knn       the mean consensus membership of the 15 nearest anchors (similarity-weighted), anchors frozen

  .venv/bin/python -I .../freeze.py EDITION [--eval]
"""
import json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, STUDY)
sys.path.insert(0, HERE)
LEVELS = {"region": 14, "cluster": 64}
LENSES = ("news", "podcasts", "research", "talks", "yc")


def lens_means(raw, lens, fit):
    E = raw.astype(np.float64)
    return {L: E[(lens == L) & fit].mean(0) for L in sorted(set(lens))}


def featurise(raw, lens, mu):
    """Exactly the arithmetic of ctx.embedding(fit), with the lens means frozen."""
    E = raw.astype(np.float64)
    for L in sorted(set(lens)):
        E[lens == L] -= mu[L]
    E /= np.linalg.norm(E, axis=1, keepdims=True)
    return E


def softmax(z):
    z = z - z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


def fit_lr(X, y=None, m=None, C=8.0):
    """Multinomial LR; soft targets m (rows x K) by weighted replication: CE(m, p) = sum_g m_g log p_g."""
    from sklearn.linear_model import LogisticRegression
    if m is not None:
        K = m.shape[1]
        r, g = np.where(m >= 0.01)
        w = m[r, g]
        Xr, yr = X[r], g
        lr = LogisticRegression(C=C, max_iter=3000, tol=1e-5)
        lr.fit(Xr, yr, sample_weight=w * len(X) / w.sum())
    else:
        K = int(y.max()) + 1
        lr = LogisticRegression(C=C, max_iter=3000, tol=1e-5)
        lr.fit(X, y)
    W = np.zeros((K, X.shape[1])); b = np.full(K, -30.0)
    W[lr.classes_] = lr.coef_; b[lr.classes_] = lr.intercept_
    return W, b


def fit_temperature(Z, target):
    """T minimising cross-entropy of softmax(Z / T) against target rows (soft or one-hot)."""
    from scipy.optimize import minimize_scalar
    def ce(logT):
        P = softmax(Z / np.exp(logT))
        return -(target * np.log(np.clip(P, 1e-12, 1))).sum(1).mean()
    r = minimize_scalar(ce, bounds=(-3, 3), method="bounded")
    return float(np.exp(r.x))


def ece(P, y, bins=15):
    conf, pred = P.max(1), P.argmax(1)
    ok = pred == y
    e = 0.0
    edges = np.linspace(0, 1, bins + 1)
    for a, b in zip(edges[:-1], edges[1:]):
        s = (conf > a) & (conf <= b)
        if s.any():
            e += s.mean() * abs(ok[s].mean() - conf[s].mean())
    return float(e)


def scores(P, cD, m):
    """Held-out numbers against the consensus: top-1 accuracy, soft TV, log loss, ECE, unclear share."""
    return {"acc": round(float((P.argmax(1) == cD).mean()), 4),
            "acc_vs_soft_top1": round(float((P.argmax(1) == m.argmax(1)).mean()), 4),
            "tv_vs_consensus": round(float(0.5 * np.abs(P - m).sum(1).mean()), 4),
            "logloss": round(float(-np.log(np.clip(P[np.arange(len(cD)), cD], 1e-12, 1)).mean()), 4),
            "ece": round(ece(P, cD), 4),
            "top_median": round(float(np.median(P.max(1))), 3),
            "unclear": round(float((P.max(1) < 0.5).mean()), 4)}


def knn_predict(Xq, Xa, ma, k=15, exclude_self=False):
    out = np.zeros((len(Xq), ma.shape[1]))
    for a in range(0, len(Xq), 1000):
        S = Xq[a:a + 1000] @ Xa.T
        if exclude_self:
            S[S > 0.99999] = -9
        nn = np.argpartition(-S, k, axis=1)[:, :k]
        w = np.clip(np.take_along_axis(S, nn, 1), 0, None) + 1e-9
        out[a:a + 1000] = (w[:, :, None] * ma[nn]).sum(1) / w.sum(1, keepdims=True)
    return out


def centroid_fit(X, y, K):
    Cn = np.stack([X[y == g].mean(0) for g in range(K)])
    return Cn / np.linalg.norm(Cn, axis=1, keepdims=True)


def evaluate(X, cD, mD, Xo, mo, K, C=8.0, folds=5, seed=0):
    """5-fold on D; then the model trained on all of D scored on the rows outside D (Xo, mo)."""
    from sklearn.model_selection import StratifiedKFold
    n = len(cD)
    oof = {k: np.zeros((n, K)) for k in ("lr_soft", "lr_hard", "centroid_cos", "knn")}
    Zs, Zh = np.zeros((n, K)), np.zeros((n, K))
    skf = StratifiedKFold(folds, shuffle=True, random_state=seed)
    for tr, te in skf.split(X, cD):
        W, b = fit_lr(X[tr], m=mD[tr], C=C); Zs[te] = X[te] @ W.T + b
        W, b = fit_lr(X[tr], y=cD[tr], C=C); Zh[te] = X[te] @ W.T + b
        Cn = centroid_fit(X[tr], cD[tr], K); oof["centroid_cos"][te] = X[te] @ Cn.T
        oof["knn"][te] = knn_predict(X[te], X[tr], mD[tr])
    # temperatures fitted on the out-of-fold logits, against the soft consensus (the graded target)
    T = {"lr_soft": fit_temperature(Zs, mD), "lr_hard": fit_temperature(Zh, mD), "centroid": fit_temperature(oof["centroid_cos"], mD)}
    res = {"C": C, "T": {k: round(v, 4) for k, v in T.items()}}
    P = {"lr_soft_T1": softmax(Zs), "lr_soft": softmax(Zs / T["lr_soft"]), "lr_hard_T1": softmax(Zh),
         "lr_hard": softmax(Zh / T["lr_hard"]), "centroid": softmax(oof["centroid_cos"] / T["centroid"]), "knn": oof["knn"]}
    res["heldout_D"] = {k: scores(v, cD, mD) for k, v in P.items()}
    # outside D: train on all of D
    if Xo is not None and len(Xo):
        co = mo.argmax(1)
        W, b = fit_lr(X, m=mD, C=C)
        Wh, bh = fit_lr(X, y=cD, C=C)
        Cn = centroid_fit(X, cD, K)
        Po = {"lr_soft": softmax((Xo @ W.T + b) / T["lr_soft"]), "lr_hard": softmax((Xo @ Wh.T + bh) / T["lr_hard"]),
              "centroid": softmax((Xo @ Cn.T) / T["centroid"]), "knn": knn_predict(Xo, X, mD)}
        res["outside_D"] = {k: scores(v, co, mo) for k, v in Po.items()}
        res["outside_D"]["n"] = int(len(Xo))
    return res, T


def labels_for(ctx, m, n=3):
    from harness.metrics import top_phrases
    ph = top_phrases(ctx, m, k=n)
    return [", ".join(p["key"] for p in g[:n]) for g in ph]


def freeze(ed, C=8.0, do_eval=True):
    import ensemble
    from harness import data
    cons = np.load(os.path.join(HERE, "work", f"cons-{ed}.npz"))
    ctx = ensemble.context(ed)
    assert (ctx.keys == cons["keys"]).all()
    D = cons["D"]
    assert (D == ctx.in_fit).all()
    raw = ctx.raw()
    mu = lens_means(raw, ctx.lens, D)
    X = featurise(raw, ctx.lens, mu)
    blob = {"mu_lens": np.array(sorted(mu)), "mu": np.stack([mu[L] for L in sorted(mu)]), "C": C}
    report = {"edition": ed, "n": int(ctx.n), "n_D": int(D.sum())}
    # sanity: frozen featuriser equals the canonical space
    report["featuriser_max_abs_diff_vs_ctx_emb"] = float(np.abs(X - ctx.embedding(ctx.in_fit)).max())
    for lv, K in LEVELS.items():
        cD, m = cons[f"cD_{lv}"], cons[f"m_{lv}"].astype(np.float64)
        Xd, md = X[D], m[D]
        t = time.time()
        if do_eval:
            ev, T = evaluate(Xd, cD, md, X[~D], m[~D], K, C=C)
        else:
            ev, T = {}, None
        W, b = fit_lr(Xd, m=md, C=C)
        if T is None:
            T = {"lr_soft": fit_temperature(Xd @ W.T + b, md)}
        blob[f"W_{lv}"], blob[f"b_{lv}"], blob[f"T_{lv}"] = W.astype(np.float32), b.astype(np.float32), np.array(T["lr_soft"])
        P = softmax((X @ W.T + b) / T["lr_soft"])
        lab = labels_for(ctx, P)
        blob[f"labels_{lv}"] = np.array(lab)
        ev["train_secs"] = round(time.time() - t, 1)
        ev["labels"] = lab
        # in-sample agreement of the frozen model with the consensus, all rows
        ev["all_rows_vs_consensus"] = scores(P, m.argmax(1), m)
        report[lv] = ev
    blob["keys"] = ctx.keys
    if ed == "now-a":
        # frozen positions: the edition's fitted items keep the layout of corpus/map.json (the baseline's reference
        # run reproduces it exactly); every other item is placed from them (method_B.positions)
        ref = np.load(os.path.join(STUDY, "results", "runs", "baseline", "ref.npz"))
        assert (ref["keys"] == ctx.keys).all()
        np.savez_compressed(os.path.join(HERE, "work", f"anchors-{ed}.npz"), X=X[D].astype(np.float32),
                            xy=ref["xy_region"][D], keys=ctx.keys[D])
    np.savez_compressed(os.path.join(HERE, "work", f"frozen-{ed}.npz"), **blob)
    json.dump(report, open(os.path.join(HERE, "work", f"frozen-{ed}.json"), "w"), indent=1)
    return report


def apply(frozen, raw, lens, level):
    """Membership of any items under a frozen edition: a function of each item's own vector only."""
    mu = {L: v for L, v in zip(frozen["mu_lens"].tolist(), frozen["mu"])}
    X = featurise(raw, lens, mu)
    return softmax((X @ frozen[f"W_{level}"].T.astype(np.float64) + frozen[f"b_{level}"]) / float(frozen[f"T_{level}"])), X


if __name__ == "__main__":
    ed = sys.argv[1]
    C = float(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].startswith("-") else 8.0
    rep = freeze(ed, C=C, do_eval="--no-eval" not in sys.argv)
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk != "labels"}) for k, v in rep.items()}, indent=1))
