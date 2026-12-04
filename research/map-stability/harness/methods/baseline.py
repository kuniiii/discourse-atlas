"""Baseline: the current pipeline of scripts/corpus/build_map.py, groups and 2D layout only.

UMAP 10D (cosine, 30 neighbours, min_dist 0) on the fitted items, Ward linkage cut at 14 regions and 64 clusters;
every other item takes the majority group of its 10 nearest fitted items in the 10D layout (after UMAP transform);
a preprint of a venue paper takes its venue paper's place. Layout: UMAP 2D (cosine, 30 neighbours, min_dist 0.08).
Centring by lens on the fitted items, as build_map.py --centre. Hard groups (one-hot memberships).
"""
import collections
import numpy as np

NAME = "baseline"
SUITES = ("S1", "S2", "S3", "S4", "S5", "S5k")
LEVELS = {"region": 14, "cluster": 64}


def fit(ctx, seed, fit_ids):
    import umap
    from scipy.cluster.hierarchy import linkage, fcluster
    from harness.api import Result
    n = ctx.n
    fit = np.zeros(n, dtype=bool)
    fit[fit_ids] = True
    E = ctx.embedding(fit)
    fi, ri = np.where(fit)[0], np.where(~fit)[0]
    u2 = umap.UMAP(n_components=2, n_neighbors=30, min_dist=0.08, metric="cosine", random_state=seed).fit(E[fi])
    u10 = umap.UMAP(n_components=10, n_neighbors=30, min_dist=0.0, metric="cosine", random_state=seed).fit(E[fi])
    xy, z = np.zeros((n, 2)), np.zeros((n, 10))
    xy[fi], z[fi] = u2.embedding_, u10.embedding_
    Z = linkage(z[fi], method="ward")
    labs = {lv: np.zeros(n, dtype=int) for lv in LEVELS}
    for lv, k in LEVELS.items():
        labs[lv][fi] = fcluster(Z, k, criterion="maxclust") - 1
    if len(ri):
        xy[ri], z[ri] = u2.transform(E[ri]), u10.transform(E[ri])
        zf = z[fi]
        for a in range(0, len(ri), 100):               # build_map.py uses 500; rows are independent, 100 saves memory
            part = ri[a:a + 100]
            d = ((z[part][:, None, :] - zf[None, :, :]) ** 2).sum(-1)
            near = np.argsort(d, axis=1)[:, :10]
            for lv in LEVELS:
                for row, j in zip(near, part):
                    labs[lv][j] = collections.Counter(labs[lv][fi[row]].tolist()).most_common(1)[0][0]
    for i in np.where(ctx.twin >= 0)[0]:                # a preprint sits on its venue paper
        j = ctx.twin[i]
        xy[i], z[i] = xy[j], z[j]
        for lv in LEVELS:
            labs[lv][i] = labs[lv][j]
    out = {}
    for lv in LEVELS:
        k = int(labs[lv].max()) + 1
        M = np.zeros((n, k), dtype=np.float32)
        M[np.arange(n), labs[lv]] = 1
        out[lv] = Result(M=M, xy=xy.astype(np.float32))
    return out
