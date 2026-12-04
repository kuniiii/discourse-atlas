#!/usr/bin/env python3
"""Critic's check of proposal 06 "The Field by Meaning".

Recomputes, from data/*.jsonl and data/*.json directly, every number the page shows, and compares it with the
page's data.json (which the page's JS reads). Written by the critic, not the builder: no code is shared with
proposals/06-field-by-meaning/build.py. The 2D positions come from data/derived/layout.json (UMAP cannot be redone
here); the page's positions are compared against that file, and everything computed from positions (box counts,
anchors, cells, hexagons, neighbour mixing) is recomputed here with independent code.

Run: .venv/bin/python scripts/verify/verify_06.py > proposals/06-field-by-meaning/verify.txt

Changed after the review (fix pass, 30 Nov 2026), only to follow what the page now shows; no existing check was
altered or removed:
- section 5: the items sub-line is now written from data.json meta.unranked (items with no rank, per source). New
  checks recompute those counts from data/ (the 18 talks of World's Fair 2026, Europe 2026 and NYC 2026 included).
- section 7: the box summary now names the starting box's current and lists the top talk, paper and news item in
  the box. New checks recompute that current and those three items from data/ with the page's own order.
"""
import collections
import json
import math
import pathlib
import re

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
PAGE = ROOT / "proposals" / "06-field-by-meaning"

OK, BAD = [], []


def check(name, got, want, tol=None):
    """got = what the page has, want = what this script recomputed"""
    if tol is None:
        good = got == want
    else:
        good = abs(float(got) - float(want)) <= tol
    (OK if good else BAD).append(name)
    print(f"  {'ok ' if good else 'BAD'}  {name}: page {got!r}  recomputed {want!r}")
    return good


def pct_js(x):
    """the page's pct(): one decimal under 10 percent, none above"""
    p = 100 * x
    s = f"{p:.0f}" if (p >= 10 or p == 0) else f"{p:.1f}"
    return re.sub(r"\.0$", "", s) + "%"


def js_fixed(x, d):
    """JavaScript toFixed rounding (half away from zero on the binary value; close enough here)"""
    return f"{x:.{d}f}"


# ------------------------------------------------------------------ raw data
LENS_OF = {"industry-talk": "talks", "research": "research", "industry-news": "news"}
LENSES = ["talks", "research", "news"]
raw = {}
for f in ["talks", "research", "news"]:
    for line in open(DATA / f"{f}.jsonl"):
        o = json.loads(line)
        raw[o["id"]] = o
HN_PTS = re.compile(r"\((\d+) points\)\s*$")
VENUE = {"CHI Conference on Human Factors in Computing Systems": "CHI",
         "Proceedings of the ACM on Human-Computer Interaction": "PACM HCI",
         "ACM Symposium on User Interface Software and Technology (UIST)": "UIST",
         "Designing Interactive Systems Conference": "DIS",
         "ACM International Conference on Intelligent User Interfaces (IUI)": "IUI",
         "Creativity and Cognition": "C&C", "arXiv cs.HC": "arXiv"}


def lens(i):
    return LENS_OF[raw[i]["lens"]]


def source_key(o):
    """the page's 17 small maps: talk events (online recordings joined to their event, except CODE 2025, which was
    online only), venues and arXiv, Hacker News, newsletters, Bluesky"""
    L = LENS_OF[o["lens"]]
    s = o["source"]
    if L == "talks":
        s = s.replace("AI Engineer ", "")
        if s.endswith(" online") and s != "CODE 2025 online":
            s = s[: -len(" online")]
        return s
    if L == "research":
        return VENUE[s]
    if s == "Hacker News":
        return "Hacker News"
    if s.startswith("Bluesky:"):
        return "Bluesky posts"
    return "Newsletters"


def signal(o):
    L = LENS_OF[o["lens"]]
    if L == "talks":
        return o.get("views")
    if L == "research":
        return o.get("cites")
    m = HN_PTS.search(o["title"]) if o["source"] == "Hacker News" else None
    return int(m.group(1)) if m else None


# themes and currents straight from the model's files
theme_list = []   # page order: talks themes, then research, then news, each in file order
for L in LENSES:
    T = json.load(open(DATA / f"themes-{L}.json"))["themes"]
    for i, t in enumerate(T):
        theme_list.append({"key": f"{L}:{i}", "lens": L, "name": t["name"], "ids": t["ids"], "count": t["count"],
                           "other": t["name"].strip().lower() == "other"})
theme_of = {}
for ti, t in enumerate(theme_list):
    for i in t["ids"]:
        assert i not in theme_of, i
        theme_of[i] = ti
