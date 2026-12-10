#!/usr/bin/env python3
"""Atlas v4: bundle the map page from src/ into one HTML file. No npm, no bundler.

  python3 atlas-v4/build.py              write index.html (the page), index.test.html (the page plus the self test) and
                                         _headers (CSP and security headers for a static host). The Jev compass is off:
                                         no Compass tab, no compass files, no Worker; find matches places, phrases and
                                         works on the page
  python3 atlas-v4/build.py --compass    the compass on: its rings from the precompute (compass.js, compass.json, copied
                                         from jev-compass/), loaded the first time the find field is used
  python3 atlas-v4/build.py --compass --live   also live readings of whole sentences by the Jev Worker (its daily cap
                                         and its allowed origin are set on the Worker)
  python3 atlas-v4/build.py --no-graph   without what goes with what (graph.v1.json), also where its file is there
  python3 atlas-v4/build.py --public     accepted for older callers: the default build sends nothing anywhere already
  python3 atlas-v4/build.py --data       first make atlas.v1.json from corpus/, then bundle
  python3 atlas-v4/build.py --data-only  only make atlas.v1.json

How the bundle works: src/page.html holds the markup and CSS. The modules in src/ (MODULES, in this order) are joined
into one script inside one async closure, so each module sees every top-level name the modules before it declare.
There are no imports between modules; the README lists which module declares what. A BUILD constant comes first:
{worker, test, data, compass, poster, area} (the Jev Worker URL or '', whether this is the test page, a hash of
atlas.v1.json, the compass's two files or null when it is off, where the poster sits, the area's words from area.json).

Another area: build_area.py makes its page with the functions here.

The data is a separate file, atlas.v1.json ({"version": "atlas.v1", ...}), fetched by the page.

--data couples this folder to atlas-v3: it imports atlas-v3/build.py (never edits it), points its output at a scratch
file and switches its page steps off, so the data code lives in one place until the new pipeline writes atlas.v1.json.
The compass files are copied from jev-compass/ (compass.js, compass.json), which owns them.
"""
import math
from html import escape
import base64, gzip, hashlib, importlib.util, json, pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "atlas.v1.json"
GRAPH = HERE / "graph.v1.json"                              # the page's copy of the graph (graph_file.py); without it the page has no graph
GRAPH_FROM = ROOT / "runs" / "ai-discourse-graph" / "graph.json"   # what it is made from (docs/GRAPH.md)
PICKS = HERE / "picks.v1.json"   # scripts/launch/build_picks.mjs writes it for this atlas.v1.json
AREA = json.loads((HERE / "area.json").read_text())   # the AI discourse area's words and shape; another area's come from its area.yaml (area_words.py, build_area.py)
MODULES = ["model", "picks", "slug", "ui", "poster", "data", "state", "view", "geom", "sprites", "regstyle", "labels", "render", "focus", "scene", "cards", "panel",
           "entry", "graph", "share", "jev", "sources", "find", "time", "jig", "lens", "ring", "input", "debug", "address", "main"]
TEST_MODULES = ["selftest"]          # only in index.test.html, just before main.js
JEV_WORKER = "https://canon-jev.example.workers.dev"
FIXTURE = HERE / "checks" / "story.fixture.json"
VISITOR_BANNED = ("Atlas v4", "NOTHING CHOSEN", "WEIGHTED")   # internal words the visitor-mode sweep took out
PRIVATE = re.compile(r"\.ts\.net\b|\btail[0-9a-f]{6}\b|optiplex|googleapis|gstatic")   # private hosts, third-party fonts

