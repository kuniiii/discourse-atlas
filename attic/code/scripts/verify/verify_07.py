#!/usr/bin/env python3
"""Independent check of proposal 07 Reading With Receipts, written by its critic (who did not build it).

Recomputes from the source files in data/ (talks.jsonl, research.jsonl, news.jsonl, themes-*.json,
currents.json) every number the page shows, and compares it with proposals/07-reading-receipts/data.json
(what the page draws). It reads no number from data/derived/: layout.json is read only to compare the map's
point count and coordinates against, as the brief allows. It reuses only *method code* from scripts/common.py
that cannot be rewritten in a few lines (the talk title parser that strips speaker names, as verify_01 does).

What is checked:
  A. denominators (per lens and half-year, venue only, like for like, titled talks)
  B. the model's text is reproduced unchanged (segments rebuilt), every claim span occurs once, the numbers a
     span states are the numbers the receipt says it states
  C. every claim: counts, arXiv counts, venue shares, like-for-like shares, z, move, ranks, word searches,
     groupings, news counts, recomputed from raw; the verdict re-derived from the rules in notes.md
  D. every number in every margin note, receipt line and item-set label is one of the recomputed numbers
  E. the 14 trajectory labels and the share dots (with Wilson 95% intervals) per current
  F. per-current section counts, cited ids, key ids, map legend counts, the 127 mentions, cross-links
  G. all 4,907 item rows (id, lens, url, date, source, signal, theme, current, map point) and abstract snippets
  H. the tally, the lede, the panel and the foot
  I. numbers typed by hand into src/page.html; em dashes and emojis in the page's own copy
  J. an audit of every 'not as written' verdict: does the data contradict the words, or only fail to show a trend?

Run: .venv/bin/python scripts/verify/verify_07.py > proposals/07-reading-receipts/verify.txt

Changed after the review, to follow fixes made on purpose (30 Nov 2026, by the agent that applied the review; nothing
here hides a mismatch):
  - Verdict classes: the page now has five (holds, partly, unshown = "not shown like for like", not, cannot), as the
    review asked. CLS and combine follow build.py; the count rule follows "a count that is off moves a verdict one step
    down" and "counts right, share fell". Claim 4 is now a reading (cannot) and claim 6 "Grouping only" (cannot).
  - H: the legend tally the review expects (19, 5, 25, 6, 19) replaces the screenshot's (19, 6, 32, 17).
  - J: the audit now also checks that each audited verdict sits in the class the audit gives it.
  - C/D: the words claims print the presence bar ("1%"), so it is allowed there as it already was for themes_years.
  - F/G: the map was dropped from the page, so data.json item rows no longer carry map points; the map checks run only
    when they do.
  - I: the typed-by-hand line is computed from the page source instead of fixed text.
"""
import collections
import datetime as dt
import json
import math
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
PAGE = ROOT / "proposals/07-reading-receipts"
sys.path.insert(0, str(ROOT / "scripts"))
from common import EVENT_RE, feature_title_talk, norm_space, parse_talks  # noqa: E402  (method code only)

MISMATCH = []
CHECKS = [0]
NOTES = []


def check(name, got, want):
    """got = recomputed from data/, want = what data.json (the page) says"""
    CHECKS[0] += 1
    ok = got == want
    if not ok:
        MISMATCH.append(f"{name}: page/data.json {want!r}, recomputed {got!r}")
    return ok


def close(name, got, want, tol):
    CHECKS[0] += 1
    if want is None or got is None or abs(got - want) > tol:
        MISMATCH.append(f"{name}: page/data.json {want!r}, recomputed {got!r}")
        return False
    return True


def out(s=""):
    print(s)


D = json.load(open(PAGE / "data.json"))
HTML = open(PAGE / "src/page.html").read()

# ------------------------------------------------------------------ raw items
raw, order = {}, []
for f, lens in (("talks.jsonl", "talks"), ("research.jsonl", "research"), ("news.jsonl", "news")):
    for ln in open(ROOT / "data" / f):
        r = json.loads(ln)
        r["_lens"] = lens
        raw[r["id"]] = r
        order.append(r["id"])
LENS_IDS = {L: [i for i in order if raw[i]["_lens"] == L] for L in ("talks", "research", "news")}
N = {L: len(v) for L, v in LENS_IDS.items()}


def period(date):
    return f"{date[:4]}-H{1 if int(date[5:7]) <= 6 else 2}"


def year(i):
    return raw[i]["date"][:4]


def is_arxiv(i):
    return raw[i]["_lens"] == "research" and raw[i]["source"] == "arXiv cs.HC"


def is_venue(i):
    return raw[i]["_lens"] == "research" and raw[i]["source"] != "arXiv cs.HC"


PER = {i: period(raw[i]["date"]) for i in order}
DEN = {L: collections.Counter(PER[i] for i in LENS_IDS[L]) for L in LENS_IDS}
VDEN = collections.Counter(PER[i] for i in LENS_IDS["research"] if is_venue(i))
LFL = {"talks": collections.Counter(year(i) for i in LENS_IDS["talks"]),
       "venue": collections.Counter(year(i) for i in LENS_IDS["research"] if is_venue(i))}
YDEN_R = collections.Counter(year(i) for i in LENS_IDS["research"])

# themes and currents, from the model's files
THEMES = {}
for L in ("talks", "research", "news"):
    for k, t in enumerate(json.load(open(ROOT / "data" / f"themes-{L}.json"))["themes"]):
        THEMES[f"{L}:{k}"] = {"name": t["name"], "lens": L, "ids": list(t["ids"]), "count": t["count"]}
THEME_OF = {}
for k, t in THEMES.items():
    check(f"theme {k} count field = len(ids)", len(t["ids"]), t["count"])
    for i in t["ids"]:
        assert i not in THEME_OF, i
        THEME_OF[i] = k
CUR = json.load(open(ROOT / "data/currents.json"))
CURRENTS = CUR["currents"]
CUR_OF_THEME = {k: ci for ci, c in enumerate(CURRENTS) for k in c["themes"]}
CUR_OF = {i: CUR_OF_THEME.get(THEME_OF.get(i), -1) for i in order}
IN_CUR = [[i for i in order if CUR_OF[i] == ci] for ci in range(len(CURRENTS))]
OTHER = {k for k, t in THEMES.items() if t["name"] == "Other"}


def tcount(k, p=None, pred=None):
    return sum(1 for i in THEMES[k]["ids"] if (p is None or PER[i] == p) and (pred is None or pred(i)))


def two_prop(k1, n1, k2, n2):
    p1, p2 = k1 / n1, k2 / n2
    pp = (k1 + k2) / (n1 + n2)
    se = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2)) if 0 < pp < 1 else 0
    z = (p2 - p1) / se if se else 0.0
    return {"k1": k1, "n1": n1, "k2": k2, "n2": n2, "z": z, "move": "up" if z >= 2 else ("down" if z <= -2 else "flat")}


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0, c - h), min(1, c + h)]


def pc(k, n):
    return f"{100 * k / n:.1f}%"


def fmtint(x):
    return f"{x:,}"


def lfl_test(ids, side):
    if side == "talks":
        c = collections.Counter(year(i) for i in ids if raw[i]["_lens"] == "talks")
    else:
        c = collections.Counter(year(i) for i in ids if is_venue(i))
    return two_prop(c["2025"], LFL[side]["2025"], c["2026"], LFL[side]["2026"])


def cmp_test(name, mine, page):
    for f in ("k1", "n1", "k2", "n2", "move"):
        check(f"{name} {f}", mine[f], page[f])
    close(f"{name} z", mine["z"], page["z"], 0.006)


