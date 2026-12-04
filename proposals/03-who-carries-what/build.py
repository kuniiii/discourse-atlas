#!/usr/bin/env python3
"""Who Carries What (proposal 03): which event, venue or news source carries which conversation.

Reads   data/derived/items.json           every item with its lens, source, half-year, theme and current
        data/derived/currents_index.json  denominators per lens and half-year, theme and current counts (cross-check)
        data/currents.json, data/themes-*.json  names of currents and themes (grouped by a model)
        data/*.jsonl                      raw source strings, to check the source counts
Writes  proposals/03-who-carries-what/data.json

Every number the page shows is computed here or in the page's script from what is written here.

Method
- Five facets per item: kind (talks, papers, news), source, half-year, current, theme. Online streams of an
  AI Engineer event (1 to 7 talks) are folded into their event; CODE 2025 online is an event of its own.
  Bluesky posts are grouped by the account circle in their source label.
- The page counts in the browser: one list ignores its own picks when it counts (so a second value from the
  same list can be added), values in one list combine with OR, lists combine with AND.
- Lift (computed in the page) = share of a value inside the selection, within one lens / share of that value in
  the whole lens. Never against the whole corpus. Lit at 1.5 or more with at least 10 items of that lens.
  Half-year and source never light each other (a source sits on its own dates), and thin half-years (talks in H2,
  papers in 2026-H2, mostly arXiv) never glow.
- Item rank: within its own group only (talk views within the event, paper cites within the venue-year, Hacker
  News points), as a mid-rank for ties, written as the share of the group ranked at or above it.

Run: .venv/bin/python proposals/03-who-carries-what/build.py
"""
import collections
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from common import DATA, DERIVED, LENSES, PERIODS, load_currents, load_themes, source_info  # noqa: E402

LIT_LIFT = 1.5   # a value glows at this lift or more ...
LIT_MIN_N = 10   # ... with at least this many items of that lens in the selection
GLOW_STEPS = [LIT_LIFT, 2, 3]  # the glow gets brighter at each step
SMALL_PICK = 30  # a lit value whose pick has fewer items of that lens than this is marked "small pick"
SHORT_MAX = 34   # a theme name longer than this is cut at a natural break (see short_name)
JOURNALS = {"PACM HCI"}  # a journal published in issues through the year; the other venues are conference proceedings
LENS_INFO = [
    {"key": "talks", "name": "Talks", "noun": "talks", "one": "talk", "long": "AI Engineer talks", "who": "builders"},
    {"key": "research", "name": "Papers", "noun": "papers", "one": "paper", "long": "HCI papers", "who": "researchers"},
    {"key": "news", "name": "News", "noun": "news items", "one": "news item", "long": "News, last 90 days", "who": "the news"},
]
LI = {l: i for i, l in enumerate(LENSES)}
assert [x["key"] for x in LENS_INFO] == LENSES

# ---------------------------------------------------------------- load
items = json.load(open(DERIVED / "items.json"))
cidx = json.load(open(DERIVED / "currents_index.json"))
themes_src = load_themes()
currents_src = load_currents()["currents"]
den_by_lens = cidx["denominators"]["by_lens"]
den_by_period = cidx["denominators"]["by_period"]

assert len(items) == 4907, len(items)
lens_n = collections.Counter(it["lens"] for it in items)
assert dict(lens_n) == den_by_lens, (lens_n, den_by_lens)
assert lens_n == {"talks": 1359, "research": 2591, "news": 957}
for l in LENSES:
    got = collections.Counter(it["period"] for it in items if it["lens"] == l)
    assert dict(got) == den_by_period[l], (l, got, den_by_period[l])

# raw source strings straight from the jsonl files: the labels must count the same
raw = collections.Counter()
for l in LENSES:
    for line in open(DATA / f"{l}.jsonl"):
        r = json.loads(line)
        r["_lens"] = l
        raw[source_info(r)[0]] += 1
assert raw == collections.Counter(it["source_label"] for it in items)
assert all(it["url"].startswith(("http://", "https://")) for it in items)

# ---------------------------------------------------------------- source facet
TALK_ORDER = ["Summit NY 2025", "World's Fair 2025", "CODE 2025 online", "NYC 2026", "Europe 2026",
              "World's Fair 2026", "CODE 2026"]


