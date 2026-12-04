#!/usr/bin/env python3
"""Independent check of proposal 01 Two Vocabularies, written by its critic (who did not build it).

Recomputes from the source files in data/ (talks.jsonl, research.jsonl, news.jsonl) every number the page
shows, and compares it with proposals/01-two-vocabularies/data.json (what the page draws). It does NOT read
data/derived/ for any number. It reuses only *method code* from scripts/common.py that cannot be rewritten in
a few lines (the talk title parser that strips speaker names), and checks that its output agrees with the
derived items for every titled item. Tokens, the stop list, plural folding, counts, shares, classes, the
log-odds z, the candidate set, the large words, the default word, every posting, every item field, the
order of the lists and every number in the foot are recomputed here from scratch.

Run: .venv/bin/python scripts/verify/verify_01.py > proposals/01-two-vocabularies/verify.txt

Changes after the review (30 Nov 2026, by the builder fixing the page, to follow the page's changes; no check was
loosened and no recomputed number changed):
- data.json meta gained "keep_suffix" (the fold endings, now printed in the foot) and "dups_rows" (the 76 paper rows
  of the 38 venue + arXiv duplicates, now printed in the foot): both are checked against this script's own values.
- The panel opens 3 rows per side and its button now reads "Showing 3 of 455. Show 25 more": the headline line
  prints that text.
- "Statements in the page copy" now reads the new duplicate sentence, the lede that is set per pair, and the
  talk order note (talks without a view count). Must-fix 1 (no ratio and no "1 in N" on fewer than min_titles
  titles) is checked on every row of every pair by running the page's own TV.sharePhrase and TV.verdict in node.
"""
import collections
import json
import math
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
PAGE = ROOT / "proposals/01-two-vocabularies"
sys.path.insert(0, str(ROOT / "scripts"))
from common import EVENT_RE, feature_title_talk, norm_space, parse_talks  # noqa: E402  (method code only)

MISMATCH = []
CHECKS = [0]


def check(name, got, want):
    CHECKS[0] += 1
    ok = got == want
    if not ok:
        MISMATCH.append(f"{name}: page/data.json {want!r}, recomputed {got!r}")
    return ok


def line(s=""):
    print(s)


# ------------------------------------------------------------------ 1. raw items
raw = {}
order = []
for f, lens in (("talks.jsonl", "talks"), ("research.jsonl", "research"), ("news.jsonl", "news")):
    for ln in open(ROOT / "data" / f):
        r = json.loads(ln)
        r["_lens"] = lens
        raw[r["id"]] = r
        order.append(r["id"])

VENUES = {"CHI Conference on Human Factors in Computing Systems": "CHI",
          "Proceedings of the ACM on Human-Computer Interaction": "PACM HCI",
          "ACM Symposium on User Interface Software and Technology (UIST)": "UIST",
          "Designing Interactive Systems Conference": "DIS",
          "ACM International Conference on Intelligent User Interfaces (IUI)": "IUI",
          "Creativity and Cognition": "C&C", "arXiv cs.HC": "arXiv"}
NEWSLETTERS = {"Simon Willison": "Simon Willison", "Latent Space": "Latent Space",
               "Interconnects (Nathan Lambert)": "Interconnects", "Import AI (Jack Clark)": "Import AI",
               "AINews (smol.ai): daily recap of AI X, Reddit, Discord": "AINews",
               "One Useful Thing (Ethan Mollick)": "One Useful Thing"}
HN_POINTS = re.compile(r"\s*\((\d+) points?\)\s*$")
NEWSLETTER_PREFIX = re.compile(r"^\[AINews\]\s*|^Import AI \d+:\s*", re.I)
SEP = " -:|–—"

talk_ids = [i for i in order if raw[i]["_lens"] == "talks"]
parses = dict(zip(talk_ids, parse_talks([raw[i]["title"] for i in talk_ids])))


def base_side(r):
    if r["_lens"] == "talks":
        return "talks"
    if r["_lens"] == "news":
        return "news"
    return "arxiv" if r["source"] == "arXiv cs.HC" else "venue"


def kind_of(r):
    if r["_lens"] == "talks":
        return "conference talk"
    if r["_lens"] == "research":
        return "preprint" if r["source"] == "arXiv cs.HC" else "venue paper"
    if r["source"] == "Hacker News":
        return "Hacker News"
    if r["source"] in NEWSLETTERS:
        return "newsletter"
    return "Bluesky" if r["source"].startswith("Bluesky") else "other"


def label_of(r):
    if r["_lens"] == "talks":
        return r["source"].replace("AI Engineer ", "", 1)
    if r["_lens"] == "research":
        return VENUES[r["source"]]
    if r["source"] == "Hacker News":
        return "HN"
    return NEWSLETTERS.get(r["source"], r["source"])


