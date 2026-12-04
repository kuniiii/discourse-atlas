"""Alternative E for the harness: only the granularity the data supports, with soft membership from refits.

Per fit (one call of fit()):
1. The graph: every fitted item (the capped draw) linked to its 30 nearest fitted items by cosine on the centred
   embedding (the space build_map.py fits UMAP on). No UMAP, no 2D layout.
2. Refits: Louvain (networkx) at a fixed resolution on the whole graph and on R - 1 random 90% subgraphs, each with
   its own seed (all derived from the harness seed). A fitted item left out of a subgraph takes the weighted
   majority of its neighbours that were in.
3. The anchor: the refit whose partition agrees best on average with the others (highest mean ARI), so the groups
   are the most typical ones, not one lucky fit.
4. Membership: in each refit every item gets the cosine-weighted share of its 15 nearest fitted items' groups (a
   fitted item also counts itself, with as much weight as all its neighbours together); each refit's groups are
   aligned to the anchor's (Hungarian on fitted items); the membership is the mean over refits. Mass in a refit
   group that has no partner in the anchor at Jaccard 0.5 or more goes to "none" (that part did not hold up).
   A preprint of a venue paper takes its venue paper's membership.
5. Levels: "supported", the resolution where the exploration found partitions repeat (explore.json), and "k14",
   the resolution that gives 14 groups on the reference, for comparison with the baseline. Each level also comes as
   "LEVEL-persistent": every group that keeps a partner at Jaccard 0.6 in fewer than 80% of the refits is dissolved
   into "none", so only groups the refits repeat keep a name.

The resolutions are fixed numbers, not a k: the number of groups is an outcome of each fit.
"""
import numpy as np

NAME = "E-persistent-granularity"
SUITES = ("S1", "S2", "S3", "S4", "S5", "S5k")
GRAPH = "cos"
import os as _os
REFITS = int(_os.environ.get("E_REFITS", "16"))   # E_REFITS=1: one Louvain per fit, soft only from neighbours
SUB = 0.9
NONE_JACCARD = 0.5
PERSIST_JACCARD, PERSIST_SHARE = 0.6, 0.8
LEVELS = {"supported": 0.2, "k14": 1.0}          # resolution per level (set from explore-cos.json)
if _os.environ.get("E_LEVELS"):                   # e.g. E_LEVELS="supported=0.4,k14=1.0"
    LEVELS = {k: float(v) for k, v in (p.split("=") for p in _os.environ["E_LEVELS"].split(","))}


def _extend(G, sub, ls, n_fit):
    """Labels on all fitted rows from labels on the subgraph rows `sub`: a left-out row takes the weighted majority
    of its in-sample neighbours (repeated, so a row whose neighbours are all out still gets one)."""
    lab = np.full(n_fit, -1)
    lab[sub] = ls
    k = int(ls.max()) + 1
    for _ in range(10):
        todo = np.where(lab < 0)[0]
        if not len(todo):
            break
        for i in todo:
            row = G[i]
            ok = lab[row.indices] >= 0
            if ok.any():
                lab[i] = int(np.argmax(np.bincount(lab[row.indices[ok]], weights=row.data[ok], minlength=k)))
    lab[lab < 0] = 0
    return lab


def refits(G, gamma, seed, n_fit):
    import common as C
    rng = np.random.default_rng(1000 + seed)
    out = []
    for r in range(REFITS):
        s = seed * 1000 + r
        if r == 0:
            out.append(C.louvain(G, gamma, s))
            continue
        sub = np.sort(rng.choice(n_fit, int(round(SUB * n_fit)), replace=False))
        ls = C.louvain(G[sub][:, sub].tocsr(), gamma, s)
        out.append(_extend(G, sub, ls, n_fit))
    return out


def ensemble(labs, P, persist_cut=False):
    """Anchor (medoid by ARI), aligned mean of per-refit soft memberships, none column last.
    Returns M, anchor labels, per-group persistence (share of refits with a partner at Jaccard >= 0.6)."""
    from sklearn.metrics import adjusted_rand_score
    import common as C
    R = len(labs)
    A = np.zeros((R, R))
    for a in range(R):
        for b in range(a + 1, R):
            A[a, b] = A[b, a] = adjusted_rand_score(labs[a], labs[b])
    anchor = labs[int(np.argmax(A.sum(1)))]
    ka = int(anchor.max()) + 1
    M = np.zeros((P.n, ka + 1))
    keep = np.zeros(ka)
    for lf in labs:
        m, jac = C.align(anchor, lf, ka)
        S = P.soft(lf)
        for h in range(S.shape[1]):
            col = m[h] if (m[h] >= 0 and jac[h] >= NONE_JACCARD) else ka
            M[:, col] += S[:, h]
        b, _ = C.jaccard_best(anchor, lf)
        keep += b >= PERSIST_JACCARD
    M /= R
    persist = keep / R
    if persist_cut:
        gone = np.where(persist < PERSIST_SHARE)[0]
        M[:, ka] += M[:, gone].sum(1)
        M[:, gone] = 0
    return M, anchor, persist


def _result(M, none):
    """Drop groups with no mass (dissolved ones); the none column stays last."""
    from harness.api import Result
    keep = [g for g in range(M.shape[1]) if g == none or M[:, g].sum() > 1e-9]
    M = M[:, keep]
    return Result(M=M.astype(np.float32), none=len(keep) - 1)


def fit(ctx, seed, fit_ids):
    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import common as C
    from harness.api import Result
    fit_ids = np.asarray(fit_ids)
    E = ctx.embedding(fit_ids)
    G = C.build_graph(E[fit_ids], GRAPH)
    P = C.Placer(E, fit_ids, ctx.twin)
    out = {}
    for lv, gamma in LEVELS.items():
        labs = refits(G, gamma, seed, len(fit_ids))
        M, anchor, persist = ensemble(labs, P)
        ka = int(anchor.max()) + 1
        out[lv] = _result(M, ka)
        M2, _, _ = ensemble(labs, P, persist_cut=True)
        out[lv + "-persistent"] = _result(M2, ka)
        print(f"  {lv}: gamma {gamma}, k {ka}, refit k {sorted({int(l.max()) + 1 for l in labs})}, "
              f"persistent {int((persist >= PERSIST_SHARE).sum())}/{ka}, none {M[:, ka].mean():.3f}, "
              f"none after cut {M2[:, ka].mean():.3f}", flush=True)
    return out
