"""terms.json and theme_terms.json: which words each lens, period and theme uses.

terms.json uses TITLES ONLY for every lens (talk titles without the speaker tail, HN titles without
the points, Bluesky posts left out because they have no title), so the three lenses are compared
on the same kind of text. Abstracts would make research look different just for being longer.

theme_terms.json compares each theme with the rest of its own lens, so it can use the richest text
each lens has: titles for talks, title + abstract for research, title + post text for news.

Distinctive terms: weighted log-odds ratio with an informative Dirichlet prior (Monroe, Colaresi
and Quinn 2008, "Fightin' Words", Political Analysis 16(4)). The prior is the pooled counts of the
background (all three lenses for terms.json, the theme's lens for theme_terms.json), scaled by
0.1 so the prior weighs a tenth of the background data (at full weight the per-period lists came
out empty: the prior swamped the small title counts). Counts are
documents that contain the term (titles almost never repeat a word).

Run after build_items.py: .venv/bin/python scripts/build_terms.py
"""
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS

from common import LENSES, PERIODS, dump, load_themes
from space import FORMAT_STOP, TOKEN_PATTERN, feature_title, load_derived, preprocess

# Lighter than the meaning-space list: keeps 'model', 'agents', 'llm' (they are what the lenses
# talk about) and removes only the words every AI title shares or that only mark a format.
TERMS_STOP = sorted(set(ENGLISH_STOP_WORDS) | set(FORMAT_STOP) |
                    {"ai", "using", "based", "use", "used", "new", "vs", "via"})
MIN_DF = 3
TOP = 40
PRIOR_SCALE = 0.1  # prior counts = 0.1 x background counts (alpha_0 = a tenth of the background size)


def count_matrix(texts, min_df=MIN_DF):
    cv = CountVectorizer(stop_words=TERMS_STOP, token_pattern=TOKEN_PATTERN, preprocessor=preprocess,
                         ngram_range=(1, 2), min_df=min_df, binary=True, dtype=np.int32)
    X = cv.fit_transform(texts).tocsc()
    return X, np.array(cv.get_feature_names_out())


def log_odds(y_i, y_j, prior):
    """Monroe et al. 2008, eq. 16-22: delta and z for group i vs group j with prior counts."""
    a0 = prior.sum()
    np.seterr(divide="ignore", invalid="ignore")  # terms absent from a lens; never candidates
    n_i, n_j = y_i.sum(), y_j.sum()
    yi, yj, a = y_i.astype(float), y_j.astype(float), prior.astype(float)
    delta = (np.log((yi + a) / (n_i + a0 - yi - a)) - np.log((yj + a) / (n_j + a0 - yj - a)))
    var = 1.0 / (yi + a) + 1.0 / (yj + a)
    return delta, delta / np.sqrt(var)


def top_df(X, rows, vocab, k=TOP):
    if len(rows) == 0:
        return []
    df = np.asarray(X[rows].sum(axis=0)).ravel()
    order = np.argsort(-df, kind="stable")[:k]
    return [{"term": vocab[o], "df": int(df[o]), "share": round(df[o] / len(rows), 4)} for o in order if df[o] > 0]


def distinctive(X, rows_i, rows_j, vocab, prior, k=TOP, min_df_i=3, min_z=1.96):
    """Top-k terms by z among terms with df >= min_df_i in group i and z >= min_z."""
    y_i = np.asarray(X[rows_i].sum(axis=0)).ravel()
    y_j = np.asarray(X[rows_j].sum(axis=0)).ravel()
    delta, z = log_odds(y_i, y_j, prior)
    cand = np.where((y_i >= min_df_i) & (z >= min_z))[0]
    order = cand[np.argsort(-z[cand], kind="stable")][:k]
    return [{"term": vocab[o], "z": round(float(z[o]), 2), "log_odds": round(float(delta[o]), 3),
             "df": int(y_i[o]), "share": round(y_i[o] / len(rows_i), 4),
             "share_rest": round(y_j[o] / max(len(rows_j), 1), 4)} for o in order]


