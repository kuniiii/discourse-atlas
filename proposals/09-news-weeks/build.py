#!/usr/bin/env python3
"""News Week by Week (proposal 09): week by week, which conversations did the news carry, and did any of them
jump beyond what chance gives?

Reads   data/derived/items.json      every news item with its week date, points, links, theme and current
        data/news.jsonl              raw news rows, only to match the sorted week the way scripts/profile.py does
        data/themes-news.json        news theme names (which themes feed each row)
        data/currents.json           current names and order
        data/sorted-2026-11-30.json  the sorted week: a second model pass that filed 16 to 30 Nov into currents
        data/derived/profile.json    only to cross-check the sorted-week counts
Writes  proposals/09-news-weeks/data.json

Method
- Hacker News alone is the steady weekly series (731 stories, all 150 points or more). Weeks start on Monday.
  13 full weeks run from 31 Aug to 29 Nov 2026; the week of 30 Nov is one day (2 stories) and is drawn grey,
  outside every band.
- Rows: each current with Hacker News stories (9), plus "fits no current" (the news "Other" theme). A story sits in
  the row of its theme's current (each theme is in at most one current). Themes and currents are grouped by a
  model; the items, dates, points and links are facts.
- Band: a row's usual share p = its stories over the 13 full weeks / all 729 stories in those weeks. In week w with
  n_w stories, chance gives X ~ Binomial(n_w, p); expected = n_w * p. A count k is inside the band when both
  one-sided tails are at least 2.5%: P(X >= k) >= 0.025 and P(X <= k) >= 0.025 (a two-sided 95% band).
- Multiple testing: 130 cells are 130 tries. The page prints how many cells chance alone would push outside the
  band (the exact sum of the outside probabilities, which is below 130 x 5% because counts are whole numbers), and
  which cells survive a Bonferroni correction: two-sided p = 2 x the smaller tail, times 130, below 0.05.
- Newsletters (89) and Bluesky posts (137) are a separate layer: most start on 16 Nov, so they stay out of the band.
- Sorted week: items are matched to news.jsonl by url, by the linked page in `text`, or by title without points,
  the same three keys as scripts/profile.py. The theme route's verdict per matched item: same current, news Other
  (no current), or a different current.
- Row-end context: the current's share of all talks (1,359) and all papers (2,591), whole window, not on this clock.

Run: .venv/bin/python proposals/09-news-weeks/build.py
"""
import collections
import datetime as dt
import json
import pathlib
import sys
from fractions import Fraction

from scipy.stats import binom

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from common import DATA, DERIVED, HN_POINTS_RE, load_currents, load_items, norm_space  # noqa: E402

ALPHA_TAIL = 0.025          # each tail of the two-sided 95% band
FAMILY_ALPHA = 0.05         # Bonferroni: two-sided p x number of cells below this
POINT_BINS = [150, 500, 1000]   # dot size bins: 150 to 499, 500 to 999, 1,000 or more
FAM = {"Hacker News": "h", "newsletter": "n", "Bluesky": "b"}


def monday(d):
    D = dt.date.fromisoformat(d)
    return (D - dt.timedelta(days=D.weekday())).isoformat()


def r4(x):
    return float(f"{x:.4g}")


# ------------------------------------------------------------------ load
items = json.load(open(DERIVED / "items.json"))
news = [i for i in items if i["lens"] == "news"]
talks = [i for i in items if i["lens"] == "talks"]
papers = [i for i in items if i["lens"] == "research"]
currents = load_currents()["currents"]
cur_names = [c["name"] for c in currents]
themes_news_meta = json.load(open(DATA / "themes-news.json"))
themes_news = themes_news_meta["themes"]
theme_name = {f"news:{i}": t["name"] for i, t in enumerate(themes_news)}
sorted_week = json.load(open(DATA / "sorted-2026-11-30.json"))
profile = json.load(open(DERIVED / "profile.json"))

assert len(news) == 957 and len(talks) == 1359 and len(papers) == 2591, (len(news), len(talks), len(papers))
hn = [i for i in news if i["source_kind"] == "Hacker News"]
assert len(hn) == 731 and all(i["source_label"] == "HN" for i in hn)
assert all(i["hn_points"] is not None and i["hn_points"] >= 150 for i in hn)
fam_count = collections.Counter(i["source_kind"] for i in news)
assert fam_count == {"Hacker News": 731, "newsletter": 89, "Bluesky": 137}, fam_count
assert all(len(i["currents"]) <= 1 for i in news)