# the two families, self-hosted (fonts/, OFL 1.1, from fontsource 5.2.8): latin first, latin-ext on demand.
# FONTS is the block that goes in <head>; scripts/launch/build_site.py finds it by this name.
_RANGES = {
    "latin": "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,"
             "U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD",
    "latin-ext": "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,"
                 "U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF",
}
_FACES = [  # family, style, weights, file stem, range
    ("Schibsted Grotesk", "normal", "400 900", "schibsted-grotesk-latin-wght-normal", "latin"),
    ("Schibsted Grotesk", "normal", "400 900", "schibsted-grotesk-latin-ext-wght-normal", "latin-ext"),
    ("Schibsted Grotesk", "italic", "400 900", "schibsted-grotesk-latin-wght-italic", "latin"),
    ("Schibsted Grotesk", "italic", "400 900", "schibsted-grotesk-latin-ext-wght-italic", "latin-ext"),
    ("Spline Sans Mono", "normal", "300 700", "spline-sans-mono-latin-wght-normal", "latin"),
    ("Spline Sans Mono", "normal", "300 700", "spline-sans-mono-latin-ext-wght-normal", "latin-ext"),
    ("Source Serif 4", "italic", "200 900", "source-serif-4-latin-opsz-italic", "latin"),   # the region names, on the canvas only
]
FONTS = ("".join(f'<link rel="preload" href="fonts/{stem}.woff2" as="font" type="font/woff2" crossorigin>'
                 for fam, sty, w, stem, rng in _FACES if (sty == "normal" or fam == "Source Serif 4") and rng == "latin")
         + "<style>" + "".join(f'@font-face{{font-family:"{fam}";font-style:{sty};font-weight:{w};font-display:swap;'
                               f'src:url(fonts/{stem}.woff2) format("woff2");unicode-range:{_RANGES[rng]}}}'
                               for fam, sty, w, stem, rng in _FACES) + "</style>")


def make_data():
    """atlas-v3/build.py's main() makes the data from corpus/ (incl. the 388 stranded works fix_stranded.py moved). It is
    imported, never edited: its output path is pointed at a scratch file here and its page steps are switched off."""
    spec = importlib.util.spec_from_file_location("v3build", ROOT / "atlas-v3" / "build.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    tmp = HERE / "checks" / "_v3data.json"
    m.OUT = tmp
    m.assemble = lambda: None
    m.copy_compass = lambda: None
    m.HERE = HERE / "checks"            # the page-size guard reads HERE/index.html: give it ours (or skip)
    (HERE / "checks" / "index.html").write_text("x")
    try:
        m.main()
    finally:
        (HERE / "checks" / "index.html").unlink(missing_ok=True)
    d = json.loads(tmp.read_text())
    tmp.unlink()
    out = {"version": "atlas.v1", "made": "atlas-v4/build.py --data (atlas-v3/build.py's data code on corpus/)", **d}
    s = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    DATA.write_text(s)
    print(f"atlas.v1.json {len(s.encode()) / 1e6:.2f} MB")


def data_hash(b):
    return hashlib.sha256(b).hexdigest()[:12]


def script(modules, build):
    parts = []
    for name in modules:
        src = (HERE / "src" / (name + ".js")).read_text()
        parts.append(f"/* ======== src/{name}.js ======== */\n" + src.rstrip() + "\n")
    head = "const BUILD = " + json.dumps(build, separators=(",", ":")) + ";\n"
    js = "(async function () {\n'use strict';\n" + head + "\n".join(parts) + "})();\n"
    # no top-level name declared twice across modules
    decl = re.findall(r"^(?:const|let|function|class) ([A-Za-z_$][\w$]*)", js, re.M)
    dup = sorted({n for n in decl if decl.count(n) > 1})
    assert not dup, f"declared in two modules: {dup}"
    tmp = HERE / "checks" / "_bundle.js"
    tmp.write_text(js)
    r = subprocess.run(["node", "--check", str(tmp)], capture_output=True, text=True)
    tmp.unlink()
    assert r.returncode == 0, r.stderr[:3000]
    return js


def month_name(s):
    return ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][int(s[5:]) - 1] + " " + s[:4]


def clip(t, n):
    """model.js's CA.clip."""
    if len(t) <= n:
        return t
    cut = t[:n]
    sp = cut.rfind(" ")
    return re.sub(r"[\s,.:;!?-]+$", "", cut[:sp] if sp > n * 0.6 else cut) + "\u2026"


def kfmt(n):
    """ui.js's fmt.k."""
    if n >= 1e6:
        s = f"{n / 1e6:.{0 if n >= 1e7 else 1}f}"
        return s.removesuffix(".0") + "M"
    if n >= 1e3:
        s = f"{n / 1e3:.{0 if n >= 1e4 else 1}f}"
        return s.removesuffix(".0") + "k"
    return str(int(n))