# Two Bluesky lists carry private curation names from the source project ("What the crowds read", "Wider circle").
# Readers cannot know them, so the page names them by what data/README.md says they are: public figures.
CIRCLE_LABEL = {"What the crowds read": "public figures", "Wider circle": "more public figures"}


def source_key(it):
    lab = it["source_label"]
    if it["lens"] == "talks":
        if lab.endswith(" online") and lab != "CODE 2025 online":
            return lab[: -len(" online")]  # a stream of 1 to 7 talks, folded into its event
        return lab
    if it["lens"] == "news" and it["source_kind"] == "Bluesky":
        return "Bluesky: " + CIRCLE_LABEL.get(it["source_group"], it["source_group"])
    if lab == "HN":
        return "Hacker News"
    return lab


folded = collections.Counter()
for it in items:
    k = source_key(it)
    if it["lens"] == "talks" and k != it["source_label"]:
        folded[k] += 1
assert set(folded) <= set(TALK_ORDER) and max(folded.values()) <= 7, folded

src_items = collections.defaultdict(list)
for it in items:
    src_items[source_key(it)].append(it)
assert set(TALK_ORDER) == {k for k, v in src_items.items() if v[0]["lens"] == "talks"}

venues = sorted([k for k, v in src_items.items() if v[0]["lens"] == "research" and k != "arXiv"],
                key=lambda k: (-len(src_items[k]), k))
newsletters = sorted([k for k, v in src_items.items() if v[0]["lens"] == "news" and v[0]["source_kind"] == "newsletter"],
                     key=lambda k: (-len(src_items[k]), k))
circles = sorted([k for k, v in src_items.items() if k.startswith("Bluesky: ")], key=lambda k: (-len(src_items[k]), k))
SRC_ORDER = ([(k, "events") for k in TALK_ORDER] + [(k, "venues") for k in venues] + [("arXiv", "preprints")]
             + [("Hacker News", "hn")] + [(k, "newsletters") for k in newsletters] + [(k, "bluesky") for k in circles])
assert len(SRC_ORDER) == len(src_items), (len(SRC_ORDER), len(src_items))


def dates_of(its):
    ds = sorted(it["date"] for it in its)
    return [ds[0], ds[-1]]


sources = []
for k, grp in SRC_ORDER:
    its = src_items[k]
    lens = its[0]["lens"]
    assert all(it["lens"] == lens for it in its)
    s = {"label": k[len("Bluesky: "):] if grp == "bluesky" else k, "lens": LI[lens], "group": grp, "n": len(its),
         "dates": dates_of(its)}
    if grp == "events":
        s["folded"] = folded.get(k, 0)
        s["views_missing"] = sum(1 for it in its if it["views"] is None)
    if grp == "venues":
        s["years"] = dict(sorted(collections.Counter(it["date"][:4] for it in its).items()))
        s["n_dates"] = len({it["date"] for it in its})
        # distinct dates per venue-year: most conferences sit on one or two, a journal on many
        s["dates_by_year"] = {y: len({it["date"] for it in its if it["date"][:4] == y}) for y in s["years"]}
        s["journal"] = k in JOURNALS
    if grp == "bluesky":
        s["accounts"] = len({it["source_label"] for it in its})
        s["in_other"] = sum(1 for it in its if it["theme"] == "news:0")
    sources.append(s)
SRC_IDX = {k: i for i, (k, _) in enumerate(SRC_ORDER)}

# the counts the notes and the brief rely on
assert {s["label"]: s["n"] for s in sources if s["group"] in ("venues", "preprints")} == \
    {"CHI": 791, "PACM HCI": 199, "UIST": 196, "DIS": 169, "IUI": 169, "C&C": 72, "arXiv": 995}
assert sum(s["n"] for s in sources if s["group"] == "bluesky") == 137
assert all(s["in_other"] == s["n"] for s in sources if s["group"] == "bluesky"), "a Bluesky post reached a current"
assert sum(s["n"] for s in sources if s["group"] == "newsletters") == 89
assert sources[SRC_IDX["Hacker News"]]["n"] == 731

# ---------------------------------------------------------------- current facet (grouped by a model)
NONE_CUR = -1
cur_counts = collections.defaultdict(lambda: [0, 0, 0])
for it in items:
    c = it["currents"][0] if it["currents"] else NONE_CUR
    assert len(it["currents"]) <= 1
    cur_counts[c][LI[it["lens"]]] += 1
