"""layout.json, layout_titles.json and neighbors.json: where items sit by meaning.

- layout.json: TF-IDF on full text (title + abstract for research, + post text for news when it
  is not a bare URL), sublinear tf, English + domain + format + research-genre stop words,
  TruncatedSVD 100 dims, rows L2-normalised, each lens's mean removed (lens-centred), UMAP cosine.
- layout_titles.json: the same on titles only for every lens, not centred.
- neighbors.json: per item, its 5 nearest items in each other lens in the "ensemble" space (the
  full-text and titles spaces side by side, so cosine = mean of the two cosines). See
  space_eval.json and README.md for why.

Run after build_items.py: .venv/bin/python scripts/build_layout.py
"""
import numpy as np
from sklearn.preprocessing import normalize

from common import LENSES, dump
from explore_space import theme_purity
from space import (DOMAIN_STOP, FORMAT_STOP, GENRE_STOP, TOKEN_PATTERN, build_space, knn,
                   lens_center, load_derived, make_vectorizer, mixing, texts_for)

SEED = 42
UMAP_PARAMS = dict(n_neighbors=30, min_dist=0.1, metric="cosine", n_components=2, random_state=SEED,
                   compatibility_layout=True)
DIMS = 100
STOP_LEVEL = 2
TFIDF = dict(sublinear_tf=True, min_df=2, max_df=0.5, ngram_range=[1, 2], token_pattern=TOKEN_PATTERN)
OUTER_SQUASH = 0.15  # see run_umap
NB_K = 5
NB_MIN_TERMS = 2  # a neighbour candidate needs at least this many distinct vocabulary words


def run_umap(Z, ok):
    import umap
    reducer = umap.UMAP(**UMAP_PARAMS)
    Y = np.full((Z.shape[0], 2), np.nan, dtype=np.float64)
    Y[ok] = reducer.fit_transform(Z[ok])
    # UMAP pushes small groups of near-identical items (e.g. 'GPT-6 Astra' headlines) far out, which
    # shrinks the main cloud. Beyond the 99th-percentile distance R from the median, distance is
    # squashed smoothly into at most 1.15 R. Directions and the order of distances are kept.
    c = np.nanmedian(Y, axis=0)
    d = Y - c
    r = np.sqrt((d ** 2).sum(axis=1))
    R = np.nanpercentile(r, 99)
    far = r > R
    r_new = R + OUTER_SQUASH * R * np.tanh((r[far] - R) / (2 * OUTER_SQUASH * R))
    Y[far] = c + d[far] * (r_new / r[far])[:, None]
    # same scale on both axes (keeps the shape), larger axis spans 0..1, the other is centred
    lo, hi = np.nanmin(Y, axis=0), np.nanmax(Y, axis=0)
    span = (hi - lo).max()
    Y = (Y - lo) / span
    Y += (1 - (hi - lo) / span) / 2
    return Y


def map_checks(Y, ok, lenses, themes, other_keys):
    """Mixing and theme purity measured in the 2D map itself (Euclidean neighbours)."""
    from sklearn.neighbors import NearestNeighbors
    rows = np.where(ok)[0]
    nn = NearestNeighbors(n_neighbors=16).fit(Y[rows])
    _, ind = nn.kneighbors(Y[rows])
    idx = np.full((len(lenses), 15), -1)
    idx[rows] = rows[ind[:, 1:]]
    mix = mixing(idx, ok, lenses)
    pur = {}
    for L in LENSES:
        m = np.where((lenses == L) & ok)[0]
        nnL = NearestNeighbors(n_neighbors=16).fit(Y[m])
        _, indL = nnL.kneighbors(Y[m])
        sel = ~np.isin(themes[m], list(other_keys)) & (themes[m] != "")
        same = themes[m][indL[:, 1:]] == themes[m][:, None]
        pur[L] = round(float(same[sel].mean()), 3)
    return {"mix15_2d": mix, "theme15_2d": pur}


def points(items, Y, ok):
    return {it["id"]: [round(float(Y[k, 0]), 4), round(float(Y[k, 1]), 4)]
            for k, it in enumerate(items) if ok[k]}