def spark(rise, recent, mx):
    """entry.js's sparkSvg: the month line of a rising place (its rise 3 months at a time; the hairline is the year
    before), the same markup"""
    W, Hh, n = 56, 16, len(rise)
    f = lambda x: js_fixed1(x)
    y = lambda v: f(Hh - 1.5 - (Hh - 4) * v / mx)
    pt = lambda k: f(1 + k * (W - 2) / (n - 1)) + " " + y(rise[k])
    path = lambda a, b: "".join(("M" if k == a else " L") + pt(k) for k in range(a, b + 1))
    lx, ly = pt(n - 1).split(" ")
    return (f'<svg viewBox="0 0 {W} {Hh}" width="{W}" height="{Hh}" aria-hidden="true">'
            f'<path class="sp-base" d="M1 {y(1)} L{W - 1} {y(1)}"/>'
            f'<path class="sp-was" d="{path(0, n - recent)}"/><path class="sp-now" d="{path(n - recent - 1, n - 1)}"/>'
            f'<circle class="sp-end" cx="{lx}" cy="{ly}" r="1.6"/></svg>')


def js_fixed1(x):
    """Number.prototype.toFixed(1): the nearest tenth to the exact value, a tie to the larger (Python rounds a tie to even)"""
    from decimal import Decimal, ROUND_HALF_UP
    d = Decimal(x).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return f"{d:.1f}"


START_CLIP = 64


def fill(t, **v):
    """picks.js's fill: {name} in an area's words."""
    return re.sub(r"\{(\w+)\}", lambda m: str(v.get(m.group(1), m.group(0))), t)


def span_words(d, area):
    """What an area's title, opening line and description can name."""
    m = d["meta"]
    return {"works": f"{m['works']:,}", "from": month_name(m["months"][0]), "to": month_name(m["months"][-1]), "title": area["title"]}