# ------------------------------------------------------------------ weeks
weeks = sorted({monday(i["date"]) for i in news})
assert len(weeks) == 14 and weeks[0] == "2026-08-31" and weeks[-1] == "2026-11-30", weeks
last_day = max(i["date"] for i in news)
full = weeks[:13]
wk_index = {w: k for k, w in enumerate(weeks)}
per_week = collections.Counter((monday(i["date"]), i["source_kind"]) for i in news)
week_rows = []
for w in weeks:
    end = (dt.date.fromisoformat(w) + dt.timedelta(days=6)).isoformat()
    days = 7 if w in full else (dt.date.fromisoformat(last_day) - dt.date.fromisoformat(w)).days + 1
    week_rows.append({"start": w, "end": min(end, last_day), "days": days, "full": w in full,
                      "hn": per_week[(w, "Hacker News")], "nl": per_week[(w, "newsletter")], "bs": per_week[(w, "Bluesky")]})
hn_full = [per_week[(w, "Hacker News")] for w in full]
N13 = sum(hn_full)
assert N13 == 729 and min(hn_full) == 45 and max(hn_full) == 66, (N13, hn_full)
assert week_rows[-1]["days"] == 1 and week_rows[-1]["hn"] == 2

# ------------------------------------------------------------------ the news items the page draws
# one compact list: [id, family, title, url, ext_url, date, points, source_label, theme]
NEWS = []
nidx = {}
for i in sorted(news, key=lambda i: (i["date"], -(i["hn_points"] or 0), int(i["id"][1:]))):
    nidx[i["id"]] = len(NEWS)
    NEWS.append([i["id"], FAM[i["source_kind"]], i["clean_title"] or "", i["url"], i["ext_url"], i["date"],
                 i["hn_points"], i["source_label"], i["theme"]])
assert all(r[3].startswith("http") for r in NEWS)


def row_of(i):
    return i["currents"][0] if i["currents"] else None


def by_points(ids):
    return sorted(ids, key=lambda k: (-(NEWS[k][6] or 0), NEWS[k][5], NEWS[k][0]))


# ------------------------------------------------------------------ rows with Hacker News stories, and their cells
hn_rows = collections.Counter(row_of(i) for i in hn if monday(i["date"]) in full)
assert sum(hn_rows.values()) == N13
row_keys = [c for c, _ in sorted(((c, n) for c, n in hn_rows.items() if c is not None), key=lambda x: (-x[1], x[0]))]
row_keys.append(None)   # "fits no current" last, drawn with the same weight
assert len(row_keys) == 10

