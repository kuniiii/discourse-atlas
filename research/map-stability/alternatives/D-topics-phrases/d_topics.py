"""Alternative D: mixed membership over phrases. Shared code for the method files in this folder.

A topic model on the item by phrase matrix. Each topic is a weighted phrase set (a row of H). Each item's membership
is the share of its phrase mass that each topic explains (a row of W, after H's rows are scaled to sum to 1). Items
with few phrases are blended with the memberships of their nearest neighbours in the embedding. A preprint of a
venue paper takes its venue paper's membership (one work, one place), as the baseline does.

Fit (default): every item with a pool weight above 0, each row weighted by its pool weight (arXiv and HN count as
1,500 items each, a preprint of a venue paper 0). For NMF with the Frobenius loss, scaling a row by sqrt(w) is the
exact weighted objective; for LDA, counts are scaled by w (fractional counts). So no random draw is needed.
"""
import hashlib, os, time
import numpy as np
import scipy.sparse as sp

PRIOR_C = 2.0          # evidence blend: own weight = n / (n + PRIOR_C), n = usable phrases of the item
GOOD_N = 3             # neighbours with at least this many phrases are the ones a thin item borrows from


# ------------------------------------------------------------------ matrix

def phrase_matrix(ctx, orgs=False):
    """Binary items x phrases (usable phrases: topic, product, method; orgs too if asked)."""
    cols = ctx.usable.copy()
    if orgs:
        cols |= (ctx.phrase_type == "org") & (ctx.phrase_df >= 3)
    X = ctx.X[:, cols].tocsr().astype(np.float64)
    X.data[:] = 1.0
    return X, np.array(ctx.phrase_keys)[cols]


def tfidf(X, w, rows):
    """Pool-weighted idf on the fit rows, then each row L2-normalised (every item has unit length)."""
    df = np.asarray(X[rows].T @ w[rows]).ravel()
    N = w[rows].sum()
    idf = np.log((1 + N) / (1 + df)) + 1
    T = (X @ sp.diags(idf)).tocsr()
    nrm = np.sqrt(np.asarray(T.multiply(T).sum(1)).ravel())
    return (sp.diags(1 / np.maximum(nrm, 1e-12)) @ T).tocsr()


def fit_rows(ctx, fit_ids, mode):
    """Rows and row weights for the fit. mode 'pool': every item with pool weight > 0, weighted.
    mode 'draw': the capped draw (fit_ids), every row weight 1 (as the baseline fits)."""
    if mode == "pool":
        rows = np.where(ctx.pool_weight > 0)[0]
        return rows, ctx.pool_weight[rows].astype(np.float64)
    rows = np.asarray(fit_ids)
    return rows, np.ones(len(rows))


# ------------------------------------------------------------------ models

def nmf(T, rows, rw, k, seed, init="nndsvd", max_iter=800):
    """Weighted NMF (Frobenius, coordinate descent, no shuffling). Returns H (k x p, rows sum to 1) and a function
    giving W' for any rows (share of phrase mass per topic, in H's scale)."""
    from sklearn.decomposition import NMF
    Tf = (sp.diags(np.sqrt(rw)) @ T[rows]).tocsr()
    nz = np.asarray(Tf.sum(1)).ravel() > 0
    m = NMF(n_components=k, init=init, solver="cd", beta_loss="frobenius", max_iter=max_iter, tol=1e-5,
            random_state=seed, shuffle=False)
    m.fit(Tf[nz])
    s = m.components_.sum(1)
    s[s == 0] = 1
    H = m.components_ / s[:, None]

    def W_of(Tall):
        return m.transform(Tall) * s[None, :]
    return H, W_of, {"n_iter": int(m.n_iter_), "err": float(m.reconstruction_err_)}


def lda(X, rows, rw, k, seed, max_iter=40):
    """sklearn LDA (batch variational Bayes) on binary counts scaled by the row weight (fractional counts)."""
    from sklearn.decomposition import LatentDirichletAllocation
    Xf = (sp.diags(rw) @ X[rows]).tocsr()
    nz = np.asarray(Xf.sum(1)).ravel() > 0
    m = LatentDirichletAllocation(n_components=k, learning_method="batch", max_iter=max_iter, random_state=seed,
                                  evaluate_every=-1, n_jobs=1)
    m.fit(Xf[nz])
    H = m.components_ / m.components_.sum(1, keepdims=True)

    def W_of(Xall):
        # unnormalised posterior counts: theta * doc length, so the evidence weight stays with the item
        th = m.transform(Xall)
        n = np.asarray(Xall.sum(1)).ravel()
        return th * n[:, None]
    return H, W_of, {"n_iter": int(m.n_iter_)}