# speaker-free talk titles, as the page counts them (method code reused, see the docstring)
SEP = " -:|–—"
talk_ids = LENS_IDS["talks"]
parses = dict(zip(talk_ids, parse_talks([raw[i]["title"] for i in talk_ids])))


def counted_title(i):
    r = raw[i]
    p = parses[i]
    if p["speakers"] or p["org"]:
        return norm_space(EVENT_RE.sub(" ", p["talk_title"])).strip(SEP)
    return feature_title_talk(norm_space(EVENT_RE.sub(" ", r["title"])).strip(SEP))


TITLED = {i: counted_title(i) for i in talk_ids if (raw[i]["title"] or "").strip()}
TITLED_Y = collections.Counter(year(i) for i in TITLED)

# ================================================================== A. denominators
out("A. Denominators, recomputed from data/*.jsonl")
out(f"  items: talks {N['talks']:,}, research {N['research']:,}, news {N['news']:,}")
for L in ("talks", "research", "news"):
    out(f"  {L} per half-year: " + ", ".join(f"{p} {DEN[L][p]:,}" for p in sorted(DEN[L])))
out(f"  venue papers per half-year: " + ", ".join(f"{p} {VDEN[p]:,}" for p in sorted(VDEN)))
out(f"  like for like: talks 2025 {LFL['talks']['2025']}, 2026 {LFL['talks']['2026']}; venue 2025 {LFL['venue']['2025']}, 2026 {LFL['venue']['2026']}")
out(f"  titled talks: {len(TITLED):,} (2025 {TITLED_Y['2025']}, 2026 {TITLED_Y['2026']})")
M = D["meta"]
check("meta.n", [N["talks"], N["research"], N["news"]], M["n"])
check("meta.lfl_den", {"talks": [LFL["talks"]["2025"], LFL["talks"]["2026"]], "venue": [LFL["venue"]["2025"], LFL["venue"]["2026"]]}, M["lfl_den"])
VENUE_LABELS = {"CHI Conference on Human Factors in Computing Systems": "CHI",
                "Proceedings of the ACM on Human-Computer Interaction": "PACM HCI",
                "ACM Symposium on User Interface Software and Technology (UIST)": "UIST",
                "Designing Interactive Systems Conference": "DIS",
                "ACM International Conference on Intelligent User Interfaces (IUI)": "IUI",
                "Creativity and Cognition": "C&C", "arXiv cs.HC": "arXiv"}
check("meta.venues", sorted({VENUE_LABELS[raw[i]["source"]] for i in LENS_IDS["research"] if is_venue(i)}), M["venues"])
ax_dates = sorted(raw[i]["date"] for i in LENS_IDS["research"] if is_arxiv(i))
nw_dates = sorted(raw[i]["date"] for i in LENS_IDS["news"])
news_days = (dt.date.fromisoformat(nw_dates[-1]) - dt.date.fromisoformat(nw_dates[0])).days + 1
check("meta.arxiv_dates", [ax_dates[0], ax_dates[-1]], M["arxiv_dates"])
check("meta.news_dates", [nw_dates[0], nw_dates[-1]], M["news_dates"])
check("meta.news_days", news_days, M["news_days"])
check("meta.themes_n", len(THEMES), M["themes_n"])
check("meta.made", CUR["made"][:10], M["made"])
check("meta.model", CUR["meta"]["model"], M["model"])
out(f"  arXiv dated {ax_dates[0]} to {ax_dates[-1]}; news {nw_dates[0]} to {nw_dates[-1]} = {news_days} days inclusive")

# ================================================================== B. the text is unchanged
out()
out("B. The model's text, rebuilt from the page's segments, against data/currents.json")
ID_RE = re.compile(r"\b[TRN]\d+\b")


def flatten(segs, claims_seen):
    s = ""
    for g in segs:
        if g[0] == "t":
            s += g[1]
        elif g[0] == "m":
            s += g[1]
        else:
            claims_seen.append(g[1])
            s += flatten(g[2], claims_seen)
    return s


seen = []
check("reading text unchanged", CUR["reading"], flatten(D["reading"], seen))
for ci, c in enumerate(CURRENTS):
    pc_ = D["currents"][ci]
    check(f"current {ci + 1} name", c["name"], pc_["name"])
    check(f"current {ci + 1} line", c["line"], pc_["line"])
    check(f"current {ci + 1} trajectory label", c["trajectory"], pc_["trajectory"])
    for f in ("industry", "research", "gap", "trajectory_why"):
        check(f"current {ci + 1} {f} text unchanged", c[f], flatten(pc_["segs"][f], seen))
check("every claim is placed once in the text", sorted(seen), list(range(len(D["claims"]))))
out(f"  reading + 14 x 4 fields rebuilt; {len(seen)} claim spans placed, each once")
check("current names and questions carry no ids", sum(len(ID_RE.findall(c["line"] or "")) for c in CURRENTS), 0)

# mentions
refs = [(ci, f, m.group(0)) for ci, c in enumerate(CURRENTS) for f in ("line", "industry", "research", "gap", "trajectory_why")
        for m in ID_RE.finditer(c[f] or "")]
check("meta.refs", len(refs), M["refs"])
check("meta.refs_distinct", len({r[2] for r in refs}), M["refs_distinct"])
check("meta.refs_by_field", dict(collections.Counter(f for _, f, _ in refs)), M["refs_by_field"])
cross = [(ci, i) for ci, f, i in refs if CUR_OF.get(i, -1) != ci]
check("meta.refs_cross", len(cross), M["refs_cross"])
check("no ids in the opening reading", ID_RE.findall(CUR["reading"]), [])
missing = [i for _, _, i in refs if i not in raw]
check("every cited id exists in data/", missing, [])
for ci in range(len(CURRENTS)):
    cited = list(dict.fromkeys(i for c2, f, i in refs if c2 == ci))
    check(f"current {ci + 1} cited ids", cited, D["currents"][ci]["cited"])
out(f"  mentions: {len(refs)} ({len({r[2] for r in refs})} distinct), by field {dict(collections.Counter(f for _, f, _ in refs))}, "
    f"{len(cross)} grouped in another current: " + ", ".join(f"{i} in c{ci + 1} -> c{CUR_OF[i] + 1}" for ci, i in cross))

# claim spans and the numbers they state
FIELD = lambda w, f: CUR["reading"] if w == "reading" else CURRENTS[w][f]  # noqa: E731


def numbers_in(span):
    s = re.sub(r"\b\d{4}-H[12]\b", " ", span)
    return sorted(int(x.replace(",", "")) for x in re.findall(r"(?<![\w.])\d+(?:,\d{3})*(?!\d)", s))


for k, c in enumerate(D["claims"]):
    check(f"claim {k} span occurs once in its field", FIELD(c["where"], c["field"]).count(c["span"]), 1)

# ================================================================== C. every claim recomputed
out()
out("C. Every claim recomputed from data/ (the theme each phrase means is the builder's reading, taken from data.json)")
CLS = {"holds": "holds", "count_holds": "holds", "partly": "partly",
       "arxiv": "unshown", "more_talks": "unshown", "flat": "unshown",
       "fell": "not", "rose": "not", "counts_fell": "not", "counts_rose": "not", "count_off": "not", "not_largest": "not",
       "not_absent": "not", "not_most": "not", "not_present": "not",
       "title": "cannot", "grouping": "cannot", "no_baseline": "cannot", "peak": "cannot", "reading": "cannot"}
