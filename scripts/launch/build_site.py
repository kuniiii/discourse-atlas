#!/usr/bin/env python3
"""The public build of the AI Discourse Atlas (advisor brief `public-build`, 5 Dec 2026). Nothing here deploys.

  python3 scripts/launch/build_site.py [--v4 DIR] [--out DIR] [--review DIR] [--plugins DIR]

Reads atlas-v4's built page (DIR/index.html, DIR/atlas.v1.json; the font block is taken from DIR/build.py, never edited)
and writes a static folder from an allowlist:

  index.html                 the shell: markup only, no inline script or style, robots noindex, a content security policy
  assets/app.<hash>.js       the bundled script, the one data URL pointed at the hashed data file
  assets/app.<hash>.css      the page's CSS, with @font-face for the local fonts first
  assets/atlas.v1.<hash>.json
  assets/fonts/*.<hash>.woff2, licences/*-OFL.txt     Schibsted Grotesk and Spline Sans Mono (OFL 1.1), from fontsource 5.2.8
  favicon.svg, 404.html, robots.txt (Disallow all until Peter's go), _headers (long cache on assets/, CSP, noindex)
  picks.v1.json, p/, method/, og/, data/   plugged in from --plugins when their briefs have built them

Then it runs scan.py on the result. Clean: the folder lands at --out (default public-site/). Any hit not waived: the
build fails (exit 1), --out is cleared, and the folder lands at <out>.rejected/ for review. --review DIR (default
public-review/) gets a copy of the folder at DIR/site/ and a report page at DIR/index.html: every hit, the weight of a
first visit, the file list. Hashes are sha256 of the content, 10 hex digits.
"""
import argparse, base64, datetime, gzip, hashlib, importlib.util, json, pathlib, re, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import scan as scanner  # noqa: E402
import report  # noqa: E402

FONTS = [  # family, style, file stem, unicode-range (fontsource 5.2.8's own ranges), preload
    ("Schibsted Grotesk", "normal", "schibsted-grotesk-latin-wght-normal", "latin", True),
    ("Schibsted Grotesk", "normal", "schibsted-grotesk-latin-ext-wght-normal", "latin-ext", False),
    ("Schibsted Grotesk", "italic", "schibsted-grotesk-latin-wght-italic", "latin", False),
    ("Schibsted Grotesk", "italic", "schibsted-grotesk-latin-ext-wght-italic", "latin-ext", False),
    ("Spline Sans Mono", "normal", "spline-sans-mono-latin-wght-normal", "latin", True),
    ("Spline Sans Mono", "normal", "spline-sans-mono-latin-ext-wght-normal", "latin-ext", False),
]
WEIGHTS = {"Schibsted Grotesk": "400 900", "Spline Sans Mono": "300 700"}
RANGES = {
    "latin": "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,"
             "U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD",
    "latin-ext": "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,"
                 "U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF",
}
# a bundler's asset rewrite: each literal must occur exactly this often in the script, or the build stops
REWRITES = [("fetch('atlas.v1.json'", "fetch('assets/{data}'", 1), ("fetch('picks.v1.json'", "fetch('assets/{picks}'", 1),
            ("fetch('keys.v1.json'", "fetch('assets/{keys}'", 1)]
HEAD_REWRITES = [('href="atlas.v1.json"', 'href="assets/{data}"'), ('href="picks.v1.json"', 'href="assets/{picks}"')]
METHOD_REWRITE = ("const METHOD_PAGE = '';", "const METHOD_PAGE = 'method/';")   # the Method link opens the Method page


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


