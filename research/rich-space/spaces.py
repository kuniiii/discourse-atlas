"""Build a space from embedding files plus a transform, and score it.

A variant is a dict:
  {"src": "bge-base-full"}                                  one file, emb/<src>.npy
  {"src": ["bge-base-title", "bge-base-body"], "w": 0.5}    blend: w*a + (1-w)*b, then unit length
  {"tf": "centre" | "none" | "abtt3" | "inlp2" | "coral"}   transform (default centre)

Transforms (all fitted on the items the map fits on, in_fit, and applied to every item; a free query is
transformed "as if" it were an item of each lens, see Space.query):
  none     raw vectors
  centre   each lens minus its own mean (the current map's trick)
  abttK    centre, then remove the top K principal components (all-but-the-top)
  inlpK    centre, then K rounds of: fit a lens classifier (shrinkage LDA, 4 directions), project them out
  coralA   centre, then match each lens's covariance to the pooled one, "CORAL"; A (default 0.5) shrinks each
           lens's covariance toward the pooled one before the match (1 = no change)
"""
import hashlib, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import texts as T  # noqa: E402

ROOT = T.ROOT
LENSES = ["talks", "research", "news", "yc", "podcasts"]
ITEMS = T.load_items()
N = len(ITEMS)
LENS = np.array([r["lens"] for r in ITEMS])
FIT = np.array([bool(r.get("in_fit")) for r in ITEMS])
TWIN = np.array([bool(r.get("twin_of")) for r in ITEMS])
WORK = ~TWIN
_ids = json.load(open(os.path.join(HERE, "emb", "ids.json"))) if os.path.exists(os.path.join(HERE, "emb", "ids.json")) else None
assert _ids is None or _ids == [r["id"] for r in ITEMS], "emb/ids.json does not match corpus/items.jsonl: re-embed"


def unit(X):
    return X / np.linalg.norm(X, axis=-1, keepdims=True)


MASK = None  # set by restrict(): the rows of a sample


def load(src):
    X = np.load(os.path.join(HERE, "emb", src + ".npy")).astype(np.float32)
    if MASK is not None and len(X) == len(MASK):
        X = X[MASK]
    return X


def sample_mask(seed=0, per_lens=None):
    """The model-comparison sample: a fixed random draw per lens (podcasts all), the same for every model."""
    per_lens = per_lens or {"talks": 600, "research": 1500, "news": 900, "yc": 600, "podcasts": 184}
    rng = np.random.default_rng(seed)
    m = np.zeros(N, bool)
    for L, k in per_lens.items():
        idx = np.where(LENS == L)[0]
        m[rng.choice(idx, min(k, len(idx)), replace=False)] = True
    return m


def restrict(mask):
    """Score on a sample only: every module-level per-item array is cut to the mask."""
    global MASK, ITEMS, N, LENS, FIT, TWIN, WORK, HASBODY, REGION, TOPICS, _LI, _RIX
    MASK = mask
    ITEMS = [r for r, k in zip(ITEMS, mask) if k]
    N = len(ITEMS)
    LENS, FIT, TWIN, WORK, HASBODY, REGION = LENS[mask], FIT[mask], TWIN[mask], WORK[mask], HASBODY[mask], REGION[mask]
    FIT = FIT | True  # the sample is small: centre on all of it
    TOPICS = [t for t, k in zip(TOPICS, mask) if k]
    _LI, _RIX = _LI[mask], _RIX[mask]


HASBODY = np.array([bool(T.body(r)) for r in ITEMS])  # with RICH_HN_MODE set, news items with HN text count too