for c in cidx["currents"]:
    assert cur_counts[c["index"]] == [c["counts"].get(l, 0) for l in LENSES], c["name"]
    assert c["name"] == currents_src[c["index"]]["name"]
assert cur_counts[NONE_CUR] == [cidx["outside_currents"]["counts"][l] for l in LENSES]
cur_order = sorted(range(len(cidx["currents"])), key=lambda i: (-sum(cur_counts[i]), i)) + [NONE_CUR]
CUR_IDX = {c: i for i, c in enumerate(cur_order)}


def byp_counts(pred):
    """counts per lens per half-year for the items that pass pred: [[4 counts] x 3 lenses]"""
    out = [[0] * len(PERIODS) for _ in LENSES]
    for it in items:
        if pred(it):
            out[LI[it["lens"]]][PERIODS.index(it["period"])] += 1
    return out


currents = []
for c in cur_order:
    if c == NONE_CUR:
        currents.append({"i": -1, "name": "In no current", "other": True, "n": cur_counts[c],
                         "byp": byp_counts(lambda it: not it["currents"]),
                         "themes": cidx["outside_currents"]["themes"]})
        continue
    src = cidx["currents"][c]
    byp = byp_counts(lambda it, c=c: bool(it["currents"]) and it["currents"][0] == c)
    for li, l in enumerate(LENSES):  # cross-check the half-year counts against currents_index.json
        want = src["by_period"].get(l, {})
        assert all(byp[li][pi] == want.get(p, 0) for pi, p in enumerate(PERIODS)), (src["name"], l)
    currents.append({"i": c, "name": src["name"], "line": src["line"], "n": cur_counts[c], "byp": byp,
                     "themes": src["themes"], "key_ids": src["key_ids"]})

# ---------------------------------------------------------------- theme facet (grouped by a model)


def short_name(name):
    """A short name for the list rows: the part before a colon, or up to a question mark; if that is still longer
    than SHORT_MAX, cut before " in ", " and its " or " and the " when at least 10 characters stay. Names with no
    such break keep their words (at most 49 characters here) and take a second line on the page."""
    s = name.split(":")[0].strip() if ":" in name else name
    m = re.match(r"^(.{8,}?\?)\s", s)  # "Bubble or buildout? IPOs, debt ..." -> "Bubble or buildout?"
    if m:
        s = m.group(1)
    if len(s) > SHORT_MAX:
        for sep in (" in ", " and its ", " and the "):
            i = s.find(sep)
            if i >= 10:
                s = s[:i]
                break
    return s


theme_counts = collections.Counter(it["theme"] for it in items)
themes = []
for li, l in enumerate(LENSES):
    keys = [k for k, t in themes_src.items() if t["lens"] == l]
    keys.sort(key=lambda k: (themes_src[k]["name"] == "Other", -theme_counts[k], k))
    for k in keys:
        t = themes_src[k]
        assert theme_counts[k] == t["count"] == cidx["themes"][k]["count"], k
        cs = cidx["themes"][k]["currents"]
        assert len(cs) <= 1
        byp = byp_counts(lambda it, k=k: it["theme"] == k)[li]
        assert all(byp[pi] == cidx["themes"][k]["by_period"].get(p, 0) for pi, p in enumerate(PERIODS)), k
        themes.append({"key": k, "name": t["name"], "short": short_name(t["name"]), "lens": li, "n": t["count"],
                       "cur": CUR_IDX[cs[0]] if cs else CUR_IDX[NONE_CUR], "other": t["name"] == "Other", "byp": byp})
    if l == "research":  # the one research item the model left without a theme
        n0 = theme_counts[None]
        assert n0 == 1
        themes.append({"key": None, "name": "Not grouped by the model", "short": "Not grouped by the model", "lens": li,
                       "n": n0, "cur": CUR_IDX[NONE_CUR], "other": True,
                       "byp": byp_counts(lambda it: it["theme"] is None)[li]})
THEME_IDX = {t["key"]: i for i, t in enumerate(themes)}
assert len(themes) == 60 and sum(t["n"] for t in themes) == 4907
assert max(len(t["short"]) for t in themes) <= 49, max(themes, key=lambda t: len(t["short"]))["short"]
LONG_SHORT = sum(1 for t in themes if len(t["short"]) > SHORT_MAX)  # names with no natural break: two lines on the page