def shown_and_counted_title(r):
    """(title the page shows, title the counting reads, hn points) or None when there is no title."""
    t = norm_space(r["title"])
    if r["_lens"] == "talks":
        p = parses[r["id"]]
        if p["speakers"] or p["org"]:
            shown = p["talk_title"]
            counted = norm_space(EVENT_RE.sub(" ", shown)).strip(SEP)
        else:
            shown = t
            counted = feature_title_talk(norm_space(EVENT_RE.sub(" ", r["title"])).strip(SEP))
        return (shown, counted, None) if counted.strip() else None
    if r["_lens"] == "research":
        return (t, t, None) if t.strip() else None
    if not t:  # Bluesky posts have no title
        return None
    pts = None
    if r["source"] == "Hacker News":
        m = HN_POINTS.search(t)
        if m:
            pts, t = int(m.group(1)), t[: m.start()]
    counted = NEWSLETTER_PREFIX.sub("", t)
    return (t, counted, pts) if counted.strip() else None


titled = {}
for i in order:
    r = raw[i]
    st = shown_and_counted_title(r)
    if st:
        titled[i] = {"shown": st[0], "counted": st[1], "pts": st[2], "side": base_side(r)}

# ------------------------------------------------------------------ 2. tokens, stop list, folds
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS  # noqa: E402

FORMAT_STOP = """hn ask tell launch workshop keynote fireside panel livestream ft feat pt ep episode podcast
quoting release keynotes track online let lets make makes making get gets getting go going need needs way ways thing
things really actually want wants did does doing""".split()
STOP = set(ENGLISH_STOP_WORDS) | set(FORMAT_STOP) | {"ai", "using", "based", "use", "used", "new", "vs", "via"}
TOKEN = re.compile(r"(?u)\b[a-zA-Z][a-zA-Z0-9\-\+\.]*[a-zA-Z0-9\+]\b")
CONTR = [(r"\bcan't\b", "can not"), (r"\bwon't\b", "will not"), (r"n't\b", " not"), (r"'(s|re|ve|ll|d|m)\b", "")]


def prep(s):
    t = (s or "").lower().replace("’", "'").replace("‘", "'")
    for a, b in CONTR:
        t = re.sub(a, b, t)
    return t


D = json.load(open(PAGE / "data.json"))
M = D["meta"]
check("stop list", sorted(STOP), M["stop"])
check("stop list length shown in the foot", len(STOP), len(M["stop"]))

KEEP_S = {"canvas", "cerebras", "commons", "lives", "means", "news", "series", "species"}
check("never-folded words", sorted(KEEP_S), sorted(M["keep_s"]))
KEEP_SUFFIX = ("ss", "us", "is", "ics")
check("never-folded endings (foot)", list(KEEP_SUFFIX), M["keep_suffix"])

toks = {}
rawvocab = collections.Counter()
for i, t in titled.items():
    p = prep(t["counted"])
    tk = [(m.group(0), m.start()) for m in TOKEN.finditer(p)]
    toks[i] = (p, tk)
    rawvocab.update(w for w, _ in tk if w not in STOP)


def fold(w):
    if w in KEEP_S or w.endswith(KEEP_SUFFIX):
        return w
    if len(w) > 4 and w.endswith("ies") and w[:-3] + "y" in rawvocab:
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s"):
        if w[:-1] in rawvocab:
            return w[:-1]
        if w.endswith("es") and w[:-2] in rawvocab:
            return w[:-2]
    return w


OPENER = re.compile(r"(^|[:?!|]\s*|\s[-–—]\s*)$")
words_of, forms, opens = {}, collections.defaultdict(collections.Counter), collections.Counter()
for i, (p, tk) in toks.items():
    ws, first = set(), set()
    for w, a in tk:
        if w in STOP:
            continue
        f = fold(w)
        if f in STOP:
            continue
        forms[f][w] += 1
        if f not in ws and OPENER.search(p[:a]):
            first.add(f)
        ws.add(f)
    words_of[i] = ws
    opens.update(first)
n_folded = len({(w, fold(w)) for w in rawvocab if fold(w) != w})
check("plural folds (foot)", n_folded, M["n_folded"])

# ------------------------------------------------------------------ 3. sides and n
SIDES = ["talks", "papers", "news", "venue", "arxiv"]


def member(b, s):
    return b == s or (s == "papers" and b in ("venue", "arxiv"))


side_ids = {s: [i for i in titled if member(titled[i]["side"], s)] for s in SIDES}
n = {s: len(v) for s, v in side_ids.items()}
line("== Sides (titled items) ==")
for s in SIDES:
    line(f"  {s:7s} recomputed {n[s]:5d}   data.json {D['sides'][s]['n']:5d}")
    check(f"n {s}", n[s], D["sides"][s]["n"])