# ------------------------------------------------------------------ memberships

def memberships(ctx, Wp, n_phr, c=PRIOR_C, good_n=GOOD_N):
    """Own memberships from W' where the item has phrases a topic explains; blended with the similarity-weighted
    mean of its 30 nearest neighbours' own memberships (neighbours with good_n+ phrases; failing that, any with
    phrases); uniform where no neighbour has any. Returns M (rows sum to 1) and per-item diagnostics."""
    n, k = Wp.shape
    tot = Wp.sum(1)
    ok = (n_phr > 0) & (tot > 1e-9)
    Mown = np.zeros((n, k))
    Mown[ok] = Wp[ok] / tot[ok, None]
    idx, sim = ctx.knn
    sim = np.maximum(sim.astype(np.float64), 0)
    Mnn = np.zeros((n, k))
    src = np.zeros(n, dtype=np.int8)        # 2 = good neighbours, 1 = any neighbours with phrases, 0 = none
    good = ok & (n_phr >= good_n)
    for a in range(0, n, 2000):
        I, S = idx[a:a + 2000], sim[a:a + 2000]
        for lvl, mask in ((2, good), (1, ok)):
            Sm = np.where(mask[I], S, 0.0)
            ws = Sm.sum(1)
            take = (ws > 0) & (src[a:a + 2000] == 0)
            if take.any():
                part = np.einsum("ij,ijk->ik", Sm[take], Mown[I[take]]) / ws[take, None]
                Mnn[a:a + 2000][take] = part
                src[a:a + 2000][take] = lvl
    Mnn[src == 0] = 1.0 / k
    alpha = np.where(ok, n_phr / (n_phr + c), 0.0)
    M = alpha[:, None] * Mown + (1 - alpha)[:, None] * Mnn
    for i in np.where(ctx.twin >= 0)[0]:     # a preprint takes its venue paper's membership
        M[i] = M[ctx.twin[i]]
    M /= M.sum(1, keepdims=True)
    return M, {"ok": ok, "alpha": alpha, "nn_src": src}


def labels_from_H(H, keys, top=2):
    return [", ".join(keys[j] for j in np.argsort(-h)[:top]) for h in H]


# ------------------------------------------------------------------ 2D layout from mixtures

def cmds(D, d=2):
    n = D.shape[0]
    J = np.eye(n) - 1.0 / n
    B = -0.5 * J @ (D ** 2) @ J
    vals, vecs = np.linalg.eigh(B)
    o = np.argsort(-vals)[:d]
    Y = vecs[:, o] * np.sqrt(np.maximum(vals[o], 0))
    for j in range(d):                       # fix the sign of each axis: the largest coordinate is positive
        if Y[np.argmax(np.abs(Y[:, j])), j] < 0:
            Y[:, j] *= -1
    return Y


def smacof_from(D, Y0, iters=300, wpow=-2.0):
    """Stress majorisation from a given start (deterministic): weights d^wpow favour local distances."""
    n = len(D)
    Wt = np.where(D > 0, np.maximum(D, 1e-9) ** wpow, 0.0)
    np.fill_diagonal(Wt, 0)
    V = -Wt.copy()
    np.fill_diagonal(V, Wt.sum(1))
    Vp = np.linalg.pinv(V)
    Y = Y0.copy()
    for _ in range(iters):
        dY = np.sqrt(((Y[:, None] - Y[None]) ** 2).sum(-1))
        Bm = -np.where(dY > 1e-12, Wt * D / np.maximum(dY, 1e-12), 0.0)
        np.fill_diagonal(Bm, -Bm.sum(1))
        Y = Vp @ Bm @ Y
    return Y


