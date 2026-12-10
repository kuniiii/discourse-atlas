#!/usr/bin/env python3
"""The public build of the Discourse Atlas. Nothing here deploys.

  python3 scripts/launch/build_site.py [--v4 DIR] [--out DIR] [--review DIR] [--plugins DIR] [--launch [--keep-noindex]]

Reads atlas-v4's built page (DIR/index.html, DIR/atlas.v1.json; the font block is taken from DIR/build.py, never edited)
and writes a static folder from an allowlist:

  index.html                 the shell: markup only, no inline script or style, robots noindex, a content security policy
  assets/app.<hash>.js       the bundled script, the one data URL pointed at the hashed data file
  assets/app.<hash>.css      the page's CSS, with @font-face for the local fonts first
  assets/atlas.v1.<hash>.json
  assets/fonts/*.<hash>.woff2, licences/*-OFL.txt     Schibsted Grotesk, Spline Sans Mono and Source Serif 4 (OFL 1.1), from fontsource 5.2.8
  assets/fonts.<hash>.css    the same @font-face rules for the Method page and the 404
  favicon.svg, favicon.ico, apple-touch-icon.png (static/make_icons.py draws the last two from the first)
  404.html, robots.txt (Disallow all in a draft), _headers (long cache on assets/ and og/, CSP, HSTS, noindex)
  picks.v1.json, p/, method/, og/, data/   plugged in from --plugins when they have been built
  hn/, tools-for-thought/, ...   the other maps of areas/public.yaml, with --maps (site_maps.py builds them)

Before it copies anything it checks that the parts belong together (stale_parts): the page, the picks, the keys, the
share cards, the place pages and the Method page must all be made from this atlas.v1.json. A part made from other data
stops the build with one sentence that names it and the command that makes it again.

Then it runs scan.py on the result. One of its rules is the old name (today's name with "AI" in front): in any letter
case, in any text file, it fails the build (the PNG cards are images and cannot be read this way). Clean: the folder lands at --out (default public-site/). Any hit not waived: the
build fails (exit 1), --out is cleared, and the folder lands at <out>.rejected/ for review. --review DIR (default
public-review/) gets a copy of the folder at DIR/site/ and a report page at DIR/index.html: every hit, the weight of a
first visit, the file list. Hashes are sha256 of the content, 10 hex digits.

--launch is the build for the real address (only on Peter's go). It needs --plugins with p/, og/, method/ and _redirects
and a real --site in p/index.json (build_pages.mjs), and it stops otherwise. robots.txt then allows every crawler (X,
LinkedIn, Slack and Facebook fetch the share cards only when robots.txt lets them), the robots noindex meta tags and the
X-Robots-Tag header go (--keep-noindex keeps them, to stay out of search while the cards work), the Method page gets
the home card's og tags, and the script ignores the jig, its settings, the start variants and ?debug=1 in an address.
The launch gate then fails the build on any ".invalid" address, a "Disallow: /", a missing part or a Method page that
still holds a placeholder (class="todo").
"""
import argparse, base64, datetime, gzip, hashlib, importlib.util, json, pathlib, re, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import scan as scanner  # noqa: E402
import report  # noqa: E402
import site_maps  # noqa: E402  (the other maps, and the menu)

FONTS = [  # family, style, file stem, unicode-range (fontsource 5.2.8's own ranges), preload
    ("Schibsted Grotesk", "normal", "schibsted-grotesk-latin-wght-normal", "latin", True),
    ("Schibsted Grotesk", "normal", "schibsted-grotesk-latin-ext-wght-normal", "latin-ext", False),
    ("Schibsted Grotesk", "italic", "schibsted-grotesk-latin-wght-italic", "latin", False),
    ("Schibsted Grotesk", "italic", "schibsted-grotesk-latin-ext-wght-italic", "latin-ext", False),
    ("Spline Sans Mono", "normal", "spline-sans-mono-latin-wght-normal", "latin", True),
    ("Spline Sans Mono", "normal", "spline-sans-mono-latin-ext-wght-normal", "latin-ext", False),
    ("Source Serif 4", "italic", "source-serif-4-latin-opsz-italic", "latin", True),   # the region names on the map
]
WEIGHTS = {"Schibsted Grotesk": "400 900", "Spline Sans Mono": "300 700", "Source Serif 4": "200 900"}
RANGES = {
    "latin": "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,"
             "U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD",
    "latin-ext": "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,"
                 "U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF",
}
# a bundler's asset rewrite: each literal must occur exactly this often in the script, or the build stops
REWRITES = [("fetch('atlas.v1.json'", "fetch('assets/{data}'", 1), ("fetch('picks.v1.json'", "fetch('assets/{picks}'", 1),
            ("fetch('keys.v1.json'", "fetch('assets/{keys}'", 1)]