def build(v4, stage, plugins=None):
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
    js_b = js.strip().encode() + b"\n"
    js_name = f"app.{h10(js_b)}.js"
    (stage / "assets" / js_name).write_bytes(js_b)
    css_b = (font_css(names) + css.strip() + "\n").encode()
    css_name = f"app.{h10(css_b)}.css"
    (stage / "assets" / css_name).write_bytes(css_b)

    not_found = (HERE / "static" / "404.html").read_text()
    style_hashes = [sha256_b64(s) for s in re.findall(r"<style>(.*?)</style>", not_found, re.S)]
    # the Method page (method-page's build): its fonts from here, not Google; its one inline style allowed by its hash
    method_src = (plugins / "method") if plugins and (plugins / "method").exists() else ROOT / "method"
    method_html = None
    if (method_src / "index.html").exists():
        fonts_b = font_css(names).replace("url(fonts/", "url(../assets/fonts/").encode()
        fonts_name = f"fonts.{h10(fonts_b)}.css"
        (stage / "assets" / fonts_name).write_bytes(fonts_b)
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
                  + home_tags + f'{preload}\n<link rel="stylesheet" href="assets/{css_name}">\n')
    assert before.lstrip().startswith("</head>"), "the page's <style> is not the last thing in <head>"
    shell = head.rstrip() + "\n" + shell_head + before.lstrip() + f'<script src="assets/{js_name}" defer></script>' + after
    (stage / "index.html").write_text(shell)
    (stage / "404.html").write_text(not_found)
    shutil.copy(HERE / "static" / "favicon.svg", stage / "favicon.svg")
    (stage / "robots.txt").write_text("# noindex until Peter's go (advisor brief public-build)\nUser-agent: *\nDisallow: /\n")
    (stage / "_headers").write_text(
        "/*\n"
        "  X-Robots-Tag: noindex, nofollow\n"
        f"  Content-Security-Policy: {csp(style_hashes, True)}\n"
        "  X-Content-Type-Options: nosniff\n"
        "  Referrer-Policy: strict-origin-when-cross-origin\n"
        "  Permissions-Policy: camera=(), microphone=(), geolocation=(), interest-cohort=()\n"
        "  Cross-Origin-Opener-Policy: same-origin\n"
        "/assets/*\n"
        "  Cache-Control: public, max-age=31536000, immutable\n")

    plugged, missing = ["picks.v1.json", "keys.v1.json"], []
    for name in ("p", "method", "og", "data"):
        src = plugins / name if plugins else None
        if name == "method" and not (src and src.exists()) and (ROOT / "method" / "index.html").exists():
            src = ROOT / "method"   # the Method page as method-page built it
        if src and src.exists():
            shutil.copytree(src, stage / name, ignore=shutil.ignore_patterns("template.html", "facts.json", "objections.json", "data") if name == "method" else None)
            plugged.append(name)
        else:
            missing.append(name)
    if method_html is not None and (stage / "method").exists():
        (stage / "method" / "index.html").write_text(method_html)
    if (stage / "p" / "p.css").exists():   # the place pages' font, by its hashed name
        sch = names["schibsted-grotesk-latin-wght-normal"]
        (stage / "p" / "p.css").write_text((stage / "p" / "p.css").read_text().replace("../assets/fonts/schibsted.woff2", "../assets/fonts/" + sch))
    if plugins and (plugins / "_redirects").exists():
        shutil.copy(plugins / "_redirects", stage / "_redirects")
        plugged.append("_redirects")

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
    ap.add_argument("--no-review", action="store_true")
    a = ap.parse_args(argv)
    out, rejected = a.out.resolve(), a.out.resolve().with_name(a.out.name + ".rejected")
    stage = out.with_name(out.name + ".staging")
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    facts = build(a.v4.resolve(), stage, a.plugins)
    hits = scanner.scan(stage)
    summ = scanner.summary(hits)
    for d in (out, rejected):   # generated folders, rebuilt every run
        shutil.rmtree(d, ignore_errors=True)
    final = out if not summ["failing"] else rejected
    stage.rename(final)
    rows = weight(final, facts["first_visit"])
    files = sorted((p.relative_to(final).as_posix(), p.stat().st_size) for p in final.rglob("*") if p.is_file())
    result = {"made": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "v4": str(a.v4.resolve()),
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
