#!/usr/bin/env python3
"""Critic's check of proposal 04 Read This First. Written by a critic who did not build the page.

Changed after the review (30 Nov 2026), only to follow the page's fixes; no recomputed value was loosened:
  - part 6: the discussed role reason now ends with "top N%" like the other two (review, should fix 9), so the
    expected text and role_reason() gained it ("..., top 3%, 4 Nov 2026."). The rank and "now Nth below" are unchanged.
  - part 6: the readout's new line on the model's picks ("8 of the top 10 are model picks; the model picked 11
    items in this conversation.") is checked against the independent ranking.
  - parts 6 and 7: the page now prints four new facts in its foot (small rank groups, the Recent range of preprints
    and the venue papers as new as the oldest preprint, the second word space's rank correlations). Each is
    checked against this script's own recomputation, which was already printed here before the fix.

Recomputes, from data/*.jsonl and data/*.json directly, every number the page shows, and compares it with
proposals/04-read-this-first/data.json (what the page draws) and with the first screen read off screenshot.png.
It does not import the page's build.py and does not read data/derived for any recomputed value.

Run from the project root (the venv is needed only for part 7, the meaning-space check):
  .venv/bin/python scripts/verify/verify_04.py > proposals/04-read-this-first/verify.txt

Parts
  1  sizes, kinds, rank groups (recomputed from the raw sources)
  2  every item in data.json: id, lens, date, url, source, title, counts, theme, conversation,
     the attention percentile and rank, the recent percentile, the model pick, the venue/arXiv twin
  3  conversations and themes: counts per kind, theme sizes, picks inside and outside
  4  facts printed in the foot
  5  the page's own JS (its PURE block run in node on data.json) against an independent Python ranking,
     for all 14 conversations, under even weights and the Attention stance; the four role picks
  6  the first screen as seen in screenshot.png, recomputed
  7  Central: internal consistency, the documented method re-run, and an independent TF-IDF sanity check
  8  the page's own copy: numbers typed by hand, em dashes, emojis
"""
import bisect
import json
import math
import re
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
PAGE = ROOT / "proposals" / "04-read-this-first"

checks = 0
bad = []


def ok(cond, what, detail=""):
    """One checked value. Prints mismatches; counts everything."""
    global checks
    checks += 1
    if not cond:
        bad.append(f"{what}: {detail}")
        print(f"  MISMATCH {what}: {detail}")
    return cond


def say(s=""):
    print(s)


def jsonl(name):
    with open(DATA / name) as f:
        return [json.loads(line) for line in f if line.strip()]


# ---------------------------------------------------------------- helpers that mirror the page's words
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def month(s):
    p = s.split("-")
    return f"{int(p[2])} {MON[int(p[1]) - 1]} {p[0]}" if len(p) == 3 else f"{MON[int(p[1]) - 1]} {p[0]}"


def fmt_int(n):
    return f"{int(round(n)):,}"


def fmt_k(n):
    if n >= 1e6:
        s = f"{n / 1e6:.{0 if n >= 1e7 else 1}f}"
        return (s[:-2] if s.endswith(".0") else s) + "M"
    if n >= 1e3:
        s = f"{n / 1e3:.{0 if n >= 1e4 else 1}f}"
        return (s[:-2] if s.endswith(".0") else s) + "k"
    return str(n)


def ordinal(n):
    s, t = n % 100, n % 10
    return f"{n}" + ("th" if 11 <= s <= 13 else "st" if t == 1 else "nd" if t == 2 else "rd" if t == 3 else "th")


def jsround(x):
    return math.floor(x + 0.5)


def midrank(values):
    """(percentile, rank from top with ties sharing the best rank, tied count) per value. Pure Python."""
    s = sorted(values)
    n = len(s)
    out = []
    for v in values:
        below = bisect.bisect_left(s, v)
        upto = bisect.bisect_right(s, v)
        out.append(((below + 0.5 * (upto - below)) / n, n - upto + 1, upto - below))
    return out


# ---------------------------------------------------------------- load the sources
T = jsonl("talks.jsonl")
R = jsonl("research.jsonl")
N = jsonl("news.jsonl")
RAW = {r["id"]: r for r in T + R + N}
LENS_OF = {**{r["id"]: "talks" for r in T}, **{r["id"]: "research" for r in R}, **{r["id"]: "news" for r in N}}
THEMES = {}
for lens in ("talks", "research", "news"):
    doc = json.load(open(DATA / f"themes-{lens}.json"))
    for i, t in enumerate(doc["themes"]):
        THEMES[f"{lens}:{i}"] = {"name": t["name"], "lens": lens, "ids": list(t["ids"]), "count": t.get("count")}
CUR = json.load(open(DATA / "currents.json"))["currents"]
PD = json.load(open(PAGE / "data.json"))
PITEMS = {o["id"]: o for o in PD["items"]}
F = PD["meta"]["facts"]

VENUE = {"CHI Conference on Human Factors in Computing Systems": "CHI",
         "Proceedings of the ACM on Human-Computer Interaction": "PACM HCI",
         "ACM Symposium on User Interface Software and Technology (UIST)": "UIST",
         "Designing Interactive Systems Conference": "DIS",
         "ACM International Conference on Intelligent User Interfaces (IUI)": "IUI",
         "Creativity and Cognition": "C&C"}
HN_RE = re.compile(r"\s*\((\d+) points?\)\s*$")


def kind(r):
    if r["id"][0] == "T":
        return "talk"
    if r["id"][0] == "R":
        return "preprint" if r["source"] == "arXiv cs.HC" else "paper"
    if r["source"] == "Hacker News":
        return "hn"
    return "bluesky" if r["source"].startswith("Bluesky") else "letter"