# ---------------------------------------------------------------- rank within group


def rank_group(it):
    """(group label, unit) for items that have a signal to rank by, else None"""
    if it["lens"] == "talks":
        return (source_key(it), "views") if it["views"] is not None else None
    if it["lens"] == "research":
        if it["source_label"] == "arXiv":
            return None
        assert it["cites"] is not None
        return (f"{it['source_label']} {it['date'][:4]}", "cites")
    if it["source_label"] == "HN":
        assert it["hn_points"] is not None
        return ("Hacker News", "points")
    return None


def signal(it):
    return it["views"] if it["lens"] == "talks" else it["cites"] if it["lens"] == "research" else it["hn_points"]


groups_members = collections.defaultdict(list)
for it in items:
    g = rank_group(it)
    if g:
        groups_members[g].append(it)
group_list = sorted(groups_members, key=lambda g: (g[1], g[0]))
GROUP_IDX = {g: i for i, g in enumerate(group_list)}
top_share = {}
for g, its in groups_members.items():
    vals = [signal(it) for it in its]
    n = len(vals)
    for it in its:
        s = signal(it)
        above = sum(1 for v in vals if v > s)
        ties = sum(1 for v in vals if v == s)
        top_share[it["id"]] = round((above + (ties + 1) / 2) / n, 4)  # mid-rank for ties, as a share of the group
groups = [{"label": g[0], "unit": g[1], "n": len(groups_members[g])} for g in group_list]

# ---------------------------------------------------------------- items
HALF_IDX = {p: i for i, p in enumerate(PERIODS)}
out_items = []
for it in items:
    c = it["currents"][0] if it["currents"] else NONE_CUR
    g = rank_group(it)
    key = sorted(CUR_IDX[k] for k in it["key_in"])
    # the item's own source label where it says more than its list value: online talks, Bluesky accounts
    own = it["source_label"] if (it["source_kind"] == "Bluesky" or source_key(it) != it["source_label"]) and it["source_label"] != "HN" else 0
    out_items.append([
        it["id"], LI[it["lens"]], it["clean_title"] or it["title"] or "(untitled)", it["url"], it["date"],
        SRC_IDX[source_key(it)], HALF_IDX[it["period"]], CUR_IDX[c], THEME_IDX[it["theme"]],
        signal(it), GROUP_IDX[g] if g else -1, top_share.get(it["id"]), key or 0, own,
    ])

# ---------------------------------------------------------------- checks the brief names (quick checks)


def count(pred):
    return sum(1 for it in items if pred(it))


cc_voice = count(lambda it: source_key(it) == "C&C" and it["currents"] == [8])
assert (cc_voice, len(src_items["C&C"])) == (48, 72)
nyc_show = count(lambda it: source_key(it) == "NYC 2026" and it["currents"] == [2])
assert (nyc_show, len(src_items["NYC 2026"])) == (30, 161)  # 160 at the event plus 1 online talk folded in
uist_box = count(lambda it: source_key(it) == "UIST" and it["currents"] == [6])
assert (uist_box, len(src_items["UIST"])) == (46, 196)
lift_cc = (48 / 72) / (cur_counts[8][1] / lens_n["research"])
assert 5.44 < lift_cc < 5.45, lift_cc  # the brief rounds it to 5.5; one decimal of 5.449 is 5.4

# ---------------------------------------------------------------- presets (one click starts a reading)
cur_by_name = {c["name"]: i for i, c in enumerate(currents)}
PRESETS = [
    {"id": "cc", "label": "C&C", "sel": {"source": [SRC_IDX["C&C"]]}},
    {"id": "nyc-2026", "label": "NYC 2026", "sel": {"source": [SRC_IDX["NYC 2026"]]}},
    {"id": "uist", "label": "UIST", "sel": {"source": [SRC_IDX["UIST"]]}},
    {"id": "pacm-hci", "label": "PACM HCI", "sel": {"source": [SRC_IDX["PACM HCI"]]}},
    {"id": "import-ai", "label": "Import AI", "sel": {"source": [SRC_IDX["Import AI"]]}},
    {"id": "prompt-box", "label": "Beyond the prompt box", "sel": {"current": [cur_by_name["Beyond the prompt box"]]}},
]