CLASSES = ("holds", "partly", "unshown", "not", "cannot")


def combine(reasons):
    classes = {CLS[r] for r in reasons}
    if len(set(reasons)) == 1:
        return reasons[0]
    if classes == {"holds"}:
        return "holds"
    if "holds" in classes or "partly" in classes:
        return "partly"
    if classes <= {"unshown", "not"}:
        pool = [r for r in reasons if CLS[r] == "not"] or reasons
        return collections.Counter(pool).most_common(1)[0][0]
    return "partly"


ALLOWED = collections.defaultdict(set)   # claim index -> number strings the recompute supports


def allow(k, *xs):
    for x in xs:
        ALLOWED[k].add(x)


def allow_pair(k, a, n):
    allow(k, fmtint(a), fmtint(n), pc(a, n))


def allow_z(k, z):
    for zz in (z, round(z, 2)):   # the page rounds z to 2 places, then prints 1
        allow(k, f"{zz:+.1f}".replace("+-", "-"), f"{zz:.1f}", f"{abs(zz):.1f}")


def word_rx(pat):
    return re.compile(r"(?<![a-z0-9])" + pat + r"(?![a-z0-9])", re.I)


AUDIT = []   # (k, span, kind, label, counts_ok, moves, my_read)
for k, c in enumerate(D["claims"]):
    kind, nums = c["kind"], c["nums"]
    tag = f"claim {k} [{kind}] \"{c['span'][:50]}\""
    reason = None
    counts_ok = None
    if kind == "count":
        lens = "talks" if nums["counts"][0]["theme"].startswith("talks") or (nums["counts"][0]["theme"] is None) else "research"
        lens = THEMES[[e for e in nums["counts"] if e["theme"]][0]["theme"]]["lens"]
        counts_ok = True
        stated = []
        for e in nums["counts"]:
            if e.get("total"):
                a = DEN[lens][e["period"]]
            else:
                a = tcount(e["theme"], e["period"])
            check(f"{tag} count {e['theme']} {e['period']}", a, e["actual"])
            allow_pair(k, a, DEN[lens][e["period"]])
            allow(k, fmtint(a))
            if isinstance(e["claimed"], int):
                stated.append(e["claimed"])
                allow(k, fmtint(e["claimed"]))
                counts_ok &= (a == e["claimed"])
            elif e.get("words") and str(e["claimed"]).startswith("at most"):
                counts_ok &= a <= 2
            else:
                counts_ok &= a == 0
        stated = [e["claimed"] for e in nums["counts"] if isinstance(e["claimed"], int) and not e.get("words")]
        if stated:
            check(f"{tag} numbers the span states = the numbers the receipt checks", sorted(set(numbers_in(c["span"]))), sorted(set(stated)))
        reasons = []
        for t in nums["tests"]:
            th = t["theme"]
            if lens == "talks":
                a_, b_ = t["periods"]
                mine = two_prop(tcount(th, a_), DEN["talks"][a_], tcount(th, b_), DEN["talks"][b_])
                cmp_test(f"{tag} share test {th}", mine, t)
                allow_pair(k, mine["k1"], mine["n1"]); allow_pair(k, mine["k2"], mine["n2"]); allow_z(k, mine["z"])
                allow(k, fmtint(DEN["talks"][a_]), fmtint(DEN["talks"][b_]))
            else:
                a_, b_ = t["venue_halves"]["periods"]
                later = [i for i in THEMES[th]["ids"] if PER[i] == b_]
                ax = sum(1 for i in later if is_arxiv(i))
                check(f"{tag} arXiv in later {th}", ax, t["arxiv_in_later"])
                check(f"{tag} later count {th}", len(later), t["later"])
                vh = two_prop(tcount(th, a_, is_venue), VDEN[a_], tcount(th, b_, is_venue), VDEN[b_])
                cmp_test(f"{tag} venue halves {th}", vh, t["venue_halves"])
                ll = lfl_test(THEMES[th]["ids"], "venue")
                cmp_test(f"{tag} like for like {th}", ll, t["like_for_like"])
                allow(k, fmtint(ax), fmtint(len(later)))
                allow_pair(k, vh["k1"], vh["n1"]); allow_pair(k, vh["k2"], vh["n2"])
                allow_pair(k, ll["k1"], ll["n1"]); allow_pair(k, ll["k2"], ll["n2"]); allow_z(k, ll["z"]); allow_z(k, vh["z"])
        if lens == "research" and nums["tests"]:
            allow(k, fmtint(sum(t["arxiv_in_later"] for t in nums["tests"])), fmtint(sum(t["later"] for t in nums["tests"])))
        allow(k, *[str(j) for j in range(1, 6)])   # theme numbers in multi-theme tables
        # the verdict, re-derived from the rules in notes.md
        span_move = {"Talks on review": "none"}.get(c["span"][:15])
        claim_moves = []
        for t in nums["tests"]:
            if lens == "talks":
                claim_moves.append(t["move"])
            else:
                claim_moves.append((t["like_for_like"]["move"], t["arxiv_in_later"] >= 0.5 * t["later"]))
        AUDIT.append((k, counts_ok, claim_moves))
        # the 'n' of november talks (53), the venue-mix line and the arXiv start date are allowed below
        mixA = collections.Counter(VENUE_LABELS[raw[i]["source"]] for i in LENS_IDS["research"] if is_venue(i))
        for p in PER.values():
            pass
        for p in ("2025-H1", "2025-H2", "2026-H1", "2026-H2"):
            vc = collections.Counter(VENUE_LABELS[raw[i]["source"]] for i in LENS_IDS["research"] if is_venue(i) and PER[i] == p)
            if vc:
                v, n_ = vc.most_common(1)[0]
                allow(k, fmtint(n_), fmtint(sum(vc.values())))
        allow(k, fmtint(DEN["talks"]["2026-H2"]), fmtint(DEN["talks"]["2025-H1"]), fmtint(DEN["talks"]["2026-H1"]),
              f"{100 / DEN['talks']['2026-H2']:.0f}", "6")
        # set labels: theme count per half-year, and arXiv among them
        for t in {e["theme"] for e in nums["counts"] if e["theme"]}:
            for p in ("2025-H1", "2025-H2", "2026-H1", "2026-H2"):
                allow(k, fmtint(tcount(t, p)), fmtint(tcount(t, p, is_arxiv)))
    elif kind == "news":
        for e in nums["themes"]:
            a = len(THEMES[e["theme"]]["ids"])
            check(f"{tag} news count {e['theme']}", a, e["actual"])
            allow(k, fmtint(a), fmtint(e["claimed"]))
        tot = sum(len(THEMES[e["theme"]]["ids"]) for e in nums["themes"])
        allow_pair(k, tot, N["news"])
        check(f"{tag} news total", N["news"], nums["news_total"])
        check(f"{tag} numbers the span states", numbers_in(c["span"]), sorted(e["claimed"] for e in nums["themes"]))
        counts_ok = all(len(THEMES[e["theme"]]["ids"]) == e["claimed"] for e in nums["themes"])
        allow(k, str(news_days), "31", "30", *[str(j) for j in range(1, 6)])
    elif kind == "grouping":
        ci, lens = c["where"], nums["lens"]
        kk = sum(1 for i in IN_CUR[ci] if raw[i]["_lens"] == lens)
        check(f"{tag} {lens} in current {ci + 1}", kk, nums["in_current"])
        check(f"{tag} lens total", N[lens], nums["lens_total"])
        cited = list(dict.fromkeys(i for f in ("industry", "research") for i in ID_RE.findall(CURRENTS[ci][f]) if raw[i]["_lens"] == lens))
        check(f"{tag} cited from that lens", cited, nums["cited_elsewhere"])
        allow(k, "0", fmtint(N[lens]), str(len(cited)), *[str(CUR_OF[i] + 1) for i in cited])
    elif kind == "title_number":
        i = nums["id"]
        check(f"{tag} id exists", i in raw, True)
        check(f"{tag} the title carries the number", nums["say"] in raw[i]["title"], True)
        allow(k, *re.findall(r"\d[\d,]*%?\+?", nums["say"]))
        for x in re.findall(r"\d[\d,]*%?", nums["say"]):
            allow(k, x)
    elif kind == "title_search":
        rx = re.compile(r"(?<![a-z0-9])" + nums["pattern"] + r"(?![a-z0-9])", re.I)
        hits = [i for i in TITLED if rx.search(raw[i]["title"])]
        check(f"{tag} hits", hits, nums["hits"])
        check(f"{tag} titles searched", len(TITLED), nums["searched"])
        allow(k, fmtint(len(TITLED)), str(len(hits)), "40")
    elif kind == "absent_search":
        rx = re.compile(r"(?<![a-z])" + nums["pattern"], re.I)
        if nums["lens"] == "talks":
            pool = list(TITLED)
            hits = [i for i in pool if rx.search(TITLED[i])]
            rawhits = [i for i in pool if rx.search(raw[i]["title"])]
            out(f"  {tag}: speaker-free titles {len(hits)}, full raw titles {len(rawhits)}: {rawhits}")
        else:
            pool = LENS_IDS["research"]
            hits = [i for i in pool if rx.search(raw[i]["title"] or "") or rx.search(raw[i]["text"] or "")]
        check(f"{tag} hits", len(hits), nums["hits"])
        check(f"{tag} pool", len(pool), nums["pool"])
        check(f"{tag} hit ids", sorted(hits), sorted(nums["ids"]))
        allow_pair(k, len(hits), len(pool))
        allow(k, "1", "100", "700")
    elif kind == "rank":
        t = next(x for x in THEMES if THEMES[x]["name"] in json.dumps(c["sets"][0]["label"])) if False else None
        # the theme is the first set's label prefix or the set itself: recover it from the set's ids
        ids0 = set(c["sets"][0]["ids"])
        t = THEME_OF[next(iter(ids0))]
        lens = THEMES[t]["lens"]
        named = [x for x in THEMES if THEMES[x]["lens"] == lens and x not in OTHER]
        size = lambda x, p=None: tcount(x, p)  # noqa: E731
        r_all = 1 + sum(1 for x in named if size(x) > size(t))
        ties = [x for x in named if x != t and size(x) == size(t)]
        check(f"{tag} rank overall", r_all, nums["rank_overall"])
        check(f"{tag} of named themes", len(named), nums["of"])
        allow(k, fmtint(size(t)), fmtint(N[lens]), pc(size(t), N[lens]), str(len(named)))
        for x in named:
            allow(k, fmtint(size(x)))
        o = [x for x in OTHER if THEMES[x]["lens"] == lens][0]
        allow(k, fmtint(size(o)))
        if "rank_in_period" in nums:
            p = nums["count"]["period"]
            r_p = 1 + sum(1 for x in named if size(x, p) > size(t, p))
            check(f"{tag} rank in {p}", r_p, nums["rank_in_period"])
            for x in named:
                allow(k, fmtint(size(x, p)))
            allow(k, fmtint(tcount(t, p, is_arxiv)))
        if "count" in nums:
            check(f"{tag} count", size(t, nums["count"]["period"]), nums["count"]["actual"])
            counts_ok = size(t, nums["count"]["period"]) == nums["count"]["claimed"]
        if "current_rank" in nums:
            byc = sorted(range(len(CURRENTS)), key=lambda ci: -sum(1 for i in IN_CUR[ci] if raw[i]["_lens"] == "research"))
            rc = 1 + sum(1 for ci in range(len(CURRENTS)) if sum(1 for i in IN_CUR[ci] if raw[i]["_lens"] == "research")
                         > sum(1 for i in IN_CUR[c["where"]] if raw[i]["_lens"] == "research"))
            check(f"{tag} current rank", rc, nums["current_rank"])
            for ci in range(len(CURRENTS)):
                allow(k, fmtint(sum(1 for i in IN_CUR[ci] if raw[i]["_lens"] == "research")), str(ci + 1))
        if ties:
            out(f"  {tag}: tie in size with {ties}")
    elif kind == "most_none":
        p = "2026-H2"
        tt = [x for x in THEMES if THEMES[x]["lens"] == "talks"]
        few = [x for x in tt if tcount(x, p) <= 2]
        check(f"{tag} themes with 2 or fewer", len(few), nums["few"])
        check(f"{tag} talk themes", len(tt), nums["themes"])
        dist = collections.Counter(tcount(x, p) for x in tt)
        check(f"{tag} distribution", {str(a): b for a, b in sorted(dist.items())}, {str(a): b for a, b in nums["distribution"].items()})
        allow(k, str(len(few)), str(len(tt)), "2", "1", fmtint(DEN["talks"][p]), *[str(a) for a in dist], *[str(b) for b in dist.values()], "2026")
    elif kind == "words":
        reasons = []
        for e in nums["words"]:
            rx = word_rx(e["pattern"])
            hits = [i for i in TITLED if rx.search(TITLED[i])]
            raw_hits = [i for i in TITLED if rx.search(raw[i]["title"])]
            mine = two_prop(sum(1 for i in hits if year(i) == "2025"), TITLED_Y["2025"], sum(1 for i in hits if year(i) == "2026"), TITLED_Y["2026"])
            cmp_test(f"{tag} word {e['word']}", mine, e)
            allow_pair(k, mine["k1"], mine["n1"]); allow_pair(k, mine["k2"], mine["n2"]); allow_z(k, mine["z"])
            only_raw = [i for i in raw_hits if i not in hits]
            if only_raw:
                out(f"  {tag}: '{e['word']}' also in {len(only_raw)} full titles only in the speaker/org part, rightly left out: "
                    + "; ".join(f"{i} \"{raw[i]['title'][:70]}\"" for i in only_raw[:4]) + (" ..." if len(only_raw) > 4 else ""))
            st = next(s for s in c["sets"] if s["label"].startswith(f"Talk titles with “{e['word']}”"))
            check(f"{tag} set ids for {e['word']}", sorted(st["ids"]), sorted(hits))
        allow(k, f"{M['present_share']:.0%}" if "present_share" in M else "1%")   # the presence bar the receipt prints
    elif kind == "themes_years":
        T25 = T26 = A26 = 0
        for e in nums["themes"]:
            t = e["theme"]
            ll = lfl_test(THEMES[t]["ids"], "venue")
            cmp_test(f"{tag} like for like {t}", ll, e["like_for_like"])
            a25 = sum(1 for i in THEMES[t]["ids"] if year(i) == "2025")
            a26 = sum(1 for i in THEMES[t]["ids"] if year(i) == "2026")
            x26 = sum(1 for i in THEMES[t]["ids"] if year(i) == "2026" and is_arxiv(i))
            check(f"{tag} all 2025 {t}", a25, e["all_2025"]); check(f"{tag} all 2026 {t}", a26, e["all_2026"]); check(f"{tag} arXiv 2026 {t}", x26, e["arxiv_2026"])
            T25 += a25; T26 += a26; A26 += x26
            allow_pair(k, ll["k1"], ll["n1"]); allow_pair(k, ll["k2"], ll["n2"]); allow_z(k, ll["z"]); allow(k, fmtint(x26))
        allow(k, pc(T25, YDEN_R["2025"]), pc(T26, YDEN_R["2026"]), fmtint(A26), fmtint(T26), str(len(nums["themes"])), "6", "2", "1", "1%")
        moves = collections.Counter(e["like_for_like"]["move"] for e in nums["themes"])
        allow(k, str(moves["flat"]), str(moves["up"]), str(moves["down"]), "0")
        out(f"  {tag}: 5 themes with arXiv {pc(T25, YDEN_R['2025'])} of all papers 2025 -> {pc(T26, YDEN_R['2026'])} 2026; {A26} of {T26} are arXiv"
            if len(nums["themes"]) == 5 else f"  {tag}: venue 2025 shares " + ", ".join(pc(e['like_for_like']['k1'], e['like_for_like']['n1']) for e in nums["themes"]))
    elif kind == "current_years":
        ci = nums["current"]
        for side, page_t in nums["tests"].items():
            mine = lfl_test(IN_CUR[ci], side)
            cmp_test(f"{tag} {side}", mine, page_t)
            allow_pair(k, mine["k1"], mine["n1"]); allow_pair(k, mine["k2"], mine["n2"]); allow_z(k, mine["z"])
        allow(k, str(ci + 1), fmtint(sum(1 for i in IN_CUR[ci] if raw[i]["_lens"] == "talks")),
              fmtint(sum(1 for i in IN_CUR[ci] if is_venue(i))))
    elif kind == "news_voices":
        tot = 0
        for e in nums["themes"]:
            a = len(THEMES[e["theme"]]["ids"])
            check(f"{tag} {e['words']}", a, e["count"])
            tot += a
            allow(k, fmtint(a))
        check(f"{tag} total", tot, nums["total"])
        allow_pair(k, tot, N["news"])
        allow(k, str(news_days), "31", "30", "2026")
    elif kind == "voices_grouping":
        for e in nums["voices"]:
            ci = CUR_OF_THEME[e["theme"]]
            check(f"{tag} {e['words']} current", ci, e["current"])
            tk = sum(1 for i in IN_CUR[ci] if raw[i]["_lens"] == "talks")
            rk = sum(1 for i in IN_CUR[ci] if raw[i]["_lens"] == "research")
            check(f"{tag} {e['words']} talks", tk, e["talks"]); check(f"{tag} {e['words']} papers", rk, e["papers"])
            allow(k, str(ci + 1), fmtint(tk), fmtint(rk), "100")
        allow(k, "0", "3", "4", "1", "5", "6")
    elif kind == "sampling":
        ax = sum(1 for i in LENS_IDS["research"] if PER[i] == "2026-H2" and is_arxiv(i))
        check(f"{tag} talks by half-year", {p: DEN["talks"][p] for p in DEN["talks"]}, nums["talks_by_period"])
        check(f"{tag} research 2026-H2", DEN["research"]["2026-H2"], nums["research_2026H2"])
        check(f"{tag} arXiv 2026-H2", ax, nums["arxiv_2026H2"])
        check(f"{tag} news days", news_days, nums["news_days"])
        allow(k, *[fmtint(v) for v in DEN["talks"].values()], fmtint(ax), fmtint(DEN["research"]["2026-H2"]), pc(ax, DEN["research"]["2026-H2"]),
              str(news_days), "2", "27", "31", "30", "70", "90")
    if counts_ok is not None and kind != "count":
        AUDIT.append((k, counts_ok, None))