GRAPH_REWRITE = ("fetch('graph.v1.json'", "fetch('assets/{graph}'")   # only a build with a graph
HEAD_REWRITES = [('href="atlas.v1.json"', 'href="assets/{data}"'), ('href="picks.v1.json"', 'href="assets/{picks}"')]
METHOD_REWRITE = ("const METHOD_PAGE = '';", "const METHOD_PAGE = 'method/';")   # the Method link opens the Method page
PAGES_REWRITE = ("const PLACE_PAGES = true;", "const PLACE_PAGES = false;")   # no p/: a place's Copy link is its map address
PUBLIC_REWRITE = ("const BUILD = {", 'const BUILD = {"public":true,')   # --launch: the address cannot open internal tools
LAUNCH_NEEDS = ("p", "og", "method", "_redirects")
ROBOTS_DRAFT = "# a draft build: closed to every crawler\nUser-agent: *\nDisallow: /\n"
MAKER = 'href="https://peterkun.com"'   # the maker line's link: the map and the Method page must both carry it
ICONS = ("favicon.svg", "favicon.ico", "apple-touch-icon.png")
REBUILD = {"page": "python3 atlas-v4/build.py", "picks": "node scripts/launch/build_picks.mjs",
           "keys": ".venv/bin/python scripts/launch/build_keys.py", "og": ".venv/bin/python scripts/launch/og.py",
           "p": "node scripts/launch/build_pages.mjs --site https://ADDRESS", "method": ".venv/bin/python -I scripts/launch/build_method.py"}
ROBOTS_LAUNCH = ("# the share cards: X, LinkedIn, Facebook, Slack and Discord fetch a page's tags only when robots.txt allows it\n"
                 "User-agent: Twitterbot\nAllow: /\n\nUser-agent: LinkedInBot\nAllow: /\n\nUser-agent: facebookexternalhit\nAllow: /\n\n"
                 "User-agent: Slackbot\nAllow: /\n\nUser-agent: Discordbot\nAllow: /\n\nUser-agent: *\nAllow: /\n")


def h10(b):
    return hashlib.sha256(b).hexdigest()[:10]


def sha256_b64(s):
    return "'sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() + "'"


