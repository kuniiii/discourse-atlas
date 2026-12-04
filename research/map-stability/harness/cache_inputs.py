"""Build the cached inputs for both corpus versions: centred embedding, PCA-50, kNN (k=30), item x phrase matrix.

  OMP_NUM_THREADS=2 nice -n 10 .venv/bin/python -I research/map-stability/harness/cache_inputs.py
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harness import data  # noqa: E402

for v in ("now", "snapshot"):
    ctx = data.load(v)
    for name in ("emb", "pca50", "knn", "X"):
        t = time.time()
        x = getattr(ctx, name)
        shape = x[0].shape if isinstance(x, tuple) else x.shape
        print(v, name, shape, f"{time.time() - t:.1f} s", flush=True)
    idx, sim = ctx.knn
    print(v, "n", ctx.n, "fit", int(ctx.in_fit.sum()), "kept phrases", len(ctx.phrase_keys), "usable", int(ctx.usable.sum()),
          "mean cosine of the 30th neighbour", round(float(sim[:, -1].mean()), 3))