cells_all = []      # (row position, week position, cell dict) for the stats
ROWS = []
for rk in row_keys:
    p = hn_rows[rk] / N13
    in_row = [i for i in news if row_of(i) == rk]
    row_themes = sorted({i["theme"] for i in in_row}, key=lambda t: int(t.split(":")[1]))
    cells = []
    for w in weeks:
        ids = [nidx[i["id"]] for i in in_row if monday(i["date"]) == w]
        hn_ids = by_points([k for k in ids if NEWS[k][1] == "h"])
        layer = sorted([k for k in ids if NEWS[k][1] != "h"], key=lambda k: (NEWS[k][1], NEWS[k][5], NEWS[k][0]))
        cell = {"k": len(hn_ids), "ids": hn_ids, "layer": layer}
        if w in full:
            n = per_week[(w, "Hacker News")]
            k = len(hn_ids)
            ks = range(n + 1)
            inside = [j for j in ks if binom.sf(j - 1, n, p) >= ALPHA_TAIL and binom.cdf(j, n, p) >= ALPHA_TAIL]
            lo, hi = min(inside), max(inside)
            assert inside == list(range(lo, hi + 1))
            p_hi, p_lo = float(binom.sf(k - 1, n, p)), float(binom.cdf(k, n, p))
            p_out = float(sum(binom.pmf(j, n, p) for j in ks if j < lo or j > hi))
            p2 = min(1.0, 2 * min(p_hi, p_lo))
            flag = "high" if p_hi < ALPHA_TAIL else "low" if p_lo < ALPHA_TAIL else None
            assert (flag is None) == (lo <= k <= hi)
            # expected = n x m / 729, kept at full precision: the page rounds it once, to one decimal. A denominator
            # of 729 never gives an exact x.x5 tie, so that single rounding is always right (checked against Fraction).
            e_exact = Fraction(n * hn_rows[rk], N13)
            e = float(f"{float(e_exact):.6f}")
            assert abs((e_exact * 10) % 1 - Fraction(1, 2)) > Fraction(1, 10000), e_exact   # far from a x.x5 tie
            assert f"{e:.1f}" == f"{float(e_exact):.1f}"
            # cover: the chance a week of this size lands inside [lo, hi]; at least 95% by construction, often more
            cover = 1 - p_out
            assert 1 - 2 * ALPHA_TAIL <= cover <= 1
            cell.update({"n": n, "e": e, "lo": lo, "hi": hi, "p_hi": r4(p_hi), "p_lo": r4(p_lo),
                         "p2": r4(p2), "flag": flag, "cover": float(f"{cover:.6f}"), "p_out": p_out})
            cells_all.append((len(ROWS), wk_index[w], cell))
        cells.append(cell)
    # the row's news themes with their Hacker News stories in the 13 full weeks, the same window as n13, so the
    # tooltip's theme counts add up to its headline
    th13 = [[t, theme_name[t], sum(1 for i in in_row if i["theme"] == t and i["source_kind"] == "Hacker News"
                                   and monday(i["date"]) in full)] for t in row_themes]
    th13 = [t for t in th13 if t[2] > 0]
    assert sum(t[2] for t in th13) == hn_rows[rk], (rk, th13, hn_rows[rk])
    ROWS.append({
        "kind": "none" if rk is None else "hn",
        "current": rk,
        "name": "Fits no current" if rk is None else cur_names[rk],
        "themes": th13,
        "n13": hn_rows[rk], "p": round(p, 5),
        "hn_all": sum(1 for i in in_row if i["source_kind"] == "Hacker News"),
        "layer_all": sum(1 for i in in_row if i["source_kind"] != "Hacker News"),
        "talks": sum(1 for i in talks if (i["currents"][0] if i["currents"] else None) == rk),
        "papers": sum(1 for i in papers if (i["currents"][0] if i["currents"] else None) == rk),
        "cells": cells,
    })

# ------------------------------------------------------------------ the truth check
n_cells = len(cells_all)
assert n_cells == 130
high = [(r, w, c) for r, w, c in cells_all if c["flag"] == "high"]
low = [(r, w, c) for r, w, c in cells_all if c["flag"] == "low"]
chance_out = sum(c["p_out"] for _, _, c in cells_all)
survive = [(r, w, c) for r, w, c in cells_all if c["p2"] * n_cells < FAMILY_ALPHA]
for _, _, c in cells_all:
    c["survives"] = c["p2"] * n_cells < FAMILY_ALPHA
    del c["p_out"]
# the judges' check (selection.json build_notes): 3 high, 3 low, one jump, '100x faster' week of 2 Nov, 12 vs 3.4
assert len(high) == 3 and len(low) == 3, (len(high), len(low))
assert len(survive) == 1
sr, sw_, sc = survive[0]
assert ROWS[sr]["name"] == "100x faster, but not the company" and weeks[sw_] == "2026-11-02" and sc["k"] == 12
assert round(sc["e"], 1) == 3.4
m_row = next(k for k, r in enumerate(ROWS) if r["current"] == cur_names.index("Machines that improve themselves and make discoveries"))
m_cell = ROWS[m_row]["cells"][wk_index["2026-11-16"]]
assert m_cell["k"] == 19 and round(m_cell["e"], 1) == 11.3 and 0.01 <= m_cell["p_hi"] < 0.025

# ------------------------------------------------------------------ sorted week: match like scripts/profile.py
raw_news = [r for r in load_items() if r["_lens"] == "news"]
by_url = {r["url"]: r for r in raw_news}
by_link = {r["text"]: r for r in raw_news if (r["text"] or "").startswith("http")}
by_title = {norm_space(HN_POINTS_RE.sub("", r["title"])).lower(): r for r in raw_news if norm_space(r["title"])}


def match(it):
    u, t = it.get("url"), norm_space(HN_POINTS_RE.sub("", it.get("title", ""))).lower()
    return by_url.get(u) or by_link.get(u) or (by_title.get(t) if t else None)


