#!/usr/bin/env python3
"""Atlas, open map (atlas-v3, 4 Dec 2026): the page's data and its assembled page. It computes the map's grounds and
outlines, terrain contours, each region's top phrases and works, cell and term labels, the five reading marks, the time
series and the currents, checks them against corpus/counts.json, and assembles the page with its fonts (Schibsted
Grotesk and Spline Sans Mono). Run with the project venv (numpy, scipy, contourpy).

  .venv/bin/python atlas-v3/build.py

Reads   corpus/items.jsonl, corpus/map.json, corpus/phrases.json, corpus/item_phrases.json, corpus/currents.json,
        corpus/counts.json, and from areas/ai-discourse/labels/: names-map.json, names-currents.json,
        ai-audit-history.json (the about-AI flag's recall on Hacker News titles, for the foot)
Writes  atlas-v3/data.json, then assembles atlas-v3/index.html (shared system CSS and JS, the page's own fonts)


What it computes
- Every item: map position, cluster, lens, the light-up groups it belongs to (a bit mask), title, link (a prefix
  index and a suffix), date, month (0 = Jan 2025 .. 22 = Nov 2026), its series on the time charts (a talk event, a
  venue and year, a YC batch, a podcast quarter, or the two even streams, arXiv and Hacker News), its signal (views,
  citations, points), its pooled-weight code and whether it is in the fitted set, and its kept phrases
  (item_phrases.json, as indexes into the phrase list, packed as base64).
- A venue paper and its arXiv preprint are one dot: the preprint sits on its paper (`twins`), ships without its
  own title (the page shows its paper's) and counts in arXiv's own series at its own date.
- Grounds and outlines: the works binned on a grid with their pooled weights, each cell owned by the cluster that
  weighs most there, and the owner grid traced as contours.
- Cell labels (the Phrases zoom level): the map is cut into 12 x 12 and 24 x 24 cells; each cell with at least
  CELL_MIN items that carry a phrase gets up to three phrases that set it apart from all other items: weighted
  log-odds with an informative Dirichlet prior (Monroe, Colaresi and Quinn 2008), prior 0.1 x pooled counts,
  z >= 1.96, in at least 3 items of the cell. A phrase whose word stems are all in phrases already listed is
  skipped. The page runs the same test on a box.
- The currents (corpus/currents.json, which holds their number): phrases, core, stability and member items, labelled
  by their top core phrases (code); a model's names (areas/ai-discourse/labels/names-currents.json) ride along for the
  names switch, tagged on the page.
- The opening cluster and the starting box around its label anchor.

Guards: every count against corpus/counts.json, plus: every item has a month in Jan 2025 to Nov 2026;
per-item months match counts.json's monthly counts; monthly totals per source sum to the source totals; series
totals sum to their streams; every lit set the picker offers is non-empty; the pooled weights follow the cap; the
data and the assembled page stay under their size limits.
"""
import base64, collections, json, math, os, pathlib, re, subprocess, sys

import numpy as np
from scipy import ndimage
import contourpy

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "scripts" / "corpus"))
import paths  # noqa: E402  the area (areas/<name>/; --area or DAP_AREA)
import window  # noqa: E402  the corpus window (area.yaml)
import sources  # noqa: E402  the area's sources (area.yaml): caps, labels, min points
C = pathlib.Path(paths.out_dir())  # the area's outputs: corpus/ for this area, runs/<area>/ for any other (paths.py)
LAB = pathlib.Path(paths.LABELS)   # committed model answers (pipeline/DESIGN.md step 2)

# Every area's source picker (`page.groups`) and small maps (`page.dishes`) come from area.yaml. A generic area (like
# areas/examples/tiny) also gets its streams, series, link prefixes and the page's words (atlas-v4/area_words.py) from
# there, its names from code when `names: {kind: code}` or when it has no label files, and its data as
# <outputs>/export/atlas.v1.json (the v4 page's contract) without the v3 page. docs/AREAS-PAGE.md lists what an area
# can set and what happens when it does not: an area with no page section at all still opens.
# The AI discourse area says `page: {built_in: ai-discourse}`: its streams, series, signals and the checks against its
# own counts.json rows are written below in code.
PAGE = paths.config().get("page") or {}
GENERIC = PAGE.get("built_in") is None
assert GENERIC or PAGE.get("groups"), "area.yaml has no page.groups (the page's source picker)"
CODE_NAMES = (paths.config().get("names") or {}).get("kind") == "code" or (GENERIC and not (LAB / "names-map.json").exists())
OUT = C / "export" / "atlas.v1.json" if GENERIC else HERE / "data.json"

LENSES = paths.config()["lenses"]  # index order used by the page (area.yaml)
SIDES = paths.config().get("sides") or {}   # the named sides a comparison sets against each other (area.yaml)
if GENERIC:
    HN_SRC, ARXIV_SRC, CAPPED = None, None, {}
else:
    HN_SRC, ARXIV_SRC = sources.by_id("hn"), sources.by_id("arxiv-hc")
    CAPPED = {"arXiv": ARXIV_SRC["cap"], HN_SRC["label"]: HN_SRC["cap"]}   # source_group -> its pooled-view cap

# grid for territories: covers the unit square plus a margin, cell ~0.005 of the map
PAD, G = 0.03, 212
SIGMA = 2.0
FLOOR = 0.012
SMOOTH_MASK = 1.1
MIN_RING = 6.0
SIMPLIFY = 0.35

# cell labels (06's test, on phrases)
GRIDS = [12, 24]
CELL_MIN = 8          # items that carry a phrase, in the cell
TERM_MIN_IN = 3       # items in the cell that carry the phrase
Z_MIN = 1.96
TERMS_PER_CELL = 3
CELL_CANDS = 8        # candidates per cell before the display order below picks three
PRIOR_SCALE = 0.1     # the prior of scripts/build_terms.py: 0.1 x pooled counts

HEX_W = 1 / 20        # small maps: hexagon width (flat side to flat side) as a share of the map's width (06)
FEW_DISH = 100        # a small map with fewer items than this says "few items" (06)
BOX_HALF = 0.05       # the starting box: the opening cluster's label anchor +- this
EVEN_RATIO = 1.3      # a cluster where research and builders, pooled, are within this ratio is "even"
FAR_RATIO = 8         # ... and one that leans this many times or more one way is "far"
DATA_MAX = 12e6 if GENERIC else 4.8e6      # bytes
# terrain: density of the works, 15 contour levels at density quantiles
# 0.08 to 0.98 of the cells above 1% of the peak; every fifth level (4, 9, 14) is an index contour
TG = 320              # terrain grid over the padded square
TSIGMA = 3.0          # cells
T_LEVELS = 15
T_INDEX = [4, 9, 14]
T_SIMPLIFY = 0.45     # cells, Douglas-Peucker
BRIDGE = "human-ai team"   # the bridge mark's phrase
PAGE_MAX = 6e6
# terms (atlas-v3): the words on the map
TERM_MIN = 8          # works that carry the phrase, on the map
TERM_R = 0.035        # radius of "there", in map units (the map is the unit square)
TERM_LOCAL = 6        # works with the phrase within TERM_R of its spot
TERM_LIFT = 2.5       # its share there against its share of the map
TERM_MAX = 700
# finer levels (4 Dec 2026: a zoomed-in view should be well labelled, not sparse): the same rule at a smaller
# radius, and a phrase may sit in several places (each a local peak of its works). (radius, works there at least, most kept)
TERM_FINE = [(0.018, 5, 1400), (0.009, 3, 2600), (0.0045, 2, 3600)]
TERM_SAME = 0.12      # the same phrase again only this far (map units) from any place it has, or 5 x the level's radius
TERM_PLACES = 6       # and in at most this many places in all (a broad phrase like "AI agents" passed at 23 places)

MONTHS = window.MONTHS        # "2025-01" .. "2026-11"
QUARTERS = window.QUARTERS