out(f"  {len(D['claims'])} claims recomputed")

# --------------------------------------------------- the verdicts, re-derived from the rules stated in notes.md
out()
out("C2. Verdicts re-derived from the rules stated in notes.md and the foot")


def verdict(c):
    kind, nums = c["kind"], c["nums"]
    if kind == "count":
        lens = THEMES[[e for e in nums["counts"] if e["theme"]][0]["theme"]]["lens"]
        spanmove = None
        for C in CLAIM_MOVES:
            if c["span"].startswith(C[0]):
                spanmove = C[1]
        rs = []
        if spanmove == "none":
            rs = ["holds"]
        else:
            for t in nums["tests"]:
                if lens == "talks":
                    mv = t["move"]
                    if spanmove in ("up", "peak"):
                        rs.append("holds" if mv == "up" else ("fell" if mv == "down" else "more_talks"))
                    else:
                        rs.append("holds" if mv == "flat" else ("fell" if mv == "down" else "rose"))
                else:
                    mv = t["like_for_like"]["move"]
                    if spanmove == "up":
                        rs.append("holds" if mv == "up" else ("arxiv" if t["arxiv_in_later"] >= 0.5 * t["later"] else ("fell" if mv == "down" else "flat")))
                    else:
                        rs.append("holds" if mv == "flat" else ("fell" if mv == "down" else "rose"))
        r = combine(rs)
        ok = all((e["actual"] == e["claimed"]) if isinstance(e["claimed"], int) else (e["actual"] <= 2) for e in nums["counts"])
        if ok:
            r = {"fell": "counts_fell", "rose": "counts_rose"}.get(r, r)
        else:
            r = "partly" if CLS[r] == "holds" else ("count_off" if CLS[r] == "unshown" else r)
        return r
    return None