def static_entry(d, pk, start=True, area=AREA):
    """The start as plain HTML, so the first paint has its links before the script and the data. The self test checks
    that the script renders the same words over it. The start is the first part of the About tab (entry.js's
    startParts): what this is, how to use it, and the places rising in the last months, each with its strongest new
    work (picks.v1.json rising). With start=False it is one of the
    older starts, kept to compare (entry.js's entryParts: the echoes, entry e, else the findings, entry a)."""
    if not pk:
        if not (start and d["meta"].get("area")):   # an area with no picks still says what it is
            return ""
        pk = {}
    it, ser, groups = d["items"], d["series"], [g["key"] for g in d["groups"]]
    idx = {i: k for k, i in enumerate(it["id"])}
    ev = area.get("group_prefix") or []
    shows = [k for k in groups if k.startswith(area["count_groups"])] if area.get("count_groups") else []   # every show area.yaml lists
    show_name = {g["key"]: g.get("label", g["key"]) for g in d["groups"]}
    def why(i):
        se = ser[it["se"][i]]
        s, x, m = se["stream"], it["sg"][i], it["m"][i]
        kind = area["streams"][s]
        c = kind.get("count")
        if not c or x is None or not x > 0:
            # as entry.js's shortWhy: a work with no count is named by its kind, no more
            return kind["a"] + " " + kind["one"]
        count = (kfmt(x) if c.get("round") else f"{int(x):,}") + " " + (c["one"] if x == 1 and c.get("one") else c["many"])
        g = se["name"]
        if c["rank"] == "group":
            g = next((show_name[k] for k in shows if m & (1 << groups.index(k))), g)
        else:
            g = next((pre for k, pre in ev if k in groups and m & (1 << groups.index(k))), "") + g
        return fill(c["why"], count=count, group=g)
    esc = lambda t: (str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))
    url = lambda i: d["url_prefixes"][it["p"][i]] + it["u"][i]
    line = esc(fill(area["opening"], **span_words(d, area)))
    if start:
        out = [f'<section class="sec start" id="entry" data-entry="start"><p class="entry-line">{line}</p>',
               f'<p class="small start-how">{esc(area["how"])}</p>']
        if area["about"].get("text"):
            out.append(f'<p class="small" id="start-about">{esc(area["about"]["text"])}</p>')
        R = pk.get("rising") or {}
        rows = []
        # as entry.js's RISING: a place with a work in the data, never a grab-bag place; one scale for their month lines
        shown = [p for p in R.get("places", []) if p.get("top") and p["top"]["id"] in idx and not re.match(r"Mixed\b", p["name"], re.I)]
        mx = max([1] + [x for p in shown for x in p["months"]["rise"]])
        for p in shown:
            i, g = idx[p["top"]["id"]], d["clusters"][int(p["place"][2:])]
            when = f'{month_name(p["months"]["from"])} to {month_name(p["months"]["to"])}'
            rows.append(f'<li class="door rise" data-place="{p["place"]}">'
                        f'<a class="placelink" href="#pl=c{esc(g["code"])}" data-place="{p["place"]}">{esc(p["name"])}</a>'
                        f'<div class="rise-body"><p class="rise-line"><span class="spark" role="img" aria-label="Its rise, {R["rule"]["RECENT"]} months at a time, {when}. The line across is the year before.">'
                        f'{spark(p["months"]["rise"], R["rule"]["RECENT"], mx)}</span><span>{esc(p["line"])}</span></p>'
                        + (f'<a class="item-title" href="{esc(url(i))}" target="_blank" rel="noopener">{esc(clip(it["t"][i], START_CLIP))}</a>' if url(i) else
                           f'<span class="item-title">{esc(clip(it["t"][i], START_CLIP))}</span>') +
                        f'<p class="door-why">{esc(why(i))}</p></div></li>')
        if rows:
            out.append(f'<h3 class="rise-head">Rising in the last {R["rule"]["RECENT"]} months, against the {"year" if R["rule"]["BEFORE"] == 12 else str(R["rule"]["BEFORE"]) + " months"} before</h3><ul class="start-doors">' + "".join(rows) + '</ul>')
        out.append('</section>')
        return "".join(out)
    fresh = pk.get("fresh") or {}
    pairs = [q for q in fresh.get("pairs", []) if q["now"]["id"] in idx and q["then"]["id"] in idx]
    if pairs:   # the echoes (entry.js's echoParts, entry e, the default); the first SHOW on screen, the rest hidden
        show = fresh["rule"]["SHOW"]
        xs, ys = it["x"], it["y"]
        r4 = lambda v: math.floor(min(1, max(0, v)) * 1e4 + 0.5) / 1e4   # Math.round, not round-half-even
        def box(q):
            i, j = idx[q["now"]["id"]], idx[q["then"]["id"]]
            x0, x1 = min(xs[i], xs[j]) / 1e4, max(xs[i], xs[j]) / 1e4
            y0, y1 = min(ys[i], ys[j]) / 1e4, max(ys[i], ys[j]) / 1e4
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            hw, hh = max(0.02, (x1 - x0) / 2 + 0.01), max(0.02, (y1 - y0) / 2 + 0.01)
            return ",".join(str(math.floor(v * 1e4 + 0.5)) for v in (r4(cx - hw), r4(cy - hh), r4(cx + hw), r4(cy + hh)))
        pin = ('<svg viewBox="0 0 12 12" width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="3.2" fill="none" stroke="currentColor" stroke-width="1.4"/>'
               '<path d="M6 0v2.4M6 9.6V12M0 6h2.4M9.6 6H12" stroke="currentColor" stroke-width="1.4"/></svg>')
        kick = "ECHOES, " + month_name(fresh["from"])[:3].upper() + " TO " + month_name(fresh["to"]).upper()
        # a phone's first line (hidden on a laptop): the count is the data's, as entry.js writes it
        out = [f'<section class="sec entry" id="entry" data-entry="e"><p class="entry-line">{line}</p><p class="eyebrow">{kick}</p>',
               f'<p class="small entry-lede">An echo pairs a recent work with the older work nearest to it in text from the other group, {" or ".join(s["words"] for s in area["sides"])}. Near in text does not mean one led to the other.</p><ol class="entry-echoes">']
        for k, q in enumerate(pairs):
            n, t = q["now"], q["then"]
            out.append(f'<li class="echo"{" hidden" if k >= show else ""} data-dir="{q["dir"]}" data-now="{esc(n["id"])}" data-then="{esc(t["id"])}" title="How near the two are in text (cosine similarity, 1 is the same text): {q["cos"]:.3f} by text, {q["tcos"]:.3f} by title">'
                       f'<span class="echo-now"><a class="item-title" href="{esc(n["url"])}" target="_blank" rel="noopener" title="{esc(n["title"])}">{esc(clip(n["title"], 120))}</a>'
                       f'<span class="entry-why"> {esc(n["what"])}, {esc(n["month"])}</span></span>'
                       f'<span class="echo-then"><span class="echo-lead">{esc(t["lead"])} </span><a class="item-title" href="{esc(t["url"])}" target="_blank" rel="noopener" title="{esc(t["title"])}">{esc(clip(t["title"], 120))}</a>'
                       f'<span class="entry-why"> {esc(t["what"])} </span><a class="echo-map" href="#pl=b{box(q)}" title="Show the two on the map" aria-label="Show the two on the map">{pin}</a></span></li>')
        more = len(pairs) - show
        out.append('</ol><p class="sub entry-foot">' + (f'<button class="echo-more" type="button">Show {more} more</button>' if more > 0 else '')
                   + f'Pairs are found by code, not picked by hand. The data starts in {month_name(fresh["start"])}.</p></section>')
        return "".join(out)
    out = ['<section class="sec entry" id="entry" data-entry="a">']
    for F in pk["findings"]:
        places = [p for p in F["places"] if not re.match(r"Mixed\b", pk["places"][p["place"]]["name"], re.I)]
        if not places:
            continue
        sh = [round(100 * p["share"]) for p in places]
        rng = (str(min(sh)) if min(sh) == max(sh) else f"{min(sh)}\u2013{max(sh)}") + f"% {area['by']} {area['sides'][0]['words']}"
        links = []
        for k, p in enumerate(places):
            g = (d["clusters"] if p["place"][0] == "c" else d["regions"])[int(p["place"][2:])]
            if k:
                links.append('<span class="sep" aria-hidden="true"> · </span>')
            links.append(f'<a class="placelink" href="#pl={p["place"][0]}{esc(g["code"])}" data-place="{p["place"]}">{esc(p["name"])}</a>')
        top = next((pk["places"][p["place"]]["picks"][0] for p in places if pk["places"][p["place"]]["picks"]), None)
        tl = ""
        if top:
            i = idx[top["id"]]
            tl = (f'<span class="entry-top"><a class="item-title" href="{esc(url(i))}" target="_blank" rel="noopener">{esc(clip(it["t"][i], 46))}</a>'
                  f'<span class="entry-why"> {esc(why(i))}</span></span>')
        out.append(f'<div class="finding" data-finding="{F["key"]}"><h3>{esc(F["title"])}<span class="mono sub">{rng}</span></h3>'
                   f'<p class="entry-places">{"".join(links)}</p>{tl}</div>')
    out.append('<p class="sub">Shares and picks by code.</p></section>')
    return "".join(out)


