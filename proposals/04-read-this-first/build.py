#!/usr/bin/env python3
"""Proposal 04 Read This First: a reading list per conversation, ranked by six signals the reader weights.

Run from the project root with the project venv:
  .venv/bin/python proposals/04-read-this-first/build.py

Reads   data/currents.json, data/themes-*.json, data/derived/items.json (+ abstracts.json, news_text.json
        through scripts/space.py for the meaning space)
Writes  proposals/04-read-this-first/data.json

Every signal is a rank inside a group, never a raw count compared across groups:
  watched    YouTube views, mid-rank percentile among the talks of the same conference and year
             (series + year, so the few online sessions count with their event); talks without a view
             count get no value (World's Fair 2025 has none)
  cited      OpenAlex cites, mid-rank percentile among the venue papers of the same venue and year;
             arXiv preprints have no cites
  discussed  Hacker News points, mid-rank percentile among all 731 HN stories; newsletters have no points
  model pick the model named the item as a key item of its conversation, or cited its id in the
             conversation's industry or research text (currents.json)
  recent     mid-rank percentile of the date among all items of the same lens (talks against talks ...)
  central    cosine to the conversation's centroid in the lens-centred full-text space of scripts/space.py
             (the space behind data/derived/layout.json), as a mid-rank percentile among the
             conversation's items of the same lens
Mid-rank percentile: (items below + half the items tied) / items in the group.
The page's script only weights and adds these; the weights are the reader's.

Also computed for the page's limits (facts):
  small groups   attention groups with fewer than SMALL_GROUP items with a count (their percentile moves in big steps)
  recent bias    the Recent range of arXiv preprints and how many venue papers are as new as the oldest preprint
  second space   how far Central depends on the word space: a plain TF-IDF space of the raw titles and text
                 (data/*.jsonl, English stop words, its own SVD), its centroid cosines set against Central by
                 Spearman rank correlation in every conversation and kind with CENTRAL_ALT_MIN_N or more items
"""
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from common import load_currents, load_themes  # noqa: E402
from space import build_space, lens_center, load_derived, texts_for  # noqa: E402
from build_layout import DIMS, STOP_LEVEL  # noqa: E402  (the same space as layout.json)

SIGNALS = [
    # key, label, what it measures (shown beside the slider)
    ("watched", "Watched", "Views, ranked within its conference"),
    ("cited", "Cited", "Cites, ranked within venue and year"),
    ("discussed", "Discussed", "HN points, ranked among HN stories"),
    ("pick", "Model pick", "Named or cited by the model here"),
    ("recent", "Recent", "Date, ranked against its own kind"),
    ("central", "Central", "Wording close to the conversation"),
]
DEFAULT_WEIGHT = 2
MAX_WEIGHT = 4
SMALL_GROUP = 30        # a rank group with fewer items with a count is marked small on the page
CENTRAL_ALT_MIN_N = 20  # pools compared in the second-space check
ID_RE = re.compile(r"\b([TRN]\d+)\b")


def midrank_pct(values):
    """Mid-rank percentile and rank-from-top (1 = highest; tied items share the best rank) for each value."""
    arr = np.asarray(values, dtype=float)
    s = np.sort(arr)
    n = len(arr)
    below = np.searchsorted(s, arr, side="left")
    upto = np.searchsorted(s, arr, side="right")
    tied = upto - below
    pct = (below + 0.5 * tied) / n
    rank = n - upto + 1
    return pct, rank, tied


