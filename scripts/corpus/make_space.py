"""Step 4c: the map's space. Each lens centred, then CORAL with shrink 0.3, then unit length. Moved here from
research/rich-space/spaces.py and map/make_space.py on 3 Dec 2026.

  .venv/bin/python -I scripts/corpus/make_space.py [EMB.npy] [--shrink 0.3]     default emb-gemma-rich-full.npy

Why: with full text, papers find only papers (their shared academic style). Centring each lens removes the lenses'
mean difference; CORAL also matches each lens's covariance to the pooled one, which is what keeps papers together
once the means agree. Each lens's own covariance is first shrunk 30% toward the pooled one (podcasts have 184 fitted
items). The shrink was chosen in research/rich-space/notes.md: of the tested values (0.2 to 0.5) 0.3 was the one that
beat the titles space on every score at once with the highest paper coherence.

Fitted on the items with in_fit (the map's capped set), applied to every item. Writes, next to the input:
  space-<emb stem>-coral<shrink>.npy       rows in the ids order, float32, unit length (build_map.py --space reads it)
  space-<...>.ids.json, space-<...>.json   row ids; how it was made
  space-<...>-tf.npz                       lens means and per-lens maps, to place a free query as an item of each lens
"""
import argparse, json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W = os.path.join(ROOT, "corpus", "work")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
LENSES = paths.config()["lenses"]   # area.yaml


def _sqrts(C):
    w, U = np.linalg.eigh(C)
    w = np.maximum(w, 1e-9)
    return (U / np.sqrt(w)) @ U.T, (U * np.sqrt(w)) @ U.T


def fit(X, lens, fitmask, shrink=0.3):
    """Lens means and CORAL maps, fitted on the rows in fitmask. Returns (mu, M): {lens: mean}, {lens: d x d}."""
    X = X.astype(np.float32)
    mu = {L: X[fitmask & (lens == L)].mean(0) for L in LENSES if (lens == L).any()}
    Xc = X - np.stack([mu[L] for L in lens])
    d = X.shape[1]
    Call = np.cov(Xc[fitmask].T) + 1e-4 * np.eye(d)
    _, Call_sqrt = _sqrts(Call)
    M = {}
    for L in mu:
        CL = (1 - shrink) * np.cov(Xc[fitmask & (lens == L)].T) + shrink * Call
        M[L] = (_sqrts(CL)[0] @ Call_sqrt).astype(np.float32)
    return mu, M


def apply(X, lens, mu, M):
    Y = X.astype(np.float32) - np.stack([mu[L] for L in lens])
    out = np.zeros_like(Y)
    for L in M:
        m = lens == L
        out[m] = Y[m] @ M[L]
    return out / np.linalg.norm(out, axis=1, keepdims=True)


def load(emb):
    """The embedding rows aligned to corpus/items.jsonl, with the items."""
    items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
    stem = emb[:-4]
    idf = os.path.join(W, stem + ".ids.json")
    ids = json.load(open(idf if os.path.exists(idf) else os.path.join(W, "emb-ids.json")))
    row = {i: n for n, i in enumerate(ids)}
    X = np.load(os.path.join(W, emb))[[row[r["id"]] for r in items]]
    return items, X


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("emb", nargs="?", default="emb-gemma-rich-full.npy")
    ap.add_argument("--shrink", type=float, default=0.3)
    a = ap.parse_args()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from preflight import need
    need("make_space.py", [("corpus/items.jsonl", "make corpus"), (f"corpus/work/{a.emb}", "make embed (about 95 minutes on CPU)")])
    items, X = load(a.emb)
    lens = np.array([r["lens"] for r in items])
    fitmask = np.array([bool(r.get("in_fit")) for r in items])
    mu, M = fit(X, lens, fitmask, a.shrink)
    S = apply(X, lens, mu, M)
    name = f"space-{a.emb[:-4].removeprefix('emb-')}-coral{a.shrink:g}"
    np.save(os.path.join(W, name + ".npy"), S.astype(np.float32))
    json.dump([r["id"] for r in items], open(os.path.join(W, name + ".ids.json"), "w"))
    np.savez(os.path.join(W, name + "-tf.npz"), lenses=np.array(LENSES), mu=np.stack([mu[L] for L in LENSES]),
             M=np.stack([M[L] for L in LENSES]))
    src_meta = os.path.join(W, a.emb[:-4] + ".json")
    meta = {"emb": a.emb, "emb_meta": json.load(open(src_meta)) if os.path.exists(src_meta) else None,
            "tf": f"centre + coral{a.shrink:g}",
            "how": "each lens minus its mean over in_fit items; then each lens times inv_sqrt(cov_L shrunk "
                   f"{a.shrink:g} toward the pooled cov) @ sqrt(pooled cov), fitted on in_fit; then unit length",
            "fitted_on": int(fitmask.sum()), "rows": int(S.shape[0]), "dims": int(S.shape[1])}
    json.dump(meta, open(os.path.join(W, name + ".json"), "w"), indent=1)
    print(name, S.shape, "fitted on", int(fitmask.sum()))


if __name__ == "__main__":
    main()