kinds = {s: dict(collections.Counter(kind_of(raw[i]) for i in side_ids[s])) for s in SIDES}
for s in SIDES:
    check(f"source mix {s}", kinds[s], D["sides"][s]["kinds"])
line(f"  news mix: {kinds['news']}")
bluesky = sum(1 for r in raw.values() if r["_lens"] == "news" and not norm_space(r["title"]))
untitled_talks = sum(1 for r in raw.values() if r["_lens"] == "talks" and r["id"] not in titled)
check("Bluesky posts left out", bluesky, M["left_out"]["bluesky_without_title"])
check("talks without a title left out", untitled_talks, M["left_out"]["talks_without_title"])
line(f"  left out: {bluesky} Bluesky posts (no title), {untitled_talks} talks with no title; "
     f"raw lens sizes talks {sum(1 for r in raw.values() if r['_lens']=='talks')}, "
     f"research {sum(1 for r in raw.values() if r['_lens']=='research')}, news {sum(1 for r in raw.values() if r['_lens']=='news')}")

df = {s: collections.Counter() for s in SIDES}
for i in titled:
    for s in SIDES:
        if member(titled[i]["side"], s):
            df[s].update(words_of[i])


def median(xs):
    xs = sorted(xs)
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


line("\n== Dates and title lengths (foot, pair notes, arXiv axis title) ==")
for s in SIDES:
    ds = sorted(raw[i]["date"] for i in side_ids[s])
    med = median([len(words_of[i]) for i in side_ids[s]])
    check(f"date range {s}", [ds[0], ds[-1]], D["sides"][s]["dates"])
    check(f"median counted words {s}", float(med), float(D["sides"][s]["median_words"]))
    line(f"  {s:7s} {ds[0]} to {ds[-1]}   median counted words {med}")
a0, a1 = D["sides"]["arxiv"]["dates"]
import datetime as _dt  # noqa: E402
days = (_dt.date.fromisoformat(a1) - _dt.date.fromisoformat(a0)).days + 1
line(f"  arXiv window shown in the venue vs arXiv note: {days} days (inclusive)")

titles_low = collections.defaultdict(set)
for i in side_ids["papers"]:
    titles_low[titled[i]["shown"].strip().lower()].add(kind_of(raw[i]))
dups = sum(1 for t, ks in titles_low.items() if ks == {"venue paper", "preprint"})
dup_titles = collections.Counter(titled[i]["shown"].strip().lower() for i in side_ids["papers"])
dup_items = sum(c for c in dup_titles.values() if c > 1)
dup_rows_va = sum(dup_titles[t] for t, ks in titles_low.items() if ks == {"venue paper", "preprint"})
check("papers in both venue and arXiv", dups, M["dups_venue_arxiv"])
check("rows of those papers on the papers side (foot)", dup_rows_va, M["dups_rows"])
line(f"  {dups} titles appear both as venue paper and as arXiv preprint; on the 'papers' side they are "
     f"{dup_items} title rows, i.e. counted twice in the n of {n['papers']:,}")

syn = {w: {s: df[s][w] for s in ("talks", "papers", "news")} for w in ("eval", "evaluation")}
check("synonym counts (foot)", syn, M["synonyms"])
line(f"  synonyms: {syn}")

# genre words: the computed pool
titles_with = collections.Counter()
for i in titled:
    titles_with.update(words_of[i])
pool = sorted(w for w, c in titles_with.items() if w.endswith("ing") and c >= M["genre_min_titles"]
              and opens[w] / c >= M["genre_open_share"])
check("genre verb pool", pool, M["genre_computed"])
check("frame verbs all in the pool", all(g in pool for g in M["genre_frames"]), True)
check("method verbs = pool minus frames", [w for w in pool if w not in M["genre_frames"]], M["genre_topic_verbs"])
check("hand genre words occur", all(g in titles_with for g in M["genre_by_hand"]), True)
genre = set(M["genre_frames"]) | set(M["genre_by_hand"])

# ------------------------------------------------------------------ 4. pairs
W = D["words"]
wid = {w["w"]: k for k, w in enumerate(W)}
F = M["equal_factor"]


def log_odds_z(ya, yb):
    a = [0.1 * (x + y) for x, y in zip(ya, yb)]
    A0, NA, NB = sum(a), sum(ya), sum(yb)
    out = []
    for x, y, al in zip(ya, yb, a):
        d = math.log((x + al) / (NA + A0 - x - al)) - math.log((y + al) / (NB + A0 - y - al))
        out.append(d / math.sqrt(1 / (x + al) + 1 / (y + al)))
    return out


def one_in(c, nn):
    if not c:
        return None
    r = nn / c
    if r < 1.5:
        return None
    v = math.floor(r + 0.5) if r < 100 else float(f"{r:.2g}")
    return f"1 in {int(v):,}"