def poster_css():
    """where poster.webp sits, in units of the map's square (scripts/launch/poster.mjs wrote poster.json)"""
    f = HERE / "poster.json"
    if not f.exists():
        return ".poster { display: none; }"
    a = json.loads(f.read_text())["at"]
    return f".poster {{ --px: {a['x']}; --py: {a['y']}; --pw: {a['w']}; --ph: {a['h']}; }}"


def part(p, name, on):
    """The markup or CSS between {name and name} marks: kept (without the marks) or left out."""
    p, n = re.subn(r"[ \t]*(?:/\*\{%s\*/|<!--\{%s-->)\n?(.*?)(?:/\*%s\}\*/|<!--%s\}-->)\n?" % ((name,) * 4), (lambda m: m.group(1)) if on else "", p, flags=re.S)
    assert n, f"page.html has no part named {name}"
    return p


def page(js, d, raw, compass=False, pk=None, area=AREA, poster=True, shell=lambda p: p, graph=False):
    """The page: src/page.html with its blanks filled. build_area.py passes another area's words, no poster, and a
    `shell` that rewrites the markup before the fills."""
    meta = d["meta"]
    p = shell((HERE / "src" / "page.html").read_text())
    p = part(p, "graph", graph or bool(area.get("preview")))   # the CSS of the connections (the Preview tab has its lists too)
    p = part(p, "preview", bool(area.get("preview")))  # the Preview tab, only on an area that asks for it
    esc = lambda t: escape(str(t), quote=True).replace("\u2011", "&#8209;").replace("&#x27;", "'")
    words, sides = span_words(d, area), area["sides"]
    maker = ('<span class="at-pre">Made by </span><a href="https://peterkun.com" target="_blank" rel="noopener author">Peter Kun</a>'
             '<span class="at-more" id="attrib-more" hidden> · <a id="attrib-lic">Licences</a></span>')
    fills = {
        "{{TITLE}}": esc(area["title"]),
        "{{HEADING}}": ' <span class="x">&times;</span> '.join(esc(fill(x, **words)) for x in area["heading"]),
        "{{MAKER}}": maker if area.get("maker") else esc("Made by " + area["made_by"]) if area.get("made_by") else "",
        "{{MONTHS_LABEL}}": esc("Works per month" + ("".join((", " if k == 0 else " and ") + area["by"] + " " + s["words"] for k, s in enumerate(sides)) if len(sides) == 2 else "")),
        "{{POSTER_PRELOAD}}": '<link rel="preload" href="poster.webp" as="image" fetchpriority="high">\n' if poster else "",
        "{{POSTER}}": '  <img class="poster" id="poster" src="poster.webp" alt="" aria-hidden="true" fetchpriority="high" decoding="async">\n' if poster else "",
        "{{FONTS}}": FONTS,
        "{{WORKS}}": f"{meta['works']:,}",
        "{{ENTRY}}": static_entry(d, pk, area=area),
        "{{POSTER_CSS}}": poster_css() if poster else ".poster { display: none; }",
        "{{MB}}": f"{len(gzip.compress(raw, 6)) / 1e6:.1f}",
        "{{DESC}}": esc(fill(area["description"], **words)),
        "{{SPAN}}": f"{month_name(meta['months'][0])} to {month_name(meta['months'][-1])}",
    }
    for k, v in fills.items():
        p = p.replace(k, v)
    if not compass:   # no Compass tab in the markup
        p = re.sub(r'\s*<button class="tab"[^>]*data-tab="compass"[^>]*>Compass</button>', "", p)
        p = p.replace('aria-label="The focus, the compass and about the map"', 'aria-label="The focus and about the map"')
    assert "{{" not in p.replace("/*{{JS}}*/", ""), "a placeholder is left"
    p = p.replace("/*{{JS}}*/", js.replace("</script", "<\\/script"))
    assert not re.search(r"['\"]Inter( Tight)?['\"]|family=Inter", p), "Inter named in the page"
    m = PRIVATE.search(p)
    assert not m, f"the page names {m.group(0)!r}: private hosts and third-party fonts stay out"
    return p


