#!/usr/bin/env python3
"""The Field by Meaning (proposal 06): what is in this corpus, laid out by meaning, and what sits near what?

Reads   data/derived/items.json      every item: lens, title, link, source, date, signal, theme, current
        data/derived/layout.json     the 2D map by meaning (full text, lens-centred) and its mixing check
        data/themes-*.json           theme names and members (grouped by a model)
        data/currents.json           current names and their themes (grouped by a model)
        data/derived/currents_index.json   only to cross-check counts
Writes  proposals/06-field-by-meaning/data.json

Every number the page shows is computed here or in the page's script from what is written here.

Method
- Positions: layout.json as it is (scripts/build_layout.py). 4,861 items have a place; 46 have no word the map
  can use and are listed apart.
- Label anchors (far zoom: currents; middle zoom: themes; both grouped by a model). A label sits where its items
  are most concentrated, not at their mean (a current's items spread over the map, so the mean often falls in
  empty space). Candidate spots: discs of radius R around a grid of centres. In each disc, expected = sum over
  lenses of (items of that lens in the disc x the group's share of that lens), lift = observed / expected.
  Score = observed x ln(min(lift, LIFT_CAP)), so a large concentration beats a tiny pure island. The label goes
  at the mean position of the group's items inside the best disc.
- Cell words (closer zoom, by code): the map is cut into 12 x 12 and 24 x 24 cells. Titles only (talk titles
  without speaker and event names, HN titles without points, newsletter titles without their own name; Bluesky
  posts left out, they have no title), the tokens and stop list of scripts/build_terms.py. Each cell with at
  least CELL_MIN titles gets up to three words or word pairs that set its titles apart from all other titles:
  weighted log-odds ratio with an informative Dirichlet prior (Monroe, Colaresi and Quinn 2008), prior = 0.1 x
  pooled counts, z >= 1.96, in at least 3 titles of the cell. The page's box summary runs the same test in JS on
  the same per-item word lists.
- Small maps per source: hexagons of a fixed size (HEX_W of the map's width), count per hexagon per source, and
  for all items (the grey ghost).
- Ranks for "top items": views within each event, citations within each venue and year, points within Hacker
  News. arXiv, newsletters, Bluesky and World's Fair 2025 (no views) have no rank, nor do the talks of other events
  that have no view count; meta.unranked counts them per source, and the page writes its sentence from that.
- Default box: around the label spot of the largest current that has items in all three lenses.

Run: .venv/bin/python proposals/06-field-by-meaning/build.py
"""
import collections
import json
import math
import pathlib
import re
import sys

import numpy as np
from scipy.spatial import cKDTree
from sklearn.feature_extraction.text import CountVectorizer

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_terms import PRIOR_SCALE, TERMS_STOP, log_odds  # noqa: E402
from common import DATA, DERIVED, LENSES, load_themes  # noqa: E402
from space import TOKEN_PATTERN, feature_title, preprocess  # noqa: E402

LENS_CODE = {"talks": 0, "research": 1, "news": 2}
# label anchors
CUR_R, CUR_GRID, CUR_MIN = 0.07, 50, 15
THEME_R, THEME_GRID, THEME_MIN = 0.055, 70, 5
LIFT_CAP = 3.0
# cell words
GRIDS = [12, 24]
CELL_MIN = 8
TERM_MIN_DF = 3       # in the whole set of titles (CountVectorizer min_df)
TERM_MIN_IN = 3       # in the cell or box
Z_MIN = 1.96
TERMS_PER_CELL = 3
# small maps
HEX_W = 1 / 20                       # hexagon width (flat side to flat side) as a share of the map's width
HEX_S = HEX_W / math.sqrt(3)         # centre to corner
# default box
BOX_HALF = 0.07
THIN = 100                           # a source with fewer placed items than this is marked as having few items
SEED = 6                             # drawing order: a fixed shuffle so no lens is always on top

EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000026FF\U00002700-\U000027BF\U0001F000-\U0001F2FF️‍]")


