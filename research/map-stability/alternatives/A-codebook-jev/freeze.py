"""Freeze edition 1 of the codebook frame: everything needed to place any item, now or later, without looking at any
other item. Writes out/edition.npz and out/edition.json.

  python freeze.py

What is frozen (all fitted on Jev's answers for the sample items that are not judge items, so the judge stays held out):
  D, T, tau, bias   the cosine twin: description vectors (main wording, BGE query instruction) and a softmax with a
                    temperature, a "none" level and one offset per region, fitted to Jev's probabilities (twin.py)
  W, wmu, wsd       the distilled twin: softmax regression on the item's one-line bge-base vector, trained on Jev's
                    probabilities (l2 0.03, picked by 5-fold cross-validation in twin.py)
  anchors           one 2D point per region and one for "none": classical MDS of the regions' soft co-membership in
                    Jev's answers on the stratified sample (weighted to the corpus), so regions that share items sit close
  mu_g, P_g, s      local spread: per region, the weighted mean and first two principal directions of its members'
                    vectors (bge-base one line, membership from the cosine twin with Jev where asked), one scale

make_edition(train_keys, ...) is also used by edition_refit.py to measure how much a re-made edition moves.
"""
import collections, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import jpath, K, SHORT, names  # noqa: E402
import jevstats as js  # noqa: E402
import twin as tw  # noqa: E402

L2 = 0.03


def sample_weights(keys):
    """Corpus weight of each stratified-sample item: stratum size / stratum sample size x pool weight."""
    from harness import data
    m = json.load(open(os.path.join(data.ROOT, "corpus", "map.json")))
    reg = {r["id"]: r["region"] for r in m["items"]}
    now = js.NOW
    strat = js.S["main"][:1500]
    works = [k for k, r in now.items() if not r.get("twin_of")]
    sk = lambda k: (now[k]["_stream"], reg[now[k]["id"]])  # noqa: E731
    N = collections.Counter(sk(k) for k in works)
    n = collections.Counter(sk(k) for k in strat)
    return np.array([N[sk(k)] / n[sk(k)] * (now[k]["pool_weight"] or 0) for k in keys])


def mds2(Dm):
    n = len(Dm)
    Jc = np.eye(n) - 1 / n
    B = -0.5 * Jc @ (Dm ** 2) @ Jc
    w, V = np.linalg.eigh(B)
    o = np.argsort(-w)[:2]
    X = V[:, o] * np.sqrt(np.maximum(w[o], 0))
    return X * np.sign(X[np.abs(X).argmax(0), [0, 1]])   # sign fixed by the largest coordinate


def anchors_from(M, w):
    C = (M * w[:, None]).T @ M                       # soft co-membership, corpus-weighted
    A = C / np.sqrt(np.outer(np.diag(C), np.diag(C)))
    Dm = 1 - np.clip(A, 0, 1) ** (1 / 3)             # the cube root stretches small affinities so neighbours sit closer
    np.fill_diagonal(Dm, 0)
    X = mds2(Dm)
    return X / np.abs(X).max(), A


def twin_member(E, ed):
    return tw.member(E @ ed["D"].T, float(ed["T"]), float(ed["tau"]), ed["bias"])


def distil_member(E, ed):
    X = np.column_stack([(E - ed["wmu"]) / ed["wsd"], np.ones(len(E))])
    return tw.softmax(X @ ed["W"])


def spread(ed, E, M, pw):
    """Per-region mean and first two principal directions (sign fixed by the largest loading), and one scale."""
    k = M.shape[1]
    mu = np.zeros((k, E.shape[1])); P = np.zeros((k, 2, E.shape[1]))
    ww = M * pw[:, None]
    for g in range(k):
        a = ww[:, g]
        mu[g] = (a[:, None] * E).sum(0) / a.sum()
        X = (E - mu[g]) * np.sqrt(a)[:, None]
        _, _, Vt = np.linalg.svd(X[a > 1e-3], full_matrices=False)
        V = Vt[:2]
        P[g] = V * np.sign(V[np.arange(2), np.abs(V).argmax(1)])[:, None]
    top = M.argmax(1)
    off = np.einsum("nij,nj->ni", P[top], E - mu[top])
    da = np.sqrt(((ed["anchors"][:, None] - ed["anchors"][None]) ** 2).sum(-1)); np.fill_diagonal(da, np.inf)
    s = 0.3 * float(np.median(da.min(1))) / float(np.quantile(np.linalg.norm(off, axis=1), 0.9))
    return mu, P, s


def make_edition(train_keys, wording="main", desc="instr", ctx=None, jev_fill=True):
    """An edition fitted on Jev's answers for train_keys (keys may repeat: a bootstrap)."""
    from harness import data
    import method as meth
    st = js.store("main")
    P = js.matrix(train_keys, st)
    E = tw.short_vectors(train_keys)
    Dall = np.load(jpath("emb-desc.npz"))
    ed = {"D": Dall[f"{wording}_{desc}"][:K].astype(np.float64)}
    pr = tw.fit_params(E @ ed["D"].T, P, with_bias=True)
    ed.update(T=pr["T"], tau=pr["tau"], bias=np.array(pr["bias"]))
    ed["wmu"], ed["wsd"] = E.mean(0), E.std(0) + 1e-6
    ed["W"] = tw.train_softmax((E - ed["wmu"]) / ed["wsd"], P, L2)
    strat = set(js.S["main"][:1500])
    sk = [k for k in train_keys if k in strat]
    ed["anchors"], A = anchors_from(js.matrix(sk, st), sample_weights(sk))
    ctx = ctx or data.load("now")
    Ec = ctx.raw().astype(np.float64)
    Ec /= np.linalg.norm(Ec, axis=1, keepdims=True)
    Mall = twin_member(Ec, ed)
    if jev_fill:
        Mall = meth.fill_jev(Mall, ctx)
    ed["mu"], ed["P"], ed["s"] = spread(ed, Ec, Mall, ctx.pool_weight)
    return ed, A, pr


def main():
    S = js.S
    jk = set(S["judge"])
    train = [k for k in S["main"] if k not in jk]
    ed, A, pr = make_edition(train)
    np.savez(jpath("edition.npz"), **ed)
    strat = S["main"][:1500]
    M = js.matrix(strat, js.store("main"))
    w = sample_weights(strat)
    info = {"edition": 1, "codebook": "main", "descriptions": "main wording with BGE's query instruction",
            "trained_on": f"{len(train)} sample items (sample.main minus the 150 judge items)",
            "T": pr["T"], "tau": pr["tau"], "distil_l2": L2, "names": names("main"),
            "anchors": {SHORT[g]: [round(float(x), 3) for x in ed["anchors"][g]] for g in range(K + 1)},
            "scale": ed["s"],
            "affinity_top3": {SHORT[g]: {SHORT[h]: round(float(A[g, h]), 3) for h in np.argsort(-A[g])[1:4]} for g in range(K + 1)},
            "corpus_share_by_jev_sample": {SHORT[g]: round(float((M[:, g] * w).sum() / w.sum()), 4) for g in range(K + 1)}}
    json.dump(info, open(jpath("edition.json"), "w"), indent=1)
    print(json.dumps({k: info[k] for k in ("T", "tau", "anchors", "scale")}))


if __name__ == "__main__":
    main()