def lift(title_src, full_src, alpha=None):
    """Items with no body (all of Hacker News): predict their full-text vector from their title vector with a ridge
    map fitted on the items that have both (each lens centred on its own fitted items, lenses weighted equally).
    alpha is picked on a 20% hold-out by mean cosine with the true full-text vector."""
    A, B = load(title_src), load(full_src)
    Ac, Bc = A.copy(), B.copy()
    for L in LENSES:
        m = LENS == L
        Ac[m] -= A[FIT & m].mean(0)
        Bc[m] -= B[FIT & m].mean(0)
    tr = np.where(HASBODY & FIT)[0]
    w = np.array([1.0 / (LENS[tr] == L).sum() for L in LENS[tr]])
    rng = np.random.default_rng(0)
    ho = rng.random(len(tr)) < 0.2

    def fit(idx, a):
        sw = np.sqrt(w[idx] / w[idx].mean())[:, None]
        X, Y = Ac[tr[idx]] * sw, (Bc[tr[idx]] - Ac[tr[idx]]) * sw  # learn the change from title to full text,
        return np.eye(X.shape[1]) + np.linalg.solve(X.T @ X + a * np.eye(X.shape[1]), X.T @ Y)  # shrunk toward none

    if alpha is None:
        best = None
        for a in (1, 10, 100, 300, 1000, 3000):
            Wt = fit(~ho, a)
            c = float(np.mean(np.sum(unit(Ac[tr[ho]] @ Wt) * unit(Bc[tr[ho]]), 1)))
            if best is None or c > best[1]:
                best = (a, c)
        alpha = best[0]
        LIFT_INFO[(title_src, full_src)] = {"alpha": alpha, "holdout_cos": round(best[1], 3),
                                            "title_vs_full_cos": round(float(np.mean(np.sum(unit(Ac[tr[ho]]) * unit(Bc[tr[ho]]), 1))), 3)}
    Wt = fit(np.ones(len(tr), bool), alpha)
    out = B.copy()
    nb = ~HASBODY
    for L in LENSES:
        m = nb & (LENS == L)
        if m.any():
            out[m] = A[FIT & (LENS == L)].mean(0) + unit(Ac[m] @ Wt) * np.linalg.norm(Ac[m], axis=1, keepdims=True)
    return out


LIFT_INFO = {}


def base(v):
    if "lift" in v:
        X = lift(v["lift"], v["src"])
    elif isinstance(v["src"], list):
        a, b = load(v["src"][0]), load(v["src"][1])
        X = unit(v["w"] * a + (1 - v["w"]) * b)
    else:
        X = load(v["src"])
    for L, src in (v.get("rows") or {}).items():  # {"talks": file, "news": file}: that lens's rows from another file
        m = LENS == L
        X[m] = load(src)[m]
    return X


def inv_sqrt(C):
    w, U = np.linalg.eigh(C)
    return (U / np.sqrt(np.maximum(w, 1e-9))) @ U.T, (U * np.sqrt(np.maximum(w, 1e-9))) @ U.T


class Space:
    def __init__(self, v):
        self.v = v
        tf = v.get("tf", "centre")
        X = base(v)
        self.mu = {L: X[FIT & (LENS == L)].mean(0) for L in LENSES} if tf != "none" else {L: 0 for L in LENSES}
        self.P = None  # projection applied after centring (d x d), or None
        self.M = {}    # per-lens linear map (coral)
        Xc = self.transform(X, LENS)  # centred only: P and M are not set yet
        if tf.startswith("abtt"):
            k = int(tf[4:])
            F = Xc[FIT]
            _, _, Vt = np.linalg.svd(F - F.mean(0), full_matrices=False)
            D = Vt[:k]
            self.P = np.eye(X.shape[1], dtype=np.float32) - D.T @ D
        elif tf.startswith("inlp"):
            from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA
            k = int(tf[4:])
            P = np.eye(X.shape[1], dtype=np.float32)
            F, y = Xc[FIT], LENS[FIT]
            for _ in range(k):
                lda = LDA(solver="eigen", shrinkage="auto").fit(F @ P, y)
                D = np.linalg.qr(lda.scalings_[:, :len(LENSES) - 1])[0].T  # orthonormal discriminant directions
                D = D @ P  # keep them inside the current subspace
                D = np.linalg.qr(D.T)[0].T
                P = P - D.T @ D
            self.P = P.astype(np.float32)
        elif tf.startswith("coral"):
            F = Xc[FIT]
            Call = np.cov(F.T) + 1e-4 * np.eye(X.shape[1])
            _, Call_sqrt = inv_sqrt(Call)
            for L in LENSES:
                FL = Xc[FIT & (LENS == L)]
                a = float(tf[5:] or 0.5)  # shrink each lens's covariance toward the pooled one (podcasts: 184 items)
                CL = (1 - a) * np.cov(FL.T) + a * Call
                CL_isqrt, _ = inv_sqrt(CL)
                self.M[L] = (CL_isqrt @ Call_sqrt).astype(np.float32)
        self.X = unit(self.transform(X, LENS))

    def transform(self, X, lens):
        tf = self.v.get("tf", "centre")
        if tf == "none":
            return X
        Y = X - np.stack([self.mu[L] for L in lens])
        if self.P is not None:
            Y = Y @ self.P
        if self.M:
            Y = np.concatenate([Y[lens == L] @ self.M[L] for L in LENSES])[np.argsort(np.concatenate([np.where(lens == L)[0] for L in LENSES]))]
        return Y

    def query(self, q):
        """A free query (raw model vector), placed as if it were an item of each lens: {lens: unit vector}."""
        return {L: unit(self.transform(q[None, :], np.array([L]))[0]) for L in LENSES}


