"""compare(runA, runB) and quality(run, ctx).

A run is a dict: keys (stable keys, n), M (n x k memberships, rows sum to 1), none (column index of a "none of these"
column or None), xy (n x 2 or None). Comparisons use only the items both runs hold, matched by stable key.
"""
import math
import numpy as np
from scipy.optimize import linear_sum_assignment
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score

from harness import data


def log_odds(cin, nin, cout, nout, a=0.5):
    """build_map.py's log-odds z (flat prior), vectorised."""
    l1 = np.log((cin + a) / (nin - cin + a)); l2 = np.log((cout + a) / (nout - cout + a))
    var = 1 / (cin + a) + 1 / (nin - cin + a) + 1 / (cout + a) + 1 / (nout - cout + a)
    return (l1 - l2) / np.sqrt(var)


def _shared(A, B):
    pb = {k: i for i, k in enumerate(B["keys"])}
    ia = np.array([i for i, k in enumerate(A["keys"]) if k in pb], dtype=int)
    ib = np.array([pb[k] for k in A["keys"][ia]], dtype=int)
    return ia, ib


def _groups(R):
    k = R["M"].shape[1]
    return [g for g in range(k) if g != R.get("none")]


def _procrustes(P, Q):
    """Align Q to P (translation, rotation or reflection, uniform scale). Returns aligned Q."""
    P0, Q0 = P - P.mean(0), Q - Q.mean(0)
    U, s, Vt = np.linalg.svd(Q0.T @ P0)
    R = U @ Vt
    scale = s.sum() / (Q0 ** 2).sum()
    return Q0 @ R * scale + P.mean(0)


def compare(A, B, detail=False):
    """Stability of B against A on shared items.

    ari, nmi            top-1 labels (argmax; a "none" column is a label like any other)
    tv                  mean total-variation distance between membership vectors after Hungarian alignment of groups
                        on soft overlap (M_A^T M_B); unmatched groups keep their own columns, so mass there counts as
                        disagreement; "none" is aligned to "none"
    jaccard06           share of groups (A's and B's together, "none" left out) whose best partner in the other run
                        has Jaccard >= 0.6 on top-1 members; jaccard06_a / _b each side alone
    disp_median, disp_p90   positions: after Procrustes (B onto A), displacement as a share of A's map width
    """
    ia, ib = _shared(A, B)
    Ma, Mb = A["M"][ia].astype(np.float64), B["M"][ib].astype(np.float64)
    la, lb = Ma.argmax(1), Mb.argmax(1)
    out = {"n_shared": int(len(ia)), "k_a": len(_groups(A)), "k_b": len(_groups(B)),
           "ari": round(float(adjusted_rand_score(la, lb)), 4),
           "nmi": round(float(normalized_mutual_info_score(la, lb)), 4)}
    ga, gb = _groups(A), _groups(B)
    O = Ma[:, ga].T @ Mb[:, gb]
    r, c = linear_sum_assignment(-O)
    pairs = [(ga[i], gb[j]) for i, j in zip(r, c) if O[i, j] > 0]
    if A.get("none") is not None and B.get("none") is not None:
        pairs.append((A["none"], B["none"]))
    ma, mb = {a for a, _ in pairs}, {b for _, b in pairs}
    cols_a = [a for a, _ in pairs] + [g for g in range(Ma.shape[1]) if g not in ma] + [None] * (Mb.shape[1] - len(mb))
    cols_b = [b for _, b in pairs] + [None] * (Ma.shape[1] - len(ma)) + [g for g in range(Mb.shape[1]) if g not in mb]
    Aa = np.column_stack([Ma[:, g] if g is not None else np.zeros(len(ia)) for g in cols_a])
    Bb = np.column_stack([Mb[:, g] if g is not None else np.zeros(len(ia)) for g in cols_b])
    out["tv"] = round(float(0.5 * np.abs(Aa - Bb).sum(1).mean()), 4)
    out["hungarian_overlap"] = round(float(sum(O[i, j] for i, j in zip(r, c)) / len(ia)), 4)
    # Jaccard on top-1 members
    C = np.zeros((Ma.shape[1], Mb.shape[1]))
    np.add.at(C, (la, lb), 1)
    na, nb = C.sum(1), C.sum(0)
    with np.errstate(invalid="ignore", divide="ignore"):
        J = np.nan_to_num(C / (na[:, None] + nb[None, :] - C))
    J = J[np.ix_(ga, gb)]
    best_a = J.max(1) if len(gb) else np.zeros(len(ga))
    best_b = J.max(0) if len(ga) else np.zeros(len(gb))
    out["jaccard06_a"] = round(float((best_a >= 0.6).mean()), 4)
    out["jaccard06_b"] = round(float((best_b >= 0.6).mean()), 4)
    out["jaccard06"] = round(float(((best_a >= 0.6).sum() + (best_b >= 0.6).sum()) / (len(ga) + len(gb))), 4)
    if A.get("xy") is not None and B.get("xy") is not None:
        P, Q = A["xy"][ia].astype(np.float64), B["xy"][ib].astype(np.float64)
        Qa = _procrustes(P, Q)
        d = np.linalg.norm(P - Qa, axis=1)
        width = float(max(np.ptp(P[:, 0]), np.ptp(P[:, 1])))
        out["disp_median"] = round(float(np.median(d) / width), 4)
        out["disp_p90"] = round(float(np.quantile(d, 0.9) / width), 4)
    if detail:
        out["best_jaccard_a"] = [round(float(x), 3) for x in best_a]   # per group of A, in A's group order (none left out)
    return out


