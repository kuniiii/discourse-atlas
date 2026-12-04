#!/usr/bin/env python3
"""Independent check of proposal 09 News Week by Week, written by its critic (who did not build it).

Updated after the fixes of 30 Nov 2026, only to follow what the page now says on purpose (every recomputation is
unchanged and still independent):
- cell tooltip: "Chance gives lo to hi in N of 100 such weeks", N = the cell's real coverage (was a fixed 95);
  data.json carries it per cell as `cover`, checked here against 1 - P(outside) from math.comb;
- legend: "chance range, in stories (at least 95%)";
- row tooltip themes: counted over the 13 full weeks, the window of the row's headline, and checked to add up to it;
- caption: "chance gives that many or more about 1 in N times";
- lede: the new wording with "most weeks stay inside it";
- "What this cannot show": "what scored 150 points or more on Hacker News";
- stats.sw.fam_as_filed: now from the sorted file's own source labels, checked here;
- expected values: build.py now stores e at full precision, so the one-decimal check compares the exact n x p.

Recomputes from the source files in data/ (news.jsonl, talks.jsonl, research.jsonl, themes-*.json, currents.json,
sorted-2026-11-30.json) every number the page shows, and compares it with proposals/09-news-weeks/data.json.
It reads nothing from data/derived/ and imports nothing from scripts/ or build.py. The binomial is computed here
with math.comb (build.py uses scipy). The sorted-week matching is re-implemented from the rule stated in the
notes (url, linked page, title without points), and the 14 items it cannot match are searched again with
looser keys to test the claim "not in the corpus".

Then it renders the assembled page (index.html) in jsdom (no layout: canvas text width, getBBox and
scrollIntoView are stubbed), drives the week cursor through all 14 weeks, hovers every cell, a sample of dots,
every row label and context cell, and compares the rendered sentences, readouts, tooltips, lists and counts with
sentences built from the numbers recomputed here.

Run: .venv/bin/python scripts/verify/verify_09.py > proposals/09-news-weeks/verify.txt
"""
import collections
import datetime as dt
import difflib
import json
import math
import os
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
PAGE = ROOT / "proposals/09-news-weeks"

MISMATCH, NOTES, ROUND = [], [], []
CHECKS = [0]


def check(name, got, want):
    """got = recomputed here, want = what the page / data.json has."""
    CHECKS[0] += 1
    ok = got == want
    if not ok:
        MISMATCH.append(f"{name}: page/data.json {want!r}, recomputed {got!r}")
    return ok


def close(name, got, want, rel=2e-3):
    CHECKS[0] += 1
    ok = want is not None and abs(got - want) <= rel * max(abs(got), abs(want), 1e-12)
    if not ok:
        MISMATCH.append(f"{name}: page/data.json {want!r}, recomputed {got!r}")
    return ok


def rc(name, page, mine):
    """rendered-page check: page value first."""
    return check(name, mine, page)


def section(t):
    print(f"\n== {t} ==")


def jl(name):
    return [json.loads(l) for l in open(DATA / name)]


def norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("​", "")).strip()


PTS = re.compile(r"\s*\((\d+) points?\)\s*$")
NEWSLETTERS = {"Simon Willison", "Latent Space", "Interconnects (Nathan Lambert)", "Import AI (Jack Clark)",
               "AINews (smol.ai): daily recap of AI X, Reddit, Discord", "One Useful Thing (Ethan Mollick)"}


def family(src):
    if src == "Hacker News":
        return "h"
    if src in NEWSLETTERS:
        return "n"
    if src.startswith("Bluesky:"):
        return "b"
    raise ValueError(src)


def monday(d):
    D = dt.date.fromisoformat(d)
    return (D - dt.timedelta(days=D.weekday())).isoformat()


MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fday(s):           # Atlas.fmt.month: "2026-11-23" -> "23 Nov 2026", "2025-02" -> "Feb 2025"
    p = s.split("-")
    return f"{int(p[2])} {MON[int(p[1]) - 1]} {p[0]}" if len(p) == 3 else f"{MON[int(p[1]) - 1]} {p[0]}"


def sday(s):
    return f"{int(s[8:10])} {MON[int(s[5:7]) - 1]}"


def i_(n):
    return f"{round(n):,}"


def e1(x):              # JS toFixed(1): one rounding of the full-precision value
    return f"{x:.1f}"


def pct(k, n):
    return f"{100 * k / n:.1f}%"


# ------------------------------------------------------------------ the source files
news = jl("news.jsonl")
talks = jl("talks.jsonl")
papers = jl("research.jsonl")
themes = {lens: json.load(open(DATA / f"themes-{lens}.json")) for lens in ("news", "talks", "research")}
cur = json.load(open(DATA / "currents.json"))
currents = cur["currents"]
cname = [c["name"] for c in currents]
sw_file = json.load(open(DATA / "sorted-2026-11-30.json"))
D = json.load(open(PAGE / "data.json"))
ST = D["stats"]

theme_of = {}
for lens, T in themes.items():
    for k, t in enumerate(T["themes"]):
        for i in t["ids"]:
            assert i not in theme_of
            theme_of[i] = f"{lens}:{k}"
cur_of_theme = collections.defaultdict(list)
for ci, c in enumerate(currents):
    for tk in c["themes"]:
        cur_of_theme[tk].append(ci)
multi = {tk: v for tk, v in cur_of_theme.items() if len(v) > 1}


def cur_of(i):
    v = cur_of_theme.get(theme_of.get(i), [])
    return v[0] if v else None


section("Source files")
print(f"news {len(news)}, talks {len(talks)}, papers {len(papers)}; themes in two currents: {len(multi)}")
check("themes in more than one current", len(multi), 0)

byid = {r["id"]: r for r in news}
for r in news:
    r["fam"] = family(r["source"])
    m = PTS.search(r["title"] or "")
    r["pts"] = int(m.group(1)) if m else None
    r["wk"] = monday(r["date"])
    r["row"] = cur_of(r["id"])
hn = [r for r in news if r["fam"] == "h"]
famc = collections.Counter(r["fam"] for r in news)
print(f"families: {dict(famc)}; HN without points: {sum(1 for r in hn if r['pts'] is None)}")
check("HN stories", len(hn), ST["hn"])
check("newsletter items", famc["n"], ST["nl"])
check("Bluesky posts", famc["b"], ST["bs"])
check("all HN have points >= 150", all(r["pts"] and r["pts"] >= 150 for r in hn), True)

# ------------------------------------------------------------------ weeks
section("Weeks (Monday start)")
weeks = sorted({r["wk"] for r in news})
last_day = max(r["date"] for r in news)
full = [w for w in weeks if (dt.date.fromisoformat(last_day) - dt.date.fromisoformat(w)).days >= 6]
check("number of weeks", len(weeks), len(D["weeks"]))
check("full weeks", len(full), ST["n_weeks"])
for k, w in enumerate(weeks):
    W = D["weeks"][k]
    c = collections.Counter(r["fam"] for r in news if r["wk"] == w)
    check(f"week {w} start", w, W["start"])
    check(f"week {w} HN", c["h"], W["hn"])
    check(f"week {w} newsletters", c["n"], W["nl"])
    check(f"week {w} Bluesky", c["b"], W["bs"])
    check(f"week {w} full", w in full, W["full"])
