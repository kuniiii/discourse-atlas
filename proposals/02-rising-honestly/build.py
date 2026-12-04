#!/usr/bin/env python3
"""Rising, Honestly (proposal 02): every number the page shows, computed from data/.

  .venv/bin/python proposals/02-rising-honestly/build.py

Reads   data/derived/items.json            items with lens, source, source_kind, date, theme, currents
        data/themes-*.json, currents.json  via scripts/common.py (names, theme keys, the model's labels and reasons)
        data/derived/currents_index.json   cross-check of half-year and month denominators and theme counts
        data/derived/profile.json          cross-check of every like-for-like test (k, n, z) for themes and currents
Writes  proposals/02-rising-honestly/data.json

The rules (from research/selection.json, nn 02):
  - Year on year, like for like. Talks: all talks 2025 vs 2026, or World's Fair 2025 vs World's Fair 2026 only.
    Research: venue papers only (CHI, PACM HCI, UIST, DIS, IUI, C&C), so arXiv (only Aug to Nov 2026) falls away,
    and with it the second copy of the 38 papers that exist as both preprint and venue paper (the venue copy stays).
  - Share = items of a theme in the pool and year / all items of the pool and year. Wilson 95% intervals.
  - Two-proportion z test with a pooled standard error; |z| >= 2 is "moved beyond noise", else "within noise".
  - The model's label against the tests: rising is confirmed (rose in a lens, fell in none), contradicted (fell in a
    lens, or mixed) or within noise (nothing moved); steady is consistent (nothing moved) or contradicted; peaked
    cannot be tested with two yearly points.
  - The trap view: raw counts per half-year, arXiv in, and items per month. Never the default.
"""
import collections
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from common import DATA, DERIVED, PERIODS, load_currents, load_themes  # noqa: E402

Z95 = 1.96
THRESH = 2.0
P_CHANCE = math.erfc(THRESH / math.sqrt(2))  # P(|Z| >= 2) under no change, about 0.0455
CI_PCT = round(100 * math.erf(Z95 / math.sqrt(2)))  # the coverage of the Wilson intervals: 95
assert CI_PCT == 95
JOURNALS = {"PACM HCI"}  # a journal with issues through the year, not one proceedings date (named in the foot)
YEARS = ["2025", "2026"]
WF = ("AI Engineer World's Fair 2025", "AI Engineer World's Fair 2026")


def wilson(k, n):
    p = k / n
    d = 1 + Z95 * Z95 / n
    c = (p + Z95 * Z95 / (2 * n)) / d
    h = Z95 * math.sqrt(p * (1 - p) / n + Z95 * Z95 / (4 * n * n)) / d
    return [round(max(0.0, c - h), 5), round(min(1.0, c + h), 5)]


def z_two(k1, n1, k2, n2):
    p1, p2 = k1 / n1, k2 / n2
    pp = (k1 + k2) / (n1 + n2)
    se = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2)) if 0 < pp < 1 else 0
    return (p2 - p1) / se if se else 0.0


def verdict(z):
    return "up" if z >= THRESH else ("down" if z <= -THRESH else "flat")


def short_name(name):
    """The model's theme name up to its colon (or through its question mark): the chart label. Full name on hover."""
    if ":" in name:
        return name.split(":")[0].strip()
    if "?" in name:
        return name.split("?")[0].strip() + "?"
    return name


def num(s):
    return int(re.sub(r"\D", "", s))


# ------------------------------------------------------------------ load
items = json.load(open(DERIVED / "items.json"))
by_id = {r["id"]: r for r in items}
themes = load_themes()
currents = load_currents()["currents"]
cidx = json.load(open(DERIVED / "currents_index.json"))
prof = json.load(open(DERIVED / "profile.json"))

assert len(items) == 4907
lens_n = collections.Counter(r["lens"] for r in items)
assert lens_n == {"talks": 1359, "research": 2591, "news": 957}, lens_n
assert len(currents) == 14

THEME_KEYS = {lens: sorted((k for k, t in themes.items() if t["lens"] == lens), key=lambda k: int(k.split(":")[1]))
              for lens in ("talks", "research")}
assert len(THEME_KEYS["talks"]) == 19 and len(THEME_KEYS["research"]) == 20
OTHER = {k for k, t in themes.items() if t["name"].strip().lower() == "other"}
assert OTHER == {"talks:9", "research:8", "news:0"}, OTHER
current_of = {}
for ci, c in enumerate(currents):
    for k in c["themes"]:
        assert k not in current_of, k
        current_of[k] = ci

