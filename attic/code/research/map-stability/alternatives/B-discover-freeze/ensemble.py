"""Step 1 of B: an ensemble of fits of the current pipeline (UMAP 10D, Ward, cut at 14 and 64), saved per fit.

Each fit is the baseline's group step (harness/methods/baseline.py) without the 2D layout: UMAP 10D on the fitted
rows of one capped draw, Ward, cut at 14 regions and 64 clusters; other rows take the majority of their 10 nearest
fitted rows in 10D after UMAP transform; a preprint of a venue paper takes its venue paper's group.

  OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 nice -n 10 .venv/bin/python -I .../B-discover-freeze/ensemble.py EDITION

Editions (draw tag None = the corpus's own draw; other tags are build_corpus.py's draw with that seed tag):
  now-a    now, draws [None, b1..b4] x seeds [42, 1001, 1002, 1003]      (the reference edition)
  now-b    now, draws [b5..b9] x seeds [2001..2004]                       (an independent edition, same data)
  snap     the snapshot before the chapter fix, the same draws and seeds as now-a
  s5       items up to 2026-09, draw made again on them, the same draw tags and seeds as now-a
Writes work/ens-EDITION/keys.npy, fit-DRAW-SEED.npz (region, cluster labels per row, secs, fit rows).
"""
import collections, gc, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, STUDY)
from harness import data  # noqa: E402

LEVELS = {"region": 14, "cluster": 64}
EDITIONS = {
    "now-a": {"version": "now", "draws": [None, "b1", "b2", "b3", "b4"], "seeds": [42, 1001, 1002, 1003]},
    "now-b": {"version": "now", "draws": ["b5", "b6", "b7", "b8", "b9"], "seeds": [2001, 2002, 2003, 2004]},
    "snap": {"version": "snapshot", "draws": [None, "b1", "b2", "b3", "b4"], "seeds": [42, 1001, 1002, 1003]},
    "s5": {"version": "now", "until": "2026-09", "draws": [None, "b1", "b2", "b3", "b4"], "seeds": [42, 1001, 1002, 1003]},
}


def context(ed):
    spec = EDITIONS[ed]
    ctx = data.load(spec["version"])
    if "until" in spec:
        ctx = ctx.subset(np.where(ctx.month <= spec["until"])[0], redraw=True)
    return ctx


def fit10(ctx, seed, fit_ids):
    import umap
    from scipy.cluster.hierarchy import linkage, fcluster
    n = ctx.n
    fit = np.zeros(n, dtype=bool)
    fit[fit_ids] = True
    E = ctx.embedding(fit)
    fi, ri = np.where(fit)[0], np.where(~fit)[0]
    u10 = umap.UMAP(n_components=10, n_neighbors=30, min_dist=0.0, metric="cosine", random_state=seed).fit(E[fi])
    z = np.zeros((n, 10))
    z[fi] = u10.embedding_
    Z = linkage(z[fi], method="ward")
    labs = {lv: np.zeros(n, dtype=np.int16) for lv in LEVELS}
    for lv, k in LEVELS.items():
        labs[lv][fi] = fcluster(Z, k, criterion="maxclust") - 1
    if len(ri):
        z[ri] = u10.transform(E[ri])
        zf = z[fi]
        for a in range(0, len(ri), 100):
            part = ri[a:a + 100]
            d = ((z[part][:, None, :] - zf[None, :, :]) ** 2).sum(-1)
            near = np.argsort(d, axis=1)[:, :10]
            for lv in LEVELS:
                for row, j in zip(near, part):
                    labs[lv][j] = collections.Counter(labs[lv][fi[row]].tolist()).most_common(1)[0][0]
    for i in np.where(ctx.twin >= 0)[0]:
        for lv in LEVELS:
            labs[lv][i] = labs[lv][ctx.twin[i]]
    return labs


def main(ed):
    spec = EDITIONS[ed]
    out = os.path.join(HERE, "work", "ens-" + ed)
    os.makedirs(out, exist_ok=True)
    ctx = context(ed)
    np.save(os.path.join(out, "keys.npy"), ctx.keys)
    np.save(os.path.join(out, "in_fit.npy"), ctx.in_fit)
    for d in spec["draws"]:
        fit_ids = ctx.default_fit() if d is None else ctx.redraw(d)
        for s in spec["seeds"]:
            f = os.path.join(out, f"fit-{d or 'corpus'}-{s}.npz")
            if os.path.exists(f):
                continue
            t = time.time()
            labs = fit10(ctx, s, fit_ids)
            secs = time.time() - t
            np.savez_compressed(f, region=labs["region"], cluster=labs["cluster"], fit_ids=fit_ids, secs=secs)
            print(f"{ed} draw={d} seed={s} n={ctx.n} fit={len(fit_ids)} {secs:.0f} s", flush=True)
            gc.collect()


if __name__ == "__main__":
    for ed in sys.argv[1:]:
        main(ed)
