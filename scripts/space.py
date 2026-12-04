"""The meaning space shared by build_layout.py, build_neighbors.py and explore_space.py.

TF-IDF (sublinear tf, English + domain stop words) -> TruncatedSVD -> L2 normalised rows.
Optionally each lens's mean vector is removed ("lens-centred") so neighbours reflect topic more
than the genre of the text (abstracts vs titles vs HN headlines).
"""
import json
import re

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.preprocessing import normalize

from common import DERIVED, LENSES

# Words that are in nearly every item of this corpus (it was selected for being about AI), so they
# say nothing about where an item sits. Tested with and without in explore_space.py.
DOMAIN_STOP = """
ai llm llms genai gen generative model models language large based using use used new
""".split()

# Format words that only mark the kind of item (HN post types, talk formats, newsletter releases),
# and plain verbs and fillers that titles use whatever their topic.
FORMAT_STOP = """
hn ask tell launch workshop keynote fireside panel livestream ft feat pt ep episode podcast
quoting release keynotes track online let lets make makes making get gets getting go going need needs way ways thing
things really actually want wants did does doing
""".split()

# Words of the research-paper genre that every abstract uses whatever its topic.
GENRE_STOP = """
study studies paper propose proposed present presents findings results result participants
participant conducted conduct reveal reveals revealed suggest suggests implications insights
research researchers approach approaches method methods existing work works prior understanding
explore explores exploring examine examines investigate investigates investigated evaluate
evaluated evaluation analysis qualitative quantitative interviews interview semi structured
user users people
""".split()

# words of two or more characters; keeps 'gpt-5', 'node.js', 'c++'-like tokens together
TOKEN_PATTERN = r"(?u)\b[a-zA-Z][a-zA-Z0-9\-\+\.]*[a-zA-Z0-9\+]\b"

_CONTRACTIONS = [(r"\bcan't\b", "can not"), (r"\bwon't\b", "will not"), (r"n't\b", " not"),
                 (r"'(s|re|ve|ll|d|m)\b", "")]


def preprocess(text):
    """Lower case, straight apostrophes, contractions expanded ("don't" -> "do not") so they do
    not become topic words like 'don' or 'isn'."""
    t = (text or "").lower().replace("\u2019", "'").replace("\u2018", "'")
    for pat, rep_ in _CONTRACTIONS:
        t = re.sub(pat, rep_, t)
    return t


def make_vectorizer(stop_level, **kw):
    """TfidfVectorizer with this project's tokenisation and stop words."""
    args = dict(stop_words=stop_words(stop_level), token_pattern=TOKEN_PATTERN, preprocessor=preprocess,
                dtype=np.float32)
    args.update(kw)
    return TfidfVectorizer(**args)


def stop_words(level):
    """level 0: English only; 1: + domain + format; 2: + research genre words."""
    s = set(ENGLISH_STOP_WORDS)
    if level >= 1:
        s |= set(DOMAIN_STOP) | set(FORMAT_STOP)
    if level >= 2:
        s |= set(GENRE_STOP)
    return sorted(s)


def load_derived():
    items = json.load(open(DERIVED / "items.json"))
    abstracts = json.load(open(DERIVED / "abstracts.json"))
    news_text = json.load(open(DERIVED / "news_text.json"))
    return items, abstracts, news_text


# Event and newsletter names inside titles say where an item came from, not what it is about.
from common import EVENT_RE as _EVENT_RE  # noqa: E402
_NEWSLETTER_RE = re.compile(r"^\[AINews\]\s*|^Import AI \d+:\s*", re.I)


def feature_title(it):
    """Title for meaning: talk title without the speaker tail and event names, HN title without
    points, newsletter titles without their own name, Bluesky first line."""
    from common import feature_title_talk, norm_space
    if it["lens"] == "talks":
        if it["speakers"] or it["org"]:
            return norm_space(_EVENT_RE.sub(" ", it["clean_title"])).strip(" -:|\u2013\u2014")
        t = norm_space(_EVENT_RE.sub(" ", it["title"])).strip(" -:|\u2013\u2014")
        return feature_title_talk(t)
    if it["lens"] == "news":
        return _NEWSLETTER_RE.sub("", it["clean_title"])
    return it["clean_title"]


