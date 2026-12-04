"""Alternative E, second route, for the harness: HDBSCAN on the baseline's own 10D UMAP, noise as "none".

Per fit:
1. UMAP 10D on the fitted items (cosine, 30 neighbours, min_dist 0, the harness seed): the same reduction as the
   baseline, so the only change is how groups are chosen.
2. HDBSCAN (sklearn, min_samples 10). Two levels: "leaf200" (leaf clusters of the condensed tree with at least 200
   fitted items, 9 to 11 groups in the exploration) and "eom400" (excess of mass, 400, 4 to 6 groups). Fitted items
   the density hierarchy does not claim are noise.
3. Membership: the cosine-weighted share of each item's 15 nearest fitted items' labels in the embedding, noise
   counted as "none"; a fitted item also counts its own label with as much weight as all its neighbours together;
   a preprint takes its venue paper's membership. So "none" is graded too: an item deep in a group has none near 0,
   an item in the sparse space between groups has most of its mass in none.
No 2D layout: positions are a separate question (BRIEF.md); the harness's move numbers are left empty.
"""
import os
import numpy as np

NAME = "E-persistent-granularity-hdbscan"
SUITES = ("S1", "S2", "S3", "S4", "S5", "S5k")
LEVELS = {"leaf200": ("leaf", 200), "eom400": ("eom", 400)}
MIN_SAMPLES = 10


def fit(ctx, seed, fit_ids):
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import common as C
    import umap
    from sklearn.cluster import HDBSCAN
    from harness.api import Result
    fit_ids = np.asarray(fit_ids)
    E = ctx.embedding(fit_ids)
    z = umap.UMAP(n_components=10, n_neighbors=30, min_dist=0.0, metric="cosine",
                  random_state=seed).fit(E[fit_ids]).embedding_.astype(np.float32)
    P = C.Placer(E, fit_ids, ctx.twin)
    out = {}
    for lv, (meth, mcs) in LEVELS.items():
        h = HDBSCAN(min_cluster_size=mcs, min_samples=MIN_SAMPLES, cluster_selection_method=meth, copy=True).fit(z)
        lf = h.labels_.copy()
        k = int(lf.max() + 1)
        lf[lf < 0] = k                                   # noise is the last column: "none"
        M = P.soft(lf)
        if M.shape[1] < k + 1:                            # no noise at all: keep an empty none column
            M = np.hstack([M, np.zeros((M.shape[0], k + 1 - M.shape[1]))])
        out[lv] = Result(M=M.astype(np.float32), none=k)
        print(f"  {lv}: k {k}, noise in fit {float((h.labels_ < 0).mean()):.3f}, none mass {M[:, k].mean():.3f}",
              flush=True)
    return out