def pct(c, nn):
    p = 100 * c / nn
    return f"{p:.1f}%" if (p >= 0.1 or p == 0) else f"{p:.2f}%"


def times(r):
    return (f"{r:.1f}" if r < 10 else f"{math.floor(r + 0.5):,}") + " times"


samples = []
line("\n== Pairs: kept, drawn, classes, large words, default word ==")
for P in D["pairs"]:
    A, B = P["a"], P["b"]
    nA, nB = n[A], n[B]
    check(f"{P['id']} nA", nA, P["nA"])
    check(f"{P['id']} nB", nB, P["nB"])
    allw = sorted(set(df[A]) | set(df[B]))
    z = dict(zip(allw, log_odds_z([df[A][w] for w in allw], [df[B][w] for w in allw])))
    kept = [w for w in allw if max(df[A][w], df[B][w]) >= M["min_titles"]]
    sa = {w: df[A][w] / nA for w in kept}
    sb = {w: df[B][w] / nB for w in kept}

    def cls(w):
        if df[A][w] == 0:
            return "b0"
        if df[B][w] == 0:
            return "a0"
        r = sa[w] / sb[w]
        return "a" if r >= F else ("b" if r <= 1 / F else "eq")

    def top(key, pool_):
        return sorted(pool_, key=lambda w: (key(w), w))[: M["top_k"]]

    top_a = top(lambda w: -df[A][w], kept)
    top_b = top(lambda w: -df[B][w], kept)
    dist_a = top(lambda w: -z[w], [w for w in kept if z[w] >= M["z_min"] and df[A][w] >= M["min_titles"]])
    dist_b = top(lambda w: z[w], [w for w in kept if z[w] <= -M["z_min"] and df[B][w] >= M["min_titles"]])
    shared = top(lambda w: -min(sa[w], sb[w]), [w for w in kept if df[A][w] and df[B][w]])
    cand = set(top_a) | set(top_b) | set(dist_a) | set(dist_b) | set(shared)
    tell = ([w for w in dist_a if w not in genre][: M["telling_per_side"]] +
            [w for w in dist_b if w not in genre][: M["telling_per_side"]] +
            sorted([w for w in kept if cls(w) == "eq" and w not in genre],
                   key=lambda w: (-math.sqrt(sa[w] * sb[w]), w))[: M["telling_shared"]])
    both = [w for w in kept if df[A][w] and df[B][w]]
    default = max(both, key=lambda w: (math.sqrt(sa[w] * sb[w]), w))
    cc = dict(collections.Counter(cls(w) for w in kept))

    check(f"{P['id']} kept words", len(kept), P["n_kept"])
    check(f"{P['id']} drawn words", len(cand), P["n_cand"])
    check(f"{P['id']} class counts", cc, P["class_counts"])
    check(f"{P['id']} large words", tell, P["telling"])
    check(f"{P['id']} default word", default, W[P["default"]]["w"])
    check(f"{P['id']} rows = kept words", sorted(W[r[0]]["w"] for r in P["words"]), sorted(kept))
    drawn_b0 = sum(1 for w in cand if cls(w) == "b0")
    drawn_a0 = sum(1 for w in cand if cls(w) == "a0")
    line(f"  {P['id']:13s} n {nA:,}/{nB:,}  kept {len(kept)}  drawn {len(cand)}  classes {cc}")
    line(f"     band tooltips: {cc.get('b0', 0)} words only on the y side ({drawn_b0} drawn), "
         f"{cc.get('a0', 0)} only on the x side ({drawn_a0} drawn)")
    line(f"     large: {', '.join(W[wid[w]]['label'] for w in tell)}   default: {W[wid[default]]['label']}")
    lists = {"a": sum(1 for w in kept if cls(w) in ("a", "a0")), "eq": cc.get("eq", 0),
             "b": sum(1 for w in kept if cls(w) in ("b", "b0"))}
    line(f"     ranked lists: {P['a_words']} {lists['a']}, Words both use {lists['eq']}, {P['b_words']} {lists['b']}")

    # every row: counts, z, class, tier
    bad = 0
    for wi, ca, cb, zz, c, tier in P["words"]:
        w = W[wi]["w"]
        t = 1 if w in tell else (2 if w in cand else 0)
        ok = (ca == df[A][w]) & (cb == df[B][w]) & (abs(zz - round(z[w], 2)) < 0.006) & (c == cls(w)) & (tier == t)
        if not ok:
            bad += 1
            MISMATCH.append(f"{P['id']} word {w}: data.json {[ca, cb, zz, c, tier]}, recomputed "
                            f"{[df[A][w], df[B][w], round(z[w], 2), cls(w), t]}")
        CHECKS[0] += 1
    line(f"     all {len(P['words'])} rows checked (both counts, z, class, tier): {bad} mismatches")
    samples.append((P, A, B, nA, nB, cand, tell, sa, sb, cls))

