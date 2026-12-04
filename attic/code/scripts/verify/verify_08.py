#!/usr/bin/env python3
"""Critic's check of proposal 08 "Every Event in Words": recompute every number the page shows from data/*.jsonl.

Independent of proposals/08-event-words/build.py and of data/derived/. Reads only data/talks.jsonl,
data/research.jsonl, data/news.jsonl, and the page's data.json and src/page.html to compare against.

What is reused, and why: the talk speaker/byline parse (scripts/common.py parse_talks, feature_title_talk,
EVENT_RE, SEP_RE, norm_space) is a long heuristic that cannot be redone here without copying it; it is applied to the
raw jsonl titles. The token pattern and the stop words are rebuilt from their stated parts (sklearn English list,
space.FORMAT_STOP, the eight extra words) and checked against meta.stop_size. Everything else (which titles count,
events, plural fold, word runs, log-odds z, the bar, the longer-term rule, names, the shuffle test, byline
organisations, ranges, shares) is written again below.

Run: .venv/bin/python scripts/verify/verify_08.py > proposals/08-event-words/verify.txt

Changed after the review (30 Nov 2026), only to follow the page's fixes; no check was loosened:
- The page now prints z1 (z rounded once, written by build.py) and reads "stands out there" from the flag s.
  Sections 9, 10 and 12 therefore compare js1(z1) and s (they compared js1(z) and the page's old passes() on the
  2-decimal z). The recomputed side is unchanged: the unrounded z, rounded once.
- Section 13 (typed numbers) is unchanged; the needles must no longer be found.
- New section 14 checks the numbers the fixes added: the news source mix, the left-out counts per event, the
  arXiv day count, each event's full list of titles, the plain reading of the chance rule, and the meta values the
  page now prints instead of typed text (chance_pct, org_min, cover_words, name_tail_words).
"""
import ast
import collections
import json
import pathlib
import re
import sys

import numpy as np
from scipy import sparse
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

from decimal import ROUND_HALF_UP, Decimal  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]