# the move each count claim's words state, read by the critic from the words themselves
CLAIM_MOVES = [("Talks on review", "none"), ("Research on agent oversight", "up"), ("Talks on evals held steady", "flat"),
               ("Research on evals and on simulated", "up"), ("Vertical-AI talks peaked", "peak"), ("Research on reliance", "up"),
               ("accessibility research stayed", "flat"), ("Sycophancy", "up"), ("Friction papers", "up"), ("Education papers reached", "up"),
               ("Talks rose from 41", "up"), ("research stayed flat", "flat"), ("Research on intent", "up"), ("The UX and MCP", "peak"),
               ("Research on situated", "up"), ("group work rose", "up"), ("voice talks held", "flat"), ("Generative-media talks were flat", "flat"),
               ("Context and retrieval", "up"), ("Research on grounded", "up"), ("Care papers rose", "up"), ("Security talks tripled", "up"),
               ("Self-improvement talks", "up"), ("Open-model talks", "up"), ("tokenomics talks", "up")]
for k, c in enumerate(D["claims"]):
    v = verdict(c)
    if v is not None:
        check(f"claim {k} verdict by the stated rules", v, c["reason"])
    check(f"claim {k} class follows reason", CLS[c["reason"]], c["cls"])
out("  count claims: verdicts re-derived; other kinds: inputs recomputed above (see the audit in J for fairness)")

# ================================================================== D. every number in the notes, lines and set labels
out()
out("D. Every number shown in a margin note, receipt line or item-set label, against the recomputed numbers")
NUM_RE = re.compile(r"(?<![\w.])[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?")
names = sorted({t["name"] for t in THEMES.values()} | {c["name"] for c in CURRENTS}, key=len, reverse=True)


def strip_known(s):
    s = re.sub(r"\b20\d\d-H[12]\b", " ", s)
    s = re.sub(r"\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) 20\d\d\b", " ", s)
    s = re.sub(r"\bCODE 20\d\d\b", " ", s)
    for nm in names:
        s = s.replace(nm, " ")
    s = re.sub(r"\b20(25|26)\b", " ", s)
    s = re.sub(r"\b[TRN]\d+\b", " ", s)
    s = re.sub(r"current \d+", " ", s)   # current numbers are checked by the voices/grouping checks
    s = re.sub(r"^\d+\. |(?<=\[)\d+|\bTheme \d+\b", " ", s)
    s = re.sub(r"“[^”]*”", " ", s)        # quoted titles and search words
    return s


