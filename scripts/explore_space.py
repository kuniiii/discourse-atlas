"""Compare meaning spaces before choosing one: full text vs titles only, stop-word levels, and
lens-centring. Writes data/derived/space_eval.json. Numbers it reports:

- mix15: share of each item's 15 nearest neighbours (cosine, SVD space) from another lens, vs the
  share expected at random. Low ratio = the space mostly separates lenses.
- theme15: within a lens, share of an item's 15 nearest same-lens neighbours in the same theme
  (model-made themes as weak labels; 'Other' themes left out). Higher = keeps topical meaning.
- current5: for items whose theme is in a current, share of their 5 nearest items in each other
  lens whose theme is in the same current, vs the share of that lens in the current (random).
  Currents are a model's clustering, so this is a weak, independent check, not ground truth.

Run: .venv/bin/python scripts/explore_space.py
"""
import time

import numpy as np

from common import LENSES, dump
from space import build_space, knn, lens_center, load_derived, mixing, texts_for


def theme_purity(Z, ok, lenses, themes, other_keys, k=15):
    out = {}
    for L in LENSES:
        m = lenses == L
        idx, _ = knn(Z, ok, k, mask_cols=m)
        rows = np.where(m & ok & ~np.isin(themes, list(other_keys)) & (themes != ""))[0]
        same = (themes[idx[rows]] == themes[rows][:, None]).mean()
        out[L] = round(float(same), 3)
    return out


def current_agreement(Z, ok, lenses, cur, k=5):
    """cur: array of current index per item (-1 if none)."""
    res = {}
    agree_all, base_all = [], []
    for L in LENSES:
        for L2 in LENSES:
            if L2 == L:
                continue
            m2 = (lenses == L2) & ok
            idx, _ = knn(Z, ok, k, mask_cols=m2)
            rows = np.where((lenses == L) & ok & (cur >= 0))[0]
            # only currents that have items in L2, otherwise agreement is impossible
            share2 = {c: float(((cur == c) & m2).sum() / m2.sum()) for c in set(cur[rows].tolist())}
            rows = np.array([r for r in rows if share2[cur[r]] > 0])
            if len(rows) == 0:
                continue
            agree = (cur[idx[rows]] == cur[rows][:, None]).mean(axis=1)
            base = np.array([share2[cur[r]] for r in rows])
            res[f"{L}->{L2}"] = {"agree": round(float(agree.mean()), 3), "random": round(float(base.mean()), 3),
                                 "n": int(len(rows))}
            agree_all.append(agree)
            base_all.append(base)
    a, b = np.concatenate(agree_all), np.concatenate(base_all)
    res["all"] = {"agree": round(float(a.mean()), 3), "random": round(float(b.mean()), 3),
                  "lift": round(float(a.mean() / b.mean()), 2)}
    return res


def main():
    items, abstracts, news_text = load_derived()
    lenses = np.array([it["lens"] for it in items])
    themes = np.array([it["theme"] or "" for it in items])
    cur = np.array([it["currents"][0] if it["currents"] else -1 for it in items])
    other_keys = {"talks:9", "research:8", "news:0"}
    results = []
    for mode in ["full", "titles"]:
        texts = texts_for(items, abstracts, news_text, mode)
        for stop in [0, 1, 2]:
            t0 = time.time()
            Z, ok, info = build_space(texts, stop_level=stop)
            for centre in [False, True]:
                Zv = lens_center(Z, ok, lenses) if centre else Z
                idx, _ = knn(Zv, ok, 15)
                r = {"mode": mode, "stop_level": stop, "lens_centred": centre, **info,
                     "mix15": mixing(idx, ok, lenses), "theme15": theme_purity(Zv, ok, lenses, themes, other_keys),
                     "current5": current_agreement(Zv, ok, lenses, cur)}
                results.append(r)
                print(mode, stop, centre, "mix", {k: v["other_lens_share"] for k, v in r["mix15"].items()},
                      "theme", r["theme15"], "cur", r["current5"]["all"], f"{time.time()-t0:.1f}s", flush=True)
    # ensemble: full-text space and titles space side by side (cosine = mean of the two cosines)
    from sklearn.preprocessing import normalize
    Zf, okf, _ = build_space(texts_for(items, abstracts, news_text, "full"), stop_level=2)
    Zt, okt, _ = build_space(texts_for(items, abstracts, news_text, "titles"), stop_level=2)
    ok = okf & okt
    for centre in [False, True]:
        A = lens_center(Zf, okf, lenses) if centre else Zf
        Zv = np.hstack([A, Zt]).astype(np.float32)
        Zv[ok] = normalize(Zv[ok])
        idx, _ = knn(Zv, ok, 15)
        r = {"mode": "ensemble full+titles", "stop_level": 2, "lens_centred": centre,
             "mix15": mixing(idx, ok, lenses), "theme15": theme_purity(Zv, ok, lenses, themes, other_keys),
             "current5": current_agreement(Zv, ok, lenses, cur)}
        results.append(r)
        print(r["mode"], centre, "mix", {k: v["other_lens_share"] for k, v in r["mix15"].items()},
              "theme", r["theme15"], "cur", r["current5"]["all"], flush=True)
    dump({"what": "comparison of meaning spaces, see scripts/explore_space.py", "results": results},
         "space_eval.json", indent=1)


if __name__ == "__main__":
    main()