# ------------------------------------------------------------------ pools (like for like)
POOLS = {
    "talks": dict(lens="talks", test=lambda r: r["lens"] == "talks",
                  label="All talks", unit="talks", one="talk"),
    "wf": dict(lens="talks", test=lambda r: r["lens"] == "talks" and r["source"] in WF,
               label="World's Fair only", unit="World's Fair talks", one="World's Fair talk"),
    "venue": dict(lens="research", test=lambda r: r["lens"] == "research" and r["source_kind"] == "venue paper",
                  label="Venue papers", unit="venue papers", one="venue paper"),
}
EXPECT_N = {"talks": [392, 967], "wf": [304, 544], "venue": [594, 1002]}

# items the lists can show: every talk and every venue paper, sorted by signal (views or cites), unknowns last
list_items = [r for r in items if POOLS["talks"]["test"](r) or POOLS["venue"]["test"](r)]


def signal(r):
    return r["views"] if r["lens"] == "talks" else r["cites"]


def order_key(r):
    s = signal(r)
    return (s is None, -(s or 0), -int(r["date"].replace("-", "").ljust(8, "0")), num(r["id"]))


list_items.sort(key=order_key)
pos = {r["id"]: i for i, r in enumerate(list_items)}

comparisons = {}
for cid, P in POOLS.items():
    rows = [r for r in items if P["test"](r)]
    n = [sum(1 for r in rows if r["date"][:4] == y) for y in YEARS]
    assert n == EXPECT_N[cid], (cid, n)
    assert sum(n) == len(rows)
    assert all(r["theme"] in THEME_KEYS[P["lens"]] for r in rows), cid  # R1728 (no theme) is arXiv, so never here
    by_theme = collections.defaultdict(lambda: ([], []))
    for r in rows:
        by_theme[r["theme"]][YEARS.index(r["date"][:4])].append(r["id"])
    trows = []
    for key in THEME_KEYS[P["lens"]]:
        ids = by_theme[key]
        k = [len(ids[0]), len(ids[1])]
        z = z_two(k[0], n[0], k[1], n[1])
        trows.append({
            "key": key, "k": k,
            "ci": [wilson(k[0], n[0]), wilson(k[1], n[1])],
            "z": round(z, 2), "v": verdict(z),
            "ids": [sorted((pos[i] for i in ids[0])), sorted((pos[i] for i in ids[1]))],
        })
    assert sum(t["k"][0] for t in trows) == n[0] and sum(t["k"][1] for t in trows) == n[1], cid
    # currents: items of the current's themes in this lens; None when the model put no theme of this lens in it
    crows = []
    for ci, c in enumerate(currents):
        keys = [k for k in c["themes"] if k.startswith(P["lens"] + ":")]
        if not keys:
            crows.append(None)
            continue
        ids = [[], []]
        for key in keys:
            for y in (0, 1):
                ids[y].extend(by_theme[key][y])
        k = [len(ids[0]), len(ids[1])]
        z = z_two(k[0], n[0], k[1], n[1])
        crows.append({"k": k, "ci": [wilson(k[0], n[0]), wilson(k[1], n[1])], "z": round(z, 2), "v": verdict(z),
                      "ids": [sorted(pos[i] for i in ids[0]), sorted(pos[i] for i in ids[1])]})
    comparisons[cid] = {"id": cid, "lens": P["lens"], "label": P["label"], "unit": P["unit"], "one": P["one"],
                        "n": n, "themes": trows, "currents": crows,
                        "up": sum(t["v"] == "up" for t in trows), "down": sum(t["v"] == "down" for t in trows)}

# ---- cross-check against profile.json (scripts/profile.py computes the same tests on its own)
pf_key = lambda k: k if k not in OTHER else k.split(":")[0] + ":other"  # noqa: E731
for cid, plens in (("talks", "talks"), ("venue", "research")):
    pthemes = {t["key"]: t for t in prof["themes"][plens]["themes"]}
    for t in comparisons[cid]["themes"]:
        lf = pthemes[pf_key(t["key"])]["like_for_like_2025_vs_2026"]
        assert [lf["a"]["k"], lf["b"]["k"]] == t["k"], (t["key"], lf)
        assert [lf["a"]["n"], lf["b"]["n"]] == comparisons[cid]["n"]
        assert abs(lf["z"] - t["z"]) < 0.006, (t["key"], lf["z"], t["z"])
        assert (lf["verdict"].split()[0]) == t["v"], (t["key"], lf["verdict"], t["v"])
    assert prof["themes"]["like_for_like_denominators"][plens] == dict(zip(YEARS, comparisons[cid]["n"]))
