"""The free twin: each item's similarity to each region description, softmax with a temperature fitted to Jev.

membership(i) = softmax([cos(e_i, d_1) .. cos(e_i, d_14), tau] / T)
e_i  the item's bge-base-en-v1.5 vector: "short" = the corpus's one line (ctx.raw()), "text" = the text Jev sees
d_g  the region's "name: description" vector, with or without BGE's query instruction
tau  a fixed "none" level on the cosine scale (the "none" description itself is not embedded: "none of these" has no
     meaning as a point in the space)
T, tau are fitted once to Jev's probabilities (cross-entropy, soft targets) on the sample items that are not judge
items, then frozen with the codebook. Variant "bias" also fits one offset per region (15 more numbers).
Also tested: "distil", a softmax regression on the item vector trained on Jev's answers (Jev once on a sample, then
free), with 5-fold cross-validation.

  python twin.py fit      -> out/twin-params.json, out/twin-eval.json
"""
import json, os, sys
import numpy as np
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_items, item_text, text_hash, jpath, K, SHORT  # noqa: E402
import jevstats as js  # noqa: E402

OUT_PARAMS = jpath("twin-params.json")


def softmax(Z):
    Z = Z - Z.max(1, keepdims=True)
    E = np.exp(Z)
    return E / E.sum(1, keepdims=True)


def member(C, T, tau, bias=None):
    """C: n x 14 cosines -> n x 15 memberships (none last)."""
    Z = np.column_stack([C, np.full(len(C), tau)]) / T
    if bias is not None:
        Z = Z + bias
    return softmax(Z)


def fit_params(C, P, with_bias=False):
    def unpack(x):
        return np.exp(x[0]), x[1], (np.concatenate([x[2:], [0.0]]) if with_bias else None)

    def loss(x):
        T, tau, b = unpack(x)
        Q = member(C, T, tau, b)
        l = -(P * np.log(Q + 1e-12)).sum(1).mean()
        return l + (1e-3 * (x[2:] ** 2).sum() if with_bias else 0)
    x0 = np.array([np.log(0.02), float(np.quantile(C.max(1), 0.02))] + ([0.0] * 14 if with_bias else []))
    r = minimize(loss, x0, method="L-BFGS-B")
    T, tau, b = unpack(r.x)
    return {"T": float(T), "tau": float(tau), "bias": (b.tolist() if b is not None else None), "loss": float(r.fun)}


def distil_cv(E, P, keys, folds=5, l2s=(1e-2, 3e-2, 1e-1, 3e-1), seed=0):
    """Softmax regression on standardised vectors with Jev's soft targets; out-of-fold memberships. The penalty is
    picked by out-of-fold cross-entropy (so the reported numbers are slightly optimistic: one choice of three)."""
    n, d = E.shape
    rng = np.random.default_rng(seed)
    fold = rng.integers(0, folds, n)
    best = None
    for l2 in l2s:
        Q = np.zeros_like(P)
        for f in range(folds):
            tr, te = fold != f, fold == f
            mu, sd = E[tr].mean(0), E[tr].std(0) + 1e-6
            W = train_softmax((E[tr] - mu) / sd, P[tr], l2)
            Q[te] = softmax(np.column_stack([(E[te] - mu) / sd, np.ones(te.sum())]) @ W)
        ce = float(-(P * np.log(Q + 1e-12)).sum(1).mean())
        print(f"  distil l2={l2} out-of-fold CE {ce:.3f} top1 vs Jev {(Q.argmax(1) == P.argmax(1)).mean():.3f}", flush=True)
        if best is None or ce < best[0]:
            best = (ce, l2, Q)
    return best[2]


def train_softmax(E, P, l2=1e-2):
    X = np.column_stack([E, np.ones(len(E))])
    k = P.shape[1]

    def f(w):
        W = w.reshape(X.shape[1], k)
        Q = softmax(X @ W)
        l = -(P * np.log(Q + 1e-12)).sum(1).mean() + l2 * (W[:-1] ** 2).sum()
        g = X.T @ (Q - P) / len(X)
        g[:-1] += 2 * l2 * W[:-1]
        return l, g.ravel()
    r = minimize(f, np.zeros(X.shape[1] * k), jac=True, method="L-BFGS-B", options={"maxiter": 500})
    return r.x.reshape(X.shape[1], k)


def short_vectors(keys, version="now"):
    from harness import data
    ctx = data.load(version)
    row = {k: i for i, k in enumerate(ctx.keys)}
    R = ctx.raw()
    E = np.array([R[row[k]] for k in keys], dtype=np.float64)
    return E / np.linalg.norm(E, axis=1, keepdims=True)