def v4_font_block(v4):
    """The exact Google Fonts block atlas-v4/build.py puts in the page (imported, not edited, not copied)."""
    spec = importlib.util.spec_from_file_location("v4build", v4 / "build.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.FONTS


def split_page(html, font_block):
    """The built page in three parts: the head without its font links and style, the CSS, the body around the script."""
    assert html.count(font_block) == 1, "the font block of build.py is not in index.html once"
    html = html.replace(font_block, "")
    styles = re.findall(r"<style>(.*?)</style>", html, re.S)
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    assert len(styles) == 1 and len(scripts) == 1, f"expected one <style> and one <script>, found {len(styles)} and {len(scripts)}"
    assert not re.search(r"<script\b[^>]*\bsrc=|<link\b[^>]*rel=[\"']?stylesheet", html), "the page loads a script or sheet already"
    assert not re.search(r"\son[a-z]+\s*=\s*[\"']", html.replace(scripts[0], "")), "inline event handlers break the CSP"
    assert not re.search(r"<[a-z][^>]*\sstyle\s*=", html.replace(scripts[0], "").replace(styles[0], "")), "a style attribute breaks the CSP"
    head, rest = html.split("<style>", 1)
    _, body = rest.split("</style>", 1)
    before, after = body.split("<script>" + scripts[0] + "</script>", 1)
    return head, styles[0], before, scripts[0], after


def font_css(names):
    out = []
    for fam, style, stem, rng, _ in FONTS:
        out.append(f"@font-face{{font-family:\"{fam}\";font-style:{style};font-display:swap;font-weight:{WEIGHTS[fam]};"
                   f"src:url(fonts/{names[stem]}) format(\"woff2\");unicode-range:{RANGES[rng]}}}")
    return "\n".join(out) + "\n"


def csp(style_hashes, for_header):
    parts = ["default-src 'none'", "script-src 'self'", "style-src 'self' " + " ".join(style_hashes), "img-src 'self' data: blob:",
             "font-src 'self'", "connect-src 'self'", "manifest-src 'self'", "base-uri 'none'", "form-action 'none'"]
    if for_header:
        parts.append("frame-ancestors 'none'")
    return "; ".join(parts)


def site_of(plugins):
    """The address build_pages.mjs wrote into p/index.json, or None."""
    f = plugins / "p" / "index.json" if plugins else None
    return json.loads(f.read_text()).get("site") if f and f.exists() else None


def stale_parts(v4, plugins=None):
    """The parts that were not made from this atlas.v1.json (an empty list when all belong together). Each part records
    the sha256 of the data it was made from; shipped side by side from different data they would show counts, picks and
    cards that disagree with the map. Every sentence names the stale part and the command that makes it again."""
    out = []
    data = (v4 / "atlas.v1.json").read_bytes()
    full = hashlib.sha256(data).hexdigest()
    same = lambda has: isinstance(has, str) and len(has) >= 8 and full.startswith(has)
    say = lambda part, has, cmd: out.append(f"{part} was made from data {has or 'it does not name'}, atlas.v1.json is {full[:16]}: run {cmd}")
    page = (v4 / "index.html").read_text()
    m = re.search(r'const BUILD = \{[^\n]*?"data":"([0-9a-f]+)"', page)
    if not same(m and m.group(1)):
        say("index.html (the page)", m and m.group(1), REBUILD["page"])
    side = {}
    for key, fname in (("picks", "picks.v1.json"), ("keys", "keys.v1.json")):
        side[key] = json.loads((v4 / fname).read_text())
        has = (side[key].get("atlas") or {}).get("sha256")
        if not same(has):
            say(fname, has, REBUILD[key])
    if '"graph":true' in page:
        f = v4 / "graph.v1.json"
        has = json.loads(f.read_text()).get("data") if f.exists() else None
        if not same(has):
            say("graph.v1.json (the graph)", has, REBUILD["page"])
    # the page prints the first Echoes pairs into its start, but records no hash of the picks: compare the pairs' order
    shown = re.findall(r'<li class="echo"[^>]*\bdata-now="([^"]+)"', page)
    pairs = [q["now"]["id"] for q in (side["picks"].get("fresh") or {}).get("pairs", [])]
    if shown and not out and shown != pairs[:len(shown)]:
        out.append("index.html (the page) was built before picks.v1.json changed (its start lists other Echoes pairs): run " + REBUILD["page"])
    if plugins and (plugins / "og").exists():
        f = plugins / "og" / "index.json"
        has = json.loads(f.read_text()).get("data") if f.exists() else None
        if not same(has):
            say("og/ (the share cards)", has, REBUILD["og"])
    if plugins and (plugins / "p" / "index.json").exists():
        man = json.loads((plugins / "p" / "index.json").read_text())
        head = (plugins / "home-head.html").read_text() if (plugins / "home-head.html").exists() else ""
        cards = [x.get("image") for x in man.get("places", [])] + re.findall(r'og:image" content="[^"]*/og/([^"/]+)"', head)
        gone = [c for c in cards if c and not (plugins / "og" / c).exists()]
        if not same(man.get("data")):
            say("p/ (the place pages)", man.get("data"), REBUILD["p"])
        elif man.get("picks") != hashlib.sha256((v4 / "picks.v1.json").read_bytes()).hexdigest()[:16]:
            out.append("p/ (the place pages) was made from other picks than this picks.v1.json: run " + REBUILD["p"])
        elif gone:   # a card's name is the hash of its image, so pages made before the cards were drawn again point at nothing
            out.append(f"p/ (the place pages) names {len(gone)} share cards that are not in og/ (the first: {gone[0]}): run " + REBUILD["p"])
    method = (plugins / "method") if plugins and (plugins / "method").exists() else ROOT / "method"
    if (method / "index.html").exists() and (method / "facts.json").exists():
        facts = json.loads((method / "facts.json").read_text())
        works, said = (json.loads(data).get("meta") or {}).get("works"), (facts.get("facts") or {}).get("works")
        if "data" in facts:
            if not same(facts["data"]):
                say("method/ (the Method page)", facts["data"], REBUILD["method"])
        elif works is not None and said is not None and said != f"{works:,}":   # no hash recorded: the count of works stands in
            out.append(f"method/ (the Method page) counts {said} works, atlas.v1.json has {works:,}: run " + REBUILD["method"])
    return out


def launch_problems(plugins):
    """Why a launch build cannot start (an empty list when it can)."""
    if not plugins:
        return ["--launch needs --plugins (the p/, og/, method/ and _redirects build_pages.mjs and og.py made)"]
    out = [f"--launch needs {plugins / n}" for n in LAUNCH_NEEDS if not (plugins / n).exists() and not (n == "method" and (ROOT / "method" / "index.html").exists())]
    site = site_of(plugins)
    if not site or site.rstrip("/").endswith(".invalid"):
        out.append(f"--launch needs a real address in p/index.json (now {site!r}): node scripts/launch/build_pages.mjs --site https://ADDRESS")
    return out


def launch_gate(root):
    """After a launch build: what a visitor or a card crawler would trip on. An empty list when clean."""
    out = [f"{n} is missing" for n in LAUNCH_NEEDS if not (root / n).exists()]
    robots = (root / "robots.txt").read_text() if (root / "robots.txt").exists() else ""
    if re.search(r"(?im)^\s*Disallow:\s*/\s*$", robots):
        out.append("robots.txt still says Disallow: /, so X and LinkedIn show no card")
    for f in sorted(root.rglob("*")):
        if f.is_file() and (f.suffix in (".html", ".txt", ".json", ".js", ".css", ".xml") or f.name in ("_headers", "_redirects")):
            t = f.read_text(errors="replace")
            if ".invalid" in t:
                out.append(f"{f.relative_to(root)} points at a .invalid address")
            if f.suffix == ".html" and 'class="todo"' in t:
                out.append(f"{f.relative_to(root)} still holds a placeholder (class=\"todo\")")
    for name in ("index.html", "method/index.html"):
        if (root / name).exists() and MAKER not in (root / name).read_text(errors="replace"):
            out.append(f"{name} has no link to https://peterkun.com (the maker line: Made by Peter Kun and his agent buddies)")
    return out


def method_og(html, site, plugins):
    """The home card's og and twitter tags for the Method page (its own title, description and address)."""
    head = (plugins / "home-head.html").read_text() if plugins and (plugins / "home-head.html").exists() else ""
    img = re.search(r'<meta property="og:image" content="([^"]+)"', head)
    title = re.search(r"<title>(.*?)</title>", html, re.S).group(1).strip()
    desc = re.search(r'<meta name="description" content="([^"]*)"', html).group(1)
    url = site.rstrip("/") + "/method/"
    tags = [f'<link rel="canonical" href="{url}">', '<meta property="og:type" content="article">',
            '<meta property="og:site_name" content="Discourse Atlas">', f'<meta property="og:title" content="{title}">',
            f'<meta property="og:description" content="{desc}">', f'<meta property="og:url" content="{url}">',
            '<meta name="twitter:card" content="summary_large_image">', f'<meta name="twitter:title" content="{title}">',
            f'<meta name="twitter:description" content="{desc}">']
    if img:
        tags += [f'<meta property="og:image" content="{img.group(1)}">', '<meta property="og:image:width" content="1200">',
                 '<meta property="og:image:height" content="630">', f'<meta name="twitter:image" content="{img.group(1)}">']
    return html.replace("</title>\n", "</title>\n" + "\n".join(tags) + "\n", 1)


def build(v4, stage, plugins=None, launch=False, keep_noindex=False, maps=None):
    """Write the site into stage (a new folder). Returns facts for the report."""
    html = (v4 / "index.html").read_text()
    data = (v4 / "atlas.v1.json").read_bytes()
    assert json.loads(data).get("version") == "atlas.v1", "atlas.v1.json has no version atlas.v1"
    head, css, before, js, after = split_page(html, v4_font_block(v4))
    (stage / "assets" / "fonts").mkdir(parents=True)
    (stage / "licences").mkdir()

    names = {}
    for _, _, stem, _, _ in FONTS:
        b = (HERE / "fonts" / f"{stem}.woff2").read_bytes()
        names[stem] = f"{stem}.{h10(b)}.woff2"
        (stage / "assets" / "fonts" / names[stem]).write_bytes(b)
    for lic in sorted((HERE / "fonts").glob("*-OFL.txt")):
        shutil.copy(lic, stage / "licences" / lic.name)

    data_name = f"atlas.v1.{h10(data)}.json"
    (stage / "assets" / data_name).write_bytes(data)
    side = {"data": data_name}
    for key, fname in (("picks", "picks.v1.json"), ("keys", "keys.v1.json")):   # the picks and the works' keys, beside the data
        b = (v4 / fname).read_bytes()
        side[key] = f"{fname[:-5]}.{h10(b)}.json"
        (stage / "assets" / side[key]).write_bytes(b)
    if (v4 / "graph.v1.json").exists() and '"graph":true' in js:   # the graph, fetched only when something is picked
        b = (v4 / "graph.v1.json").read_bytes()
        side["graph"] = f"graph.v1.{h10(b)}.json"
        (stage / "assets" / side["graph"]).write_bytes(b)
        assert js.count(GRAPH_REWRITE[0]) == 1, "the graph's address is not in the script once"
        js = js.replace(GRAPH_REWRITE[0], GRAPH_REWRITE[1].format(**side))
    for old, new, n in REWRITES:
        assert js.count(old) == n, f"asset rewrite: {old!r} occurs {js.count(old)} times, expected {n}"
        js = js.replace(old, new.format(**side))
    for old, new in HEAD_REWRITES:
        assert head.count(old) == 1, f"head rewrite: {old!r} occurs {head.count(old)} times, expected 1"
        head = head.replace(old, new.format(**side))
    poster_name = None
    if (v4 / "poster.webp").exists() and 'src="poster.webp"' in before:   # first-paint's poster, hashed like the rest
        pb = (v4 / "poster.webp").read_bytes()
        poster_name = f"poster.{h10(pb)}.webp"
        (stage / "assets" / poster_name).write_bytes(pb)
        before = before.replace('src="poster.webp"', f'src="assets/{poster_name}"')
        head = head.replace('href="poster.webp"', f'href="assets/{poster_name}"')
    method = (plugins / "method") if plugins and (plugins / "method").exists() else ROOT / "method"
    if (method / "index.html").exists():
        assert js.count(METHOD_REWRITE[0]) == 1, "the Method link's literal is not in the script once"
        js = js.replace(*METHOD_REWRITE)
    if not (plugins and (plugins / "p").exists()):
        assert js.count(PAGES_REWRITE[0]) == 1, "the place pages' switch is not in the script once"
        js = js.replace(*PAGES_REWRITE)
    if launch:
        assert js.count(PUBLIC_REWRITE[0]) == 1, "the BUILD constant is not in the script once"
        js = js.replace(*PUBLIC_REWRITE)
    js_b = js.strip().encode() + b"\n"
    js_name = f"app.{h10(js_b)}.js"
    (stage / "assets" / js_name).write_bytes(js_b)
    css_b = (font_css(names) + css.strip() + "\n").encode()
    css_name = f"app.{h10(css_b)}.css"
    (stage / "assets" / css_name).write_bytes(css_b)

    # the atlas's fonts as one stylesheet beside the fonts, for the pages outside the map (the Method page, the 404)
    fonts_b = font_css(names).replace("url(fonts/", "url(../assets/fonts/").encode()
    fonts_name = f"fonts.{h10(fonts_b)}.css"
    (stage / "assets" / fonts_name).write_bytes(fonts_b)
    # the 404 is served at any path, so it names the stylesheet from the root
    not_found = (HERE / "static" / "404.html").read_text()
    assert not_found.count('href="/assets/fonts.css"') == 1, "the 404 page's font link was not found once"
    not_found = not_found.replace('href="/assets/fonts.css"', f'href="/assets/{fonts_name}"')
    style_hashes = [sha256_b64(s) for s in re.findall(r"<style>(.*?)</style>", not_found, re.S)]
    # the Method page (method-page's build): its fonts from here, not Google; its one inline style allowed by its hash
    method_src = (plugins / "method") if plugins and (plugins / "method").exists() else ROOT / "method"
    method_html = None
    if (method_src / "index.html").exists():
        method_html = re.sub(r'<link rel="preconnect" href="https://fonts\.(?:googleapis|gstatic)\.com"[^>]*>\n?', "", (method_src / "index.html").read_text())
        method_html, n = re.subn(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com/[^"]*">', f'<link rel="stylesheet" href="../assets/{fonts_name}">', method_html)
        assert n == 1, "the Method page's font link was not found once"
        style_hashes += [sha256_b64(s) for s in re.findall(r"<style>(.*?)</style>", method_html, re.S)]
    preload = "".join(f'<link rel="preload" href="assets/fonts/{names[s]}" as="font" type="font/woff2" crossorigin>'
                      for _, _, s, _, p in FONTS if p)
    home_tags = (plugins / "home-head.html").read_text() if plugins and (plugins / "home-head.html").exists() else ""
    shell_head = ('<meta name="robots" content="noindex, nofollow">\n'
                  f'<meta http-equiv="Content-Security-Policy" content="{csp(style_hashes, False)}">\n'
                  + ('' if 'rel="icon"' in head else '<link rel="icon" href="favicon.svg" type="image/svg+xml">\n')
                  + ('' if 'rel="apple-touch-icon"' in head else '<link rel="apple-touch-icon" href="apple-touch-icon.png">\n')
                  + home_tags + f'{preload}\n<link rel="stylesheet" href="assets/{css_name}">\n')
    assert before.lstrip().startswith("</head>"), "the page's <style> is not the last thing in <head>"
    shell = head.rstrip() + "\n" + shell_head + before.lstrip() + f'<script src="assets/{js_name}" defer></script>' + after
    if maps:   # the other maps of areas/public.yaml, and the menu in every map's top bar
        shell = site_maps.add(stage, maps, shell, csp([], False), site_of(plugins))
    (stage / "index.html").write_text(shell)
    (stage / "404.html").write_text(not_found)
    for name in ICONS:   # the .ico and the touch icon are asked for by name at the root (old Safari, iOS, link previews)
        shutil.copy(HERE / "static" / name, stage / name)
    (stage / "robots.txt").write_text(ROBOTS_LAUNCH if launch else ROBOTS_DRAFT)
    (stage / "_headers").write_text(
        "/*\n"
        "  X-Robots-Tag: noindex, nofollow\n"
        f"  Content-Security-Policy: {csp(style_hashes, True)}\n"
        "  X-Content-Type-Options: nosniff\n"
        "  Referrer-Policy: strict-origin-when-cross-origin\n"
        "  Permissions-Policy: camera=(), microphone=(), geolocation=()\n"
        "  Cross-Origin-Opener-Policy: same-origin\n"
        "  Strict-Transport-Security: max-age=31536000\n"   # this host only: no includeSubDomains
        "/assets/*\n"
        "  Cache-Control: public, max-age=31536000, immutable\n"
        "/og/*\n"   # the cards: named by the hash of the image, like assets/
        "  Cache-Control: public, max-age=31536000, immutable\n")

    plugged, missing = ["picks.v1.json", "keys.v1.json"], []
    for name in ("p", "method", "og", "data"):
        src = plugins / name if plugins else None
        if name == "method" and not (src and src.exists()) and (ROOT / "method" / "index.html").exists():
            src = ROOT / "method"   # the Method page as method-page built it
        if src and src.exists():
            skip = {"method": ("template.html", "facts.json", "objections.json", "data"), "og": ("index.json",)}.get(name, ())   # build inputs, read by nothing on the site
            shutil.copytree(src, stage / name, ignore=shutil.ignore_patterns(*skip) if skip else None)
            plugged.append(name)
        else:
            missing.append(name)
    if method_html is not None and (stage / "method").exists():
        if site_of(plugins):
            method_html = method_og(method_html, site_of(plugins), plugins)
        (stage / "method" / "index.html").write_text(method_html)
    if (stage / "p" / "p.css").exists():   # the place pages' fonts, by their hashed names
        pcss = (stage / "p" / "p.css").read_text()
        for short, stem in (("schibsted.woff2", "schibsted-grotesk-latin-wght-normal"), ("spline-mono.woff2", "spline-sans-mono-latin-wght-normal")):
            pcss = pcss.replace("../assets/fonts/" + short, "../assets/fonts/" + names[stem])
        (stage / "p" / "p.css").write_text(pcss)
    if plugins and (plugins / "_redirects").exists():
        shutil.copy(plugins / "_redirects", stage / "_redirects")
        plugged.append("_redirects")

    if launch and not keep_noindex:   # one switch for every robots tag the parts carry (the 404 page keeps its own)
        for f in stage.rglob("*.html"):
            if f.name != "404.html":
                f.write_text(re.sub(r'<meta name="robots" content="noindex[^"]*">\n?', "", f.read_text()))
        (stage / "_headers").write_text((stage / "_headers").read_text().replace("  X-Robots-Tag: noindex, nofollow\n", ""))
    first = ["index.html", f"assets/{css_name}", f"assets/{js_name}", f"assets/{data_name}", f"assets/{side['picks']}", "favicon.svg"] + \
            [f"assets/fonts/{names[s]}" for _, _, s, _, p in FONTS if p]
    return {"first_visit": first, "plugged": plugged, "missing": missing, "data": data_name, "js": js_name, "css": css_name,
            "rewrites": [r[0] for r in REWRITES]}


def weight(root, files):
    rows = []
    for f in files:
        b = (root / f).read_bytes()
        gz = len(b) if f.endswith(".woff2") else len(gzip.compress(b, 9))
        rows.append({"file": f, "raw": len(b), "gzip": gz})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--v4", type=pathlib.Path, default=ROOT / "atlas-v4")
    ap.add_argument("--out", type=pathlib.Path, default=ROOT / "public-site")
    ap.add_argument("--review", type=pathlib.Path, default=ROOT / "public-review")
    ap.add_argument("--plugins", type=pathlib.Path, default=None)
    ap.add_argument("--maps", type=pathlib.Path, default=None, help="the other maps site_maps.py built: the site then has them and a menu")
    ap.add_argument("--no-review", action="store_true")
    ap.add_argument("--launch", action="store_true", help="the build for the real address (see above); only on Peter's go")
    ap.add_argument("--keep-noindex", action="store_true", help="with --launch: stay out of search, the cards still work")
    a = ap.parse_args(argv)
    if a.launch and launch_problems(a.plugins):
        for x in launch_problems(a.plugins):
            print("LAUNCH: " + x)
        return 1
    stale = stale_parts(a.v4.resolve(), a.plugins)
    if stale:   # nothing is copied: a site of parts from different data would contradict itself
        for x in stale:
            print("STALE: " + x)
        return 1
    out, rejected = a.out.resolve(), a.out.resolve().with_name(a.out.name + ".rejected")
    stage = out.with_name(out.name + ".staging")
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    facts = build(a.v4.resolve(), stage, a.plugins, a.launch, a.keep_noindex, a.maps and a.maps.resolve())
    local, note = scanner.local_rules()
    if note:
        print(("LAUNCH: " if a.launch else "") + note)
        if a.launch:   # a launch build never runs with the local exclude rule off: an empty list file is enough to say "none"
            shutil.rmtree(stage, ignore_errors=True)
            return 1
    hits = scanner.scan(stage, local=local)
    summ = scanner.summary(hits)
    if summ["by_rule"].get("old-name"):
        print(f'OLD NAME: {summ["by_rule"]["old-name"]} places in the shipped text still put "AI" in front of "Discourse Atlas" (the '
              'product is "Discourse Atlas"; the review report lists each). Only text is read: the PNG cards in og/ are images, so '
              "look at one after scripts/launch/og.py has drawn them.")
    gate = (launch_gate(stage) if a.launch else []) + (site_maps.check(stage) if a.maps else [])
    for x in gate:
        print("LAUNCH: " + x)
    summ["failing"] += len(gate)
    for d in (out, rejected):   # generated folders, rebuilt every run
        shutil.rmtree(d, ignore_errors=True)
    final = out if not summ["failing"] else rejected
    stage.rename(final)
    rows = weight(final, facts["first_visit"])
    files = sorted((p.relative_to(final).as_posix(), p.stat().st_size) for p in final.rglob("*") if p.is_file())
    result = {"launch": a.launch, "launch_gate": gate, "made": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "v4": str(a.v4.resolve()),
              "passed": not summ["failing"], "folder": str(final), "summary": summ, "hits": hits, "facts": facts,
              "first_visit": rows, "first_visit_gzip": sum(r["gzip"] for r in rows), "files": files}
    if not a.no_review:
        rv = a.review.resolve()
        shutil.rmtree(rv / "site", ignore_errors=True)
        rv.mkdir(parents=True, exist_ok=True)
        shutil.copytree(final, rv / "site")
        (rv / "scan.json").write_text(json.dumps(result, indent=1, ensure_ascii=False))
        (rv / "index.html").write_text(report.render(result, rv))
    kb = result["first_visit_gzip"] / 1e3
    print(f"{'PASSED' if result['passed'] else 'FAILED'}: {summ['failing']} hits to fix, {summ['waived']} waived, "
          f"{len(files)} files; first visit {kb:.0f} kB gzipped; folder {final}")
    for rule, n in summ["by_rule"].items():
        print(f"  {rule}: {n}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