cur_json = json.load(open(DATA / "currents.json"))["currents"]
key_idx = {t["key"]: ti for ti, t in enumerate(theme_list)}
cur_of_theme = {}
for ci, c in enumerate(cur_json):
    for k in c["themes"]:
        cur_of_theme[key_idx[k]] = ci


def cur_of(i):
    t = theme_of.get(i)
    return cur_of_theme.get(t, -1) if t is not None else -1


layout = json.load(open(DATA / "derived" / "layout.json"))
P = layout["points"]
D = json.load(open(PAGE / "data.json"))
M = D["meta"]
ids = list(raw)
placed_ids = [i for i in ids if i in P]

print("PROPOSAL 06 The Field by Meaning: critic's recomputation from data/")
print("=" * 100)

# ------------------------------------------------------------------ 1. corpus counts (foot, panel, unplaced drawer)
print("\n1. Corpus, placed and unplaced counts (foot 'How this was made', panel sub-line, drawer)")
lens_n = collections.Counter(lens(i) for i in ids)
placed_lens = collections.Counter(lens(i) for i in placed_ids)
unplaced = [i for i in ids if i not in P]
check("items in data/", M["n_items"], len(ids))
check("items per lens", M["n_lens"], [lens_n[L] for L in LENSES])
check("placed items (4,861 in foot)", M["n_placed"], len(placed_ids))
check("placed per lens (1,330 / 2,591 / 940 in panel and foot)", M["placed_lens"], [placed_lens[L] for L in LENSES])
check("unplaced (46 in drawer)", M["n_unplaced"], len(unplaced))
check("unplaced per lens (29 talks, 17 news in drawer)", M["unplaced_lens"],
      [sum(1 for i in unplaced if lens(i) == L) for L in LENSES])
untitled_talks = [i for i in ids if lens(i) == "talks" and not raw[i]["title"].strip()]
check("untitled talks, all unplaced (20 in drawer)", M["unplaced_untitled_talks"],
      sum(1 for i in untitled_talks if i in unplaced))
check("every untitled talk is unplaced", all(i in unplaced for i in untitled_talks), True)
bsky_placed = [i for i in placed_ids if raw[i]["source"].startswith("Bluesky:")]
check("Bluesky posts placed (134 left out of words)", M["n_bluesky_placed"], len(bsky_placed))
check("titles counted for words (4,727 in foot)", M["n_counted_titles"], len(placed_ids) - len(bsky_placed))
months = sorted(raw[i]["date"][:7] for i in ids)
check("months pooled (foot: Jan 2025 to Nov 2026)", M["months"], [months[0], months[-1]])
print("  the 26 unplaced items that have a title (the drawer says: short titles whose words are all rare or stop words):")
for i in unplaced:
    if raw[i]["title"].strip():
        print(f"      {i:6} {raw[i]['title'][:70]!r}")

# ------------------------------------------------------------------ 2. every item row against data/
print("\n2. Every item row in data.json against data/*.jsonl, the theme files, currents.json and layout.json")
src_names = [s["name"] for s in D["sources"]]
rg = D["rank_groups"]
EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000026FF\U00002700-\U000027BF\U0001F000-\U0001F2FF️‍]")


def norm(t):
    """compare titles without emoji, markdown asterisks (Bluesky posts) or spacing differences"""
    return re.sub(r"\s+", " ", EMOJI.sub("", (t or "").replace("*", ""))).strip().lower()


mism = collections.Counter()
examples = collections.defaultdict(list)
rows = {r[0]: r for r in D["items"]}
check("item rows = items in data/", sorted(rows) == sorted(ids), True)
for r in D["items"]:
    i = r[0]
    o = raw[i]
    tests = {
        "lens": r[1] == LENSES.index(lens(i)),
        "url": r[3] == o["url"],
        "date": r[4] == o["date"],
        "source": src_names[r[5]] == source_key(o),
        "signal": r[6] == signal(o),
        "theme": r[7] == theme_of.get(i, -1),
        "current": r[8] == cur_of(i),
        "position": (r[9], r[10]) == ((P[i][0], P[i][1]) if i in P else (None, None)),
    }
    # the page shows a cleaned title: HN without points, talks without the speaker tail, Bluesky the first line
    base = o["title"] if o["title"].strip() else o.get("text", "")
    # a cut title ends in "..." or an ellipsis; a talk title may have lost a leading or trailing speaker name
    t = re.sub(r"(\.\.\.|…)$", "", norm(r[2])).strip()
    tests["title is part of the source title"] = (t == "" and not norm(base)) or t[: max(1, len(t) - 1)] in norm(base)
    for k, good in tests.items():
        if not good:
            mism[k] += 1
            if len(examples[k]) < 4:
                examples[k].append((i, r[2][:50], (o["title"] or o.get("text", ""))[:60]))