def walk(o):
    if isinstance(o, str):
        return [o]
    if isinstance(o, dict):
        return [x for v in o.values() for x in walk(v)]
    if isinstance(o, list):
        return [x for v in o for x in walk(v)]
    return []


unexplained = []
nshown = 0
for k, c in enumerate(D["claims"]):
    texts = [c["short"]] + walk(c["lines"]) + [s["label"] for s in c["sets"]]
    for tx in texts:
        for tok in NUM_RE.findall(strip_known(tx)):
            tok = tok.lstrip("+")
            nshown += 1
            ok = tok in ALLOWED[k] or tok.lstrip("-") in ALLOWED[k]
            CHECKS[0] += 1
            if not ok:
                unexplained.append((k, tok, tx[:110]))
out(f"  {nshown} numbers read from notes, receipts and set labels")
hand = [u for u in unexplained if u[1] == "700"]
for k, tok, tx in unexplained:
    if tok == "700":
        continue
    MISMATCH.append(f"claim {k}: number {tok} in \"{tx}\" is not among the recomputed numbers")
if hand:
    out(f"  '700' (abstracts stop at 700 characters) appears in {len(hand)} receipt lines: typed into build.py, not computed")
# the set ids: every set's ids exist, and theme sets equal the theme's items in that half-year
nsets = 0
for k, c in enumerate(D["claims"]):
    for s in c["sets"]:
        nsets += 1
        check(f"claim {k} set '{s['label'][:40]}' ids exist", all(i in raw for i in s["ids"]), True)
        check(f"claim {k} set '{s['label'][:40]}' no duplicates", len(set(s["ids"])), len(s["ids"]))
        m = re.match(r"^(?:Theme \d+, )?(20\d\d-H[12]|November): ([\d,]+) (?:talks?|papers?)", s["label"])
        if m and c["kind"] == "count":
            p = "2026-H2" if m.group(1) == "November" else m.group(1)
            th = THEME_OF[s["ids"][0]] if s["ids"] else None
            if th:
                want = sorted(i for i in THEMES[th]["ids"] if PER[i] == p)
                check(f"claim {k} set '{s['label'][:40]}' = theme items in {p}", sorted(s["ids"]), want)
                check(f"claim {k} set '{s['label'][:40]}' count in label", int(m.group(2).replace(",", "")), len(want))
out(f"  {nsets} item sets: ids exist, no duplicates; theme sets equal the theme's items in the half-year")

# ================================================================== E. labels and dots
out()
out("E. The 14 trajectory labels and the share dots, recomputed (like for like, 2025 against 2026)")
label_reason = []
for ci, c in enumerate(CURRENTS):
    pc_ = D["currents"][ci]
    L = pc_["label"]
    tests = {}
    if any(raw[i]["_lens"] == "talks" for i in IN_CUR[ci]):
        tests["talks"] = lfl_test(IN_CUR[ci], "talks")
    if any(raw[i]["_lens"] == "research" for i in IN_CUR[ci]):
        tests["venue"] = lfl_test(IN_CUR[ci], "venue")
    check(f"current {ci + 1} sides tested", sorted(tests), sorted(L["tests"]))
    for side, t in tests.items():
        cmp_test(f"current {ci + 1} label {side}", t, L["tests"][side])
        dd = pc_["dots"][side]
        for f in ("k1", "n1", "k2", "n2", "move"):
            check(f"current {ci + 1} dots {side} {f}", t[f], dd[f])
        w1, w2 = wilson(t["k1"], t["n1"]), wilson(t["k2"], t["n2"])
        for a_, b_ in zip(w1 + w2, dd["ci1"] + dd["ci2"]):
            close(f"current {ci + 1} dots {side} Wilson interval", a_, b_, 0.00006)
    ups = sum(t["move"] == "up" for t in tests.values())
    downs = sum(t["move"] == "down" for t in tests.values())
    lab = c["trajectory"]
    if lab == "rising":
        r = "holds" if ups and not downs else ("partly" if ups else ("fell" if downs else "flat"))
    elif lab == "steady":
        r = "holds" if not ups and not downs else ("rose" if ups and not downs else ("fell" if downs and not ups else "partly"))
    else:
        r = "peak"
    check(f"current {ci + 1} label verdict", r, L["reason"])
    label_reason.append(r)
    out(f"  {ci + 1:2}. {c['name'][:44]:44} {lab:8} -> {r:6}  " + "; ".join(
        f"{s} {pc(t['k1'], t['n1'])} ({t['k1']} of {t['n1']}) to {pc(t['k2'], t['n2'])} ({t['k2']} of {t['n2']}), z {t['z']:+.2f}" for s, t in tests.items()))
lt = collections.Counter((c["trajectory"], CLS[r]) for c, r in zip(CURRENTS, label_reason))
check("label tally", sorted([a, b, n] for (a, b), n in lt.items()), sorted([x["label"], x["cls"], x["n"]] for x in D["label_tally"]))

# ================================================================== F. per-current counts, key ids, map legend
out()
out("F. Section heads, key items and the map legend, per current")
for ci, c in enumerate(CURRENTS):
    pc_ = D["currents"][ci]
    cnt = [sum(1 for i in IN_CUR[ci] if raw[i]["_lens"] == L) for L in ("talks", "research", "news")]
    check(f"current {ci + 1} counts", cnt, pc_["counts"])
    check(f"current {ci + 1} counts = currents.json counts", cnt, [c["counts"].get(L, 0) for L in ("talks", "research", "news")])
    check(f"current {ci + 1} key ids", c["key_ids"], pc_["key"])
    for kk in c["key"]:
        check(f"current {ci + 1} key {kk['id']} url", raw[kk["id"]]["url"], kk["url"])
    themes_page = [D["themes"][x][0] for x in pc_["themes"]]
    check(f"current {ci + 1} themes", c["themes"], themes_page)
out("  counts, key ids and themes per current match; key item urls match data/*.jsonl")
LAYOUT = json.load(open(ROOT / "data/derived/layout.json"))["points"]
HAS_MAP = len(D["items"][0]) > 10     # item rows carry map points only while the page draws a map
placed_cur = []
for ci in range(len(CURRENTS)):
    pl = sum(1 for i in IN_CUR[ci] if i in LAYOUT)
    placed_cur.append(pl)
    cited = D["currents"][ci]["cited"]
    keyonly = [x for x in D["currents"][ci]["key"] if x not in set(cited)]
    out(f"  c{ci + 1:<2} section head: {sum(D['currents'][ci]['counts']):,} items ({', '.join(map(str, D['currents'][ci]['counts']))}); "
        + (f"map legend: this current's {pl} placed, " if HAS_MAP else "panel: ") + f"cited {len(cited)}, key {len(keyonly)} more")
if HAS_MAP:
    check("meta.placed (against layout.json)", len(LAYOUT), M["placed"])
    check("meta.unplaced", len(order) - len(LAYOUT), M["unplaced"])
    # the page's map legend counts for a current come from the item rows; check them against layout.json membership
    for ci in range(len(CURRENTS)):
        page_pl = sum(1 for r in D["items"] if r[9] == ci and r[10] >= 0)
        check(f"current {ci + 1} placed items on the map", placed_cur[ci], page_pl)
