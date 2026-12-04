#!/usr/bin/env python3
"""Independent check of proposal 02 Rising, Honestly, written by its critic (who did not build it).

Recomputes from the source files only (data/talks.jsonl, research.jsonl, news.jsonl, themes-*.json,
currents.json) every number the page shows, and compares it with proposals/02-rising-honestly/data.json,
which is read only to compare. Nothing here reads data/derived/ or imports the page's build.py or
scripts/common.py: pools, shares, Wilson intervals, two-proportion z, verdicts, the label rule, the trap
counts, the monthly towers, the duplicates, the list order and every item field are rebuilt from scratch.

Where the page formats a number in JS, this script rebuilds the same string twice: once from data.json
values with the page's own formatting rules (JS toFixed, emulated exactly), once from the recomputed values,
and compares the two strings. So a mismatch means the reader would see a different number.

Run: python3 scripts/verify/verify_02.py > proposals/02-rising-honestly/verify.txt

Changed by the builder after the review (30 Nov 2026), only to follow deliberate changes to the page; every new
string is still rebuilt twice, from the source files and from data.json, and compared:
  - The label rule (must-fix 1): rising is confirmed / contradicted / within noise, steady is consistent /
    contradicted. outcome(), the tallies, the score line, the filter chips and the lede follow the new words.
    The lede is now drawn for both comparisons ("with all talks", "with World's Fair talks only").
  - In-plot captions (must-fix 3): checked for all talks, World's Fair and venue papers, including the line
    nearest to moving (largest |z|) whose values the papers chart now shows at both ends.
  - The foot's proceedings dates (must-fix 4): the forced MISMATCH for the typed claim is replaced by a check of
    the computed sentence against distinct dates per venue-year recomputed here.
  - "95%" now comes from meta.ci_pct (must-fix 5): checked against erf(1.96 / sqrt 2).
  - The ranked bar titles print "0.0 points" with no sign when the change rounds to zero (should-fix 9), and the
    column heads read "392 talks in 2025, 967 in 2026" (should-fix 10).
  - The line under the chance line names the open selection with its counts (should-fix 3).
"""
import collections
import json
import math
import pathlib
import re
from decimal import ROUND_HALF_UP, Decimal

ROOT = pathlib.Path(__file__).resolve().parents[2]
PAGE = ROOT / "proposals/02-rising-honestly"
DATA = ROOT / "data"

MISMATCH, NOTES = [], []
CHECKS = [0]
SECTION_COUNTS = collections.Counter()
_section = ["start"]


def section(name):
    _section[0] = name
    print()
    print(f"== {name}")


def check(name, mine, page, show=True):
    """mine: recomputed from data/. page: what data.json makes the page show."""
    CHECKS[0] += 1
    SECTION_COUNTS[_section[0]] += 1
    ok = mine == page
    if not ok:
        MISMATCH.append(f"[{_section[0]}] {name}: page shows {page!r}, recomputed {mine!r}")
        print(f"  MISMATCH {name}: page {page!r} vs recomputed {mine!r}")
    elif show:
        print(f"  ok  {name}: {mine}")
    return ok


def note(s):
    NOTES.append(f"[{_section[0]}] {s}")
    print(f"  NOTE {s}")


# ---------------------------------------------------------------- JS formatting, emulated exactly
def to_fixed(x, d):
    """Number.prototype.toFixed: exact binary value, ties to the larger magnitude."""
    q = Decimal(1).scaleb(-d)
    s = str(Decimal(x).quantize(q, rounding=ROUND_HALF_UP))
    return s


def js_int(n):
    return f"{int(round(n)):,}"


def share(k, n):
    return to_fixed(100 * k / n, 1) + "%"


def pctv(x):
    return to_fixed(100 * x, 1) + "%"


MINUS = "−"


def z_text(z, v):
    a = abs(z)
    s = to_fixed(a, 1)
    if v == "flat" and float(s) >= 2:
        s = to_fixed(a, 2)
    if float(s) == 0:
        return "0.0"
    return (MINUS if z < 0 else "") + s


def js_round(x):
    return math.floor(x + 0.5)


MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fmt_month(s):
    p = s.split("-")
    if len(p) == 3:
        return f"{int(p[2])} {MON[int(p[1]) - 1]} {p[0]}"
    return f"{MON[int(p[1]) - 1]} {p[0]}"


# ---------------------------------------------------------------- statistics, written here
Z95 = 1.96
THRESH = 2.0