for k in ["lens", "url", "date", "source", "signal", "theme", "current", "position", "title is part of the source title"]:
    check(f"item rows with a wrong {k}", mism[k], 0)
    for e in examples[k]:
        print("        e.g.", e)

# ------------------------------------------------------------------ 3. currents, not grouped, themes (select, tooltips)
print("\n3. Currents and themes: totals and placed counts per lens (the 'Light up' list and label tooltips)")
for ci, c in enumerate(cur_json):
    mem = [i for t in c["themes"] for i in theme_list[key_idx[t]]["ids"]]
    tot = [sum(1 for i in mem if lens(i) == L) for L in LENSES]
    pl = [sum(1 for i in mem if lens(i) == L and i in P) for L in LENSES]
    pc = D["currents"][ci]
    check(f"current {ci} {c['name'][:40]!r} name, total, placed", (pc["name"], pc["total"], pc["placed"]), (c["name"], tot, pl))
ng = [i for i in ids if cur_of(i) == -1]
check("not grouped (no current): total per lens", D["not_grouped"]["total"], [sum(1 for i in ng if lens(i) == L) for L in LENSES])
check("not grouped: placed per lens", D["not_grouped"]["placed"], [sum(1 for i in ng if lens(i) == L and i in P) for L in LENSES])
check("not grouped = Other themes plus R1728 only",
      sorted(ng) == sorted([i for t in theme_list if t["other"] for i in t["ids"]] + [i for i in ids if i not in theme_of]), True)
bad_t = 0
for ti, t in enumerate(theme_list):
    pt = D["themes"][ti]
    want = (t["name"], len(t["ids"]), sum(1 for i in t["ids"] if i in P), t["other"], cur_of_theme.get(ti, -1), LENSES.index(t["lens"]))
    got = (pt["name"], pt["total"], pt["placed"], pt["other"], pt["current"], pt["lens"])
    if got != want:
        bad_t += 1
        print("        theme mismatch", ti, got, want)
check("themes with a wrong name, total, placed, Other flag, current or lens (of 59)", bad_t, 0)

# ------------------------------------------------------------------ 4. sources: small maps
print("\n4. The 17 small maps: items, placed, few-items flag, months (dish captions and tooltips)")
by_src = collections.defaultdict(list)
for i in ids:
    by_src[source_key(raw[i])].append(i)
check("sources (17)", sorted(src_names), sorted(by_src))
for s in D["sources"]:
    its = by_src[s["name"]]
    pl = sum(1 for i in its if i in P)
    ms = sorted(raw[i]["date"][:7] for i in its)
    check(f"source {s['name']!r}: total, placed, few items, from, to", (s["total"], s["placed"], s["thin"], s["from"], s["to"]),
          (len(its), pl, pl < M["thin"], ms[0], ms[-1]))

# ------------------------------------------------------------------ 5. ranks (item rows, tooltips)
print("\n5. Ranks within event, venue-year and Hacker News (shown as '#r of n by views, event')")
groups = collections.defaultdict(list)
gkey = {}
for i in ids:
    o = raw[i]
    L = lens(i)
    sig = signal(o)
    if sig is None:
        continue
    if L == "talks":
        g = (source_key(o), "views")
    elif L == "research":
        if VENUE[o["source"]] == "arXiv":
            continue
        g = (f"{VENUE[o['source']]} {o['date'][:4]}", "citations")
    else:
        g = ("Hacker News", "points")
    groups[g].append(sig)
    gkey[i] = g
check("rank groups (19)", sorted((g["name"], g["unit"]) for g in rg), sorted(groups))
bad_r = 0
for i in ids:
    r = rows[i][11]
    if i in gkey:
        g = gkey[i]
        sig = signal(raw[i])
        want = [1 + sum(1 for x in groups[g] if x > sig), len(groups[g]), g]
        got = r and [r[0], r[1], (rg[r[2]]["name"], rg[r[2]]["unit"])]
    else:
        want, got = None, r
    if got != want:
        bad_r += 1
        if bad_r < 5:
            print("        rank mismatch", i, got, want)
