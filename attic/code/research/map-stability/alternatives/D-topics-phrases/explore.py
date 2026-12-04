"""Reference fits only: which model and weighting, before the suite. Prints time, topic phrases, size balance, the
share of items placed by phrases, and the harness's quality numbers plus NPMI coherence of each group's top phrases.

  OMP_NUM_THREADS=2 nice -n 10 .venv/bin/python -I research/map-stability/alternatives/D-topics-phrases/explore.py [names...]
"""
import json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from harness import data, metrics  # noqa: E402
import d_topics as D  # noqa: E402


def npmi(ctx, groups_phrases, top=10):
    """Mean pairwise NPMI of each group's top phrases over items (pool-weighted); a pair never seen together = -1."""
    w = ctx.pool_weight
    col = {k: j for j, k in enumerate(ctx.phrase_keys)}
    X = ctx.X.tocsc()
    N = w.sum()
    out = []
    for ph in groups_phrases:
        cols = [col[p] for p in ph[:top] if p in col]
        if len(cols) < 2:
            out.append(np.nan); continue
        S = X[:, cols].toarray()
        p1 = (S * w[:, None]).sum(0) / N
        P = (S * w[:, None]).T @ S / N
        vals = []
        for a in range(len(cols)):
            for b in range(a + 1, len(cols)):
                if P[a, b] <= 0:
                    vals.append(-1.0)
                else:
                    vals.append(np.log(P[a, b] / (p1[a] * p1[b])) / -np.log(P[a, b]))
        out.append(float(np.mean(vals)))
    return np.array(out)


def summarize(ctx, name, M, labels, extra):
    run = {"keys": ctx.keys, "M": M.astype(np.float32), "none": None}
    q = metrics.quality(run, ctx)
    co = npmi(ctx, [[p["key"] for p in g["phrases"]] for g in q["groups"]])
    print(f"\n== {name}: k={q['k']} distinct_med={q['distinct_median']} top3cov_med={q['top3_coverage_median']} "
          f"(min {q['top3_coverage_min']}) one_sided={q['one_sided_max']} ({q['one_sided_max_stream']}) "
          f"75pct={q['groups_75pct_one_stream']} size_ent={q['size_entropy']} size_max={q['size_max_share']} "
          f"unclear={q['unclear']} unclear_w={q['unclear_w']} npmi_med={np.nanmedian(co):.3f} {extra}")
    for g, lab, c in zip(q["groups"], labels, co):
        print(f"   {g['g']:2d} {g['mass_share']:.3f} n1={g['n_top1']:5d} {g['stream']}:{g['stream_share']:.2f} "
              f"npmi={c:.2f} H[{lab}] logodds[{', '.join(p['key'] for p in g['phrases'][:4])}]")
    return q, co


def main():
    ctx = data.load("now")
    want = sys.argv[1:] or ["nmf-tfidf-14"]
    X, keys = D.phrase_matrix(ctx)
    n_phr = np.asarray(X.sum(1)).ravel()
    rows, rw = D.fit_rows(ctx, ctx.default_fit(), "pool")
    for name in want:
        kind, weight, k = name.split("-")
        k = int(k)
        t = time.time()
        if kind == "nmf":
            T = D.tfidf(X, ctx.pool_weight, rows) if weight == "tfidf" else X.copy()
            if weight == "binl2":
                nrm = np.sqrt(np.asarray(X.sum(1)).ravel())
                T = (__import__("scipy.sparse").sparse.diags(1 / np.maximum(nrm, 1e-12)) @ X).tocsr()
            H, W_of, info = D.nmf(T, rows, rw, k, seed=42)
            Wp = W_of(T)
        else:
            H, W_of, info = D.lda(X, rows, rw, k, seed=42)
            Wp = W_of(X)
        secs = time.time() - t
        M, diag = D.memberships(ctx, Wp, n_phr)
        labels = D.labels_from_H(H, keys, 3)
        own = diag["ok"]
        extra = (f"secs={secs:.0f} info={info} placed_by_phrases={own.mean():.3f} "
                 f"hn_no_phrase={(~own[ctx.stream == 'hn']).mean():.3f} nn_src0={(diag['nn_src'] == 0).sum()} "
                 f"mean_alpha={diag['alpha'].mean():.3f}")
        summarize(ctx, name, M, labels, extra)


if __name__ == "__main__":
    main()
