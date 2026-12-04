"""What a reader would see, from the reference run: D's own anchored layout as a PNG (runs/layout-region.png), the
spread of top memberships, the strongest overlaps between topics, and how many items only neighbours place.
Writes reader_view.json.
  .venv/bin/python -I research/map-stability/alternatives/D-topics-phrases/reader_view.py
"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, STUDY)
from harness import data  # noqa: E402
from harness import run as hrun  # noqa: E402
from analyse import extras_for  # noqa: E402
from plot_layout import plot_layout  # noqa: E402

ctx = data.load("now")
R = hrun.load_run(os.path.join(STUDY, "results", "runs", "D-topics-phrases", "ref.npz"))
ext, _ = extras_for("D-topics-phrases")
z = np.load(ext["ref"], allow_pickle=False)
n_phr = z["n_phr"]
w = ctx.pool_weight
out = {}
for lv in ("region", "cluster"):
    L = R["levels"][lv]
    M = L["M"].astype(float); xy = L["xy"]; labels = [str(x) for x in L["labels"]]
    tm = M.max(1)
    srt = np.sort(M, 1)[:, ::-1]
    bins = {"top_ge_0.8": float((tm >= 0.8).mean()), "0.5_to_0.8": float(((tm >= 0.5) & (tm < 0.8)).mean()),
            "under_0.5": float((tm < 0.5).mean()),
            "second_ge_0.25": float((srt[:, 1] >= 0.25).mean()),
            "three_or_more_at_0.15": float(((M >= 0.15).sum(1) >= 3).mean())}
    # overlap between topics: pool-weighted sum over items of min(m_a, m_b)
    k = M.shape[1]
    O = np.zeros((k, k))
    for a in range(0, len(M), 4000):
        Mb = M[a:a + 4000]; wb = w[a:a + 4000]
        O += np.einsum("i,ia,ib->ab", wb, Mb, Mb)
    np.fill_diagonal(O, 0)
    iu = np.dstack(np.unravel_index(np.argsort(-O, axis=None), O.shape))[0]
    pairs = []
    for a, b in iu:
        if a < b:
            pairs.append([labels[a], labels[b], round(float(O[a, b] / w.sum()), 4)])
        if len(pairs) == 6:
            break
    by_nn = n_phr == 0
    out[lv] = {"membership_spread": {k2: round(v, 4) for k2, v in bins.items()}, "top_overlaps": pairs,
               "placed_only_by_neighbours": int(by_nn.sum()),
               "size_by_mass": sorted([[labels[g], round(float((M[:, g] * w).sum() / w.sum()), 3)] for g in range(k)],
                                      key=lambda r: -r[1])[:4]}
    A = z[f"A_{lv}"]
    plot_layout(xy, M, A, labels, os.path.join(HERE, "runs", f"layout-{lv}.png"),
                f"D, anchored layout from topic mixtures ({lv}, k={k}); grey rings: placed only by neighbours", by_nn=by_nn)
json.dump(out, open(os.path.join(HERE, "reader_view.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