def anchored_layout(E, M, w, spread=0.2, power=2.0):
    """Positions from mixtures. Anchors: one point per topic, placed by classical MDS on the cosine distances of the
    topics' centroids in the embedding, refined by stress majorisation from that start (deterministic). An item sits
    at the membership-weighted mean of the anchors, plus its own deviation from its topics' centroid, sent through
    one linear map that takes the centroids to their anchors (ridge, so the deviation lands in the centroids' span),
    scaled so a group's spread is `spread` times the median distance between neighbouring anchors. For positions only,
    memberships are sharpened (M ** power, renormalised) so items lean to their main topic; the memberships
    themselves are not changed."""
    E = np.asarray(E, dtype=np.float64)
    MW = M * w[:, None]
    mass = MW.sum(0)
    C = (MW.T @ E) / np.maximum(mass[:, None], 1e-12)
    Cn = C / np.linalg.norm(C, axis=1, keepdims=True)
    D = np.clip(1 - Cn @ Cn.T, 0, None)
    np.fill_diagonal(D, 0)
    A = smacof_from(D, cmds(D))
    A -= A.mean(0)
    nnd = np.sort(np.sqrt(((A[:, None] - A[None]) ** 2).sum(-1)), axis=1)[:, 1]
    A /= np.median(nnd)                                   # neighbouring anchors about 1 apart
    Cc = C - C.mean(0)
    rho = 1e-3 * np.trace(Cc @ Cc.T) / len(C)
    G = A.T @ np.linalg.solve(Cc @ Cc.T + rho * np.eye(len(C)), Cc)   # 2 x dim
    Ms = M ** power
    Ms /= Ms.sum(1, keepdims=True)
    bary = Ms @ A
    dev = (E - Ms @ C) @ G.T
    r = np.median(np.linalg.norm(dev, axis=1))
    xy = bary + dev * (spread / max(r, 1e-12))
    return xy, A, D


def mixture_umap(M, seed):
    import umap
    return umap.UMAP(n_components=2, n_neighbors=30, min_dist=0.1, metric="euclidean",
                     random_state=seed).fit_transform(np.sqrt(M))


# ------------------------------------------------------------------ the method, as the harness calls it

RUNS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs")


def run_tag(ctx, seed, fit_ids):
    """The same tag for the same context, seed and fit set, so the analysis can find a run's extras."""
    h = hashlib.md5()
    h.update(f"{ctx.version}|{ctx.sig}|{seed}|".encode())
    h.update(np.asarray(fit_ids, dtype=np.int64).tobytes())
    return h.hexdigest()[:16]


def make_fit(name, model="nmf", weight="tfidf", mode="pool", init="nndsvd", layout="anchored",
             levels=(("region", 14), ("cluster", 64)), orgs=False, prior_c=PRIOR_C):
    """A fit(ctx, seed, fit_ids) for the harness. Saves per run, under runs/NAME/TAG.npz, what the harness does not
    keep: the topics' phrase weights (H), phrase keys, anchors, evidence per item."""
    def fit(ctx, seed, fit_ids):
        from harness.api import Result
        X, keys = phrase_matrix(ctx, orgs=orgs)
        n_phr = np.asarray(X.sum(1)).ravel()
        rows, rw = fit_rows(ctx, fit_ids, mode)
        if model == "nmf":
            T = tfidf(X, ctx.pool_weight if mode == "pool" else _unit_on(rows, ctx.n), rows) if weight == "tfidf" \
                else _l2rows(X)
        out, extra = {}, {"keys": ctx.keys, "phrase_keys": keys, "n_phr": n_phr}
        for lv, k in levels:
            t = time.time()
            if model == "nmf":
                H, W_of, info = nmf(T, rows, rw, k, seed=seed, init=init)
                Wp = W_of(T)
            else:
                H, W_of, info = lda(X, rows, rw, k, seed=seed)
                Wp = W_of(X)
            M, dg = memberships(ctx, Wp, n_phr, c=prior_c)
            if layout == "anchored":
                xy, A, _ = anchored_layout(ctx.emb, M, ctx.pool_weight)
            elif layout == "umap":
                xy = mixture_umap(M, seed)
                A = np.array([np.median(xy[M.argmax(1) == g], 0) if (M.argmax(1) == g).any() else [np.nan, np.nan]
                              for g in range(k)])
            else:
                xy, A = None, None
            out[lv] = Result(M=M.astype(np.float32), labels=labels_from_H(H, keys), xy=xy)
            extra.update({f"H_{lv}": H.astype(np.float32), f"A_{lv}": A, f"Mown_ok_{lv}": dg["ok"],
                          f"alpha_{lv}": dg["alpha"].astype(np.float32), f"secs_{lv}": time.time() - t,
                          f"iters_{lv}": info["n_iter"]})
        d = os.path.join(RUNS, name)
        os.makedirs(d, exist_ok=True)
        np.savez_compressed(os.path.join(d, run_tag(ctx, seed, fit_ids) + ".npz"), **extra)
        return out
    return fit


def _unit_on(rows, n):
    w = np.zeros(n)
    w[rows] = 1
    return w


def _l2rows(X):
    nrm = np.sqrt(np.asarray(X.multiply(X).sum(1)).ravel())
    return (sp.diags(1 / np.maximum(nrm, 1e-12)) @ X).tocsr()