def main():
    items, abstracts, news_text = load_derived()
    by_id = {it["id"]: it for it in items}
    themes = load_themes()
    cur_doc = load_currents()
    currents = cur_doc["currents"]

    # ---------- sizes, asserted against the source files ----------
    n_lens = Counter(it["lens"] for it in items)
    assert n_lens == {"talks": 1359, "research": 2591, "news": 957}, n_lens
    for lens in ("talks", "research", "news"):
        with open(ROOT / "data" / f"{lens}.jsonl") as f:
            assert sum(1 for line in f if line.strip()) == n_lens[lens], lens
    assert len(currents) == 14
    kinds = Counter(it["source_kind"] for it in items)
    assert kinds["preprint"] == 995 and kinds["venue paper"] == 1596 and kinds["Hacker News"] == 731

    # ---------- watched: views within conference series + year ----------
    def talk_group(it):
        return f"{it['source_group']} {it['date'][:4]}"

    def paper_group(it):
        return f"{it['source_label']} {it['date'][:4]}"

    groups = {}  # label -> dict
    att = {}     # id -> (pct, rank, tied)

    def rank_group(label, kind, members, key):
        have = [it for it in members if it[key] is not None]
        groups[label] = {"label": label, "kind": kind, "n_all": len(members), "n_with": len(have)}
        if have:
            pct, rank, tied = midrank_pct([it[key] for it in have])
            for it, p, r, t in zip(have, pct, rank, tied):
                att[it["id"]] = (float(p), int(r), int(t))

    talks = [it for it in items if it["lens"] == "talks"]
    by_g = defaultdict(list)
    for it in talks:
        by_g[talk_group(it)].append(it)
    for g, members in by_g.items():
        rank_group(g, "talk", members, "views")
    venue = [it for it in items if it["source_kind"] == "venue paper"]
    by_g = defaultdict(list)
    for it in venue:
        by_g[paper_group(it)].append(it)
    for g, members in by_g.items():
        rank_group(g, "paper", members, "cites")
    hn = [it for it in items if it["source_kind"] == "Hacker News"]
    rank_group("Hacker News", "hn", hn, "hn_points")
    n_views = sum(1 for it in talks if it["views"] is not None)
    n_cites = sum(1 for it in venue if it["cites"] is not None)
    assert n_views == 1035 and n_cites == 1596 and len(att) == 1035 + 1596 + 731, (n_views, n_cites, len(att))

    # ---------- recent: date within lens ----------
    recent = {}
    for lens in ("talks", "research", "news"):
        members = [it for it in items if it["lens"] == lens]
        dates = sorted({it["date"] for it in members})
        idx = {d: i for i, d in enumerate(dates)}
        pct, _, _ = midrank_pct([idx[it["date"]] for it in members])
        for it, p in zip(members, pct):
            recent[it["id"]] = float(p)

    # ---------- model picks per conversation ----------
    picks_by_cur = []
    for c in currents:
        cited = set(ID_RE.findall((c.get("industry") or "") + " " + (c.get("research") or "")))
        keys = set(c["key_ids"])
        picks_by_cur.append({i: (1 if i in keys else 0) + (2 if i in cited else 0) for i in keys | cited})
    all_picks = set().union(*[set(p) for p in picks_by_cur])
    assert len(all_picks) == 134, len(all_picks)
    assert all(i in by_id for i in all_picks)

    # ---------- conversation membership (each theme is in at most one current) ----------
    cur_ids = []
    for k, c in enumerate(currents):
        ids = [it["id"] for it in items if k in it["currents"]]
        from_themes = [i for t in c["themes"] for i in themes[t]["ids"]]
        assert sorted(ids) == sorted(from_themes), k
        cur_ids.append(ids)
    ci = json.load(open(ROOT / "data/derived/currents_index.json"))
    for k, ids in enumerate(cur_ids):
        for lens in ("talks", "research", "news"):
            assert sum(1 for i in ids if by_id[i]["lens"] == lens) == ci["currents"][k]["counts"].get(lens, 0), (k, lens)
    in_any = set().union(*map(set, cur_ids))
    assert len(in_any) == sum(map(len, cur_ids))  # no item in two conversations

    # ---------- central: cosine to the conversation's centroid, lens-centred full-text space ----------
    lens_arr = np.array([it["lens"] for it in items])
    full = texts_for(items, abstracts, news_text, "full")
    Z, ok, info = build_space(full, stop_level=STOP_LEVEL, dims=DIMS, seed=0)
    Zc = lens_center(Z, ok, lens_arr)
    row = {it["id"]: k for k, it in enumerate(items)}
    central = {}  # id -> (pct, rank, n, cos)
    no_vector_in_cur = 0
    for k, ids in enumerate(cur_ids):
        rows = [row[i] for i in ids if ok[row[i]]]
        cvec = Zc[rows].mean(axis=0)
        cvec /= np.linalg.norm(cvec)
        for lens in ("talks", "research", "news"):
            mem = [i for i in ids if by_id[i]["lens"] == lens and ok[row[i]]]
            no_vector_in_cur += sum(1 for i in ids if by_id[i]["lens"] == lens and not ok[row[i]])
            if not mem:
                continue
            cos = Zc[[row[i] for i in mem]] @ cvec
            pct, rank, _ = midrank_pct(cos)
            for i, p, r, cs in zip(mem, pct, rank, cos):
                central[i] = (float(p), int(r), len(mem), float(cs))
    assert no_vector_in_cur == 18, no_vector_in_cur

    # ---------- the same paper twice (venue + arXiv) ----------
    norm = lambda s: re.sub(r"\s+", " ", (s or "").strip().lower())
    by_title = defaultdict(list)
    for it in items:
        if it["lens"] == "research":
            by_title[norm(it["title"])].append(it)
    twin = {}
    for its in by_title.values():
        if len(its) == 2:
            a, b = its
            twin[a["id"]], twin[b["id"]] = b["id"], a["id"]
    assert len(twin) == 76, len(twin)

    # ---------- items: every item in a conversation ----------
    group_list = sorted(groups.values(), key=lambda g: (g["kind"], g["label"]))
    g_index = {g["label"]: k for k, g in enumerate(group_list)}
    out_items = []
    for k, ids in enumerate(cur_ids):
        for i in ids:
            it = by_id[i]
            kind = {"conference talk": "talk", "venue paper": "paper", "preprint": "preprint",
                    "Hacker News": "hn", "newsletter": "letter", "Bluesky": "bluesky"}[it["source_kind"]]
            o = {"id": i, "l": it["lens"], "k": kind, "t": it["clean_title"] or it["title"], "u": it["url"],
                 "d": it["date"], "s": it["source_label"], "th": it["theme"], "cu": k,
                 "r": round(recent[i], 4)}
            if kind == "talk":
                o["g"] = g_index[talk_group(it)]
                if it["views"] is not None:
                    o["v"] = it["views"]
                if it["speakers"]:
                    o["sp"] = ", ".join(it["speakers"])
                if it["org"]:
                    o["o"] = it["org"]
            elif kind == "paper":
                o["g"] = g_index[paper_group(it)]
                o["c"] = it["cites"]
            elif kind == "hn":
                o["g"] = g_index["Hacker News"]
                o["p"] = it["hn_points"]
            if i in att:
                p, r, t = att[i]
                o["a"], o["ar"] = round(p, 4), r
                if t > 1:
                    o["at"] = t
            if i in central:
                p, r, n, _ = central[i]
                o["ce"], o["cr"] = round(p, 4), r
            pk = picks_by_cur[k].get(i, 0)
            if pk:
                o["pk"] = pk
            if i in twin:
                o["tw"], o["tws"] = twin[i], by_id[twin[i]]["source_label"]
            out_items.append(o)

    # ---------- conversations ----------
    out_cur = []
    for k, c in enumerate(currents):
        ids = cur_ids[k]
        n_by = Counter(by_id[i]["lens"] for i in ids)
        n_kind = Counter(by_id[i]["source_kind"] for i in ids)
        outside = []
        for i, pk in sorted(picks_by_cur[k].items(), key=lambda x: (x[0][0], int(x[0][1:]))):
            if i not in set(ids):
                it = by_id[i]
                home = it["currents"][0] if it["currents"] else None
                outside.append({"id": i, "l": it["lens"], "t": it["clean_title"] or it["title"], "u": it["url"],
                                "d": it["date"], "s": it["source_label"], "pk": pk, "home": home})
        out_cur.append({
            "i": k, "name": c["name"], "line": c["line"], "themes": c["themes"],
            "n": len(ids), "n_lens": {L: n_by.get(L, 0) for L in ("talks", "research", "news")},
            "n_kind": {"talk": n_kind.get("conference talk", 0), "paper": n_kind.get("venue paper", 0),
                       "preprint": n_kind.get("preprint", 0), "hn": n_kind.get("Hacker News", 0),
                       "letter": n_kind.get("newsletter", 0)},
            "picks_in": sum(1 for i in ids if i in picks_by_cur[k]),
            "picks_out": outside,
        })
        assert len(ids) == sum(out_cur[-1]["n_kind"].values()), k  # no Bluesky post sits in a conversation

    out_themes = {}
    for key, t in themes.items():
        if any(key in c["themes"] for c in currents):
            out_themes[key] = {"name": t["name"], "lens": t["lens"], "n": len(t["ids"])}

    # ---------- Recent favours preprints: arXiv covers only the newest months ----------
    pre_ids = [it["id"] for it in items if it["source_kind"] == "preprint"]
    pre_r = [recent[i] for i in pre_ids]
    pre_dates = sorted(by_id[i]["date"] for i in pre_ids)
    venue_new = sum(1 for it in venue if it["date"] >= pre_dates[0])
    assert venue_new == sum(1 for it in venue if recent[it["id"]] >= min(pre_r)), venue_new

    # ---------- small rank groups ----------
    small = [{"label": g["label"], "kind": g["kind"], "n_with": g["n_with"]}
             for g in group_list if 0 < g["n_with"] < SMALL_GROUP]

    # ---------- a second word space: how much Central depends on the space chosen ----------
    from scipy.stats import spearmanr
    from sklearn.decomposition import TruncatedSVD
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.preprocessing import normalize
    raw = []
    for lens in ("talks", "research", "news"):
        with open(ROOT / "data" / f"{lens}.jsonl") as f:
            raw += [json.loads(line) for line in f if line.strip()]
    X2 = TfidfVectorizer(stop_words="english", sublinear_tf=True, min_df=2, max_df=0.5).fit_transform(
        [r["title"] + ". " + (r.get("text") or "") for r in raw])
    Z2 = normalize(TruncatedSVD(100, random_state=1).fit_transform(X2))
    lens2 = np.array([by_id[r["id"]]["lens"] for r in raw])
    for lens in ("talks", "research", "news"):
        Z2[lens2 == lens] -= Z2[lens2 == lens].mean(axis=0)
    Z2 = normalize(Z2)
    row2 = {r["id"]: k for k, r in enumerate(raw)}
    rhos = []
    for k, c in enumerate(currents):
        ids_t = [i for t in c["themes"] for i in themes[t]["ids"]]
        cv = Z2[[row2[i] for i in ids_t]].mean(axis=0)
        cv /= np.linalg.norm(cv)
        for lens in ("talks", "research", "news"):
            mem = [i for i in ids_t if by_id[i]["lens"] == lens and i in central]
            if len(mem) >= CENTRAL_ALT_MIN_N:
                rhos.append(spearmanr([round(central[i][0], 4) for i in mem], Z2[[row2[i] for i in mem]] @ cv).correlation)

    # ---------- facts the page prints ----------
    cites_by_year = {y: [it["cites"] for it in venue if it["date"][:4] == y] for y in ("2025", "2026")}
    talks_no_views = [it for it in talks if it["views"] is None]
    wf25 = groups["World's Fair 2025"]
    dates_all = sorted(it["date"] for it in items if len(it["date"]) == 10)
    picks_home = set()
    for k, ids in enumerate(cur_ids):
        picks_home |= {i for i in ids if i in picks_by_cur[k]}
    facts = {
        "n_items": len(items), "n_lens": dict(n_lens),
        "n_in_conversations": len(in_any), "n_outside": len(items) - len(in_any),
        "n_conversations": len(currents),
        "talks_with_views": n_views, "talks_without_views": len(talks_no_views),
        "wf25_talks": wf25["n_all"], "wf25_with_views": wf25["n_with"],
        "venue_papers": len(venue), "preprints": kinds["preprint"], "hn": len(hn),
        "newsletters": kinds["newsletter"], "bluesky": kinds["Bluesky"],
        "bluesky_in_conversations": sum(1 for it in items if it["source_kind"] == "Bluesky" and it["currents"]),
        "cites_median": {y: statistics.median(v) for y, v in cites_by_year.items()},
        "cites_n": {y: len(v) for y, v in cites_by_year.items()},
        "cites_zero": {y: sum(1 for x in v if x == 0) for y, v in cites_by_year.items()},
        "picks_total": len(all_picks), "picks_in_home": len(picks_home),
        "no_vector_in_conversations": no_vector_in_cur, "twins": len(twin) // 2,
        "space_dims": DIMS, "space_vocab": info["vocab"],
        "date_last": dates_all[-1],
        "recent_preprints": {"min": round(min(pre_r), 4), "max": round(max(pre_r), 4),
                             "date_min": pre_dates[0], "date_max": pre_dates[-1]},
        "venue_as_new_as_oldest_preprint": venue_new,
        "small_groups": small,
        "central_alt": {"median": round(float(statistics.median(rhos)), 2), "min": round(float(min(rhos)), 2),
                        "pools": len(rhos), "min_n": CENTRAL_ALT_MIN_N},
    }
    assert facts["bluesky_in_conversations"] == 0
    assert facts["cites_median"] == {"2025": 18, "2026": 2}, facts["cites_median"]

    data = {
        "meta": {
            "made": "proposals/04-read-this-first/build.py",
            "signals": [{"key": k, "label": lab, "what": w} for k, lab, w in SIGNALS],
            "default_weight": DEFAULT_WEIGHT, "max_weight": MAX_WEIGHT, "small_group": SMALL_GROUP,
            "open_on": 0, "facts": facts,
        },
        "groups": group_list,
        "themes": out_themes,
        "currents": out_cur,
        "items": out_items,
    }
    # the opening conversation fills all four role picks
    c0 = out_cur[data["meta"]["open_on"]]["n_kind"]
    assert c0["talk"] and c0["paper"] and c0["hn"] and c0["preprint"]
    path = HERE / "data.json"
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    size = path.stat().st_size / 1e6
    assert size < 2.5, size
    print(f"data.json {size:.2f} MB: {len(out_items)} items in {len(out_cur)} conversations, "
          f"{len(group_list)} rank groups, {len(all_picks)} model picks ({len(picks_home)} in their own conversation), "
          f"{no_vector_in_cur} items without a vector")


if __name__ == "__main__":
    main()