def csp(html, worker):
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    assert len(scripts) == 1, "one inline script expected"
    h = "'sha256-" + base64.b64encode(hashlib.sha256(scripts[0].encode()).digest()).decode() + "'"
    connect = "'self'" + (" " + re.match(r"https://[^/]+", worker).group(0) if worker else "")
    return ("default-src 'self'; script-src 'self' " + h + "; style-src 'self' 'unsafe-inline'; font-src 'self'; "
            "img-src 'self' data:; connect-src " + connect + "; object-src 'none'; base-uri 'none'; form-action 'none'; "
            "frame-ancestors 'none'")


COMPASS_FILES = {"js": "compass.js", "json": "compass.json"}
COMPASS_OFF = ("compass.js", "compass.json", "workers.dev", "data-tab=\"compass\"")   # none of them in an off build


def graph_of(d, dh):
    """Whether the page has a graph: graph.v1.json, made again when the graph it comes from is there."""
    if GRAPH_FROM.exists():
        spec = importlib.util.spec_from_file_location("graph_file", HERE / "graph_file.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        G = m.compact(json.loads(GRAPH_FROM.read_text()), d, dh)
        GRAPH.write_text(json.dumps(G, ensure_ascii=False, separators=(",", ":")))
    if not GRAPH.exists():
        return {}
    has = json.loads(GRAPH.read_text()).get("data")
    assert has == dh, f"graph.v1.json was made for data {has}, this is {dh}: make the graph again (docs/GRAPH.md), or remove the file"
    return {"graph": True}


def bundle(compass, live, with_graph=True):
    raw = DATA.read_bytes()
    d = json.loads(raw)
    assert d.get("version") == "atlas.v1", "atlas.v1.json has no version atlas.v1"
    worker = JEV_WORKER if compass and live else ""
    cfiles = COMPASS_FILES if compass else None
    dh = data_hash(raw)
    pk = json.loads(PICKS.read_bytes())
    assert pk.get("version") == "picks.v1" and pk["atlas"]["sha256"].startswith(dh), \
        f"picks.v1.json was made for data {pk.get('atlas')}, this is {dh}: run node scripts/launch/build_picks.mjs"
    ky = json.loads((HERE / "keys.v1.json").read_bytes())
    assert ky.get("version") == "keys.v1" and ky["atlas"]["sha256"].startswith(dh) and len(ky["keys"]) == len(d["items"]["id"]), \
        f"keys.v1.json was made for data {ky.get('atlas')}, this is {dh}: run python3 scripts/launch/build_keys.py"
    poster = json.loads((HERE / "poster.json").read_text()) if (HERE / "poster.json").exists() else None
    graph = graph_of(d, dh) if with_graph else {}
    html = page(script(MODULES, {"worker": worker, "test": False, "data": dh, "compass": cfiles, "poster": poster, "area": AREA, **graph}), d, raw, compass, pk, graph=bool(graph))
    if not compass:
        for word in COMPASS_OFF:
            assert word not in html, f"the compass is off, yet the page names {word!r}"
    for word in VISITOR_BANNED:   # the page only: the test page names them to look for them
        assert word not in html, f"the page says {word!r}: a visitor never sees an internal word"
    (HERE / "index.html").write_text(html)
    fixture = json.loads(FIXTURE.read_text()) if FIXTURE.exists() else {}
    test_js = script(MODULES[:-1] + TEST_MODULES + MODULES[-1:], {"worker": worker, "test": True, "data": dh, "fixture": fixture, "compass": cfiles, "poster": poster, "area": AREA, **graph})
    (HERE / "index.test.html").write_text(page(test_js, d, raw, compass, pk, graph=bool(graph)))
    (HERE / "_headers").write_text("# written by build.py: the inline script's hash changes with every build\n/*\n"
                                   f"  Content-Security-Policy: {csp(html, worker)}\n"
                                   "  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n")
    for name in COMPASS_FILES.values():   # copies of jev-compass/'s files: here only when the compass is on
        if not compass:
            (HERE / name).unlink(missing_ok=True)
            continue
        b = (ROOT / "jev-compass" / name).read_bytes()
        if not (HERE / name).exists() or (HERE / name).read_bytes() != b:
            (HERE / name).write_bytes(b)
    stale = fixture and fixture.get("data") != dh
    print(f"atlas-v4/index.html {len(html) / 1e3:.0f} kB, {len(MODULES)} modules; index.test.html with the self test; "
          f"atlas.v1.json {len(raw) / 1e6:.2f} MB (data {dh}){'; compass on' + (', live' if worker else ', no live readings') if compass else '; compass off'}" + ('; with the graph' if graph else '')
          + ("; checks/story.fixture.json is for other data: the self test will say the fixture is out of date" if stale else ""))


if __name__ == "__main__":
    if "--data" in sys.argv or "--data-only" in sys.argv:
        make_data()
    if "--data-only" not in sys.argv:
        bundle(compass="--compass" in sys.argv, live="--live" in sys.argv, with_graph="--no-graph" not in sys.argv)