check("items with a wrong rank (of 4,907)", bad_r, 0)
no_views = [i for i in ids if lens(i) == "talks" and raw[i].get("views") is None]
nv_other = collections.Counter(source_key(raw[i]) for i in no_views if source_key(raw[i]) != "World's Fair 2025")
print(f"  talks with no view count: {len(no_views)}; outside World's Fair 2025: {sum(nv_other.values())} {dict(nv_other)}")
print("  (before the fix the panel named only arXiv, newsletters, Bluesky, World's Fair 2025; now it is written from meta.unranked)")
unr = collections.Counter(source_key(raw[i]) for i in ids if i not in gkey)
tot_src = collections.Counter(source_key(raw[i]) for i in ids)
want_unr = [[si, unr[s["name"]], tot_src[s["name"]]] for si, s in enumerate(D["sources"]) if unr[s["name"]]]
check("items with no rank, per source [source, no rank, items] (the items sub-line)", M["unranked"], want_unr)
part = [(D["sources"][u[0]]["name"], u[1]) for u in want_unr if u[1] < u[2]]
whole = [D["sources"][u[0]]["name"] for u in want_unr if u[1] == u[2]]
check("sources with no rank at all (sub-line: 'all of ...')", whole, ["World's Fair 2025", "arXiv", "Newsletters", "Bluesky posts"])
check("talks with no view count outside those (sub-line: '18 talks ... NYC 2026 (1), Europe 2026 (7), World's Fair 2026 (10)')",
      (sum(n for _, n in part), part), (18, [("NYC 2026", 1), ("Europe 2026", 7), ("World's Fair 2026", 10)]))

# ------------------------------------------------------------------ 6. label anchors, recomputed with independent code
print("\n6. Label anchors (where each current and theme label sits; tooltip numbers 'obs of n items, lift')")
xy = np.array([P[i] for i in placed_ids], dtype=float)
lens_arr = np.array([lens(i) for i in placed_ids])
lm = {L: lens_arr == L for L in LENSES}
pn = {L: int(lm[L].sum()) for L in LENSES}


def disc_matrix(G, R):
    cen = np.array([[(a + .5) / G, (b + .5) / G] for a in range(G) for b in range(G)])
    out = np.zeros((len(cen), len(xy)), dtype=bool)
    for s in range(0, len(cen), 400):
        c = cen[s:s + 400]
        d2 = ((c[:, None, :] - xy[None, :, :]) ** 2).sum(-1)
        out[s:s + 400] = d2 <= R * R + 1e-15
    return out


def anchor(mask, Mx, min_obs, cap=3.0):
    share = {L: (mask & lm[L]).sum() / pn[L] for L in LENSES}
    size = Mx.sum(1)
    obs = Mx.astype(np.int32) @ mask.astype(np.int32)
    exp = sum(Mx.astype(np.int32) @ lm[L].astype(np.int32) * share[L] for L in LENSES)
    best = None
    for k in range(len(Mx)):
        if size[k] < min_obs or obs[k] < min_obs:
            continue
        lift = obs[k] / exp[k]
        if lift <= 1:
            continue
        sc = obs[k] * math.log(min(lift, cap))
        if best is None or sc > best[0] + 1e-12:
            best = (sc, k, lift)
    fb = best is None
    if fb:
        k = int(np.argmax(obs))
        best = (0, k, obs[k] / exp[k])
    _, k, lift = best
    sel = Mx[k] & mask
    m = xy[sel].mean(0)
    return {"x": round(float(m[0]), 4), "y": round(float(m[1]), 4), "obs": int(obs[k]), "n": int(size[k]),
            "lift": round(float(lift), 2), "fallback": fb}


A = M["anchor"]
Mc = disc_matrix(A["cur_grid"], A["cur_r"])
cur_arr = np.array([cur_of(i) for i in placed_ids])
anchors_c = []
for ci in range(len(cur_json)):
    a = anchor(cur_arr == ci, Mc, A["cur_min"], A["lift_cap"])
    anchors_c.append(a)
    check(f"current {ci} anchor", D["currents"][ci]["anchor"], a)
check("not grouped anchor", D["not_grouped"]["anchor"], anchor(cur_arr == -1, Mc, A["cur_min"], A["lift_cap"]))
del Mc
Mt = disc_matrix(A["theme_grid"], A["theme_r"])
th_arr = np.array([theme_of.get(i, -1) for i in placed_ids])
bad_a, fb = 0, []
for ti in range(len(theme_list)):
    a = anchor(th_arr == ti, Mt, A["theme_min"], A["lift_cap"])
    if a["fallback"]:
        fb.append(theme_list[ti]["name"][:30])
    if a != D["themes"][ti]["anchor"]:
        bad_a += 1
        print("        theme anchor mismatch", ti, D["themes"][ti]["anchor"], a)
