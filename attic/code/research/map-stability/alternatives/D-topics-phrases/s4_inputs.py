"""How much the phrase input itself differs between the snapshot and now (S4), matched by stable key.
Prints counts; writes s4_inputs.json.
  .venv/bin/python -I research/map-stability/alternatives/D-topics-phrases/s4_inputs.py
"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from harness import data  # noqa: E402
import d_topics as D  # noqa: E402

a, b = data.load("now"), data.load("snapshot")
Xa, ka = D.phrase_matrix(a); Xb, kb = D.phrase_matrix(b)
sa, sb = set(ka.tolist()), set(kb.tolist())
common = sorted(sa & sb)
ca = {k: j for j, k in enumerate(ka)}; cb = {k: j for j, k in enumerate(kb)}
pb = {k: i for i, k in enumerate(b.keys)}
ia = np.array([i for i, k in enumerate(a.keys) if k in pb]); ib = np.array([pb[a.keys[i]] for i in ia])
def rowsets(X, keys, rows):
    X = X.tocsr(); out = []
    for r in rows:
        out.append(frozenset(keys[X.indices[X.indptr[r]:X.indptr[r + 1]]].tolist()))
    return out
RA, RB = rowsets(Xa, ka, ia), rowsets(Xb, kb, ib)
diff = np.array([x != y for x, y in zip(RA, RB)])
w = a.pool_weight[ia]
out = {"usable_phrases_now": len(ka), "usable_phrases_snapshot": len(kb), "only_now": len(sa - sb),
       "only_snapshot": len(sb - sa), "matched_items": int(len(ia)),
       "items_whose_usable_phrase_set_differs": int(diff.sum()),
       "share_pool_weighted": round(float(w[diff].sum() / w.sum()), 4),
       "by_stream": {s: int((diff & (a.stream[ia] == s)).sum()) for s in data.STREAMS},
       "pool_weight_changed": int((np.abs(a.pool_weight[ia] - b.pool_weight[ib]) > 1e-6).sum())}
json.dump(out, open(os.path.join(HERE, "s4_inputs.json"), "w"), indent=1)
print(json.dumps(out, indent=1))

# ---- frozen frame across the version change: topics and idf fitted on the snapshot, now's items placed with them
import scipy.sparse as sp  # noqa: E402
from sklearn.metrics import adjusted_rand_score  # noqa: E402
sys.path.insert(0, HERE)
from analyse import tv_aligned, load_runs  # noqa: E402
rows, rw = D.fit_rows(b, b.default_fit(), "pool")
dfw = np.asarray(Xb[rows].T @ rw).ravel(); N = rw.sum()
idf = np.log((1 + N) / (1 + dfw)) + 1
# now's items in the snapshot's phrase columns (phrases only in now are dropped)
cols_now = np.array([ca.get(k, -1) for k in kb])
keep = cols_now >= 0
P = sp.csr_matrix((np.ones(keep.sum()), (cols_now[keep], np.where(keep)[0])), shape=(len(ka), len(kb)))
Xa_in_b = (Xa @ P).tocsr()
tf = lambda X: D._l2rows((X @ sp.diags(idf)).tocsr())
Ref = load_runs("D-topics-phrases")["ref"]["levels"]
n_now = np.asarray(Xa_in_b.sum(1)).ravel()
froz = {"phrase_links_lost_now": int(Xa.sum() - Xa_in_b.sum())}
for lv, k in (("region", 14), ("cluster", 64)):
    H, W_of, _ = D.nmf(tf(Xb), rows, rw, k, seed=42)
    M, _ = D.memberships(a, W_of(tf(Xa_in_b)), n_now)
    Ms, _ = D.memberships(b, W_of(tf(Xb)), np.asarray(Xb.sum(1)).ravel())
    Mr = Ref[lv]["M"].astype(float)
    # (1) the frozen frame: snapshot's own memberships vs now's items placed in the snapshot frame (matched items)
    tv1 = tv_aligned(Ms[ib], M[ia])
    # (2) refit on now (the reference) vs the frozen snapshot frame, on now's items
    tv2 = tv_aligned(Mr, M)
    froz[lv] = {"frozen_snapshot_vs_now_in_frozen_frame": {"ari": round(float(adjusted_rand_score(Ms[ib].argmax(1), M[ia].argmax(1))), 4),
                                                              "tv": round(float(tv1.mean()), 4),
                                                              "items_top1_changed": int((Ms[ib].argmax(1) != M[ia].argmax(1)).sum())},
                "refit_now_vs_frozen_snapshot_frame": {"ari": round(float(adjusted_rand_score(Mr.argmax(1), M.argmax(1))), 4),
                                                        "tv": round(float(tv2.mean()), 4)}}
out["frozen_frame"] = froz
json.dump(out, open(os.path.join(HERE, "s4_inputs.json"), "w"), indent=1)
print(json.dumps(froz, indent=1))