# ------------------------------------------------------------------------------------------------- scoring

def _cb_text(r):  # copy of research/map-stability/alternatives/A-codebook-jev/common.py item_text
    head = {"talks": "Conference talk", "research": "Research paper", "news": "News item", "yc": "Y Combinator company",
            "podcasts": "Podcast episode"}[r["lens"]]
    if r["lens"] == "research":
        head += f" ({r.get('venue')})"
    elif r["lens"] in ("news", "podcasts"):
        head += f" ({r.get('source_label')})"
    body = (r.get("one_liner") or "") + (". " if r.get("one_liner") else "") + (r.get("text") or "")
    s = f"{head}: {r['title']}" + (f"\n{body[:600]}" if body.strip() else "")
    pts = [p for p in (r.get("core_points") or []) if p][:5]
    if pts:
        s += "\nKey points: " + "; ".join(pts)
    return s


_CB = json.load(open(os.path.join(ROOT, "research", "map-stability", "codebook", "v2", "out", "jev-v2c.json")))["answers"]
_P = [(_CB.get(hashlib.sha1(_cb_text(r).encode()).hexdigest()[:16]) or {}).get("p") for r in ITEMS]
REGION = np.array([max(p, key=p.get) if p else "" for p in _P], dtype=object)
REGION[np.array([("none" in x.lower()) or not x for x in REGION])] = ""  # no region: left out of the region score
_ip = json.load(open(os.path.join(ROOT, "corpus", "item_phrases.json")))
_PH = {p["key"]: p for p in json.load(open(os.path.join(ROOT, "corpus", "phrases.json")))["phrases"]}
TOPICS = [frozenset(k for k in _ip.get(r["id"], []) if _PH[k]["type"] == "topic" and _PH[k]["df"] < 400) for r in ITEMS]
K = 15


def density(X, k=10):
    """Each item's mean cosine with its k nearest works: how crowded its spot is (for CSLS)."""
    rows = np.arange(len(X))
    out = np.zeros(len(X), dtype=np.float32)
    for s in range(0, len(rows), 2048):
        r = rows[s:s + 2048]
        S = X[r] @ X.T
        S[np.arange(len(r)), r] = -9
        S[:, TWIN] = -9
        out[r] = np.sort(np.partition(-S, k, axis=1)[:, :k], axis=1).mean(1) * -1
    return out