# ---------------------------------------------------------------- meta for the notes on the page
research = [it for it in items if it["lens"] == "research"]
arx = [it for it in research if it["source_label"] == "arXiv"]
news = [it for it in items if it["lens"] == "news"]
talks = [it for it in items if it["lens"] == "talks"]
h2_research = [it for it in research if it["period"] == "2026-H2"]
assert all(it["views"] is None for it in src_items["World's Fair 2025"])  # the page says these talks have no views
assert all(it["cites"] is None for it in arx) and all(it["hn_points"] is None for it in news if it["source_label"] != "HN")
# proceedings dates per venue-year (the note under Half-year and the foot are written from these)
venue_years = [{"venue": s["label"], "year": y, "dates": nd, "journal": s["journal"]}
               for s in sources if s["group"] == "venues" for y, nd in s["dates_by_year"].items()]
assert len(venue_years) == 12
assert all(v["dates"] <= 2 for v in venue_years if not v["journal"])  # the page says "one or two" from these
assert {(v["venue"], v["year"]): v["dates"] for v in venue_years if v["journal"]} == {("PACM HCI", "2025"): 7, ("PACM HCI", "2026"): 9}
meta = {
    "lit_lift": LIT_LIFT, "lit_min_n": LIT_MIN_N, "glow_steps": GLOW_STEPS, "small_pick": SMALL_PICK,
    "venue_years": venue_years,
    "n": len(items), "lens_n": [lens_n[l] for l in LENSES],
    "periods": PERIODS,
    "den": [[den_by_period[l].get(p, 0) for p in PERIODS] for l in LENSES],
    "arxiv": {"n": len(arx), "dates": dates_of(arx), "days": None,
              "h2_share": [len([it for it in h2_research if it["source_label"] == "arXiv"]), len(h2_research)]},
    "news_dates": dates_of(news), "talk_dates": dates_of(talks), "research_dates": dates_of(research),
    "folded": [{"event": k, "n": v} for k, v in sorted(folded.items())],
    "bluesky": {"n": sum(s["n"] for s in sources if s["group"] == "bluesky"), "circles": len(circles),
                "accounts": sum(s["accounts"] for s in sources if s["group"] == "bluesky")},
    "views_missing": sum(1 for it in talks if it["views"] is None),
    "views_missing_wf25": sum(1 for it in talks if it["views"] is None and source_key(it) == "World's Fair 2025"),
    "no_rank": {"talks": sum(1 for it in talks if rank_group(it) is None),
                "research": sum(1 for it in research if rank_group(it) is None),
                "news": sum(1 for it in news if rank_group(it) is None)},
    "outside": cur_counts[NONE_CUR],
    "n_currents": len(cidx["currents"]), "n_themes": len(themes_src),
    "themes_per_lens": [sum(1 for t in themes_src.values() if t["lens"] == l) for l in LENSES],
    "model": "Claude Opus, 30 Nov 2026",
}
from datetime import date  # noqa: E402
a0, a1 = (date.fromisoformat(d) for d in meta["arxiv"]["dates"])
meta["arxiv"]["days"] = (a1 - a0).days + 1

data = {
    "meta": meta,
    "lenses": [dict(x, n=lens_n[x["key"]]) for x in LENS_INFO],
    "sources": sources, "currents": currents, "themes": themes, "groups": groups,
    "presets": PRESETS,
    "items": out_items,
}
path = HERE / "data.json"
path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
size = path.stat().st_size
assert size < 2.5e6, size
print(f"data.json {size / 1e6:.2f} MB: {len(out_items)} items, {len(sources)} sources, {len(currents)} current rows, "
      f"{len(themes)} theme rows, {len(groups)} rank groups")
print(f"checks: C&C {cc_voice} of 72 in 'Whose voice' (lift {lift_cc:.2f}), NYC 2026 {nyc_show} of 161 in 'Show your work', "
      f"UIST {uist_box} of 196 in 'Beyond the prompt box'; folded streams {dict(folded)}")
print(f"short theme names: {LONG_SHORT} of {len(themes)} stay over {SHORT_MAX} characters (no natural break), longest "
      f"{max(len(t['short']) for t in themes)}")