for ci, pc in enumerate(prof["currents"]["currents"]):
    assert pc["name"] == currents[ci]["name"]
    lf = pc["like_for_like_2025_vs_2026"]
    for cid, pk in (("talks", "talks"), ("venue", "research_venue")):
        mine, theirs = comparisons[cid]["currents"][ci], lf.get(pk)
        assert (mine is None) == (theirs is None), (ci, cid)
        if mine:
            assert mine["k"] == [theirs["a"]["k"], theirs["b"]["k"]] and abs(mine["z"] - theirs["z"]) < 0.006, (ci, cid)
# ---- the numbers the selection named for the first 30 seconds, recomputed here (not copied)
first30 = {k: [round(100 * t["k"][y] / comparisons["talks"]["n"][y], 1) for y in (0, 1)]
           for t in comparisons["talks"]["themes"] for k in [t["key"]] if t["v"] != "flat"}
assert first30["talks:7"] == [3.3, 7.0] and first30["talks:12"] == [2.0, 5.2] and first30["talks:17"] == [1.5, 3.7]
assert sorted(k for k, t in ((t["key"], t) for t in comparisons["talks"]["themes"]) if t["v"] == "down") == \
    ["talks:1", "talks:16", "talks:3", "talks:6"]
assert comparisons["venue"]["up"] == 0 and comparisons["venue"]["down"] == 0

# ------------------------------------------------------------------ the model's labels against the tests
def outcome(label, verdicts):
    """The model's label against the measured verdicts of its current (one per lens it has a theme in).
    A flat result is absence of evidence, so it never counts against a rising label: it stays "within noise"."""
    vs = [v for v in verdicts if v]
    ups, downs = vs.count("up"), vs.count("down")
    measured = "mixed" if ups and downs else "up" if ups else "down" if downs else "flat"
    if label == "rising":
        res = {"up": "confirmed", "flat": "noise"}.get(measured, "contradicted")  # down or mixed
    elif label == "steady":
        res = "consistent" if measured == "flat" else "contradicted"
    else:  # peaked: a rise and a fall cannot be seen in two yearly points
        res = "untestable"
    return measured, res


checks = {}
for tcid in ("talks", "wf"):
    rows = []
    for ci, c in enumerate(currents):
        vt = comparisons[tcid]["currents"][ci]
        vv = comparisons["venue"]["currents"][ci]
        measured, res = outcome(c["trajectory"], [vt and vt["v"], vv and vv["v"]])
        rows.append({"measured": measured, "res": res})
    tally = collections.Counter((c["trajectory"], r["res"]) for c, r in zip(currents, rows))
    checks[tcid] = {"rows": rows, "tally": {f"{a}|{b}": n for (a, b), n in sorted(tally.items())}}
labels = collections.Counter(c["trajectory"] for c in currents)
assert labels == {"rising": 11, "steady": 2, "peaked": 1}, labels
tc = prof["currents"]["trajectory_check"]
assert tc["rising"] == 11 and checks["talks"]["tally"].get("rising|confirmed", 0) == tc["rising_confirmed_like_for_like"] == 1
# every result with all talks against profile.json's own tally of label -> measured (written by scripts/profile.py)
vc = collections.Counter({k: v for k, v in tc["verdict_counts"].items()})
pv = lambda lab, what: vc.get(f"{lab} -> {what}", 0)  # noqa: E731
want_tally = {"rising|confirmed": pv("rising", "up in a lens"),
              "rising|contradicted": pv("rising", "down in a lens") + pv("rising", "mixed"),
              "rising|noise": pv("rising", "flat in all compared lenses"),
              "steady|consistent": pv("steady", "flat in all compared lenses"),
              "steady|contradicted": pv("steady", "up in a lens") + pv("steady", "down in a lens") + pv("steady", "mixed"),
              "peaked|untestable": sum(n for k, n in vc.items() if k.startswith("peaked ->"))}
got = checks["talks"]["tally"]
assert all(got.get(k, 0) == n for k, n in want_tally.items()) and sum(got.values()) == 14, (got, want_tally)
# the scores the review recomputed: all talks 1 / 1 / 9 and steady 2 contradicted; World's Fair 2 / 2 / 7 and steady 2 consistent
assert [got.get(k, 0) for k in ("rising|confirmed", "rising|contradicted", "rising|noise", "steady|contradicted")] == [1, 1, 9, 2], got
gw = checks["wf"]["tally"]
assert [gw.get(k, 0) for k in ("rising|confirmed", "rising|contradicted", "rising|noise", "steady|consistent")] == [2, 2, 7, 2], gw
for c, r, pr in zip(currents, checks["talks"]["rows"], tc["rows"]):
    want = {"up in a lens": "up", "down in a lens": "down", "flat in all compared lenses": "flat", "mixed": "mixed"}[pr["summary"]]
    assert r["measured"] == want, (c["name"], r, pr)