def load():
    items = {}
    for line in open(C / "items.jsonl"):
        it = json.loads(line)
        if GENERIC:   # what a stage may leave out
            y, mo = it["month"].split("-")
            for k, v in (("source_group", it["source_label"]), ("pool_weight", 1), ("in_fit", True), ("url", ""),
                         ("quarter", f"{y}-Q{(int(mo) - 1) // 3 + 1}")):
                if it.get(k) is None:
                    it[k] = v
        items[it["id"]] = it
    m = json.load(open(C / "map.json"))
    ph = json.load(open(C / "phrases.json"))
    iph = json.load(open(C / "item_phrases.json"))
    cur = json.load(open(C / "currents.json"))
    names = {} if CODE_NAMES else json.load(open(LAB / "names-map.json"))
    cnames = {} if CODE_NAMES else json.load(open(LAB / "names-currents.json"))
    counts = json.load(open(C / "counts.json"))
    return items, m, ph, iph, cur, names, cnames, counts


# ---------------- light-up groups (area.yaml page.groups: each source and stream, plus each podcast show) ----------------
is_venue = lambda it: it["lens"] == "research" and it["source_group"] != "arXiv"   # the AI area's signal: citations


def page_match(m, it):
    """A `page.groups` match: every field equal, a list means one of, a `not` mapping must not match."""
    for k, v in m.items():
        if k == "not":
            if page_match(v, it):
                return False
        elif isinstance(v, list):
            if it.get(k) not in v:
                return False
        elif it.get(k) != v:
            return False
    return True


# a generic area: one group per lens its own groups leave out, so every item is in a small map (the Filters list shows
# each source label inside its lens by itself)
SPECS = list(PAGE.get("groups") or [])
if GENERIC:
    covers = lambda l, keys: any(g["match"] == {"lens": l} for g in SPECS if keys is None or g["key"] in keys)
    for l in LENSES:
        if not covers(l, None):
            key = l if l not in {g["key"] for g in SPECS} else l + "-lens"
            SPECS.append({"key": key, "label": l[:1].upper() + l[1:], "match": {"lens": l}})
# (key, label, optgroup, rule, pooled): pooled when the group spans streams of different sizes (area.yaml page.groups)
GROUPS = [(g["key"], g["label"], g.get("og", "Sources"), (lambda m: lambda it: page_match(m, it))(g["match"]),
           bool(g.get("pool"))) for g in SPECS]
DISHES = list(PAGE.get("dishes") or ([next(g["key"] for g in SPECS if g["match"] == {"lens": l}) for l in LENSES] if GENERIC else [g[0] for g in GROUPS]))   # the small maps by source, in this order
if GENERIC:   # ... and the lens groups last, for the items no small map above holds
    DISHES += [k for l in LENSES for k in [next(g["key"] for g in SPECS if g["match"] == {"lens": l})] if k not in DISHES]
assert GENERIC or {"research", "builders"} <= {g[0] for g in GROUPS}, "page.groups needs `research` and `builders` (the side lens)"
assert set(DISHES) <= {g[0] for g in GROUPS}, "page.dishes names a group that page.groups lacks"
assert len({g[0] for g in GROUPS}) == len(GROUPS), "page.groups: a key twice"
assert len(GROUPS) <= 30, "page.groups: at most 30 (a lens without a group of its own adds one)"


# ---------------- geometry helpers ----------------
def dp(points, tol):
    """Douglas-Peucker on an (n, 2) array, iterative."""
    n = len(points)
    if n < 4:
        return points
    keep = np.zeros(n, bool)
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        p, q = points[a], points[b]
        seg = q - p
        L = math.hypot(*seg)
        mid = points[a + 1:b]
        if L == 0:
            d = np.hypot(*(mid - p).T)
        else:
            d = np.abs(seg[0] * (mid[:, 1] - p[1]) - seg[1] * (mid[:, 0] - p[0])) / L
        k = int(np.argmax(d))
        if d[k] > tol:
            keep[a + 1 + k] = True
            stack += [(a, a + 1 + k), (a + 1 + k, b)]
    return points[keep]