def texts_for(items, abstracts, news_text, mode):
    """mode 'full': title + abstract (research) + post text (news, when not a bare URL).
    mode 'titles': titles only for every lens (Bluesky posts: their first line)."""
    out = []
    for it in items:
        t = feature_title(it)
        if mode == "full":
            if it["lens"] == "research":
                t = f"{t}. {abstracts.get(it['id'], '')}"
            elif it["lens"] == "news" and it["id"] in news_text:
                body = news_text[it["id"]]
                t = body if it["title_from_text"] else f"{t}. {body}"
        out.append(t)
    return out


def build_space(texts, stop_level=1, dims=100, min_df=2, max_df=0.5, ngram=(1, 2), seed=0):
    vec = make_vectorizer(stop_level, sublinear_tf=True, min_df=min_df, max_df=max_df, ngram_range=ngram)
    X = vec.fit_transform(texts)
    ok = np.asarray(X.getnnz(axis=1) > 0)
    svd = TruncatedSVD(n_components=dims, random_state=seed, algorithm="randomized", n_iter=7)
    Z = np.zeros((X.shape[0], dims), dtype=np.float32)
    Z[ok] = svd.fit_transform(X[ok]).astype(np.float32)
    Z[ok] = normalize(Z[ok])
    info = {"vocab": len(vec.vocabulary_), "empty_rows": int((~ok).sum()),
            "explained_variance": round(float(svd.explained_variance_ratio_.sum()), 4)}
    return Z, ok, info


def lens_center(Z, ok, lenses):
    """Remove each lens's mean vector and re-normalise."""
    Zc = Z.copy()
    for L in LENSES:
        m = (lenses == L) & ok
        Zc[m] -= Zc[m].mean(axis=0)
    Zc[ok] = normalize(Zc[ok])
    return Zc


def knn(Z, ok, k, mask_cols=None, chunk=1000):
    """Top-k cosine neighbours (rows are L2-normalised). Returns (idx, sim), excluding self.
    mask_cols: boolean array of allowed neighbour columns."""
    n = Z.shape[0]
    allowed = ok.copy() if mask_cols is None else (ok & mask_cols)
    idx = np.full((n, k), -1, dtype=np.int32)
    sim = np.zeros((n, k), dtype=np.float32)
    cols = np.where(allowed)[0]
    Zc = Z[cols]
    for s in range(0, n, chunk):
        S = Z[s:s + chunk] @ Zc.T
        for r in range(S.shape[0]):
            g = s + r
            row = S[r]
            if allowed[g]:
                row[np.searchsorted(cols, g)] = -np.inf
            kk = min(k, len(cols) - (1 if allowed[g] else 0))
            top = np.argpartition(-row, kk - 1)[:kk]
            top = top[np.argsort(-row[top])]
            idx[g, :kk] = cols[top]
            sim[g, :kk] = row[top]
    idx[~ok] = -1
    sim[~ok] = 0
    return idx, sim


def mixing(idx, ok, lenses, k=15):
    """Share of each item's k nearest neighbours that come from another lens, per lens, and the
    share expected if neighbours were drawn at random from all placed items."""
    n_ok = ok.sum()
    out = {}
    for L in LENSES:
        m = (lenses == L) & ok
        nb = idx[m, :k]
        other = (lenses[nb] != L).mean()
        expected = 1 - (m.sum() - 1) / (n_ok - 1)
        out[L] = {"other_lens_share": round(float(other), 3), "random_expectation": round(float(expected), 3),
                  "ratio": round(float(other / expected), 3)}
    allm = ok
    other = (lenses[idx[allm, :k]] != lenses[allm][:, None]).mean()
    out["all"] = {"other_lens_share": round(float(other), 3)}
    return out