# reasons that quote counts of items (a number that is not a multiplier such as "100x")
COUNT_RE = re.compile(r"\b\d+\b(?!x)")
why_counts = sum(1 for c in currents if COUNT_RE.search(c["trajectory_why"]))

# ------------------------------------------------------------------ the trap: raw counts per half-year, arXiv in
trap = {}
for lens in ("talks", "research"):
    rows = [r for r in items if r["lens"] == lens]
    n = [sum(1 for r in rows if r["period"] == p) for p in PERIODS]
    assert n == [cidx["denominators"]["by_period"][lens][p] for p in PERIODS], lens
    counts = {}
    for key in THEME_KEYS[lens]:
        c = [sum(1 for r in rows if r["theme"] == key and r["period"] == p) for p in PERIODS]
        assert c == [cidx["themes"][key]["by_period"].get(p, 0) for p in PERIODS], key
        counts[key] = c
    peak = collections.Counter(PERIODS[max(range(4), key=lambda i: c[i])] for c in counts.values())
    arxiv = [sum(1 for r in rows if r["period"] == p and r["source_kind"] == "preprint") for p in PERIODS]
    trap[lens] = {"n": n, "counts": [counts[k] for k in THEME_KEYS[lens]], "peak": dict(peak), "arxiv": arxiv,
                  "unthemed": sum(1 for r in rows if r["theme"] is None)}
assert trap["talks"]["n"] == [375, 17, 914, 53] and trap["research"]["n"] == [421, 173, 754, 1243]
assert trap["research"]["arxiv"] == [0, 0, 0, 995] and trap["research"]["unthemed"] == 1

# months, January 2025 to November 2026: the sampling towers
months = []
y, m = 2025, 1
while (y, m) <= (2026, 11):
    months.append(f"{y:04d}-{m:02d}")
    y, m = (y + 1, 1) if m == 12 else (y, m + 1)
tower = {
    "talks": [sum(1 for r in items if r["lens"] == "talks" and r["month"] == mo) for mo in months],
    "venue": [sum(1 for r in items if r["lens"] == "research" and r["source_kind"] == "venue paper" and r["month"] == mo) for mo in months],
    "arxiv": [sum(1 for r in items if r["source_kind"] == "preprint" and r["month"] == mo) for mo in months],
}
for mo, a, b in zip(months, tower["talks"], [cidx["denominators"]["by_month"]["talks"].get(mo, 0) for mo in months]):
    assert a == b, mo
for mo, v, a in zip(months, tower["venue"], tower["arxiv"]):
    assert v + a == cidx["denominators"]["by_month"]["research"].get(mo, 0), mo
talk_dates = sorted(r["month"] for r in items if r["lens"] == "talks")
talk_span = months[months.index(talk_dates[0]):months.index(talk_dates[-1]) + 1]
talk_months_with = sum(1 for mo in talk_span if tower["talks"][months.index(mo)])
assert (talk_months_with, len(talk_span)) == (7, 22)
arxiv_rows = [r for r in items if r["source_kind"] == "preprint"]
venue_titles = {r["title"].strip().lower() for r in items if r["source_kind"] == "venue paper"}
assert len(venue_titles) == 1596  # no paper twice among venue papers
dups = sum(1 for r in arxiv_rows if r["title"].strip().lower() in venue_titles)
assert dups == 38 and len(arxiv_rows) == 995

# arXiv preprints per theme, left out of the paper comparison (all 2026)
arxiv_by_theme = collections.Counter(r["theme"] for r in arxiv_rows)

# distinct publication dates per venue and year: proceedings appear on one or two dates, a journal through the year
vdates = collections.defaultdict(set)
for r in items:
    if r["source_kind"] == "venue paper":
        vdates[(r["source_label"], r["date"][:4])].add(r["date"])
assert {v for v, _ in vdates} == {"CHI", "PACM HCI", "UIST", "DIS", "IUI", "C&C"} and {y for _, y in vdates} == set(YEARS)
assert len(vdates[("PACM HCI", "2025")]) == 7 and len(vdates[("PACM HCI", "2026")]) == 9
assert all(len(d) <= 2 for (v, y), d in vdates.items() if v not in JOURNALS)

