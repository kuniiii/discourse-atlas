"""C: consensus clustering. Many fits of the map pipeline, a co-assignment matrix, and groups made from that.

What one call of fit() does:
  1. An ensemble of R = 30 members. Each member perturbs all three things the suites perturb, at once:
     its own capped draw of arXiv and HN (build_corpus.py's draw with its own seed tag, as S2),
     a random 90% of that draw's rows (as S3), and its own UMAP seed (as S1).
     A member is the baseline pipeline made cheaper (member.py; check_member.py says how faithful it is):
     UMAP 10D on an exact kNN, 500 epochs, Ward, cut at 14 and 64 (and at other k for the study);
     unfitted items take the majority group of their 10 nearest fitted items in the 768D space.
     The member seeds and draws derive from (seed, a hash of the given fit set), so two calls with another seed or
     another fit set share no member: S1 and S2 compare fully independent ensembles.
  2. Co-assignment C[i, j] = share of members that put i and j in the same group (at the level's k; Monti et al. 2003).
  3. The consensus groups are cut on the basis set (fit_ids: the capped draw, so arXiv and HN count 1,500 each, as in
     the baseline): average linkage on 1 - C (levels "region", "cluster"), and spectral clustering of C
     (levels "region-spectral", "cluster-spectral"; normalised affinity, top-k singular vectors, k-means).
  4. Soft membership of every item (soft votes): for each member, the item's group in that member is spread over the
     consensus groups by where that member group's basis items sit; averaged over members.
     M[i, g] = mean over members of (share of the basis items in i's member group that sit in consensus group g).
     So an item whose fellows always sit in one region has membership 1 there; an item at an edge is split.
Members are cached in cache/members/ (by version, seed and fit hash), so a rerun does not refit them.
"""
import hashlib, json, os, sys, time
import numpy as np
import scipy.sparse as sp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import member  # noqa: E402

NAME = "C-consensus"
SUITES = ("S1", "S2", "S3", "S4", "S5")
R = int(os.environ.get("C_R", 30))
EPOCHS = int(os.environ.get("C_EPOCHS", 500))
KS = list(range(2, 21)) + [24, 28, 32, 40, 48, 64]
LEVELS = {"region": 14, "cluster": 64}
MCACHE = os.path.join(HERE, "cache", "members")


def _h(s):
    return int(hashlib.sha1(s.encode()).hexdigest()[:8], 16)


def fit_hash(ctx, fit_ids):
    return hashlib.sha1("\n".join(sorted(ctx.keys[np.asarray(fit_ids)].tolist())).encode()).hexdigest()[:8]


def ensemble(ctx, seed, fit_ids, R=R, epochs=EPOCHS, log=True):
    """R x len(KS) x n labels, and the cache folder. Members are cached one file each."""
    fh = fit_hash(ctx, fit_ids)
    tag = f"{ctx.version}-n{ctx.n}-s{seed}-f{fh}-e{epochs}"
    d = os.path.join(MCACHE, tag)
    os.makedirs(d, exist_ok=True)
    meta = os.path.join(d, "meta.npz")
    if not os.path.exists(meta):
        np.savez_compressed(meta, keys=ctx.keys, ks=np.array(KS), basis=np.asarray(fit_ids), seed=seed, fit_hash=fh)
    out = []
    for r in range(R):
        f = os.path.join(d, f"m{r:02d}.npz")
        if os.path.exists(f):
            out.append(np.load(f)["labs"])
            continue
        t = time.time()
        h = _h(f"C|{seed}|{fh}|{r}")
        rows = ctx.redraw(f"C{seed}.{fh}.{r}")                    # S2-like: another capped draw
        rng = np.random.default_rng(h)
        rows = np.sort(rng.choice(rows, int(round(0.9 * len(rows))), replace=False))   # S3-like: 90% of it
        L = member.fit_member(ctx, rows, seed=h % (2 ** 31), epochs=epochs, ks=KS)      # S1-like: own UMAP seed
        np.savez_compressed(f, labs=L, fit_rows=rows, umap_seed=h % (2 ** 31), secs=time.time() - t)
        out.append(L)
        if log:
            print(f"    member {r:02d} {tag}: {time.time() - t:.0f} s", flush=True)
    return np.stack(out), d


def onehot(L):
    """R x n labels -> CSR n x (sum of the members' group counts), binary: row i = i's group in every member."""
    Rr, n = L.shape
    sizes = L.max(1).astype(np.int64) + 1
    offs = np.concatenate([[0], np.cumsum(sizes)])
    cols = (L.astype(np.int64) + offs[:-1, None]).T.ravel()
    rows = np.repeat(np.arange(n), Rr)
    return sp.csr_matrix((np.ones(n * Rr, np.float32), (rows, cols)), shape=(n, int(offs[-1])))


