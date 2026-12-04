"""Alternative A for the harness: a codebook frame (14 written regions and "none"), soft membership measured per item.

Three levels:
  twin     the cosine twin on every item: similarity of the item's one-line bge-base vector to each region's written
           description, softmax with T, tau and per-region offsets fitted once to Jev (twin.py), frozen in
           out/edition.npz (freeze.py)
  distil   a softmax regression on the item's one-line vector, trained once on Jev's answers for the sample, frozen
  jevfill  Jev's probabilities where Jev was asked about the item's exact text (the texts of this study's sample and
           the chapter-fix items, cached by text hash), the distilled twin elsewhere. With every item asked, this level
           would be "Jev on everything"; here most rows are still the distilled twin.
All three are functions of the item alone and the frozen edition: no fit, no seed, no draw. S1, S2, S3 and S5 can only
differ where an item's own input differs; S4 differs where the chapter fix changed an item's text or vector.
Positions (xy): anchored by the frame (freeze.py): sum over regions of membership x (anchor + local spread).
A preprint of a venue paper takes its venue paper's row, as in the baseline.
"""
import functools, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_items, item_text, text_hash, names, jpath, K  # noqa: E402

NAME = "A-codebook-jev"
SUITES = ("S1", "S2", "S3", "S4", "S5", "S5k")


@functools.lru_cache(None)
def edition():
    z = np.load(jpath("edition.npz"))
    return {k: z[k] for k in z.files}


@functools.lru_cache(None)
def jev_store():
    st = json.load(open(jpath("jev-main.json")))["answers"]
    nm = names("main")
    out = {}
    for h, a in st.items():
        v = np.array([a["p"].get(n, 0.0) for n in nm], dtype=np.float64)
        out[h] = v / v.sum()
    return out


@functools.lru_cache(None)
def _items(version):
    return load_items(version)


def softmax(Z):
    Z = Z - Z.max(1, keepdims=True)
    E = np.exp(Z)
    return E / E.sum(1, keepdims=True)


def twin(E):
    ed = edition()
    Z = np.column_stack([E @ ed["D"].T, np.full(len(E), float(ed["tau"]))]) / float(ed["T"]) + ed["bias"]
    return softmax(Z)


def fill_jev(M, ctx):
    items, st = _items(ctx.version), jev_store()
    M = M.copy()
    for i, k in enumerate(ctx.keys):
        h = text_hash(item_text(items[k]))
        if h in st:
            M[i] = st[h]
    return M


def layout(M, E, ed=None):
    ed = ed or edition()
    xy = M @ ed["anchors"]
    for g in range(M.shape[1]):
        xy += float(ed["s"]) * M[:, g:g + 1] * ((E - ed["mu"][g]) @ ed["P"][g].T)
    return xy


def fit(ctx, seed, fit_ids):
    from harness.api import Result
    E = ctx.raw().astype(np.float64)
    E /= np.linalg.norm(E, axis=1, keepdims=True)
    ed = edition()
    Mt = twin(E)
    X = np.column_stack([(E - ed["wmu"]) / ed["wsd"], np.ones(len(E))])
    Md = softmax(X @ ed["W"])
    Mj = fill_jev(Md, ctx)
    out = {}
    for lv, M in (("twin", Mt), ("distil", Md), ("jevfill", Mj)):
        M = M.copy()
        for i in np.where(ctx.twin >= 0)[0]:         # a preprint sits on its venue paper
            M[i] = M[ctx.twin[i]]
        Ei = E.copy()
        Ei[ctx.twin >= 0] = E[ctx.twin[ctx.twin >= 0]]
        out[lv] = Result(M=M.astype(np.float32), labels=names("main"), none=K, xy=layout(M, Ei).astype(np.float32))
    return out
