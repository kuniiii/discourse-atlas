"""Corpus versions as a Context: stable keys, cached inputs, the capped draw and subsets.

Read-only on corpus/. Caches live in harness/cache/ (safe to delete; rebuilt on demand).
"""
import collections, glob, hashlib, json, os, random, re
import numpy as np
import scipy.sparse as sp

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)                                  # research/map-stability
ROOT = os.path.dirname(os.path.dirname(STUDY))                 # the project
CACHE = os.path.join(HERE, "cache")
CAP = 1500                                                     # as build_corpus.py
VERSIONS = {
    "now": {"dir": os.path.join(ROOT, "corpus"), "work": os.path.join(ROOT, "corpus", "work")},
    "snapshot": {"dir": os.path.join(ROOT, "corpus", "work", "attic-2026-12-02"),
                 "work": os.path.join(ROOT, "corpus", "work", "attic-2026-12-02")},
}
EMB = "emb-bge-base-en-v1.5-short.npy"
USABLE_TYPES = ("topic", "product", "method")                  # build_map.py's "usable" phrases
STREAMS = ("talks", "venue", "arxiv", "hn", "yc", "podcasts")


# ---------------------------------------------------------------- stable keys

_POD = None


def _podcast_guids():
    """Feed title -> guid, from the raw feeds (corpus/raw/spoken/*/episodes.json). Titles are unique there."""
    global _POD
    if _POD is None:
        _POD = {}
        for f in sorted(glob.glob(os.path.join(ROOT, "corpus", "raw", "spoken", "*", "episodes.json"))):
            for e in json.load(open(f)):
                t = (e.get("title") or "").strip()
                if t and e.get("guid"):
                    _POD.setdefault(t, set()).add(e["guid"])
    return _POD


def stable_key(r):
    """A key that survives rebuilds: HN objectID, arXiv id, DOI, YouTube id, YC slug, podcast guid, else the url."""
    sk = r.get("source_key")
    url = (r.get("url") or "").strip()
    if sk:
        return "doi:" + sk[4:].lower() if sk.startswith("doi:") else sk
    lens = r["lens"]
    if lens == "research":
        m = re.search(r"doi\.org/(.+)$", url)
        if m:
            return "doi:" + m.group(1).lower()
        m = re.search(r"arxiv\.org/abs/([0-9.]+)", url)
        if m:
            return "arxiv:" + m.group(1)
    if lens == "talks":
        m = re.search(r"(?:[?&]v=|youtu\.be/)([\w-]{11})", url)
        if m:
            return "yt:" + m.group(1)
    if lens == "yc":
        m = re.search(r"ycombinator\.com/companies/([^/?#]+)", url)
        if m:
            return "yc:" + m.group(1).lower()
    if lens == "podcasts":
        g = _podcast_guids().get((r.get("raw_title") or "").strip())
        if g and len(g) == 1:
            return "pod:" + next(iter(g))
    return "url:" + url


def stream_of(r):
    if r["lens"] == "research":
        return "arxiv" if r.get("venue") == "arXiv cs.HC" else "venue"
    return {"talks": "talks", "news": "hn", "yc": "yc", "podcasts": "podcasts"}[r["lens"]]


# ---------------------------------------------------------------- the capped draw (as build_corpus.py)

def draw(ids, venue, source_group, quarter, twin, tag=None):
    """build_corpus.py's capped draw on any set of items: returns (in_fit, pool_weight).

    tag=None reproduces the corpus's own draw (seed string "cap|STREAM|QUARTER"); any other tag gives another draw
    made the same way (seed string "cap|STREAM|QUARTER|TAG"). twin[i] >= 0 means item i is a preprint of a venue
    paper present in the same set (in_fit False, weight 0)."""
    n = len(ids)
    in_fit = twin < 0
    pool = np.where(twin < 0, 1.0, 0.0)
    for stream, pred in (("arxiv", lambda i: venue[i] == "arXiv cs.HC" and twin[i] < 0),
                         ("hn", lambda i: source_group[i] == "Hacker News")):
        S = [i for i in range(n) if pred(i)]
        if len(S) <= CAP:
            continue
        byq = collections.defaultdict(list)
        for i in S:
            byq[quarter[i]].append(ids[i])
        raw_alloc = {q: CAP * len(v) / len(S) for q, v in byq.items()}
        alloc = {q: int(a) for q, a in raw_alloc.items()}
        for q in sorted(byq, key=lambda q: -(raw_alloc[q] - alloc[q]))[:CAP - sum(alloc.values())]:
            alloc[q] += 1
        pick = set()
        for q in sorted(byq):
            seed = f"cap|{stream}|{q}" if tag is None else f"cap|{stream}|{q}|{tag}"
            pick |= set(random.Random(seed).sample(sorted(byq[q]), alloc[q]))
        for i in S:
            in_fit[i] = ids[i] in pick
            pool[i] = round(CAP / len(S), 4)
    return in_fit, pool


# ---------------------------------------------------------------- context

FIELDS = ("id", "lens", "source", "source_group", "venue", "month", "quarter", "title", "twin_of", "in_fit", "pool_weight")


