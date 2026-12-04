"""Step 2 of B: the consensus of one ensemble (evidence accumulation: co-assignment, then average linkage).

On the edition's discovery set D (its capped draw, the rows the map is fitted on): co[i, j] = share of the ensemble's
fits that put i and j in the same group. Ward linkage on the fits' one-hot labels (the squared distance between two
rows is 2 R (1 - co)), cut at K = 14 regions and 64 clusters. Average linkage on 1 - co (evidence accumulation) was
tried first: at 20 fits it gives 13 groups of 160+ items and dozens of small fragments at any cut up to 57, so it is
kept only as a diagnostic (lifetimes: how many groups the ensemble supports). Soft membership for every row (in D or
not), two rules (SOFT_RULE): "composition", the row's fit group read as the share of its D members in each consensus
group; "with_members", the share of each consensus group's D members in the row's fit group; both averaged over fits.

  .venv/bin/python -I .../consensus.py EDITION [N_FITS] [--subset SEED]   -> work/cons-EDITION[-nN-sS].npz
"""
import glob, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LEVELS = {"region": 14, "cluster": 64}
# graded membership rule per level, chosen in soft_compare.py (work/soft-compare-now-a.json): "with_members" for
# regions (top-1 agrees with the consensus on 94.1% of D, and no region is starved: "composition" left the voice
# region 4 of its 111 items as top-1), "composition" for clusters (92.6% against 89.8%, no cluster starved)
SOFT_RULE = {"region": "with_members", "cluster": "composition"}


def load_fits(ed, n_fits=None, sub_seed=None):
    d = os.path.join(HERE, "work", "ens-" + ed)
    files = sorted(glob.glob(os.path.join(d, "fit-*.npz")))
    if n_fits:
        rng = np.random.default_rng(sub_seed or 0)
        files = [files[i] for i in sorted(rng.choice(len(files), n_fits, replace=False))]
    keys = np.load(os.path.join(d, "keys.npy"))
    D = np.load(os.path.join(d, "in_fit.npy"))
    L = {lv: np.stack([np.load(f)[lv] for f in files]).astype(np.int32) for lv in LEVELS}
    return keys, D, L, [os.path.basename(f) for f in files]


def coassoc(Ld):
    """Ld: R x m labels -> m x m float32 share of fits that agree."""
    R, m = Ld.shape
    co = np.zeros((m, m), dtype=np.float32)
    for r in range(R):
        H = np.zeros((m, Ld[r].max() + 1), dtype=np.float32)
        H[np.arange(m), Ld[r]] = 1
        co += H @ H.T
    co /= R
    return co


def onehot(Ld):
    """R x m labels -> m x (sum of k) one-hot rows. ||h_i - h_j||^2 = 2 R (1 - co_ij), so Ward on these rows is Ward
    on the co-assignment distance: groups whose members the fits keep together."""
    R, m = Ld.shape
    cols = []
    for r in range(R):
        H = np.zeros((m, Ld[r].max() + 1), dtype=np.float32)
        H[np.arange(m), Ld[r]] = 1
        cols.append(H)
    return np.hstack(cols)


def lifetimes(co):
    """Average linkage on 1 - co (evidence accumulation, Fred and Jain 2005): the numbers of groups that survive the
    longest gaps between merge heights. A diagnostic of what the ensemble supports, not used to cut."""
    from scipy.cluster.hierarchy import linkage, fcluster
    from scipy.spatial.distance import squareform
    m = co.shape[0]
    cond = squareform(1.0 - co, checks=False).astype(np.float64)
    Z = linkage(cond, method="average")
    del cond
    h = Z[:, 2]
    gaps = np.diff(h)
    nk = m - (np.arange(len(gaps)) + 1)
    sel = (nk >= 2) & (nk <= 100)
    order = np.argsort(-gaps[sel])[:6]
    life = [{"k": int(nk[sel][o]), "lifetime": round(float(gaps[sel][o]), 4)} for o in order]
    # how many groups of a useful size (a quarter of the mean at k = 14) average linkage finds at any cut up to 60
    big = []
    for t in (14, 20, 30, 45, 60):
        sz = np.bincount(fcluster(Z, t, criterion="maxclust"))
        big.append({"cut": t, "groups_of_160_or_more": int((sz >= 0.25 * m / 14).sum()), "largest": int(sz.max())})
    return life, big