def main():
    items, abstracts, news_text = load_derived()
    lenses = np.array([it["lens"] for it in items])
    periods = np.array([it["period"] for it in items])
    months = np.array([it["month"] for it in items])

    # ---------------- terms.json (titles only)
    use = np.array([not it["title_from_text"] and bool(feature_title(it)) for it in items])
    idx = np.where(use)[0]
    texts = [feature_title(items[k]) for k in idx]
    X, vocab = count_matrix(texts)
    L = lenses[idx]
    P = periods[idx]
    M = months[idx]
    prior = PRIOR_SCALE * np.asarray(X.sum(axis=0)).ravel()  # pooled counts of all three lenses

    out = {
        "what": "Terms (unigrams and bigrams) in titles per lens, per lens and half-year, the terms "
                "that set each lens apart, and the terms all three share. Titles only, so lenses "
                "compare on the same kind of text.",
        "script": "scripts/build_terms.py",
        "params": {"text": "titles only: talk titles without speaker/org tail, HN titles without points; "
                           "Bluesky posts (no title) left out",
                   "ngram_range": [1, 2], "min_df_overall": MIN_DF, "counts": "documents containing the term",
                   "stop_words": "sklearn English list + format words + ai, using, based, use, used, new, vs, via",
                   "preprocessing": "lower case; contractions expanded",
                   "distinctive": "weighted log-odds ratio, informative Dirichlet prior = 0.1 x pooled counts "
                                  "of all three lenses (Monroe, Colaresi and Quinn 2008); z = log_odds / sd; "
                                  "by period / month: the period vs the other periods of the same lens, "
                                  "prior = 0.1 x that lens's counts; "
                                  "only terms with z >= 1.96 (the usual 95% bar) and df >= 3 in the group are listed",
                   "shared": "ranked by the smallest of the three per-lens shares"},
        "n_docs": {}, "n_docs_by_period": {}, "left_out": {},
        "top": {}, "top_by_period": {}, "distinctive": {}, "distinctive_by_period": {},
        "news_distinctive_by_month": {}, "shared": [],
    }
    out["left_out"] = {"bluesky_posts_without_title": int(sum(1 for it in items if it["title_from_text"])),
                       "talks_without_title": int(sum(1 for it in items if it["lens"] == "talks" and not it["clean_title"]))}
    for lens in LENSES:
        rows = np.where(L == lens)[0]
        rest = np.where(L != lens)[0]
        out["n_docs"][lens] = int(len(rows))
        out["top"][lens] = top_df(X, rows, vocab)
        out["distinctive"][lens] = distinctive(X, rows, rest, vocab, prior)
        out["top_by_period"][lens] = {}
        out["distinctive_by_period"][lens] = {}
        out["n_docs_by_period"][lens] = {}
        for p in PERIODS:
            pr = np.where((L == lens) & (P == p))[0]
            if len(pr) == 0:
                continue
            out["n_docs_by_period"][lens][p] = int(len(pr))
            out["top_by_period"][lens][p] = {"n": int(len(pr)), "terms": top_df(X, pr, vocab, k=30)}
            other = np.where((L == lens) & (P != p))[0]
            if len(other) and len(pr) >= 30:
                # this half-year vs the other half-years of the same lens; prior = that lens's counts
                lp = PRIOR_SCALE * np.asarray(X[rows].sum(axis=0)).ravel()
                out["distinctive_by_period"][lens][p] = {
                    "n": int(len(pr)), "n_rest": int(len(other)),
                    "terms": distinctive(X, pr, other, vocab, lp, k=25)}
    # news: months (90 days); prior = news counts; months with fewer than 30 titles are skipped
    nrows = np.where(L == "news")[0]
    lp = PRIOR_SCALE * np.asarray(X[nrows].sum(axis=0)).ravel()
    for m in sorted(set(M[nrows])):
        mr = np.where((L == "news") & (M == m))[0]
        if len(mr) < 30:
            out["news_distinctive_by_month"][m] = {"n": int(len(mr)), "skipped": "fewer than 30 titles"}
            continue
        other = np.where((L == "news") & (M != m))[0]
        out["news_distinctive_by_month"][m] = {"n": int(len(mr)), "n_rest": int(len(other)),
                                               "terms": distinctive(X, mr, other, vocab, lp, k=25)}
    shares = np.vstack([np.asarray(X[np.where(L == lens)[0]].sum(axis=0)).ravel() / (L == lens).sum()
                        for lens in LENSES])
    mins = shares.min(axis=0)
    order = np.argsort(-mins, kind="stable")[:TOP]
    out["shared"] = [{"term": vocab[o], "min_share": round(float(mins[o]), 4),
                      "share": {lens: round(float(shares[k, o]), 4) for k, lens in enumerate(LENSES)}}
                     for o in order if mins[o] > 0]
    dump(out, "terms.json")

    # ---------------- theme_terms.json (theme vs rest of its lens)
    themes = load_themes()
    tt = {"what": "Per theme (grouped by a model), the terms that set it apart from the rest of its "
                  "lens, and its most common terms.",
          "script": "scripts/build_terms.py",
          "params": {"text": "talks: title without speaker tail; research: title + abstract; news: title + "
                             "post text when it is not a bare URL (Bluesky: post text)",
                     "ngram_range": [1, 2], "min_df_in_lens": MIN_DF, "counts": "documents containing the term",
                     "stop_words": "same as terms.json",
                     "distinctive": "weighted log-odds ratio vs the rest of the lens, informative Dirichlet "
                                    "prior = 0.1 x pooled counts of that lens (Monroe, Colaresi and Quinn 2008); "
                                    "terms need z >= 1.96 and df >= 3 in the theme (2 for themes under 30 items)"},
          "themes": {}}
    pos = {it["id"]: k for k, it in enumerate(items)}
    for lens in LENSES:
        rows_l = [k for k, it in enumerate(items) if it["lens"] == lens]
        texts = []
        for k in rows_l:
            it = items[k]
            t = feature_title(it)
            if lens == "research":
                t = f"{t}. {abstracts.get(it['id'], '')}"
            elif lens == "news" and it["id"] in news_text:
                t = news_text[it["id"]] if it["title_from_text"] else f"{t}. {news_text[it['id']]}"
            texts.append(t)
        XL, vL = count_matrix(texts)
        priorL = PRIOR_SCALE * np.asarray(XL.sum(axis=0)).ravel()
        local = {items[k]["id"]: j for j, k in enumerate(rows_l)}
        for key, t in themes.items():
            if t["lens"] != lens:
                continue
            ri = np.array(sorted(local[i] for i in t["ids"]))
            rj = np.array(sorted(set(range(len(rows_l))) - set(ri.tolist())))
            tt["themes"][key] = {
                "name": t["name"], "count": len(t["ids"]),
                "distinctive": distinctive(XL, ri, rj, vL, priorL, k=15, min_df_i=3 if len(ri) >= 30 else 2),
                "top": top_df(XL, ri, vL, k=15),
            }
        assert all(i in pos for t in themes.values() for i in t["ids"])
    dump(tt, "theme_terms.json")

    print("n_docs", out["n_docs"], "left out", out["left_out"])
    for lens in LENSES:
        print(lens, "distinctive", [d["term"] for d in out["distinctive"][lens][:15]])
        print(lens, "top", [d["term"] for d in out["top"][lens][:12]])
    print("shared", [(d["term"], d["min_share"]) for d in out["shared"][:15]])
    for lens in ["talks", "research"]:
        for p, v in out["distinctive_by_period"][lens].items():
            print(lens, p, v["n"], [d["term"] for d in v["terms"][:10]])
    for m, v in out["news_distinctive_by_month"].items():
        print("news", m, v["n"], [d["term"] for d in v.get("terms", [])[:10]])
    for key in ["talks:0", "research:0", "news:3", "talks:9"]:
        print(key, [d["term"] for d in tt["themes"][key]["distinctive"][:10]])


if __name__ == "__main__":
    main()