def top_phrases(ctx, M, k=10, none=None, min_count=3.0):
    """Per group: the phrases that set it apart, by build_map.py's log-odds z, on pool-weighted soft counts.

    Counts: c[g, p] = sum_i M[i, g] * w_i * X[i, p] with w = pool_weight (arXiv and HN count as 1,500 items each,
    a preprint of a venue paper 0); only usable phrases (topic, product, method); c >= min_count."""
    w = ctx.pool_weight
    use = ctx.usable
    X = ctx.X[:, use].tocsc()
    keys = np.array(ctx.phrase_keys)[use]
    MW = M * w[:, None]
    C = np.asarray((X.T @ MW)).T                       # groups x phrases
    nin = MW.sum(0)
    N = w.sum()
    tot = C.sum(0)
    res = []
    for g in range(M.shape[1]):
        if g == none:
            res.append([]); continue
        z = log_odds(C[g], nin[g], tot - C[g], N - nin[g])
        z[C[g] < min_count] = -np.inf
        o = np.argsort(-z)[:k]
        res.append([{"key": str(keys[j]), "z": round(float(z[j]), 2), "n": round(float(C[g, j]), 1)} for j in o if np.isfinite(z[j])])
    return res


def quality(run, ctx, k_phr=10):
    """Quality numbers for one run on its own context.

    phrases             per group: top phrases with log-odds z (pool-weighted soft counts)
    distinct_median     median over groups of the mean z of its top 5 phrases (higher = more distinct); also min
    top3_coverage       per group: share of its weighted mass that carries at least one of its top 3 phrases
                        (can a reader say what its members share?); median and min over groups
    one_sided           per group: the largest share of one source stream (talks, venue, arxiv, hn, yc, podcasts),
                        pool-weighted; max over groups, and how many groups are 75% or more one stream.
                        one_sided_max_unweighted: the same counting every work once (preprints of venue papers left
                        out), as corpus/work/map_cap_check.json counts
    size_entropy        entropy of group masses (pool-weighted) / log k: 1 = all equal
    unclear             share of items whose top membership is under 0.5 (unweighted; _w = pool-weighted)
    none_share          mass in the "none" column (mean membership), and share whose top is "none"
    """
    M, none = run["M"].astype(np.float64), run.get("none")
    w = ctx.pool_weight
    groups = [g for g in range(M.shape[1]) if g != none]
    phr = top_phrases(ctx, M, k=k_phr, none=none)
    MW = M * w[:, None]
    mass = MW.sum(0)
    out = {"k": len(groups), "n": int(M.shape[0])}
    # distinctness
    dz = [np.mean([p["z"] for p in phr[g][:5]]) if phr[g] else 0.0 for g in groups]
    out["distinct_median"], out["distinct_min"] = round(float(np.median(dz)), 2), round(float(np.min(dz)), 2)
    # coverage of top 3 phrases
    use_keys = {k: j for j, k in enumerate(ctx.phrase_keys)}
    cov = []
    X = ctx.X.tocsc()
    for g in groups:
        cols = [use_keys[p["key"]] for p in phr[g][:3]]
        has = (np.asarray(X[:, cols].sum(1)).ravel() > 0) if cols else np.zeros(M.shape[0], bool)
        cov.append(float((MW[:, g] * has).sum() / max(mass[g], 1e-12)))
    out["top3_coverage_median"], out["top3_coverage_min"] = round(float(np.median(cov)), 3), round(float(np.min(cov)), 3)
    # source one-sidedness
    shares = []
    for g in groups:
        s = {st: float(MW[ctx.stream == st, g].sum() / max(mass[g], 1e-12)) for st in data.STREAMS}
        top = max(s, key=s.get)
        shares.append((top, s[top]))
    U = M * (ctx.twin < 0)[:, None]                     # unweighted, every work once (as map_cap_check.py counts)
    shares_u = []
    for g in groups:
        s = {st: float(U[ctx.stream == st, g].sum() / max(U[:, g].sum(), 1e-12)) for st in data.STREAMS}
        top = max(s, key=s.get)
        shares_u.append((top, s[top]))
    out["one_sided_max_unweighted"] = round(max(v for _, v in shares_u), 3)
    out["one_sided_max_unweighted_stream"] = shares_u[int(np.argmax([v for _, v in shares_u]))][0]
    out["one_sided_max"] = round(max(v for _, v in shares), 3)
    out["one_sided_max_stream"] = shares[int(np.argmax([v for _, v in shares]))][0]
    out["groups_75pct_one_stream"] = int(sum(v >= 0.75 for _, v in shares))
    # sizes
    p = mass[groups] / mass[groups].sum()
    p = p[p > 0]
    out["size_entropy"] = round(float(-(p * np.log(p)).sum() / math.log(len(groups))), 4) if len(groups) > 1 else 1.0
    out["size_min_share"], out["size_max_share"] = round(float(p.min()), 4), round(float(p.max()), 4)
    top = M.max(1)
    out["unclear"] = round(float((top < 0.5).mean()), 4)
    out["unclear_w"] = round(float((w * (top < 0.5)).sum() / w.sum()), 4)
    if none is not None:
        out["none_share"] = round(float(M[:, none].mean()), 4)
        out["none_top_share"] = round(float((M.argmax(1) == none).mean()), 4)
    else:
        out["none_share"] = None
    out["groups"] = [{"g": int(g), "mass_share": round(float(mass[g] / mass[groups].sum()), 4),
                      "n_top1": int((M.argmax(1) == g).sum()),
                      "stream": shares[x][0], "stream_share": round(shares[x][1], 3),
                      "stream_unweighted": shares_u[x][0], "stream_share_unweighted": round(shares_u[x][1], 3),
                      "top3_coverage": round(cov[x], 3), "distinct": round(float(dz[x]), 2),
                      "phrases": phr[g]} for x, g in enumerate(groups)]
    return out