# ------------------------------------------------------------------ 5. labels and forms
bad = 0
for w in W:
    fs = forms[w["w"]]
    lab = sorted(fs, key=lambda f: (-fs[f], len(f), f))[0]
    if lab != w["label"] or sorted(fs) != w["forms"] or (w["w"] in genre) != w["genre"]:
        bad += 1
        MISMATCH.append(f"word {w['w']}: label/forms/genre {w['label'], w['forms'], w['genre']} vs {lab, sorted(fs), w['w'] in genre}")
    CHECKS[0] += 1
line(f"\n== Word labels, surface forms, genre flag: {len(W)} words, {bad} mismatches ==")

# ------------------------------------------------------------------ 6. items and postings
CODE = {"t": "talks", "v": "venue", "a": "arxiv", "n": "news"}
bad_items = []
for row in D["items"]:
    i, c, title, url, date, src, sig = row
    r = raw.get(i)
    if r is None:
        bad_items.append(f"{i} not in data/*.jsonl")
        continue
    t = titled.get(i)
    want_sig = r.get("views") if c == "t" else (r.get("cites") if c in "va" else (t or {}).get("pts"))
    probs = []
    if r["url"] != url:
        probs.append("url")
    if r["date"] != date:
        probs.append("date")
    if label_of(r) != src:
        probs.append(f"source {src!r} vs {label_of(r)!r}")
    if CODE[c] != base_side(r):
        probs.append("side")
    if not t or t["shown"] != title:
        probs.append(f"title {title!r} vs {(t or {}).get('shown')!r}")
    if want_sig != sig:
        probs.append(f"signal {sig} vs {want_sig}")
    if probs:
        bad_items.append(f"{i}: {', '.join(probs)}")
    CHECKS[0] += 1
check("item count", len(D["items"]), len(titled))
check("every titled item is in data.json", sorted(r[0] for r in D["items"]), sorted(titled))
line(f"\n== Items: {len(D['items'])} rows checked against data/*.jsonl (id, url, date, source, side, title, signal): "
     f"{len(bad_items)} mismatches ==")
for b in bad_items[:20]:
    MISMATCH.append("item " + b)

idx = {row[0]: k for k, row in enumerate(D["items"])}
bad_post = 0
for w in W:
    want = sorted(idx[i] for i in titled if w["w"] in words_of[i])
    if D["postings"][wid[w["w"]]] != want:
        bad_post += 1
        MISMATCH.append(f"postings of {w['w']}: {len(D['postings'][wid[w['w']]])} vs {len(want)}")
    CHECKS[0] += 1
line(f"== Postings (which titles each word opens): {len(W)} words, {bad_post} mismatches ==")


# list order claims
def order_ok(side, key):
    ks = [key(D["items"][k]) for k in range(len(D["items"])) if D["items"][k][1] == side]
    return ks == sorted(ks)


ord_checks = {
    "talks most viewed first (no view count last)": order_ok("t", lambda r: -(r[6] if r[6] is not None else -1)),
    "venue papers most cited first": order_ok("v", lambda r: -(r[6] if r[6] is not None else -1)),
    "arXiv newest first": order_ok("a", lambda r: tuple(-ord(ch) for ch in r[4])),
    "news: HN by points, then newsletters newest first": order_ok("n", lambda r: (r[6] is None, -(r[6] or 0), tuple(-ord(ch) for ch in r[4]))),
    "sides in list order talks, venue, arXiv, news": [r[1] for r in D["items"]] == sorted((r[1] for r in D["items"]), key="tvan".index),
}
for k, v in ord_checks.items():
    check(f"order: {k}", v, True)
line(f"== List order claims: {ord_checks} ==")
no_views = sum(1 for i in side_ids["talks"] if raw[i].get("views") is None)
line(f"   talks with no view count (listed last under 'most viewed first'): {no_views}")

# ------------------------------------------------------------------ 7. headline: the panel on load
line("\n== Headline: the selected word on load (talks vs papers) ==")
P0 = D["pairs"][0]
w0 = W[P0["default"]]["w"]
ca, cb = df["talks"][w0], df["papers"][w0]
nA, nB = n["talks"], n["papers"]
r = (ca / nA) / (cb / nB)
line(f"  word {W[P0['default']]['label']!r} (forms {W[P0['default']]['forms']})")
line(f"  {one_in(ca, nA)} talk titles   {pct(ca, nA)} · {ca:,} of {nA:,}")
line(f"  {one_in(cb, nB)} paper titles  {pct(cb, nB)} · {cb:,} of {nB:,}")
line(f"  verdict: {times(r)} as common in talk titles.")
check("headline agents talks", (ca, one_in(ca, nA), pct(ca, nA)), (455, "1 in 3", "34.0%"))
check("headline agents papers", (cb, one_in(cb, nB), pct(cb, nB)), (320, "1 in 8", "12.4%"))
check("headline verdict", times(r), "2.8 times")
line(f"  'show more' button on load: Showing 3 of {ca:,}. Show {min(25, ca - 3)} more  (3 rows shown per side, head count {ca:,})")
# a plain regex over the raw titles as a second opinion on the headline
rx = re.compile(r"\bagents?\b", re.I)
t_rx = sum(1 for i in side_ids["talks"] if rx.search(titled[i]["counted"]))
p_rx = sum(1 for i in side_ids["papers"] if rx.search(raw[i]["title"]))
line(f"  second opinion, plain regex \\bagents?\\b: talk titles {t_rx}, paper titles {p_rx} "
     f"(differences are tokens like 'multi-agent' / 'agent-based' that the page counts as their own word)")