def talk_event(r):  # "AI Engineer World's Fair 2026 online" -> "World's Fair 2026 online"
    return r["source"].replace("AI Engineer ", "", 1)


def talk_group(r):  # series + year, online sessions with their event
    ev = talk_event(r).replace(" online", "")
    series = re.sub(r"\s+20\d\d$", "", ev)
    return f"{series} {r['date'][:4]}"


def paper_group(r):
    return f"{VENUE[r['source']]} {r['date'][:4]}"


def points(r):
    m = HN_RE.search(r["title"])
    return int(m.group(1)) if m else None


KIND = {i: kind(r) for i, r in RAW.items()}
PTS = {r["id"]: points(r) for r in N if KIND[r["id"]] == "hn"}

# ================================================================ 1
say("1. Sizes, kinds and rank groups, from the raw files")
ok(len(T) == 1359 and len(R) == 2591 and len(N) == 957, "lens sizes", (len(T), len(R), len(N)))
kc = Counter(KIND.values())
say(f"   kinds: {dict(kc)}")
ok(kc["preprint"] == 995 and kc["paper"] == 1596 and kc["hn"] == 731 and kc["letter"] == 89 and kc["bluesky"] == 137, "kind counts", kc)
ok(all(v is not None for v in PTS.values()), "every HN title carries its points")
# talk event year from the source string equals the date year (so grouping by date year is grouping by event)
ok(all(re.search(r"20\d\d", r["source"]).group(0) == r["date"][:4] for r in T), "talk event year = date year")

groups = {}
att = {}
by_g = defaultdict(list)
for r in T:
    by_g[("talk", talk_group(r))].append((r["id"], r["views"]))
for r in R:
    if KIND[r["id"]] == "paper":
        by_g[("paper", paper_group(r))].append((r["id"], r["cites"]))
by_g[("hn", "Hacker News")] = [(i, p) for i, p in PTS.items()]
for (k, label), mem in by_g.items():
    have = [(i, v) for i, v in mem if v is not None]
    groups[label] = {"kind": k, "n_all": len(mem), "n_with": len(have)}
    if have:
        for (i, _), (p, rk, tied) in zip(have, midrank([v for _, v in have])):
            att[i] = (p, rk, tied)
pg = {g["label"]: g for g in PD["groups"]}
ok(set(pg) == set(groups), "the 20 rank groups", sorted(set(pg) ^ set(groups)))
for label, g in sorted(groups.items()):
    p = pg.get(label, {})
    ok(p.get("n_all") == g["n_all"] and p.get("n_with") == g["n_with"] and p.get("kind") == g["kind"],
       f"group {label}", (p, g))
say("   " + "; ".join(f"{l} {g['n_with']}/{g['n_all']}" for l, g in sorted(groups.items())))

# recent: mid-rank percentile of the date among all items of the same lens
recent = {}
for lens, rows in (("talks", T), ("research", R), ("news", N)):
    idx = {d: k for k, d in enumerate(sorted({r["date"] for r in rows}))}
    for r, (p, _, _) in zip(rows, midrank([idx[r["date"]] for r in rows])):
        recent[r["id"]] = p

# theme and conversation of every item
theme_of = {}
for key, t in THEMES.items():
    for i in t["ids"]:
        ok(i not in theme_of, f"{i} in one theme only", (theme_of.get(i), key))
        theme_of[i] = key
cur_of = {}
cur_ids = []
for k, c in enumerate(CUR):
    ids = [i for key in c["themes"] for i in THEMES[key]["ids"]]
    for i in ids:
        ok(i not in cur_of, f"{i} in one conversation only", (cur_of.get(i), k))
        cur_of[i] = k
    cur_ids.append(ids)

# model picks per conversation: key ids, plus ids cited in the industry and research text
ID_RE = re.compile(r"\b([TRN]\d+)\b")
picks = []
for c in CUR:
    keys = set(c["key_ids"])
    ok(keys == {x["id"] for x in c["key"]}, f"current {c['name'][:30]}: key_ids = ids of key", "")
    cited = set(ID_RE.findall((c.get("industry") or "") + " " + (c.get("research") or "")))
    picks.append({i: (1 if i in keys else 0) + (2 if i in cited else 0) for i in keys | cited})
all_picks = set().union(*picks)
ok(all(i in RAW for i in all_picks), "every model pick exists in data/", [i for i in all_picks if i not in RAW])

# venue/arXiv twins: same normalised title twice in research
norm = lambda s: re.sub(r"\s+", " ", (s or "").strip().lower())
bt = defaultdict(list)
for r in R:
    bt[norm(r["title"])].append(r["id"])
twin = {}
for ids in bt.values():
    if len(ids) == 2:
        twin[ids[0]], twin[ids[1]] = ids[1], ids[0]