# ------------------------------------------------------------------ the page's tables
venues = collections.Counter(r["source_label"] for r in items if r["source_kind"] == "venue paper")
talk_events = {cid: collections.Counter(r["source_label"] for r in items if POOLS[cid]["test"](r)) for cid in ("talks", "wf")}
LENS_CODE = {"talks": "t", "research": "r"}
out_items = [[r["id"], r["clean_title"] or r["title"] or "(untitled talk)", r["url"], r["date"], r["source_label"], signal(r),
              THEME_KEYS[r["lens"]].index(r["theme"])] for r in list_items]
assert all(u.startswith("https://") for _, _, u, *_ in out_items)

theme_meta = []
for lens in ("talks", "research"):
    for key in THEME_KEYS[lens]:
        t = themes[key]
        theme_meta.append({"key": key, "lens": lens, "name": t["name"], "short": short_name(t["name"]),
                           "other": key in OTHER, "count": len(t["ids"]), "current": current_of.get(key),
                           "arxiv": arxiv_by_theme.get(key, 0)})

current_meta = []
for ci, c in enumerate(currents):
    per = collections.Counter(k.split(":")[0] for k in c["themes"])
    current_meta.append({"i": ci, "name": c["name"], "line": c["line"], "label": c["trajectory"], "why": c["trajectory_why"],
                         "themes": {l: [k for k in c["themes"] if k.startswith(l + ":")] for l in ("talks", "research", "news")},
                         "n_themes": {l: per.get(l, 0) for l in ("talks", "research", "news")}})

tests_shown = len(THEME_KEYS["talks"]) + len(THEME_KEYS["research"])
out = {
    "meta": {
        "built": "build.py",
        "thresh": THRESH, "z95": Z95, "p_chance": round(P_CHANCE, 6), "p_chance_pct": round(100 * P_CHANCE, 1),
        "tests_shown": tests_shown, "expected_by_chance": round(tests_shown * P_CHANCE, 2),
        "years": YEARS, "periods": PERIODS, "months": months,
        "venues": [v for v, _ in venues.most_common()],
        "talk_events": {cid: [[e, k] for e, k in sorted(c.items(), key=lambda x: (-x[1], x[0]))] for cid, c in talk_events.items()},
        "arxiv_n": len(arxiv_rows), "arxiv_dates": [min(r["date"] for r in arxiv_rows), max(r["date"] for r in arxiv_rows)],
        "dups_venue_arxiv": dups,
        "ci_pct": CI_PCT,
        "venue_dates": [[v, [len(vdates[(v, y)]) for y in YEARS], v in JOURNALS] for v, _ in venues.most_common()],
        "talk_months": [talk_months_with, len(talk_span)], "talk_span": [talk_span[0], talk_span[-1]],
        "no_views": {cid: sum(1 for r in items if POOLS[cid]["test"](r) and r["views"] is None) for cid in ("talks", "wf")},
        "no_views_wf2025": sum(1 for r in items if r["source"] == WF[0] and r["views"] is None),
        "wf2025": sum(1 for r in items if r["source"] == WF[0]),
        "no_cites": sum(1 for r in items if POOLS["venue"]["test"](r) and r["cites"] is None),
        "why_with_counts": why_counts,
        "labels": dict(labels),
        "news_n": lens_n["news"],
        "news_dates": [min(r["date"] for r in items if r["lens"] == "news"), max(r["date"] for r in items if r["lens"] == "news")],
    },
    "comparisons": comparisons,
    "checks": checks,
    "themes": theme_meta,
    "currents": current_meta,
    "trap": trap,
    "tower": tower,
    "items": out_items,
}
path = HERE / "data.json"
path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
size = path.stat().st_size
assert size < 2.5e6, size
print(f"data.json {size / 1e6:.2f} MB; items {len(out_items)}; "
      f"talks up {comparisons['talks']['up']} down {comparisons['talks']['down']}; "
      f"wf up {comparisons['wf']['up']} down {comparisons['wf']['down']}; "
      f"venue up {comparisons['venue']['up']} down {comparisons['venue']['down']}; "
      f"tests {tests_shown}, by chance {tests_shown * P_CHANCE:.2f}; "
      f"rising confirmed / contradicted / within noise: all talks {checks['talks']['tally'].get('rising|confirmed', 0)} / "
      f"{checks['talks']['tally'].get('rising|contradicted', 0)} / {checks['talks']['tally'].get('rising|noise', 0)}, "
      f"wf {checks['wf']['tally'].get('rising|confirmed', 0)} / {checks['wf']['tally'].get('rising|contradicted', 0)} / "
      f"{checks['wf']['tally'].get('rising|noise', 0)}; "
      f"reasons with counts {why_counts}/14")