del Mt
check("theme anchors that differ (of 59)", bad_a, 0)
check("themes too spread for an anchor (foot says this count)", sum(t["anchor"]["fallback"] for t in D["themes"]), len(fb))
print("  the spread themes:", fb)
print("  sample of tooltip lines the page writes for current labels:")
for ci in [0, 3, 7, 10, 12]:
    a = anchors_c[ci]
    print(f"      {cur_json[ci]['name'][:40]!r}: {sum(D['currents'][ci]['placed'])} items on the map; {a['obs']} of the {a['n']} items around it, "
          f"{js_fixed(a['lift'], 1)} times")

# ------------------------------------------------------------------ 7. the starting box (first screen)
print("\n7. The starting box: the numbers on the first screen")
three = [ci for ci in range(len(cur_json)) if all(n > 0 for n in D["currents"][ci]["placed"])]
big = max(three, key=lambda ci: (sum(D["currents"][ci]["placed"]), -ci))
check("box current: largest current with all three lenses", M["box"]["current"], big)
a = anchors_c[big]
box = [round(a["x"] - .07, 4), round(a["y"] - .07, 4), round(a["x"] + .07, 4), round(a["y"] + .07, 4)]
check("box = that current's anchor +- 0.07", M["box"]["bbox"], box)
inb = (xy[:, 0] >= box[0]) & (xy[:, 0] <= box[2]) & (xy[:, 1] >= box[1]) & (xy[:, 1] <= box[3])
nb = [int((inb & lm[L]).sum()) for L in LENSES]
check("box items per lens (99 talks, 81 papers, 25 news)", M["box"]["lens"], nb)
print(f"  recomputed: {sum(nb)} items in the box (the box tag and the big number say 205)")
check("box total (205)", 205, sum(nb))
for l, L in enumerate(LENSES):
    s = nb[l] / pn[L]
    shown = {"talks": "7.4%", "research": "3.1%", "news": "2.7%"}[L]
    check(f"share of {L} in the box, shown as {shown} of {pn[L]:,}", shown, pct_js(s))
ng_in = int((inb & (cur_arr == -1)).sum())
check("'11 of the 205 are not grouped by the model'", 11, ng_in)
mix = layout["check"]["mix15_2d"]
lo, hi = round(100 * min(mix[L]["ratio"] for L in LENSES)), round(100 * max(mix[L]["ratio"] for L in LENSES))
check("panel caveat 'about 53 to 71%' (from layout.json check, recomputed in section 9)", "53 to 71", f"{lo} to {hi}")

# lift rows
print("  'More here than across the map' (lift rows; the screenshot shows the first four):")
cur_pl = {ci: [int(((cur_arr == ci) & lm[L]).sum()) for L in LENSES] for ci in list(range(len(cur_json))) + [-1]}
rows_c = []
for ci in set(cur_arr[inb].tolist()):
    obs = int((inb & (cur_arr == ci)).sum())
    exp = sum(nb[l] * cur_pl[ci][l] / pn[L] for l, L in enumerate(LENSES))
    rows_c.append(("c", ci, obs, exp, obs / exp))
rows_t = []
for ti in set(th_arr[inb].tolist()):
    if ti < 0:
        continue
    L = theme_list[ti]["lens"]
    obs = int((inb & (th_arr == ti)).sum())
    exp = nb[LENSES.index(L)] * int(((th_arr == ti)).sum()) / pn[L]
    rows_t.append(("t", ti, obs, exp, obs / exp))


def over(rs, k):
    rs = [r for r in rs if r[2] >= M["lift_min"] and r[4] >= M["lift_floor"]]
    return sorted(rs, key=lambda r: (-r[4], -r[2], r[1]))[:k]


lift_rows = over(rows_c, 3) + over(rows_t, 5)
for r in lift_rows:
    name = cur_json[r[1]]["name"] if r[0] == "c" else theme_list[r[1]]["name"].split(":")[0]
    print(f"      {r[0]} {name[:55]:55} {js_fixed(r[4], 1)}x  {r[2]}  (expected {r[3]:.1f})")
shown = [("Generation is cheap, understanding is expensive", "3.5", 112), ("Vibe coding and the shifting work of software", "12.9", 33),
         ("The harness is the product", "7.3", 11), ("The harness matters more than the model", "3.7", 34)]
