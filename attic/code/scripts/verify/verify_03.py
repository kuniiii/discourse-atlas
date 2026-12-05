#!/usr/bin/env python3
"""Independent check of proposal 03 "Who Carries What" (critic, 30 Nov 2026).

Followed changes (fix round after review.md, builder, 30 Nov 2026). Each one follows a change made on purpose in the
page; none hides a mismatch. The recount is still independent (raw files only).
  - Theme short names: cut at a colon or after a question mark, then, if still over 34 characters, before " in ",
    " and its " or " and the " when 10 or more characters stay (theme_short).
  - Half-year and source never light each other: with a source picked, half-year rows do not glow; with a half-year
    picked, source rows do not glow. Where they would have, the tag says "set by the dates" (row_state, tag_text).
  - Thin half-years do not glow: talks in 2025-H2 and 2026-H2, papers in 2026-H2 (mostly arXiv); the row shows a
    "thin" or "mostly arXiv" pill instead (row_state, snap).
  - The lift is printed once per lit row, in the "x of n" line (no top-line copy); a pick with under 30 items of that
    side adds "small pick" to that line and to its "Stands out" chip.
  - "Stands out" overflow reads "+N more". The legend text and its swatch colour (= side of the strongest lit row,
    ink when none) changed. A group whose values are all empty folds into one line.
  - Tooltips: new lines for "set by the dates" and thin rows; the "all of them" line no longer says a venue-year is
    one date. The copy on dates per venue-year is checked against the raw dates (section D).

Recomputes from the raw files only (data/*.jsonl, data/themes-*.json, data/currents.json). It does not import
scripts/common.py and does not read data/derived/. It reads the page's data.json and the assembled index.html only to
compare against.

Parts
  A. Corpus facts from the raw files: items per side and half-year, sources (online streams folded into their event,
     Bluesky circles), themes and currents per item (theme ids from the theme files, current from the theme list of
     each current), ranks within group (mid-rank for ties), HN points from the titles.
  B. data.json against A: meta numbers, every source, current and theme row, every rank group, and every one of the
     4,907 item rows (id, side, url, date, source, half-year, current, theme, signal, rank, key items).
  C. The page itself: index.html is run in jsdom (no layout) and driven like a reader (preset chips, row clicks, the
     is / is not switch, Clear). For 12 selections every row of the five lists is compared with an independent
     recount: count, flat or not, lit or not, glow step, lift, the "x of n" line, tags, the bar split by side, the
     aria label; the "Stands out" line; the item lists (heads, counts, the first rows: order, id, url, date, signal,
     rank text, key tag); the tooltips of every lit row, every "few" row and a sample of others (every line).
  D. The foot and notes: each sentence that carries a number, rebuilt from A. Claims in the copy checked against data.
  E. Numbers typed by hand in src/page.html (reader-facing text that does not come from data.json).
  F. The page's own self test.

Run: python3 scripts/verify/verify_03.py   (needs node and jsdom; see JSDOM_PATHS)
"""
import bisect
import collections
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
PAGE = ROOT / "proposals" / "03-who-carries-what"
JSDOM_PATHS = [p for p in (os.environ.get("JSDOM_PATH"), "/tmp/claude-1000/jsd/node_modules", str(Path.home() / ".hermes/hermes-agent/node_modules")) if p]   # as verify_09.py

OUT = []
STATS = collections.Counter()
MISMATCH = []


def say(*a):
    OUT.append(" ".join(str(x) for x in a))


def check(ok, what, got=None, want=None):
    STATS["checks"] += 1
    if not ok:
        STATS["mismatches"] += 1
        msg = f"MISMATCH {what}: page {got!r} vs recomputed {want!r}"
        MISMATCH.append(msg)
        say("  " + msg)
    return ok


def eq(got, want, what):
    return check(got == want, what, got, want)


# ------------------------------------------------------------------ JS number formatting, reimplemented

def js_fixed(x, d):
    q = Decimal(1).scaleb(-d)
    return str(Decimal(x).quantize(q, rounding=ROUND_HALF_UP))