hn_week = [sum(1 for r in hn if r["wk"] == w) for w in full]
N13 = sum(hn_week)
print("HN per full week:", hn_week, "total", N13, "; one-day week:", weeks[-1], sum(1 for r in hn if r["wk"] == weeks[-1]))
check("HN in 13 full weeks", N13, ST["hn_full"])
check("week min", min(hn_week), ST["hn_week_min"])
check("week max", max(hn_week), ST["hn_week_max"])
check("news first day", min(r["date"] for r in news), ST["news_first"])
check("news last day", last_day, ST["news_last"])

# ------------------------------------------------------------------ rows
section("Rows (current of the story's news theme)")
n13 = collections.Counter(r["row"] for r in hn if r["wk"] in full)
row_keys = sorted([k for k in n13 if k is not None], key=lambda k: (-n13[k], k)) + [None]
dot_rows = [r for r in D["rows"] if r["kind"] in ("hn", "none")]
check("dot rows", len(row_keys), len(dot_rows))
check("rows (n_rows)", len(row_keys), ST["n_rows"])
for k, rk in enumerate(row_keys):
    R = dot_rows[k]
    name = "Fits no current" if rk is None else cname[rk]
    check(f"row {k} name/order", name, R["name"])
    check(f"row {k} stories in 13 weeks", n13[rk], R["n13"])
    close(f"row {k} share p", n13[rk] / N13, R["p"], 1e-4)
    in_row = [r for r in news if r["row"] == rk]
    check(f"row {k} HN all weeks", sum(1 for r in in_row if r["fam"] == "h"), R["hn_all"])
    check(f"row {k} layer items", sum(1 for r in in_row if r["fam"] != "h"), R["layer_all"])
    th = collections.Counter(theme_of[r["id"]] for r in in_row if r["fam"] == "h" and r["wk"] in full)   # 13 full weeks
    th_name = {f"news:{j}": t["name"] for j, t in enumerate(themes["news"]["themes"])}
    check(f"row {k} themes", sorted([[t, th_name[t], n] for t, n in th.items()]), sorted(R["themes"]))
    check(f"row {k} theme counts add up to the row's 13-week stories", sum(th.values()), R["n13"])
    tk = sum(1 for t in talks if cur_of(t["id"]) == rk)
    pk = sum(1 for p in papers if cur_of(p["id"]) == rk)
    check(f"row {k} talks in row", tk, R["talks"])
    check(f"row {k} papers in row", pk, R["papers"])
    if rk is not None:
        check(f"row {k} talks vs currents.json counts", tk, currents[rk]["counts"].get("talks", 0))
        check(f"row {k} papers vs currents.json counts", pk, currents[rk]["counts"].get("research", 0))
    print(f"  {name[:48]:48} 13wk {n13[rk]:4d} ({100 * n13[rk] / N13:4.1f}%), all {sum(1 for r in in_row if r['fam'] == 'h')}, "
          f"talks {tk} ({pct(tk, len(talks))}), papers {pk} ({pct(pk, len(papers))})")
check("talks total", len(talks), ST["talks_n"])
check("papers total", len(papers), ST["papers_n"])
check("talk months", [min(t["date"][:7] for t in talks), max(t["date"][:7] for t in talks)], ST["talk_dates"])
check("paper dates", [min(p["date"] for p in papers), max(p["date"] for p in papers)], ST["paper_dates"])


# ------------------------------------------------------------------ the band, with math.comb
def pmf(n, p):
    return [math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(n + 1)]


section("Cells: count, expected, band, tails, flags (all 130, plus the one-day column)")
cells = {}
for k, rk in enumerate(row_keys):
    p = n13[rk] / N13
    for w_i, w in enumerate(weeks):
        ids = [r for r in hn if r["row"] == rk and r["wk"] == w]
        C = dot_rows[k]["cells"][w_i]
        kk = len(ids)
        check(f"cell {k},{w} k", kk, C["k"])
        got_ids = sorted(ids, key=lambda r: (-r["pts"], r["date"], int(r["id"][1:])))
        check(f"cell {k},{w} story ids, most points first", [r["id"] for r in got_ids], [D["news"][j][0] for j in C["ids"]])
        lay = sorted(r["id"] for r in news if r["row"] == rk and r["wk"] == w and r["fam"] != "h")
        check(f"cell {k},{w} layer ids", lay, sorted(D["news"][j][0] for j in C["layer"]))
        if w not in full:
            check(f"cell {k},{w} one-day has no band", C.get("hi"), None)
            continue
        n = sum(1 for r in hn if r["wk"] == w)
        f = pmf(n, p)
        upper = [sum(f[j:]) for j in range(n + 1)]      # P(X >= j)
        lower = [sum(f[:j + 1]) for j in range(n + 1)]  # P(X <= j)
        inside = [j for j in range(n + 1) if upper[j] >= 0.025 and lower[j] >= 0.025]
        lo, hi = min(inside), max(inside)
        p_hi, p_lo = upper[kk], lower[kk]
        p2 = min(1.0, 2 * min(p_hi, p_lo))
        flag = "high" if p_hi < 0.025 else "low" if p_lo < 0.025 else None
        p_out = sum(f[j] for j in range(n + 1) if j < lo or j > hi)
        cells[(k, w_i)] = dict(k=kk, n=n, e=n * p, lo=lo, hi=hi, p_hi=p_hi, p_lo=p_lo, p2=p2, flag=flag, p_out=p_out,
                               surv=p2 * 130 < 0.05, top=got_ids[0] if got_ids else None)
        check(f"cell {k},{w} n", n, C["n"])
        close(f"cell {k},{w} expected", n * p, C["e"], 5e-3)
        check(f"cell {k},{w} band lo", lo, C["lo"])
        check(f"cell {k},{w} band hi", hi, C["hi"])
        close(f"cell {k},{w} P(X>=k)", p_hi, C["p_hi"])
        close(f"cell {k},{w} P(X<=k)", p_lo, C["p_lo"])
        close(f"cell {k},{w} two-sided p", p2, C["p2"])
        check(f"cell {k},{w} flag", flag, C["flag"])
        check(f"cell {k},{w} survives", p2 * 130 < 0.05, C["survives"])
        close(f"cell {k},{w} coverage of the band", 1 - p_out, C.get("cover"), 1e-5)
