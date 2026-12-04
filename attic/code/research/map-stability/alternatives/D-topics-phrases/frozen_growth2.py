"""Monthly growth with a frozen frame: topics and idf fitted once on items up to 2026-09 (draw made again), then
(a) the old items placed in the old corpus, (b) the same items placed after Oct and Nov arrive (now's neighbours).
The only path for an old item to move is the neighbour blend. Writes frozen_growth2.json.
"""
import json, os, sys
import numpy as np
import scipy.sparse as sp
from sklearn.metrics import adjusted_rand_score
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from harness import data  # noqa: E402
import d_topics as D  # noqa: E402
from analyse import tv_aligned  # noqa: E402

now = data.load("now")
old_rows = np.where(now.month <= "2026-09")[0]
old = now.subset(old_rows, redraw=True)
Xo, _ = D.phrase_matrix(old); Xn, _ = D.phrase_matrix(now)
rows, rw = D.fit_rows(old, old.default_fit(), "pool")
idf = np.log((1 + rw.sum()) / (1 + np.asarray(Xo[rows].T @ rw).ravel())) + 1
tf = lambda X: D._l2rows((X @ sp.diags(idf)).tocsr())
pos = {k: i for i, k in enumerate(now.keys)}
ia = np.array([pos[k] for k in old.keys])
out = {"old_items": int(len(ia))}
for lv, k in (("region", 14), ("cluster", 64)):
    H, W_of, _ = D.nmf(tf(Xo), rows, rw, k, seed=42)
    Ma, _ = D.memberships(old, W_of(tf(Xo)), np.asarray(Xo.sum(1)).ravel())
    Mb, _ = D.memberships(now, W_of(tf(Xn)), np.asarray(Xn.sum(1)).ravel())
    Mb = Mb[ia]
    tv = 0.5 * np.abs(Ma - Mb).sum(1)          # same topics, no alignment needed
    out[lv] = {"tv_mean": round(float(tv.mean()), 4), "tv_p99": round(float(np.quantile(tv, 0.99)), 4),
               "items_top1_changed": int((Ma.argmax(1) != Mb.argmax(1)).sum()),
               "ari": round(float(adjusted_rand_score(Ma.argmax(1), Mb.argmax(1))), 4)}
json.dump(out, open(os.path.join(HERE, "frozen_growth2.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
