#!/usr/bin/env python3
"""Two Vocabularies (proposal 01): which title words belong to builders, which to researchers, which to both.

Reads   data/derived/items.json (titles, links, sources) and data/derived/terms.json (only to cross-check n)
Writes  proposals/01-two-vocabularies/data.json

Every number the page shows is computed here or in the page's script from what is written here.

Method
- Titles only, on every side, so the sides compare on the same kind of text. The title text, the token
  pattern, the lower-casing and the stop list are imported from scripts/build_terms.py (the same ones that made
  terms.json): talk titles without the speaker tail and event names, HN titles without points, newsletter
  titles without their own name, Bluesky posts left out (they have no title).
- A word counts once per title (document share). Share = titles that contain the word / titled items on that
  side. Plurals are folded onto the singular when the singular also occurs in the corpus (agents -> agent).
- Words with at least MIN_TITLES titles on one side of a pair are kept. The chart draws a candidate set per pair
  (most used, most distinctive and most shared on either side); every kept word is in the lists and the search.
- Distinctive = weighted log-odds ratio with an informative Dirichlet prior (Monroe, Colaresi and Quinn 2008),
  the log_odds function of build_terms.py, prior = PRIOR_SCALE x the pooled counts of the two sides.

Run: .venv/bin/python proposals/01-two-vocabularies/build.py
"""
import collections
import json
import math
import pathlib
import re
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

# the stop list and tokenising helpers that made terms.json, imported so the printed list is the one used
from build_terms import PRIOR_SCALE, TERMS_STOP, TOKEN_PATTERN, feature_title, load_derived, log_odds, preprocess  # noqa: E402

STOP = set(TERMS_STOP)
TOKEN = re.compile(TOKEN_PATTERN)
MIN_TITLES = 5          # a word needs this many titles on at least one side of a pair
EQUAL_FACTOR = 1.5      # "about equal": neither side's share is more than 1.5 times the other's
TOP_K = 40              # per list: most used on each side, most distinctive each way, most shared
TELLING_PER_SIDE = 4    # large labels at load: the 4 most distinctive words each way ...
TELLING_SHARED = 3      # ... and the 3 most used words inside the equal band
Z_MIN = 1.96

# Words ending in s that are not plurals, so they are never folded (checked by hand against the fold list).
KEEP_S = ["canvas", "cerebras", "commons", "lives", "means", "news", "series", "species"]
KEEP_SUFFIX = ["ss", "us", "is", "ics"]  # and no word with one of these endings is folded (class, focus, analysis, ethics)
# Genre words: words that name the kind of title rather than its topic. They stay on the chart, set in grey.
# Chosen by hand, in two parts. (1) Frame verbs: from the -ing words that open at least GENRE_OPEN_SHARE of the
# titles they are in (at the start or after a colon; computed below), the vague frames. Method verbs from the
# same pool (evaluating, measuring, detecting, ...) say what was done, so they stay ink. (2) Title frames of
# talks and news. The build asserts that every frame verb really is in the computed pool.
GENRE_OPEN_SHARE = 0.5
GENRE_MIN_TITLES = 10
GENRE_FRAMES = ["bridging", "building", "characterizing", "designing", "empowering", "enabling", "enhancing",
                "examining", "exploring", "facilitating", "investigating", "leveraging", "navigating", "rethinking",
                "supporting", "understanding"]
GENRE_BY_HAND = ["dive", "guide", "intro", "introduction", "lesson", "say", "scratch", "stop"]

SIDES = {
    # key: (who, what the titles are, how the item list is ordered)
    "talks": {"name": "talk titles", "one": "talk title", "short": "talks", "lens": "talks", "who": "builders",
              "order": "most viewed first"},
    "papers": {"name": "paper titles", "one": "paper title", "short": "papers", "lens": "research", "who": "researchers",
               "order": "venue papers most cited first, then arXiv preprints newest first"},
    "news": {"name": "news titles", "one": "news title", "short": "news", "lens": "news", "who": "the news",
             "order": "Hacker News by points, then newsletters newest first"},
    "venue": {"name": "venue paper titles", "one": "venue paper title", "short": "venue papers", "lens": "research", "who": "venue papers",
              "order": "most cited first"},
    "arxiv": {"name": "arXiv titles", "one": "arXiv title", "short": "arXiv", "lens": "research", "who": "arXiv preprints",
              "order": "newest first"},
}
PAIRS = [
    {"id": "talks-papers", "a": "talks", "b": "papers", "label": "Talks vs papers",
     "a_words": "Builders' words", "b_words": "Researchers' words"},
    {"id": "talks-news", "a": "talks", "b": "news", "label": "Talks vs news",
     "a_words": "Builders' words", "b_words": "News words"},
    {"id": "news-papers", "a": "news", "b": "papers", "label": "News vs papers",
     "a_words": "News words", "b_words": "Researchers' words"},
    {"id": "venue-arxiv", "a": "venue", "b": "arxiv", "label": "Venue papers vs arXiv",
     "a_words": "Venue paper words", "b_words": "arXiv words"},
]
SIDE_CODE = {"talks": "t", "venue": "v", "arxiv": "a", "news": "n"}
OPENER = re.compile(r"(^|[:?!|]\s*|\s[-\u2013\u2014]\s*)$")