def condensed_distance(Hb, Rr, chunk=500):
    """1 - C over the rows of Hb (dense float32), as scipy's condensed vector (float64). Also a histogram of C."""
    n = Hb.shape[0]
    cond = np.empty(n * (n - 1) // 2, dtype=np.float64)
    hist = np.zeros(Rr + 1, dtype=np.int64)
    pos = 0
    for a in range(0, n, chunk):
        blk = Hb[a:a + chunk] @ Hb.T                                  # counts of shared groups, 0..R
        for i in range(a, min(a + chunk, n)):
            row = blk[i - a, i + 1:]
            cond[pos:pos + len(row)] = 1.0 - row / Rr
            hist += np.bincount(np.rint(row).astype(np.int64), minlength=Rr + 1)[:Rr + 1]
            pos += len(row)
    return cond, hist


def cut_average(Hb, Rr, K):
    from scipy.cluster.hierarchy import linkage, fcluster
    cond, hist = condensed_distance(Hb, Rr)
    Z = linkage(cond, method="average")
    del cond
    return fcluster(Z, K, criterion="maxclust") - 1, hist


def cut_spectral(Hb, Rr, K, seed):
    from sklearn.cluster import KMeans
    from sklearn.utils.extmath import randomized_svd
    deg = Hb @ Hb.sum(0) / Rr                                         # row sums of C
    B = Hb / np.sqrt(deg)[:, None] / np.sqrt(Rr)                      # B B^T = D^-1/2 C D^-1/2
    U, s, _ = randomized_svd(B, n_components=K, n_iter=7, random_state=seed)
    Y = U / np.linalg.norm(U, axis=1, keepdims=True)
    return KMeans(K, n_init=20, random_state=seed).fit(Y).labels_


def soft_votes(H, basis, lab_b, K):
    """M[i, g] = mean over members of the share of basis items in i's member group that sit in consensus group g."""
    Rr = int(round(H[0].sum()))
    A = np.zeros((len(basis), K), dtype=np.float32)
    A[np.arange(len(basis)), lab_b] = 1
    P = np.asarray(H[basis].T @ A)                                    # member group x consensus group, basis counts
    tot = P.sum(1, keepdims=True)
    empty = tot[:, 0] == 0
    P = np.divide(P, tot, out=np.zeros_like(P), where=tot > 0)
    if empty.any():                                                   # a member group with no basis item:
        top = np.asarray(H @ P).argmax(1)                             # use every item's first-pass top group
        A2 = np.zeros((H.shape[0], K), dtype=np.float32)
        A2[np.arange(H.shape[0]), top] = 1
        P2 = np.asarray(H.T @ A2)
        P[empty] = P2[empty] / np.maximum(P2[empty].sum(1, keepdims=True), 1)
    M = np.asarray(H @ P) / Rr
    return M / M.sum(1, keepdims=True)


def group_consensus(H, lab, K, Rr):
    """Monti's cluster consensus: mean co-assignment over pairs inside each group (on the rows given)."""
    out = []
    for g in range(K):
        idx = np.where(lab == g)[0]
        m = len(idx)
        if m < 2:
            out.append(float("nan")); continue
        s = np.asarray(H[idx].sum(0)).ravel()
        out.append(float(((s @ s) / Rr - m) / (m * (m - 1))))
    return out


def consensus_level(L, basis, K, seed, how):
    """L: R x n labels at k = K. Returns (M n x K, basis labels, info)."""
    H = onehot(L)
    Hb = H[basis].toarray()
    info = {}
    if how == "average":
        lab_b, hist = cut_average(Hb, L.shape[0], K)
        p = hist / hist.sum()
        lo, hi = int(np.ceil(0.1 * L.shape[0])), int(np.floor(0.9 * L.shape[0]))
        info["pac_10_90"] = round(float(p[lo:hi + 1].sum()), 4)       # share of basis pairs together in 10% to 90% of members
        info["pairs_always_or_never"] = round(float(p[0] + p[-1]), 4)
        info["pac_ever_together"] = round(float(p[lo:hi + 1].sum() / max(1 - p[0], 1e-12)), 4)   # among pairs together at least once
    else:
        lab_b = cut_spectral(Hb, L.shape[0], K, seed)
    del Hb
    M = soft_votes(H, basis, lab_b, K)
    info["sizes_basis"] = np.bincount(lab_b, minlength=K).tolist()
    info["group_consensus"] = [round(x, 4) for x in group_consensus(H[basis], lab_b, K, L.shape[0])]
    return M.astype(np.float32), lab_b, info


def fit(ctx, seed, fit_ids):
    from harness.api import Result
    t = time.time()
    labs, d = ensemble(ctx, seed, fit_ids)
    t_ens = time.time() - t
    basis = np.sort(np.asarray(fit_ids))
    out, infos = {}, {}
    for lv, K in LEVELS.items():
        a = KS.index(K)
        for how in ("average", "spectral"):
            t1 = time.time()
            M, lab_b, info = consensus_level(labs[:, a, :], basis, K, seed, how)
            info["secs"] = round(time.time() - t1, 1)
            name = lv if how == "average" else f"{lv}-spectral"
            out[name] = Result(M=M)
            infos[name] = info
            print(f"    consensus {name}: {info['secs']} s, sizes {sorted(info['sizes_basis'])[:5]}..{max(info['sizes_basis'])}", flush=True)
    infos["ensemble_secs"] = round(t_ens, 1)
    json.dump(infos, open(os.path.join(d, "consensus_info.json"), "w"), indent=1)
    return out