def ring_area(r):
    x, y = r[:, 0], r[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def to_map(v):
    return -PAD + (v + 0.5) * (1 + 2 * PAD) / G


def trace(mask):
    z = ndimage.gaussian_filter(mask.astype(float), SMOOTH_MASK)
    z = np.pad(z, 1)
    gen = contourpy.contour_generator(z=z.T)
    rings = []
    for line in gen.lines(0.5):
        if len(line) < 4 or ring_area(line) < MIN_RING:
            continue
        line = dp(line, SIMPLIFY)
        if len(line) < 4:
            continue
        pts = to_map(line - 1)
        rings.append([int(round(v * 10000)) for v in pts.ravel()])
    return rings


def deepest(mask):
    lab, n = ndimage.label(mask)
    if n == 0:
        return None
    sizes = ndimage.sum(mask, lab, range(1, n + 1))
    big = lab == (int(np.argmax(sizes)) + 1)
    d = ndimage.distance_transform_edt(np.pad(big, 1))[1:-1, 1:-1]
    i, j = np.unravel_index(int(np.argmax(d)), d.shape)
    return [round(float(to_map(i)), 4), round(float(to_map(j)), 4)], round(float(d[i, j]), 1)


def is_multi(key):
    return bool(re.search(r"[\s\-]", key.strip()))


def stems(key):
    return {w[:5] for w in re.split(r"[\s\-/]+", key.lower()) if w}


def pick_label(phr, disp, k=3):
    if not phr:
        return []
    out = [phr[0]["key"]]
    used = set(stems(phr[0]["key"]))
    for multi in (True, False):
        for p in phr[1:12]:
            if len(out) >= k:
                break
            if p["key"] in out or (multi and " " not in p["key"] and "-" not in p["key"]):
                continue
            s = stems(p["key"])
            if s & used:
                continue
            out.append(p["key"])
            used |= s
    return [disp.get(x, x) for x in out]


URL_PREFIXES = ["https://arxiv.org/abs/", "https://news.ycombinator.com/item?id=", "https://doi.org/",
                "https://www.youtube.com/watch?v=", "https://www.ycombinator.com/companies/", "https://", "http://"]
STREAMS = ["talks", "venue", "arxiv", "news", "yc", "podcasts"]  # research split in two
if GENERIC:
    URL_PREFIXES = [p for p in PAGE.get("url_prefixes") or [] if p] + [p for p in ("https://", "http://") if p not in (PAGE.get("url_prefixes") or [])] + [""]
    STREAMS = list(PAGE.get("streams") or LENSES)   # a generic area: one stream per lens, in the order page.streams gives
    assert sorted(STREAMS) == sorted(LENSES), "page.streams: the lenses, each once"


def stream_of(it):
    if GENERIC:
        return it["lens"]
    if it["lens"] == "research":
        return "arxiv" if it["source_group"] == "arXiv" else "venue"
    return it["lens"]


def split_url(u):
    for k, p in enumerate(URL_PREFIXES):
        if p and u.startswith(p):
            return k, u[len(p):]
    if GENERIC:   # no address, or one no web page links to: the page shows the title as plain text
        return URL_PREFIXES.index(""), ""
    raise ValueError(u)


YC_SEASON = {"W": "Winter", "X": "Spring", "S": "Summer", "F": "Fall"}
INVISIBLE = re.compile(r"[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]")


def yc_name(label):
    """'YC X25' -> 'YC Spring 2025' (the batch letters as the corpus rows name them)"""
    m_ = re.fullmatch(r"YC ([WXSF])(\d\d)", label)
    return f"YC {YC_SEASON[m_.group(1)]} 20{m_.group(2)}" if m_ else label


def clean_title(t):
    """drop zero-width and direction marks a reader cannot see, then close up the spaces they leave"""
    return re.sub(r"\s{2,}", " ", INVISIBLE.sub("", t)).strip()


def series_of(it):
    """the item's series on the time charts: (stream, name, kind)"""
    if GENERIC:   # area.yaml sources.series: `line` (one series for the source) or `event` (one per source label)
        src = sources.source_of(it)
        return (it["lens"], src.get("label", it["source_label"]), "line") if src.get("series") == "line" else \
            (it["lens"], it["source_label"], "event")
    l = it["lens"]
    if l == "talks":
        lab = it["source_label"]
        if lab.endswith(" online") and lab != "CODE 2025 online":  # 06's rule: online recordings join their event
            lab = lab[: -len(" online")]
        return "talks", lab, "event"
    if l == "research":
        if it["source_group"] == "arXiv":
            return "arxiv", "arXiv cs.HC", "line"
        return "venue", f"{it['source_group']} {it['month'][:4]}", "event"
    if l == "news":
        return "news", "Hacker News", "line"
    if l == "yc":
        return "yc", yc_name(it["source_label"]), "event"
    return "podcasts", "Podcasts " + it["quarter"].replace("-", " "), "event"


def b64(arr):
    return base64.b64encode(np.ascontiguousarray(arr).tobytes()).decode()


# ---------------- phrases that set a set of items apart (06's test, on phrases) ----------------
def log_odds_z(yi, yj, prior):
    a0 = prior.sum()
    ni, nj = yi.sum(), yj.sum()
    with np.errstate(divide="ignore", invalid="ignore"):
        delta = np.log((yi + prior) / (ni + a0 - yi - prior)) - np.log((yj + prior) / (nj + a0 - yj - prior))
        return delta / np.sqrt(1.0 / (yi + prior) + 1.0 / (yj + prior))


def distinct(yi, df, keys, k, min_in=TERM_MIN_IN):
    yj = df - yi
    z = log_odds_z(yi.astype(float), yj.astype(float), PRIOR_SCALE * df.astype(float))
    cand = np.where((yi >= min_in) & (z >= Z_MIN))[0]
    cand = cand[np.lexsort((cand, -z[cand]))]  # z descending, ties by index
    out, used = [], set()
    for t in cand.tolist():
        s = stems(keys[t])
        if s <= used:
            continue
        out.append([int(t), int(yi[t]), round(float(z[t]), 3)])
        used |= s
        if len(out) == k:
            break
    return out


def code_name(label, lens_counts):
    """A place's name and line by code (area.yaml names: {kind: code}): its top phrases, and the lenses it holds most of."""
    tot = sum(lens_counts.values()) or 1
    top = sorted(lens_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:2]
    name = ", ".join(label) if label else "(no distinct phrase)"
    many = (PAGE.get("words") or {}).get("lenses") or {}   # what several items of a lens are called
    return {"name": name[:1].upper() + name[1:], "line": ", ".join(f"{round(100 * n / tot)}% {(many.get(l) or {}).get('many') or l}" for l, n in top) + "." if len(lens_counts) > 1 else ""}


def bridge_phrase(vkeys, item_ph, twins, dots, CI, region_of):
    """A generic area's bridge mark: the phrase whose works split most evenly between two regions (most works in the
    second region; ties by the phrase's index), by code."""
    twin_of_k = {v: t for t, v in twins}
    by = collections.defaultdict(collections.Counter)
    for k in np.where(dots)[0]:
        s_ = set(item_ph[k].tolist()) | (set(item_ph[twin_of_k[k]].tolist()) if k in twin_of_k else set())
        for t in s_:
            by[t][region_of[int(CI[k])]] += 1
    if not by:
        return 0
    best = max(by, key=lambda t: ((by[t].most_common(2) + [(None, 0)])[1][1], -t))
    return int(best)


def main():
    sys.path.insert(0, str(ROOT / "scripts" / "corpus"))
    from preflight import need
    need("atlas-v3/build.py", [(f"{paths.rel(C)}/{f}", "not in a fresh clone: make fetch, make enrich, make build (README: What works from a clone); or make " + t) for f, t in (
        ("items.jsonl", "corpus"), ("counts.json", "corpus"), ("phrases.json", "phrases"), ("item_phrases.json", "phrases"),
        ("map.json", "map stranded"), ("currents.json", "currents"))] +
        ([] if CODE_NAMES else [(f"{paths.rel(paths.LABELS)}/{f}", "committed: the model's names") for f in ("names-map.json", "names-currents.json", "names-members.json")]))
    if not CODE_NAMES:
        import names_guard  # the model's names must fit this build (fails it otherwise)
        names_guard.check()
    items, m, ph, iph, cur, names, cnames, counts = load()
    disp = {p["key"]: p["display"] for p in ph["phrases"]}
    mitems = m["items"]
    TOTAL = counts["total"]
    N = len(mitems)
    assert N == len(items) == TOTAL, (N, len(items), TOTAL)
    regs = sorted([c for c in m["clusters"] if c["level"] == "region"], key=lambda c: c["id"])
    clus = sorted([c for c in m["clusters"] if c["level"] == "cluster"], key=lambda c: c["id"])
    want = paths.config()["map"]["grouping"]["levels"]   # area.yaml: the levels the map was cut at
    assert len(regs) == want["region"] and len(clus) == want["cluster"], (len(regs), len(clus), want)
    assert [c["id"] for c in clus] == list(range(len(clus)))
    assert sum(c["n"] for c in clus) == TOTAL
    K = len(clus)

    code = {}
    for r in regs:
        kids = sorted([c for c in clus if c["parent"] == r["id"]], key=lambda c: -c["n"])
        for k, c in enumerate(kids):
            code[c["id"]] = f"{r['id'] + 1}" + ("abcdefghijklmnopqrstuvwxyz"[k] if k < 26 else "abcdefghijklmnopqrstuvwxyz"[k // 26 - 1] + "abcdefghijklmnopqrstuvwxyz"[k % 26])

    # ---------------- pooled weights and the fitted set ----------------
    wvals = {0: 0.0, 1: 1.0, 2: 0.0, 3: 0.0} if GENERIC else {0: 0.0, 1: 1.0}
    for code_, src in (() if GENERIC else ((2, "arXiv"), (3, "Hacker News"))):
        vals = {it["pool_weight"] for it in items.values() if it["source_group"] == src and not it.get("twin_of")}
        assert len(vals) == 1, (src, vals)
        wvals[code_] = vals.pop()

    if GENERIC:   # a capped source weighs less in the pooled views: at most two such weights (the data has two bits for a weight)
        less = sorted({it["pool_weight"] for it in items.values()} - {0, 1})
        assert len(less) <= 2, f"pool_weight takes {len(less)} values besides 0 and 1; the page data holds two"
        wvals.update({2 + k: v for k, v in enumerate(less)})

    def wcode(it):
        if it.get("twin_of"):
            assert it["pool_weight"] == 0
            return 0
        if GENERIC:
            return {0: 0, 1: 1, **{v: 2 + k for k, v in enumerate(less)}}[it["pool_weight"]]
        if it["source_group"] == "arXiv":
            return 2
        if it["source_group"] == "Hacker News":
            return 3
        assert it["pool_weight"] == 1, it["id"]
        return 1
    for src, cap in CAPPED.items():   # a capped stream weighs its cap in the pooled views
        w = sum(wvals[wcode(it)] for it in items.values() if it["source_group"] == src)
        assert abs(w - cap) < 1, (src, w, cap)
    fit_n = sum(1 for mi in mitems if mi["fit"])
    assert fit_n == sum(1 for it in items.values() if it["in_fit"]), fit_n
    assert all(mi["fit"] == items[mi["id"]]["in_fit"] for mi in mitems)
    for src, cap in CAPPED.items():
        assert sum(1 for it in items.values() if it["source_group"] == src and it["in_fit"]) == cap, (src, cap)

    # ---------------- time: months, series ----------------
    month_ix = {mo: k for k, mo in enumerate(MONTHS)}
    bad = [it["id"] for it in items.values() if it["month"] not in month_ix]
    assert not bad, (f"items outside the window, {window.LABEL} (area.yaml)", bad[:5])
    per_month = collections.Counter(f"{it['lens']}|{it['month']}" for it in items.values())
    assert dict(per_month) == counts["months"], "per-item months differ from counts.json"
    for l in LENSES:  # monthly totals per lens sum to the lens totals
        assert sum(v for k, v in counts["months"].items() if k.startswith(l + "|")) == counts["lens"][l], l

    def row_key(it):  # the counts.json row an item belongs to
        l = it["lens"]
        if GENERIC:
            return f"{l}|{it['source_label']}"
        if l == "research":
            return "research|arXiv cs.HC|preprint" if it["source_group"] == "arXiv" else f"research|{it['source_group']}|main"
        if l == "news":
            return "news|Hacker News"
        if l == "yc":
            return "yc|" + yc_name(it["source_label"])[3:]
        return f"{l}|{it['source_label']}"
    src_month = collections.defaultdict(collections.Counter)
    for it in items.values():
        src_month[row_key(it)][it["month"]] += 1
    assert set(src_month) == set(counts["rows"]), set(src_month) ^ set(counts["rows"])
    for rk, row in counts["rows"].items():  # monthly totals per source sum to the source totals, and per year
        mo = src_month[rk]
        assert sum(mo.values()) == row["n"], (rk, sum(mo.values()), row["n"])
        for y in window.YEARS:
            assert sum(v for k, v in mo.items() if k.startswith(y)) == row.get(y, 0), (rk, y)
    # quarters as the corpus has them
    for it in items.values():
        q = (int(it["month"][5:]) - 1) // 3 + 1
        assert it["quarter"] == f"{it['month'][:4]}-Q{q}", it["id"]

    ser_items = collections.defaultdict(list)
    for mi in mitems:
        it = items[mi["id"]]
        ser_items[series_of(it)].append(it)
    s_order = sorted(ser_items, key=lambda s: (STREAMS.index(s[0]), np.mean([month_ix[i["month"]] for i in ser_items[s]]), s[1]))
    s_index = {s: k for k, s in enumerate(s_order)}
    series = []
    for s in s_order:
        its = ser_items[s]
        mo = [month_ix[i["month"]] for i in its]
        series.append({"stream": STREAMS.index(s[0]), "name": s[1], "kind": s[2], "n": len(its),
                       "x": round(float(np.mean(mo)), 3), "from": min(mo), "to": max(mo)})
    stream_tot = collections.Counter(stream_of(it) for it in items.values())
    for j, st in enumerate(STREAMS):  # series totals sum to their streams
        assert sum(s["n"] for s in series if s["stream"] == j) == stream_tot[st], st
    # by month, per stream, as a cross-check for the page's timeline
    stream_month = [[0] * len(MONTHS) for _ in STREAMS]
    for it in items.values():
        stream_month[STREAMS.index(stream_of(it))][month_ix[it["month"]]] += 1
    for l in LENSES:
        js = [STREAMS.index("venue"), STREAMS.index("arxiv")] if l == "research" and not GENERIC else [STREAMS.index(l)]
        for k, mo in enumerate(MONTHS):
            assert sum(stream_month[j][k] for j in js) == counts["months"].get(f"{l}|{mo}", 0), (l, mo)

    # ---------------- phrases ----------------
    kept = [p for p in ph["phrases"] if p["keep"]]
    inv = collections.Counter(k for v in iph.values() for k in v)
    kept.sort(key=lambda p: (-inv[p["key"]], p["key"]))
    vkeys = [p["key"] for p in kept]
    v_ix = {k: i for i, k in enumerate(vkeys)}
    TYPES = ["topic", "product", "method", "org"]
    assert len(vkeys) < 65536 and all(p["type"] in TYPES for p in kept)
    assert all(k in v_ix for v in iph.values() for k in v), "item_phrases names a phrase that is not kept"
    assert all(inv[k] > 0 for k in vkeys), "a kept phrase with no item"

    # ---------------- items ----------------
    lens_n = collections.Counter(items[mi["id"]]["lens"] for mi in mitems)
    assert dict(lens_n) == counts["lens"], (lens_n, counts["lens"])
    idx = {mi["id"]: k for k, mi in enumerate(mitems)}
    src_labels, src_index = [], {}
    cols = {k: [] for k in ("id", "x", "y", "c", "l", "m", "t", "p", "u", "d", "s", "sg", "w", "mo", "se")}
    if GENERIC and any(it.get("ref") for it in items.values()):
        cols["r"] = []   # one line under the title that says where to look
    gcount, gweight = collections.Counter(), collections.Counter()
    twins = []
    ph_off = np.zeros(N + 1, np.uint32)
    ph_flat = []
    for k, mi in enumerate(mitems):
        it = items[mi["id"]]
        lab = it["source_label"]
        if it["lens"] == "yc":
            lab = yc_name(lab)
        lab_key = (it["lens"], lab) if GENERIC else lab   # one label on two lenses is two sources
        if lab_key not in src_index:
            src_index[lab_key] = len(src_labels)
            src_labels.append(lab)
        wc = wcode(it)
        mask = 0
        for b, (gk, _, _, rule, _) in enumerate(GROUPS):
            if rule(it):
                mask |= 1 << b
                gcount[gk] += 1
                gweight[gk] += wvals[wc]
        title = clean_title(it["title"])
        if it["lens"] == "yc" and it.get("one_liner"):
            title = f"{it['title']}: {it['one_liner']}"
        title = clean_title(title)
        if len(title) > 150:
            title = title[:147].rstrip() + "..."
        if it.get("twin_of"):
            v = mitems[idx[it["twin_of"]]]
            assert (v["x"], v["y"], v["cluster"]) == (mi["x"], mi["y"], mi["cluster"]), it["id"]
            assert items[it["twin_of"]].get("twin") == it["id"], it["id"]
            twins.append([k, idx[it["twin_of"]]])
            title = ""  # the page shows its venue paper's title
        sig = (it.get("signal") if GENERIC else it["views"] if it["lens"] in ("talks", "podcasts") else it["cites"] if is_venue(it)
               else it["hn_points"] if it["lens"] == "news" else None)
        pk, rest = split_url(it["url"])
        if "r" in cols:
            cols["r"].append(clean_title(str(it.get("ref") or ""))[:160] or None)
        cols["id"].append(it["id"]); cols["x"].append(int(round(mi["x"] * 10000))); cols["y"].append(int(round(mi["y"] * 10000)))
        cols["c"].append(mi["cluster"]); cols["l"].append(LENSES.index(it["lens"])); cols["m"].append(mask)
        cols["t"].append(title); cols["p"].append(pk); cols["u"].append(rest); cols["d"].append(it["date"] or it["month"])
        cols["s"].append(src_index[lab_key]); cols["sg"].append(sig); cols["w"].append(wc + (4 if mi["fit"] else 0))
        cols["mo"].append(month_ix[it["month"]]); cols["se"].append(s_index[series_of(it)])
        pl = [v_ix[x] for x in iph.get(it["id"], [])]
        assert len(pl) == len(set(pl)), it["id"]
        ph_flat.extend(pl)
        ph_off[k + 1] = len(ph_flat)
    ph_flat = np.array(ph_flat, np.uint16)
    assert not any(INVISIBLE.search(t) for t in cols["t"]), "a title keeps an invisible character"
    assert int(ph_off[-1]) == sum(len(v) for v in iph.values())

    # group counts against counts.json rows (the AI discourse area's own rows; a generic area checks its groups below)
    rows, lensc = counts["rows"], counts["lens"]
    if not GENERIC:
        venue_rows = {"uist": "UIST", "chi": "CHI", "iui": "IUI", "dis": "DIS", "cscw": "PACM HCI", "cc": "C&C"}
        for gk, v in venue_rows.items():
            assert gcount[gk] == rows[f"research|{v}|main"]["n"], (gk, gcount[gk])
        assert gcount["uist_ai"] == rows["research|UIST|main"]["ai"]
        assert gcount["uist_noai"] == rows["research|UIST|main"]["n"] - rows["research|UIST|main"]["ai"]
        assert gcount["venue"] == sum(rows[f"research|{v}|main"]["n"] for v in venue_rows.values())
        assert gcount["arxiv"] == rows["research|arXiv cs.HC|preprint"]["n"]
        assert gcount["news"] == rows["news|Hacker News"]["n"] == lensc["news"]
        assert gcount["yc"] == lensc["yc"] == sum(v["n"] for k, v in rows.items() if k.startswith("yc|"))
        assert gcount["podcasts"] == lensc["podcasts"] == sum(v["n"] for k, v in rows.items() if k.startswith("podcasts|"))
        shows = [(g["key"], g["match"]["source_label"]) for g in PAGE["groups"] if g.get("og") == "Podcast shows"]
        assert {s for _, s in shows} == {k.split("|", 1)[1] for k in rows if k.startswith("podcasts|")}, "a show without its group"
        for gk, show_name in shows:   # area.yaml page.groups, optgroup "Podcast shows"
            assert gcount[gk] == rows[f"podcasts|{show_name}"]["n"], gk
        assert gcount["talks"] == lensc["talks"] == gcount["aie"] + gcount["config"] + gcount["hatch"]
        assert gcount["config"] == sum(v["n"] for k, v in rows.items() if k.startswith("talks|") and ("Config" in k or "Schema" in k))
        assert gcount["hatch"] == sum(v["n"] for k, v in rows.items() if k.startswith("talks|Hatch"))
        assert gcount["venue"] + gcount["arxiv"] == gcount["research"] == lensc["research"]
        assert gcount["builders"] == TOTAL - lensc["research"]
    assert len(twins) == sum(1 for it in items.values() if it.get("twin")), len(twins)
    if not GENERIC:
        assert f"{HN_SRC['min_points']}+ points" in [g for g in GROUPS if g[0] == "news"][0][1], "page.groups news label: min_points"
        assert abs(gweight["research"] - (gcount["venue"] + CAPPED["arXiv"])) < 1 and abs(gweight["news"] - CAPPED[HN_SRC["label"]]) < 1
    else:   # a generic area's groups: a group that is one lens matches counts.json
        for g in SPECS:
            if list(g["match"]) == ["lens"] and isinstance(g["match"]["lens"], str):
                assert gcount[g["key"]] == lensc.get(g["match"]["lens"], 0), g["key"]
    # every item weighs 1 except the capped streams (their cap in all) and twins (0): the fitted items, plus the items
    # placed on a frozen map after its fit (area.yaml map.fit_keys; the podcasts of 5 Dec 2026), which weigh 1 unfitted
    placed_after = sum(1 for it in items.values() if not it["in_fit"] and wcode(it) == 1)
    assert GENERIC or abs(sum(gweight[g] for g in ("research", "builders")) - (fit_n + placed_after)) < 1
    for gk, _, _, _, _ in GROUPS:  # every source the picker offers lights something
        if GENERIC and not gcount[gk]:
            print(f"page.groups: {gk} matches no item")
            continue
        assert gcount[gk] > 0, gk

    # ---------------- territories ----------------
    X = np.array([mi["x"] for mi in mitems]); Y = np.array([mi["y"] for mi in mitems])
    CI = np.array([mi["cluster"] for mi in mitems])
    WT = np.array([wvals[w & 3] for w in cols["w"]])
    TW = np.array([w & 3 == 0 for w in cols["w"]])
    gi = np.clip(((X + PAD) / (1 + 2 * PAD) * G).astype(int), 0, G - 1)
    gj = np.clip(((Y + PAD) / (1 + 2 * PAD) * G).astype(int), 0, G - 1)
    dens = np.zeros((K, G, G))
    for c in range(K):
        h = np.zeros((G, G))
        sel = CI == c
        np.add.at(h, (gi[sel], gj[sel]), WT[sel])
        dens[c] = ndimage.gaussian_filter(h, SIGMA)
    total = dens.sum(0)
    owner = np.where(total > FLOOR, dens.argmax(0), -1)
    region_of = {c["id"]: c["parent"] for c in clus}
    rowner = np.where(owner >= 0, np.vectorize(lambda o: region_of.get(o, -1))(owner), -1)
    cell_owner = owner[gi, gj]
    dots = ~TW
    in_sea = int(((cell_owner < 0) & dots).sum())

    out_clusters = []
    for c in clus:
        cid = c["id"]
        mask = owner == cid
        members = CI == cid
        inside = int(((cell_owner == cid) & members & dots).sum())
        anc = deepest(mask)
        lens = [c["lens"].get(l, 0) for l in LENSES]
        ntw = int((members & TW).sum())
        assert sum(lens) + ntw == c["n"] == int(members.sum()), (cid, lens, ntw, c["n"])
        st_n = collections.Counter(stream_of(items[mitems[k]["id"]]) for k in np.where(members)[0])
        lensw = [0.0] * len(LENSES)
        for k in np.where(members)[0]:
            lensw[cols["l"][k]] += WT[k]
        assert c["n_fit"] == sum(1 for k in np.where(members)[0] if mitems[k]["fit"])
        central = {}
        for l in LENSES:
            ids = (c.get("central") or {}).get(l) or []
            if ids:
                central[l] = [idx[i] for i in ids[:3]]
        nm = names["clusters"][str(cid)] if not CODE_NAMES else code_name(pick_label(c["phrases"], disp), c["lens"])
        out_clusters.append({
            "id": cid, "code": code[cid], "region": c["parent"], "n": c["n"], "works": int((members & dots).sum()),
            "twins": ntw, "n_fit": c["n_fit"], "lens": lens, "streams": [st_n.get(s_, 0) for s_ in STREAMS],
            "lensw": [round(v, 2) for v in lensw],
            "label": pick_label(c["phrases"], disp),
            "phrases": [[v_ix[p["key"]], p["n"], p["z"]] for p in c["phrases"][:14]],
            "name": nm["name"], "line": nm["line"],
            "inside": inside, "cells": int(mask.sum()),
            "anchor": anc[0] if anc else [c["x"], c["y"]], "centre": [c["x"], c["y"]],
            "central": central, "rings": trace(mask),
        })
    out_regions = []
    for r in regs:
        mask = rowner == r["id"]
        anc = deepest(mask)
        nm = names["regions"][str(r["id"])] if not CODE_NAMES else code_name(pick_label(r["phrases"], disp, 2), r["lens"])
        out_regions.append({
            "id": r["id"], "code": str(r["id"] + 1), "n": r["n"],
            "lens": [r["lens"].get(l, 0) for l in LENSES],
            "label": pick_label(r["phrases"], disp, 2),
            "phrases": [[v_ix[p["key"]], p["n"], p["z"]] for p in r["phrases"][:14] if p["key"] in v_ix],
            "works": int(((np.vectorize(lambda c: region_of[c])(CI) == r["id"]) & dots).sum()),
            "wlens": [int(((np.vectorize(lambda c: region_of[c])(CI) == r["id"]) & dots & (np.array(cols["l"]) == li)).sum()) for li in range(len(LENSES))],
            "name": nm["name"], "line": nm["line"],
            "anchor": anc[0] if anc else [r["x"], r["y"]], "rings": trace(mask),
        })
        assert r["n"] > 0
        assert sum(out_regions[-1]["wlens"]) == out_regions[-1]["works"], r["id"]
    for c in out_clusters:
        assert c["n"] > 0, c["code"]
    # a small cluster spread thinly over the map can own no cell of the grounds (3 Dec 2026, the full-text map: one
    # 64-item mixed cluster); it then has no outline, its label sits at its items' centre and its dots count as outside
    no_ground = [c["code"] for c in out_clusters if not c["rings"]]
    assert GENERIC or len(no_ground) <= 2, no_ground
    if no_ground:
        print("clusters with no ground of their own (no outline):", no_ground)

    # ---------------- cell labels: phrases that set a cell apart (weighted log-odds, informative prior) ----------------
    VN = len(vkeys)
    item_ph = [ph_flat[ph_off[k]:ph_off[k + 1]] for k in range(N)]
    df = np.zeros(VN, np.int64)
    for pl in item_ph:
        df[pl] += 1
    has_ph = np.array([len(pl) > 0 for pl in item_ph])
    cells = {}
    for g in GRIDS:
        cx = np.minimum((X * g).astype(int), g - 1)
        cy = np.minimum((Y * g).astype(int), g - 1)
        out = []
        for key in sorted(set(zip(cx.tolist(), cy.tolist()))):
            members = np.where((cx == key[0]) & (cy == key[1]))[0]
            counted = [k for k in members if has_ph[k]]
            if len(counted) < CELL_MIN:
                continue
            yi = np.zeros(VN, np.int64)
            for k in counted:
                yi[item_ph[k]] += 1
            ts = distinct(yi, df, vkeys, CELL_CANDS)
            if not ts:
                continue
            mxy = [X[members].mean(), Y[members].mean()]
            out.append([key[0], key[1], int(len(members)), len(counted), round(float(mxy[0]), 4), round(float(mxy[1]), 4), ts])
        # which phrases a cell shows: every candidate passed the test; phrases of two or more words lead (a single
        # word says little on its own), then single words, each by z; a phrase that a neighbouring cell already
        # shows on one of its two lines is left out (unless nothing else passed). Cells are taken largest first, the order the page places them in.
        shown = {}
        for c_ in sorted(out, key=lambda c_: (-c_[2], c_[0], c_[1])):
            near = set()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    near |= shown.get((c_[0] + dx, c_[1] + dy), set()) if (dx or dy) else set()
            order = sorted(c_[6], key=lambda p: (not is_multi(vkeys[p[0]]), -p[2], p[0]))
            fresh = [p for p in order if p[0] not in near]
            c_[6] = (fresh or order)[:TERMS_PER_CELL]
            shown[(c_[0], c_[1])] = {p[0] for p in c_[6][:2]}
        cells[str(g)] = out

    # ---------------- terms: the map's words (atlas-v3, after State of Neuroscience's term map) ----------------
    # each phrase carried by TERM_MIN or more works goes where its works crowd: the peak of their density (a 64 x 64
    # grid, Gaussian sigma 1.2 cells), then the mean of its works within TERM_R of that peak, counted again there.
    # A phrase is kept when TERM_LOCAL or more of its works sit within TERM_R of that spot and its share of the works
    # there is TERM_LIFT or more times its share of the whole map (so "llm", everywhere, never becomes a place).
    # Size on the page = its works there. A phrase whose word stems are all in a stronger term within 2 x TERM_R is left out.
    from scipy.spatial import cKDTree
    widx = np.where(dots)[0]
    twin_k = {v: t for t, v in twins}
    wph = collections.defaultdict(list)
    for k in widx:
        s_ = set(item_ph[k].tolist())
        if k in twin_k:
            s_ |= set(item_ph[twin_k[k]].tolist())
        for t in s_:
            wph[t].append(k)
    tree = cKDTree(np.c_[X[widx], Y[widx]])
    NW = len(widx)
    terms_raw = []
    for t, ks in wph.items():
        if len(ks) < TERM_MIN:
            continue
        ks = np.array(ks)
        H_, _, _ = np.histogram2d(X[ks], Y[ks], bins=64, range=[[0, 1], [0, 1]])
        H_ = ndimage.gaussian_filter(H_, 1.2)
        pi, pj = np.unravel_index(np.argmax(H_), H_.shape)
        px, py = (pi + 0.5) / 64, (pj + 0.5) / 64
        d2 = (X[ks] - px) ** 2 + (Y[ks] - py) ** 2
        near = ks[d2 <= TERM_R ** 2]
        if len(near) < TERM_LOCAL:
            continue
        ax_, ay_ = float(X[near].mean()), float(Y[near].mean())
        d2 = (X[ks] - ax_) ** 2 + (Y[ks] - ay_) ** 2
        loc = int((d2 <= TERM_R ** 2).sum())
        allw = len(tree.query_ball_point([ax_, ay_], TERM_R))
        if loc < TERM_LOCAL or allw == 0:
            continue
        lift = (loc / allw) / (len(ks) / NW)
        if lift < TERM_LIFT:
            continue
        terms_raw.append((loc, lift, t, ax_, ay_, len(ks), allw))
    terms_raw.sort(key=lambda r: (-r[0], -r[1], r[2]))
    terms = []
    for loc, lift, t, ax_, ay_, nt, allw in terms_raw:
        st_ = stems(vkeys[t])
        if any(math.hypot(ax_ - q[1], ay_ - q[2]) < 2 * TERM_R and (st_ <= q[7] or q[7] <= st_) for q in terms):
            continue
        terms.append([t, round(ax_, 4), round(ay_, 4), loc, round(lift, 2), nt, allw, st_])
        if len(terms) >= TERM_MAX:
            break
    n0 = len(terms)
    # finer levels: for each phrase, every local peak of its works at radius R (greedy: the work with the most of the
    # phrase's works within R, their mean, counted again there; then the next one at least 2R away), kept when LOCAL or
    # more works sit there with the same lift rule. Then, biggest first, a place is left out when the same phrase already
    # sits within TERM_SAME (or 5R) or has TERM_PLACES places, or a phrase whose stems are all in (or contain all of) it sits within 2R.
    level_n = [n0]
    places = collections.Counter(q[0] for q in terms)
    for lv, (R, LOCAL, CAP) in enumerate(TERM_FINE, start=1):
        cand = []
        for t, ks in wph.items():
            if len(ks) < LOCAL:
                continue
            ks = np.array(ks)
            P = np.c_[X[ks], Y[ks]]
            pt = cKDTree(P)
            cnt = np.array([len(l) for l in pt.query_ball_point(P, R)])
            order = np.argsort(-cnt, kind="stable")
            taken = []
            for o in order:
                if cnt[o] < LOCAL:
                    break
                cx_, cy_ = P[o]
                if any((cx_ - a) ** 2 + (cy_ - b) ** 2 < (2 * R) ** 2 for a, b in taken):
                    continue
                near = pt.query_ball_point([cx_, cy_], R)
                ax_, ay_ = float(P[near, 0].mean()), float(P[near, 1].mean())
                loc = len(pt.query_ball_point([ax_, ay_], R))
                allw = len(tree.query_ball_point([ax_, ay_], R))
                taken.append((cx_, cy_))
                if loc < LOCAL or allw == 0:
                    continue
                lift = (loc / allw) / (len(ks) / NW)
                if lift < TERM_LIFT:
                    continue
                cand.append((loc, lift, t, ax_, ay_, len(ks), allw))
        cand.sort(key=lambda r: (-r[0], -r[1], r[2]))
        same_d = max(TERM_SAME, 5 * R)
        added, cell, gh, why = 0, same_d, collections.defaultdict(list), collections.Counter()
        for q in terms:
            gh[(int(q[1] // cell), int(q[2] // cell))].append(q)
        def near_q(x, y):
            i, j = int(x // cell), int(y // cell)
            for a in (i - 1, i, i + 1):
                for b in (j - 1, j, j + 1):
                    yield from gh.get((a, b), ())
        for loc, lift, t, ax_, ay_, nt, allw in cand:
            st_ = stems(vkeys[t])
            close = [(q, math.hypot(ax_ - q[1], ay_ - q[2])) for q in near_q(ax_, ay_)]
            if any(q[0] == t and d < same_d for q, d in close) or places[t] >= TERM_PLACES:
                why["same"] += 1
                continue
            if any(q[0] != t and d < 2 * R and (st_ <= q[7] or q[7] <= st_) for q, d in close):
                why["stems"] += 1
                continue
            q = [t, round(ax_, 4), round(ay_, 4), loc, round(lift, 2), nt, allw, st_, lv]
            terms.append(q)
            places[t] += 1
            gh[(int(q[1] // cell), int(q[2] // cell))].append(q)
            added += 1
            if added >= CAP:
                break
        level_n.append(added)
        print(f"terms, level {lv} (radius {R}): {added} of {len(cand)} passing places; left out: {dict(why)}")
    terms = [q[:7] + [q[8] if len(q) > 8 else 0] for q in terms]
    assert GENERIC or len(terms) >= 200, len(terms)
    print(f"terms: {n0} of {len(terms_raw)} passing at level 0" + (f" (works there {terms[n0 - 1][3]} to {terms[0][3]})" if n0 else "") + f"; {len(terms)} places in all")

    # ---------------- currents (code-built phrase communities) ----------------
    out_cur = []
    for cm in cur["communities"]:
        cid = int(cm["id"])
        mem = sorted(idx[i] for i in cm["ids"])
        assert len(mem) == cm["n_items"] > 0, cid
        core = [v_ix[p] for p in cm["core"]]
        lab = []
        used = set()
        for p in cm["core"]:  # top core phrases, by code; a phrase whose stems are already used is skipped
            s = stems(p)
            if s <= used:
                continue
            lab.append(disp.get(p, p)); used |= s
            if len(lab) == 3:
                break
        nm = cnames["currents"][str(cid)] if not CODE_NAMES else code_name(lab, cm["lens"])
        out_cur.append({"id": cid, "label": lab, "phrases": [v_ix[p] for p in cm["phrases"]], "core": core,
                        "stability": cm["stability"], "n": len(mem), "members": b64(np.array(mem, np.uint16)),
                        "name": nm["name"], "line": nm["line"]})
    assert len(out_cur) == len(cur["communities"]) and (GENERIC or out_cur)

    # ---------------- the opening cluster and the starting box ----------------
    def shares(key):
        b = [g[0] for g in GROUPS].index(key)
        cnt = np.zeros(K)
        for k in range(N):
            if cols["m"][k] >> b & 1:
                cnt[cols["c"][k]] += WT[k]
        return (cnt + 0.5) / (cnt.sum() + 0.5 * K)
    def side_shares(side):   # a generic area's side: its lenses
        own = {LENSES.index(l) for l in SIDES[side].get("lenses") or [] if l in LENSES}
        cnt = np.zeros(K)
        for k in range(N):
            if cols["l"][k] in own:
                cnt[cols["c"][k]] += WT[k]
        return (cnt + 0.5) / (cnt.sum() + 0.5 * K)
    if not GENERIC:
        ra, rb = shares("research"), shares("builders")
    elif len(SIDES) == 2:
        ra, rb = (side_shares(k) for k in SIDES)
    else:   # nothing to compare: no place leans
        ra = rb = np.full(K, 1 / K)
    lr = np.log2(ra / rb)
    even = [c for c in out_clusters if abs(lr[c["id"]]) < math.log2(EVEN_RATIO)]
    meet = max(even or out_clusters, key=lambda c: (c["n"], -c["id"]))
    a = meet["anchor"]
    box = [round(a[0] - BOX_HALF, 4), round(a[1] - BOX_HALF, 4), round(a[0] + BOX_HALF, 4), round(a[1] + BOX_HALF, 4)]
    xs4, ys4 = np.array(cols["x"]) / 1e4, np.array(cols["y"]) / 1e4
    inb = (xs4 >= box[0]) & (xs4 <= box[2]) & (ys4 >= box[1]) & (ys4 <= box[3])
    assert GENERIC or inb.sum() > 100, int(inb.sum())

    # ---------------- terrain: density contours of the works ----------------
    WX, WY = X[dots], Y[dots]
    H2t, _, _ = np.histogram2d(WX, WY, bins=TG, range=[[-PAD, 1 + PAD], [-PAD, 1 + PAD]])
    tot = ndimage.gaussian_filter(H2t, TSIGMA)
    # the page draws the contours itself from this grid (marching squares), so the jig can change the levels live;
    # levels are density quantiles 0.08 to 0.98 of the cells above 1% of the peak (render_v4.py), computed on the page
    tq = np.round(tot.T / tot.max() * 65535).astype("<u2")          # rows = y, columns = x
    terrain = {"n": TG, "pad": PAD, "sigma": TSIGMA, "levels": T_LEVELS, "index": T_INDEX, "grid": b64(tq)}
    assert tq.max() == 65535 and (GENERIC or (tq > 0).sum() > TG * TG // 10)

    # ---------------- the five reading marks, on this map's works ----------------
    Hm, xe, ye = np.histogram2d(WX, WY, bins=[60, 41])
    ci_, cj_ = np.unravel_index(np.argmax(Hm), Hm.shape)
    knot = ((xe[ci_] + xe[ci_ + 1]) / 2, (ye[cj_] + ye[cj_ + 1]) / 2)
    near_knot = [k for k in np.where(dots)[0] if abs(X[k] - knot[0]) < (xe[1] - xe[0]) and abs(Y[k] - knot[1]) < (ye[1] - ye[0])]
    knot_cl = collections.Counter(int(CI[k]) for k in near_knot).most_common(1)[0][0]
    cl40 = [c for c in clus if c["n"] >= (min(40, max(c_["n"] for c_ in clus)) if GENERIC else 40)]
    edge = max(cl40, key=lambda c: (c["x"] - WX.mean()) ** 2 + (c["y"] - WY.mean()) ** 2)
    best = None
    for i in range(3, 57):
        for j in range(3, 38):
            if Hm[i - 1:i + 2, j - 1:j + 2].sum() > 0:
                continue
            ring = Hm[i - 3:i + 4, j - 3:j + 4].sum()
            if best is None or ring > best[0]:
                best = (ring, i, j)
    if best is None and GENERIC:   # no empty patch on this map
        best = (0, 0, 0)
    _, gi_, gj_ = best
    # the bridge: works whose phrases (a paper's and its preprint's) carry the phrase; where they sit by region
    twin_of_k = {v: t for t, v in twins}
    bt = v_ix[BRIDGE] if not GENERIC else bridge_phrase(vkeys, item_ph, twins, dots, CI, region_of)
    team = [k for k in np.where(dots)[0] if bt in item_ph[k].tolist() or (k in twin_of_k and bt in item_ph[twin_of_k[k]].tolist())]
    team_reg = collections.Counter(region_of[int(CI[k])] for k in team).most_common()
    if GENERIC and not team:   # no phrase anywhere: the mark stands at the middle
        team = [int(k) for k in np.where(dots)[0]]
    marks = {
        "middle": [round(float(WX.mean()), 4), round(float(WY.mean()), 4)],
        "knot": [round(float(knot[0]), 4), round(float(knot[1]), 4)], "knot_cluster": knot_cl, "knot_n": len(near_knot),
        "edge": [round(float(edge["x"]), 4), round(float(edge["y"]), 4)], "edge_cluster": edge["id"],
        "bridge": [round(float(X[team].mean()), 4), round(float(Y[team].mean()), 4)], "bridge_phrase": bt, "bridge_n": len(team),
        "bridge_regions": [[int(r_), int(n_)] for r_, n_ in team_reg[:3]],
        "gap": [round(float((xe[gi_] + xe[gi_ + 1]) / 2), 4), round(float((ye[gj_] + ye[gj_ + 1]) / 2), 4)], "gap_ring": int(best[0]),
        "bins": [60, 41],
    }
    print("reading marks:", json.dumps({k: v for k, v in marks.items()}))

    works = int(dots.sum())
    inside_total = int(sum(c["inside"] for c in out_clusters))
    owner_bytes = bytes(int(v) + 1 for v in owner.T.ravel())
    data = {
        "meta": {
            "made": "atlas-v3/build.py from corpus/map.json, items.jsonl, phrases.json, item_phrases.json, currents.json, counts.json, work/names-map.json, work/names-currents.json",
            "space": m["meta"]["space"], "model": m["meta"].get("model", ""), "transform": m["meta"].get("transform", ""),
            "layout": m["meta"]["layout"], "clusters": m["meta"]["clusters"], "stranded": m["meta"].get("stranded"),
            "names_by": names.get("made_by", ""), "cnames_by": cnames.get("made_by", ""), "phrases_by": ph.get("made_by", ""), "currents_by": cur.get("made_by", ""),
            "grid": {"pad": PAD, "n": G, "sigma": SIGMA, "floor": FLOOR, "smooth": SMOOTH_MASK},
            "in_sea": in_sea, "inside_total": inside_total, "works": works, "total": TOTAL, "fit_n": fit_n,
            "cap": ARXIV_SRC["cap"] if ARXIV_SRC else 0, "weights": [wvals[0], wvals[1], wvals[2], wvals[3]],
            "stream_n": [stream_tot[s_] for s_ in STREAMS], "twins_n": len(twins),
            "months": MONTHS, "quarters": QUARTERS,
            "cells": {"grids": GRIDS, "min": CELL_MIN, "min_in": TERM_MIN_IN, "z": Z_MIN, "per_cell": TERMS_PER_CELL, "prior": PRIOR_SCALE},
            "hex": {"w": HEX_W, "s": HEX_W / math.sqrt(3), "steps": [0.005, 0.01, 0.02]},
            "lift_min": 10, "lift_floor": 1.5, "hollow": 20, "few": FEW_DISH,
            "meet": meet["id"], "even_n": len(even), "far_n": int((np.abs(lr) >= math.log2(FAR_RATIO)).sum()),
            "even_ratio": EVEN_RATIO, "far_ratio": FAR_RATIO, "cur_runs": cur["consensus"]["runs"],
            "box": box, "box_half": BOX_HALF, "stream_month": stream_month,
            "ph_items": int(has_ph.sum()), "ph_links": int(ph_off[-1]),
            "term_min": TERM_MIN, "term_local": TERM_LOCAL, "term_lift": TERM_LIFT, "term_max": TERM_MAX,
            "hn_recall": None if GENERIC else json.load(open(LAB / "ai-audit-history.json"))["hn"]["recall"],
        },
        "lenses": LENSES,
        "lens_n": [lens_n[l] for l in LENSES],
        "streams": STREAMS,
        "groups": [{"key": k, "label": lab, "og": og, "n": gcount[k], "pool": pool, "wn": round(gweight[k], 1), **({"match": g["match"]} if GENERIC else {})}
                   for (k, lab, og, _, pool), g in zip(GROUPS, SPECS)],
        "dishes": DISHES,
        "sources": src_labels,
        "url_prefixes": URL_PREFIXES,
        "series": series,
        "items": cols,
        "ph": {"off": b64(ph_off), "flat": b64(ph_flat)},
        "vocab": [[p["key"], p["display"] if p["display"] != p["key"] else "", TYPES.index(p["type"])] for p in kept],
        "twins": twins,
        "clusters": out_clusters,
        "regions": out_regions,
        "currents": out_cur,
        "cells": cells,
        "owner": base64.b64encode(owner_bytes).decode(),
        "terrain": terrain,
        "marks": marks,
        "terms": terms,
        "term_r": TERM_R,
        "term_levels": [[TERM_R, TERM_LOCAL, n0]] + [[R, L, n] for (R, L, _), n in zip(TERM_FINE, level_n[1:])],
    }
    if GENERIC:   # the v4 page's contract (atlas-v4/build.py --data writes the same wrapper for this area)
        data["meta"]["made"] = f"atlas-v3/build.py from {paths.rel(C)}/ (area {paths.NAME}, area.yaml page section)"
        data["meta"]["area"] = {"name": paths.NAME, "title": paths.config().get("title", paths.NAME),
                                "names_by": "code: each place by its top phrases" if CODE_NAMES else "labels/"}
        # only the quarters the window touches, so quarter 0 holds the first month
        data["meta"]["quarters"] = list(dict.fromkeys(f"{mo[:4]}-Q{(int(mo[5:]) - 1) // 3 + 1}" for mo in MONTHS))
        sys.path.insert(0, str(ROOT / "atlas-v4"))
        from area_words import page_area   # the page's words and shape (docs/AREAS-PAGE.md)
        data["meta"]["page"] = page_area(paths.config(), data)
        data = {"version": "atlas.v1", "made": "atlas-v3/build.py (generic area)", **data}
    s = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    assert len(s.encode()) < DATA_MAX, len(s.encode())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(s)
    print(f"data.json {len(s.encode()) / 1e6:.2f} MB; {N} items, {works} dots ({len(twins)} preprints on their venue paper); "
          f"{len(series)} series; {len(vkeys)} phrases, {int(ph_off[-1])} item-phrase links; "
          f"cells {[len(cells[str(g)]) for g in GRIDS]}; {in_sea} dots in open sea; {inside_total} of {works} inside their own outline")
    print(f"opening cluster {meet['code']} ({meet['n']} items); {len(even)} of {K} within 1.3 times; starting box {box} holds {int(inb.sum())} items")

    if GENERIC:   # the page is the v4 reader (atlas-v4 on its branch); no v3 page or compass for a generic area
        if PAGE.get("private"):   # a page for one reader on his own machines: its refs may name local files
            print("page.private: the private-string guard is off, so this data must not be published")
        else:
            import leak_guard
            leak_guard.check([str(OUT)], release=os.environ.get("RELEASE") == "1")
        print(f"{paths.rel(OUT)} written (atlas.v1); every guard passed")
        return
    # ---------------- assemble the page and check its size ----------------
    assemble()
    copy_compass()
    size = (HERE / "index.html").stat().st_size
    assert size < PAGE_MAX, size
    leak_check()
    print(f"index.html {size / 1e6:.2f} MB (limit {PAGE_MAX / 1e6:.0f} MB); every guard passed")


FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:ital,wght@0,400..900;1,400..900'
         '&family=Spline+Sans+Mono:wght@400;500;600&display=swap">')


def assemble():
    """scripts/assemble.py's job for this page, with the converged type: the shared system's CSS and JS, the data, and
    Schibsted Grotesk with Spline Sans Mono (the shared CSS's display fallback list loses its Inter Tight)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import assemble as A
    src = (HERE / "src" / "page.html").read_text()
    css = (ROOT / "atlas-v3/system/atlas.css").read_text().replace('"Inter Tight", ', "")
    js = (ROOT / "atlas-v3/system/atlas.js").read_text()
    data = json.loads(OUT.read_text())
    page = (src.replace("/*{{ATLAS_CSS}}*/", css).replace("/*{{ATLAS_JS}}*/", js)
               .replace("/*{{DATA}}*/", "window.DATA = " + A.safe_json(data) + ";").replace("{{FONTS}}", FONTS))
    left = re.findall(r"\{\{[A-Z_]+\}\}", page)
    assert not left, left
    assert re.search(r"<title>[^<]{3,}</title>", page[:8192])
    assert not re.search(r"['\"]Inter( Tight)?['\"]", page.split("window.DATA")[0]), "Inter named in the page's code"
    head_bits = re.findall(r"<title>.*?</title>|<meta [^>]*>|<link [^>]*>", page[:8192], re.S)
    body = page
    for b in head_bits:
        body = body.replace(b, "", 1)
    full = A.SKELETON_HEAD + "\n".join(head_bits) + "\n</head>\n<body>\n" + body.strip() + "\n</body>\n</html>\n"
    (HERE / "index.html").write_text(full)
    print(f"atlas-v3: index.html written")

def leak_check():
    """No private host or home folder in what the page ships (scripts/corpus/leak_guard.py); unfinished text (the
    placeholder marker) is a warning here and fails with RELEASE=1 and in the export."""
    import leak_guard
    leak_guard.check([str(HERE / f) for f in ("index.html", "data.json", "compass.js", "compass.json")],
                     release=os.environ.get("RELEASE") == "1")


def copy_compass():
    """The Jev compass (jev-compass/, 4 Dec 2026): compass.js and its precompute, compass.json, sit next to
    index.html, so the page works from the shelf. The page loads them only when the find field is first used.
    A compass made for another corpus (a phrase the page no longer has, a work no longer on the map, or a work now in
    another region or cluster) is left out of the build, with a note: its rings come from paid Jev answers about the
    phrase list of its day, so it cannot be remade for free (jev-compass/precompute.py run). Without the files the page
    says "The compass could not load" in its Compass tab and the find field keeps the atlas's own rows (5 Dec 2026,
    when the podcasts added on the data/podcasts branch changed the phrase list)."""
    src = ROOT / "jev-compass"
    C = json.loads((src / "compass.json").read_text())
    data = json.loads(OUT.read_text())
    vkeys = {v[0] for v in data["vocab"]}
    ids = set(data["items"]["id"])
    M = {m["id"]: (m["region"], m["cluster"]) for m in json.loads((ROOT / "corpus" / "map.json").read_text())["items"]}
    gone_p = [p[0] for p in C["phrases"] if p[0] not in vkeys]
    gone_w = [w[0] for w in C["works"] if w[0] not in ids]
    # each work's region and cluster must be today's map (compass.json is assembled separately and can go stale when
    # the map changes, as after fix_stranded.py): rerun `jev-compass/precompute.py local` and `assemble` (no Jev calls)
    stale = [w[0] for w in C["works"] if w[0] in ids and M.get(w[0]) != (w[5], w[6])]
    if gone_p or gone_w or stale:
        for name in ("compass.js", "compass.json"):
            (HERE / name).unlink(missing_ok=True)
        print("!" * 100 + f"\nNOTE: the compass is left out of this build: it was made for another corpus ({len(gone_p)} of its "
              f"phrases are not on the page, e.g. {gone_p[:3]}; {len(gone_w)} of its works are not on the map; {len(stale)} sit "
              "in another region or cluster). Remaking it calls Jev (jev-compass/precompute.py run, paid).\n" + "!" * 100)
        return False
    for name in ("compass.js", "compass.json"):
        b = (src / name).read_bytes()
        assert b, name
        (HERE / name).write_bytes(b)
    print(f"compass.js and compass.json copied ({len(C['phrases'])} phrases, {len(C['works'])} works, all on the map)")
    return True

if __name__ == "__main__":
    if "--page" in sys.argv:   # assemble the page from src/page.html and the data.json already built (no data rebuild)
        assemble()
        copy_compass()
        size = (HERE / "index.html").stat().st_size
        assert size < PAGE_MAX, size
        leak_check()
        print(f"index.html {size / 1e6:.2f} MB (page only)")
    else:
        main()