first4 = [D["items"][k] for k in D["postings"][P0["default"]] if D["items"][k][1] == "t"][:4]
line("  first four talk rows in the panel: " + "; ".join(f"{x[0]} {x[5]} {x[4]} {x[6]:,} views" for x in first4))
check("first four talk rows (screenshot)", [x[0] for x in first4], ["T1", "T514", "T2", "T729"])

# ------------------------------------------------------------------ 8. a sample of per-mark numbers
line("\n== Sample of per-mark numbers, as the hover and the panel phrase them ==")
pick = {"talks-papers": ["agent", "engineering", "code", "build", "generative", "design", "interaction", "eval",
                         "social", "claude", "mcp", "data", "evaluation"],
        "talks-news": ["openai", "claude", "anthropic", "llm", "eval"],
        "news-papers": ["video", "user", "work", "model"],
        "venue-arxiv": ["benchmark", "creative", "agentic", "evidence", "llm"]}
k = 0
for P, A, B, nA, nB, cand, tell, sa, sb, cls in samples:
    for w in pick[P["id"]]:
        if w not in wid:
            continue
        rows = {W[r[0]]["w"]: r for r in P["words"]}
        if w not in rows:
            continue
        ca, cb = df[A][w], df[B][w]
        c = cls(w)
        if c in ("a0", "b0"):
            v = "only one side"
        else:
            rr = (ca / nA) / (cb / nB)
            v = times(rr if rr >= 1 else 1 / rr)
        line(f"  {P['id']:13s} {W[wid[w]]['label']:12s} {A}: {ca:4d} of {nA:,} ({pct(ca, nA)}, {one_in(ca, nA)})  "
             f"{B}: {cb:4d} of {nB:,} ({pct(cb, nB)}, {one_in(cb, nB)})  class {c:2s}  {v}  "
             f"tier {'large' if w in tell else ('drawn' if w in cand else 'list only')}  "
             f"data.json {rows[w][1]}/{rows[w][2]} {rows[w][4]}")
        k += 1
line(f"  {k} sampled marks; every row of every pair is also checked in section 4")

# ------------------------------------------------------------------ 9. numbers typed by hand in the page
line("\n== Numbers in src/page.html that are not read from data.json ==")
src = (PAGE / "src/page.html").read_text()
html_part = src.split("<script>")[0]
text_nodes = re.findall(r">([^<>]*\d[^<>]*)<", re.sub(r"<style>.*?</style>", "", html_part, flags=re.S))
for t in text_nodes:
    line(f"  html text: {t.strip()!r}")
js = src[src.rfind("<script>") + 8:]


def string_literals(code):
    """Every '...', "..." and `...` literal in the page script, comments and regex literals skipped."""
    out, i, L = [], 0, len(code)
    while i < L:
        c = code[i]
        if code.startswith("//", i) and (i == 0 or code[i - 1] not in ":\\"):
            j = code.find("\n", i)
            i = L if j < 0 else j
            continue
        if code.startswith("/*", i):
            i = code.find("*/", i + 2) + 2
            continue
        if c in "'\"`":
            j = i + 1
            while j < L:
                if code[j] == "\\":
                    j += 2
                    continue
                if c == "`" and code.startswith("${", j):
                    d, j = 1, j + 2
                    while d:
                        d += {"{": 1, "}": -1}.get(code[j], 0)
                        j += 1
                    continue
                if code[j] == c:
                    break
                j += 1
            out.append(code[i + 1:j])
            i = j + 1
            continue
        if c == "/" and re.match(r"[=(,:!&|?{};\s]", code[i - 1] if i else " "):
            j = i + 1
            while j < L and code[j] != "/":
                if code[j] == "\\":
                    j += 1
                elif code[j] == "[":
                    while code[j] != "]":
                        j += 1
                j += 1
            i = j + 1
            continue
        i += 1
    return out