def text_vectors(keys, version="now", which="sample"):
    z = np.load(jpath(f"emb-text-{which}.npz"))
    pos = {h: i for i, h in enumerate(z["hashes"].tolist())}
    E = z["E"]                      # read once: z["E"] inside the loop re-reads the array and each row view keeps a copy
    items = js.NOW if version == "now" else js.OLD
    return np.array([E[pos[text_hash(item_text(items[k]))]] for k in keys], dtype=np.float64)


def eval_block(Q, keys, Pjev, J, JK):
    top_q, top_j = Q.argmax(1), Pjev.argmax(1)
    from sklearn.metrics import adjusted_rand_score
    jk = [keys.index(k) for k in JK]
    out = {"vs_jev_top1_same": round(float((top_q == top_j).mean()), 4),
           "vs_jev_ari": round(float(adjusted_rand_score(top_j, top_q)), 4),
           "vs_jev_tv": round(float(0.5 * np.abs(Q - Pjev).sum(1).mean()), 4)}
    out["judge"] = js.vs_judge(Q[jk], JK, J)
    p = np.sort(Q, 1)[:, ::-1]
    out["shape"] = {"top_ge_0.9": round(float((p[:, 0] >= 0.9).mean()), 4), "top_lt_0.5": round(float((p[:, 0] < 0.5).mean()), 4),
                    "second_ge_0.2": round(float((p[:, 1] >= 0.2).mean()), 4), "none_top": round(float((top_q == K).mean()), 4),
                    "none_mass": round(float(Q[:, K].mean()), 4)}
    return out


def fit():
    S = js.S
    st = js.store("main")
    keys = S["main"]
    P = js.matrix(keys, st)
    J = js.judge()
    JK = S["judge"]
    train = np.array([k not in set(JK) for k in keys])
    D = np.load(jpath("emb-desc.npz"))
    vecs = {"short": short_vectors(keys)}
    if os.path.exists(jpath("emb-text-sample.npz")):
        vecs["text"] = text_vectors(keys)
    res, params = {}, {}
    for vname, E in vecs.items():
        for dname in ("plain", "instr"):
            Dm = D[f"main_{dname}"][:K].astype(np.float64)
            C = E @ Dm.T
            for bias in (False, True):
                tag = f"{vname}-{dname}" + ("-bias" if bias else "")
                pr = fit_params(C[train], P[train], with_bias=bias)
                Q = member(C, pr["T"], pr["tau"], None if pr["bias"] is None else np.array(pr["bias"]))
                r = eval_block(Q, keys, P, J, JK)
                # held-out agreement with Jev (items not used in the fit = the judge items)
                r["vs_jev_top1_same_heldout"] = round(float((Q[~train].argmax(1) == P[~train].argmax(1)).mean()), 4)
                # wording: the paraphrased descriptions with the same T, tau (and bias)
                Cp = E @ D[f"para_{dname}"][:K].astype(np.float64).T
                Qp = member(Cp, pr["T"], pr["tau"], None if pr["bias"] is None else np.array(pr["bias"]))
                r["paraphrase_top1_same"] = round(float((Qp.argmax(1) == Q.argmax(1)).mean()), 4)
                r["paraphrase_tv"] = round(float(0.5 * np.abs(Qp - Q).sum(1).mean()), 4)
                r["params"] = {k: (round(v, 5) if isinstance(v, float) else v) for k, v in pr.items()}
                res[tag], params[tag] = r, pr
                print(tag, "T", round(pr["T"], 4), "tau", round(pr["tau"], 3), "jev", r["vs_jev_top1_same"], "heldout", r["vs_jev_top1_same_heldout"],
                      "tv", r["vs_jev_tv"], "judge in-set", r["judge"]["top1_in_judge_set"], "first", r["judge"]["top1_is_judge_first"],
                      "para same", r["paraphrase_top1_same"], "none", r["shape"]["none_top"], flush=True)
        Q = distil_cv(E, P, keys)
        r = eval_block(Q, keys, P, J, JK)
        res[f"{vname}-distil"] = r
        print(f"{vname}-distil (5-fold, out of fold)", "jev", r["vs_jev_top1_same"], "tv", r["vs_jev_tv"], "judge", r["judge"], flush=True)
    json.dump(res, open(jpath("twin-eval.json"), "w"), indent=1)
    json.dump(params, open(OUT_PARAMS, "w"), indent=1)


if __name__ == "__main__":
    fit()