# ================================================================ 2
say("\n2. Every item in data.json against the raw files")
in_conv = set(cur_of)
ok(set(PITEMS) == in_conv, "data.json items = items of the 14 conversations", (len(PITEMS), len(in_conv)))
fields_bad = Counter()
for i, o in PITEMS.items():
    r = RAW.get(i)
    if not ok(r is not None, f"{i} exists in data/"):
        continue
    lens = LENS_OF[i]
    k = KIND[i]
    exp = {"l": lens, "k": k, "u": r["url"], "d": r["date"], "th": theme_of.get(i), "cu": cur_of.get(i)}
    if k == "talk":
        exp["s"] = talk_event(r)
    elif lens == "research":
        exp["s"] = VENUE.get(r["source"], "arXiv")
    for f_, v in exp.items():
        if o.get(f_) != v:
            fields_bad[f_] += 1
            ok(False, f"{i}.{f_}", (o.get(f_), v))
        else:
            ok(True, "")
    # title: the page's title is the source title, cleaned (speaker tail or HN points cut); never new words
    raw_t = re.sub(r"\s+", " ", r["title"].replace("\xa0", " "))
    pt = re.sub(r"\s+", " ", o["t"].replace("\xa0", " ")).strip()
    ok(pt in raw_t or pt in re.sub(r"\s+", " ", r.get("text") or ""), f"{i} title is the source's", (pt[:60], raw_t[:60]))
    for f_ in ("sp", "o"):
        if o.get(f_):
            for name in re.split(r", | / ", o[f_]):
                ok(name in raw_t, f"{i} {f_} '{name}' is in the source title", raw_t[:80])
    # counts
    if k == "talk":
        ok(o.get("v") == r["views"], f"{i} views", (o.get("v"), r["views"]))
        ok(PD["groups"][o["g"]]["label"] == talk_group(r), f"{i} group", (PD["groups"][o["g"]]["label"], talk_group(r)))
    elif k == "paper":
        ok(o.get("c") == r["cites"], f"{i} cites", (o.get("c"), r["cites"]))
        ok(PD["groups"][o["g"]]["label"] == paper_group(r), f"{i} group", "")
    elif k == "hn":
        ok(o.get("p") == PTS[i], f"{i} points", (o.get("p"), PTS[i]))
    else:
        ok("v" not in o and "c" not in o and "p" not in o and "a" not in o, f"{i} has no attention count", o)
    if i in att:
        p, rk, tied = att[i]
        ok(abs(o.get("a", -9) - p) < 6e-5 and o.get("ar") == rk and o.get("at", 1) == tied, f"{i} attention percentile/rank/tie",
           ((o.get("a"), o.get("ar"), o.get("at")), (round(p, 4), rk, tied)))
    else:
        ok("a" not in o, f"{i} has no attention percentile", o.get("a"))
    ok(abs(o["r"] - recent[i]) < 6e-5, f"{i} recent", (o["r"], round(recent[i], 4)))
    ok(o.get("pk", 0) == picks[cur_of[i]].get(i, 0), f"{i} model pick", (o.get("pk"), picks[cur_of[i]].get(i)))
    if i in twin:
        tw = twin[i]
        ok(o.get("tw") == tw and o.get("tws") == VENUE.get(RAW[tw]["source"], "arXiv"), f"{i} twin", (o.get("tw"), tw))
    else:
        ok("tw" not in o, f"{i} has no twin", o.get("tw"))
say(f"   {len(PITEMS)} items compared field by field; field mismatches: {dict(fields_bad) or 'none'}")

say("   A sample of 24 marks, spread over lenses, kinds and conversations (page value = recomputed):")
sample = []
quota = {"talk": 6, "paper": 6, "preprint": 4, "hn": 5, "letter": 3}
for o in sorted(PD["items"], key=lambda o: (int(o["id"][1:]) * 2654435761) % 4294967296):
    if quota.get(o["k"], 0) and o["cu"] not in [x["cu"] for x in sample if x["k"] == o["k"]]:
        sample.append(o)
        quota[o["k"]] -= 1
for o in sample:
    i = o["id"]
    bits = [f"{i:6} {o['k']:8} conv {o['cu']:2}"]
    if i in att:
        p, rk, tied = att[i]
        g = PD["groups"][o["g"]]["label"]
        raw = o.get("v", o.get("c", o.get("p")))
        bits.append(f"{'Tied ' if tied > 1 else ''}{ordinal(rk)} of {groups[g]['n_with']} {g} by count ({raw}); pct {o['a']} = {p:.4f}")
    elif o["k"] in ("talk", "paper", "preprint", "letter"):
        bits.append("no count (dotted)")
    bits.append(f"recent {o['r']} = {recent[i]:.4f}")
    bits.append(f"pick {o.get('pk', 0)} = {picks[o['cu']].get(i, 0)}")
    say("   " + " | ".join(bits))

# ================================================================ 3
say("\n3. Conversations and themes")
for k, c in enumerate(CUR):
    pc = PD["currents"][k]
    ids = cur_ids[k]
    nl = Counter(LENS_OF[i] for i in ids)
    nk = Counter(KIND[i] for i in ids)
    ok(pc["name"] == c["name"] and pc["line"] == c["line"] and pc["themes"] == c["themes"], f"conv {k} name/line/themes")
    ok(pc["n"] == len(ids), f"conv {k} n", (pc["n"], len(ids)))
    ok(pc["n_lens"] == {L: nl.get(L, 0) for L in ("talks", "research", "news")}, f"conv {k} per lens", (pc["n_lens"], dict(nl)))
    ok(c["counts"] == {L: nl.get(L, 0) for L in c["counts"]} and sum(c["counts"].values()) == len(ids), f"conv {k} matches currents.json counts", (c["counts"], dict(nl)))
    ok(pc["n_kind"] == {x: nk.get(x, 0) for x in ("talk", "paper", "preprint", "hn", "letter")} and not nk.get("bluesky"),
       f"conv {k} per kind", (pc["n_kind"], dict(nk)))
    pin = sum(1 for i in ids if i in picks[k])
    ok(pc["picks_in"] == pin, f"conv {k} picks inside", (pc["picks_in"], pin))
    outside = sorted((i for i in picks[k] if i not in set(ids)), key=lambda x: (x[0], int(x[1:])))
    ok([x["id"] for x in pc["picks_out"]] == outside, f"conv {k} picks grouped elsewhere", ([x["id"] for x in pc["picks_out"]], outside))
    for x in pc["picks_out"]:
        r = RAW[x["id"]]
        ok(x["u"] == r["url"] and x["d"] == r["date"] and x["home"] == cur_of.get(x["id"]) and x["pk"] == picks[k][x["id"]],
           f"conv {k} outside pick {x['id']}", x)
    sub = []
    if nl["research"]:
        sub.append(f"{nl['research']} papers ({nk['paper']} venue, {nk['preprint']} arXiv)")
    say(f"   {k:2} {c['name'][:52]:52} {len(ids):4} items: {nl['talks']} talks, {nl['research']} papers ({nk['paper']} venue, {nk['preprint']} arXiv), "
        f"{nl['news']} news ({nk['hn']} HN, {nk['letter']} newsletter); {len(c['themes'])} themes; picks in {pin}, elsewhere {len(outside)}")