def js1(z):
    """What the page prints for a z from data.json: zText = sign + Math.abs(z).toFixed(1) (half up on the exact binary value)."""
    q = Decimal(abs(z)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return ("-" if z < 0 else "") + str(q)


def py1(z):
    """The z of the recomputed, unrounded value, one decimal."""
    return f"{z:.1f}" if abs(round(z, 1)) > 0 else "0.0"
P08 = ROOT / "proposals/08-event-words"
sys.path.insert(0, str(ROOT / "scripts"))
from common import EVENT_RE, SEP_RE, feature_title_talk, norm_space, parse_talks  # noqa: E402  (talk parse only)
from space import FORMAT_STOP, TOKEN_PATTERN  # noqa: E402  (constants only)

D = json.load(open(P08 / "data.json"))
PAGE = (P08 / "src/page.html").read_text()
M = D["meta"]

checked, bad, notes = 0, [], []


def eq(label, got, want, tol=None):
    """got = what the page / data.json shows; want = recomputed here."""
    global checked
    checked += 1
    ok = (abs(got - want) <= tol) if tol is not None else (got == want)
    if not ok:
        bad.append(f"{label}: page {got!r}, recomputed {want!r}")
    return ok


def show(label, got, want, tol=None):
    ok = eq(label, got, want, tol)
    print(f"  {'ok ' if ok else 'BAD'} {label}: page {got} | recomputed {want}")


# ------------------------------------------------------------------ 1. raw items
RESEARCH_LABELS = {
    "CHI Conference on Human Factors in Computing Systems": "CHI",
    "Proceedings of the ACM on Human-Computer Interaction": "PACM HCI",
    "ACM Symposium on User Interface Software and Technology (UIST)": "UIST",
    "Designing Interactive Systems Conference": "DIS",
    "ACM International Conference on Intelligent User Interfaces (IUI)": "IUI",
    "Creativity and Cognition": "C&C",
    "arXiv cs.HC": "arXiv",
}
NEWSLETTERS = {"Simon Willison": "Simon Willison", "Latent Space": "Latent Space",
               "Interconnects (Nathan Lambert)": "Interconnects", "Import AI (Jack Clark)": "Import AI",
               "AINews (smol.ai): daily recap of AI X, Reddit, Discord": "AINews",
               "One Useful Thing (Ethan Mollick)": "One Useful Thing"}
PTS = re.compile(r"\s*\((\d+) points?\)\s*$")
NEWSLETTER_NAME = re.compile(r"^\[AINews\]\s*|^Import AI \d+:\s*", re.I)
RECORDING = re.compile(r"\bft\.?\s[^()]*,|^AIE [A-Z]|^AI Engineer (?:Summit 2025|World.s Fair 2025|NYC:)|^WF2026:|\(Day \d\)")

rows = []
for lens in ("talks", "research", "news"):
    with open(ROOT / f"data/{lens}.jsonl") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                r["_lens"] = lens
                rows.append(r)
BY_ID = {r["id"]: r for r in rows}
talk_rows = [r for r in rows if r["_lens"] == "talks"]
parse = dict(zip((r["id"] for r in talk_rows), parse_talks([r["title"] for r in talk_rows])))

items = []
for r in rows:
    lens, title = r["_lens"], norm_space(r["title"])
    it = {"id": r["id"], "lens": lens, "date": r["date"], "url": r["url"], "raw_title": r["title"], "title": title,
          "views": r.get("views"), "cites": r.get("cites"), "pts": None, "org": None, "has_title": True}
    if lens == "talks":
        it["label"] = r["source"].replace("AI Engineer ", "", 1)
        p = parse[r["id"]]
        it["org"] = p["org"]
        it["clean"] = p["talk_title"] if (p["speakers"] or p["org"]) else title
        if p["speakers"] or p["org"]:
            it["feat"] = norm_space(EVENT_RE.sub(" ", it["clean"])).strip(" -:|–—")
        else:
            it["feat"] = feature_title_talk(norm_space(EVENT_RE.sub(" ", r["title"])).strip(" -:|–—"))
        it["kind"] = "talk"
    elif lens == "research":
        it["label"] = RESEARCH_LABELS[r["source"]]
        it["clean"] = it["feat"] = title
        it["kind"] = "preprint" if it["label"] == "arXiv" else "venue"
    else:
        it["clean"] = title
        if r["source"] == "Hacker News":
            it["label"], it["kind"] = "HN", "hn"
            m = PTS.search(title)
            if m:
                it["clean"], it["pts"] = title[:m.start()].rstrip(), int(m.group(1))
        elif r["source"] in NEWSLETTERS:
            it["label"], it["kind"] = NEWSLETTERS[r["source"]], "newsletter"
        else:
            it["label"], it["kind"] = r["source"], "bluesky"
        if not title:
            it["has_title"] = False
        it["feat"] = NEWSLETTER_NAME.sub("", it["clean"])
    items.append(it)

print("== 1. Which titles count (from data/*.jsonl)")
src_n = collections.Counter(it["lens"] for it in items)
for lens in ("talks", "research", "news"):
    show(f"source items {lens}", M["source"][lens], src_n[lens])
left = collections.Counter()
left_items = []   # (why, item): split by event in section 14
venue_titles = {it["clean"].strip().lower() for it in items if it["lens"] == "research" and it["kind"] == "venue"}
used = []
for it in items:
    if not it["has_title"]:
        left["bluesky_without_title"] += 1
        left_items.append(("bluesky_without_title", it))
        continue
    if not it["feat"].strip():
        left["talks_without_title" if it["lens"] == "talks" else "other"] += 1
        left_items.append(("talks_without_title" if it["lens"] == "talks" else "other", it))
        continue
    if it["lens"] == "talks" and RECORDING.search(it["title"]):
        left["recordings"] += 1
        left_items.append(("recordings", it))
        continue
    if it["lens"] == "research" and it["kind"] == "preprint" and it["clean"].strip().lower() in venue_titles:
        left["arxiv_also_venue"] += 1
        left_items.append(("arxiv_also_venue", it))
        continue
    used.append(it)
assert all(it["kind"] == "bluesky" for it in items if not it["has_title"])
for k in ("bluesky_without_title", "talks_without_title", "recordings", "arxiv_also_venue"):
    show(f"left out {k}", M["left"][k], left[k])
show("left out of another kind (should be 0)", 0, left["other"])
n_used = collections.Counter(it["lens"] for it in used)
LC = {"talks": "t", "research": "r", "news": "n"}
for lens, c in LC.items():
    show(f"titles counted {lens} (column head, foot, panel denominators)", D["lenses"][c]["n"], n_used[lens])
titled = {lens: sum(1 for it in items if it["lens"] == lens and it["has_title"] and it["feat"].strip()) for lens in LC}
for lens in LC:
    show(f"titled {lens}", M["titled"][lens], titled[lens])
news_mix = collections.Counter(it["kind"] for it in used if it["lens"] == "news")
print(f"  news titles by source: {dict(news_mix)}")

# ------------------------------------------------------------------ 2. events
ONLINE_INTO = {"World's Fair 2025 online": "World's Fair 2025", "NYC 2026 online": "NYC 2026",
               "World's Fair 2026 online": "World's Fair 2026"}


def ev_key(it):
    if it["lens"] == "talks":
        return "t:" + ONLINE_INTO.get(it["label"], it["label"])
    if it["lens"] == "news":
        m = it["date"][:7]
        return "n:" + ("2026-09" if m == "2026-08" else m)
    if it["label"] == "arXiv":
        return "r:arXiv"
    return f"r:{it['label']} {it['date'][:4]}"


ev_items = collections.defaultdict(list)
for it in used:
    ev_items[ev_key(it)].append(it)
ev_all = collections.Counter(ev_key(it) for it in items)
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fday(d):
    return (f"{int(d[8:10])} " if len(d) > 7 else "") + MON[int(d[5:7]) - 1] + " " + d[:4]


def frange(a, b):
    if a == b:
        return fday(a)
    if a[:4] != b[:4]:
        return f"{fday(a)} to {fday(b)}"
    if a[:7] == b[:7] and len(a) == 10:
        return f"{int(a[8:])} to {fday(b)}"
    return f"{fday(a)[:-5]} to {fday(b)}"


EV = {e["k"]: e for e in D["events"]}
print("\n== 2. Events: block heads (name, size, dates) and where they sit on the spine")
show("number of events", len(D["events"]), len(ev_items))
for lens, c in LC.items():
    show(f"events of {lens} (column head)", D["lenses"][c]["events"], sum(1 for k in ev_items if k[0] == c))
for k, its in sorted(ev_items.items()):
    e = EV.get(k)
    if e is None:
        bad.append(f"event {k} missing from data.json")
        continue
    ds = sorted(it["date"] for it in its)
    eq(f"{k} n", e["n"], len(its))
    eq(f"{k} first date", e["d0"], ds[0])
    eq(f"{k} last date", e["d1"], ds[-1])
    eq(f"{k} spine month (median title)", e["month"], ds[(len(ds) - 1) // 2][:7])
    eq(f"{k} range text", e["range"], frange(ds[0], ds[-1]))
    eq(f"{k} n_source", e["n_source"], ev_all[k])
    half = e["month"][:4] + ("-H1" if int(e["month"][5:7]) <= 6 else "-H2")
    extra = ""
    if k[0] == "n":
        hn = sum(1 for it in its if it["kind"] == "hn")
        eq(f"{k} hn", e["hn"], hn)
        extra = f"  HN {hn}, newsletters {len(its) - hn} ({100 * (len(its) - hn) / len(its):.0f}%)"
    print(f"  {k:24} {e['n']:4} titles  {e['range']:22} band {half}{extra}")
for k, e in EV.items():
    if k[0] == "t":
        eq(f"{k} bylines", e["bylines"], sum(1 for it in ev_items[k] if it["org"]))

# ------------------------------------------------------------------ 3. terms
STOP = set(ENGLISH_STOP_WORDS) | set(FORMAT_STOP) | {"ai", "using", "based", "use", "used", "new", "vs", "via"}
show("stop list size (foot)", M["stop_size"], len(STOP))
src01 = (ROOT / "proposals/01-two-vocabularies/build.py").read_text()


def lit(name):
    m = re.search(rf"^{name} = (\[.*?\])", src01, re.S | re.M)
    return ast.literal_eval(m.group(1))


KEEP_S = set(lit("KEEP_S"))
GENRE = set(lit("GENRE_FRAMES")) | set(lit("GENRE_BY_HAND"))
eq("KEEP_S as in 01", sorted(M["keep_s"]), sorted(KEEP_S))
show("genre words (foot: 'The genre words (N)')", len(M["genre"]), len(GENRE))
eq("genre list as in 01", sorted(M["genre"]), sorted(GENRE))
TOK = re.compile(TOKEN_PATTERN)


def prep(t):
    t = (t or "").lower().replace("’", "'").replace("‘", "'")
    t = re.sub(r"\bcan't\b", "can not", t)
    t = re.sub(r"\bwon't\b", "will not", t)
    t = re.sub(r"n't\b", " not", t)
    return re.sub(r"'(s|re|ve|ll|d|m)\b", "", t)


toks = {}
raw = collections.Counter()
for it in used:
    t = prep(it["feat"])
    tk = [(m.group(0), m.start(), m.end()) for m in TOK.finditer(t)]
    toks[it["id"]] = (t, tk)
    raw.update(w for w, _, _ in tk if w not in STOP)


def fold(w):
    if w in KEEP_S or w.endswith(("ss", "us", "is", "ics")):
        return w
    if len(w) > 4 and w.endswith("ies") and w[:-3] + "y" in raw:
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s"):
        if w[:-1] in raw:
            return w[:-1]
        if w.endswith("es") and w[:-2] in raw:
            return w[:-2]
    return w


term_set = {}
for it in used:
    t, tk = toks[it["id"]]
    found, run = set(), []
    for w, a, b in tk:
        f = fold(w)
        if w in STOP or f in STOP:
            run = []
            continue
        gap = t[run[-1][1]:a] if run else ""
        run = run + [(f, b)] if (run and gap and gap.isspace()) else [(f, b)]
        for n in (1, 2, 3):
            if len(run) >= n:
                found.add(" ".join(p[0] for p in run[-n:]))
    term_set[it["id"]] = found


def log_odds_z(yi, yj, a):
    a0, ni, nj = a.sum(), yi.sum(), yj.sum()
    with np.errstate(divide="ignore", invalid="ignore"):
        d = np.log((yi + a) / (ni + a0 - yi - a)) - np.log((yj + a) / (nj + a0 - yj - a))
        return d / np.sqrt(1 / (yi + a) + 1 / (yj + a))


def contains(long, short):
    L, S = long.split(), short.split()
    return len(L) > len(S) and any(L[i:i + len(S)] == S for i in range(len(L) - len(S) + 1))


# "covers two thirds of its titles": meta.cover is printed rounded (0.6667); the rule is exactly 2/3, and the
# rounded value changes the result when a longer term holds exactly 2 of 3 titles.
assert abs(M["cover"] - 2 / 3) < 1e-3
COVER = 2 / 3


def standing(C, tot, vocab):
    prior = M["prior_scale"] * tot
    out, Z = [], []
    for e in range(C.shape[0]):
        z = log_odds_z(C[e], tot - C[e], prior)
        Z.append(z)
        P = np.where((C[e] >= M["min_titles"]) & (z >= M["z_min"]))[0]
        keep = [j for j in P if not any(contains(vocab[u], vocab[j]) and C[e, u] >= COVER * C[e, j] for u in P)]
        out.append(keep)
    return out, np.vstack(Z)


def ev_order(k):
    ds = sorted(it["date"] for it in ev_items[k])
    return (k[0] != "t", k[0] != "r", ds[len(ds) // 2], k)


LENS = {}
for lens, c in LC.items():
    keys = sorted((k for k in ev_items if k[0] == c), key=ev_order)
    lrows = [it for k in keys for it in ev_items[k]]
    vocab = sorted({w for it in lrows for w in term_set[it["id"]]})
    vi = {w: j for j, w in enumerate(vocab)}
    r_, c_ = [], []
    for i, it in enumerate(lrows):
        for w in term_set[it["id"]]:
            r_.append(i)
            c_.append(vi[w])
    X = sparse.csr_matrix((np.ones(len(r_)), (r_, c_)), shape=(len(lrows), len(vocab)))
    lab = np.array([keys.index(ev_key(it)) for it in lrows])
    E = sparse.csr_matrix((np.ones(len(lrows)), (np.arange(len(lrows)), lab)), shape=(len(lrows), len(keys)))
    C = np.asarray((E.T @ X).todense())
    tot = C.sum(axis=0)
    lists, Z = standing(C, tot, vocab)
    LENS[c] = dict(keys=keys, rows=lrows, vocab=vocab, vi=vi, X=X, lab=lab, C=C, tot=tot, Z=Z, lists=lists)
    eq(f"terms tested {lens}", D["lenses"][c]["terms_tested"], len(vocab))

# names (talks): byline organisation words and byline tails
T = LENS["t"]
org_df, title_df, tok_hits, tail_hits = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
for it in items:
    if it["lens"] == "talks" and it["org"]:
        org_df.update({fold(m.group(0)) for m in TOK.finditer(prep(it["org"]))})
for it in T["rows"]:
    title_df.update(w for w in term_set[it["id"]] if " " not in w)
    rt = prep(norm_space(it["raw_title"]))
    seps = list(SEP_RE.finditer(rt))
    cut = seps[-1].end() if seps else len(rt)
    allw = {fold(m.group(0)) for m in TOK.finditer(rt)}
    tailw = {fold(m.group(0)) for m in TOK.finditer(rt) if m.start() >= cut}
    headw = {fold(m.group(0)) for m in TOK.finditer(rt[:cut])}
    tok_hits.update(allw)
    tail_hits.update(tailw - headw)


def name_word(w):
    return (org_df[w] >= 3 and org_df[w] >= title_df[w]) or (tok_hits[w] >= 2 and tail_hits[w] / tok_hits[w] >= M["name_tail_share"])


def is_name(key):
    return all(name_word(w) for w in key.split())


def is_genre(key):
    return all(w in GENRE for w in key.split())


# ------------------------------------------------------------------ 4. every block: words, counts, z, chance
print("\n== 3. Every block: standing-out terms, large words, counts and z (all 23 events, every term shown)")
TERMS = D["terms"]
mine = {}  # (lens code, event key) -> dict
for c, L in LENS.items():
    for e, k in enumerate(L["keys"]):
        keep = L["lists"][e]
        vocab = L["vocab"]
        words = [j for j in keep if not (c == "t" and is_name(vocab[j]))]
        names = [j for j in keep if c == "t" and is_name(vocab[j])]
        words.sort(key=lambda j: (is_genre(vocab[j]), -L["Z"][e, j], -L["C"][e, j], vocab[j]))
        names.sort(key=lambda j: (-L["Z"][e, j], -L["C"][e, j], vocab[j]))
        mine[k] = dict(words=[(vocab[j], int(L["C"][e, j]), float(L["Z"][e, j])) for j in words],
                       names=[(vocab[j], int(L["C"][e, j]), float(L["Z"][e, j])) for j in names],
                       big=sum(1 for j in words[:M["big"]] if not is_genre(vocab[j])), n_out=len(keep))
n_word_checks = 0
for k, e in EV.items():
    m = mine[k]
    pw = [(TERMS[t]["key"], cc, z) for t, cc, z in e["words"]]
    pn = sorted((TERMS[t]["key"], cc, z) for t, cc, z in e["names"])
    eq(f"{k} stand out", e["stand_out"], m["n_out"])
    eq(f"{k} large words", e["big"], m["big"])
    eq(f"{k} word list (order)", [w for w, _, _ in pw], [w for w, _, _ in m["words"]])
    eq(f"{k} names list", [w for w, _, _ in pn], sorted(w for w, _, _ in m["names"]))
    mm = {w: (cc, z) for w, cc, z in m["words"] + m["names"]}
    for w, cc, z in pw + pn:
        if w in mm:
            eq(f"{k} '{w}' titles", cc, mm[w][0])
            eq(f"{k} '{w}' z", z, round(mm[w][1], 2), tol=0.006)
            n_word_checks += 2
    big = ", ".join(f"{TERMS[t]['label']} ({cc}, z {z:.1f})" for t, cc, z in e["words"][:e["big"]]) or "none"
    print(f"  {k:24} {e['stand_out']:3} stand out (recomputed {m['n_out']:3}); large: {big}")
print(f"  per-word counts and z compared: {n_word_checks} numbers")

print("\n== 4. Name and genre flags on every shown term")
nm_words = sorted({w for T_ in TERMS if T_["kind"] == "w" and T_["name"] for w in T_["key"].split()})
show("names moved out of the words (foot: 'Moved: ...')", nm_words, sorted({w for k in mine for x, _, _ in mine[k]["names"] for w in x.split()}))
show("name_words in meta", M["name_words"], nm_words)
for T_ in TERMS:
    if T_["kind"] == "w":
        eq(f"genre flag {T_['key']}", T_["genre"], is_genre(T_["key"]))
        eq(f"name flag {T_['key']}", T_["name"], T_["lens"] == "t" and is_name(T_["key"]))

# ------------------------------------------------------------------ 5. term rows: counts per event, z per event, postings
print("\n== 5. Every shown term: per-event counts and z (the panel bars), and the titles each opens")
items_out = D["items"]
pos_items = 0
for T_ in TERMS:
    L = LENS[T_["lens"]]
    keys = L["keys"]
    if T_["kind"] == "w":
        j = L["vi"].get(T_["key"])
        if j is None:
            bad.append(f"term {T_['key']} not found in {T_['lens']}")
            continue
        eq(f"bars counts {T_['key']}", T_["c"], [int(x) for x in L["C"][:, j]])
        zr = [round(float(z), 2) for z in L["Z"][:, j]]
        for a, b in zip(T_["z"], zr):
            eq(f"bars z {T_['key']}", a, b, tol=0.006)
        want = {it["id"] for it in L["rows"] if T_["key"] in term_set[it["id"]]}
    else:
        want = {it["id"] for it in L["rows"] if T_["key"] in [o.strip() for o in (it["org"] or "").split(" / ") if o.strip()]}
        eq(f"org counts {T_['key']}", T_["c"], [sum(1 for it in ev_items[k] if it["id"] in want) for k in keys])
    got = [items_out[p][0] for p in T_["post"]]
    eq(f"postings {T_['key']} (no repeats)", len(got), len(set(got)))
    eq(f"postings {T_['key']} = titles that hold it", set(got), want)
    eq(f"postings {T_['key']} = sum of counts", len(got), sum(T_["c"]))
    pos_items += len(got)
print(f"  {len(TERMS)} terms, {pos_items} term-title pairs compared with the recomputed sets")

# the page's own events order inside data.json must follow keys order per lens (T.c[ev.li])
for c, L in LENS.items():
    eq(f"event order of lens {c} (T.c index)", [e["k"] for e in D["events"] if e["lens"] == c], L["keys"])

# ------------------------------------------------------------------ 6. items shown in lists: id, lens, date, source, url, title, signal, event
print("\n== 6. Every item a list can show (data.json items) against data/*.jsonl")
LN = {"t": "talks", "r": "research", "n": "news"}
by_id = {it["id"]: it for it in items}
ev_keys_list = [e["k"] for e in D["events"]]
nbad0 = len(bad)
for iid, c, title, url, date, src, sig, evi in items_out:
    it = by_id.get(iid)
    if it is None:
        bad.append(f"item {iid} not in data/*.jsonl")
        continue
    raw_r = BY_ID[iid]
    eq(f"item {iid} lens", LN[c], it["lens"])
    eq(f"item {iid} url", url, raw_r["url"])
    eq(f"item {iid} date", date, raw_r["date"])
    eq(f"item {iid} title", title, it["clean"])
    eq(f"item {iid} source", src, it["label"])
    want_sig = it["views"] if c == "t" else it["cites"] if c == "r" else it["pts"]
    eq(f"item {iid} signal", sig, want_sig)
    eq(f"item {iid} event", ev_keys_list[evi], ev_key(it))
print(f"  {len(items_out)} items, {7 * len(items_out)} fields; mismatches: {len(bad) - nbad0}")

# ------------------------------------------------------------------ 7. byline organisations ("Most on stage")
print("\n== 7. 'Most on stage' per conference")
for k, e in EV.items():
    if k[0] != "t":
        continue
    cnt = collections.Counter()
    for it in ev_items[k]:
        cnt.update({o.strip() for o in (it["org"] or "").split(" / ") if o.strip()})
    top = sorted(((n, o) for o, n in cnt.items() if n >= 2), key=lambda x: (-x[0], x[1]))[:M["top_bylines"]]
    got = [(TERMS[t]["key"], n) for t, n in e["orgs"]]
    show(f"{k} most on stage", got, [(o, n) for n, o in top])

# ------------------------------------------------------------------ 8. chance: the shuffle test
print("\n== 8. 'Could be chance': the shuffle test, redone")
rng = np.random.default_rng(M["seed"])
null_same = {}
for c in ("t", "r", "n"):
    L = LENS[c]
    nl = np.zeros((M["shuffles"], len(L["keys"])))
    for s in range(M["shuffles"]):
        perm = rng.permutation(L["lab"])
        Ep = sparse.csr_matrix((np.ones(len(perm)), (np.arange(len(perm)), perm)), shape=(len(perm), len(L["keys"])))
        Cp = np.asarray((Ep.T @ L["X"]).todense())
        nl[s] = [len(x) for x in standing(Cp, L["tot"], L["vocab"])[0]]
    null_same[c] = nl
rng2 = np.random.default_rng(20261130)
null_ind = {}
for c in ("t", "r", "n"):
    L = LENS[c]
    nl = np.zeros((400, len(L["keys"])))
    for s in range(400):
        perm = rng2.permutation(L["lab"])
        Ep = sparse.csr_matrix((np.ones(len(perm)), (np.arange(len(perm)), perm)), shape=(len(perm), len(L["keys"])))
        Cp = np.asarray((Ep.T @ L["X"]).todense())
        nl[s] = [len(x) for x in standing(Cp, L["tot"], L["vocab"])[0]]
    null_ind[c] = nl
print(f"  {'event':24} out  mean(page/same seed/400 new)  p95(page/same/new)  could be chance (page/same/new)")
for c, L in LENS.items():
    for e, k in enumerate(L["keys"]):
        ev = EV[k]
        a, b = null_same[c][:, e], null_ind[c][:, e]
        m1, h1 = round(float(a.mean()), 2), int(np.percentile(a, 95))
        m2, h2 = float(b.mean()), int(np.percentile(b, 95))
        out = mine[k]["n_out"]
        eq(f"{k} chance mean", ev["chance"], m1, tol=0.006)
        eq(f"{k} chance 95th", ev["chance_hi"], h1)
        eq(f"{k} could be chance", ev["at_chance"], out <= h1)
        flag_new = out <= h2
        if flag_new != ev["at_chance"]:
            notes.append(f"{k}: 'could be chance' flips with a new seed (400 shuffles: 95th = {h2}, {out} stand out)")
        print(f"  {k:24} {out:3}  {ev['chance']:5} / {m1:5} / {m2:5.2f}            {ev['chance_hi']:2} / {h1:2} / {h2:2}           {ev['at_chance']!s:5} / {out <= h1!s:5} / {flag_new!s:5}")

# ------------------------------------------------------------------ 9. the first screen and the default panel
print("\n== 9. First screen: column heads, legend, default panel (mcp at World's Fair 2025)")
d_t = TERMS[M["default"]["term"]]
d_k = M["default"]["event"]
# default rule: the talk word set large at the most conferences, then larger summed z
big_at = collections.defaultdict(list)
for k, m in mine.items():
    if k[0] == "t":
        for w, cc, z in m["words"][:M["big"]]:
            if not is_genre(w):
                big_at[w].append((z, k))
want_t = max(big_at, key=lambda w: (len(big_at[w]), sum(z for z, _ in big_at[w]), w))
show("default word (large at most conferences)", d_t["key"], want_t)
show("default event (its highest z)", d_k, max(big_at[want_t])[1])
print(f"  '{want_t}' is set large at: {[k for _, k in sorted(big_at[want_t])]}")
L = LENS["t"]
j = L["vi"][d_t["key"]]
ei = L["keys"].index(d_k)
c_here, n_here = int(L["C"][ei, j]), len(ev_items[d_k])
rc, rn = int(L["C"][:, j].sum()) - c_here, len(L["rows"]) - n_here


def pct(c, n):
    if not n or not c:
        return "0%"
    p = 100 * c / n
    return f"{p:.2f}%" if p < 0.1 else f"{p:.1f}%"


show("panel '20 of 296'", f"{d_t['c'][ei]} of {EV[d_k]['n']}", f"{c_here} of {n_here}")
show("panel share here", pct(d_t["c"][ei], EV[d_k]["n"]), pct(c_here, n_here))
show("panel 'at the other conferences: x of y'", f"{sum(d_t['c']) - d_t['c'][ei]} of {D['lenses']['t']['n'] - EV[d_k]['n']}", f"{rc} of {rn}")
show("panel share at the other conferences", pct(sum(d_t["c"]) - d_t["c"][ei], D["lenses"]["t"]["n"] - EV[d_k]["n"]), pct(rc, rn))
show("panel z here", js1(d_t["z1"][ei]), py1(float(L["Z"][ei, j])))
print(f"  panel 'Counts {', '.join(d_t['forms'])}, once per title'")
print("  bars of the default panel (share, titles, z):")
for e, k in enumerate(L["keys"]):
    n = len(ev_items[k])
    cc = int(L["C"][e, j])
    zz = float(L["Z"][e, j])
    show(f"    {EV[k]['short']:18} bar", f"{pct(d_t['c'][e], EV[k]['n'])} {d_t['c'][e]}/{EV[k]['n']} z {js1(d_t['z1'][e])}",
         f"{pct(cc, n)} {cc}/{n} z {py1(zz)}")
also = [k for k, m in mine.items() if k != d_k and any(w == d_t["key"] for w, _, _ in m["words"] + m["names"])]
print(f"  'Also stands out at': recomputed {also}")
evs_t = [EV[k] for k in L["keys"]]
show("legend sample count (mcp 20)", d_t["c"][ei], c_here)

# ------------------------------------------------------------------ 10. per-mark sample across views
print("\n== 10. Per-mark sample across the views (spine words, other panels' bars, org buttons)")
samples = [("t", "World's Fair 2026", "harness"), ("t", "World's Fair 2026", "forward deployed engineering"),
           ("t", "Europe 2026", "openclaw"), ("t", "NYC 2026", "bank"), ("t", "CODE 2026", "software factory"),
           ("t", "Summit NY 2025", "genai"), ("t", "World's Fair 2025", "rag"), ("t", "World's Fair 2025", "graphrag"),
           ("r", "CHI 2026", "privacy"), ("r", "CHI 2026", "blind"), ("r", "arXiv", "agentic"), ("r", "arXiv", "agent"),
           ("r", "DIS 2026", "design"), ("r", "UIST 2026", "steering"), ("r", "C&C 2025", "creative"),
           ("r", "C&C 2026", "creative"), ("r", "PACM HCI 2025", "chatgpt"), ("r", "IUI 2026", "user interface"),
           ("r", "CHI 2025", "large language model"), ("n", "2026-09", "gpt-6 astra"), ("n", "2026-09", "openai"),
           ("n", "2026-11", "gemini"), ("n", "2026-11", "datasette-chart"), ("n", "2026-11", "google")]
TI = {(T_["lens"], T_["key"]): T_ for T_ in TERMS if T_["kind"] == "w"}
for c, ev, w in samples:
    k = f"{c}:{ev}"
    L = LENS[c]
    T_ = TI.get((c, w))
    if T_ is None:
        cand = [x for x in TI if x[0] == c and x[1].startswith(w)]
        if cand:
            T_ = TI[cand[0]]
            w = cand[0][1]
    if T_ is None:
        print(f"  (no shown term '{w}' in lens {c})")
        continue
    e = L["keys"].index(k)
    j = L["vi"][w]
    n = len(ev_items[k])
    show(f"{EV[k]['short']:18} {T_['label']:30}", f"{T_['c'][e]}/{EV[k]['n']} {pct(T_['c'][e], EV[k]['n'])} z {T_['z'][e]:.2f}",
         f"{int(L['C'][e, j])}/{n} {pct(int(L['C'][e, j]), n)} z {float(L['Z'][e, j]):.2f}")
# a research panel: every venue-year bar of 'agentic'
T_ = TI[("r", "agentic")]
L = LENS["r"]
j = L["vi"]["agentic"]
print("  bars of 'agentic' (research panel):")
for e, k in enumerate(L["keys"]):
    n = len(ev_items[k])
    show(f"    {EV[k]['short']:18}", f"{T_['c'][e]}/{EV[k]['n']} z {js1(T_['z1'][e])}", f"{int(L['C'][e, j])}/{n} z {py1(float(L['Z'][e, j]))}")

# ------------------------------------------------------------------ 11. the foot
print("\n== 11. The foot: 'How this was made' and 'What this cannot show'")
small = [k for k in EV if EV[k]["n"] < M["small_event"]]
show("small events (< small_event titles)", small, [k for k in ev_items if len(ev_items[k]) < M["small_event"]])
show("events with no word", [k for k, e in EV.items() if not e["words"]], [k for k, m in mine.items() if not m["words"]])
show("events 'could be chance'", sorted(k for k, e in EV.items() if e["stand_out"] and e["at_chance"]),
     sorted(k for k in EV if mine[k]["n_out"] and mine[k]["n_out"] <= int(np.percentile(null_same[k[0]][:, LENS[k[0]]["keys"].index(k)], 95))))
noisy = max(EV.values(), key=lambda e: e["chance"])
show("noisiest event ('X has N that stand out, about M by chance')", (noisy["k"], noisy["stand_out"], round(noisy["chance"])),
     (noisy["k"], mine[noisy["k"]]["n_out"], round(float(null_same[noisy["k"][0]][:, LENS[noisy["k"][0]]["keys"].index(noisy["k"])].mean()))))
L = LENS["t"]
e = L["keys"].index("t:World's Fair 2026")
j = L["vi"].get("skill")
show("near miss 'skill' at World's Fair 2026 (titles, z)", (M["near_miss"]["skill"]["c"], M["near_miss"]["skill"]["z"]),
     (int(L["C"][e, j]), round(float(L["Z"][e, j]), 2)))
for k in ("r:PACM HCI 2025", "r:PACM HCI 2026", "r:arXiv"):
    ds = sorted(it["date"] for it in ev_items[k])
    show(f"range {k}", EV[k]["range"], frange(ds[0], ds[-1]))
nd = sorted(it["date"] for it in used if it["lens"] == "news")
show("'the news covers A to B only' (news column)", f"{fday(EV['n:2026-09']['d0'])} to {fday(EV['n:2026-11']['d1'])}", f"{fday(nd[0])} to {fday(nd[-1])}")
ex = mine["t:World's Fair 2026"]["words"]
show("example 'forward and deployed become one phrase' (WF 2026)", "forward deployed engineering" in [w for w, _, _ in ex], True)
show("'forward' alone not shown at WF 2026", "forward" in [w for w, _, _ in ex], False)

# ------------------------------------------------------------------ 12. JS 'passes' (rounded z) vs the build's bar
print("\n== 12. Consistency: solid bars ('stands out there') vs words shown in the spine")
disagree = []
for T_ in TERMS:
    if T_["kind"] != "w":
        continue
    L = LENS[T_["lens"]]
    j = L["vi"][T_["key"]]
    for e, k in enumerate(L["keys"]):
        js = bool(T_["s"][e])                                                    # the page's "stands out there": the flag s
        exact = L["C"][e, j] >= M["min_titles"] and L["Z"][e, j] >= M["z_min"]   # the build's bar, unrounded
        shown = any(w == T_["key"] for w, _, _ in mine[k]["words"] + mine[k]["names"])
        if js != exact:
            disagree.append(f"{T_['key']} at {k}: flag s = {T_['s'][e]} on the page, unrounded z {L['Z'][e, j]:.4f} with {int(L['C'][e, j])} titles says {bool(exact)}")
        elif js and not shown:
            longer = [w for w, _, _ in mine[k]["words"] + mine[k]["names"] if contains(w, T_["key"])]
            disagree.append(f"{T_['key']} at {k}: solid bar ('stands out there', {T_['c'][e]} titles, z {T_['z'][e]}) but not in the block; absorbed by {longer}")
dbl = []
for T_ in TERMS:
    if T_["kind"] != "w":
        continue
    L = LENS[T_["lens"]]
    j = L["vi"][T_["key"]]
    for e, k in enumerate(L["keys"]):
        z = float(L["Z"][e, j])
        page = float(js1(T_["z1"][e]))  # JS: Math.abs(z1).toFixed(1) on the z1 that build.py wrote
        true = round(z, 1)
        if abs(page - true) > 1e-9:
            on_spine = any(w == T_["key"] for w, _, _ in mine[k]["words"] + mine[k]["names"])
            dbl.append(f"{T_['key']} at {k}: z {z:.4f} shows as {page:+.1f}, should be {true:+.1f}" + (" [also on the spine word]" if on_spine else ""))
print(f"  z printed with one decimal: {len(dbl)} of {sum(len(T_['c']) for T_ in TERMS if T_['kind'] == 'w')} bar z values print other than the recomputed z rounded once:")
for x in [d for d in dbl if "spine" in d] + [d for d in dbl if "spine" not in d][:8]:
    print("   ", x)
if dbl:
    bad.append(f"{len(dbl)} z values on the page print one tenth off (e.g. {dbl[0]})")
print(f"  {len(disagree)} term-event pairs where the panel says 'stands out there' but the spine does not show the term:")
for x in disagree:
    print("   ", x)
if disagree:
    notes.append(f"{len(disagree)} solid bars mark events where the term is not in the block (longer-term rule or rounding)")

# ------------------------------------------------------------------ 13. numbers typed by hand into page.html
print("\n== 13. Numbers typed by hand in src/page.html (not from data.json)")
script = PAGE
typed = [
    ("'“About 3 by chance” is the average.'", "About 3 by chance", "an example count typed in; true for World's Fair 2025 (mean %.2f)" % EV["t:World's Fair 2025"]["chance"]),
    ("'95 of 100 shuffles' / '95 of 100 tries'", "95 of 100", "the 95th percentile is hard-coded in build.py, not in meta"),
    ("'September starts on 31 Aug'", "31 Aug)", "a data fact typed in; recomputed first news date %s" % nd[0]),
    ("'at least 2 talks' (Most on stage)", "at least 2 talks", "the c >= 2 threshold is hard-coded in build.py, not in meta"),
    ("'covers two thirds of its titles'", "two thirds", "meta.cover = %s is in data.json but not used" % M["cover"]),
    ("'in at least half of its titles' (names)", "at least half of its titles", "meta.name_tail_share = %s is in data.json but not used" % M["name_tail_share"]),
]
for what, needle, why in typed:
    if needle in script:
        print(f"  TYPED {what}: {why}")
        bad.append(f"number typed by hand in page.html: {what} ({why})")

# ------------------------------------------------------------------ 14. numbers added by the fixes
print("\n== 14. Numbers added after the review")
show("meta.chance_pct (foot, tag)", M["chance_pct"], 95)
show("meta.org_min ('Most on stage', each with at least N talks)", M["org_min"], 2)
show("meta.cover_words (cover = 2/3)", M["cover_words"], "two thirds")
show("meta.name_tail_words (name_tail_share = 1/2)", M["name_tail_words"], "half" if M["name_tail_share"] == 0.5 else None)
flips = []
for c, L in LENS.items():
    for e, k in enumerate(L["keys"]):
        share = float((null_same[c][:, e] >= mine[k]["n_out"]).mean())
        if (share >= 0.05) != EV[k]["at_chance"]:
            flips.append(k)
show("events where 'at least 5 in 100 shuffles give as many terms or more' differs from the flag", flips, [])
left_ev = collections.defaultdict(collections.Counter)
for why, it in left_items:
    left_ev[ev_key(it)][why] += 1
for k, e in EV.items():
    eq(f"{k} left out (why)", e["left"], dict(left_ev[k]))
    eq(f"{k} n + left = n_source", e["n"] + sum(e["left"].values()), e["n_source"])
    eq(f"{k} full list = its titles", sorted(items_out[p][0] for p in e["post"]), sorted(it["id"] for it in ev_items[k]))
    eq(f"{k} full list has no repeats", len(set(e["post"])), len(e["post"]))
print("  hover on block counts:")
for k, e in EV.items():
    if e["n_source"] != e["n"]:
        print(f"    {k:24} {e['n']} of {e['n_source']}; left out {dict(left_ev[k])}")
from datetime import date as _date  # noqa: E402
ds = sorted(it["date"] for it in ev_items["r:arXiv"])
show("arXiv days (legend caveat, foot)", EV["r:arXiv"]["days"], (_date.fromisoformat(ds[-1]) - _date.fromisoformat(ds[0])).days + 1)
show("venue-years without arXiv (research column head)", sum(1 for e in D["events"] if e["lens"] == "r" and e["venue"] != "arXiv"),
     sum(1 for k in ev_items if k[0] == "r" and k != "r:arXiv"))
nl = {k: sum(1 for it in ev_items[k] if it["kind"] == "newsletter") for k in ev_items if k[0] == "n"}
for k in sorted(nl):
    show(f"{k} line 'H Hacker News, N newsletters'", (EV[k]["hn"], EV[k]["n"] - EV[k]["hn"]), (len(ev_items[k]) - nl[k], nl[k]))
top = max(nl, key=lambda k: nl[k] / len(ev_items[k]))
rest = [k for k in nl if k != top]
rc, rn = sum(nl[k] for k in rest), sum(len(ev_items[k]) for k in rest)


def one_in(c, n):
    r = n / c
    q = round(r)
    return ("" if abs(r - q) / q < 0.02 else "about ") + f"1 in {q}"


print(f"  news mix sentence: newsletters {one_in(nl[top], len(ev_items[top]))} at {top} ({nl[top]} of {len(ev_items[top])}), "
      f"{one_in(rc, rn)} in {rest} ({rc} of {rn})")
eq("news mix: the month where newsletters weigh most", top, "n:2026-11")
ti_dc = TI.get(("n", "datasette-chart")) or TI.get(("n", "datasette-charts"))
dc_ids = {items_out[p][0] for p in ti_dc["post"]} if ti_dc else set()
dc_src = collections.Counter(it["label"] for it in ev_items[top] if it["id"] in dc_ids)
show("datasette-charts in November: titles by source", dict(dc_src), {"Simon Willison": 6})

# ------------------------------------------------------------------ summary
print("\n== Summary")
print(f"  numbers and fields compared: {checked}")
print(f"  mismatches: {len(bad)}")
for b in bad:
    print("   MISMATCH", b)
for n in notes:
    print("   NOTE", n)