for (nm, x, n), r in zip(shown, lift_rows):
    name = cur_json[r[1]]["name"] if r[0] == "c" else theme_list[r[1]]["name"].split(":")[0]
    check(f"lift row in the screenshot {nm[:40]!r}", (nm, x, n), (name, js_fixed(r[4], 1), r[2]))

# the line naming the starting box, and the top talk, paper and news item in it (added with the fix pass)
check("starting box line: 'Where the current \"Generation is cheap, understanding is expensive\" gathers most'",
      D["currents"][M["box"]["current"]]["name"], cur_json[big]["name"])


def page_sorted(its):
    """the page's byRank: (rank - 1) / group size, no rank last; then signal, larger first; then newest; then id"""
    def rk(i):
        g = gkey.get(i)
        return sum(1 for x in groups[g] if x > signal(raw[i])) / len(groups[g]) if g else 2
    out = sorted(its)                                                 # id, as JS compares strings
    out = sorted(out, key=lambda i: raw[i]["date"], reverse=True)     # newest first (stable)
    return sorted(out, key=lambda i: (rk(i), -(signal(raw[i]) or 0)))


in_box_ids = [i for i, b in zip(placed_ids, inb) if b]
top3 = [page_sorted([i for i in in_box_ids if lens(i) == L])[0] for L in LENSES]
print("  top in the starting box:", [(i, raw[i]["title"][:50]) for i in top3])
check("top talk, paper and news item in the starting box (shown in the panel, node run of the page)", ["T710", "R54", "N72"], top3)

# per-source share in the starting box (dish captions)
print("  small-map captions for the starting box ('x% in box . n'):")
src_arr = np.array([source_key(raw[i]) for i in placed_ids])
for s in D["sources"]:
    n = int((inb & (src_arr == s["name"])).sum())
    print(f"      {s['name']:20} {pct_js(n / s['placed'])} in box . {n}   (of {s['placed']})")

# ------------------------------------------------------------------ 8. words found by code
print("\n8. Words: per-item word lists, document counts, cells (zoom level 'Words') and the box's words")
vocab = D["vocab"]
df = np.array(D["df"])
check("vocabulary size (2,627 in notes)", M["n_vocab"], len(vocab))
counted = [i for i in placed_ids if not raw[i]["source"].startswith("Bluesky:")]
cnt = collections.Counter(t for i in counted for t in rows[i][12])
check("df of every word = number of counted titles whose list holds it", all(cnt[t] == df[t] for t in range(len(vocab))), True)
check("every word in at least min_df 3 titles", int(df.min()) >= M["cells"]["min_df"], True)
check("no Bluesky or unplaced item has words", sum(1 for i in ids if (i not in counted) and rows[i][12]), 0)
TOK = re.compile(layout["params"]["tfidf"]["token_pattern"])


def toks(text):
    t = (text or "").lower().replace("’", "'").replace("‘", "'")
    t = re.sub(r"\bcan't\b", "can not", t)
    t = re.sub(r"\bwon't\b", "will not", t)
    t = re.sub(r"n't\b", " not", t)
    t = re.sub(r"'(s|re|ve|ll|d|m)\b", "", t)
    return TOK.findall(t)


miss, miss_ex = 0, []
for i in counted:
    tk = set(toks(raw[i]["title"]))
    for t in rows[i][12]:
        if not all(w in tk for w in vocab[t].split()):
            miss += 1
            if len(miss_ex) < 4:
                miss_ex.append((i, vocab[t], raw[i]["title"][:60]))
check("words listed for an item that are not in its source title", miss, 0)
for e in miss_ex:
    print("        e.g.", e)
uni = {w: k for k, w in enumerate(vocab) if " " not in w}
fn, fn_ex = 0, []
for i in counted:
    if lens(i) != "research" and raw[i]["source"] != "Hacker News":
        continue
    title = HN_PTS.sub("", raw[i]["title"])
    have = set(rows[i][12])
    for w in set(toks(title)):
        if w in uni and uni[w] not in have:
            fn += 1
            if len(fn_ex) < 4:
                fn_ex.append((i, w, title[:60]))
check("paper and HN titles holding a vocabulary word that their list misses", fn, 0)
for e in fn_ex:
    print("        e.g.", e)

prior = M["cells"]["prior"] * df.astype(float)
a0 = prior.sum()
term_rows = {i: rows[i][12] for i in counted}