used = {t for c in CUR for t in c["themes"]}
ok(set(PD["themes"]) == used, "themes in data.json = themes used by the currents", (len(PD["themes"]), len(used)))
for key in used:
    pt = PD["themes"].get(key, {})
    ok(pt.get("name") == THEMES[key]["name"] and pt.get("lens") == THEMES[key]["lens"] and pt.get("n") == len(THEMES[key]["ids"]),
       f"theme {key}", (pt, len(THEMES[key]["ids"])))
say(f"   themes used by the 14 currents: {len(used)}; option sizes match the theme id lists")

# ================================================================ 4
say("\n4. Facts printed in the foot")
venue = [r for r in R if KIND[r["id"]] == "paper"]
cy = {y: [r["cites"] for r in venue if r["date"][:4] == y] for y in ("2025", "2026")}
home = set().union(*[{i for i in cur_ids[k] if i in picks[k]} for k in range(len(CUR))])
facts = {
    "n_items": len(RAW), "n_in_conversations": len(in_conv), "n_outside": len(RAW) - len(in_conv), "n_conversations": len(CUR),
    "talks_with_views": sum(1 for r in T if r["views"] is not None), "talks_without_views": sum(1 for r in T if r["views"] is None),
    "wf25_talks": groups["World's Fair 2025"]["n_all"], "wf25_with_views": groups["World's Fair 2025"]["n_with"],
    "venue_papers": len(venue), "preprints": kc["preprint"], "hn": kc["hn"], "newsletters": kc["letter"], "bluesky": kc["bluesky"],
    "bluesky_in_conversations": sum(1 for i in in_conv if KIND[i] == "bluesky"),
    "picks_total": len(all_picks), "picks_in_home": len(home), "twins": len(twin) // 2,
    "date_last": max(r["date"] for r in R + N),
}
for f_, v in facts.items():
    ok(F[f_] == v, f"fact {f_}", (F[f_], v))
ok(F["n_lens"] == {"talks": 1359, "research": 2591, "news": 957}, "fact n_lens")
for y in ("2025", "2026"):
    ok(F["cites_n"][y] == len(cy[y]), f"fact cites_n {y}", (F["cites_n"][y], len(cy[y])))
    ok(F["cites_median"][y] == statistics.median(cy[y]), f"fact cites_median {y}", (F["cites_median"][y], statistics.median(cy[y])))
    ok(F["cites_zero"][y] == sum(1 for x in cy[y] if x == 0), f"fact cites_zero {y}", "")
ok(F["no_vector_in_conversations"] == sum(1 for o in PD["items"] if "ce" not in o), "fact no_vector = items without Central",
   (F["no_vector_in_conversations"], sum(1 for o in PD["items"] if "ce" not in o)))
ok(sum(len(c["picks_out"]) for c in PD["currents"]) == sum(len([i for i in picks[k] if i not in set(cur_ids[k])]) for k in range(len(CUR))), "picks grouped elsewhere, cases")
say(f"   {facts['n_in_conversations']} of {facts['n_items']} items in the {facts['n_conversations']} conversations, {facts['n_outside']} outside, "
    f"{facts['bluesky']} Bluesky posts (in conversations: {facts['bluesky_in_conversations']})")
say(f"   talks with views {facts['talks_with_views']} of 1,359; without {facts['talks_without_views']}, of them World's Fair 2025 "
    f"{facts['wf25_talks'] - facts['wf25_with_views']} (304 in person + 2 online)")
say(f"   venue papers {facts['venue_papers']}, preprints {facts['preprints']}, HN {facts['hn']}, newsletters {facts['newsletters']}")
say(f"   cites: 2025 median {statistics.median(cy['2025'])} of {len(cy['2025'])}, 2026 median {statistics.median(cy['2026'])} of {len(cy['2026'])}, "
    f"2026 with none {sum(1 for x in cy['2026'] if x == 0)}")
say(f"   model picks {facts['picks_total']}, in their own conversation {facts['picks_in_home']}; cases grouped elsewhere "
    f"{sum(len(c['picks_out']) for c in PD['currents'])} in {sum(1 for c in PD['currents'] if c['picks_out'])} conversations; twins {facts['twins']}")

# ================================================================ 5
say("\n5. Ranking and role picks: the page's JS against an independent Python ranking")
KEYS = [s["key"] for s in PD["meta"]["signals"]]
APPLIES = {"watched": {"talk"}, "cited": {"paper", "preprint"}, "discussed": {"hn", "letter"}}


ROUNDED = True  # the page ranks on data.json's 4-decimal values; part 2 proved them equal to the recomputed ones