def short_name(name):
    """The theme name up to its colon or first question, so labels stay short: 'The harness matters more than
    the model: agent architecture...' -> 'The harness matters more than the model'."""
    s = name.split(":")[0].strip()
    if "? " in s:
        s = s.split("? ")[0] + "?"
    return s


def axial_round(q, r):
    x, z = q, r
    y = -x - z
    rx, ry, rz = round(x), round(y), round(z)
    dx, dy, dz = abs(rx - x), abs(ry - y), abs(rz - z)
    if dx > dy and dx > dz:
        rx = -ry - rz
    elif dy > dz:
        ry = -rx - rz
    else:
        rz = -rx - ry
    return int(rx), int(rz)


def hex_of(x, y):
    """pointy-top axial hex coordinates of a map point; the page draws centre (s*sqrt3*(q + r/2), s*1.5*r)"""
    q = (math.sqrt(3) / 3 * x - 1 / 3 * y) / HEX_S
    r = (2 / 3 * y) / HEX_S
    return axial_round(q, r)


def main():
    items = json.load(open(DERIVED / "items.json"))
    layout = json.load(open(DERIVED / "layout.json"))
    themes = load_themes()
    cur_json = json.load(open(DATA / "currents.json"))
    currents = cur_json["currents"]
    cidx = json.load(open(DERIVED / "currents_index.json"))
    P = layout["points"]

    # ---------------- counts that must hold ----------------
    lens_n = collections.Counter(it["lens"] for it in items)
    assert len(items) == 4907, len(items)
    assert lens_n == {"talks": 1359, "research": 2591, "news": 957}, lens_n
    assert len(P) == 4861 and len(layout["unplaced"]) == 46
    ids = {it["id"] for it in items}
    assert set(P) | set(layout["unplaced"]) == ids and not (set(P) & set(layout["unplaced"]))
    assert len(currents) == 14 and len(themes) == 59
    by_id = {it["id"]: it for it in items}

    # ---------------- themes and currents (grouped by a model) ----------------
    theme_keys = [f"{l}:{i}" for l in LENSES for i in range(len(json.load(open(DATA / f'themes-{l}.json'))['themes']))]
    assert sorted(theme_keys) == sorted(themes)
    tkey_idx = {k: i for i, k in enumerate(theme_keys)}
    theme_current = {}
    for ci, c in enumerate(currents):
        for k in c["themes"]:
            assert k not in theme_current, k
            theme_current[k] = ci
    other_keys = {k for k, t in themes.items() if t["name"].strip().lower() == "other"}
    assert other_keys == {"talks:9", "research:8", "news:0"}, other_keys
    assert not (other_keys & set(theme_current))
    for it in items:  # the item's current follows from its theme
        exp = [theme_current[it["theme"]]] if it["theme"] in theme_current else []
        assert it["currents"] == exp, (it["id"], it["currents"], exp)
    unassigned = [it["id"] for it in items if it["theme"] is None]
    assert unassigned == ["R1728"], unassigned

    # ---------------- sources: one small map each ----------------
    def source_key(it):
        if it["lens"] == "talks":
            lab = it["source_label"]
            if lab.endswith(" online") and lab != "CODE 2025 online":
                lab = lab[: -len(" online")]
            return lab
        if it["lens"] == "research":
            return it["source_label"]
        return {"Hacker News": "Hacker News", "newsletter": "Newsletters", "Bluesky": "Bluesky posts"}[it["source_kind"]]

    src_items = collections.defaultdict(list)
    for it in items:
        src_items[(it["lens"], source_key(it))].append(it)
    talk_srcs = sorted([k for k in src_items if k[0] == "talks"], key=lambda k: min(i["date"] for i in src_items[k]))
    venue_srcs = sorted([k for k in src_items if k[0] == "research" and k[1] != "arXiv"], key=lambda k: -len(src_items[k]))
    news_srcs = [("news", "Hacker News"), ("news", "Newsletters"), ("news", "Bluesky posts")]
    src_order = talk_srcs + venue_srcs + [("research", "arXiv")] + news_srcs
    assert len(src_order) == 17 and set(src_order) == set(src_items), src_order
    src_idx = {k: i for i, k in enumerate(src_order)}
    for l in LENSES:
        assert sum(len(src_items[k]) for k in src_order if k[0] == l) == lens_n[l]

    # ---------------- ranks within the item's own group ----------------
    def rank_group(it):
        if it["lens"] == "talks":
            return source_key(it), "views", it["views"]
        if it["lens"] == "research":
            if it["source_label"] == "arXiv":
                return None, None, None
            return f"{it['source_label']} {it['date'][:4]}", "citations", it["cites"]
        if it["source_kind"] == "Hacker News":
            return "Hacker News", "points", it["hn_points"]
        return None, None, None

    groups = collections.defaultdict(list)
    for it in items:
        g, unit, sig = rank_group(it)
        if g is not None and sig is not None:
            groups[(g, unit)].append((sig, it["id"]))
    rank_groups = sorted(groups, key=lambda k: (k[1], k[0]))
    rg_idx = {k: i for i, k in enumerate(rank_groups)}
    rank_of = {}
    for k, lst in groups.items():
        sigs = np.array([s for s, _ in lst])
        for s, i in lst:
            rank_of[i] = [int((sigs > s).sum()) + 1, len(lst), rg_idx[k]]
    assert ("World's Fair 2025", "views") not in groups  # no view counts for World's Fair 2025
    assert len(groups[("Hacker News", "points")]) == 731
    # items with no rank, per source: [source index, items with no rank, items]; the page names them from this
    unranked = [[src_idx[k], sum(1 for it in src_items[k] if it["id"] not in rank_of), len(src_items[k])] for k in src_order]
    unranked = [u for u in unranked if u[1]]
    assert sum(u[1] for u in unranked) == len(items) - len(rank_of), unranked

    # ---------------- placed items, drawing order ----------------
    placed = [it for it in items if it["id"] in P]
    rng = np.random.default_rng(SEED)
    placed = [placed[i] for i in rng.permutation(len(placed))]
    unplaced = [by_id[i] for i in layout["unplaced"]]
    order = placed + unplaced
    xy = np.array([P[it["id"]] for it in placed], dtype=float)
    lens_arr = np.array([it["lens"] for it in placed])
    placed_n = {l: int((lens_arr == l).sum()) for l in LENSES}
    assert placed_n == {"talks": 1330, "research": 2591, "news": 940}, placed_n

    # ---------------- words: titles only, the tokens of build_terms.py ----------------
    counted = [i for i, it in enumerate(placed) if it["source_kind"] != "Bluesky"]
    texts = [feature_title(placed[i]) for i in counted]
    cv = CountVectorizer(stop_words=TERMS_STOP, token_pattern=TOKEN_PATTERN, preprocessor=preprocess,
                         ngram_range=(1, 2), min_df=TERM_MIN_DF, binary=True, dtype=np.int32)
    X = cv.fit_transform(texts).tocsr()
    vocab = list(cv.get_feature_names_out())
    df = np.asarray(X.sum(axis=0)).ravel()
    prior = PRIOR_SCALE * df
    terms_of = {}
    for row, i in enumerate(counted):
        terms_of[i] = sorted(X.indices[X.indptr[row]:X.indptr[row + 1]].tolist())
    row_of = {i: r for r, i in enumerate(counted)}

    def stem_key(t):
        return " ".join(w[:-1] if w.endswith("s") and len(w) > 3 else w for w in t.split())

    def dedupe(cands, k):
        """drop a term whose singular/plural form is already listed, or a word already inside a listed pair"""
        out, keys, words = [], set(), set()
        for t in cands:
            key = stem_key(vocab[t])
            if key in keys or (" " not in key and key in words):
                continue
            out.append(t)
            keys.add(key)
            words.update(key.split())
            if len(out) == k:
                break
        return out

    def distinct_terms(rows_in, k):
        if not rows_in:
            return []
        yi = np.asarray(X[rows_in].sum(axis=0)).ravel()
        yj = df - yi
        _, z = log_odds(yi, yj, prior)
        cand = np.where((yi >= TERM_MIN_IN) & (z >= Z_MIN))[0]
        cand = cand[np.lexsort((cand, -z[cand]))]  # z descending, ties by vocabulary order
        return [[int(t), int(yi[t]), round(float(z[t]), 2)] for t in dedupe(cand.tolist(), k)]

    cells = {}
    for g in GRIDS:
        cx = np.minimum((xy[:, 0] * g).astype(int), g - 1)
        cy = np.minimum((xy[:, 1] * g).astype(int), g - 1)
        out = []
        for key in sorted(set(zip(cx.tolist(), cy.tolist()))):
            members = np.where((cx == key[0]) & (cy == key[1]))[0]
            rows_in = [row_of[i] for i in members if i in row_of]
            if len(rows_in) < CELL_MIN:
                continue
            ts = distinct_terms(rows_in, TERMS_PER_CELL)
            if not ts:
                continue
            m = xy[members].mean(axis=0)
            out.append([key[0], key[1], int(len(members)), len(rows_in), round(float(m[0]), 4), round(float(m[1]), 4), ts])
        cells[str(g)] = out

    # ---------------- label anchors ----------------
    tree = cKDTree(xy)
    lens_masks = {l: lens_arr == l for l in LENSES}

    def anchor(mask, R, G, min_obs):
        """the best disc at min_obs items; a theme too spread for that falls back to the most items in one disc"""
        share = {l: (mask & lens_masks[l]).sum() / placed_n[l] for l in LENSES}
        centres = np.array([[(i + .5) / G, (j + .5) / G] for i in range(G) for j in range(G)])
        discs = tree.query_ball_point(centres, R)
        best = None
        for nb in discs:
            if len(nb) < min_obs:
                continue
            nb = np.array(nb)
            obs = int(mask[nb].sum())
            if obs < min_obs:
                continue
            exp = sum((lens_masks[l][nb]).sum() * share[l] for l in LENSES)
            lift = obs / exp
            if lift <= 1:
                continue
            score = obs * math.log(min(lift, LIFT_CAP))
            if best is None or score > best[0] + 1e-12:
                best = (score, nb, obs, lift)
        fallback = best is None
        if fallback:
            nb = np.array(max(discs, key=lambda d: (int(mask[np.array(d, dtype=int)].sum()) if d else 0)), dtype=int)
            obs = int(mask[nb].sum())
            lift = obs / sum((lens_masks[l][nb]).sum() * share[l] for l in LENSES)
            best = (0, nb, obs, lift)
            print("  anchor fallback:", obs, "items in the fullest disc")
        _, nb, obs, lift = best
        sel = nb[mask[nb]]
        m = xy[sel].mean(axis=0)
        return {"x": round(float(m[0]), 4), "y": round(float(m[1]), 4), "obs": obs, "n": int(len(nb)),
                "lift": round(float(lift), 2), "fallback": fallback}

    item_theme = np.array([tkey_idx[it["theme"]] if it["theme"] else -1 for it in placed])
    item_cur = np.array([it["currents"][0] if it["currents"] else -1 for it in placed])

    cur_out = []
    for ci, c in enumerate(currents):
        mask = item_cur == ci
        tot = collections.Counter(it["lens"] for it in items if it["currents"] == [ci])
        assert dict(tot) == {l: n for l, n in cidx["currents"][ci]["counts"].items() if n}, (ci, tot)
        cur_out.append({"name": c["name"], "line": c["line"], "themes": [tkey_idx[k] for k in c["themes"]],
                        "total": [tot.get(l, 0) for l in LENSES],
                        "placed": [int((mask & lens_masks[l]).sum()) for l in LENSES],
                        "anchor": anchor(mask, CUR_R, CUR_GRID, CUR_MIN)})
    mask = item_cur == -1
    tot = collections.Counter(it["lens"] for it in items if not it["currents"])
    assert dict(tot) == cidx["outside_currents"]["counts"], tot
    not_grouped = {"name": "Not grouped by the model", "total": [tot.get(l, 0) for l in LENSES],
                   "placed": [int((mask & lens_masks[l]).sum()) for l in LENSES],
                   "anchor": anchor(mask, CUR_R, CUR_GRID, CUR_MIN)}

    theme_out = []
    for k in theme_keys:
        t = themes[k]
        ti = tkey_idx[k]
        mask = item_theme == ti
        members_all = [i for i in t["ids"] if i in ids]
        assert len(members_all) == t["count"], (k, len(members_all), t["count"])
        theme_out.append({"key": k, "lens": LENS_CODE[t["lens"]], "name": t["name"],
                          "short": "Not grouped by the model" if k in other_keys else short_name(t["name"]),
                          "other": k in other_keys, "current": theme_current.get(k, -1),
                          "total": t["count"], "placed": int(mask.sum()),
                          "anchor": anchor(mask, THEME_R, THEME_GRID, THEME_MIN)})
    for l in LENSES:
        s = sum(t["total"] for t in theme_out if t["lens"] == LENS_CODE[l])
        assert s + (1 if l == "research" else 0) == lens_n[l], (l, s)

    # ---------------- small maps: hexagons per source ----------------
    hex_all = collections.Counter()
    hex_src = collections.defaultdict(collections.Counter)
    for it, (x, y) in zip(placed, xy):
        h = hex_of(x, y)
        s = src_idx[(it["lens"], source_key(it))]
        hex_all[h] += 1
        hex_src[s][h] += 1
    sources = []
    for i, (l, name) in enumerate(src_order):
        all_items = src_items[(l, name)]
        n_placed = sum(1 for it in all_items if it["id"] in P)
        months = sorted({it["date"][:7] for it in all_items})
        sources.append({"name": name, "lens": LENS_CODE[l], "total": len(all_items), "placed": n_placed,
                        "thin": n_placed < THIN, "from": months[0], "to": months[-1],
                        "hex": sorted([q, r, c] for (q, r), c in hex_src[i].items())})
        assert sum(c for _, _, c in sources[-1]["hex"]) == n_placed
    ghost = sorted([q, r, c] for (q, r), c in hex_all.items())

    # ---------------- default box ----------------
    three = [ci for ci, c in enumerate(cur_out) if all(n > 0 for n in c["placed"])]
    big = max(three, key=lambda ci: (sum(cur_out[ci]["placed"]), -ci))
    a = cur_out[big]["anchor"]
    box = [round(a["x"] - BOX_HALF, 4), round(a["y"] - BOX_HALF, 4), round(a["x"] + BOX_HALF, 4), round(a["y"] + BOX_HALF, 4)]
    inb = (xy[:, 0] >= box[0]) & (xy[:, 0] <= box[2]) & (xy[:, 1] >= box[1]) & (xy[:, 1] <= box[3])
    box_lens = [int((inb & lens_masks[l]).sum()) for l in LENSES]
    assert sum(box_lens) > 100, box_lens
    box_terms = distinct_terms([row_of[i] for i in np.where(inb)[0] if i in row_of], 10)

    # ---------------- items ----------------
    def signal(it):
        return it["views"] if it["lens"] == "talks" else it["cites"] if it["lens"] == "research" else it["hn_points"]

    def title(it):
        t = EMOJI.sub("", it["clean_title"] or "").strip()
        return t

    pos = {it["id"]: i for i, it in enumerate(placed)}
    labels = sorted({it["source_label"] for it in items})
    lab_idx = {l: i for i, l in enumerate(labels)}
    out_items = []
    for it in order:
        i = pos.get(it["id"])
        out_items.append([
            it["id"], LENS_CODE[it["lens"]], title(it), it["url"], it["date"],
            src_idx[(it["lens"], source_key(it))], signal(it),
            tkey_idx[it["theme"]] if it["theme"] else -1, it["currents"][0] if it["currents"] else -1,
            round(float(xy[i][0]), 4) if i is not None else None, round(float(xy[i][1]), 4) if i is not None else None,
            rank_of.get(it["id"]), terms_of.get(i, []) if i is not None else [], lab_idx[it["source_label"]],
        ])
    assert all(r[3].startswith("http") for r in out_items)
    n_titled_empty = sum(1 for r in out_items if not r[2])

    un_talk_untitled = sum(1 for it in unplaced if it["lens"] == "talks" and not (it["title"] or "").strip())
    check = layout["check"]
    assert "mix15_2d" in check and "theme15_2d" in check  # neighbours = 15, as named in layout.json
    data = {
        "meta": {
            "script": "proposals/06-field-by-meaning/build.py",
            "n_items": len(items), "n_lens": [lens_n[l] for l in LENSES],
            "n_placed": len(placed), "placed_lens": [placed_n[l] for l in LENSES],
            "n_unplaced": len(unplaced), "unplaced_lens": [sum(1 for it in unplaced if it["lens"] == l) for l in LENSES],
            "unplaced_untitled_talks": un_talk_untitled,
            "n_counted_titles": len(counted), "n_bluesky_placed": len(placed) - len(counted),
            "n_vocab": len(vocab), "empty_titles": n_titled_empty,
            "layout": {"text": layout["params"]["text"], "lens_centred": layout["params"]["lens_centred"],
                       "svd_dims": layout["params"]["svd_dims"], "umap": layout["params"]["umap"],
                       "min_df": layout["params"]["tfidf"]["min_df"], "max_df": layout["params"]["tfidf"]["max_df"],
                       "vocab": layout["params"]["vocab"], "script": layout["script"]},
            "mix": {l: check["mix15_2d"][l] for l in LENSES}, "theme_agree": check["theme15_2d"], "mix_k": 15,
            "months": [min(it["month"] for it in items), max(it["month"] for it in items)],
            "anchor": {"cur_r": CUR_R, "cur_grid": CUR_GRID, "cur_min": CUR_MIN, "theme_r": THEME_R,
                       "theme_grid": THEME_GRID, "theme_min": THEME_MIN, "lift_cap": LIFT_CAP},
            "cells": {"grids": GRIDS, "min": CELL_MIN, "min_in": TERM_MIN_IN, "min_df": TERM_MIN_DF, "z": Z_MIN,
                      "per_cell": TERMS_PER_CELL, "prior": PRIOR_SCALE},
            "hex": {"w": HEX_W, "s": HEX_S, "steps": [0.005, 0.01, 0.02]},
            "thin": THIN,
            "lift_min": 10, "lift_floor": 1.5,
            "unranked": unranked,
            "box": {"bbox": box, "half": BOX_HALF, "current": big, "lens": box_lens, "terms": box_terms},
            "bounds": [round(float(xy[:, 0].min()), 4), round(float(xy[:, 1].min()), 4),
                       round(float(xy[:, 0].max()), 4), round(float(xy[:, 1].max()), 4)],
        },
        "lenses": [{"key": "talks", "one": "talk", "many": "talks"}, {"key": "research", "one": "paper", "many": "papers"},
                   {"key": "news", "one": "news item", "many": "news items"}],
        "currents": cur_out, "not_grouped": not_grouped, "themes": theme_out,
        "sources": sources, "ghost": ghost,
        "rank_groups": [{"name": g, "unit": u} for g, u in rank_groups],
        "vocab": vocab, "df": df.tolist(), "labels": labels,
        "cells": cells,
        "items": out_items,
    }
    s = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    assert len(s.encode()) < 2.5e6, len(s.encode())
    (HERE / "data.json").write_text(s)
    print(f"data.json {len(s.encode()) / 1e6:.2f} MB: {len(placed)} placed, {len(unplaced)} unplaced, "
          f"{len(vocab)} words, cells {[len(cells[str(g)]) for g in GRIDS]}, default box {box_lens} around current {big}")
    print("box words:", [vocab[t] for t, _, _ in box_terms])
    print("no rank:", [(src_order[i][1], n, t) for i, n, t in unranked])
    for ci, c in enumerate(cur_out):
        print(f"  current {ci} anchor {c['anchor']}")


if __name__ == "__main__":
    main()