def wilson(k, n):
    p = k / n
    den = 1 + Z95 ** 2 / n
    centre = (p + Z95 ** 2 / (2 * n)) / den
    half = Z95 * math.sqrt(p * (1 - p) / n + Z95 ** 2 / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def ztest(k1, n1, k2, n2):
    pool = (k1 + k2) / (n1 + n2)
    if pool in (0, 1):
        return 0.0
    se = math.sqrt(pool * (1 - pool) * (1 / n1 + 1 / n2))
    return (k2 / n2 - k1 / n1) / se


def verdict(z):
    return "up" if z >= THRESH else "down" if z <= -THRESH else "flat"


# ---------------------------------------------------------------- 1. raw files
raw, lens_of = {}, {}
for f, lens in (("talks.jsonl", "talks"), ("research.jsonl", "research"), ("news.jsonl", "news")):
    for ln in open(DATA / f):
        r = json.loads(ln)
        raw[r["id"]] = r
        lens_of[r["id"]] = lens
TALKS = [r for r in raw.values() if lens_of[r["id"]] == "talks"]
RESEARCH = [r for r in raw.values() if lens_of[r["id"]] == "research"]
NEWS = [r for r in raw.values() if lens_of[r["id"]] == "news"]
themes, theme_of = {}, {}
for lens in ("talks", "research", "news"):
    for i, t in enumerate(json.load(open(DATA / f"themes-{lens}.json"))["themes"]):
        key = f"{lens}:{i}"
        themes[key] = t
        for x in t["ids"]:
            assert x not in theme_of, x
            theme_of[x] = key
CUR = json.load(open(DATA / "currents.json"))["currents"]
VENUE_LABEL = {"CHI Conference on Human Factors in Computing Systems": "CHI",
               "Proceedings of the ACM on Human-Computer Interaction": "PACM HCI",
               "ACM Symposium on User Interface Software and Technology (UIST)": "UIST",
               "Designing Interactive Systems Conference": "DIS",
               "ACM International Conference on Intelligent User Interfaces (IUI)": "IUI",
               "Creativity and Cognition": "C&C"}
ARXIV = "arXiv cs.HC"
WF = ("AI Engineer World's Fair 2025", "AI Engineer World's Fair 2026")
YEARS = ["2025", "2026"]
PERIODS = ["2025-H1", "2025-H2", "2026-H1", "2026-H2"]


def period(d):
    return f"{d[:4]}-H{1 if int(d[5:7]) <= 6 else 2}"


def label_of(r):
    if lens_of[r["id"]] == "talks":
        return r["source"].replace("AI Engineer ", "", 1)
    return VENUE_LABEL.get(r["source"], "arXiv")


D = json.load(open(PAGE / "data.json"))
M = D["meta"]
ITEMS = D["items"]

print("Proposal 02 Rising, Honestly: independent recomputation from data/*.jsonl and data/*.json")
print("data.json is read only to compare. Formatting follows the page's JS (toFixed emulated exactly).")

section("source files")
check("talks", len(TALKS), 1359)
check("research", len(RESEARCH), 2591)
check("news", len(NEWS), 957)
check("theme count talks", sum(1 for k in themes if k.startswith("talks:")), 19)
check("theme count research", sum(1 for k in themes if k.startswith("research:")), 20)
check("currents", len(CUR), 14)
unthemed = sorted(x for x in raw if x not in theme_of)
check("items with no theme", unthemed, ["R1728"])
check("R1728 is arXiv (so outside every pool)", raw["R1728"]["source"], ARXIV)

# ---------------------------------------------------------------- 2. pools and denominators
section("pools and denominators (subtitles, column heads, foot)")
POOLS = {
    "talks": ("talks", [r for r in TALKS]),
    "wf": ("talks", [r for r in TALKS if r["source"] in WF]),
    "venue": ("research", [r for r in RESEARCH if r["source"] != ARXIV]),
}
N = {}
for cid, (lens, rows) in POOLS.items():
    N[cid] = [sum(1 for r in rows if r["date"][:4] == y) for y in YEARS]
    check(f"{cid} n by year", N[cid], D["comparisons"][cid]["n"])
    check(f"{cid} every item in 2025 or 2026", sum(N[cid]), len(rows))
for cid in POOLS:
    C = D["comparisons"][cid]
    words_page = f"{js_int(C['n'][0])} in 2025 and {js_int(C['n'][1])} in 2026"
    check(f"{cid} denominators in words", f"{js_int(N[cid][0])} in 2025 and {js_int(N[cid][1])} in 2026", words_page)
check("all talks total (foot)", js_int(len(TALKS)), js_int(sum(D["comparisons"]["talks"]["n"])))
ev = collections.Counter(label_of(r) for r in TALKS)
ev_mine = ", ".join(f"{e} {js_int(k)}" for e, k in sorted(ev.items(), key=lambda x: (-x[1], x[0])))
ev_page = ", ".join(f"{e} {js_int(k)}" for e, k in M["talk_events"]["talks"])
check("talk events and counts (foot)", ev_mine, ev_page)
evw = collections.Counter(label_of(r) for r in POOLS["wf"][1])
check("World's Fair events (foot)", sorted(evw.items()), sorted(map(tuple, M["talk_events"]["wf"])))
vcount = collections.Counter(label_of(r) for r in POOLS["venue"][1])
check("venues named in the subtitle", sorted(vcount), sorted(M["venues"]))
print(f"  (venue counts: {dict(vcount.most_common())})")
arx = [r for r in RESEARCH if r["source"] == ARXIV]
check("arXiv preprints (foot, trap)", js_int(len(arx)), js_int(M["arxiv_n"]))
check("arXiv first and last date (subtitle)", f"{fmt_month(min(r['date'] for r in arx))} to {fmt_month(max(r['date'] for r in arx))}",
      f"{fmt_month(M['arxiv_dates'][0])} to {fmt_month(M['arxiv_dates'][1])}")
check("arXiv all in 2026-H2", collections.Counter(period(r["date"]) for r in arx), collections.Counter({"2026-H2": M["arxiv_n"]}))
norm = lambda s: (s or "").strip().lower()  # noqa: E731
vt = [norm(r["title"]) for r in POOLS["venue"][1]]
check("venue titles all unique", len(set(vt)), len(vt))
dups = sum(1 for r in arx if norm(r["title"]) in set(vt))
check("papers that exist as preprint and venue paper (foot)", js_int(dups), js_int(M["dups_venue_arxiv"]))

# ---------------------------------------------------------------- 3. theme tests per comparison
section("theme tests: k, n, share, Wilson 95%, z, verdict, item lists")
pos_id = [row[0] for row in ITEMS]
mine_rows = {}
for cid, (lens, rows) in POOLS.items():
    C = D["comparisons"][cid]
    keys = [f"{lens}:{i}" for i in range(19 if lens == "talks" else 20)]
    check(f"{cid} theme keys in order", keys, [t["key"] for t in C["themes"]], show=False)
    ids = {k: ([], []) for k in keys}
    for r in rows:
        ids[theme_of[r["id"]]][YEARS.index(r["date"][:4])].append(r["id"])
    mrows = {}
    for t in C["themes"]:
        key = t["key"]
        k = [len(ids[key][0]), len(ids[key][1])]
        z = ztest(k[0], N[cid][0], k[1], N[cid][1])
        ci = [wilson(k[0], N[cid][0]), wilson(k[1], N[cid][1])]
        mrows[key] = dict(k=k, z=z, v=verdict(z), ci=ci)
        check(f"{cid} {key} k", k, t["k"], show=False)
        check(f"{cid} {key} z within 0.006", abs(z - t["z"]) < 0.006, True, show=False)
        check(f"{cid} {key} verdict", verdict(z), t["v"], show=False)
        for y in (0, 1):
            for b in (0, 1):
                check(f"{cid} {key} ci[{y}][{b}] within 1e-5", abs(ci[y][b] - t["ci"][y][b]) < 1e-5, True, show=False)
            # the item list the click opens: same ids, length equals the count shown
            check(f"{cid} {key} {YEARS[y]} list ids", sorted(ids[key][y]), sorted(pos_id[j] for j in t["ids"][y]), show=False)
            check(f"{cid} {key} {YEARS[y]} list length = count", len(t["ids"][y]), t["k"][y], show=False)
    mine_rows[cid] = mrows
    up = sum(1 for r in mrows.values() if r["v"] == "up")
    down = sum(1 for r in mrows.values() if r["v"] == "down")
    check(f"{cid} rose / fell beyond noise", (up, down), (C["up"], C["down"]))
    check(f"{cid} sum of theme counts = denominators", [sum(r["k"][y] for r in mrows.values()) for y in (0, 1)], N[cid])
print(f"  ({SECTION_COUNTS['theme tests: k, n, share, Wilson 95%, z, verdict, item lists']} field checks on 58 theme rows, all three comparisons)")

for cid in POOLS:
    names = {v: [themes[k]["name"].split(":")[0] for k, r in mine_rows[cid].items() if r["v"] == v] for v in ("up", "down")}
    print(f"  {cid}: up {names['up']}; down {names['down']}")

# ---------------------------------------------------------------- 4. headline numbers
section("lede, chance line, how-to line, foot statistics")
P_CHANCE = math.erfc(THRESH / math.sqrt(2))
check("P(|Z| >= 2) in percent (foot)", to_fixed(100 * P_CHANCE, 1), to_fixed(M["p_chance_pct"], 1))
tests = len(mine_rows["talks"]) + len(mine_rows["venue"])
check("tests on the page", tests, M["tests_shown"])
check("expected by chance, one decimal (foot, how-to)", to_fixed(tests * P_CHANCE, 1), to_fixed(M["expected_by_chance"], 1))
check("expected by chance, rounded (chance line)", js_round(tests * P_CHANCE), js_round(tests * M["p_chance"]))
for cid in ("talks", "wf"):
    passed = sum(1 for c in (cid, "venue") for r in mine_rows[c].values() if r["v"] != "flat")
    page_passed = sum(1 for c in (cid, "venue") for t in D["comparisons"][c]["themes"] if t["v"] != "flat")
    check(f"chance line with {cid}: tests passed", passed, page_passed)
labels = collections.Counter(c["trajectory"] for c in CUR)
check("model labels", dict(labels), M["labels"])


def outcome(label, vs):
    """The page's rule since the review: within noise is absence of evidence, never a verdict against."""
    vs = [v for v in vs if v]
    ups, downs = "up" in vs, "down" in vs
    measured = "mixed" if ups and downs else "up" if ups else "down" if downs else "flat"
    if label == "rising":
        return measured, "confirmed" if (ups and not downs) else "contradicted" if downs else "noise"
    if label == "steady":
        return measured, "consistent" if not vs or all(v == "flat" for v in vs) else "contradicted"
    return measured, "untestable"


# currents per comparison
cur_mine = {}
for cid, (lens, rows) in POOLS.items():
    out = []
    for ci, c in enumerate(CUR):
        keys = [k for k in c["themes"] if k.startswith(lens + ":")]
        if not keys:
            out.append(None)
            continue
        idsy = ([], [])
        for r in rows:
            if theme_of[r["id"]] in keys:
                idsy[YEARS.index(r["date"][:4])].append(r["id"])
        k = [len(idsy[0]), len(idsy[1])]
        z = ztest(k[0], N[cid][0], k[1], N[cid][1])
        out.append(dict(k=k, z=z, v=verdict(z), ci=[wilson(k[0], N[cid][0]), wilson(k[1], N[cid][1])], ids=idsy, keys=keys))
    cur_mine[cid] = out
res_mine = {}
for tc in ("talks", "wf"):
    res_mine[tc] = [outcome(c["trajectory"], [cur_mine[tc][i] and cur_mine[tc][i]["v"], cur_mine["venue"][i] and cur_mine["venue"][i]["v"]])
                    for i, c in enumerate(CUR)]
T = D["comparisons"]["talks"]
V = D["comparisons"]["venue"]
mup = sum(1 for r in mine_rows["talks"].values() if r["v"] == "up")
mdown = sum(1 for r in mine_rows["talks"].values() if r["v"] == "down")
vmov = sum(1 for r in mine_rows["venue"].values() if r["v"] != "flat")
WORDS = {"talks": "with all talks", "wf": "with World\u2019s Fair talks only"}


def and_list(a):
    return "".join(a) if len(a) < 2 else ", ".join(a[:-1]) + " and " + a[-1]


def lede(words, up, down, vm, nv, nrising, conf, contra, mixed, noise):
    return (f"Measured like for like {words}, {up} talk themes gained share from 2025 to 2026 and {down} lost it; "
            f"among venue papers, {'none' if vm == 0 else vm} of {nv} moved beyond noise. Of the {nrising} currents a model labels rising, "
            f"{len(conf)} {'shows' if len(conf) == 1 else 'show'} a rise beyond noise{f' ({and_list(conf)})' if conf else ''}, "
            f"{contra} {'a fall or a mixed result' if mixed else 'a fall'}, and {noise} {'stays' if noise == 1 else 'stay'} within noise. Click a line for its items.")


for tc in ("talks", "wf"):
    mu = sum(1 for r in mine_rows[tc].values() if r["v"] == "up")
    md = sum(1 for r in mine_rows[tc].values() if r["v"] == "down")
    ri = [i for i, c in enumerate(CUR) if c["trajectory"] == "rising"]
    conf_m = [f"\u201c{CUR[i]['name']}\u201d" for i in ri if res_mine[tc][i][1] == "confirmed"]
    mine_l = lede(WORDS[tc], mu, md, vmov, len(mine_rows["venue"]), len(ri), conf_m,
                  sum(1 for i in ri if res_mine[tc][i][1] == "contradicted"), any(res_mine[tc][i][0] == "mixed" for i in ri),
                  sum(1 for i in ri if res_mine[tc][i][1] == "noise"))
    C_, K = D["comparisons"][tc], D["checks"][tc]
    rp = [i for i, c in enumerate(D["currents"]) if c["label"] == "rising"]
    page_l = lede(WORDS[tc], C_["up"], C_["down"], V["up"] + V["down"], len(V["themes"]), len(rp),
                  [f"\u201c{D['currents'][i]['name']}\u201d" for i in rp if K["rows"][i]["res"] == "confirmed"], K["tally"].get("rising|contradicted", 0),
                  any(K["rows"][i]["measured"] == "mixed" for i in rp), K["tally"].get("rising|noise", 0))
    check(f"lede sentence with {tc}", mine_l, page_l)
rising_conf = [c["name"] for c, (m, r) in zip(CUR, res_mine["talks"]) if c["trajectory"] == "rising" and r == "confirmed"]
print(f"  (the rising label confirmed with all talks: {rising_conf})")
check("interval coverage in percent (legend, how-to, panel, card key, foot)", round(100 * math.erf(Z95 / math.sqrt(2))), M["ci_pct"])

# ---------------------------------------------------------------- 5. slope charts: ends, ticks, values
section("slope charts: y scale, value labels at both ends (movers), default selection")


def nice_max(m, step):
    return max(step, math.ceil(m / step - 1e-9) * step)


for cid in ("talks", "wf"):
    mm = max(max(r["ci"][0][1], r["ci"][1][1]) for c in (cid, "venue") for r in mine_rows[c].values())
    pm = max(max(t["ci"][0][1], t["ci"][1][1]) for c in (cid, "venue") for t in D["comparisons"][c]["themes"])
    ymax_m, ymax_p = nice_max(mm, 0.02), nice_max(pm, 0.02)
    step = 0.04 if ymax_p > 0.12 else 0.02
    ticks = lambda ym: [str(js_round(v * 100)) + "%" for v in [i * step for i in range(int(ym / step + 1e-9) + 1)]]  # noqa: E731
    check(f"y scale with {cid} (ticks)", ticks(ymax_m), ticks(ymax_p))
for cid in ("talks", "wf", "venue"):
    C = D["comparisons"][cid]
    for t in C["themes"]:
        if t["v"] == "flat":
            continue
        r = mine_rows[cid][t["key"]]
        nm = themes[t["key"]]["name"].split(":")[0]
        check(f"{cid} line '{nm}' ends", f"{share(r['k'][0], N[cid][0])} -> {share(r['k'][1], N[cid][1])}",
              f"{share(t['k'][0], C['n'][0])} -> {share(t['k'][1], C['n'][1])}")


def caption(rows, n, names):
    """rows: [(key, k, z, v)]: the words written at the top of each chart's name column."""
    up = sum(1 for r in rows if r[3] == "up")
    down = sum(1 for r in rows if r[3] == "down")
    if up + down:
        return f"{up} rose and {down} fell beyond noise (coloured); {len(rows) - up - down} within noise (grey)."
    key, k, z, v = max(rows, key=lambda r: abs(r[2]))  # first of the largest |z|, as reduce() keeps it
    return (f"None of {len(rows)} moved beyond noise. Nearest to it: {names[key]}, {share(k[0], n[0])} to {share(k[1], n[1])} "
            f"({js_int(k[0])} of {js_int(n[0])}, {js_int(k[1])} of {js_int(n[1])}), z {z_text(z, v)}.")


short_m = {k: ("Other (no topic)" if t["name"].strip().lower() == "other" else
               t["name"].split(":")[0].strip() if ":" in t["name"] else
               (t["name"].split("?")[0].strip() + "?" if "?" in t["name"] else t["name"])) for k, t in themes.items()}
short_p = {t["key"]: ("Other (no topic)" if t["other"] else t["short"]) for t in D["themes"]}
for cid in ("talks", "wf", "venue"):
    C = D["comparisons"][cid]
    mine_c = caption([(k, r["k"], round(r["z"], 2), r["v"]) for k, r in mine_rows[cid].items()], N[cid], short_m)
    page_c = caption([(t["key"], t["k"], t["z"], t["v"]) for t in C["themes"]], C["n"], short_p)
    check(f"caption inside the {cid} chart", mine_c, page_c)
vk = max(mine_rows["venue"].items(), key=lambda kv: abs(kv[1]["z"]))
vp = max(D["comparisons"]["venue"]["themes"], key=lambda t: abs(t["z"]))
check("papers chart at rest: values at both ends of the line nearest to moving",
      f"{vk[0]}: {share(vk[1]['k'][0], N['venue'][0])} and {share(vk[1]['k'][1], N['venue'][1])}",
      f"{vp['key']}: {share(vp['k'][0], D['comparisons']['venue']['n'][0])} and {share(vp['k'][1], D['comparisons']['venue']['n'][1])}")

top = max(D["comparisons"]["talks"]["themes"], key=lambda t: t["z"])
top_m = max(mine_rows["talks"].items(), key=lambda kv: kv[1]["z"])
check("default selection: top riser", top_m[0], top["key"])
r = top_m[1]
C = D["comparisons"]["talks"]
panel_m = (f"{share(r['k'][0], N['talks'][0])} of 2025 talks ({js_int(r['k'][0])} of {js_int(N['talks'][0])}) to "
           f"{share(r['k'][1], N['talks'][1])} of 2026 talks ({js_int(r['k'][1])} of {js_int(N['talks'][1])}); z {z_text(round(r['z'], 2), r['v'])}. "
           f"95% intervals {pctv(r['ci'][0][0])} to {pctv(r['ci'][0][1])} and {pctv(r['ci'][1][0])} to {pctv(r['ci'][1][1])}.")
panel_p = (f"{share(top['k'][0], C['n'][0])} of 2025 talks ({js_int(top['k'][0])} of {js_int(C['n'][0])}) to "
           f"{share(top['k'][1], C['n'][1])} of 2026 talks ({js_int(top['k'][1])} of {js_int(C['n'][1])}); z {z_text(top['z'], top['v'])}. "
           f"{M['ci_pct']}% intervals {pctv(top['ci'][0][0])} to {pctv(top['ci'][0][1])} and {pctv(top['ci'][1][0])} to {pctv(top['ci'][1][1])}.")
check("item panel verdict line on load", panel_m, panel_p)
check("line under the chance line on load (Listed below)", f"Listed below: {short_m[top_m[0]]}, {js_int(r['k'][0])} + {js_int(r['k'][1])} talks",
      f"Listed below: {short_p[top['key']]}, {js_int(top['k'][0])} + {js_int(top['k'][1])} {C['unit']}")
cur_of_theme = {}
for ci, c in enumerate(CUR):
    for k in c["themes"]:
        assert k not in cur_of_theme
        cur_of_theme[k] = ci
tmeta = {t["key"]: t for t in D["themes"]}
c0 = cur_of_theme.get(top_m[0])
check("item panel: current and label of the default theme", (CUR[c0]["name"], CUR[c0]["trajectory"]),
      (D["currents"][tmeta[top["key"]]["current"]]["name"], D["currents"][tmeta[top["key"]]["current"]]["label"]))

# ---------------------------------------------------------------- 6. ranked rows (every theme, all views)
section("ranked table: every row's shares, counts, z and change in points")


def points(d):
    t = to_fixed(abs(d * 100), 1)
    return ("" if t == "0.0" else "+" if d >= 0 else MINUS) + t + " points"


for cid in ("talks", "wf", "venue"):
    C = D["comparisons"][cid]
    unit = {"talks": "talks", "wf": "World's Fair talks", "venue": "venue papers"}[cid]
    check(f"{cid} column head", f"{js_int(N[cid][0])} {unit} in 2025, {js_int(N[cid][1])} in 2026", f"{js_int(C['n'][0])} {C['unit']} in 2025, {js_int(C['n'][1])} in 2026")
nrow = 0
for cid in ("talks", "wf", "venue"):
    C = D["comparisons"][cid]
    for t in C["themes"]:
        r = mine_rows[cid][t["key"]]
        a_m, b_m = r["k"][0] / N[cid][0], r["k"][1] / N[cid][1]
        a_p, b_p = t["k"][0] / C["n"][0], t["k"][1] / C["n"][1]
        row_m = (f"{share(r['k'][0], N[cid][0])} ({r['k'][0]}) -> {share(r['k'][1], N[cid][1])} ({r['k'][1]}) | z {z_text(round(r['z'], 2), r['v'])} | "
                 f"{points(b_m - a_m)}")
        row_p = (f"{share(t['k'][0], C['n'][0])} ({t['k'][0]}) -> {share(t['k'][1], C['n'][1])} ({t['k'][1]}) | z {z_text(t['z'], t['v'])} | "
                 f"{points(b_p - a_p)}")
        nm = themes[t["key"]]["name"].split(":")[0][:44]
        check(f"{cid} {t['key']:12} {nm}", row_m, row_p)
        nrow += 1
    for v, word in (("up", "Rose beyond noise"), ("flat", "Within noise"), ("down", "Fell beyond noise")):
        check(f"{cid} group head", f"{word}: {sum(1 for r in mine_rows[cid].values() if r['v'] == v)}",
              f"{word}: {sum(1 for t in C['themes'] if t['v'] == v)}", show=False)
print(f"  ({nrow} rows)")

# ---------------------------------------------------------------- 7. claim cards
section("claim cards: label check, score, filters, dumbbells, measured lines, theme counts")
for ci, c in enumerate(CUR):
    pc = D["currents"][ci]
    check(f"current {ci} name/line/label/reason equal currents.json", (c["name"], c["line"], c["trajectory"], c["trajectory_why"]),
          (pc["name"], pc["line"], pc["label"], pc["why"]), show=False)
    for lens in ("talks", "research", "news"):
        mk = [k for k in c["themes"] if k.startswith(lens + ":")]
        check(f"current {ci} {lens} themes", mk, pc["themes"][lens], show=False)
        check(f"current {ci} {lens} theme count (card foot)", len(mk), pc["n_themes"][lens], show=False)
for tc in ("talks", "wf"):
    tally = collections.Counter((c["trajectory"], r) for c, (m, r) in zip(CUR, res_mine[tc]))
    check(f"label tally with {tc}", {f"{a}|{b}": n for (a, b), n in sorted(tally.items())}, D["checks"][tc]["tally"])
    for i, (m, r) in enumerate(res_mine[tc]):
        check(f"{tc} current {i} measured/result", (m, r), (D["checks"][tc]["rows"][i]["measured"], D["checks"][tc]["rows"][i]["res"]), show=False)
    def score(t, L):
        return (f"{t.get('rising|confirmed', 0)} of {L['rising']} rising labels confirmed; {t.get('rising|contradicted', 0)} contradicted, "
                f"{t.get('rising|noise', 0)} within noise | {t.get('steady|consistent', 0)} of {L['steady']} steady labels consistent; "
                f"{t.get('steady|contradicted', 0)} contradicted | {L['peaked']} peaked label cannot be tested")
    check(f"score line with {tc}", score({f"{a}|{b}": n for (a, b), n in tally.items()}, labels), score(D["checks"][tc]["tally"], M["labels"]))
    fm = collections.Counter(r for m, r in res_mine[tc])
    fp = collections.Counter(r["res"] for r in D["checks"][tc]["rows"])
    order = ("confirmed", "contradicted", "noise", "consistent", "untestable")
    check(f"filter chip counts with {tc} (all, confirmed, contradicted, within noise, consistent, cannot test)",
          (len(CUR),) + tuple(fm[k] for k in order), (len(D["currents"]),) + tuple(fp[k] for k in order))
    print(f"    confirmed with {tc}: {[CUR[i]['name'] for i, (m, r) in enumerate(res_mine[tc]) if r == 'confirmed']}; "
          f"contradicted: {[CUR[i]['name'] for i, (m, r) in enumerate(res_mine[tc]) if r == 'contradicted']}")
VERB_S = {"up": "rose", "down": "fell", "flat": "flat"}
for tc in ("talks", "wf"):
    for i, c in enumerate(CUR):
        parts_m, parts_p, db_m, db_p = [], [], [], []
        for cid in (tc, "venue"):
            mr, pr = cur_mine[cid][i], D["comparisons"][cid]["currents"][i]
            check(f"{tc} current {i} {cid}: no theme of this lens (hatched stub)", mr is None, pr is None, show=False)
            if mr is None or pr is None:
                continue
            C = D["comparisons"][cid]
            unit = C["unit"]
            parts_m.append(f"{VERB_S[mr['v']]} in {unit} (z {z_text(round(mr['z'], 2), mr['v'])})")
            parts_p.append(f"{VERB_S[pr['v']]} in {unit} (z {z_text(pr['z'], pr['v'])})")
            db_m.append(f"{share(mr['k'][0], N[cid][0])} -> {share(mr['k'][1], N[cid][1])} [{pctv(mr['ci'][0][0])}-{pctv(mr['ci'][0][1])}, {pctv(mr['ci'][1][0])}-{pctv(mr['ci'][1][1])}]")
            db_p.append(f"{share(pr['k'][0], C['n'][0])} -> {share(pr['k'][1], C['n'][1])} [{pctv(pr['ci'][0][0])}-{pctv(pr['ci'][0][1])}, {pctv(pr['ci'][1][0])}-{pctv(pr['ci'][1][1])}]")
            check(f"{tc} current {i} {cid} list ids", [sorted(mr["ids"][y]) for y in (0, 1)], [sorted(pos_id[j] for j in pr["ids"][y]) for y in (0, 1)], show=False)
            check(f"{tc} current {i} {cid} z within 0.006", abs(mr["z"] - pr["z"]) < 0.006, True, show=False)
        check(f"card {i:2} ({tc}) measured: {c['name'][:40]}", "Measured: " + ", ".join(parts_m) + ".", "Measured: " + ", ".join(parts_p) + ".",
              show=(tc == "talks"))
        check(f"card {i:2} ({tc}) dumbbells", " | ".join(db_m), " | ".join(db_p), show=(tc == "talks" and i % 3 == 0))
# card scale
for tc in ("talks", "wf"):
    mm = max(max(r["ci"][0][1], r["ci"][1][1]) for cid in (tc, "venue") for r in cur_mine[cid] if r)
    pm = max(max(r["ci"][0][1], r["ci"][1][1]) for cid in (tc, "venue") for r in D["comparisons"][cid]["currents"] if r)
    check(f"card axis max with {tc}", nice_max(mm, 0.1), nice_max(pm, 0.1))
# the claim that every reason quotes raw counts: count numbers that are not years, half-years or multipliers
COUNT = re.compile(r"(?<![\d-])(\d+)(?![\d]|x|-H)")
with_counts = 0
for c in CUR:
    nums = [n for n in COUNT.findall(c["trajectory_why"]) if not (len(n) == 4 and n.startswith("20"))]
    with_counts += bool(nums)
check("reasons that quote raw counts (claims intro: 'All 14')", with_counts, M["why_with_counts"])

# ---------------------------------------------------------------- 8. the trap
section("trap: raw counts per half-year, peaks, banners, tooltips")
for lens, rows in (("talks", TALKS), ("research", RESEARCH)):
    TP = D["trap"][lens]
    n = [sum(1 for r in rows if period(r["date"]) == p) for p in PERIODS]
    check(f"{lens} items per half-year", ", ".join(map(js_int, n)), ", ".join(map(js_int, TP["n"])))
    keys = [f"{lens}:{i}" for i in range(19 if lens == "talks" else 20)]
    counts = [[sum(1 for r in rows if theme_of.get(r["id"]) == k and period(r["date"]) == p) for p in PERIODS] for k in keys]
    for j, (k, c) in enumerate(zip(keys, counts)):
        check(f"{lens} {k} trap tooltip", " -> ".join(map(js_int, c)), " -> ".join(map(js_int, TP["counts"][j])), show=(j % 5 == 0))
    ties = [k for k, c in zip(keys, counts) if sorted(c)[-1] == sorted(c)[-2]]
    if ties:
        note(f"{lens}: themes whose raw count ties for the peak: {ties}")
    peak = collections.Counter(PERIODS[max(range(4), key=lambda i: c[i])] for c in counts)
    check(f"{lens} where themes peak", dict(peak), TP["peak"])
    arxn = [sum(1 for r in rows if period(r["date"]) == p and r.get("source") == ARXIV) for p in PERIODS]
    check(f"{lens} arXiv per half-year", arxn, TP["arxiv"])
mine_tt = (f"Raw counts follow the conference calendar: {', '.join(js_int(sum(1 for r in TALKS if period(r['date']) == p)) for p in PERIODS)} talks per half-year. "
           f"So all 19 themes peak in 2026-H1. Measured as shares of all talks, {mup} rose and {mdown} fell.")
TPt = D["trap"]["talks"]
pk = TPt["peak"].get("2026-H1", 0)
page_tt = (f"Raw counts follow the conference calendar: {', '.join(map(js_int, TPt['n']))} talks per half-year. "
           f"So {'all ' + str(len(TPt['counts'])) if pk == len(TPt['counts']) else str(pk) + ' of ' + str(len(TPt['counts']))} themes peak in 2026-H1. Measured as shares of all talks, {T['up']} rose and {T['down']} fell.")
check("talks trap banner", mine_tt, page_tt)
rp = collections.Counter(PERIODS[max(range(4), key=lambda i: c[i])] for c in
                         [[sum(1 for r in RESEARCH if theme_of.get(r["id"]) == f"research:{i}" and period(r["date"]) == p) for p in PERIODS] for i in range(20)])
mine_rt = f"{js_int(len(arx))} arXiv preprints arrive in 2026-H2 only, so {rp['2026-H2']} of 20 themes peak there. Measured as shares of venue papers, {'none' if vmov == 0 else vmov} moved."
TPr = D["trap"]["research"]
page_rt = f"{js_int(TPr['arxiv'][3])} arXiv preprints arrive in 2026-H2 only, so {TPr['peak'].get('2026-H2', 0)} of {len(TPr['counts'])} themes peak there. Measured as shares of venue papers, {'none' if V['up'] + V['down'] == 0 else V['up'] + V['down']} moved."
check("papers trap banner", mine_rt, page_rt)

# ---------------------------------------------------------------- 9. sampling towers
section("sampling towers: items per month, Jan 2025 to Nov 2026")
months = [f"{y}-{m:02d}" for y in (2025, 2026) for m in range(1, 13)][:23]
check("months on the strip", months, M["months"], show=False)
tw = {"talks": [sum(1 for r in TALKS if r["date"][:7] == mo) for mo in months],
      "venue": [sum(1 for r in RESEARCH if r["source"] != ARXIV and r["date"][:7] == mo) for mo in months],
      "arxiv": [sum(1 for r in arx if r["date"][:7] == mo) for mo in months]}
for s in ("talks", "venue", "arxiv"):
    check(f"{s} per month (all 23 towers)", tw[s], D["tower"][s])
for mo in ("2025-06", "2026-04", "2026-11"):
    k = months.index(mo)
    check(f"tower tip {mo}", f"{js_int(tw['venue'][k] + tw['arxiv'][k])} papers: {js_int(tw['venue'][k])} venue, {js_int(tw['arxiv'][k])} arXiv",
          f"{js_int(D['tower']['venue'][k] + D['tower']['arxiv'][k])} papers: {js_int(D['tower']['venue'][k])} venue, {js_int(D['tower']['arxiv'][k])} arXiv")
tm = sorted(r["date"][:7] for r in TALKS)
span = months[months.index(tm[0]):months.index(tm[-1]) + 1]
check("talks fall in N of M months (trap strip, foot)", f"{sum(1 for mo in span if tw['talks'][months.index(mo)])} of {len(span)}",
      f"{M['talk_months'][0]} of {M['talk_months'][1]}")

# ---------------------------------------------------------------- 10. foot and list notes
section("foot, order notes, what it cannot show")
nd = sorted(r["date"] for r in NEWS)
check("news dates (cannot show)", f"{fmt_month(nd[0])} to {fmt_month(nd[-1])}", f"{fmt_month(M['news_dates'][0])} to {fmt_month(M['news_dates'][1])}")
wf25 = [r for r in TALKS if r["source"] == WF[0]]
check("World's Fair 2025 talks without views (cannot show)", f"{sum(1 for r in wf25 if r.get('views') is None)} of {len(wf25)}",
      f"{M['no_views_wf2025']} of {M['wf2025']}")
for cid in ("talks", "wf"):
    rows = POOLS[cid][1]
    check(f"order note with {cid}: talks without views", f"{js_int(sum(1 for r in rows if r.get('views') is None))} of the {js_int(len(rows))}",
          f"{js_int(M['no_views'][cid])} of the {js_int(sum(D['comparisons'][cid]['n']))}")
check("venue papers without citations", sum(1 for r in POOLS["venue"][1] if r.get("cites") is None), M["no_cites"])
venue_dates = collections.defaultdict(set)
for r in POOLS["venue"][1]:
    venue_dates[(label_of(r), r["date"][:4])].add(r["date"])
many = {f"{v} {y}": len(s) for (v, y), s in sorted(venue_dates.items()) if len(s) > 2}
print(f"  (distinct dates per venue-year above two: {many})")


def fine_text(vd, journals):
    """vd: {venue: [dates 2025, dates 2026]} in the page's venue order; the sentence the foot prints."""
    few = sum(1 for n in vd.values() for k in n if k <= 2)
    out = f"{few} of {2 * len(vd)} venue-years carry one or two proceedings dates"
    exc = [(v, n) for v, n in vd.items() if any(k > 2 for k in n)]
    if exc:
        out += "; " + "; ".join(f"{v}{', a journal,' if v in journals else ''} has {n[0]} in 2025 and {n[1]} in 2026" for v, n in exc)
    return out


order_v = [v for v, _ in vcount.most_common()]
mine_vd = {v: [len(venue_dates[(v, y)]) for y in YEARS] for v in order_v}
page_vd = {v: n for v, n, j in M["venue_dates"]}
check("proceedings dates per venue-year (cannot show)", fine_text(mine_vd, {"PACM HCI"}),
      fine_text(page_vd, {v for v, n, j in M["venue_dates"] if j}))

# ---------------------------------------------------------------- 11. theme metadata and arXiv left out
section("theme metadata: names, short names, counts, current, arXiv left out")
for t in D["themes"]:
    src = themes[t["key"]]
    nm = src["name"]
    short = nm.split(":")[0].strip() if ":" in nm else (nm.split("?")[0].strip() + "?" if "?" in nm else nm)
    check(f"{t['key']} name", nm, t["name"], show=False)
    check(f"{t['key']} short label (cut at colon)", short, t["short"], show=False)
    check(f"{t['key']} item count = ids", len(src["ids"]), t["count"], show=False)
    check(f"{t['key']} current", cur_of_theme.get(t["key"]), t["current"], show=False)
    check(f"{t['key']} other", nm.strip().lower() == "other", t["other"], show=False)
    a = sum(1 for r in arx if theme_of.get(r["id"]) == t["key"])
    check(f"{t['key']} arXiv preprints left out (item panel)", a, t["arxiv"], show=(t["key"] in ("research:0", "research:9", "research:18")))

# ---------------------------------------------------------------- 12. every item the lists show
section("items in the lists: id, url, date, source, signal, theme, title, order")
seen = set()
bad = collections.Counter()
for row in ITEMS:
    iid, title, url, date, src, sig, ti = row
    seen.add(iid)
    r = raw.get(iid)
    if r is None:
        bad["id missing"] += 1
        continue
    lens = lens_of[iid]
    bad["url"] += r["url"] != url
    bad["date"] += r["date"] != date
    bad["source label"] += label_of(r) != src
    bad["signal"] += (r.get("views") if lens == "talks" else r.get("cites")) != sig
    bad["theme index"] += f"{lens}:{ti}" != theme_of.get(iid)
    rt = re.sub(r"\s+", " ", (r["title"] or "").replace(" ", " ")).strip()
    if not rt:
        bad["untitled shown wrongly"] += title != "(untitled talk)"
    elif lens == "research":
        bad["paper title"] += title != rt
    else:
        bad["talk title not a part of the source title"] += title.strip('"“” ') not in rt
want = {r["id"] for r in TALKS} | {r["id"] for r in POOLS["venue"][1]}
check("items = every talk and every venue paper", sorted(seen) == sorted(want), True)
check("item count", len(ITEMS), len(want))
for k in ("id missing", "url", "date", "source label", "signal", "theme index", "untitled shown wrongly", "paper title", "talk title not a part of the source title"):
    check(f"items with a wrong {k}", bad[k], 0)


def okey(r):
    s = r.get("views") if lens_of[r["id"]] == "talks" else r.get("cites")
    return (s is None, -(s or 0), -int(r["date"].replace("-", "").ljust(8, "0")), int(r["id"][1:]))


my_order = [r["id"] for r in sorted((raw[x] for x in want), key=okey)]
check("list order: most viewed or cited first, unknown last, then newest", my_order == pos_id, True)

# ---------------------------------------------------------------- summary
print()
print("== summary")
print(f"  checks: {CHECKS[0]}; mismatches: {len(MISMATCH)}")
for s, n in SECTION_COUNTS.items():
    print(f"    {n:5}  {s}")
for m in MISMATCH:
    print("  MISMATCH " + m)
for n_ in NOTES:
    print("  NOTE " + n_)