def consensus_labels(H, R, K):
    from scipy.cluster.hierarchy import linkage, fcluster
    Z = linkage(H.astype(np.float64), method="ward")
    lab = fcluster(Z, K, criterion="maxclust") - 1
    sizes = np.bincount(lab, minlength=K)
    order = np.argsort(-sizes, kind="stable")
    remap = np.empty(K, dtype=int); remap[order] = np.arange(K)
    lab = remap[lab]
    sizes = np.bincount(lab, minlength=K)
    S = np.zeros((K, H.shape[1]))
    np.add.at(S, lab, H)
    within = (S ** 2).sum(1) / (R * sizes ** 2.0)          # mean co-assignment of member pairs (self pairs included)
    return lab, {"within_coassignment_median": round(float(np.median(within)), 3),
                 "within_coassignment_min": round(float(within.min()), 3)}


def with_members(L, D, cD, K):
    """For every row: mean over fits of the share of each consensus group's D members that sit in the row's fit
    group (how often the row is placed together with that group's members), normalised."""
    R, n = L.shape
    m = np.zeros((n, K))
    size = np.bincount(cD, minlength=K).astype(float)
    for r in range(R):
        k = L[r].max() + 1
        C = np.zeros((k, K))
        np.add.at(C, (L[r][D], cD), 1)
        m += (C / size)[L[r]]
    m /= R
    return m / m.sum(1, keepdims=True)


def soft_membership(L, D, cD, K):
    """For every row: mean over fits of the consensus-group shares of its fit-group's D members."""
    R, n = L.shape
    m = np.zeros((n, K))
    for r in range(R):
        k = L[r].max() + 1
        C = np.zeros((k, K))
        np.add.at(C, (L[r][D], cD), 1)
        C = C / np.maximum(C.sum(1, keepdims=True), 1)
        m += C[L[r]]
    m /= R
    s = m.sum(1, keepdims=True)
    return m / np.where(s > 0, s, 1)


def build(ed, n_fits=None, sub_seed=None, save=True, levels=None, diagnostics=True):
    keys, D, L, files = load_fits(ed, n_fits, sub_seed)
    Didx = np.where(D)[0]
    out = {"keys": keys, "D": D}
    info = {"edition": ed, "n_fits": len(files), "fits": files, "n": int(len(keys)), "n_D": int(D.sum())}
    for lv, K in LEVELS.items():
        if levels and lv not in levels:
            continue
        Ld = L[lv][:, Didx]
        lab, ci = consensus_labels(onehot(Ld), Ld.shape[0], K)
        if diagnostics and Ld.shape[0] > 1:
            co = coassoc(Ld)
            ci["avg_linkage_longest_lifetimes"], ci["avg_linkage_groups"] = lifetimes(co)
            del co
        m = (with_members if SOFT_RULE[lv] == "with_members" else soft_membership)(L[lv], D, lab, K)
        ci["soft_rule"] = SOFT_RULE[lv]
        from sklearn.metrics import adjusted_rand_score
        ari_runs = [adjusted_rand_score(lab, L[lv][r, Didx]) for r in range(L[lv].shape[0])]
        out[f"cD_{lv}"] = lab
        out[f"m_{lv}"] = m.astype(np.float32)
        ci.update({"sizes_D": np.bincount(lab, minlength=K).tolist(),
                   "agree_D_soft_top1": round(float((m[Didx].argmax(1) == lab).mean()), 4),
                   "top_membership_median_all": round(float(np.median(m.max(1))), 3),
                   "unclear_all": round(float((m.max(1) < 0.5).mean()), 4),
                   "unclear_D": round(float((m[Didx].max(1) < 0.5).mean()), 4),
                   "ari_consensus_vs_member_fits_mean": round(float(np.mean(ari_runs)), 4),
                   "ari_consensus_vs_member_fits_min": round(float(np.min(ari_runs)), 4)})
        info[lv] = ci
    if save:
        tag = ed + (f"-n{n_fits}-s{sub_seed}" if n_fits else "")
        np.savez_compressed(os.path.join(HERE, "work", f"cons-{tag}.npz"), **out)
        json.dump(info, open(os.path.join(HERE, "work", f"cons-{tag}.json"), "w"), indent=1)
    return out, info


if __name__ == "__main__":
    ed = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else None
    s = int(sys.argv[3]) if len(sys.argv) > 3 else None
    _, info = build(ed, n, s)
    print(json.dumps({k: v for k, v in info.items() if k != "fits"}, indent=1))