check("cells", len(cells), ST["n_cells"])
high = [(k, w) for (k, w), c in cells.items() if c["flag"] == "high"]
low = [(k, w) for (k, w), c in cells.items() if c["flag"] == "low"]
surv = [(k, w) for (k, w), c in cells.items() if c["surv"]]
chance_out = sum(c["p_out"] for c in cells.values())
cover = [1 - c["p_out"] for c in cells.values()]
check("high cells", sorted(high), sorted((x["row"], x["week"]) for x in ST["high"]))
check("low cells", sorted(low), sorted((x["row"], x["week"]) for x in ST["low"]))
check("cells that survive Bonferroni", surv, [(x["row"], x["week"]) for x in ST["survive"]])
close("chance would put outside", chance_out, ST["chance_out"], 2e-3)
check("nominal outside", round(130 * 0.05, 2), ST["nominal_out"])
for (k, w) in high + low:
    c = cells[(k, w)]
    print(f"  {c['flag']:4} {dot_rows[k]['name'][:40]:40} week of {weeks[w]}: {c['k']} vs {c['e']:.2f} expected "
          f"(band {c['lo']} to {c['hi']}), P(X>=k) {c['p_hi']:.4g}, P(X<=k) {c['p_lo']:.4g}, two-sided p x 130 = {130 * c['p2']:.3g}")
print(f"  outside under chance: {chance_out:.3f} of 130 (nominal 6.5); real coverage of the '95%' band per cell: "
      f"{min(cover):.3f} to {max(cover):.3f}, mean {sum(cover) / len(cover):.3f}")
pois = 1 - sum(math.exp(-chance_out) * chance_out ** j / math.factorial(j) for j in range(6))
print(f"  P(6 or more outside | Poisson({chance_out:.2f})) = {pois:.3f} (notes.md says about 13%)")
J = cells[surv[0]]
print(f"  the jump: P(X>=12) = {J['p_hi']:.4g} -> about 1 in {float(f'{1 / J['p_hi']:.2g}'):,.0f}")
mrow = row_keys.index(cname.index("Machines that improve themselves and make discoveries"))
check("machines cell row/week", (mrow, weeks.index("2026-11-16")), (ST["machines_week"]["row"], ST["machines_week"]["week"]))

# ------------------------------------------------------------------ points
section("Points")
pts = [r["pts"] for r in hn]
bins = [sum(1 for x in pts if 150 <= x < 500), sum(1 for x in pts if 500 <= x < 1000), sum(1 for x in pts if x >= 1000)]
check("points bins", bins, ST["bin_counts"])
check("min points", min(pts), ST["min_points"])
check("max points", max(pts), ST["max_points"])
print(f"  bins {bins}, min {min(pts)}, max {max(pts)}")

# ------------------------------------------------------------------ every item the page lists, against news.jsonl
section("Every news item in data.json against news.jsonl (id, family, title, url, article url, date, points)")
bad = []
FAMS = {"h": "HN"}
for row in D["news"]:
    nid, fam, title, url, ext, date, p, label, theme = row
    r = byid.get(nid)
    if r is None:
        bad.append((nid, "missing")); continue
    raw_t = norm(PTS.sub("", r["title"])) if r["fam"] == "h" else norm(r["title"])
    first = next((norm(x) for x in r["text"].replace("**", "").replace("__", "").split("\n") if norm(x)), "")
    t_ok = (title == raw_t) if raw_t else first.startswith(title[:-3].rstrip() if title.endswith("...") else title)
    text = (r["text"] or "").strip()
    want_ext = text if re.match(r"^https?://\S+$", text) and text != r["url"] else None
    for nm, got, w in (("family", r["fam"], fam), ("url", r["url"], url), ("article url", want_ext, ext), ("date", r["date"], date),
                       ("points", r["pts"], p), ("theme", theme_of.get(nid), theme), ("title", True, t_ok)):
        CHECKS[0] += 1
        if got != w:
            bad.append((nid, nm, w, got))
check("news items in data.json", len(D["news"]), len(news))
check("news item field mismatches", len(bad), 0)
for b in bad[:10]:
    print("  ", b)
print(f"  {len(D['news'])} items checked, {len(bad)} field mismatches")

# ------------------------------------------------------------------ sorted week
section("Sorted week: matching, verdicts, blocks")
by_url = {r["url"]: r for r in news}
by_link = {r["text"].strip(): r for r in news if re.match(r"^https?://\S+$", (r["text"] or "").strip())}
by_title = {norm(PTS.sub("", r["title"])).lower(): r for r in news if norm(r["title"])}


def match(it):
    t = norm(PTS.sub("", it.get("title", ""))).lower()
    return by_url.get(it.get("url")) or by_link.get(it.get("url")) or (by_title.get(t) if t else None)


SW, BLK, verd = [], [], collections.Counter()
relabel = []
for kind, blocks in (("current", sw_file["sorted"]), ("candidate", sw_file["new"])):
    for b in blocks:
        name = b["current"] if kind == "current" else b["name"]
        ci = cname.index(name) if kind == "current" else None
        items = []
        for it in b["items"]:
            m = match(it)
            if m:
                v = ("same" if m["row"] == ci else "other" if m["row"] is None else "different") if kind == "current" else \
                    ("other" if m["row"] is None else "different")
                if kind == "current":
                    verd[v] += 1
                filed = "h" if it.get("source") == "Hacker News" else "b" if it.get("source", "").startswith("Bluesky") else "n"
                if filed != m["fam"]:
                    relabel.append((it["title"], it.get("source"), m["source"]))
                items.append(dict(title=it["title"], url=m["url"], fam=m["fam"], id=m["id"], v=v,
                                  other=cname[m["row"]] if v == "different" else None, date=m["date"]))
            else:
                src = it.get("source", "")
                items.append(dict(title=it["title"], url=it["url"], fam="h" if src == "Hacker News" else "b" if src.startswith("Bluesky") else "n",
                                  id=None, v="missing", other=None, src=src))
        BLK.append(dict(kind=kind, name=name, items=items))
        SW.extend(items)
check("sorted items", len(SW), ST["sw"]["total"])
check("matched", sum(1 for s in SW if s["id"]), ST["sw"]["matched"])
check("matched in current blocks", sum(verd.values()), ST["sw"]["in_currents"])
check("rows agree", verd["same"], ST["sw"]["same"])
check("rows say no current", verd["other"], ST["sw"]["other"])
check("rows say another current", verd["different"], ST["sw"]["different"])
missing = [s for s in SW if not s["id"]]
check("not in the corpus", len(missing), ST["sw"]["missing"])
check("all missing are HN", all(s["fam"] == "h" for s in missing), True)
check("current blocks", sum(1 for b in BLK if b["kind"] == "current"), ST["sw"]["blocks"])
check("candidates", sum(1 for b in BLK if b["kind"] == "candidate"), ST["sw"]["candidates"])
sizes = [len(b["items"]) for b in BLK if b["kind"] == "current"]
check("block min", min(sizes), ST["sw"]["block_min"])
check("block max", max(sizes), ST["sw"]["block_max"])
mb = next(b for b in BLK if b["name"] == "Machines that improve themselves and make discoveries")
check("Machines is the largest block of all 16", len(mb["items"]) == max(len(b["items"]) for b in BLK), True)
dates = sorted(s["date"] for s in SW if s["id"])
check("sorted week dates", [dates[0], dates[-1]], ST["sw"]["dates"])
check("families (matched item's own)", dict(collections.Counter(s["fam"] for s in SW)), ST["sw"]["fam"])
filed_fam = collections.Counter("h" if it.get("source") == "Hacker News" else "b" if it.get("source", "").startswith("Bluesky") else "n"
                                for bl in (sw_file["sorted"], sw_file["new"]) for b in bl for it in b["items"])