def words(members, k):
    yi = np.zeros(len(vocab))
    for i in members:
        for t in term_rows.get(i, []):
            yi[t] += 1
    ni, nj = yi.sum(), df.sum() - yi.sum()
    yj = df - yi
    with np.errstate(divide="ignore", invalid="ignore"):
        delta = np.log((yi + prior) / (ni + a0 - yi - prior)) - np.log((yj + prior) / (nj + a0 - yj - prior))
        z = delta / np.sqrt(1 / (yi + prior) + 1 / (yj + prior))
    cand = [t for t in range(len(vocab)) if yi[t] >= M["cells"]["min_in"] and z[t] >= M["cells"]["z"]]
    cand.sort(key=lambda t: (-z[t], t))
    out, keys, ws = [], set(), set()
    for t in cand:
        key = " ".join(w[:-1] if w.endswith("s") and len(w) > 3 else w for w in vocab[t].split())
        if key in keys or (" " not in key and key in ws):
            continue
        out.append([t, int(yi[t]), round(float(z[t]), 2)])
        keys.add(key)
        ws.update(key.split())
        if len(out) == k:
            break
    return out


bad_c, n_c, sample = 0, 0, []
for g in M["cells"]["grids"]:
    cx = np.minimum((xy[:, 0] * g).astype(int), g - 1)
    cy = np.minimum((xy[:, 1] * g).astype(int), g - 1)
    want = []
    for key in sorted(set(zip(cx.tolist(), cy.tolist()))):
        mem_idx = np.where((cx == key[0]) & (cy == key[1]))[0]
        mem = [placed_ids[k] for k in mem_idx]
        titled = [i for i in mem if i in term_rows]
        if len(titled) < M["cells"]["min"]:
            continue
        ts = words(titled, M["cells"]["per_cell"])
        if not ts:
            continue
        m = xy[mem_idx].mean(0)
        want.append([key[0], key[1], len(mem), len(titled), round(float(m[0]), 4), round(float(m[1]), 4), ts])
    got = D["cells"][str(g)]
    check(f"cells with words at {g} x {g} (75 and 155 in notes)", len(got), len(want))
    gd = {(c[0], c[1]): c for c in got}
    for c in want:
        n_c += 1
        p = gd.get((c[0], c[1]))
        if p is None or p[:4] != c[:4] or abs(p[4] - c[4]) > 0.00015 or abs(p[5] - c[5]) > 0.00015 or [t[:2] for t in p[6]] != [t[:2] for t in c[6]] or \
                any(abs(a[2] - b[2]) > 0.011 for a, b in zip(p[6], c[6])):
            bad_c += 1
            if bad_c < 5:
                print("        cell mismatch", g, p, c)
        elif len(sample) < 8 and len(mem) and c[2] > 30:
            sample.append((g, c))
check(f"cells whose items, titles, centre (to 0.0001, a rounding of the mean) or words differ (of {n_c})", bad_c, 0)
print("  sample cell tooltips ('word in n of N titles here'):")
for g, c in sample[:6]:
    print(f"      {g}x{g} cell {c[0]},{c[1]}: {c[2]} items; " + ", ".join(f"{vocab[t]} in {n} of {c[3]}" for t, n, _ in c[6]))
bw = words([placed_ids[k] for k in np.where(inb)[0] if placed_ids[k] in term_rows], 10)
check("starting box words (top 10, with counts)", [[vocab[t], n] for t, n, _ in M["box"]["terms"]], [[vocab[t], n] for t, n, _ in bw])
print("  the panel shows the first 8:", ", ".join(f"{vocab[t]} {n}" for t, n, _ in bw[:8]))
print(f"  titles in the starting box: {sum(1 for k in np.where(inb)[0] if placed_ids[k] in term_rows)} (the words sub-line)")

# ------------------------------------------------------------------ 9. hexagons
print("\n9. Hexagons on the small maps (independent nearest-centre binning)")
s = M["hex"]["s"]
check("hexagon width is one 20th of the map", round(s * math.sqrt(3), 6), round(1 / 20, 6))


def hex_nearest(x, y):
    r0 = round(y / (1.5 * s))
    q0 = round(x / (s * math.sqrt(3)) - r0 / 2)
    best = None
    for r in range(r0 - 2, r0 + 3):
        for q in range(q0 - 2, q0 + 3):
            cx_, cy_ = s * math.sqrt(3) * (q + r / 2), s * 1.5 * r
            d = (cx_ - x) ** 2 + (cy_ - y) ** 2
            if best is None or d < best[0]:
                best = (d, q, r)
    return best[1], best[2]