def values(i):
    """The six signal values of item i, recomputed (Central taken from data.json: see part 7).
    With ROUNDED the attention and recent values are rounded to 4 decimals, as data.json stores them."""
    k = KIND[i]
    rd = (lambda x: round(x, 4)) if ROUNDED else (lambda x: x)
    v = {}
    for key, kinds in APPLIES.items():
        v[key] = rd(att[i][0]) if (k in kinds and i in att) else 0.0
    v["pick"] = 1.0 if picks[cur_of[i]].get(i) else 0.0
    v["recent"] = rd(recent[i])
    v["central"] = PITEMS[i].get("ce") or 0.0
    return v


LORD = {"talks": 0, "research": 1, "news": 2}


def py_rank(ids, w):
    W = sum(w.values())
    sc = {i: round((sum(w[k] * values(i)[k] for k in KEYS) / W if W else 0) * 1e9) / 1e9 for i in ids}
    ce = lambda i: PITEMS[i]["ce"] if "ce" in PITEMS[i] else -1
    order = sorted(ids, key=lambda i: (-sc[i], -ce(i), -PITEMS[i]["r"], LORD[LENS_OF[i]], int(i[1:])))
    return order, sc


def py_roles(ids):
    talks = [i for i in ids if KIND[i] == "talk" and i in att]
    papers = [i for i in ids if KIND[i] == "paper"]
    hn = [i for i in ids if KIND[i] == "hn"]
    pre = [i for i in ids if KIND[i] == "preprint"]
    best = lambda arr, raw: min(arr, key=lambda i: (-att[i][0], -raw(i), int(i[1:]))) if arr else None
    newest, ties = None, 0
    if pre:
        d = max(RAW[i]["date"] for i in pre)
        same = [i for i in pre if RAW[i]["date"] == d]
        ties = len(same)
        newest = min(same, key=lambda i: (-(PITEMS[i].get("ce", -1)), int(i[1:])))
    return {"watched": best(talks, lambda i: RAW[i]["views"]), "cited": best(papers, lambda i: RAW[i]["cites"]),
            "discussed": best(hn, lambda i: PTS[i]), "newest": newest, "newest_ties": ties, "n_pre": len(pre)}


EVEN = {k: PD["meta"]["default_weight"] for k in KEYS}
ATTN = {"watched": 4, "cited": 4, "discussed": 4, "pick": 0, "recent": 0, "central": 0}
src = (PAGE / "src" / "page.html").read_text()
pure = src[src.index("/* ==== PURE START"):src.index("/* ==== PURE END")]
js = ("const fs=require('fs');const D=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));"
      "const SIG=D.meta.signals,KEYS=SIG.map(s=>s.key);\n" + pure.split("\n", 1)[1] + "\n"
      "const EVEN=Object.fromEntries(KEYS.map(k=>[k,D.meta.default_weight]));"
      "const ATTN={watched:4,cited:4,discussed:4,pick:0,recent:0,central:0};"
      "const out=D.currents.map((c,i)=>{const pool=D.items.filter(o=>o.cu===i);const R=RT.rank(pool,EVEN),A=RT.rank(pool,ATTN),P=RT.rolePicks(pool);"
      "const id=x=>x.item?x.item.id:null;"
      "return {even:R.order.map(o=>o.id),evenScore:R.order.map(o=>R.score.get(o.id)),attn:A.order.map(o=>o.id),"
      "roles:{watched:id(P.watched),cited:id(P.cited),discussed:id(P.discussed),newest:id(P.newest),newest_ties:P.newest.ties}}});"
      "process.stdout.write(JSON.stringify(out));")
try:
    res = subprocess.run(["node", "-", str(PAGE / "data.json")], input=js, capture_output=True, text=True, timeout=120)
    JSOUT = json.loads(res.stdout)
except Exception as e:  # noqa: BLE001
    JSOUT = None
    ok(False, "run the page's PURE block in node", f"{e} {res.stderr[:300] if 'res' in dir() else ''}")
if JSOUT:
    for k in range(len(CUR)):
        ids = cur_ids[k]
        eo, es = py_rank(ids, EVEN)
        ao, _ = py_rank(ids, ATTN)
        ok(JSOUT[k]["even"] == eo, f"conv {k} order, even weights", next(((n, a, b) for n, (a, b) in enumerate(zip(JSOUT[k]['even'], eo)) if a != b), None))
        ok(JSOUT[k]["attn"] == ao, f"conv {k} order, Attention stance", next(((n, a, b) for n, (a, b) in enumerate(zip(JSOUT[k]['attn'], ao)) if a != b), None))
        ro = py_roles(ids)
        for key in ("watched", "cited", "discussed", "newest", "newest_ties"):
            ok(JSOUT[k]["roles"][key] == ro[key], f"conv {k} role {key}", (JSOUT[k]["roles"][key], ro[key]))
        pos = {i: n + 1 for n, i in enumerate(eo)}
        say(f"   {k:2} top {eo[0]} ({jsround(es[eo[0]] * 100)}), roles: watched {ro['watched']} (now {pos.get(ro['watched'])}), cited {ro['cited']} "
            f"(now {pos.get(ro['cited'])}), discussed {ro['discussed']} (now {pos.get(ro['discussed'])}), newest {ro['newest']} "
            f"(now {pos.get(ro['newest'])}, {ro['newest_ties']} share the date)")
    ROUNDED = False
    same25 = sum(1 for k in range(len(CUR)) if py_rank(cur_ids[k], EVEN)[0][:25] == JSOUT[k]["even"][:25])
    ROUNDED = True
    say(f"   with unrounded values the first 25 rows (the first page of the list) are the same in {same25} of 14 conversations")