check("families as the sorted file labels them (fam_as_filed)", dict(filed_fam), ST["sw"]["fam_as_filed"])
print(f"  families as matched: {dict(collections.Counter(s['fam'] for s in SW))}; items whose filed source differs from the "
      f"matched item: {len(relabel)} {relabel}")
check("one relabelled item (foot claim)", len(relabel), 1)
for k, b in enumerate(BLK):
    B = D["blocks"][k]
    check(f"block {k} name", b["name"], B["name"])
    check(f"block {k} size", len(b["items"]), len(B["items"]))
    for j, s in enumerate(b["items"]):
        S = D["sw"][B["items"][j]]
        check(f"block {k} item {j} url", s["url"], S[1])
        check(f"block {k} item {j} family", s["fam"], S[2])
        check(f"block {k} item {j} verdict", s["v"], S[5])
        check(f"block {k} item {j} other current", s["other"], S[6])
        check(f"block {k} item {j} id", s["id"], D["news"][S[4]][0] if S[4] is not None else None)
    print(f"  {b['kind']:9} {b['name'][:50]:50} {len(b['items']):3d} items, agree {sum(1 for s in b['items'] if s['v'] == 'same')} "
          f"of {sum(1 for s in b['items'] if s['id'])} matched, fam {dict(collections.Counter(s['fam'] for s in b['items']))}")
# rows that only the sorted week has: currents with a block but no news theme
news_cur = {ci for tk, v in cur_of_theme.items() if tk.startswith("news:") for ci in v}
only_sw = [b["name"] for b in BLK if b["kind"] == "current" and cname.index(b["name"]) not in news_cur]
check("currents with a block but no news theme", sorted(only_sw), sorted(r["name"] for r in D["rows"] if r["kind"] == "sorted"))
no_block = [c for c in cname if c not in {b["name"] for b in BLK if b["kind"] == "current"}]
check("current without a block", no_block, [ST["sw"]["no_block"]])
check("its news items", sum(1 for r in news if r["row"] == cname.index(no_block[0])), ST["sw"]["no_block_news"])
for r in D["rows"]:
    if r["kind"] == "sorted":
        ci = r["current"]
        check(f"sorted-only row {r['name']} talks", sum(1 for t in talks if cur_of(t["id"]) == ci), r["talks"])
        check(f"sorted-only row {r['name']} papers", sum(1 for p in papers if cur_of(p["id"]) == ci), r["papers"])

# "not in the corpus": search the 14 again with looser keys
section("The 14 'not in the corpus' items, searched again with looser keys")


def ukey(u):
    u = re.sub(r"^https?://(www\.)?", "", (u or "").strip().lower())
    return u.split("#")[0].rstrip("/")


hn_id = lambda u: (re.search(r"item\?id=(\d+)", u or "") or [None, None])[1]
loose = {}
for r in news:
    loose.setdefault(ukey(r["url"]), r)
    if (r["text"] or "").strip().startswith("http"):
        loose.setdefault(ukey(r["text"].strip().split()[0]), r)
titles = [(norm(PTS.sub("", r["title"])).lower(), r) for r in news if norm(r["title"])]
found_loose = 0
for s in missing:
    hit = loose.get(ukey(s["url"]))
    hid = hn_id(s["url"])
    if not hit and hid:
        hit = next((r for r in news if hn_id(r["url"]) == hid), None)
    t = norm(PTS.sub("", s["title"])).lower()
    best = max(titles, key=lambda x: difflib.SequenceMatcher(None, t, x[0]).ratio())
    ratio = difflib.SequenceMatcher(None, t, best[0]).ratio()
    if hit or ratio >= 0.85:
        found_loose += 1
    print(f"  {s['title'][:70]:70} url-hit {hit['id'] if hit else '-':6} best title {ratio:.2f} ({best[1]['id']})")
check("'not in the corpus' items found with looser keys", found_loose, 0)

