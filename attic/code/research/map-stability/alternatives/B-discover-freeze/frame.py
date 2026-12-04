"""Step 3c of B: the frozen frame actually used. A nearest-anchor vote, chosen over logistic regression by
model_select.py (held out on D, regions: top-1 agreement with the consensus 0.905 against 0.78 for the best linear
model; the consensus regions are not linear in the embedding).

A frame (work/frame-EDITION.npz) holds:
  mu        the lens means used for centring, frozen
  A         the anchors: the edition's discovery set D (its capped draw), as frozen unit vectors (float32)
  lab_LV    each anchor's consensus group, per level
  a_LV      a calibration power, fitted held out (5-fold on D) by log loss against the consensus's hard labels
  names_LV  each group's top three phrases (harness top_phrases on the frame's memberships)
Membership of any item x: the 15 anchors most similar to x vote, weighted by cosine similarity; the vote shares v
are calibrated as v^a / sum(v^a), so 0.7 means that held out, such items were in that consensus group about 70%
of the time. It depends only on x and the frozen frame, never on other items, seeds or draws.

  .venv/bin/python -I .../frame.py EDITION [EDITION ...]
"""
import json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, STUDY)
sys.path.insert(0, HERE)
import freeze  # noqa: E402

LEVELS = {"region": 14, "cluster": 64}
K_NN = 10
EPS = 1e-4          # floor before calibration so a group no neighbour voted for keeps a tiny share


def vote(Xq, A, lab, K, k=K_NN, exclude_self=False):
    """lab: anchor groups (ints) for a vote, or anchor membership rows (anchors x K) for a soft average."""
    soft = lab.ndim == 2
    out = np.zeros((len(Xq), K))
    for s in range(0, len(Xq), 1000):
        S = Xq[s:s + 1000] @ A.T
        if exclude_self:
            S[S > 0.99999] = -9
        nn = np.argpartition(-S, k, axis=1)[:, :k]
        w = np.clip(np.take_along_axis(S, nn, 1), 0, None) + 1e-9
        if soft:
            V = (w[:, :, None] * lab[nn]).sum(1)
        else:
            V = np.zeros((len(nn), K))
            np.add.at(V, (np.repeat(np.arange(len(nn)), k), lab[nn].ravel()), w.ravel())
        out[s:s + 1000] = V / V.sum(1, keepdims=True)
    return out


def calibrate(V, a):
    P = (V + EPS) ** a
    return P / P.sum(1, keepdims=True)


def fit_power(V, y):
    """y: hard labels (log loss) or soft target rows (cross-entropy)."""
    from scipy.optimize import minimize_scalar
    T = np.eye(V.shape[1])[y] if y.ndim == 1 else y
    def ll(loga):
        P = calibrate(V, np.exp(loga))
        return -(T * np.log(P)).sum(1).mean()
    return float(np.exp(minimize_scalar(ll, bounds=(-2, 2), method="bounded").x))


def build(ed):
    from sklearn.model_selection import StratifiedKFold
    import ensemble, model_select
    from harness.metrics import top_phrases
    cons = np.load(os.path.join(HERE, "work", f"cons-{ed}.npz"))
    ctx = ensemble.context(ed)
    assert (ctx.keys == cons["keys"]).all()
    D = cons["D"]
    raw = ctx.raw()
    mu = freeze.lens_means(raw, ctx.lens, D)
    X = freeze.featurise(raw, ctx.lens, mu)
    A = X[D].astype(np.float32).astype(np.float64)   # exactly what the saved frame holds
    blob = {"mu_lens": np.array(sorted(mu)), "mu": np.stack([mu[L] for L in sorted(mu)]), "A": A.astype(np.float32),
            "keys_A": ctx.keys[D], "k": np.array(K_NN)}
    rep = {"edition": ed, "n": int(ctx.n), "n_anchors": int(D.sum()), "k": K_NN}
    for lv, K in LEVELS.items():
        t = time.time()
        cD, m = cons[f"cD_{lv}"], cons[f"m_{lv}"].astype(np.float64)
        mD = m[D]
        blob[f"lab_{lv}"], blob[f"soft_{lv}"] = cD.astype(np.int16), mD.astype(np.float32)
        rep[lv] = {"secs": None}
        names = None
        for ro, tgt in (("vote", cD), ("soft", mD)):
            V = np.zeros((len(cD), K))
            for tr, te in StratifiedKFold(5, shuffle=True, random_state=0).split(A, cD):
                V[te] = vote(A[te], A[tr], tgt[tr], K)
            a = fit_power(V, tgt)
            P = calibrate(V, a)
            blob[f"a_{ro}_{lv}"] = np.array(a)
            Pall = calibrate(vote(X, A, tgt, K), a)
            if ro == "soft":
                names = [", ".join(p["key"] for p in g[:3]) for g in top_phrases(ctx, Pall, k=3)]
            rep[lv][ro] = {"power": round(a, 4),
                           "heldout_D_raw": model_select.score(V, cD, mD),
                           "heldout_D_calibrated": model_select.score(P, cD, mD),
                           "outside_D_vs_consensus": model_select.score(Pall[~D], m[~D].argmax(1), m[~D]),
                           "all_rows_vs_consensus": model_select.score(Pall, m.argmax(1), m),
                           "reliability_hard_heldout": reliability(P, cD)}
        blob[f"names_{lv}"] = np.array(names)
        rep[lv]["names"] = names
        rep[lv]["secs"] = round(time.time() - t, 1)
    np.savez_compressed(os.path.join(HERE, "work", f"frame-{ed}.npz"), **blob)
    json.dump(rep, open(os.path.join(HERE, "work", f"frame-{ed}.json"), "w"), indent=1)
    return rep


def reliability(P, y, bins=(0, .3, .5, .7, .9, 1.0001)):
    conf, ok = P.max(1), P.argmax(1) == y
    rows = []
    for a, b in zip(bins[:-1], bins[1:]):
        s = (conf >= a) & (conf < b)
        if s.any():
            rows.append({"conf": f"{a:g}-{min(b, 1):g}", "n": int(s.sum()), "mean_conf": round(float(conf[s].mean()), 3),
                         "share_right": round(float(ok[s].mean()), 3)})
    return rows


def load(ed):
    return np.load(os.path.join(HERE, "work", f"frame-{ed}.npz"))


def apply(fr, raw, lens, level, readout="soft"):
    """Membership of any items under a frozen frame: a function of each item's own vector only.
    readout "soft": the anchors' consensus shares averaged (graded membership); "vote": the anchors' consensus
    groups voted (the probability that the consensus would put the item there)."""
    mu = {L: v for L, v in zip(fr["mu_lens"].tolist(), fr["mu"])}
    X = freeze.featurise(raw, lens, mu)
    lab = fr[f"lab_{level}"].astype(np.int64)
    K = int(lab.max()) + 1
    tgt = lab if readout == "vote" else fr[f"soft_{level}"].astype(np.float64)
    return calibrate(vote(X, fr["A"].astype(np.float64), tgt, K, k=int(fr["k"])), float(fr[f"a_{readout}_{level}"])), X


if __name__ == "__main__":
    for ed in sys.argv[1:]:
        r = build(ed)
        for lv in LEVELS:
            for ro in ("vote", "soft"):
                x = r[lv][ro]
                print(ed, lv, ro, "power", x["power"], "\n raw", x["heldout_D_raw"], "\n cal", x["heldout_D_calibrated"],
                      "\n out", x["outside_D_vs_consensus"], "\n rel", x["reliability_hard_heldout"], flush=True)
            print(r[lv]["names"][:14], flush=True)
