"""B, discover once then freeze: the harness method. It has no fitting step of its own.

The frame was discovered and frozen beforehand (ensemble.py, consensus.py, frame.py) on the reference edition
"now-a": 20 fits of the current pipeline (5 capped draws x 4 seeds), their consensus, and a frozen nearest-anchor
model on it (the 8,912 items of the corpus's draw are the anchors, each with its consensus membership). fit() only
applies the frozen frame: every item's membership comes from its 10 most similar anchors, using its own one-line
vector centred by the frozen lens means. Seeds and draws are not used, so S1, S2, S3 would be identical by
construction and are left out; the discovery step's own variation is measured edition against edition in editions.py.

Levels: "region" and "cluster" are the graded readout (the anchors' consensus shares, averaged and calibrated);
"region_vote" and "cluster_vote" the home readout (the anchors' consensus groups, voted and calibrated: the
probability that the consensus would put the item there).

Positions: also frozen. Each item sits at the position its vector had in the edition (the 8,912 anchors, the
edition's fitted items on corpus/map.json's layout) if its vector is an anchor's, else at the similarity-weighted
mean of its 10 nearest anchors.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
NAME = "B-discover-freeze"
SUITES = ("S4", "S5")
EDITION = os.environ.get("B_EDITION", "now-a")


def positions(X, anchors, k=10, tau=0.02):
    A, axy = anchors["X"].astype(np.float64), anchors["xy"].astype(np.float64)
    xy = np.zeros((len(X), 2))
    for a in range(0, len(X), 1000):
        S = X[a:a + 1000] @ A.T
        nn = np.argpartition(-S, k, axis=1)[:, :k]
        s = np.take_along_axis(S, nn, 1)
        w = np.exp((s - s.max(1, keepdims=True)) / tau)
        p = (w[:, :, None] * axy[nn]).sum(1) / w.sum(1, keepdims=True)
        exact = s.max(1) > 0.99999
        p[exact] = axy[nn[exact, s[exact].argmax(1)]]
        xy[a:a + 1000] = p
    return xy


def fit(ctx, seed, fit_ids):
    from harness.api import Result
    import frame
    fr = frame.load(EDITION)
    anchors = np.load(os.path.join(HERE, "work", f"anchors-{EDITION}.npz"))
    raw = ctx.raw()
    out, X = {}, None
    for lv in ("region", "cluster"):
        for ro, name in (("soft", lv), ("vote", lv + "_vote")):
            M, X = frame.apply(fr, raw, ctx.lens, lv, readout=ro)
            out[name] = Result(M=M.astype(np.float32), labels=fr[f"names_{lv}"].tolist())
    xy = positions(X, anchors).astype(np.float32)
    for lv in out:
        out[lv].xy = xy
    return out