hx = [hex_nearest(*P[i]) for i in placed_ids]
ghost = collections.Counter(hx)
check("ghost hexagons (all placed items)", sorted(map(tuple, D["ghost"])), sorted((q, r, c) for (q, r), c in ghost.items()))
bad_h = 0
for s_ in D["sources"]:
    c = collections.Counter(h for h, i in zip(hx, placed_ids) if source_key(raw[i]) == s_["name"])
    if sorted(map(tuple, s_["hex"])) != sorted((q, r, n) for (q, r), n in c.items()):
        bad_h += 1
        print("        hex mismatch", s_["name"])
check("small maps whose hexagon counts differ (of 17)", bad_h, 0)

# ------------------------------------------------------------------ 10. neighbour mixing and theme agreement
print("\n10. Mixing and theme agreement among the 15 nearest neighbours on the map (panel caveat and foot)")


def knn(pts, k):
    out = np.zeros((len(pts), k), dtype=int)
    for s0 in range(0, len(pts), 500):
        d2 = ((pts[s0:s0 + 500, None, :] - pts[None, :, :]) ** 2).sum(-1)
        for r in range(d2.shape[0]):
            d2[r, s0 + r] = np.inf
        idx = np.argpartition(d2, k, axis=1)[:, :k]
        out[s0:s0 + 500] = idx
    return out


nn = knn(xy, 15)
n_ok = len(placed_ids)
for L in LENSES:
    m = lm[L]
    other = (lens_arr[nn[m]] != L).mean()
    exp = 1 - (m.sum() - 1) / (n_ok - 1)
    ratio = other / exp
    check(f"mixing ratio {L} (layout.json check)", mix[L]["ratio"], round(float(ratio), 3), tol=0.01)
    shown = {"talks": "62%", "research": "53%", "news": "71%"}[L]
    check(f"foot: '{shown} of random' for {L}", shown, pct_js(ratio))
th_key = np.array([theme_list[theme_of[i]]["key"] if i in theme_of else "" for i in placed_ids])
th_other = np.array([theme_list[theme_of[i]]["other"] if i in theme_of else True for i in placed_ids])
for L in LENSES:
    idx = np.where(lm[L])[0]
    nnL = knn(xy[idx], 15)
    sel = ~th_other[idx]
    same = th_key[idx][nnL] == th_key[idx][:, None]
    agree = same[sel].mean()
    check(f"theme agreement {L} (layout.json check)", layout["check"]["theme15_2d"][L], round(float(agree), 3), tol=0.01)
    shown = {"talks": "20%", "research": "29%", "news": "13%"}[L]
    check(f"foot: theme agreement {L} shown as {shown}", shown, pct_js(agree))

# ------------------------------------------------------------------ 11. method numbers in the foot
print("\n11. Method numbers in the foot: compared with layout.json params (UMAP and TF-IDF are not redone here)")
lp = layout["params"]
check("TF-IDF terms (19,795)", M["layout"]["vocab"], lp["vocab"])
check("SVD dimensions (100)", M["layout"]["svd_dims"], lp["svd_dims"])
check("UMAP params", M["layout"]["umap"], lp["umap"])
check("layout script", M["layout"]["script"], layout["script"])
check("data.json bounds = extent of layout points", M["bounds"],
      [round(float(xy[:, 0].min()), 4), round(float(xy[:, 1].min()), 4), round(float(xy[:, 0].max()), 4), round(float(xy[:, 1].max()), 4)])

# ------------------------------------------------------------------ 12. per-mark sample spread across views
print("\n12. Per-mark sample, spread across the views (recomputed from data/ above, printed as the page would show it)")
rng = np.random.default_rng(6)
pick = [placed_ids[k] for k in rng.choice(len(placed_ids), 12, replace=False)]
pick += ["T1", "R1", "N1", "N3"]
for i in pick:
    o = raw[i]
    rk = ""
    if i in gkey:
        g = gkey[i]
        rk = f"#{1 + sum(1 for x in groups[g] if x > signal(o))} of {len(groups[g])} by {g[1]}, {g[0]}"
    r = rows[i]
    page_rk = ""
    if r[11]:
        page_rk = f"#{r[11][0]} of {r[11][1]} by {rg[r[11][2]]['unit']}, {rg[r[11][2]]['name']}"
    check(f"item {i} source, signal, rank", (src_names[r[5]], r[6], page_rk), (source_key(o), signal(o), rk))
for ti in [0, 16, 27, 42, 50]:
    t = theme_list[ti]
    check(f"theme option {t['name'][:35]!r} ({lens(t['ids'][0])}) placed", D["themes"][ti]["placed"], sum(1 for i in t["ids"] if i in P))

print("\n" + "=" * 100)
print(f"RESULT: {len(OK)} checks match, {len(BAD)} do not.")
for b in BAD:
    print("  MISMATCH:", b)