def role_reason(key, i, ro):
    if key == "newest":
        r = RAW[i]
        return f"Posted {month(r['date'])}, the newest of {fmt_int(ro['n_pre'])} preprint{'s' if ro['n_pre'] != 1 else ''} here" + (
            f"; {ro['newest_ties']} share that date, this one is closest in wording." if ro["newest_ties"] > 1 else ".")
    p, rk, tied = att[i]
    g = talk_group(RAW[i]) if KIND[i] == "talk" else paper_group(RAW[i]) if KIND[i] == "paper" else "Hacker News"
    n = groups[g]["n_with"]
    lead = f"{'Tied ' if tied > 1 else ''}{ordinal(rk)} of {fmt_int(n)}"
    top = f", top {max(1, math.ceil(100 * rk / n))}%" if rk > 1 else ""
    if key == "watched":
        return f"{lead} {g} talks by views ({fmt_k(RAW[i]['views'])}){top}."
    if key == "cited":
        return f"{lead} {g} papers by cites ({fmt_int(RAW[i]['cites'])}){top}."
    return f"{lead} Hacker News stories by points ({fmt_int(PTS[i])}){top}, {month(RAW[i]['date'])}."


# ================================================================ 6
say("\n6. The first screen (screenshot.png at 1280 x 900), recomputed")
k0 = PD["meta"]["open_on"]
ids0 = cur_ids[k0]
nl = Counter(LENS_OF[i] for i in ids0)
nk = Counter(KIND[i] for i in ids0)
eo, es = py_rank(ids0, EVEN)
pos = {i: n + 1 for n, i in enumerate(eo)}
ro = py_roles(ids0)
shown = {  # read off screenshot.png
    "conversation": "Generation is cheap, understanding is expensive",
    "themes option": "All 7 themes",
    "position": "1 of 14",
    "counts line": "586 items: 327 talks, 202 papers (79 venue, 123 arXiv), 57 news items (56 Hacker News, 1 newsletter post)",
    "role watched": ("T710", "1st of 195 Europe 2026 talks by views (2.2M).", 49),
    "role cited": ("R26", "2nd of 499 CHI 2026 papers by cites (86), top 1%.", 5),
    "role discussed": ("N515", "20th of 731 Hacker News stories by points (1,310), top 3%, 4 Nov 2026.", 187),
    "role newest": ("R1597", "Posted 27 Nov 2026, the newest of 123 preprints here.", 225),
    "list sub": "586 items.",
    "lens buttons": "All 586 | Talks 327 | Papers 202 | News 57",
    "readout": ("R54", 56, "Also 1st with even weights."),
    "readout picks": "8 of the top 10 are model picks; the model picked 11 items in this conversation.",
    "row 1": ("R54", "CHI", "13 Apr 2026", "60 citations", 56),
    "row 2": ("T1319", "CODE 2026", "Nov 2026", "309k views", "Dex Horthy, Factory", 56),
}
counts = (f"{len(ids0)} items: {nl['talks']} talks, {nl['research']} papers ({nk['paper']} venue, {nk['preprint']} arXiv), "
          f"{nl['news']} news items ({nk['hn']} Hacker News, {nk['letter']} newsletter post{'s' if nk['letter'] != 1 else ''})")
ok(CUR[k0]["name"] == shown["conversation"], "opening conversation", CUR[k0]["name"])
ok(f"All {len(CUR[k0]['themes'])} themes" == shown["themes option"], "themes option", len(CUR[k0]["themes"]))
ok(f"{k0 + 1} of {len(CUR)}" == shown["position"], "position")
ok(counts == shown["counts line"], "counts line", counts)
for key in ("watched", "cited", "discussed", "newest"):
    sid, stext, snow = shown["role " + key]
    i = ro[key]
    ok(i == sid, f"role {key} item", (i, sid))
    txt = role_reason(key, i, ro)
    ok(txt == stext, f"role {key} reason", (txt, stext))
    ok(pos[i] == snow, f"role {key} 'now Nth below'", (pos[i], snow))
    ok(PITEMS[i]["u"] == RAW[i]["url"], f"role {key} link = source url")
    say(f"   {key:9} {i:6} '{txt}' now {ordinal(pos[i])} below")
ok(f"{len(ids0)} items." == shown["list sub"], "list sub")
ok(f"All {len(ids0)} | Talks {nl['talks']} | Papers {nl['research']} | News {nl['news']}" == shown["lens buttons"], "lens buttons")
ok(eo[0] == shown["readout"][0] and jsround(es[eo[0]] * 100) == shown["readout"][1], "readout top and score", (eo[0], es[eo[0]]))
for n, key in ((0, "row 1"), (1, "row 2")):
    i = eo[n]
    exp = shown[key]
    ok(i == exp[0], f"{key} id", (i, exp[0]))
    ok(jsround(es[i] * 100) == exp[-1], f"{key} score", (es[i], exp[-1]))
    r = RAW[i]
    meta_src = VENUE.get(r["source"], talk_event(r) if KIND[i] == "talk" else "")
    ok(meta_src == exp[1] and month(r["date"]) == exp[2], f"{key} source and date", (meta_src, month(r["date"])))
    sig = f"{fmt_k(r['views'])} views" if KIND[i] == "talk" else f"{r['cites']} citations"
    ok(sig == exp[3], f"{key} count", sig)
    v = values(i)
    say(f"   {key}: {i} score {jsround(es[i] * 100)} (exact {es[i]:.4f}); bars " + ", ".join(f"{k} {v[k]:.2f}" for k in KEYS))