# ------------------------------------------------------------------ the rendered page
section("Rendered page (jsdom): every sentence, readout, tooltip and list rebuilt from the numbers above")
NODE = r"""
const fs = require('fs');
const { JSDOM } = require('jsdom');
const html = fs.readFileSync(process.argv[2], 'utf8');
const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, url: 'https://example.invalid/page',
  beforeParse(w) {
    w.HTMLCanvasElement.prototype.getContext = () => ({ font: '', measureText: (t) => ({ width: t.length * 5.6 }) });
    w.SVGElement.prototype.getBBox = function () { return { x: 0, y: 0, width: 0, height: 0 }; };
    w.Element.prototype.scrollIntoView = () => {};
    w.PointerEvent = class extends w.MouseEvent { constructor(t, o) { super(t, o); this.pointerId = (o || {}).pointerId || 1; } };
    w.matchMedia = () => ({ matches: false, addEventListener() {}, removeEventListener() {} });
    w.scrollTo = () => {};
  } });
const w = dom.window, d = w.document;
const errs = [];
w.addEventListener('error', (e) => errs.push(String(e.message)));
const T = (n) => (n ? n.textContent.replace(/\s+/g, ' ').trim() : null);
const tip = () => { const t = d.querySelector('.atlas-tip'); return t && !t.hidden ? [...t.children].map((c) => c.textContent) : null; };
const move = (node, x, y) => node.dispatchEvent(new w.PointerEvent('pointermove', { bubbles: true, clientX: x, clientY: y }));
const out = { errs };
setTimeout(() => {
  const svg = d.querySelector('svg.nw-svg[tabindex]');
  out.lede = T(d.getElementById('nw-lede'));
  out.question = T(d.querySelector('.atlas-question'));
  out.caption = [...d.querySelectorAll('#nw-caption p')].map(T);
  out.how = [...d.querySelectorAll('#nw-how p')].map(T);
  out.cannot = [...d.querySelectorAll('#nw-cannot p')].map(T);
  out.legend = [...d.querySelectorAll('#nw-legend > span')].map(T);
  out.toggle = d.getElementById('nw-layer').getAttribute('title');
  out.heads = [...d.querySelectorAll('#nw-grid .nw-h')].map(T);
  out.labels = [...d.querySelectorAll('.nw-label .nw-name')].map(T);
  out.days = [...svg.querySelectorAll('text.day')].map(T);
  out.wn = [...svg.querySelectorAll('text.wn')].map(T);
  out.mons = [...svg.querySelectorAll('text.mon')].map(T);
  out.flags = [...svg.querySelectorAll('text.flag')].map(T);
  out.dots = svg.querySelectorAll('circle.dot').length;
  out.onedayDots = svg.querySelectorAll('circle.dot.oneday').length;
  out.rings = svg.querySelectorAll('.jump-ring').length;
  out.ctx = [...d.querySelectorAll('.nw-ctx')].map((b) => [...b.querySelectorAll('.nw-ctx-line > span:last-child')].map(T));
  out.ctxTips = [...d.querySelectorAll('.nw-ctx')].map((b) => { move(b, 5, 5); return tip(); });
  const hc = [...d.querySelectorAll('#nw-grid .nw-h')][1]; move(hc, 5, 5); out.ctxHeadTip = tip();
  out.labelTips = [...d.querySelectorAll('.nw-label')].map((b) => { move(b, 5, 5); return tip(); });
  out.counts = [...d.querySelectorAll('.nw-count')].map((b) => [T(b), b.getAttribute('title')]);
  out.chips = [...d.querySelectorAll('.nw-chip')].map((a) => [a.getAttribute('href'), a.dataset.fam, a.dataset.v]);
  out.bhead = T(d.querySelector('.nw-bhead'));
  out.blabels = [...d.querySelectorAll('.nw-blabel')].map(T);
  out.bread = [...d.querySelectorAll('.nw-read:not([data-row])')].map(T);
  out.swHead = [...d.querySelectorAll('#nw-sw > header > *')].map(T);
  out.swGroups = [...d.querySelectorAll('#nw-sw .nw-group')].map((g) => ({ id: g.id, head: T(g.querySelector('.nw-group-head')),
    note: T(g.querySelector('.nw-note p')), items: [...g.querySelectorAll('.item')].map((li) => [T(li.querySelector('.item-title, a')), (li.querySelector('a.item-title') || li.querySelector('a')).getAttribute('href'), T(li.querySelector('.item-meta'))]) }));
  // rows' y from the grid
  const rules = [...svg.querySelectorAll('.rules line')].map((l) => +l.getAttribute('y1') - 0.5);
  out.rowY = rules;
  // every week: readouts and the week list
  const key = (k) => svg.dispatchEvent(new w.KeyboardEvent('keydown', { key: k, bubbles: true }));
  out.startHead = T(d.getElementById('nw-read-head'));
  out.startRead = [...d.querySelectorAll('.nw-read[data-row]')].map((b) => [T(b.querySelector('.nw-read-meta')), T(b.querySelector('.nw-read-title')), b.querySelector('.nw-read-title') && b.querySelector('.nw-read-title').getAttribute('href')]);
  out.weeks = [];
  key('Home');
  for (let i = 0; i < 14; i++) {
    out.weeks.push({ head: T(d.getElementById('nw-read-head')), hash: w.location.hash,
      read: [...d.querySelectorAll('.nw-read[data-row]')].map((b) => [T(b.querySelector('.nw-read-meta')), T(b.querySelector('.nw-read-title')), b.querySelector('.nw-read-title') && b.querySelector('.nw-read-title').getAttribute('href')]),
      listHead: [...d.querySelectorAll('#nw-week > header > *')].map(T),
      groups: [...d.querySelectorAll('#nw-week .nw-group')].map((g) => ({ head: T(g.querySelector('.nw-group-head')), items: [...g.querySelectorAll('.item')].map((li) => [li.dataset.id, li.querySelector('a.item-title').getAttribute('href'), T(li.querySelector('.item-meta'))]) })) });
    key('ArrowRight');
  }
  // every cell's tooltip: point at the label strip of row r, column w (no dot there)
  out.cellTips = [];
  rules.forEach((y, r) => { for (let k = 0; k < 14; k++) { move(svg, 4 + 42 * k + 21, y + 5); out.cellTips.push([r, k, tip()]); } });
  for (let k = 0; k < 14; k++) { move(svg, 4 + 42 * k + 21, 30); out.cellTips.push(['head', k, tip()]); }
  // a spread of dots: hover each and read the tooltip
  const circ = [...svg.querySelectorAll('circle.dot')];
  out.dotTips = [];
  for (let i = 0; i < circ.length; i += 24) { const c = circ[i]; move(svg, +c.getAttribute('cx'), +c.getAttribute('cy')); out.dotTips.push([+c.getAttribute('cx'), +c.getAttribute('cy'), +c.getAttribute('r'), tip()]); }
  // the newsletter and Bluesky layer
  d.getElementById('nw-layer').click();
  out.layerMarks = d.querySelectorAll('svg.nw-svg[tabindex] .lay').length;
  out.layerListHead = [...d.querySelectorAll('#nw-week > header > *')].map(T);
  d.getElementById('nw-layer').click();
  w.atlasSelfTest().then((r) => { out.selfTest = { ok: r.ok, steps: r.steps.length, errors: r.errors }; process.stdout.write(JSON.stringify(out), () => process.exit(0)); })
    .catch((e) => { out.selfTest = { ok: false, errors: [String(e)] }; process.stdout.write(JSON.stringify(out), () => process.exit(0)); });
}, 300);
"""
cands = [os.environ.get("JSDOM_PATH"), "/tmp/claude-1000/jsd/node_modules", str(pathlib.Path.home() / ".hermes/hermes-agent/node_modules")]
jsdom_dir = next((c for c in cands if c and (pathlib.Path(c) / "jsdom").exists()), None)
R = None
if not jsdom_dir:
    NOTES.append("jsdom not found: rendered-page checks skipped (set JSDOM_PATH)")
else:
    with tempfile.TemporaryDirectory() as td:
        js = pathlib.Path(td) / "render.js"
        js.write_text(NODE)
        pr = subprocess.run(["node", str(js), str(PAGE / "index.html")], capture_output=True, text=True, timeout=180,
                            env=dict(os.environ, NODE_PATH=jsdom_dir))
        try:
            R = json.loads(pr.stdout)
        except Exception:
            MISMATCH.append("jsdom render failed: " + pr.stderr[-600:])