def js_round(x):
    return int(Decimal(x).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def fint(n):
    return f"{js_round(n):,}"


def flift(x):
    return (js_fixed(x, 1) if x < 10 else str(js_round(x))) + "×"


def fpct(c, n):
    if not n:
        return ""
    p = 100 * c / n
    return (js_fixed(p, 0) if (p >= 10 or p == 0) else js_fixed(p, 1)) + "%"


MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fmonth(s):
    p = s.split("-")
    return f"{int(p[2])} {MON[int(p[1]) - 1]} {p[0]}" if len(p) == 3 else f"{MON[int(p[1]) - 1]} {p[0]}"


def fk(n):
    if n >= 1e6:
        s = js_fixed(n / 1e6, 0 if n >= 1e7 else 1)
        return re.sub(r"\.0$", "", s) + "M"
    if n >= 1e3:
        s = js_fixed(n / 1e3, 0 if n >= 1e4 else 1)
        return re.sub(r"\.0$", "", s) + "k"
    return str(n)


# ------------------------------------------------------------------ A. the raw corpus

LENSES = ["talks", "research", "news"]
LI = {l: i for i, l in enumerate(LENSES)}
PERIODS = ["2025-H1", "2025-H2", "2026-H1", "2026-H2"]
NOUN = [("talk", "talks"), ("paper", "papers"), ("news item", "news items")]
LONG = ["AI Engineer talks", "HCI papers", "News, last 90 days"]
VENUE = {
    "CHI Conference on Human Factors in Computing Systems": "CHI",
    "Proceedings of the ACM on Human-Computer Interaction": "PACM HCI",
    "ACM Symposium on User Interface Software and Technology (UIST)": "UIST",
    "Designing Interactive Systems Conference": "DIS",
    "ACM International Conference on Intelligent User Interfaces (IUI)": "IUI",
    "Creativity and Cognition": "C&C",
    "arXiv cs.HC": "arXiv",
}
LETTER = {
    "Simon Willison": "Simon Willison", "Latent Space": "Latent Space", "Interconnects (Nathan Lambert)": "Interconnects",
    "Import AI (Jack Clark)": "Import AI", "AINews (smol.ai): daily recap of AI X, Reddit, Discord": "AINews",
    "One Useful Thing (Ethan Mollick)": "One Useful Thing",
}
TALK_ORDER = ["Summit NY 2025", "World's Fair 2025", "CODE 2025 online", "NYC 2026", "Europe 2026", "World's Fair 2026", "CODE 2026"]

raw = []
for l in LENSES:
    for line in open(DATA / f"{l}.jsonl"):
        r = json.loads(line)
        r["L"] = LI[l]
        raw.append(r)
BY_ID = {r["id"]: r for r in raw}
assert len(BY_ID) == len(raw)


def half(d):
    return f"{d[:4]}-H{1 if int(d[5:7]) <= 6 else 2}"


def src_key(r):
    s = r["source"]
    if r["L"] == 0:
        lab = s.replace("AI Engineer ", "", 1)
        if lab.endswith(" online") and lab != "CODE 2025 online":
            lab = lab[: -len(" online")]
        return lab
    if r["L"] == 1:
        return VENUE[s]
    if s == "Hacker News":
        return "Hacker News"
    if s in LETTER:
        return LETTER[s]
    m = re.match(r"^Bluesky:.*\(([^()]*)\)\s*$", s)
    assert m, s
    # follows the page's display relabel of two private list names (lead, 1 Dec 2026; see build.py CIRCLE_LABEL)
    return "Bluesky: " + {"What the crowds read": "public figures", "Wider circle": "more public figures"}.get(m.group(1), m.group(1))


def src_kind(k):
    if k in TALK_ORDER:
        return "events"
    if k == "arXiv":
        return "preprints"
    if k in VENUE.values():
        return "venues"
    if k == "Hacker News":
        return "hn"
    if k.startswith("Bluesky: "):
        return "bluesky"
    return "newsletters"


HN_RE = re.compile(r"\((\d+) points?\)\s*$")
for r in raw:
    r["half"] = half(r["date"])
    r["src"] = src_key(r)
    r["pts"] = None
    if r["L"] == 2 and r["source"] == "Hacker News":
        m = HN_RE.search(r["title"])
        r["pts"] = int(m.group(1)) if m else None

# themes and currents straight from the model's files
THEMES = {}
for l in LENSES:
    tf = json.load(open(DATA / f"themes-{l}.json"))
    for i, t in enumerate(tf["themes"]):
        THEMES[f"{l}:{i}"] = {"name": t["name"], "L": LI[l], "ids": t["ids"], "count_file": t["count"], "other": t["name"] == "Other"}
CUR = json.load(open(DATA / "currents.json"))["currents"]
theme_cur = {}
for ci, c in enumerate(CUR):
    for k in c["themes"]:
        assert k not in theme_cur, k
        theme_cur[k] = ci
item_theme = {}
for k, t in THEMES.items():
    for i in t["ids"]:
        assert i not in item_theme, f"{i} in two themes"
        item_theme[i] = k
for r in raw:
    r["theme"] = item_theme.get(r["id"])
    r["cur"] = theme_cur.get(r["theme"], -1) if r["theme"] else -1
    r["key_in"] = sorted(ci for ci, c in enumerate(CUR) if r["id"] in c["key_ids"])
unthemed = [r["id"] for r in raw if r["theme"] is None]

N = [sum(1 for r in raw if r["L"] == L) for L in range(3)]
DEN = [[sum(1 for r in raw if r["L"] == L and r["half"] == p) for p in PERIODS] for L in range(3)]

# sources in the page's order, rebuilt from the stated rule
src_items = collections.defaultdict(list)
for r in raw:
    src_items[r["src"]].append(r)
venues = sorted([k for k in src_items if src_kind(k) == "venues"], key=lambda k: (-len(src_items[k]), k))
letters = sorted([k for k in src_items if src_kind(k) == "newsletters"], key=lambda k: (-len(src_items[k]), k))
circles = sorted([k for k in src_items if src_kind(k) == "bluesky"], key=lambda k: (-len(src_items[k]), k))
SRC_ORDER = TALK_ORDER + venues + ["arXiv", "Hacker News"] + letters + circles
assert set(SRC_ORDER) == set(src_items)


def src_label(k):
    return "arXiv cs.HC" if k == "arXiv" else k[len("Bluesky: "):] if k.startswith("Bluesky: ") else k


def src_full(k):
    kind = src_kind(k)
    return ("AI Engineer " + k if kind == "events" else "arXiv cs.HC preprints" if kind == "preprints"
            else "Bluesky circle: " + k[len("Bluesky: "):] if kind == "bluesky" else k)


# currents order: by size, then index; "In no current" last
cur_n = {ci: [0, 0, 0] for ci in list(range(len(CUR))) + [-1]}
for r in raw:
    cur_n[r["cur"]][r["L"]] += 1
CUR_ORDER = sorted(range(len(CUR)), key=lambda c: (-sum(cur_n[c]), c)) + [-1]


def cur_name(c):
    return "In no current" if c == -1 else CUR[c]["name"]


# themes order: per side, Other last, then by size, then key; the unthemed research item after the paper themes
theme_n = collections.Counter(r["theme"] for r in raw)
THEME_ORDER = []
for l in LENSES:
    ks = [k for k, t in THEMES.items() if t["L"] == LI[l]]
    ks.sort(key=lambda k: (THEMES[k]["other"], -theme_n[k], k))
    THEME_ORDER += ks
    if l == "research":
        THEME_ORDER.append(None)


def theme_full(k):
    return "Not grouped by the model" if k is None else THEMES[k]["name"]


def theme_short(k):
    if k is None:
        return "Not grouped by the model"
    name = THEMES[k]["name"]
    s_ = name.split(":")[0].strip() if ":" in name else name
    m = re.match(r"^(.{8,}?\?)\s", s_)
    if m:
        s_ = m.group(1)
    if len(s_) > 34:  # followed change: cut at a natural break when still long
        for sep in (" in ", " and its ", " and the "):
            i = s_.find(sep)
            if i >= 10:
                s_ = s_[:i]
                break
    return s_


def theme_L(k):
    return 1 if k is None else THEMES[k]["L"]


def theme_cur_of(k):
    return -1 if k is None else theme_cur.get(k, -1)


def theme_other(k):
    return k is None or THEMES[k]["other"]


# ranks within group
def rank_group(r):
    if r["L"] == 0:
        return (r["src"], "views") if r.get("views") is not None else None
    if r["L"] == 1:
        return None if r["src"] == "arXiv" else (f"{r['src']} {r['date'][:4]}", "cites")
    return ("Hacker News", "points") if r["src"] == "Hacker News" else None


def signal(r):
    return r.get("views") if r["L"] == 0 else r.get("cites") if r["L"] == 1 else r["pts"]


groups = collections.defaultdict(list)
for r in raw:
    g = rank_group(r)
    r["group"] = g
    if g:
        groups[g].append(r)
for g, rs in groups.items():
    vals = sorted(signal(r) for r in rs)
    n = len(vals)
    for r in rs:
        s = signal(r)
        above = n - bisect.bisect_right(vals, s)
        ties = bisect.bisect_right(vals, s) - bisect.bisect_left(vals, s)
        r["top"] = (above + (ties + 1) / 2) / n
for r in raw:
    r.setdefault("top", None)

say("A. Corpus from the raw files")
say(f"  items {len(raw):,}: talks {N[0]:,}, papers {N[1]:,}, news {N[2]:,}")
say(f"  per half-year: talks {DEN[0]}, papers {DEN[1]}, news {DEN[2]}")
say(f"  {len(THEMES)} themes, {len(CUR)} currents; items without a theme: {unthemed}")
say(f"  sources: {len(SRC_ORDER)} ({len(TALK_ORDER)} events, {len(venues)} venues + arXiv, HN, {len(letters)} newsletters, {len(circles)} Bluesky circles)")
say(f"  in no current: talks {cur_n[-1][0]}, papers {cur_n[-1][1]}, news {cur_n[-1][2]}")

# ------------------------------------------------------------------ B. data.json against the raw corpus
D = json.load(open(PAGE / "data.json"))
M = D["meta"]
say("")
say("B. data.json against the raw corpus")
c0 = STATS["checks"]
eq(M["n"], len(raw), "meta.n")
eq(M["lens_n"], N, "meta.lens_n")
eq(M["den"], DEN, "meta.den (half-year denominators)")
arx = [r for r in raw if r["src"] == "arXiv"]
ad = sorted(r["date"] for r in arx)
eq(M["arxiv"]["n"], len(arx), "arXiv n")
eq(M["arxiv"]["dates"], [ad[0], ad[-1]], "arXiv dates")
eq(M["arxiv"]["days"], (date.fromisoformat(ad[-1]) - date.fromisoformat(ad[0])).days + 1, "arXiv days")
h2 = [r for r in raw if r["L"] == 1 and r["half"] == "2026-H2"]
eq(M["arxiv"]["h2_share"], [sum(1 for r in h2 if r["src"] == "arXiv"), len(h2)], "2026-H2 papers that are arXiv")
nd = sorted(r["date"] for r in raw if r["L"] == 2)
eq(M["news_dates"], [nd[0], nd[-1]], "news dates")
fold = collections.Counter(src_key(r) for r in raw if r["L"] == 0 and r["source"].endswith(" online") and r["source"] != "AI Engineer CODE 2025 online")
eq(sorted((x["event"], x["n"]) for x in M["folded"]), sorted(fold.items()), "folded online streams")
bl = [r for r in raw if r["src"].startswith("Bluesky: ")]
eq(M["bluesky"]["n"], len(bl), "Bluesky posts")
eq(M["bluesky"]["circles"], len(circles), "Bluesky circles")
eq(M["bluesky"]["accounts"], len({r["source"] for r in bl}), "Bluesky accounts")
eq(M["views_missing"], sum(1 for r in raw if r["L"] == 0 and r.get("views") is None), "talks without views")
eq(M["outside"], cur_n[-1], "items in no current")
eq(M["n_currents"], len(CUR), "currents")
eq(M["n_themes"], len(THEMES), "themes")
eq(M["themes_per_lens"], [sum(1 for t in THEMES.values() if t["L"] == L) for L in range(3)], "themes per side")

# sources
eq([s["label"] for s in D["sources"]], [k[len("Bluesky: "):] if k.startswith("Bluesky: ") else k for k in SRC_ORDER], "source order")
for s, k in zip(D["sources"], SRC_ORDER):
    rs = src_items[k]
    ds = sorted(r["date"] for r in rs)
    eq([s["n"], s["lens"], s["dates"]], [len(rs), rs[0]["L"], [ds[0], ds[-1]]], f"source {k}: n, side, dates")
    if src_kind(k) == "events":
        eq(s["folded"], fold.get(k, 0), f"source {k}: folded")
        eq(s["views_missing"], sum(1 for r in rs if r.get("views") is None), f"source {k}: views missing")
    if src_kind(k) == "venues":
        eq(s["years"], dict(sorted(collections.Counter(r["date"][:4] for r in rs).items())), f"source {k}: per year")
        eq(s["n_dates"], len({r["date"] for r in rs}), f"source {k}: proceedings dates")
    if src_kind(k) == "bluesky":
        eq(s["accounts"], len({r["source"] for r in rs}), f"source {k}: accounts")
        eq(s["in_other"], sum(1 for r in rs if r["theme"] and THEMES[r["theme"]]["other"]), f"source {k}: in news Other")


def byp_of(pred):
    out = [[0] * 4 for _ in range(3)]
    for r in raw:
        if pred(r):
            out[r["L"]][PERIODS.index(r["half"])] += 1
    return out


eq([c["name"] for c in D["currents"]], [cur_name(c) for c in CUR_ORDER], "current order")
for c, ci in zip(D["currents"], CUR_ORDER):
    eq(c["n"], cur_n[ci], f"current {cur_name(ci)}: counts per side")
    eq(c["byp"], byp_of(lambda r, ci=ci: r["cur"] == ci), f"current {cur_name(ci)}: per half-year")
    if ci >= 0:
        eq(c["key_ids"], CUR[ci]["key_ids"], f"current {cur_name(ci)}: key items")
        eq([cur_n[ci][L] for L in range(3)], [CUR[ci]["counts"].get(l, 0) for l in LENSES], f"current {cur_name(ci)}: counts vs currents.json")
eq([t["key"] for t in D["themes"]], THEME_ORDER, "theme order")
for t, k in zip(D["themes"], THEME_ORDER):
    eq([t["n"], t["lens"], t["name"], t["short"], t["other"]], [theme_n[k], theme_L(k), theme_full(k), theme_short(k), theme_other(k)], f"theme {k}")
    eq(D["currents"][t["cur"]]["name"], cur_name(theme_cur_of(k)), f"theme {k}: its current")
    eq(t["byp"], byp_of(lambda r, k=k: r["theme"] == k)[theme_L(k)], f"theme {k}: per half-year")
    if k is not None:
        eq(theme_n[k], THEMES[k]["count_file"], f"theme {k}: count vs theme file")

# rank groups
want_groups = sorted(groups, key=lambda g: (g[1], g[0]))
eq([(g["label"], g["unit"], g["n"]) for g in D["groups"]], [(g[0], g[1], len(groups[g])) for g in want_groups], "rank groups")

# every item row
bad = collections.Counter()
ex = {}
seen = set()
for a in D["items"]:
    iid = a[0]
    r = BY_ID.get(iid)
    if r is None:
        bad["unknown id"] += 1
        continue
    seen.add(iid)
    want = {
        "lens": r["L"], "url": r["url"], "date": r["date"], "source": r["src"], "half": r["half"], "current": r["cur"],
        "theme": r["theme"], "signal": signal(r), "group": r["group"], "top": None if r["top"] is None else round(r["top"], 4),
        "key": sorted(CUR_ORDER.index(c) for c in r["key_in"]) or 0,
    }
    got = {
        "lens": a[1], "url": a[3], "date": a[4], "source": SRC_ORDER[a[5]] if a[5] < len(SRC_ORDER) else None,
        "half": PERIODS[a[6]], "current": CUR_ORDER[a[7]], "theme": THEME_ORDER[a[8]], "signal": a[9],
        "group": (D["groups"][a[10]]["label"], D["groups"][a[10]]["unit"]) if a[10] >= 0 else None, "top": a[11], "key": a[12],
    }
    for f in want:
        STATS["checks"] += 1
        if got[f] != want[f]:
            bad[f] += 1
            ex.setdefault(f, (iid, got[f], want[f]))
    # title: the cleaned title must come from the source title (or the post text for Bluesky, "(untitled)" when empty)
    t = a[2]
    rt = re.sub(r"\s+", " ", (r["title"] or "")).strip()
    tt = re.sub(r"\s+", " ", t.rstrip(".").rstrip()).strip()
    md = lambda x: re.sub(r"\s+", " ", re.sub(r"[*_`]", "", x or "")).strip()  # Bluesky: markdown marks dropped on both sides
    okt = (tt and tt in rt) or (not rt and (t == "(untitled)" or md(tt).rstrip(".…") in md(r.get("text"))))
    STATS["checks"] += 1
    if not okt:
        bad["title"] += 1
        ex.setdefault("title", (iid, t, r["title"]))
missing = set(BY_ID) - seen
eq(len(D["items"]), len(raw), "item rows")
eq(len(missing), 0, "raw items missing from data.json")
for f, n in bad.items():
    check(False, f"item field {f} differs on {n} items, first {ex.get(f)}")
say(f"  {STATS['checks'] - c0:,} checks on meta, {len(D['sources'])} sources, {len(D['currents'])} current rows, {len(D['themes'])} theme rows, "
    f"{len(D['groups'])} rank groups and {len(D['items']):,} item rows ({len(D['items']) * 12:,} item fields)")
say(f"  item fields that differ: {dict(bad) or 'none'}")

# ------------------------------------------------------------------ facts the page's words rest on, from the raw files
# proceedings dates per venue-year (PACM HCI is a journal; the rest are conference proceedings)
vy_dates = collections.defaultdict(set)
for r in raw:
    if r["L"] == 1 and r["src"] != "arXiv":
        vy_dates[(r["src"], r["date"][:4])].add(r["date"])
WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
conf_vy = {k: len(v) for k, v in vy_dates.items() if k[0] != "PACM HCI"}
lo_, hi_ = min(conf_vy.values()), max(conf_vy.values())
DATES_MOST = (f"{len(conf_vy)} of {len(vy_dates)} venue-years fall on {WORDS[lo_] if lo_ == hi_ else WORDS[lo_] + ' or ' + WORDS[hi_]} "
              f"proceedings {'date' if hi_ == 1 else 'dates'}")
pacm_years = sorted((y, len(v)) for (vn, y), v in vy_dates.items() if vn == "PACM HCI")
DATES_JOURNAL = "PACM HCI, a journal, has " + " and ".join(f"{n}{' dates' if i == 0 else ''} in {y}" for i, (y, n) in enumerate(pacm_years))
H2A = sum(1 for r in h2 if r["src"] == "arXiv")
DAYS = (date.fromisoformat(ad[-1]) - date.fromisoformat(ad[0])).days + 1
SMALL = 30  # "small pick" under this many items of a side (stated in the foot)
eq(M["small_pick"], SMALL, "meta.small_pick")

# ------------------------------------------------------------------ C. the page, driven in jsdom, against an independent recount

FACETS = ["lens", "source", "half", "current", "theme"]
LCOLOR = ["var(--talk)", "var(--research)", "var(--news)"]
FNAME = {"lens": "Kind", "source": "Source", "half": "Half-year", "current": "Current", "theme": "Theme"}
VALUES = {"lens": LENSES, "source": SRC_ORDER, "half": PERIODS, "current": CUR_ORDER, "theme": THEME_ORDER}


def item_val(r, f):
    return {"lens": LENSES[r["L"]], "source": r["src"], "half": r["half"], "current": r["cur"], "theme": r["theme"]}[f]


def val_sides(f, v):
    if f == "lens":
        return [LI[v]]
    if f == "source":
        return [src_items[v][0]["L"]]
    if f == "theme":
        return [theme_L(v)]
    return [0, 1, 2]


def val_full(f, v):
    return {"lens": lambda: LONG[LI[v]], "source": lambda: src_full(v), "half": lambda: v, "current": lambda: cur_name(v),
            "theme": lambda: theme_full(v)}[f]()


def val_label(f, v):
    return {"lens": lambda: ["Talks", "Papers", "News"][LI[v]], "source": lambda: src_label(v), "half": lambda: v,
            "current": lambda: cur_name(v), "theme": lambda: theme_short(v)}[f]()


def val_other(f, v):
    return (f == "current" and v == -1) or (f == "theme" and theme_other(v))


def noun(L, c):
    return NOUN[L][0] if c == 1 else NOUN[L][1]


CORPUS = {f: collections.defaultdict(lambda: [0, 0, 0]) for f in FACETS}
for r in raw:
    for f in FACETS:
        CORPUS[f][item_val(r, f)][r["L"]] += 1
LIT, MIN_N, STEPS = 1.5, 10, [1.5, 2, 3]


def recount(sel):
    """sel: {facet: (set of values, not)}. Disjunctive faceting, as the page states it."""
    def ok(r, f):
        vals, nt = sel.get(f, (set(), False))
        return not vals or ((item_val(r, f) in vals) != nt)
    base = {f: [0, 0, 0] for f in FACETS}
    cnt = {f: collections.defaultdict(lambda: [0, 0, 0]) for f in FACETS}
    match = []
    for r in raw:
        fails = [f for f in FACETS if not ok(r, f)]
        if not fails:
            match.append(r)
        for f in FACETS:
            if all(g == f for g in fails):  # passes every other list
                base[f][r["L"]] += 1
                cnt[f][item_val(r, f)][r["L"]] += 1
    return match, base, cnt


def within(sel, f, v):
    cv, cn = sel.get("current", (set(), False))
    tv, tn = sel.get("theme", (set(), False))
    if f == "theme" and cv and not cn:
        return theme_cur_of(v) in cv
    if f == "current" and tv and not tn:
        return any(theme_cur_of(t) == v for t in tv)
    return False


def row_state(sel, f, v, base, cnt):
    vals, nt = sel.get(f, (set(), False))
    c3 = cnt[f][v]
    tot = sum(c3)
    picked = v in vals
    stt = {"total": tot, "picked": picked, "not": picked and nt, "flat": tot == 0 and not picked, "lenses": [], "all": [], "lit": None, "glow": 0, "few": False,
           "within": within(sel, f, v), "dates": False, "thin": None}
    if f == "lens" or val_other(f, v) or stt["within"]:
        return stt
    # followed change: a source sits on its own dates, so half-year and source never light each other
    dates = (f == "half" and bool(sel.get("source", (set(), False))[0])) or (f == "source" and bool(sel.get("half", (set(), False))[0]))
    for L in range(3):
        c = c3[L]
        if not c:
            continue
        C = CORPUS[f][v][L]
        x = (c / base[f][L]) / (C / N[L]) if base[f][L] and C else None
        why = "dates" if dates else "thin" if (f == "half" and L < 2 and not reliable(L, PERIODS.index(v))) else None
        rec = (L, c, base[f][L], x, why)
        if f == "half" and c == base[f][L] and base[f][L] < N[L]:
            stt["all"].append(rec)
            continue
        stt["lenses"].append(rec)
    if picked:
        return stt
    over = lambda rr: rr[3] is not None and rr[3] >= LIT
    hot = sorted([rr for rr in stt["lenses"] if rr[4] is None and over(rr) and rr[1] >= MIN_N], key=lambda rr: -rr[3])
    if hot:
        stt["lit"] = hot
        stt["glow"] = sum(1 for t in STEPS if hot[0][3] >= t)
        return stt
    stt["few"] = any(rr[4] is None and over(rr) and rr[1] < MIN_N for rr in stt["lenses"])
    stt["dates"] = any(rr[4] == "dates" and over(rr) for rr in stt["lenses"])
    th = sorted([rr for rr in stt["lenses"] if rr[4] == "thin" and over(rr)], key=lambda rr: -rr[3])
    stt["thin"] = th[0] if th else None
    return stt


def tag_text(sel, f, v, s):
    if s["not"]:
        return "not"
    if s["within"]:
        return "in the picked current" if f == "theme" else "holds the picked theme"
    if s["all"]:
        return "all of them"
    if s["dates"]:
        return "set by the dates"
    if f == "source" and src_kind(v) == "bluesky":
        return "Other only"
    if f == "source" and v == "arXiv":
        return f"{M['arxiv']['days']} days"
    return ""


def byp_for(f, v):
    if f == "current":
        return byp_of(lambda r: r["cur"] == v)
    if f == "theme":
        b = byp_of(lambda r: r["theme"] == v)
        return [b[L] if L == theme_L(v) else None for L in range(3)]
    return None


BYP_CACHE = {}


def reliable(L, p):
    return (p in (0, 2)) if L == 0 else (p != 3) if L == 1 else False


def tip_lines(sel, f, v, s, base, cnt):
    out = []
    every = all(base[f][L] == N[L] for L in range(3))
    words = "that match the other lists" if sel.get(f, (set(), False))[0] else "in this selection"
    if s["flat"]:
        out.append("None in this selection")
    else:
        for L in [L for L in range(3) if cnt[f][v][L] or val_sides(f, v) == [L]]:
            c, b = cnt[f][v][L], base[f][L]
            if not b:
                continue
            out.append(f"{fint(c)} of all {fint(b)} {NOUN[L][1]} ({fpct(c, b)})" if every else f"{fint(c)} of the {fint(b)} {noun(L, b)} {words} ({fpct(c, b)})")
    out.append(val_full(f, v))
    if f in ("current", "theme"):
        out.append(("Current" if f == "current" else "Theme") + ", grouped by a model")
    if not s["flat"] and not every and f != "lens" and not val_other(f, v):
        for (L, c, b, x, _) in s["lenses"]:
            C = CORPUS[f][v][L]
            out.append(f"All {NOUN[L][1]}: {fint(C)} of {fint(N[L])} ({fpct(C, N[L])}). Here it is {flift(x).replace('×', '')} times that share.")
    if s["few"]:
        out.append(f"Under {MIN_N} items of that side, so it does not glow.")
    if s["dates"]:
        out.append("Set by the dates: a source sits on its own dates, so with a source picked a half-year says when it met, not what it carries. It does not glow."
                   if f == "half" else
                   "Set by the dates: the picked half-year decides which events and venue-years are in it, so this says when a source met, not what it carries. It does not glow.")
    if s["thin"]:
        pi = PERIODS.index(v)
        out.append(f"Thin: only {fint(DEN[0][pi])} talks in {v}, too few to compare. It does not glow." if s["thin"][0] == 0 else
                   f"Mostly arXiv: {v} papers are {fpct(H2A, len(h2))} arXiv preprints (last {DAYS} days), so it does not glow.")
    if s["all"]:
        out.append(f"Every item of that side in the selection falls here, so the pick implies it: an AI Engineer event is one month, {DATES_MOST}, "
                   f"and news covers only {fmonth(nd[0])} to {fmonth(nd[-1])}.")
    if s["within"]:
        out.append("Part of the picked current, so it is over-represented by construction. It does not glow." if f == "theme"
                   else "Holds the picked theme, so it is over-represented by construction. It does not glow.")
    if val_other(f, v):
        out.append("What the model could not place in a theme or current. Counted, never lit.")
    if f == "source":
        k = src_kind(v)
        rs = src_items[v]
        if k == "bluesky":
            out.append(f"All {fint(len(rs))} posts of this circle ({fint(len({r['source'] for r in rs}))} accounts) sit in news Other, so none reach a current.")
        if k == "events" and fold.get(v):
            out.append(f"Includes {fint(fold[v])} online {'talk' if fold[v] == 1 else 'talks'} of the same event.")
        if k == "venues":
            yrs = sorted(collections.Counter(r["date"][:4] for r in rs).items())
            nd_ = len({r["date"] for r in rs})
            out.append(", ".join(f"{fint(c)} in {y}" for y, c in yrs) + f", on {fint(nd_)} proceedings {'date' if nd_ == 1 else 'dates'}.")
        if k == "preprints":
            out.append(f"Preprints from {fmonth(ad[0])} to {fmonth(ad[-1])} only ({M['arxiv']['days']} days).")
    byp = byp_for(f, v)
    if byp:
        for L in (0, 1):
            b = byp[L]
            if not b or not any(b):
                continue
            out.append(f"Share of {NOUN[L][1]} per half-year: " + ", ".join(
                f"{p} {fpct(b[i], DEN[L][i])} of {fint(DEN[L][i])}" + ("" if reliable(L, i) else " (thin)" if L == 0 else " (mostly arXiv)")
                for i, p in enumerate(PERIODS)))
        nc = byp[2][3] if byp[2] else 0
        if nc:
            out.append(f"News covers only {fmonth(nd[0])} to {fmonth(nd[-1])}: {fint(nc)} of {fint(N[2])} ({fpct(nc, N[2])}).")
    out.append("Click to remove it from the selection." if s["picked"] else "Click to start a new selection with it alone." if s["flat"]
               else "Click to add it. Values in one list combine with or, lists with and.")
    return out


def aria(sel, f, v, s, base):
    every = all(base[f][L] == N[L] for L in range(3))
    words = "that match the other lists" if sel.get(f, (set(), False))[0] else "in this selection"
    first = "none in this selection" if s["flat"] else f"{fint(s['total'])} items" if every else f"{fint(s['total'])} {words}"
    lit = f", {flift(s['lit'][0][3])} its share in all {NOUN[s['lit'][0][0]][1]}" if s["lit"] else ""
    act = "Picked. Press to remove." if s["picked"] else "Press to start a new selection with it." if s["flat"] else "Press to add."
    return f"{FNAME[f]}: {val_full(f, v)}. {first}{lit}. {act}"


def item_meta(r, one):
    own = r["source"].replace("AI Engineer ", "", 1) if r["L"] == 0 else None
    if r["L"] == 0:
        srcl = own
    elif r["L"] == 1:
        srcl = r["src"]
    elif r["src"].startswith("Bluesky: "):
        srcl = None  # the cleaned account name; checked loosely
    else:
        srcl = r["src"]
    meta = [r["id"], srcl, fmonth(r["date"])]
    sg = signal(r)
    if r["L"] == 0 and sg is not None:
        meta.append(fk(sg) + " views")
    elif r["L"] == 1 and sg is not None:
        meta.append(f"{fint(sg)} {'citation' if sg == 1 else 'citations'}")
    elif r["L"] == 2 and sg is not None:
        meta.append(f"{fint(sg)} points")
    if r["group"] and r["top"] is not None:
        t = round(r["top"], 4)
        g = r["group"]
        meta.append(f"top {max(1, js_round(t * 100))}% of {g[0]} by {g[1]}" if t <= 0.5 else f"lower half of {g[0]} by {g[1]}")
    if one is not None and one in r["key_in"]:
        meta.append("key item, picked by a model")
    return meta


def group_of(f, v):
    """the group a value sits in inside its list (only Source and Theme have groups)"""
    if f == "source":
        return {"events": "AI Engineer events", "venues": "HCI venues and arXiv", "preprints": "HCI venues and arXiv",
                "hn": "Hacker News and newsletters", "newsletters": "Hacker News and newsletters",
                "bluesky": "Bluesky circles, all in news Other"}[src_kind(v)]
    if f == "theme":
        L = theme_L(v)
        return f"{['Talk themes', 'Paper themes', 'News themes'][L]} ({sum(1 for t in THEMES.values() if t['L'] == L)})"
    return None


def expected(sel):
    match, base, cnt = recount(sel)
    rows = {}
    for f in FACETS:
        rows[f] = []
        for v in VALUES[f]:
            s = row_state(sel, f, v, base, cnt)
            rows[f].append((v, s))
    # stands out
    lit = []
    for f in FACETS:
        for v, s in rows[f]:
            if s["lit"]:
                lit.append((f, v, s["lit"][0]))
    lit.sort(key=lambda x: -x[2][3])
    reading = [[FNAME[f], val_full(f, v), flift(h[3]), f"{fint(h[1])} of {fint(h[2])} {noun(h[0], h[2])}"] for f, v, h in lit[:3]]
    reading_meta = [[LCOLOR[h[0]], h[2] < SMALL] for f, v, h in lit[:3]]
    top = lit[0][2][0] if lit else None
    more = len(lit) - 3 if len(lit) > 3 else 0
    # groups whose values are all empty fold into one line (the scenarios never open one)
    folds, hidden = {}, {}
    for f in ("source", "theme"):
        order, members = [], collections.defaultdict(list)
        for v, s_ in rows[f]:
            g = group_of(f, v)
            if g not in members:
                order.append(g)
            members[g].append(s_)
        fl = [g for g in order if all(x["flat"] for x in members[g])]
        folds[f] = [(g if f == "theme" else f"{g} ({len(members[g])})") + ": none in this selection" for g in fl]
        hidden[f] = set(fl)
    # items
    cv, cn = sel.get("current", (set(), False))
    one = next(iter(cv)) if len(cv) == 1 and not cn and next(iter(cv)) != -1 else None
    by = [[r for r in match if r["L"] == L] for L in range(3)]
    present = [L for L in range(3) if by[L]]
    lists = []
    for L in present:
        def sk(r):
            t = round(r["top"], 4) if r["top"] is not None else 9
            return (0 if (one is not None and one in r["key_in"]) else 1, t)
        # JS: key first, then top asc, then date desc, then id asc (string compare)
        srt = sorted(by[L], key=lambda r: r["id"])
        srt = sorted(srt, key=lambda r: r["date"], reverse=True)
        srt = sorted(srt, key=sk)
        k = 12 if len(present) == 1 else 8
        title = (["Builders: talks", "Researchers: papers"][L] if (one is not None and L < 2) else LONG[L])
        lists.append({"title": title, "n": fint(len(srt)), "items": [(r["id"], r["url"], item_meta(r, one)) for r in srt[:k]]})
    return {"match": match, "base": base, "cnt": cnt, "rows": rows, "reading": reading, "reading_meta": reading_meta, "top": top, "more": more,
            "folds": folds, "hidden": hidden, "lists": lists, "one": one}


DELEG = next(k for k, t in THEMES.items() if t["name"].startswith("Delegating to agents"))
SCEN = [
    {"name": "rest (C&C picked on load)", "actions": [], "sel": {"source": ({"C&C"}, False)}},
    {"name": "preset NYC 2026", "actions": [{"do": "preset", "id": "nyc-2026"}], "sel": {"source": ({"NYC 2026"}, False)}},
    {"name": "preset UIST", "actions": [{"do": "preset", "id": "uist"}], "sel": {"source": ({"UIST"}, False)}},
    {"name": "preset PACM HCI", "actions": [{"do": "preset", "id": "pacm-hci"}], "sel": {"source": ({"PACM HCI"}, False)}},
    {"name": "preset Import AI", "actions": [{"do": "preset", "id": "import-ai"}], "sel": {"source": ({"Import AI"}, False)}},
    {"name": "preset Beyond the prompt box", "actions": [{"do": "preset", "id": "prompt-box"}],
     "sel": {"current": ({[i for i, c in enumerate(CUR) if c["name"] == "Beyond the prompt box"][0]}, False)}},
    {"name": "World's Fair 2026 and the current Generation is cheap",
     "actions": [{"do": "clear"}, {"do": "click", "f": "source", "full": "AI Engineer World's Fair 2026"},
                 {"do": "click", "f": "current", "full": "Generation is cheap, understanding is expensive"}],
     "sel": {"source": ({"World's Fair 2026"}, False), "current": ({0}, False)}},
    {"name": "Hacker News or Simon Willison (two values in one list)",
     "actions": [{"do": "clear"}, {"do": "click", "f": "source", "full": "Hacker News"}, {"do": "click", "f": "source", "full": "Simon Willison"}],
     "sel": {"source": ({"Hacker News", "Simon Willison"}, False)}},
    {"name": "C&C inverted (Source is not C&C)", "actions": [{"do": "preset", "id": "cc"}, {"do": "invert", "f": "source"}],
     "sel": {"source": ({"C&C"}, True)}},
    {"name": "2026-H1 and Kind papers", "actions": [{"do": "clear"}, {"do": "click", "f": "half", "full": "2026-H1"}, {"do": "click", "f": "lens", "full": "HCI papers"}],
     "sel": {"half": ({"2026-H1"}, False), "lens": ({"research"}, False)}},
    {"name": "a news theme alone", "actions": [{"do": "clear"}, {"do": "click", "f": "theme", "full": THEMES["news:4"]["name"]}],
     "sel": {"theme": ({"news:4"}, False)}},
    # added with the fix round, to reach the thin half-years (talks 2026-H2, papers 2026-H2)
    {"name": "the current Generation is cheap alone (thin talk half-year)",
     "actions": [{"do": "clear"}, {"do": "click", "f": "current", "full": "Generation is cheap, understanding is expensive"}],
     "sel": {"current": ({0}, False)}},
    {"name": "the theme Delegating to agents alone (2026-H2 papers, mostly arXiv)",
     "actions": [{"do": "clear"}, {"do": "click", "f": "theme", "full": THEMES[DELEG]["name"]}], "sel": {"theme": ({DELEG}, False)}},
    {"name": "nothing picked (Clear)", "actions": [{"do": "clear"}], "sel": {}},
]

NODE_DRIVER = r"""
const { JSDOM, VirtualConsole } = require('jsdom');
const fs = require('fs');
const [htmlPath, scenPath, outPath] = process.argv.slice(2);
const html = fs.readFileSync(htmlPath, 'utf8');
const scen = JSON.parse(fs.readFileSync(scenPath, 'utf8'));
const vc = new VirtualConsole(); const errs = [];
vc.on('jsdomError', (e) => errs.push(String(e && e.message || e)));
const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, url: 'http://localhost/index.html', virtualConsole: vc,
  beforeParse(w) { w.matchMedia = () => ({ matches: false, addEventListener() {}, removeEventListener() {} }); w.HTMLElement.prototype.scrollIntoView = function () {}; } });
const w = dom.window, d = w.document;
const frame = () => new Promise((res) => w.requestAnimationFrame(() => w.requestAnimationFrame(res)));
const FN = { lens: 'Kind', source: 'Source', half: 'Half-year', current: 'Current', theme: 'Theme' };
const BODY = { lens: 'wc-b-lens', half: 'wc-b-half', source: 'wc-b-source', current: 'wc-b-current', theme: 'wc-b-theme' };
const txt = (n) => (n ? n.textContent : null);
function rowOf(f, full) {
  return [...d.getElementById(BODY[f]).querySelectorAll('.wc-row')].find((b) => (b.getAttribute('aria-label') || '').startsWith(FN[f] + ': ' + full + '. '));
}
function snap() {
  const out = { n: txt(d.getElementById('wc-n')), of: txt(d.getElementById('wc-of')), rows: {}, groups: {}, folds: {}, reading: [], more: null, lists: [], tips: {} };
  for (const f of Object.keys(BODY)) {
    const body = d.getElementById(BODY[f]);
    out.groups[f] = [...body.querySelectorAll('.wc-group')].map((g) => g.textContent);
    out.folds[f] = [...body.querySelectorAll('.wc-fold')].filter((x) => !x.hidden).map((x) => txt(x.querySelector('.wc-fold-t')));
    out.rows[f] = [...body.querySelectorAll('.wc-row')].map((b) => {
      const q = (s) => b.querySelector(s);
      return { aria: b.getAttribute('aria-label'), label: txt(q('.wc-label')), n: txt(q('.wc-n')),
        lift: q('.wc-lift') && !q('.wc-lift').hidden ? txt(q('.wc-lift')) : null, why: q('.wc-why').hidden ? null : txt(q('.wc-why')),
        tag: q('.wc-tag').hidden ? '' : txt(q('.wc-tag')), few: !q('.wc-few').hidden, flat: b.classList.contains('is-flat'),
        thin: q('.wc-thin') && !q('.wc-thin').hidden ? txt(q('.wc-thin')) : null, hidden: b.hidden,
        lit: b.classList.contains('is-lit'), glow: b.dataset.glow || null, lc: b.style.getPropertyValue('--lc') || null,
        pressed: b.getAttribute('aria-pressed'), not: b.classList.contains('is-not'),
        bar: [...q('.wc-bar').children].map((i) => [i.dataset.lens, i.style.flexGrow]), spark: !!q('svg.wc-spark') };
    });
  }
  const rd = d.getElementById('wc-reading');
  out.reading = [...rd.querySelectorAll('.wc-stand')].map((s) => [txt(s.querySelector('.wc-stand-f')), s.getAttribute('title'), txt(s.querySelector('.num')), txt(s.querySelector('.wc-stand-n')), s.style.getPropertyValue('--lc').trim(), !!s.querySelector('.wc-stand-small')]);
  out.legendLc = d.querySelector('#wc-legend .lg-glow').style.getPropertyValue('--lc').trim();
  out.readingText = rd.textContent;
  out.more = txt(rd.querySelector('.wc-stand-more'));
  out.itemsHead = txt(d.getElementById('wc-items-h'));
  out.lists = [...d.querySelectorAll('#wc-lists .wc-list')].map((s) => ({ title: txt(s.querySelector('.wc-lhead h3')), n: txt(s.querySelector('.wc-lhead .num')),
    items: [...s.querySelectorAll('li.item')].map((li) => ({ id: li.dataset.id, href: li.querySelector('a.item-title').getAttribute('href'), target: li.querySelector('a.item-title').target,
      title: txt(li.querySelector('a.item-title')), meta: [...li.querySelector('.item-meta').children].map((c) => c.textContent) })) }));
  out.empty = txt(d.querySelector('#wc-lists .wc-empty'));
  out.picks = txt(d.getElementById('wc-picks'));
  // tooltips: every lit and every few row, plus up to 4 other rows per list (two with items, one flat, the picked one)
  for (const f of Object.keys(BODY)) {
    const rows = [...d.getElementById(BODY[f]).querySelectorAll('.wc-row')];
    const pick = new Set();
    rows.forEach((b, i) => { if (b.classList.contains('is-lit') || !b.querySelector('.wc-few').hidden || b.getAttribute('aria-pressed') === 'true'
      || (b.querySelector('.wc-thin') && !b.querySelector('.wc-thin').hidden) || b.querySelector('.wc-tag').textContent === 'set by the dates') pick.add(i); });
    rows.filter((b) => !b.classList.contains('is-flat') && !b.classList.contains('is-lit')).slice(0, 2).forEach((b) => pick.add(rows.indexOf(b)));
    const fl = rows.find((b) => b.classList.contains('is-flat')); if (fl) pick.add(rows.indexOf(fl));
    out.tips[f] = {};
    for (const i of pick) {
      rows[i].dispatchEvent(new w.MouseEvent('pointerover', { bubbles: true, clientX: 100, clientY: 100 }));
      const tip = d.querySelector('.atlas-tip');
      out.tips[f][rows[i].getAttribute('aria-label')] = tip ? [...tip.children].map((c) => c.textContent) : null;
    }
    d.getElementById(BODY[f]).dispatchEvent(new w.MouseEvent('pointerleave', { bubbles: false }));
  }
  return out;
}
(async () => {
  await frame(); await frame();
  const res = { errors: errs, scen: [], foot: {} };
  for (const s of scen) {
    for (const a of s.actions) {
      if (a.do === 'preset') d.querySelector(`#wc-try .chip[data-preset="${a.id}"]`).click();
      else if (a.do === 'clear') { const c = d.getElementById('wc-clear'); if (!c.disabled) c.click(); }
      else if (a.do === 'click') { const b = rowOf(a.f, a.full); if (!b) { res.errors.push('no row ' + a.f + ' ' + a.full); continue; } b.click(); }
      else if (a.do === 'invert') d.querySelector(`.wc-pick[data-f="${a.f}"] .wc-inv`).click();
      await frame();
    }
    res.scen.push(snap());
  }
  res.foot = { how: txt(d.getElementById('wc-how')), cannot: txt(d.getElementById('wc-cannot')), halfNote: txt(d.getElementById('wc-half-note')),
    legend: txt(d.getElementById('wc-legend')), lede: txt(d.querySelector('.atlas-lede')), inspired: [...d.querySelectorAll('.atlas-foot a')].map((a) => [a.textContent, a.getAttribute('href')]),
    itemsSub: txt(d.getElementById('wc-items-sub')) };
  // the page's own self test, from the C&C start
  d.querySelector('#wc-try .chip[data-preset="cc"]').click(); await frame();
  res.selftest = await w.atlasSelfTest();
  res.errors = errs;
  fs.writeFileSync(outPath, JSON.stringify(res));
  process.exit(0);
})().catch((e) => { fs.writeFileSync(outPath, JSON.stringify({ fatal: String(e && e.stack || e) })); process.exit(0); });
"""


def run_page():
    jp = next((p for p in JSDOM_PATHS if Path(p, "jsdom").exists()), None)
    if not jp:
        return None, "jsdom not found in " + ", ".join(JSDOM_PATHS)
    with tempfile.TemporaryDirectory() as td:
        drv = Path(td, "drive.js")
        drv.write_text(NODE_DRIVER)
        sp = Path(td, "scen.json")
        sp.write_text(json.dumps([{"actions": s["actions"]} for s in SCEN]))
        env = dict(os.environ, NODE_PATH=jp)
        op = Path(td, "out.json")
        p = subprocess.run(["node", str(drv), str(PAGE / "index.html"), str(sp), str(op)], capture_output=True, text=True, env=env, timeout=600)
        if p.returncode != 0 or not op.exists():
            return None, p.stderr[-2000:]
        return json.loads(op.read_text()), None


say("")
say("C. The page in jsdom, driven like a reader, against an independent recount")
page, err = run_page()
if page is None or "fatal" in (page or {}):
    check(False, "page did not run", err or page.get("fatal"), "a running page")
    page = None
if page:
    eq(page["errors"], [], "script errors in jsdom")
    LCOLOR = ["var(--talk)", "var(--research)", "var(--news)"]
    LKEY = ["talk", "research", "news"]
    per_mark = 0
    for s, got in zip(SCEN, page["scen"]):
        sel = s["sel"]
        E = expected(sel)
        c0 = STATS["checks"]
        m0 = STATS["mismatches"]
        tag = s["name"]
        eq(got["n"], fint(len(E["match"])), f"[{tag}] items that match")
        eq(got["of"], f"of {fint(len(raw))} items match", f"[{tag}] of-line")
        for f in FACETS:
            exp_rows = E["rows"][f]
            if not eq(len(got["rows"][f]), len(exp_rows), f"[{tag}] {f}: number of rows"):
                continue
            for gr, (v, st) in zip(got["rows"][f], exp_rows):
                nm = f"[{tag}] {f} '{val_label(f, v)}'"
                eq(gr["label"], val_label(f, v), nm + " label")
                eq(gr["n"], fint(st["total"]), nm + " count")
                eq(gr["flat"], st["flat"], nm + " flat")
                eq(gr["lit"], bool(st["lit"]), nm + " lit")
                eq(gr["pressed"], "true" if st["picked"] else "false", nm + " picked")
                eq(gr["not"], st["not"], nm + " inverted")
                eq(gr["few"], st["few"], nm + " few")
                eq(gr["thin"], None if not st["thin"] else ("thin" if st["thin"][0] == 0 else "mostly arXiv"), nm + " thin pill")
                eq(gr["hidden"], group_of(f, v) in E["hidden"].get(f, set()), nm + " folded away")
                eq(gr["tag"], tag_text(sel, f, v, st), nm + " tag")
                eq(gr["aria"], aria(sel, f, v, st, E["base"]), nm + " aria label")
                # the bar under the row: one part per side, sized by its count
                eq(gr["bar"], [[LKEY[L], str(E["cnt"][f][v][L])] for L in range(3) if E["cnt"][f][v][L]], nm + " bar by side")
                if st["lit"]:
                    per_mark += 1
                    eq(gr["lift"], None, nm + " lift printed once (no top-line copy)")
                    eq(gr["why"], "".join(f"{fint(c)} of {fint(b)} {noun(L, b)} {flift(x)}" + (" small pick" if b < SMALL else "")
                                          for (L, c, b, x, _) in st["lit"]), nm + " x-of-n line")
                    eq(gr["glow"], str(st["glow"]), nm + " glow step")
                    eq(gr["lc"], LCOLOR[st["lit"][0][0]], nm + " glow colour = side")
                else:
                    eq(gr["lift"], None, nm + " no lift shown")
                if not st["flat"]:
                    per_mark += 1
        eq(got["reading"] and [r[:4] for r in got["reading"]], E["reading"] or [], f"[{tag}] Stands out")
        eq([r[4:6] for r in got["reading"]], E["reading_meta"], f"[{tag}] Stands out: chip colour (= side) and small pick")
        eq(got["more"], f"+{E['more']} more" if E["more"] else None, f"[{tag}] Stands out, more")
        eq(got["legendLc"], LCOLOR[E["top"]] if E["top"] is not None else "var(--ink)", f"[{tag}] legend glow colour (= side of the strongest lit row)")
        for f in ("source", "theme"):
            eq(got["folds"][f], E["folds"][f], f"[{tag}] {f}: folded groups")
        n = len(E["match"])
        eq(got["itemsHead"], (f"The {fint(n)} {'item' if n == 1 else 'items'} in this selection" if sel else f"All {fint(n)} items"), f"[{tag}] items head")
        eq(len(got["lists"]), len(E["lists"]), f"[{tag}] number of item lists")
        for gl, el_ in zip(got["lists"], E["lists"]):
            eq(gl["title"], el_["title"], f"[{tag}] list title")
            eq(gl["n"], el_["n"], f"[{tag}] {el_['title']} count")
            eq([i["id"] for i in gl["items"]], [i[0] for i in el_["items"]], f"[{tag}] {el_['title']} first rows (order)")
            for gi, (iid, url, meta) in zip(gl["items"], el_["items"]):
                eq(gi["href"], url, f"[{tag}] {iid} url")
                eq(gi["target"], "_blank", f"[{tag}] {iid} opens in a new tab")
                gm = gi["meta"]
                if meta[1] is None:  # Bluesky account label, loosely
                    check(gm[1].startswith("Bluesky: "), f"[{tag}] {iid} source", gm[1], "Bluesky: <account>")
                    gm = gm[:1] + [None] + gm[2:]
                eq(gm, meta, f"[{tag}] {iid} id, source, date, signal, rank")
                per_mark += 1
        # tooltips
        ntip = 0
        for f in FACETS:
            by_aria = {aria(sel, f, v, st, E["base"]): (v, st) for v, st in E["rows"][f]}
            for ar, lines in got["tips"][f].items():
                if ar not in by_aria:
                    check(False, f"[{tag}] tooltip row not found", ar, "a known row")
                    continue
                v, st = by_aria[ar]
                eq(lines, tip_lines(sel, f, v, st, E["base"], E["cnt"]), f"[{tag}] tooltip {f} '{val_label(f, v)}'")
                ntip += 1
        lit_rows = [(f, val_label(f, v), flift(st["lit"][0][3])) for f in FACETS for v, st in E["rows"][f] if st["lit"]]
        say(f"  [{tag}] {fint(n)} items; {STATS['checks'] - c0} checks, {STATS['mismatches'] - m0} mismatches; {ntip} tooltips; lit: "
            + (", ".join(f"{a}:{b} {c}" for a, b, c in lit_rows[:6]) + (f" (+{len(lit_rows) - 6})" if len(lit_rows) > 6 else "") if lit_rows else "none"))
    say(f"  per-mark numbers compared (non-flat rows, lit rows, item rows): {per_mark:,}")

    # group headers inside the lists
    g0 = page["scen"][0]["groups"]
    eq(g0["theme"], [f"Talk themes ({sum(1 for t in THEMES.values() if t['L'] == 0)})", f"Paper themes ({sum(1 for t in THEMES.values() if t['L'] == 1)})",
                     f"News themes ({sum(1 for t in THEMES.values() if t['L'] == 2)})"], "theme group headers")
    eq(g0["source"], ["AI Engineer events", "HCI venues and arXiv", "Hacker News and newsletters", "Bluesky circles, all in news Other"], "source group headers")

    # ------------------------------------------------------------------ D. foot, notes, legend
    say("")
    say("D. Foot, notes and legend, rebuilt from the raw corpus")
    F = page["foot"]
    venue_n = len(venues)
    days = M["arxiv"]["days"]
    h2a = sum(1 for r in h2 if r["src"] == "arXiv")
    folded_txt = ", ".join(f"{k} ({v})" for k, v in sorted(fold.items()))
    want_how = [
        f"all over the same {fint(len(raw))} items: {fint(N[0])} AI Engineer talks, {fint(N[1])} HCI papers and {fint(N[2])} news items.",
        f"Sources: {len(TALK_ORDER)} events (online streams folded in: {folded_txt}), {len(venues) + 1} research sources and {1 + len(letters) + len(circles)} news sources",
        f"A row glows at {LIT} times or more with at least {MIN_N} items of that side.",
        f"Themes ({len(THEMES)}) and currents ({len(CUR)}) were grouped by a model (Claude Opus, 30 Nov 2026).",
        f"{fint(cur_n[-1][0])} talks, {fint(cur_n[-1][1])} papers and {fint(cur_n[-1][2])} news items are in no current.",
    ]
    for wtxt in want_how:
        check(wtxt in F["how"], "foot 'How this was made'", F["how"][:120] + "...", wtxt)
    want_cannot = [
        f"These are AI papers at {venue_n} HCI venues plus {days} days of arXiv cs.HC, the AI Engineer events only, and news from {fmonth(nd[0])} to {fmonth(nd[-1])}.",
        f"All {len(bl)} posts sit in the news Other theme, so they never reach a current.",
    ]
    for wtxt in want_cannot:
        check(wtxt in F["cannot"], "foot 'What this cannot show'", F["cannot"][:120] + "...", wtxt)
    eq(F["halfNote"].split(". ")[-1], f"2026-H2 papers are {fpct(h2a, len(h2))} arXiv (last {days} days).", "note under Half-year")
    check("glows in the colour of the side it is over-represented in: 1.5×, 2×, 3×+" in F["legend"] and f"under {MIN_N} items, no glow" in F["legend"],
          "legend thresholds", F["legend"], "1.5×, 2×, 3×+ ... under 10 items")
    thin_talks = " and ".join(f"{p_} ({fint(DEN[0][i])} talks)" for i, p_ in enumerate(PERIODS) if not reliable(0, i))
    want_how2 = [
        f"A lit row whose pick has under {SMALL} items of that side says small pick.",
        f"Thin half-years never glow either: {thin_talks}, and 2026-H2 papers ({fpct(h2a, len(h2))} arXiv).",
        "every half-year while a source is picked or every source while a half-year is picked, since a source sits on its own dates (tagged set by the dates).",
    ]
    for wtxt in want_how2:
        check(wtxt in F["how"], "foot 'How this was made' (lift rules)", F["how"][-200:], wtxt)
    check(F["lede"].endswith("C&C papers are picked to start."), "lede names the start (no hash: C&C)", F["lede"], "... C&C papers are picked to start.")
    say(f"  how: {F['how'][:160]}...")
    say(f"  half-year note: {F['halfNote']}")

    # claims in the copy, checked against the raw data
    say("")
    say("  Claims in the copy:")
    multi = {f"{k[0]} {k[1]}": len(v) for k, v in sorted(vy_dates.items()) if len(v) > 1}
    claim = "A venue-year is one proceedings date" in F["halfNote"] or "Each is one proceedings date" in F["cannot"] or "a venue-year one date" in str(page["scen"])
    say(f"    copy still says a venue-year is one proceedings date: {claim}; venue-years with more than one date: {multi}")
    check(not (claim and multi), "claim 'a venue-year is one proceedings date'", "stated for every venue-year",
          f"{len(multi)} venue-years have more than one date: {multi}")
    want_dates = f"{DATES_MOST}; {DATES_JOURNAL}."
    say(f"    dates sentence rebuilt from the raw dates: {want_dates}")
    check(want_dates in F["halfNote"], "note under Half-year: dates per venue-year", F["halfNote"], want_dates)
    check(want_dates in F["cannot"], "foot 'What this cannot show': dates per venue-year", F["cannot"][:300], want_dates)
    pacm_halves = {(y, half(dd)) for (v_, y), ds in vy_dates.items() if v_ == "PACM HCI" for dd in ds}
    say(f"    PACM HCI venue-years span half-years: {sorted(pacm_halves)}")
    ev_months = {k: sorted({r['date'] for r in src_items[k]}) for k in TALK_ORDER}
    check(all(len(v) == 1 for v in ev_months.values()), "claim 'an event is one month'", ev_months, "one month per event")
    check(all(r.get("views") is None for r in src_items["World's Fair 2025"]), "claim 'World's Fair 2025 talks have no views'", None, None)
    check(all(r.get("cites") is None for r in arx), "claim 'arXiv preprints no cites'", None, None)
    check(all(r["pts"] is None for r in raw if r["L"] == 2 and r["src"] != "Hacker News"), "claim 'newsletters and Bluesky no points'", None, None)
    check(all(r["pts"] is not None for r in raw if r["src"] == "Hacker News"), "every HN item has points in its title", None, None)
    check(all(THEMES[r["theme"]]["other"] for r in bl), "claim 'every Bluesky post is in news Other'", None, None)
    say(f"    an event is one month: {all(len(v) == 1 for v in ev_months.values())}; Bluesky all in Other: {all(THEMES[r['theme']]['other'] for r in bl)}")
    say(f"    lede: {F['lede']}")

    # ------------------------------------------------------------------ G. sampling: half-year and source light each other
    say("")
    say("G. Sampling flags (not counted as mismatches; judged in review.md)")
    say("  Rows lit only because a source fixes its dates (or a half-year fixes which sources exist), and where they rank in 'Stands out':")
    nflag, ndates = 0, 0
    for s in SCEN:
        sel = s["sel"]
        E = expected(sel)
        pairs = []
        if sel.get("source", (set(), False))[0]:
            pairs += [("half", v, st) for v, st in E["rows"]["half"] if st["lit"]]
        if sel.get("half", (set(), False))[0]:
            pairs += [("source", v, st) for v, st in E["rows"]["source"] if st["lit"]]
        ndates += sum(1 for f in ("half", "source") for v, st in E["rows"][f] if st["dates"])
        if not pairs:
            continue
        rank = [r[1] for r in E["reading"]]
        for f, v, st in pairs:
            nflag += 1
            L, c, b, x, _ = st["lit"][0]
            pos = rank.index(val_full(f, v)) + 1 if val_full(f, v) in rank else None
            say(f"  FLAG [{s['name']}] {FNAME[f]} {val_label(f, v)} lit {flift(x)} ({c} of {b} {noun(L, b)})"
                + (f", shown as Stands out #{pos} of {len(rank)}" if pos else ", not in the top 3 of Stands out"))
    if not nflag:
        say(f"  none (rows tagged 'set by the dates' instead, across the {len(SCEN)} selections: {ndates})")
    thin_rows = [(s["name"], v, "thin" if st["thin"][0] == 0 else "mostly arXiv", flift(st["thin"][3]), st["thin"][1], st["thin"][2])
                 for s in SCEN for v, st in expected(s["sel"])["rows"]["half"] if st["thin"]]
    say("  Thin half-years that would have glowed (now a pill, no glow): "
        + ("; ".join(f"[{a}] {v} {w} {x} ({c} of {b})" for a, v, w, x, c, b in thin_rows) or "none"))
    pap = [r for r in raw if r["L"] == 1]
    ven = [r for r in pap if r["src"] != "arXiv"]
    say("  Why: the half-year denominators for papers are "
        + ", ".join(f"{p} {DEN[1][i]:,}" for i, p in enumerate(PERIODS))
        + f"; without arXiv they are " + ", ".join(f"{p} {sum(1 for r in ven if r['half'] == p):,}" for p in PERIODS)
        + ". A venue's papers fall on its proceedings dates, so its half-year shares say when it met, not what it carries.")

    # ------------------------------------------------------------------ F. self test
    say("")
    say("F. The page's own self test (atlasSelfTest), run in jsdom")
    stt = page["selftest"]
    eq(stt.get("ok"), True, "atlasSelfTest ok")
    say(f"  ok={stt.get('ok')}, {len(stt.get('steps', []))} steps, errors={stt.get('errors')}")
    for stp in stt.get("steps", []):
        say(f"    - {stp['did']}: {stp['saw'][:150]}")

# ------------------------------------------------------------------ E. numbers typed by hand into the page
say("")
say("E. Numbers typed by hand in src/page.html (reader-facing)")
src = (PAGE / "src" / "page.html").read_text()
body = re.sub(r"<style>.*?</style>", "", src, flags=re.S)
static = re.sub(r"<script>.*?</script>", "", body, flags=re.S)
static_txt = re.sub(r"<[^>]+>", " ", static)
hits = [m.group(0).strip() for m in re.finditer(r"[^\n<>]{0,30}\d[^\n<>]{0,30}", static_txt)]
say(f"  static text with digits: {hits}")
script = re.findall(r"<script>(.*?)</script>", src, flags=re.S)[-1]
pre_test = script.split("window.atlasSelfTest")[0]
lits = []
for m in re.finditer(r"'(?:[^'\\\n]|\\.)*'|`[^`]*`", pre_test):
    s_ = m.group(0)
    s_clean = re.sub(r"\$\{[^}]*\}", "", s_)
    if re.search(r"\d", s_clean) and re.search(r"[A-Za-z]{3,}", s_clean) and not re.search(r"wc-|\.wc|px|data-|#wc|M\d|var\(", s_clean):
        lits.append(s_clean[:100])
say(f"  string literals in the page script (before the self test) with a digit next to words: {lits}")
typed = [h for h in hits if not re.search(r"Proposal 03 of 9|H1 is January", h)]
check(not typed, "reader-facing numbers typed into the HTML", typed, [])

# ------------------------------------------------------------------ summary
say("")
say(f"SUMMARY: {STATS['checks']:,} checks, {STATS['mismatches']} mismatches")
for m in MISMATCH:
    say("  - " + m[:400])
print("\n".join(OUT))