def _sig(*paths):
    h = hashlib.sha1()
    for p in paths:
        st = os.stat(p)
        h.update(f"{p}|{st.st_size}|{int(st.st_mtime)}".encode())
    return h.hexdigest()[:10]


def _rows_sig(rows):
    return hashlib.sha1(np.ascontiguousarray(rows, dtype=np.int64).tobytes()).hexdigest()[:10]


class Context:
    """One corpus version (or a subset of one) as arrays a method can use.

    Per item (row order = items.jsonl order, or the subset's order):
      ids (corpus ids, NOT stable), keys (stable keys), lens, stream, source, source_group, venue, month, quarter,
      title, twin (row of the venue paper this preprint belongs to, -1 if none), in_fit (the corpus's capped draw,
      or the redraw for a subset), pool_weight.
    Inputs (lazy, cached):
      raw()               the bge-base embedding rows, float32, aligned to the rows
      embedding(fit)      centred by lens on the fitted items, then normalised; float64; exactly as build_map.py
      emb                 embedding(in_fit) as float32 (the canonical space; cached on disk for full versions)
      pca50               PCA-50 of emb (PCA fitted on the in_fit rows), float32
      knn                 (idx, sim): the 30 nearest rows of every row by cosine on emb, self excluded
      X                   CSR rows x kept phrases (binary); phrase_keys, phrase_type, phrase_df; usable (bool mask:
                          topic, product or method)
    """

    def __init__(self, version="now", _rows=None, _parent=None, redraw=False):
        self.version = version
        if _parent is None:
            V = VERSIONS[version]
            self.paths = {"items": os.path.join(V["dir"], "items.jsonl"), "emb": os.path.join(V["work"], EMB),
                          "emb_ids": os.path.join(V["work"], "emb-ids.json"),
                          "ip": os.path.join(V["dir"], "item_phrases.json"), "phrases": os.path.join(V["dir"], "phrases.json"),
                          "map": os.path.join(V["dir"], "map.json")}
            recs = []
            for line in open(self.paths["items"]):
                r = json.loads(line)
                r["_key"], r["_stream"] = stable_key(r), stream_of(r)
                recs.append({k: r.get(k) for k in FIELDS + ("_key", "_stream")})
            self.base_n = len(recs)
            self.rows = np.arange(len(recs))
            self.sig = _sig(self.paths["items"], self.paths["emb"])
            self._root = self
            self._recs = recs
        else:
            self.paths, self._root, self.base_n = _parent.paths, _parent._root, _parent.base_n
            self.rows = _parent.rows[_rows]
            self.sig = _parent.sig + "-" + _rows_sig(self.rows) + ("-rd" if redraw else "")
        recs = [self._root._recs[i] for i in self.rows]
        self.n = len(recs)
        self.ids = np.array([r["id"] for r in recs])
        self.keys = np.array([r["_key"] for r in recs])
        self.lens = np.array([r["lens"] for r in recs])
        self.stream = np.array([r["_stream"] for r in recs])
        self.source = np.array([r["source"] for r in recs])
        self.source_group = np.array([r["source_group"] for r in recs])
        self.venue = np.array([r["venue"] or "" for r in recs])
        self.month = np.array([r["month"] for r in recs])
        self.quarter = np.array([r["quarter"] for r in recs])
        self.title = [r["title"] for r in recs]
        pos = {r["id"]: i for i, r in enumerate(recs)}
        self.twin = np.array([pos.get(r["twin_of"], -1) if r.get("twin_of") else -1 for r in recs])
        self.in_fit = np.array([bool(r["in_fit"]) for r in recs])
        self.pool_weight = np.array([float(r["pool_weight"]) for r in recs])
        if _parent is not None:
            arx_w = CAP / max(CAP, int(((self._root.stream_all() == "arxiv") & (self._root.twin_all() < 0)).sum()))
            lost = np.array([bool(r.get("twin_of")) and r["twin_of"] not in pos for r in recs])
            self.pool_weight[lost] = round(arx_w, 4)       # a preprint whose venue paper is absent stands alone
        if redraw:
            self.in_fit, self.pool_weight = draw(self.ids, self.venue, self.source_group, self.quarter, self.twin)
        self._mem = {}

    # helpers on the full version, used for subsets
    def stream_all(self):
        return np.array([r["_stream"] for r in self._recs])

    def twin_all(self):
        pos = {r["id"]: i for i, r in enumerate(self._recs)}
        return np.array([pos.get(r["twin_of"], -1) if r.get("twin_of") else -1 for r in self._recs])

    def subset(self, rows, redraw=False):
        """A context of these rows only (as if the corpus held only them). redraw=True makes the capped draw again
        on the subset with the corpus's own seeds (what build_corpus.py would have done on that corpus)."""
        return Context(self.version, _rows=np.asarray(rows), _parent=self, redraw=redraw)

    def default_fit(self):
        return np.where(self.in_fit)[0]

    def redraw(self, tag):
        """Another capped draw of arXiv and HN, as build_corpus.py makes it, with seed tag `tag`. Returns fit rows."""
        f, _ = draw(self.ids, self.venue, self.source_group, self.quarter, self.twin, tag=tag)
        return np.where(f)[0]

    # ------------------------------------------------------------ embeddings
    def raw(self):
        if "raw" not in self._mem:
            ids = json.load(open(self.paths["emb_ids"]))
            row = {i: n for n, i in enumerate(ids)}
            E = np.load(self.paths["emb"], mmap_mode="r")
            self._mem["raw"] = np.asarray(E[[row[i] for i in self.ids]], dtype=np.float32)
        return self._mem["raw"]

    def embedding(self, fit):
        """Centred by lens on the fitted rows, normalised, float64: the same arithmetic as build_map.py --centre."""
        fit = _mask(fit, self.n)
        k = "emb64-" + _rows_sig(np.where(fit)[0])
        if k not in self._mem:
            for old in [x for x in self._mem if x.startswith("emb64-")]:
                del self._mem[old]                         # keep one float64 copy in memory
            E = self.raw().astype(np.float64)
            for L in sorted(set(self.lens)):
                E[self.lens == L] -= E[(self.lens == L) & fit].mean(0)
            E /= np.linalg.norm(E, axis=1, keepdims=True)
            self._mem[k] = E
        return self._mem[k]

    @property
    def emb(self):
        return self._cached("emb", lambda: self.embedding(self.in_fit).astype(np.float32))

    @property
    def pca50(self):
        def make():
            from sklearn.decomposition import PCA
            E = self.emb
            p = PCA(n_components=50, svd_solver="full").fit(E[self.in_fit])
            return p.transform(E).astype(np.float32)
        return self._cached("pca50", make)

    @property
    def knn(self):
        def make():
            E, k = self.emb, 30
            idx = np.zeros((self.n, k), dtype=np.int32)
            sim = np.zeros((self.n, k), dtype=np.float32)
            for a in range(0, self.n, 1000):
                S = E[a:a + 1000] @ E.T
                S[np.arange(S.shape[0]), np.arange(a, a + S.shape[0])] = -9
                nn = np.argpartition(-S, k, axis=1)[:, :k]
                v = np.take_along_axis(S, nn, 1)
                o = np.argsort(-v, axis=1)
                idx[a:a + 1000], sim[a:a + 1000] = np.take_along_axis(nn, o, 1), np.take_along_axis(v, o, 1)
            return np.stack([idx.astype(np.float32), sim])   # stored together; split below
        a = self._cached("knn30", make)
        return a[0].astype(np.int32), a[1]

    def knn_graph(self, symmetric=True):
        """The k=30 graph as a scipy CSR matrix of cosine similarities (max of both directions if symmetric)."""
        idx, sim = self.knn
        G = sp.csr_matrix((sim.ravel(), (np.repeat(np.arange(self.n), idx.shape[1]), idx.ravel())), shape=(self.n, self.n))
        return G.maximum(G.T) if symmetric else G

    # ------------------------------------------------------------ phrases
    def _phrases(self):
        if "X" not in self._mem:
            root = self._root
            if "Xfull" not in root._mem:
                ip = json.load(open(self.paths["ip"]))
                P = {p["key"]: p for p in json.load(open(self.paths["phrases"]))["phrases"] if p["keep"]}
                keys = sorted(P)
                col = {k: j for j, k in enumerate(keys)}
                r, c = [], []
                for i, rec in enumerate(root._recs):
                    for k in ip.get(rec["id"], []):
                        if k in col:
                            r.append(i); c.append(col[k])
                X = sp.csr_matrix((np.ones(len(r), dtype=np.float32), (r, c)), shape=(root.base_n, len(keys)))
                X.sum_duplicates(); X.data[:] = 1
                root._mem["Xfull"] = (X, keys, np.array([P[k]["type"] for k in keys]), np.array([int(P[k]["df"]) for k in keys]))
            X, keys, typ, df = root._mem["Xfull"]
            self._mem["X"] = (X[self.rows], keys, typ, df)
        return self._mem["X"]

    @property
    def X(self):
        return self._phrases()[0]

    @property
    def phrase_keys(self):
        return self._phrases()[1]

    @property
    def phrase_type(self):
        return self._phrases()[2]

    @property
    def phrase_df(self):
        return self._phrases()[3]

    @property
    def usable(self):
        return np.isin(self.phrase_type, USABLE_TYPES) & (self.phrase_df >= 3)

    # ------------------------------------------------------------ cache
    def _cached(self, name, make):
        if name in self._mem:
            return self._mem[name]
        os.makedirs(CACHE, exist_ok=True)
        f = os.path.join(CACHE, f"{self.version}-{self.sig}-{name}.npy")
        if os.path.exists(f):
            a = np.load(f)
        else:
            a = make()
            if self.rows.size == self.base_n:                # only full versions go to disk
                np.save(f, a)
        self._mem[name] = a
        return a


def _mask(fit, n):
    fit = np.asarray(fit)
    if fit.dtype == bool:
        return fit
    m = np.zeros(n, dtype=bool)
    m[fit] = True
    return m


def load(version="now"):
    return Context(version)