item_by_id = {i["id"]: i for i in news}
SW = []             # [title, url, family, source, news index or None, verdict, other current or None]
BLOCKS = []
verdicts = collections.Counter()
for kind, blocks in (("current", sorted_week["sorted"]), ("candidate", sorted_week["new"])):
    for b in blocks:
        name = b.get("current") if kind == "current" else b["name"]
        ci = cur_names.index(name) if kind == "current" else None
        idxs = []
        for it in b["items"]:
            m = match(it)
            if m:
                i = item_by_id[m["id"]]
                fam = FAM[i["source_kind"]]
                rc = row_of(i)
                if kind == "current":
                    v = "same" if rc == ci else "other" if rc is None else "different"
                    verdicts[v] += 1
                else:
                    v = "other" if rc is None else "different"
                SW.append([i["clean_title"] or it["title"], i["url"], fam, i["source_label"], nidx[i["id"]], v,
                           cur_names[rc] if rc is not None and v == "different" else None])
            else:
                src = it.get("source", "")
                fam = "h" if src == "Hacker News" else "b" if src.startswith("Bluesky") else "n"
                SW.append([it["title"], it["url"], fam, src, None, "missing", None])
            idxs.append(len(SW) - 1)
        BLOCKS.append({"kind": kind, "name": name, "current": ci, "note": b.get("note", ""), "items": idxs})

sw_p = profile["currents"]["sorted_week"]
n_matched = sum(1 for s in SW if s[4] is not None)
assert len(SW) == sw_p["items_total"] == 114
assert n_matched == sw_p["items_matched_to_news_jsonl"] == 100
assert sum(verdicts.values()) == sw_p["matched_items_in_sorted_blocks"] == 77
assert verdicts["same"] == sw_p["matched_items_theme_current_agrees"] == 25
assert verdicts["other"] == sw_p["sorted_block_items_theme_says"]["news Other (no current)"] == 37
assert verdicts["different"] == sw_p["sorted_block_items_theme_says"]["a different current"] == 15
missing = [s for s in SW if s[4] is None]
assert len(missing) == 14 and all(s[2] == "h" for s in missing)
sw_dates = sorted(NEWS[s[4]][5] for s in SW if s[4] is not None)
assert sw_dates[0] == "2026-11-16" and sw_dates[-1] == "2026-11-30"
sw_fam = collections.Counter(s[2] for s in SW)
# the sorted file's own source labels (not the matched item's): one item it filed as Hacker News matches a newsletter post
filed = [it.get("source", "") for blocks in (sorted_week["sorted"], sorted_week["new"]) for b in blocks for it in b["items"]]
sw_fam_source = collections.Counter("h" if s == "Hacker News" else "b" if s.startswith("Bluesky") else "n" for s in filed)
assert len(filed) == len(SW)
assert sw_fam == {"h": 42, "n": 32, "b": 40} and sw_fam_source == {"h": 43, "n": 31, "b": 40}, (sw_fam, sw_fam_source)

# attach blocks to rows; currents with a block but no Hacker News row, and the candidates, become rows of their own
row_of_current = {r["current"]: k for k, r in enumerate(ROWS) if r["kind"] == "hn"}
for bi, b in enumerate(BLOCKS):
    if b["kind"] == "current" and b["current"] in row_of_current:
        ROWS[row_of_current[b["current"]]]["block"] = bi
for bi, b in enumerate(BLOCKS):
    if b["kind"] == "current" and b["current"] not in row_of_current:
        ci = b["current"]
        assert not any(row_of(i) == ci for i in news)       # the theme route gives this current no news at all
        ROWS.append({"kind": "sorted", "current": ci, "name": cur_names[ci], "block": bi, "themes": [],
                     "talks": sum(1 for i in talks if ci in i["currents"]),
                     "papers": sum(1 for i in papers if ci in i["currents"])})
# order the sorted-only currents by the model's own order (not by block size: blocks are too small to rank)
tail = sorted([r for r in ROWS if r["kind"] == "sorted"], key=lambda r: r["current"])
ROWS = [r for r in ROWS if r["kind"] != "sorted"] + tail
for bi, b in enumerate(BLOCKS):
    if b["kind"] == "candidate":
        ROWS.append({"kind": "candidate", "current": None, "name": b["name"], "block": bi, "themes": []})