def knn(X, k=K, rows=None, pen=None):
    """k nearest works (twins never neighbours) for each row in rows (default: every work).
    pen: optional per-item penalty subtracted from the cosine (CSLS: cos - r_j / 2; r_i does not change a ranking)."""
    rows = np.where(WORK)[0] if rows is None else rows
    out = np.zeros((len(rows), k), dtype=np.int64)
    for s in range(0, len(rows), 2048):
        r = rows[s:s + 2048]
        S = X[r] @ X.T
        if pen is not None:
            S -= pen[None, :]
        S[np.arange(len(r)), r] = -9
        S[:, TWIN] = -9
        nn = np.argpartition(-S, k, axis=1)[:, :k]
        o = np.argsort(-np.take_along_axis(S, nn, 1), axis=1)
        out[s:s + len(r)] = np.take_along_axis(nn, o, 1)
    return rows, out


# Regions are lopsided by lens (51% of YC companies sit in "AI business and jobs"), so a same-lens neighbour shares a
# region more often by lens alone. region_lift divides the observed agreement by the agreement expected if each
# neighbour were a random work of its own lens: 1.0 = no better than lens alone would give.
_REGS = sorted(set(REGION) - {""})
_RI = {r: n for n, r in enumerate(_REGS)}
_FREQ = np.zeros((len(LENSES), len(_REGS)))
for _a, _L in enumerate(LENSES):
    _m = (LENS == _L) & WORK & (REGION != "")
    for _r in REGION[_m]:
        _FREQ[_a, _RI[_r]] += 1
    _FREQ[_a] /= _FREQ[_a].sum()
_LI = np.array([LENSES.index(L) for L in LENS])
_RIX = np.array([_RI.get(r, -1) for r in REGION])


def score(X, csls=False):
    rows, nn = knn(X, pen=density(X) / 2 if csls else None)
    L = LENS[rows][:, None]
    other = LENS[nn] != L
    reg_ok = (REGION[rows] != "")[:, None] & (REGION[nn] != "")
    same_reg = (REGION[nn] == REGION[rows][:, None]) & reg_ok
    has_t = np.array([bool(TOPICS[i]) for i in rows])
    share_t = np.array([[bool(TOPICS[i] & TOPICS[j]) for j in row] for i, row in zip(rows, nn)])
    res = {}
    for Ln in LENSES + ["all"]:
        m = np.ones(len(rows), bool) if Ln == "all" else (LENS[rows] == Ln)
        mt = m & has_t
        mr = m & (REGION[rows] != "")
        o = other[m]
        res[Ln] = {
            "n": int(m.sum()),
            "other_lens": round(float(o.mean()), 3),
            "phrase": round(float(share_t[mt].mean()), 3),
            "region": round(float(same_reg[mr].sum() / reg_ok[mr].sum()), 3),
            # among the neighbours from other lenses only: is the mixing on topic?
            "region_xlens": round(float((same_reg & other)[mr].sum() / max(1, (reg_ok & other)[mr].sum())), 3),
            "phrase_xlens": round(float((share_t & other)[mt].sum() / max(1, other[mt].sum())), 3),
            # useful mixing: share of all 15 neighbours that are from another lens AND share the region
            "useful_mix": round(float((same_reg & other)[mr].mean()), 3),
            "region_lift": round(float(same_reg[mr].sum() / (_FREQ[_LI[nn[mr]], _RIX[rows[mr]][:, None]] * reg_ok[mr]).sum()), 2),
        }
    return res, (rows, nn)


def random_baseline(seed=0):
    rng = np.random.default_rng(seed)
    rows = np.where(WORK)[0]
    pool = np.where(WORK)[0]
    nn = rng.choice(pool, (len(rows), K))
    res = {}
    for Ln in ["research", "all"]:
        m = np.ones(len(rows), bool) if Ln == "all" else (LENS[rows] == Ln)
        r, n = rows[m], nn[m]
        ok = (REGION[r] != "")[:, None] & (REGION[n] != "")
        res[Ln] = {"other_lens": round(float((LENS[n] != LENS[r][:, None]).mean()), 3),
                   "region": round(float(((REGION[n] == REGION[r][:, None]) & ok).sum() / ok.sum()), 3),
                   "phrase": round(float(np.mean([np.mean([bool(TOPICS[i] & TOPICS[j]) for j in row]) for i, row in zip(r, n) if TOPICS[i]])), 3)}
    return res