else:
    out("  the page draws no map (dropped after the review): item rows carry no map points")
rows = {r[0]: r for r in D["items"]}

# ================================================================== G. item rows
out()
out("G. All item rows in data.json against data/*.jsonl")
check("item rows", len(D["items"]), len(order))
NEWSLETTERS = {"Simon Willison": "Simon Willison", "Latent Space": "Latent Space", "Interconnects (Nathan Lambert)": "Interconnects",
               "Import AI (Jack Clark)": "Import AI", "AINews (smol.ai): daily recap of AI X, Reddit, Discord": "AINews",
               "One Useful Thing (Ethan Mollick)": "One Useful Thing"}
HN_POINTS = re.compile(r"\s*\((\d+) points?\)\s*$")
bad_rows = collections.Counter()
title_not_in = []
theme_keys_page = [t[0] for t in D["themes"]]
for r in D["items"]:
    i, l, title, url, date, src, sig, kind, th, cur, *xy = r
    s = raw.get(i)
    if s is None:
        bad_rows["unknown id"] += 1
        continue
    L = s["_lens"]
    if ["talks", "research", "news"][l] != L: bad_rows["lens"] += 1
    if url != s["url"]: bad_rows["url"] += 1
    if date != s["date"]: bad_rows["date"] += 1
    if L == "talks":
        lab = s["source"].replace("AI Engineer ", "", 1); want_sig = s.get("views")
    elif L == "research":
        lab = VENUE_LABELS[s["source"]]; want_sig = s.get("cites")
    else:
        if s["source"] == "Hacker News":
            lab = "HN"; m = HN_POINTS.search(s["title"] or ""); want_sig = int(m.group(1)) if m else None
        elif s["source"] in NEWSLETTERS:
            lab = NEWSLETTERS[s["source"]]; want_sig = None
        else:
            lab = None; want_sig = None
    if lab is not None and src != lab: bad_rows["source"] += 1
    if lab is None and not src.startswith("Bluesky: "): bad_rows["source"] += 1
    if sig != want_sig: bad_rows["signal"] += 1
    want_kind = "a" if is_arxiv(i) else ("v" if is_venue(i) else "")
    if kind != want_kind: bad_rows["kind"] += 1
    want_th = THEME_OF.get(i)
    if (theme_keys_page[th] if th >= 0 else None) != want_th: bad_rows["theme"] += 1
    if cur != CUR_OF[i]: bad_rows["current"] += 1
    if xy:
        if i in LAYOUT:
            if xy != [round(LAYOUT[i][0] * 1000), round(LAYOUT[i][1] * 1000)]: bad_rows["map point"] += 1
        elif xy != [-1, -1]: bad_rows["map point"] += 1
    hay = norm_space((s["title"] or "") + " " + (s["text"] or ""))
    if norm_space(title) not in hay and title != "(untitled)":
        title_not_in.append(i)
for f, n in bad_rows.items():
    MISMATCH.append(f"item rows: {n} rows differ in {f}")
CHECKS[0] += len(D["items"]) * 10
out(f"  {len(D['items']):,} rows: id, lens, url, date, source label, signal, kind, theme, current" + (", map point; " if HAS_MAP else "; ")
    + f"{sum(bad_rows.values())} differences")
out(f"  shown title not found verbatim in the raw title or text: {len(title_not_in)} rows {title_not_in[:6]}")
check("themes list in data.json", sorted(theme_keys_page), sorted(THEMES))
for t in D["themes"]:
    check(f"theme {t[0]} name", THEMES[t[0]]["name"], t[1])
    check(f"theme {t[0]} current", CUR_OF_THEME.get(t[0], -1), t[3])
# snippets
bad_snip = 0
for i, s in D["snips"].items():
    a = (raw[i]["text"] or "").strip()
    body = s[:-2] if s.endswith(" …") else s
    CHECKS[0] += 1
    if not a.startswith(body):
        bad_snip += 1
        MISMATCH.append(f"snippet {i} is not the start of its abstract")
out(f"  {len(D['snips'])} abstract snippets are the start of their abstract in research.jsonl ({bad_snip} not); "
    f"{sum(1 for s in D['snips'].values() if s.endswith(' …'))} end with an ellipsis")
ab_len = collections.Counter(len(raw[i]["text"]) for i in LENS_IDS["research"] if raw[i]["text"])
out(f"  abstracts at exactly 700 characters: {ab_len[700]:,} of {sum(ab_len.values()):,}; longest {max(ab_len)}")
if "abstract_cap" in M:
    check("meta.abstract_cap (the longest abstract)", max(ab_len), M["abstract_cap"])
    check("meta.abstract_cap_n", ab_len[max(ab_len)], M["abstract_cap_n"])
    check("meta.abstracts_n", sum(ab_len.values()), M["abstracts_n"])
if "ci_level" in M:
    check("meta.ci_level (from the Wilson z 1.96)", round(100 * math.erf(1.96 / math.sqrt(2))), M["ci_level"])
# all urls in data.json are the raw ones (items, key)
urls_ok = sum(1 for r in D["items"] if raw[r[0]]["url"] == r[3])
out(f"  urls equal to data/*.jsonl: {urls_ok:,} of {len(D['items']):,}")

# ================================================================== H. tally, lede, panel, foot
out()
out("H. Tally, lede, panel and foot")
tally = collections.Counter(c["cls"] for c in D["claims"])
check("tally", {k: tally.get(k, 0) for k in CLASSES}, D["tally"])
per = collections.Counter(c["cls"] for c in D["claims"]) + collections.Counter(CLS[r] for r in label_reason)
out(f"  claims: {dict(tally)}; claims + labels (the legend chips): holds {per['holds']}, partly {per['partly']}, "
    f"not shown {per['unshown']}, not as written {per['not']}, cannot {per['cannot']} = {sum(per.values())}")
check("legend chips the review expects (19, 5, 25, 6, 19)", [per[k] for k in CLASSES], [19, 5, 25, 6, 19])
check("lede: 60 claims", len(D["claims"]), sum(D["tally"].values()))
check("panel: 1 label holds", sum(1 for r in label_reason if r == "holds"), sum(1 for c in D["currents"] if c["label"]["cls"] == "holds"))
kinds = collections.Counter(c["kind"] for c in D["claims"])
check("meta.claims_by_kind", dict(kinds), M["claims_by_kind"])
broader = sum(kinds[x] for x in ("words", "themes_years", "current_years", "news_voices", "voices_grouping", "sampling", "most_none"))
out(f"  foot, claims by kind: {kinds['count']} counts, {kinds['news']} news, {kinds['title_number'] + kinds['title_search']} from titles, "
    f"{kinds['grouping']} grouping, {kinds['absent_search']} word searches, {kinds['rank']} rankings, {broader} broader")
check("notes.md kinds (25, 6, 7, 8, 2, 3, 9)", [kinds["count"], kinds["news"], kinds["title_number"] + kinds["title_search"], kinds["grouping"],
                                              kinds["absent_search"], kinds["rank"], broader], [25, 6, 7, 8, 2, 3, 9])
reading_claims = sum(1 for c in D["claims"] if c["where"] == "reading")
out(f"  panel at rest: 'Cites no items (the {len(CURRENTS)} currents cite {M['refs_distinct']}). {reading_claims} claims checked here.'")
# label summary in the panel at rest
summ = collections.defaultdict(collections.Counter)
for c, r in zip(CURRENTS, label_reason):
    summ[c["trajectory"]][r] += 1