no_block = [c for c in cur_names if c not in {b["name"] for b in BLOCKS if b["kind"] == "current"}]
assert no_block == ["Show your work: calibrated reliance"]
show_your_work_news = sum(1 for i in news if row_of(i) == cur_names.index(no_block[0]))

# ------------------------------------------------------------------ facts for the page
pts = [i["hn_points"] for i in hn]
bins = [sum(1 for x in pts if lo_ <= x < hi_) for lo_, hi_ in zip(POINT_BINS, POINT_BINS[1:] + [10 ** 9])]
assert sum(bins) == 731


def cell_ref(r, w, c):
    return {"row": r, "week": w, "k": c["k"], "e": c["e"], "flag": c["flag"], "p_hi": c["p_hi"], "p_lo": c["p_lo"], "p2": c["p2"]}


nl_from_16 = sum(1 for i in news if i["source_kind"] == "newsletter" and i["date"] >= "2026-11-16")
bs_dates = sorted(i["date"] for i in news if i["source_kind"] == "Bluesky")
STATS = {
    "n_cells": n_cells, "n_rows": len(row_keys), "n_weeks": len(full),
    "high": [cell_ref(*x) for x in high], "low": [cell_ref(*x) for x in low],
    "n_out": len(high) + len(low), "chance_out": round(chance_out, 2), "nominal_out": round(n_cells * 2 * ALPHA_TAIL, 2),
    "survive": [cell_ref(*x) for x in survive], "family_alpha": FAMILY_ALPHA, "alpha_tail": ALPHA_TAIL,
    "machines_week": {"row": m_row, "week": wk_index["2026-11-16"]},
    "hn": len(hn), "hn_full": N13, "hn_week_min": min(hn_full), "hn_week_max": max(hn_full),
    "min_points": min(pts), "max_points": max(pts), "point_bins": POINT_BINS, "bin_counts": bins,
    "nl": fam_count["newsletter"], "bs": fam_count["Bluesky"], "nl_from_16": nl_from_16, "bs_first": bs_dates[0],
    "bs_in_other": sum(1 for i in news if i["source_kind"] == "Bluesky" and not i["currents"]),
    "band_pct": round(100 * (1 - 2 * ALPHA_TAIL)),
    "grouping": {"themes_model": themes_news_meta["meta"]["model"], "themes_made": themes_news_meta["made"][:10],
                 "currents_model": load_currents()["meta"]["model"], "currents_made": load_currents()["made"][:10]},
    "talks_n": len(talks), "papers_n": len(papers), "talk_dates": [min(i["month"] for i in talks), max(i["month"] for i in talks)],
    "paper_dates": [min(i["date"] for i in papers), max(i["date"] for i in papers)],
    "news_first": min(i["date"] for i in news), "news_last": last_day,
    "sw": {"total": len(SW), "matched": n_matched, "in_currents": sum(verdicts.values()), "same": verdicts["same"],
           "other": verdicts["other"], "different": verdicts["different"], "missing": len(missing),
           "dates": [sw_dates[0], sw_dates[-1]], "fam": dict(sw_fam), "fam_as_filed": dict(sw_fam_source),
           "blocks": sum(1 for b in BLOCKS if b["kind"] == "current"), "candidates": sum(1 for b in BLOCKS if b["kind"] == "candidate"),
           "block_min": min(len(b["items"]) for b in BLOCKS if b["kind"] == "current"),
           "block_max": max(len(b["items"]) for b in BLOCKS if b["kind"] == "current"),
           "no_block": no_block[0], "no_block_news": show_your_work_news,
           "made": sorted_week.get("made"), "model": sorted_week.get("meta", {}).get("model")},
}

out = {"weeks": week_rows, "rows": ROWS, "news": NEWS, "sw": SW, "blocks": BLOCKS, "stats": STATS,
       "made": "proposals/09-news-weeks/build.py"}
path = HERE / "data.json"
path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
size = path.stat().st_size
assert size < 2.5e6
print(f"data.json {size / 1e3:.0f} kB: {len(NEWS)} news items, {len(ROWS)} rows, {n_cells} cells; "
      f"outside the band {len(high)} high + {len(low)} low (chance {chance_out:.2f}); survive correction: "
      f"{ROWS[sr]['name']} week of {weeks[sw_]} ({sc['k']} vs {sc['e']:.2f}, two-sided p {sc['p2']}); "
      f"sorted week {n_matched}/{len(SW)} matched, {verdicts['same']}/{sum(verdicts.values())} agree")