n_pk_top = sum(1 for i in eo[:10] if picks[k0].get(i))
n_pk_all = sum(1 for i in ids0 if i in picks[k0])
ok(f"{n_pk_top} of the top 10 are model picks; the model picked {n_pk_all} items in this conversation." == shown["readout picks"],
   "readout line on the model's picks", (n_pk_top, n_pk_all))
mix = Counter(LENS_OF[i] for i in eo[:20])
say(f"   top 20 with even weights (the 'Even' strip): {dict(mix)}")
say(f"   with even weights, model picks among the top 10: {sum(1 for i in eo[:10] if picks[k0].get(i))}, top 20: "
    f"{sum(1 for i in eo[:20] if picks[k0].get(i))}; picks inside this conversation: {sum(1 for i in ids0 if i in picks[k0])}")
for k in range(len(CUR)):
    o_, _ = py_rank(cur_ids[k], EVEN)
    say(f"     conv {k:2}: model picks in top 10 {sum(1 for i in o_[:10] if picks[k].get(i)):2} of {sum(1 for i in cur_ids[k] if i in picks[k]):2} picks; pool {len(cur_ids[k])}")

# small groups that feed a percentile
say("   rank groups under 30 items with a count (a percentile there moves in steps of 1/n or more):")
for label, g in sorted(groups.items()):
    if 0 < g["n_with"] < 30:
        say(f"     {label}: {g['n_with']}")
small_exp = sorted((g["kind"], label, g["n_with"]) for label, g in groups.items() if 0 < g["n_with"] < PD["meta"]["small_group"])
ok(PD["meta"]["small_group"] == 30 and sorted((g["kind"], g["label"], g["n_with"]) for g in F["small_groups"]) == small_exp,
   "fact small_groups (marked on the page)", (F["small_groups"], small_exp))
cen_small = []
for k in range(len(CUR)):
    for L in ("talks", "research", "news"):
        n = sum(1 for i in cur_ids[k] if LENS_OF[i] == L and "ce" in PITEMS[i])
        if 0 < n < 10:
            cen_small.append(f"conv {k} {L} {n}")
say(f"   Central pools under 10 items (conversation, lens, n): {', '.join(cen_small) or 'none'}")

pre_r = [recent[r["id"]] for r in R if KIND[r["id"]] == "preprint"]
ven_r = [recent[r["id"]] for r in R if KIND[r["id"]] == "paper"]
say(f"   Recent among papers: preprints {min(pre_r):.2f} to {max(pre_r):.2f}; venue papers {min(ven_r):.2f} to {max(ven_r):.2f}; "
    f"venue papers at or above the lowest preprint: {sum(1 for x in ven_r if x >= min(pre_r))} of {len(ven_r)}")
pre_d = sorted(r["date"] for r in R if KIND[r["id"]] == "preprint")
rp = F["recent_preprints"]
ok(abs(rp["min"] - min(pre_r)) < 6e-5 and abs(rp["max"] - max(pre_r)) < 6e-5 and rp["date_min"] == pre_d[0] and rp["date_max"] == pre_d[-1],
   "fact recent_preprints (foot)", (rp, min(pre_r), max(pre_r), pre_d[0], pre_d[-1]))
ok(F["venue_as_new_as_oldest_preprint"] == sum(1 for x in ven_r if x >= min(pre_r))
   == sum(1 for r in R if KIND[r["id"]] == "paper" and r["date"] >= pre_d[0]),
   "fact venue papers as new as the oldest preprint (foot)", F["venue_as_new_as_oldest_preprint"])
say(f"   foot: preprints dated {month(rp['date_min'])} to {month(rp['date_max'])} score {jsround(rp['min'] * 100)} to {jsround(rp['max'] * 100)}; "
    f"{F['venue_as_new_as_oldest_preprint']} of {F['venue_papers']} venue papers as new as the oldest preprint")

# ================================================================ 7
say("\n7. Central (derived; cannot be fully redone by hand)")
# 7a internal consistency: ce is the mid-rank percentile of the rank cr inside (conversation, lens)
pool = defaultdict(list)
for o in PD["items"]:
    if "ce" in o:
        pool[(o["cu"], o["l"])].append(o)
inc = 0
for (k, L), mem in pool.items():
    n = len(mem)
    tie = Counter(o["cr"] for o in mem)
    for o in mem:
        t = tie[o["cr"]]  # tied items share the best rank
        exp = (n - o["cr"] + 1 - 0.5 * t) / n
        if abs(o["ce"] - exp) > 6e-5:
            inc += 1
    ok(all(1 <= o["cr"] <= n for o in mem), f"Central ranks within 1..n in conv {k} {L}", "")
ok(inc == 0, "Central percentile follows the Central rank everywhere", inc)
n_tied = sum(sum(v for v in Counter(o["cr"] for o in m).values() if v > 1) for m in pool.values())
say(f"   {sum(len(m) for m in pool.values())} items with a Central value in {len(pool)} pools; ranks within 1..n and the percentiles follow them "
    f"({n_tied} items share a rank with an identical cosine, e.g. twin titles); {sum(1 for o in PD['items'] if 'ce' not in o)} items have none")