def side_of(it):
    """The one base side an item belongs to, or None when it has no usable title."""
    if it["title_from_text"] or not feature_title(it).strip():
        return None
    if it["lens"] == "talks":
        return "talks"
    if it["lens"] == "news":
        return "news"
    return "venue" if it["source_kind"] == "venue paper" else "arxiv"


def members(base, side):
    return base == side or (side == "papers" and base in ("venue", "arxiv"))


def tokens(text):
    """(token, start, end) on the preprocessed text, exactly as CountVectorizer in build_terms.py sees it."""
    t = preprocess(text)
    return t, [(m.group(0), m.start(), m.end()) for m in TOKEN.finditer(t)]


def main():
    items, _, _ = load_derived()
    terms = json.load(open(ROOT / "data/derived/terms.json"))

    titled = [(it, side_of(it)) for it in items]
    titled = [(it, s) for it, s in titled if s]

    # ---- pass 1: raw vocabulary (non-stop tokens) so a plural is folded only onto a singular that occurs
    tok_cache = {}
    raw = collections.Counter()
    for it, _ in titled:
        t, tk = tokens(feature_title(it))
        tok_cache[it["id"]] = (t, tk)
        raw.update(w for w, _, _ in tk if w not in STOP)

    def fold(w):
        if w in KEEP_S or w.endswith(tuple(KEEP_SUFFIX)):
            return w
        if len(w) > 4 and w.endswith("ies") and w[:-3] + "y" in raw:
            return w[:-3] + "y"
        if len(w) > 3 and w.endswith("s"):
            if w[:-1] in raw:
                return w[:-1]
            if w.endswith("es") and w[:-2] in raw:
                return w[:-2]
        return w

    # ---- pass 2: folded word sets per title, surface forms, and where a word opens a title
    words_of = {}
    forms = collections.defaultdict(collections.Counter)
    opens = collections.Counter()
    for it, _ in titled:
        t, tk = tok_cache[it["id"]]
        ws, first = set(), set()
        for w, a, _ in tk:
            if w in STOP:
                continue
            f = fold(w)
            if f in STOP:  # e.g. a plural whose singular is a stop word is not folded (fold checks raw), so rare
                continue
            forms[f][w] += 1
            if f not in ws and OPENER.search(t[:a]):
                first.add(f)
            ws.add(f)
        words_of[it["id"]] = ws
        opens.update(first)
    folded_pairs = sorted({(w, fold(w)) for w in raw if fold(w) != w})

    # ---- sides and their sizes
    side_items = {s: [it for it, b in titled if members(b, s)] for s in SIDES}
    n = {s: len(v) for s, v in side_items.items()}
    assert n["talks"] == terms["n_docs"]["talks"], (n["talks"], terms["n_docs"])
    assert n["papers"] == terms["n_docs"]["research"], (n["papers"], terms["n_docs"])
    assert n["news"] == terms["n_docs"]["news"], (n["news"], terms["n_docs"])
    assert n["venue"] + n["arxiv"] == n["papers"]

    df = {s: collections.Counter() for s in SIDES}
    for it, b in titled:
        for s in SIDES:
            if members(b, s):
                df[s].update(words_of[it["id"]])

    # ---- genre words
    titles_with = collections.Counter()
    for it, _ in titled:
        titles_with.update(words_of[it["id"]])
    genre_computed = sorted(w for w, c in titles_with.items()
                            if w.endswith("ing") and c >= GENRE_MIN_TITLES and opens[w] / c >= GENRE_OPEN_SHARE)
    for g in GENRE_FRAMES:
        assert g in genre_computed, f"frame verb {g!r} does not open half of its titles"
    for g in GENRE_BY_HAND:
        assert g in titles_with, f"hand genre word {g!r} not in any title"
    genre = set(GENRE_FRAMES) | set(GENRE_BY_HAND)

    # ---- pairs
    vocab_ids = {}
    vocab = []

    def wid(w):
        if w not in vocab_ids:
            vocab_ids[w] = len(vocab)
            vocab.append(w)
        return vocab_ids[w]

    pairs_out = []
    for P in PAIRS:
        A, B = P["a"], P["b"]
        nA, nB = n[A], n[B]
        allw = sorted(set(df[A]) | set(df[B]))
        ya = np.array([df[A][w] for w in allw])
        yb = np.array([df[B][w] for w in allw])
        prior = PRIOR_SCALE * (ya + yb)
        _, z = log_odds(ya, yb, prior)
        zmap = dict(zip(allw, z.tolist()))
        kept = [w for w in allw if max(df[A][w], df[B][w]) >= MIN_TITLES]
        sa = {w: df[A][w] / nA for w in kept}
        sb = {w: df[B][w] / nB for w in kept}

        def cls(w):
            ca, cb = df[A][w], df[B][w]
            if ca == 0:
                return "b0"   # in no title on side A: sits in the floor band of the x axis
            if cb == 0:
                return "a0"
            r = sa[w] / sb[w]
            if r >= EQUAL_FACTOR:
                return "a"
            if r <= 1 / EQUAL_FACTOR:
                return "b"
            return "eq"

        # candidates the chart draws: most used, most distinctive and most shared on either side
        by = lambda key, pool: sorted(pool, key=lambda w: (key(w), w))[:TOP_K]  # noqa: E731
        top_a = by(lambda w: -df[A][w], kept)
        top_b = by(lambda w: -df[B][w], kept)
        dist_a = by(lambda w: -zmap[w], [w for w in kept if zmap[w] >= Z_MIN and df[A][w] >= MIN_TITLES])
        dist_b = by(lambda w: zmap[w], [w for w in kept if zmap[w] <= -Z_MIN and df[B][w] >= MIN_TITLES])
        shared = by(lambda w: -min(sa[w], sb[w]), [w for w in kept if df[A][w] and df[B][w]])
        cand = set(top_a) | set(top_b) | set(dist_a) | set(dist_b) | set(shared)

        # the most telling words, set large at load (genre words never; they stay grey)
        tell_a = [w for w in dist_a if w not in genre][:TELLING_PER_SIDE]
        tell_b = [w for w in dist_b if w not in genre][:TELLING_PER_SIDE]
        tell_eq = sorted([w for w in kept if cls(w) == "eq" and w not in genre],
                         key=lambda w: (-math.sqrt(sa[w] * sb[w]), w))[:TELLING_SHARED]
        telling = tell_a + tell_b + tell_eq

        # label priority: telling words first, then the other candidates by their larger share, then the rest
        rest_c = sorted(cand - set(telling), key=lambda w: (-max(sa[w], sb[w]), w))
        rest = sorted(set(kept) - cand, key=lambda w: (-max(sa[w], sb[w]), w))
        order = telling + rest_c + rest
        rows = []
        for w in order:
            tier = 1 if w in telling else (2 if w in cand else 0)
            rows.append([wid(w), df[A][w], df[B][w], round(zmap[w], 2), cls(w), tier])
        counts = collections.Counter(cls(w) for w in kept)
        # default word: the most used word that both sides use, by the geometric mean of the two shares
        both = [w for w in kept if df[A][w] and df[B][w]]
        default = max(both, key=lambda w: (math.sqrt(sa[w] * sb[w]), w))
        pairs_out.append({**P, "nA": nA, "nB": nB, "default": wid(default), "words": rows,
                          "n_kept": len(kept), "n_cand": len(cand), "class_counts": dict(counts),
                          "telling": telling})
        print(f"{P['id']}: n {nA}/{nB}, kept {len(kept)}, drawn {len(cand)}, classes {dict(counts)}")
        print("   telling", telling, " default", default)
        print("   drawn genre", sorted(cand & genre))

    # ---- items: every titled item, ordered within each side the way the lists show them
    def order_key(it_b):
        it, b = it_b
        if b == "talks":
            return (0, -(it["views"] or -1), it["id"])
        if b == "venue":
            return (1, -(it["cites"] if it["cites"] is not None else -1), it["date"], it["id"])
        if b == "arxiv":
            return (2, "".join(chr(255 - ord(c)) for c in it["date"]), it["id"])  # newest first
        return (3, -(it["hn_points"] or -1), "".join(chr(255 - ord(c)) for c in it["date"]), it["id"])

    ordered = sorted(titled, key=order_key)
    idx_of = {it["id"]: k for k, (it, _) in enumerate(ordered)}
    items_out = []
    for it, b in ordered:
        sig = it["views"] if b == "talks" else it["cites"] if b in ("venue", "arxiv") else it["hn_points"]
        items_out.append([it["id"], SIDE_CODE[b], it["clean_title"], it["url"], it["date"], it["source_label"], sig])

    # postings: for each word any pair keeps, the items whose title contains it (sorted = list order)
    postings = [[] for _ in vocab]
    for it, _ in titled:
        for w in words_of[it["id"]]:
            if w in vocab_ids:
                postings[vocab_ids[w]].append(idx_of[it["id"]])
    for p in postings:
        p.sort()

    # check: every count the page shows equals the length of the list it opens
    side_of_idx = [row[1] for row in items_out]
    for P in pairs_out:
        for row in P["words"]:
            w = row[0]
            got_a = sum(1 for k in postings[w] if members({"t": "talks", "v": "venue", "a": "arxiv", "n": "news"}[side_of_idx[k]], P["a"]))
            got_b = sum(1 for k in postings[w] if members({"t": "talks", "v": "venue", "a": "arxiv", "n": "news"}[side_of_idx[k]], P["b"]))
            assert (got_a, got_b) == (row[1], row[2]), (vocab[w], got_a, got_b, row)

    words_out = []
    for w in vocab:
        fs = forms[w]
        label = sorted(fs, key=lambda f: (-fs[f], len(f), f))[0]  # the form titles use most
        words_out.append({"w": w, "label": label, "forms": sorted(fs), "genre": w in genre})

    # ---- facts for the page's notes (all computed)
    def date_range(s):
        ds = sorted(it["date"] for it in side_items[s])
        return [ds[0], ds[-1]]

    def median(xs):
        xs = sorted(xs)
        m = len(xs) // 2
        return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2

    dup_titles = collections.Counter(it["clean_title"].strip().lower() for it in side_items["papers"])
    kinds_of_title = collections.defaultdict(set)
    for it in side_items["papers"]:
        kinds_of_title[it["clean_title"].strip().lower()].add(it["source_kind"])
    dup_venue_arxiv = [t for t, c in dup_titles.items() if c > 1 and kinds_of_title[t] == {"venue paper", "preprint"}]
    dups_venue_arxiv = len(dup_venue_arxiv)
    # on the papers side both copies of such a title count: these rows sit inside n papers
    dups_rows = sum(dup_titles[t] for t in dup_venue_arxiv)
    sides_out = {}
    for s, meta in SIDES.items():
        its = side_items[s]
        sides_out[s] = {**meta, "n": n[s], "dates": date_range(s),
                        "median_words": median([len(words_of[it["id"]]) for it in its]),
                        "kinds": dict(collections.Counter(it["source_kind"] for it in its))}
    left_out = {
        "bluesky_without_title": sum(1 for it in items if it["title_from_text"]),
        "talks_without_title": sum(1 for it in items if it["lens"] == "talks" and not side_of(it)),
    }
    synonyms = {w: {s: df[s][w] for s in ("talks", "papers", "news")} for w in ("eval", "evaluation")}

    out = {
        "what": "Two Vocabularies: title words placed by the share of titles that use them on two sides.",
        "script": "proposals/01-two-vocabularies/build.py",
        "meta": {
            "min_titles": MIN_TITLES, "equal_factor": EQUAL_FACTOR, "top_k": TOP_K, "z_min": Z_MIN,
            "telling_per_side": TELLING_PER_SIDE, "telling_shared": TELLING_SHARED, "prior_scale": PRIOR_SCALE,
            "stop": sorted(TERMS_STOP), "keep_s": KEEP_S, "keep_suffix": KEEP_SUFFIX, "n_folded": len(folded_pairs),
            "genre_computed": genre_computed, "genre_frames": GENRE_FRAMES, "genre_by_hand": GENRE_BY_HAND,
            "genre_topic_verbs": [w for w in genre_computed if w not in GENRE_FRAMES],
            "genre_open_share": GENRE_OPEN_SHARE, "genre_min_titles": GENRE_MIN_TITLES,
            "left_out": left_out, "dups_venue_arxiv": dups_venue_arxiv, "dups_rows": dups_rows, "synonyms": synonyms,
            "n_items": len(items_out), "n_words": len(vocab),
        },
        "sides": sides_out,
        "pairs": pairs_out,
        "words": words_out,
        "postings": postings,
        "items": items_out,
    }
    path = HERE / "data.json"
    path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    size = path.stat().st_size
    print(f"sides {n}; words {len(vocab)}; items {len(items_out)}; folded {len(folded_pairs)} plurals")
    print("genre computed", genre_computed)
    print("median content words", {s: sides_out[s]["median_words"] for s in SIDES})
    print("dups venue+arxiv", dups_venue_arxiv, "rows on the papers side", dups_rows, "synonyms", synonyms)
    print(f"data.json {size / 1e6:.2f} MB")
    assert size < 2.5e6, "data.json must stay under 2.5 MB"


if __name__ == "__main__":
    main()