def main():
    items, abstracts, news_text = load_derived()
    lenses = np.array([it["lens"] for it in items])
    themes = np.array([it["theme"] or "" for it in items])
    other_keys = {"talks:9", "research:8", "news:0"}
    ids = [it["id"] for it in items]

    full = texts_for(items, abstracts, news_text, "full")
    titles = texts_for(items, abstracts, news_text, "titles")
    Zf, okf, info_f = build_space(full, stop_level=STOP_LEVEL, dims=DIMS, seed=0)
    Zt, okt, info_t = build_space(titles, stop_level=STOP_LEVEL, dims=DIMS, seed=0)
    Zfc = lens_center(Zf, okf, lenses)

    added = sorted(set(DOMAIN_STOP) | set(FORMAT_STOP) | set(GENRE_STOP))
    base_params = {"tfidf": dict(TFIDF, stop_words="sklearn English list + added", added_stop_words=added,
                                 preprocessing="lower case; contractions expanded (don't -> do not)"),
                   "svd_dims": DIMS, "svd_random_state": 0, "rows_l2_normalised": True,
                   "umap": UMAP_PARAMS, "umap_version": __import__("umap").__version__,
                   "coords": "same scale on both axes; the longer axis spans 0..1, the other is centred in 0..1; "
                             "distance beyond the 99th-percentile radius R from the median squashed smoothly "
                             f"(tanh) into at most {1 + OUTER_SQUASH} R so far-out islands do not "
                             "shrink the main cloud"}

    # --- layout.json: full text, lens-centred
    Yf = run_umap(Zfc, okf)
    hd = mixing(knn(Zfc, okf, 15)[0], okf, lenses)
    chk = map_checks(Yf, okf, lenses, themes, other_keys)
    # the same map without lens-centring, measured but not saved, to show what centring does
    Yraw = run_umap(Zf, okf)
    chk_raw = map_checks(Yraw, okf, lenses, themes, other_keys)
    hd_raw = mixing(knn(Zf, okf, 15)[0], okf, lenses)
    layout = {
        "what": "2D map of all items by meaning: TF-IDF on full text (titles; research also abstracts; "
                "news also post text when not a bare URL), SVD, lens-centred, UMAP. Positions are a "
                "projection: near means similar wording, far means little, axes mean nothing.",
        "script": "scripts/build_layout.py",
        "params": dict(base_params, text="full", lens_centred=True, **info_f),
        "check": {"mix15_highdim": hd, **chk,
                  "without_lens_centring": {"mix15_highdim": hd_raw, **chk_raw}},
        "unplaced": [i for i, o in zip(ids, okf) if not o],
        "points": points(items, Yf, okf),
    }
    dump(layout, "layout.json")

    # --- layout_titles.json: titles only for every lens
    Yt = run_umap(Zt, okt)
    chk_t = map_checks(Yt, okt, lenses, themes, other_keys)
    hd_t = mixing(knn(Zt, okt, 15)[0], okt, lenses)
    layout_t = {
        "what": "2D map of all items by the words of their titles only (Bluesky posts: first line), "
                "so all three lenses are described the same way. TF-IDF, SVD, UMAP, not centred.",
        "script": "scripts/build_layout.py",
        "params": dict(base_params, text="titles", lens_centred=False, **info_t),
        "check": {"mix15_highdim": hd_t, **chk_t},
        "unplaced": [i for i, o in zip(ids, okt) if not o],
        "points": points(items, Yt, okt),
    }
    dump(layout_t, "layout_titles.json")

    # --- neighbors.json: ensemble space, cross-lens only
    ok = okf & okt
    Ze = np.hstack([Zf, Zt]).astype(np.float32)
    Ze[ok] = normalize(Ze[ok])
    uni = make_vectorizer(STOP_LEVEL, min_df=2)
    n_terms = np.asarray(uni.fit_transform(full).getnnz(axis=1))
    cand = ok & (n_terms >= NB_MIN_TERMS)
    out = {}
    nb_lists = {}
    for L2 in LENSES:
        idx, sim = knn(Ze, ok, NB_K, mask_cols=cand & (lenses == L2))
        nb_lists[L2] = (idx, sim)
    for k, it in enumerate(items):
        if not ok[k]:
            out[it["id"]] = {}
            continue
        d = {}
        for L2 in LENSES:
            if L2 == it["lens"]:
                continue
            idx, sim = nb_lists[L2]
            d[L2] = [[ids[j], round(float(s), 3)] for j, s in zip(idx[k], sim[k]) if j >= 0]
        out[it["id"]] = d
    # same "current agreement" check as explore_space.py, on the final lists
    cur = {it["id"]: (it["currents"][0] if it["currents"] else -1) for it in items}
    lens_of = dict(zip(ids, lenses))
    agree, base = [], []
    share = {}
    for L2 in LENSES:
        pool = [i for i, c in zip(ids, cand) if c and lens_of[i] == L2]
        for c in set(cur.values()):
            share[(L2, c)] = sum(1 for i in pool if cur[i] == c) / len(pool)
    for i, d in out.items():
        if cur[i] < 0:
            continue
        for L2, lst in d.items():
            if share[(L2, cur[i])] == 0:
                continue
            agree.append(np.mean([cur[j] == cur[i] for j, _ in lst]))
            base.append(share[(L2, cur[i])])
    nb = {
        "what": "For each item, its 5 nearest items in each other lens by cosine similarity. "
                "Similar wording, not a claim that the items agree or cite each other.",
        "script": "scripts/build_layout.py",
        "params": {"space": "ensemble: full-text SVD vector and titles-only SVD vector side by side, "
                            "row-normalised, so cosine = mean of the two cosines",
                   "k": NB_K, "candidate_min_terms": NB_MIN_TERMS,
                   "candidates_excluded_too_few_terms": int((ok & ~cand).sum()),
                   "items_without_vector": int((~ok).sum()), **base_params},
        "check": {"same_current_share": round(float(np.mean(agree)), 3),
                  "same_current_random": round(float(np.mean(base)), 3),
                  "note": "share of cross-lens neighbours whose theme is in the same current as the "
                          "item's (currents are a model's clustering; a weak, independent check)"},
        "items": out,
    }
    dump(nb, "neighbors.json")
    print("layout full centred 2D mix", {k: v["other_lens_share"] for k, v in chk["mix15_2d"].items()},
          "theme", chk["theme15_2d"])
    print("layout full raw     2D mix", {k: v["other_lens_share"] for k, v in chk_raw["mix15_2d"].items()},
          "theme", chk_raw["theme15_2d"])
    print("layout titles       2D mix", {k: v["other_lens_share"] for k, v in chk_t["mix15_2d"].items()},
          "theme", chk_t["theme15_2d"])
    print("random expectation", {k: v["random_expectation"] for k, v in hd.items() if k != "all"})
    print("neighbors check", nb["check"], "excluded", nb["params"]["candidates_excluded_too_few_terms"],
          "no vector", nb["params"]["items_without_vector"])


if __name__ == "__main__":
    main()
