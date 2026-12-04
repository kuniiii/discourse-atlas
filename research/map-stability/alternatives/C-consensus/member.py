"""One ensemble member: a cheaper version of the baseline pipeline (groups only, no 2D layout).

Same as harness/methods/baseline.py: centre by lens on the member's fitted rows, UMAP 10D (cosine, 30 neighbours,
min_dist 0, legacy layout), Ward linkage on the fitted rows; a preprint of a venue paper takes its venue paper's group.
Cheaper in three ways (checked in check_member.py):
  1. UMAP gets an exact cosine kNN (one matrix product) instead of running NN-descent;
  2. UMAP runs EPOCHS epochs (200, its own default above 10,000 points) instead of 500;
  3. an item that is not fitted takes the majority group of its 10 nearest fitted items by cosine in the 768D space,
     instead of a UMAP transform and 10 nearest in the 10D space (ties go to the nearest, as Counter does).
The Ward tree is cut at every k in KS, so the consensus can be made at any of these levels later.
"""
import numpy as np

KS = list(range(2, 21)) + [24, 28, 32, 40, 48, 56, 64, 80, 96]
EPOCHS = 200


def exact_knn(Ef, k=30):
    """Cosine kNN of the fitted rows among themselves, self first (as UMAP expects); distances = 1 - cosine."""
    n = len(Ef)
    idx = np.zeros((n, k), dtype=np.int64)
    dist = np.zeros((n, k), dtype=np.float32)
    for a in range(0, n, 1000):
        S = Ef[a:a + 1000] @ Ef.T
        S[np.arange(S.shape[0]), np.arange(a, a + S.shape[0])] = 2.0          # self first
        nn = np.argpartition(-S, k, axis=1)[:, :k]
        v = np.take_along_axis(S, nn, 1)
        o = np.argsort(-v, axis=1)
        idx[a:a + 1000] = np.take_along_axis(nn, o, 1)
        dist[a:a + 1000] = np.clip(1 - np.take_along_axis(v, o, 1), 0, 2)
    dist[:, 0] = 0
    return idx, dist


def nearest_fitted(E, fit_rows, other_rows, k=10):
    """For each row in other_rows, its k nearest fitted rows (indices into fit_rows) by cosine, nearest first."""
    Ef = E[fit_rows]
    out = np.zeros((len(other_rows), k), dtype=np.int64)
    for a in range(0, len(other_rows), 1000):
        S = E[other_rows[a:a + 1000]] @ Ef.T
        nn = np.argpartition(-S, k, axis=1)[:, :k]
        v = np.take_along_axis(S, nn, 1)
        out[a:a + 1000] = np.take_along_axis(nn, np.argsort(-v, axis=1), 1)
    return out


def majority(L):
    """Row-wise mode of an m x 10 label array (nearest first); ties go to the label seen first, as Counter does."""
    m, k = L.shape
    K = int(L.max()) + 1
    C = np.zeros((m, K), dtype=np.int32)
    F = np.full((m, K), 99, dtype=np.int32)
    r = np.arange(m)
    for p in range(k - 1, -1, -1):
        np.add.at(C, (r, L[:, p]), 1)
        F[r, L[:, p]] = p
    return (C * 100 - F).argmax(1)


def fit_member(ctx, fit_rows, seed, epochs=EPOCHS, precomputed=True, ks=KS, z_out=None):
    """Labels (len(ks) x n, int16) of one member fitted on fit_rows with UMAP seed `seed`."""
    import umap
    from scipy.cluster.hierarchy import linkage, fcluster
    n = ctx.n
    fit_rows = np.sort(np.asarray(fit_rows))
    fit = np.zeros(n, dtype=bool)
    fit[fit_rows] = True
    E = ctx.embedding(fit).astype(np.float32)
    Ef = E[fit_rows]
    kw = dict(n_components=10, n_neighbors=30, min_dist=0.0, metric="cosine", random_state=seed,
              compatibility_layout=True)
    if epochs:
        kw["n_epochs"] = epochs
    if precomputed:
        idx, dist = exact_knn(Ef, 30)
        kw["precomputed_knn"] = (idx, dist, None)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        z = umap.UMAP(**kw).fit(Ef).embedding_
    if z_out is not None:
        z_out.append(z)
    Z = linkage(z, method="ward")
    others = np.where(~fit)[0]
    near = nearest_fitted(E, fit_rows, others, 10) if len(others) else None
    labs = np.zeros((len(ks), n), dtype=np.int16)
    for a, k in enumerate(ks):
        lf = fcluster(Z, k, criterion="maxclust") - 1
        labs[a, fit_rows] = lf
        if near is not None:
            labs[a, others] = majority(lf[near])
    tw = np.where(ctx.twin >= 0)[0]
    labs[:, tw] = labs[:, ctx.twin[tw]]
    return labs