for s in string_literals(js):
    s2 = re.sub(r"\$\{[^}]*\}", "${}", s)
    if re.search(r"\d", s2) and re.search(r"[A-Za-z]{3,}", s2):
        line(f"  js string: {s2[:110]!r}")
line("  (read by hand in review.md: font specs, an SVG rotate, the 2008 citation year and the script path;"
     " no data number is typed into the page)")
words_ = re.findall(r"\b(one|two|three|four|five|six|seven|eight|nine|ten)\b", re.sub(r"/\*.*?\*/|//[^\n]*", "", js, flags=re.S))
line(f"  number words in the page script's text: {collections.Counter(words_)} "
     "(three = the code constant 'hit.length <= 3' in placeLabels; 'one' in plain phrases)")

# statements in the page copy checked against the recomputed data
line("\n== Statements in the page copy ==")
line(f"  foot: '{dups} papers appear twice, as venue paper and as arXiv preprint. On the papers side both copies count "
     f"({dup_rows_va} of the {n['papers']:,} titles); in venue papers vs arXiv each copy sits on its own side.' "
     f"(recomputed: {dups} titles, {dup_rows_va} rows on the papers side; all duplicated paper rows {dup_items})")
check("foot duplicate sentence reads dups_rows and the papers n", ("M.dups_rows" in src and "S.papers.n" in src), True)
lede = re.search(r'<p class="atlas-lede">(.*?)</p>', src, re.S).group(1)
lede_set = re.search(r"\$\('tv-lede-axes'\)\.textContent = `([^`]*)`", src)
check("lede axes are set per pair in renderAll", bool(lede_set), True)
line(f"  lede in the HTML (the default pair): {lede!r}")
line(f"  lede axes set per pair from the side names: {lede_set.group(1) if lede_set else None!r}")
for P in D["pairs"]:
    line(f"     {P['id']:13s} -> '{D['sides'][P['a']]['name']} across, {D['sides'][P['b']]['name']} up'")
wf = collections.Counter(raw[i]["source"] for i in side_ids["talks"] if raw[i].get("views") is None)
agents_noview = sum(1 for k in D["postings"][P0["default"]] if D["items"][k][1] == "t" and D["items"][k][6] is None)
line(f"  talk order note: talks without a view count by event {dict(wf)}; in the 'agents' list {agents_noview} of {df['talks'][w0]} "
     "(the page counts them per list from data.json and names the event)")
for P, A, B, nA, nB, cand, tell, sa, sb, cls in samples:
    few = sorted(W[wid[w]]["label"] for w in cand if cls(w) in ("a", "b") and 0 < min(df[A][w], df[B][w]) < M["min_titles"])
    line(f"  {P['id']:13s} drawn words whose smaller side has 1 to 4 titles (the page now gives counts, not a ratio): "
         f"{len(few)} (e.g. {', '.join(few[:6])})")

# em dashes and emojis in the page's own copy
EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000026FF\U00002700-\U000027BF\U0001F000-\U0001F2FF]")
own = re.sub(r"\\u2014|\\u2013", "", src)
check("em dashes in page copy", own.count("—"), 0)
check("emojis in page copy", len(EMOJI.findall(src)), 0)
line(f"  em dashes in src/page.html: {own.count(chr(0x2014))}; emojis: {len(EMOJI.findall(src))}")

# ------------------------------------------------------------------ 10. keyword-in-context marks (node)
node = shutil.which("node")
if node:
    m = re.search(r"/\* ==== KWIC START.*?\*/(.*?)/\* ==== KWIC END", src, re.S)
    code = m.group(1)
    pairs_ = []
    for w in W:
        for kk in D["postings"][wid[w["w"]]]:
            pairs_.append([D["items"][kk][2], w["forms"], w["w"], D["items"][kk][0]])
    with tempfile.TemporaryDirectory() as td:
        jp = pathlib.Path(td) / "p.json"
        jp.write_text(json.dumps(pairs_))
        sp = pathlib.Path(td) / "k.js"
        sp.write_text("const Atlas={};\n" + code + "\nconst P=require(" + json.dumps(str(jp)) + ");let miss=[];"
                      "for(const [t,f,w,id] of P){if(!Kwic.spans(t,f).length)miss.push(id+' '+w);}"
                      "console.log(JSON.stringify({n:P.length,miss:miss.length,ex:miss.slice(0,8)}));")
        out = subprocess.run([node, str(sp)], capture_output=True, text=True, timeout=120)
    res = json.loads(out.stdout.strip() or "{}") if out.returncode == 0 else {"error": out.stderr[:300]}
    line(f"\n== Keyword in context: every title a word opens gets the word marked: {res} ==")
    if res.get("miss"):
        MISMATCH.append(f"KWIC: {res['miss']} title-word pairs without a mark, e.g. {res['ex']}")