out("  panel label summary: " + "; ".join(f"{a} {sum(b.values())}: " + ", ".join(f"{x} {n}" for x, n in b.items()) for a, b in summ.items()))
# news line per current
for ci in range(len(CURRENTS)):
    nw = D["currents"][ci]["counts"][2]
    CHECKS[0] += 1
out("  panel news line per current: " + ", ".join(f"c{ci + 1} {D['currents'][ci]['counts'][2]} of {N['news']} ({pc(D['currents'][ci]['counts'][2], N['news'])})"
                                             for ci in range(len(CURRENTS)) if D["currents"][ci]["counts"][2]))

# ================================================================== I. numbers typed by hand into the page, dashes, emojis
out()
out("I. Numbers typed by hand into src/page.html (visible copy only), em dashes and emojis")
body = HTML
style_end = body.index("</style>")
markup = body[style_end:body.index("<script>")]
script = body[body.rindex("<script>"):]
script = script[:script.index("/* ---------------- self test")]
# visible copy: HTML text between tags, and prose inside the script (lines with words around a number)
hits = []
for m in re.finditer(r">([^<>{}]*\d[^<>{}]*)<", markup):
    hits.append(("markup", norm_space(m.group(1))))
for ln in script.split("\n"):
    t = re.sub(r"\$\{[^}]*\}", "#", ln).replace("\\u2019", "'")
    segs = re.findall(r"`([^`]*)`", t) + re.findall(r"'([^'\n]*)'", re.sub(r"`[^`]*`", "", t))
    for sg in segs:
        if sg.count(" ") >= 2 and re.search(r"\d", sg) and re.search(r"[a-z]{3,} [a-z]{2,}", sg):
            hits.append(("script", norm_space(sg)[:150]))
seen_v = set()
for where, s_ in hits:
    if s_ in seen_v or "rotate(" in s_ or "min-width" in s_:
        continue
    seen_v.add(s_)
    out(f"  {where}: {s_}")
typed = []
if re.search(r"\b700 characters", script):
    typed.append("'700 characters'")
if re.search(r"(?<![\w{$])95%", script):
    typed.append("'95%'")
if re.search(r"\bT729\b", script):
    typed.append("'T729' as an example id")
out("  typed by hand and shown: " + "; ".join(typed + ["'02' and '07 of 9' as proposal numbers", "'90 days' quoting the model's text"]))
dash = [ln for ln in HTML.split("\n") if "—" in ln or "–" in ln]
out(f"  em or en dashes in src/page.html: {len(dash)}")
emo = re.findall(r"[\U0001F300-\U0001FAFF☀-➿]", HTML)
out(f"  emojis in src/page.html: {len(emo)} {emo[:5]}")
own = []
for c in D["claims"]:
    own += [c["short"], c["label"]] + walk(c["lines"]) + [s["label"] for s in c["sets"]]
for c in D["currents"]:
    own += [c["label"]["short"], c["label"]["chip"]] + walk(c["label"]["lines"])
dd = [s for s in own if "—" in s or "–" in s]
out(f"  em or en dashes in the page's own strings in data.json: {len(dd)}")
for s in dd:
    MISMATCH.append(f"em dash in page copy: {s[:80]}")

# ================================================================== J. audit of 'not as written'
out()
out("J. Audit of every verdict that is not 'holds', 'partly' or a plain 'cannot': do the data contradict the words, or only fail to show a trend?")
ok_counts = {k: ok for k, ok, _ in AUDIT}
audited = [(k, c) for k, c in enumerate(D["claims"]) if c["cls"] in ("not", "unshown") or c["kind"] in ("current_years", "voices_grouping")]
contradict, notshown, interp = [], [], []
for k, c in audited:
    r = c["reason"]
    co = ok_counts.get(k)
    if c["kind"] == "current_years":
        read, want = "INTERPRETIVE: a convergence claim; a share test cannot check it", "cannot"
        interp.append(k)
    elif c["kind"] == "voices_grouping":
        read, want = "restates the model's grouping; 'yet fully' is interpretive", "cannot"
        interp.append(k)
    elif r in ("arxiv", "flat", "more_talks"):
        read = ({True: "counts as written", False: "counts off", None: "states no counts"}[co]
                + "; the rise is not shown like for like (within noise or arXiv), not contradicted")
        want = "unshown" if co is not False else "not"
        (notshown if co is not False else contradict).append(k)
    elif r in ("fell", "rose", "counts_fell", "counts_rose"):
        read = ({True: "counts as written", False: "counts off", None: "states no counts"}[co]
                + "; the share moved against the trend the words imply (beyond noise)")
        want = "not"
        contradict.append(k)
        if co is True:
            check(f"claim {k} chip says the counts are right", c["label"].startswith("Counts right"), True)
    elif r in ("not_largest", "not_most", "not_absent", "count_off", "not_present"):
        read, want = "the words state a fact the data contradicts", "not"
        contradict.append(k)
    else:
        read, want = r, c["cls"]
    check(f"claim {k} class matches the audit", want, c["cls"])
    out(f"  claim {k:2} [{c['cls']:7}] {c['label']:24} \"{c['span'][:60]}\"  [{c['short'][:60]}]  -> {read}")
for ci, (c, r) in enumerate(zip(CURRENTS, label_reason)):
    if CLS[r] in ("not", "unshown"):
        t = D["currents"][ci]["label"]["tests"]
        if r == "flat":
            read, want = "label 'rising': no side rises beyond noise; not shown, not contradicted", "unshown"
            notshown.append(f"L{ci}")
        else:
            read, want = f"label '{c['trajectory']}': a side moved the other way beyond noise; contradicted", "not"
            contradict.append(f"L{ci}")
        check(f"label {ci + 1} class matches the audit", want, D["currents"][ci]["label"]["cls"])
        out(f"  label {ci + 1:2} {c['trajectory']:8} -> {r:5} [{CLS[r]:7}] " + "; ".join(f"{s_} z {x['z']:+.2f}" for s_, x in t.items()) + f"  -> {read}")
out(f"  summary: the data contradict {len(contradict)} (not as written), counts right but the trend not shown like for like "
    f"{len(notshown)} (not shown), {len(interp)} readings or groupings (cannot be checked)")
check("audit: contradicted 6, not shown 25, readings 2", [len(contradict), len(notshown), len(interp)], [6, 25, 2])
out("  the rule is now symmetric: a count that is off moves a verdict one step down (holds to partly, not shown to not as")
out("  written); a share that moved against the words is not as written, with 'Counts right' in the chip when they are")

# ================================================================== K. length
out()
out("K. What fills the page's length")
paras = 0
empty = 0
for ci, c in enumerate(CURRENTS):
    for f in ("industry", "research", "gap", "trajectory_why"):
        paras += 1
        has_claim = any(g[0] == "c" for g in D["currents"][ci]["segs"][f])
        has_id = bool(ID_RE.search(c[f] or ""))
        if not has_claim and not has_id:
            empty += 1
words = sum(len((c[f] or "").split()) for c in CURRENTS for f in ("line", "industry", "research", "gap", "trajectory_why")) + len(CUR["reading"].split())
out(f"  {paras} paragraphs of the model's text in 14 sections ({words:,} words); {empty} have neither a checked claim nor a cited id")
claims_per_field = collections.Counter(c["field"] for c in D["claims"] if c["where"] != "reading")
out(f"  where the 52 section claims sit: {dict(claims_per_field)}")

# ================================================================== result
out()
out(f"RESULT: {CHECKS[0]:,} checks, {len(MISMATCH)} mismatches")
for m in MISMATCH:
    out("  MISMATCH " + m)