# 7b the documented method, re-run through the project's own space code (a reproduction, not an independent check)
try:
    import numpy as np
    sys.path.insert(0, str(ROOT / "scripts"))
    from space import build_space, lens_center, load_derived, texts_for  # noqa: E402
    from build_layout import DIMS, STOP_LEVEL  # noqa: E402
    items, abstracts, news_text = load_derived()
    Z, okv, info = build_space(texts_for(items, abstracts, news_text, "full"), stop_level=STOP_LEVEL, dims=DIMS, seed=0)
    Zc = lens_center(Z, okv, np.array([it["lens"] for it in items]))
    row = {it["id"]: n for n, it in enumerate(items)}
    worst, nchk, steps, ndiff = 0, 0, 0, 0
    for k in range(len(CUR)):
        rows = [row[i] for i in cur_ids[k] if okv[row[i]]]
        cv = Zc[rows].mean(axis=0)
        cv /= np.linalg.norm(cv)
        for L in ("talks", "research", "news"):
            mem = [i for i in cur_ids[k] if LENS_OF[i] == L and okv[row[i]]]
            if not mem:
                continue
            cos = list(Zc[[row[i] for i in mem]] @ cv)
            for i, (p, rk, _) in zip(mem, midrank(cos)):
                nchk += 1
                gap = abs(PITEMS[i].get("ce", -9) - p)
                worst = max(worst, gap)
                steps = max(steps, gap * len(mem))
                ndiff += gap > 6e-5
    # randomized SVD in float32 is not bit-stable across runs; allow neighbours to swap by one rank
    ok(steps <= 1.01, "Central reproduces with the documented method (within one rank step)", (worst, steps))
    ok(F["space_dims"] == DIMS and F["space_vocab"] == info["vocab"], "fact space dims and vocabulary", (F["space_dims"], DIMS, F["space_vocab"], info["vocab"]))
    say(f"   re-run of the documented space (scripts/space.py, {DIMS} dims, stop level {STOP_LEVEL}): {nchk} Central values; "
        f"{nchk - ndiff} equal to 4 decimals, {ndiff} differ by at most {steps:.2f} rank step (largest gap {worst:.4f}): neighbours swapping, "
        f"randomized SVD in float32 is not bit-stable")
    # 7c an independent sanity check: plain sklearn TF-IDF on the raw texts, its own SVD, same centroid rule
    from sklearn.decomposition import TruncatedSVD
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.preprocessing import normalize
    from scipy.stats import spearmanr
    order = [r["id"] for r in T + R + N]
    texts = [(RAW[i]["title"] + ". " + (RAW[i].get("text") or "")) for i in order]
    X = TfidfVectorizer(stop_words="english", sublinear_tf=True, min_df=2, max_df=0.5).fit_transform(texts)
    Z2 = normalize(TruncatedSVD(100, random_state=1).fit_transform(X))
    lz = np.array([LENS_OF[i] for i in order])
    for L in ("talks", "research", "news"):
        Z2[lz == L] -= Z2[lz == L].mean(axis=0)
    Z2 = normalize(Z2)
    ri = {i: n for n, i in enumerate(order)}
    rhos = []
    for k in range(len(CUR)):
        cv = Z2[[ri[i] for i in cur_ids[k]]].mean(axis=0)
        cv /= np.linalg.norm(cv)
        for L in ("talks", "research", "news"):
            mem = [i for i in cur_ids[k] if LENS_OF[i] == L and "ce" in PITEMS[i]]
            if len(mem) >= 20:
                rho = spearmanr([PITEMS[i]["ce"] for i in mem], Z2[[ri[i] for i in mem]] @ cv).correlation
                rhos.append(rho)
    say(f"   independent TF-IDF (raw titles + text, English stop words, own SVD): Spearman with the page's Central over "
        f"{len(rhos)} pools of 20+: median {statistics.median(rhos):.2f}, lowest {min(rhos):.2f}")
    alt = F["central_alt"]
    ok(alt["pools"] == len(rhos) and alt["min_n"] == 20 and alt["median"] == round(float(statistics.median(rhos)), 2)
       and alt["min"] == round(float(min(rhos)), 2), "fact central_alt (foot: the second word space)", (alt, len(rhos), statistics.median(rhos), min(rhos)))
except ImportError as e:
    say(f"   part 7b/7c skipped (run with the project venv): {e}")

# ================================================================ 8
say("\n8. The page's own copy")
markup = src[src.index('<div class="wrap">'):src.index("<script>/*{{ATLAS_JS}}*/")]
script = src[src.index("/* ==== PURE END"):]
text_nodes = re.sub(r"<[^>]+>", "\n", markup)
typed = []
for line in text_nodes.splitlines():
    for m in re.finditer(r"\d[\d,.]*", line):
        typed.append(("markup", line.strip()[:110]))
        break
for m in re.finditer(r"(['`])((?:\\.|(?!\1).)*?)\1", script):
    s = m.group(2)
    s_wo = re.sub(r"\$\{[^}]*\}", "", s)
    if re.search(r"\d", s_wo) and re.search(r"[A-Za-z]", s_wo) and not re.match(r"^[#.\[\]=\w\s:-]*$", s_wo) and " " in s_wo:
        typed.append(("script", s_wo[:110]))
say("   strings in the page's copy that contain digits (numbers typed by hand are judged in review.md):")
for where, s in typed:
    say(f"     [{where}] {s}")
own = re.sub(r"/\*\{\{DATA\}\}\*/", "", src)
ok("—" not in own and "–" not in own, "no em or en dash in the page's own copy", own.count("—"))
emoji = re.findall(r"[\U0001F300-\U0001FAFF☀-➿]", own)
ok(not emoji, "no emoji in the page's own copy", emoji)
dash_titles = sum(1 for o in PD["items"] if "—" in o["t"])
say(f"   em dashes in item titles (the sources' own): {dash_titles}")

say(f"\nSUMMARY: {checks} values checked, {len(bad)} mismatches")
for b in bad:
    say("  - " + b)