if R:
    print(f"  rendered with jsdom from {jsdom_dir}; script errors: {R['errs']}; self-test ok {R['selfTest']}")
    rc("script errors in jsdom", R["errs"], [])
    rc("self-test ok", R["selfTest"]["ok"], True)
    names = [("Fits no current" if rk is None else cname[rk]) for rk in row_keys]
    jk, jw = surv[0]
    lk, lw = next((x for x in low if x[1] == jw), (None, None))
    mk_, mw = mrow, weeks.index("2026-11-16")
    Jc, Lc, Mc = cells[(jk, jw)], cells[(lk, lw)], cells[(mk_, mw)]
    wk_name = lambda w: f"week of {sday(weeks[w])}" if weeks[w] in full else f"{sday(weeks[w])} (one day)"
    one_in = lambda p: "about 1 in " + i_(round(1 / p) if 1 / p < 100 else float(f"{1 / p:.2g}"))
    # lede and caption
    rc("lede", R["lede"], "Each dot is a Hacker News story in the conversation a model filed it under. Grey is what chance gives: "
          f"{'most weeks stay inside it' if len(high) + len(low) < len(cells) / 10 else 'many weeks fall outside it'}, "
          f"{'one jump stands out' if len(surv) == 1 else str(len(surv)) + ' jumps stand out'}. Click a week to read it.")
    cap0 = (f"Mostly steady, one real jump. {len(cells)} cells ({len(row_keys)} rows by {len(full)} weeks) are {len(cells)} chances to look "
            f"unusual. {len(high)} sit above their band and {len(low)} below; chance alone would put about {chance_out:.1f} outside. "
            f"Only one stays beyond chance after allowing for all {len(cells)} tries: {names[jk]}, {wk_name(jw)}, {Jc['k']} stories "
            f"against {Jc['e']:.1f} expected (chance gives that many or more {one_in(Jc['p_hi'])} times).")
    cap1 = (f"The same week, {names[lk]} fell to {Lc['k']} against {Lc['e']:.1f} expected; that does not survive the check. "
            f"{names[mk_]} is above its band in the {wk_name(mw)} ({Mc['k']} against {Mc['e']:.1f}) and is the largest block of the "
            f"sorted week ({len(mb['items'])} items). Neither is a trend: {len(full)} weeks of small counts cannot show one.")
    rc("caption paragraph 1", R["caption"][0], cap0)
    rc("caption paragraph 2", R["caption"][1], cap1)
    rc("Machines low cell does not survive", Lc["surv"], False)
    # legend
    rc("legend", R["legend"][:6], ["Hacker News story by points:", "150 to 499", "500 to 999", "1,000 or more",
                                      "chance range, in stories (at least 95%)", f"{Jc['k']} vs {Jc['e']:.1f}outside band: stories vs expected"])
    rc("coverage is at least 95% in every cell", min(1 - c["p_out"] for c in cells.values()) >= 0.95, True)
    nl16 = sum(1 for r in news if r["fam"] == "n" and r["date"] >= "2026-11-16")
    rc("layer switch title", R["toggle"], f"{famc['n']} newsletter items and {famc['b']} Bluesky posts, most from {sday(dates[0])} on. "
          "Drawn hollow above the dots and kept out of the bands.")
    rc("most of the layer is from 16 Nov", nl16 + sum(1 for r in news if r["fam"] == "b" and r["date"] >= "2026-11-16") > (famc["n"] + famc["b"]) / 2, True)
    # foot
    bs_first = min(r["date"] for r in news if r["fam"] == "b")
    how = [
        f"Stories: the {i_(len(hn))} Hacker News stories about AI with 150 or more points (the lowest here has {min(pts)}, the highest "
        f"{i_(max(pts))}), {fday(min(r['date'] for r in news))} to {fday(last_day)}. Weeks start on Monday. {len(full)} full weeks hold "
        f"{i_(N13)} stories, {min(hn_week)} to {max(hn_week)} a week. The last column is one day ({sday(weeks[-1])}, "
        f"{sum(1 for r in hn if r['wk'] == weeks[-1])} stories), drawn grey and outside every band.",
        "Rows: a story sits in the row of the current its news theme belongs to; stories whose theme is in no current (the news "
        f"\"Other\" theme) make the row \"Fits no current\". Themes and currents are grouped by a model (Claude Opus, {fday(cur['made'][:10])}). "
        f"Dot size is the story's points in three steps ({', '.join(i_(b) for b in bins)} stories); the band counts stories, not points.",
        f"The band: a row's usual share is its stories over the {len(full)} weeks divided by {i_(N13)}. In a week with n stories, chance "
        "gives a binomial count with that share; the grey covers the counts where neither tail is below 2.5% (a two-sided 95% range), "
        f"drawn as the slots the top dot may land on. Expected = n times the share. Because counts are whole numbers, chance alone "
        f"would push about {chance_out:.1f} of {len(cells)} cells outside, not 6.5. \"Beyond chance\" means the two-sided p times "
        f"{len(cells)} is below 0.05 (Bonferroni).",
        f"Newsletters ({famc['n']}) and Bluesky posts ({famc['b']}) are a separate layer, kept out of the bands: Bluesky starts on "
        f"{fday(bs_first)} and {nl16} of the newsletter items come from {sday(dates[0])} on. All "
        f"{sum(1 for r in news if r['fam'] == 'b' and r['row'] is None)} Bluesky posts sit in \"Fits no current\".",
        "Sorted week: matched to the corpus by url, by the linked page or by title without points (the same keys as scripts/profile.py): "
        f"{sum(1 for s in SW if s['id'])} of {len(SW)}. Shapes follow the matched item's own source, so one item the second pass "
        "labelled Hacker News shows as the newsletter post it matches.",
    ]
    for k, h in enumerate(how):
        rc(f"foot 'How this was made' paragraph {k + 1}", R["how"][k], h)
    rc("Bluesky posts all in Fits no current", sum(1 for r in news if r["fam"] == "b" and r["row"] is None), famc["b"])
    rc("the relabelled item is HN filed as a newsletter post", [(x[1], family(x[2])) for x in relabel], [("Hacker News", "n")])
    max_k = max(c["k"] for c in cells.values())
    cannot = [f"Anything before {fday(min(r['date'] for r in news))}. The news covers {len(full)} weeks and a day.",
              f"Talks and research on the same clock. Their shares at row end pool the whole window, {fday(min(p['date'] for p in papers))} to "
              f"{fday(max(p['date'] for p in papers))}; they sit beside the rows, not on the weekly axis.",
              "Hacker News stories under 150 points, or any other site. The rows are what scored 150 points or more on Hacker News, filed by a model.",
              None,
              f"Trends. {len(full)} weekly counts of 0 to {max_k} stories per row are too few to tell a slow rise from noise.",
              f"The one current without a block, {no_block[0]}, has no news either (0 items), so it has no row here."]
    for k, c in enumerate(cannot):
        if c:
            rc(f"foot 'What this cannot show' paragraph {k + 1}", R["cannot"][k], c)
    # grid header, chart header, labels
    rc("context header", R["heads"][1], f"All talks,all papers,{min(p['date'] for p in papers)[:4]} to {max(t['date'] for t in talks)[:4]}")
    rc("sorted header", R["heads"][2], f"Sorted week{sday(dates[0])} to {sday(dates[-1])}model pass")
    rc("row labels", R["labels"], names)
    rc("week start days", R["days"], [str(int(w[8:])) for w in weeks])
    rc("stories per week in header", R["wn"], [str(sum(1 for r in hn if r["wk"] == w)) for w in weeks])
    rc("dots drawn", R["dots"], len(hn))
    rc("one-day dots", R["onedayDots"], sum(1 for r in hn if r["wk"] == weeks[-1]))
    rc("beyond-chance rings", R["rings"], len(surv))
    rc("labelled cells", len(R["flags"]), len(high) + len(low))
    want_flags = []
    for k in range(len(row_keys)):
        for w in range(len(full)):
            c = cells.get((k, w))
            if c and c["flag"]:
                want_flags.append(f"{c['k']} vs {c['e']:.1f}")
    rc("cell labels start with 'k vs expected'", [re.match(r"\d+ vs \d+\.\d", f).group(0) for f in R["flags"]], want_flags)
    print("  cell labels (jsdom widths differ from the browser):", R["flags"])
    # context column and its tooltips
    rows_all = [r for r in D["rows"] if r["kind"] in ("hn", "none", "sorted")]
    ctx_want, tip_want = [], []
    for r in rows_all:
        ci = r["current"] if r["kind"] != "none" else None
        tk = sum(1 for t in talks if cur_of(t["id"]) == ci)
        pk = sum(1 for p in papers if cur_of(p["id"]) == ci)
        ctx_want.append([pct(tk, len(talks)) if tk else "0", pct(pk, len(papers)) if pk else "0"])
        tip_want.append([f"{i_(tk)} of {i_(len(talks))} talks ({pct(tk, len(talks))})", f"{i_(pk)} of {i_(len(papers))} papers ({pct(pk, len(papers))})"])
    rc("context shares (talks, papers) per row", R["ctx"], ctx_want)
    rc("context tooltips (value lines)", [t[:2] for t in R["ctxTips"]], tip_want)
    rc("context header tooltip", R["ctxHeadTip"][0], f"Each row's share of all {i_(len(talks))} talks and all {i_(len(papers))} papers, "
          f"{fday(min(t['date'] for t in talks))} to {fday(max(p['date'] for p in papers))}.")
    # row label tooltips
    for k, rk in enumerate(row_keys):
        t = R["labelTips"][k]
        rc(f"row tooltip {k} value", t[0], f"{n13[rk]} of {N13} stories ({pct(n13[rk], N13)})")
        th = [int(x) for x in re.findall(r"\((\d+)\)", t[3])]
        rc(f"row tooltip {k} theme counts add up to its value", sum(th), n13[rk])
        rc(f"row tooltip {k} names the window of its theme counts", f"in the {len(full)} full weeks" in t[3], True)
    # sorted-week counts in the grid, sorted-only rows, chips
    order = [r["block"] for r in D["rows"] if r.get("block") is not None]
    cnt_want = []
    for bi in order:
        b = BLK[bi]
        cnt_want.append([str(len(b["items"])), f"{len(b['items'])} items filed here, {sum(1 for s in b['items'] if s['v'] == 'same')} of them "
                         "where the rows agree. Show the list."])
    rc("sorted-week counts in the grid", R["counts"], cnt_want)
    rc("chips: url, family, verdict", R["chips"], [[s["url"], s["fam"], s["v"]] for bi in order for s in BLK[bi]["items"]])
    bro = [r for r in D["rows"] if r["kind"] in ("sorted", "candidate")]
    FN = {"h": "Hacker News", "n": "newsletter", "b": "Bluesky"}
    bread_want = []
    for r in bro:
        its = BLK[r["block"]]["items"]
        fc = collections.Counter(s["fam"] for s in its)
        bread_want.append(f"{len(its)} {'item' if len(its) == 1 else 'items'}: " + ", ".join(f"{fc[f]} {FN[f]}" for f in "hnb" if fc[f]))
    rc("sorted-only rows readout", R["bread"], bread_want)
    rc("block head", R["bhead"], f"Only in the sorted week, {sday(dates[0])} to {sday(dates[-1])}{len(only_sw)} currents have no news theme, "
          f"so no Hacker News row above, yet the second pass filed items in them. 3 candidates fit no current yet.grouped by a model")
    rc("sorted section intro", R["swHead"][1],
          f"A second model pass filed {len(SW)} items from these days into {len(sizes)} currents and 3 candidate new ones. It is a separate "
          f"reading from the rows above: of the {sum(verd.values())} items it put in a current that match the corpus, the rows agree on "
          f"{verd['same']}. They put {verd['other']} in no current and {verd['different']} in another current. {len(missing)} Hacker News "
          f"stories are not in the corpus at all. Blocks hold {min(sizes)} to {max(sizes)} items, too few to rank currents by.")
    for g, bi in zip(R["swGroups"], order):
        b = BLK[bi]
        same = sum(1 for s in b["items"] if s["v"] == "same")
        m = sum(1 for s in b["items"] if s["id"])
        want = f"{b['name']}{' does not fit yet' if b['kind'] == 'candidate' else ''}".replace(" does not fit yet", "does not fit yet") + \
            f"{len(b['items'])} {'item' if len(b['items']) == 1 else 'items'}" + (f", the rows agree on {same} of {m} matched" if b["kind"] == "current" else "")
        rc(f"sorted block head {b['name'][:30]}", g["head"].replace(" ", ""), want.replace(" ", ""))
        rc(f"sorted block {b['name'][:30]} item urls", [x[1] for x in g["items"]], [s["url"] for s in b["items"]])
        src_note = next((x["note"] for x in sw_file["sorted"] + sw_file["new"] if (x.get("current") or x.get("name")) == b["name"]), "")
        rc(f"sorted block {b['name'][:30]} note is the file's own", g["note"] or "", src_note)
    # every week: readout per row, the week list
    for w_i, W in enumerate(R["weeks"]):
        w = weeks[w_i]
        nw = sum(1 for r in hn if r["wk"] == w)
        rc(f"week {w} hash", W["hash"], f"#week-{w}")
        rc(f"week {w} readout head", W["head"], (f"Week of {fday(w)}" if w in full else f"{fday(w)}, one day") +
              f"{nw} stories; top story per rowClick, drag or use arrow keys")
        for k, rk in enumerate(row_keys):
            ids = sorted([r for r in hn if r["row"] == rk and r["wk"] == w], key=lambda r: (-r["pts"], r["date"], int(r["id"][1:])))
            c = cells.get((k, w_i))
            meta, title, href = W["read"][k]
            left = f"{len(ids)} of {nw}" + (f" · {c['e']:.1f} expected" if c else " · one day, no band")
            if not rc(f"week {w} row {k} readout numbers", meta[:len(left)], left):
                ROUND.append((names[k], w, meta[:len(left)], left, dot_rows[k]["cells"][w_i]["e"]))
            if ids:
                rc(f"week {w} row {k} readout top story", (title, href), (norm(PTS.sub("", ids[0]["title"])), ids[0]["url"]))
            g = W["groups"][k]
            fw = ("real jump" if c and c["surv"] else "above its band" if c and c["flag"] == "high" else "below its band" if c and c["flag"] == "low" else "")
            fw = "a real jump, beyond chance" if c and c["surv"] else fw
            gh = f"{names[k]}{len(ids)} of {nw}" + (f", {c['e']:.1f} expected, {fw or 'inside its band'}" if c else ", one day, no band")
            rc(f"week {w} list group {k} head", g["head"], gh)
            rc(f"week {w} list group {k} ids", [x[0] for x in g["items"]], [r["id"] for r in ids])
            rc(f"week {w} list group {k} links", [x[1] for x in g["items"]], [r["url"] for r in ids])
            for x, r in zip(g["items"], ids):
                rc(f"week {w} {r['id']} meta date and points", (fday(r["date"]) in x[2], f"{i_(r['pts'])} points" in x[2]), (True, True))
        rc(f"week {w} list head", W["listHead"][1].split(",")[0].split(" from ")[0], f"{nw} Hacker News stories")
        nb = sum(1 for r in news if r["wk"] == w and r["fam"] != "h")
        rc(f"week {w} hidden layer count", f"{nb} newsletter and Bluesky items that week are hidden" in W["listHead"][1], True)
    rc("start week is the latest full week", R["startHead"].startswith(f"Week of {fday(full[-1])}"), True)
    # every cell tooltip
    nt = 0
    for r_, w_i, t in R["cellTips"]:
        w = weeks[w_i]
        nw = sum(1 for r in hn if r["wk"] == w)
        if r_ == "head":
            nl = sum(1 for r in news if r["wk"] == w and r["fam"] == "n")
            nb = sum(1 for r in news if r["wk"] == w and r["fam"] == "b")
            rc(f"week tooltip {w}", t[:3], [f"{nw} Hacker News stories",
                  f"Week of {fday(w)} to {fday(min((dt.date.fromisoformat(w) + dt.timedelta(days=6)).isoformat(), last_day))}" if w in full else f"{fday(w)}, one day only, no band",
                  f"Also {nl} newsletter {'item' if nl == 1 else 'items'} and {nb} Bluesky {'post' if nb == 1 else 'posts'}, kept out of the bands. Click to move the cursor here."])
            continue
        rk = row_keys[r_]
        k = sum(1 for r in hn if r["row"] == rk and r["wk"] == w)
        c = cells.get((r_, w_i))
        want = [f"{k} of {nw} stories", f"{names[r_]}, {wk_name(w_i)}"]
        if c:
            want.append(f"Expected {c['e']:.1f} at this row's usual share ({pct(n13[rk], N13)} of stories). Chance gives {c['lo']} to {c['hi']} "
                        f"in {math.floor(100 * (1 - c['p_out']) + 0.5)} of 100 such weeks.")
            if c["flag"] == "high":
                v = f"Above its band: chance gives {k} or more {one_in(c['p_hi'])} times."
            elif c["flag"] == "low":
                v = f"Below its band: chance gives {k} or fewer {one_in(c['p_lo'])} times."
            else:
                v = "Inside the range chance gives."
            if c["flag"]:
                v += f" It stays beyond chance after allowing for all 130 cells." if c["surv"] else " With 130 cells, a few such weeks are expected by chance."
            want.append(v)
        else:
            want.append("One day only, so no band.")
        rc(f"cell tooltip row {r_} {w}", t, want)
        nt += 1
    print(f"  cell tooltips checked: {nt} (all rows x 14 weeks) plus 14 week tooltips")
    # the tooltip says "Chance gives lo to hi in N of 100 such weeks": N must be the band's real coverage in that cell
    real = {(k, w): math.floor(100 * (1 - c["p_out"]) + 0.5) for (k, w), c in cells.items()}
    print(f"  'in N of 100 such weeks': the band's real coverage, in whole weeks of 100, runs {min(real.values())} to "
          f"{max(real.values())} ({', '.join(f'{v}: {n} cells' for v, n in sorted(collections.Counter(real.values()).items()))})")
    said = {}
    for r_, w_i, t in R["cellTips"]:
        m = r_ != "head" and t and len(t) > 2 and re.search(r"in (\d+) of 100 such weeks", t[2])
        if m:
            said[(r_, w_i)] = int(m.group(1))
    rc("cells whose tooltip coverage is the real coverage", sum(1 for kw, v in real.items() if said.get(kw) == v), len(cells))
    if "that many or more" not in R["caption"][0]:
        NOTES.append("caption: 'chance gives that many about 1 in 9,700 times' is P(X >= 12), i.e. 'that many or more'")
    # dots: hover a spread, check the tooltip and the dot's size and column
    nd = 0
    row_y = R["rowY"]
    for cx, cy, rad, t in R["dotTips"]:
        m = re.match(r"([\d,]+) points$", t[0])
        title = t[1]
        cand = [r for r in hn if norm(PTS.sub("", r["title"])) == title]
        w_i = int((cx - 4) // 42)
        r_i = max(k for k, y in enumerate(row_y) if y <= cy)
        cand = [r for r in cand if r["wk"] == weeks[w_i]]
        if len(cand) != 1:
            MISMATCH.append(f"dot at {cx},{cy}: tooltip title {title!r} not found once in week {weeks[w_i]}")
            continue
        r = cand[0]
        nd += 1
        rc(f"dot {r['id']} points", int(m.group(1).replace(",", "")), r["pts"])
        rc(f"dot {r['id']} date and row", t[2], f"Hacker News, {fday(r['date'])}. Row: {names[row_keys.index(r['row'])]}.")
        rc(f"dot {r['id']} row by position", names[r_i], names[row_keys.index(r["row"])])
        rc(f"dot {r['id']} radius by points", rad, 4.25 if r["pts"] >= 1000 else 3.6 if r["pts"] >= 500 else 3.0)
    print(f"  dots hovered and checked: {nd}")
    rc("layer marks", R["layerMarks"], famc["n"] + famc["b"])

# ------------------------------------------------------------------ numbers typed by hand in the page source
section("Digits in the page's own text (src/page.html), outside ${...} and outside CSS: read by hand")
src = (PAGE / "src/page.html").read_text()
body = re.sub(r"<style>.*?</style>", "", src, flags=re.S)
html_part, script = body.split("<script>/*{{ATLAS_JS}}*/</script>")[0], body.split("<script>/*{{DATA}}*/</script>")[1]
txt = re.sub(r"<[^>]+>", " ", html_part)
print("  markup text with digits:", sorted(set(re.findall(r"[^\s]*\d[^\s]*", txt))))
script = script.split("/* ==== PURE END ==== */")[1].split("window.atlasSelfTest")[0]
lits = re.findall(r"'((?:[^'\\\n]|\\.)*)'|`((?:[^`\\]|\\.)*)`", script)
seen = set()
for a, b in lits:
    s = re.sub(r"\$\{[^}]*\}", "", a or b)
    if re.search(r"\d", s) and re.search(r"[A-Za-z]{3}", s) and s not in seen:
        seen.add(s)
        print("   js string:", repr(s[:140]))
em = src.count("—")
print(f"  em dashes in src/page.html: {em}; en dashes: {src.count(chr(0x2013))}")
check("em dashes in page source", em, 0)

# ------------------------------------------------------------------ result
section("Expected values shown to one decimal: page vs the exact n x p")
print("  build.py stores e at full precision and the page rounds once with toFixed(1); cells where the page and the exact "
      "n x p differ:")
for x in ROUND:
    print(f"   {x[0][:44]:44} week of {x[1]}: page '{x[2]}', exact '{x[3]}' (stored e {x[4]})")
print(f"  {len(ROUND)} cells; each shows in the readout, the week list head and the cell tooltip")
section("Notes")
for n in NOTES:
    print("  -", n)
section(f"RESULT: {CHECKS[0]} checks, {len(MISMATCH)} mismatches")
for m in MISMATCH[:80]:
    print("  MISMATCH", m)