# ------------------------------------------------------------------ 10b. small n in the page's own phrasing (node)
if node:
    m = re.search(r"/\* ==== PURE START.*?\*/(.*?)/\* ==== PURE END", src, re.S)
    rows_ = [[P["id"], r[1], r[2], P["nA"], P["nB"], P["a"], P["b"]] for P in D["pairs"] for r in P["words"]]
    sides_ = {k: {"one": v["one"], "name": v["name"]} for k, v in D["sides"].items()}
    with tempfile.TemporaryDirectory() as td:
        jp = pathlib.Path(td) / "r.json"
        jp.write_text(json.dumps({"rows": rows_, "sides": sides_, "F": M["equal_factor"], "few": M["min_titles"]}))
        sp = pathlib.Path(td) / "t.js"
        sp.write_text(m.group(1) + "\nconst X=require(" + json.dumps(str(jp)) + ");const out=X.rows.map(([id,ca,cb,nA,nB,a,b])=>"
                      "[TV.sharePhrase(ca,nA,X.sides[a],X.few),TV.sharePhrase(cb,nB,X.sides[b],X.few),"
                      "TV.verdict(ca,nA,cb,nB,X.F,X.sides[a],X.sides[b],X.few)]);console.log(JSON.stringify(out));")
        out = subprocess.run([node, str(sp)], capture_output=True, text=True, timeout=120)
    got = json.loads(out.stdout) if out.returncode == 0 else None
    few_n = M["min_titles"]

    def want_share(c, nn, side):
        sd = D["sides"][side]
        if not c:
            return f"no {sd['one']} (0 of {nn:,})"
        if c < few_n:
            return f"only {c:,} {sd['one'] if c == 1 else sd['name']} ({c:,} of {nn:,})"
        w = one_in(c, nn)
        return (w + " " if w else pct(c, nn) + " of ") + f"{sd['name']} ({c:,} of {nn:,})"

    bad_share, bad_ratio, small_rows, ratio_rows = [], [], 0, 0
    for (pid, ca, cb, nA, nB, a, b), g in zip(rows_, got or []):
        if g[0] != want_share(ca, nA, a) or g[1] != want_share(cb, nB, b):
            bad_share.append(f"{pid} {ca}/{cb}: {g[0]!r}, {g[1]!r}")
        if ca and cb and min(ca, cb) < few_n:
            small_rows += 1
            if "times" in g[2] or "1 in" in g[2] or f"{ca:,} " not in g[2] or f"{cb:,} " not in g[2]:
                bad_ratio.append(f"{pid} {ca}/{cb}: {g[2]!r}")
        elif ca and cb:
            ratio_rows += 1
            r_ = (ca / nA) / (cb / nB)
            if times(r_ if r_ >= 1 else 1 / r_) not in g[2]:
                bad_ratio.append(f"{pid} {ca}/{cb}: {g[2]!r}")
    check("page script ran for the small-n check", got is not None, True)
    check("share phrases on every row (counts alone under min_titles)", bad_share[:5], [])
    check("verdicts on every row (no ratio under min_titles, the ratio otherwise)", bad_ratio[:5], [])
    calls = []
    for mm in re.finditer(r"TV\.(?:verdict|sharePhrase)\(", js):
        d, j = 1, mm.end()
        while d:
            d += {"(": 1, ")": -1}.get(js[j], 0)
            j += 1
        calls.append(js[mm.end():j - 1])
    check("every call of TV.verdict / TV.sharePhrase in the page passes FEW", [c for c in calls if not c.rstrip().endswith("FEW")], [])
    check("FEW is meta.min_titles", "const FEW = M.min_titles" in src, True)
    check("ranked lists print 'few' under min_titles", "TV.fewer(r.ca, r.cb, FEW) ? 'few'" in src, True)
    line(f"\n== Small n in the page's own phrasing (TV.sharePhrase and TV.verdict run in node on every row of every pair): "
         f"{small_rows} rows with 1 to {few_n - 1} titles on one side give counts only, {ratio_rows} rows give a ratio; "
         f"{len(bad_share)} phrase and {len(bad_ratio)} verdict mismatches; {len(calls)} calls in the page pass FEW ==")

# ------------------------------------------------------------------ 11. cross-check with data/derived (method code agreement only)
try:
    der = {it["id"]: it for it in json.load(open(ROOT / "data/derived/items.json"))}
    diff = [i for i in titled if der[i]["clean_title"] != titled[i]["shown"]]
    line(f"\n== Agreement of the rebuilt titles with data/derived/items.json clean_title: {len(diff)} differ ==")
except FileNotFoundError:
    line("\n(data/derived/items.json not present; skipped the agreement check)")

# ------------------------------------------------------------------ verdict
line(f"\n== RESULT: {CHECKS[0]} checks, {len(MISMATCH)} mismatches ==")
for x in MISMATCH[:60]:
    line("  MISMATCH " + x)
