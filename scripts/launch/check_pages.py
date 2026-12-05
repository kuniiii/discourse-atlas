#!/usr/bin/env python3
"""Checks the share pages of a public build: every place page, their index at /p/ and the home page carry their own
title, description, canonical address, og and twitter tags; every card image is a 1200 x 630 PNG under 300 kB that
exists; a place page lists its picks as links, opens the place on the map and ends with the maker line and the ways
on (map, Method, the index); the index lists every place once under its region, with its count and a ?text link;
p/go.js keeps a visitor who asked for the text on the page.

  python3 scripts/launch/check_pages.py [SITE_DIR] [--launch [--keep-noindex]]   (default public-site/; exit 1 on a failure)

--launch also fails when the pages point at a .invalid address, when robots.txt keeps a crawler from /, /p/ or /og/
(X and LinkedIn then show no card), or when noindex is still on (the X-Robots-Tag header in _headers, a robots meta
tag in a page): search engines would skip the site. --keep-noindex turns that last one round, for a preview that is
meant to stay out of search: the build must then carry the noindex header.
"""
import html, html.parser, json, pathlib, re, struct, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
MAKER = 'Made by <a href="https://peterkun.com" rel="author">Peter Kun</a> and his agent buddies'
INDEX_TITLE = "Every place, as text · Discourse Atlas"
NEED = ["og:type", "og:site_name", "og:title", "og:description", "og:url", "og:image", "og:image:width", "og:image:height",
        "og:image:alt", "twitter:card", "twitter:title", "twitter:description", "twitter:image"]


class Page(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta, self.links, self.a, self.title, self._t, self.canon = {}, [], [], "", False, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            k = a.get("property") or a.get("name")
            if k:
                self.meta.setdefault(k, []).append(a.get("content", ""))
        elif tag == "link" and a.get("rel") == "canonical":
            self.canon = a.get("href")
        elif tag == "a":
            self.a.append(a)
        elif tag == "title":
            self._t = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._t = False

    def handle_data(self, d):
        if self._t:
            self.title += d


def foot_problems(raw, up, index):
    """What is wrong with a page's foot (up: the path to the site's root; index: it links the place index too)."""
    m = re.findall(r'<p class="foot">(.*?)</p>', raw, re.S)
    if len(m) != 1:
        return [f"{len(m)} foot lines, expected 1"]
    out, foot = [], m[0]
    if not foot.startswith(MAKER) or raw.count(MAKER) != 1:
        out.append("the foot does not start with the maker line, or the line is there twice")
    if not re.sub(r"<[^>]+>", "", foot).startswith("Made by Peter Kun and his agent buddies"):
        out.append("the maker line reads otherwise")
    hrefs = re.findall(r'<a href="([^"]*)"', foot)
    want = ["https://peterkun.com", up, up + "method/"] + ([up + "p/"] if index else [])
    if hrefs != want:
        out.append(f"the foot links {hrefs}, expected {want}")
    return out


def index_problems(raw, man, PK):
    """What is wrong with /p/: every page once, under its region, with its name, its count and a ?text link."""
    out, seen = [], []
    sections = re.findall(r'<section class="region">(.*?)</section>', raw, re.S)
    for sec in sections:
        rows = re.findall(r'<a href="([^"]*)">(.*?)</a> <span>([\d,]+) works</span>', sec)
        head = re.search(r'<h2><a href="([^"]*)">', sec)
        region = next((m for m in man["places"] if not m["region"] and head and head.group(1) == m["slug"] + "/?text"), None)
        if not region:
            out.append("a region block does not start with a region")
            continue
        want = {region["slug"]} | {m["slug"] for m in man["places"] if m["region"] == region["key"]}
        got = [h[:-len("/?text")] if h.endswith("/?text") else h for h, _, _ in rows]
        if set(got) != want or len(got) != len(want):
            out.append(f"{region['name']}: lists {len(got)} pages, the manifest has {len(want)} there")
        seen += got
    by_slug = {m["slug"]: m for m in man["places"]}
    for h, name, works in re.findall(r'<a href="([^"]*)/\?text">(.*?)</a> <span>([\d,]+) works</span>', raw):
        m = by_slug.get(h)
        if not m:
            out.append(f"{h}: not a page of the manifest")
        elif html.unescape(name) != m["name"] or works != f"{PK['places'][m['key']]['works']:,}":
            out.append(f"{h}: reads {html.unescape(name)!r}, {works} works; picks.v1.json has {m['name']!r}, {PK['places'][m['key']]['works']:,}")
    if sorted(seen) != sorted(by_slug):
        out.append(f"{len(seen)} pages listed, the manifest has {len(by_slug)} (each once)")
    if len(sections) != sum(1 for m in man["places"] if not m["region"]):
        out.append(f"{len(sections)} region blocks")
    return out


def png_size(b):
    assert b[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    return struct.unpack(">II", b[16:24])


def noindex_places(site):
    """Where the build asks search engines to stay out: "_headers" (the X-Robots-Tag header on every address) and each
    page with a robots meta tag that says noindex. The 404 page is left out: it keeps its tag on every build."""
    headers = (site / "_headers").read_text() if (site / "_headers").exists() else ""
    out = ["_headers"] if re.search(r"(?im)^\s*X-Robots-Tag:.*noindex", headers) else []
    for f in sorted(site.rglob("*.html")):
        if f.name == "404.html":
            continue
        tags = re.findall(r"(?is)<meta\b[^>]*>", f.read_text())
        if any(re.search(r"(?i)name=[\"']?robots", t) and "noindex" in t.lower() for t in tags):
            out.append(str(f.relative_to(site)))
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    launch, keep = "--launch" in sys.argv[1:], "--keep-noindex" in sys.argv[1:]
    site = pathlib.Path(args[0]) if args else ROOT / "public-site"
    PK = json.loads((ROOT / "atlas-v4" / "picks.v1.json").read_text())
    man = json.loads((site / "p" / "index.json").read_text())
    base = man["site"]
    fails, pages, images, seen_titles = [], 0, set(), set()

    def check(path, url, want_title=None, picks=None):
        nonlocal pages
        p = Page()
        p.feed(path.read_text())
        pages += 1
        bad = lambda why: fails.append(f"{path.relative_to(site)}: {why}")
        for k in NEED:
            if len(p.meta.get(k, [])) != 1 or not p.meta[k][0].strip():
                bad(f"{k} missing or twice")
        if len(p.meta.get("description", [])) != 1:
            bad("description missing or twice")
        if not p.title.strip() or (want_title and p.title != want_title):
            bad(f"title {p.title!r}")
        if p.title in seen_titles:
            bad("title shared with another page")
        seen_titles.add(p.title)
        if p.canon != url or p.meta.get("og:url", [""])[0] != url:
            bad(f"canonical {p.canon!r} / og:url, expected {url}")
        if p.meta.get("twitter:card", [""])[0] != "summary_large_image":
            bad("twitter:card is not summary_large_image")
        img = p.meta.get("og:image", [""])[0]
        if not img.startswith(base + "/og/") or p.meta.get("twitter:image", [""])[0] != img:
            bad(f"og:image {img!r}")
        else:
            f = site / img[len(base) + 1:]
            if not f.exists():
                bad(f"og:image file {f.name} is not in the site")
            else:
                b = f.read_bytes()
                w, h = png_size(b)
                if (w, h) != (1200, 630) or len(b) >= 300_000:
                    bad(f"{f.name} is {w} x {h}, {len(b) / 1e3:.0f} kB")
                images.add(f.name)
        if p.meta.get("og:image:width", [""])[0] != "1200" or p.meta.get("og:image:height", [""])[0] != "630":
            bad("og:image width or height")
        if picks is not None:
            hrefs = [a.get("href", "") for a in p.a]
            got = [a.get("href", "") for a in p.a if a.get("href", "").startswith("http") and a.get("rel") != "author"]   # the foot's maker link is no pick
            if [q["url"] for q in picks] != got:
                bad(f"picks: {len(got)} links, picks.v1.json has {len(picks)}")
            if not any(h.startswith("../../#pl=") for h in hrefs):
                bad("no link that opens the place on the map")
        d = p.meta.get("description", [""])[0]
        if len(d) > 300:
            bad(f"description {len(d)} characters")

    check(site / "index.html", base + "/")
    for m in man["places"]:
        f = site / "p" / m["slug"] / "index.html"
        check(f, f"{base}/p/{m['slug']}/", m["title"], PK["places"][m["key"]]["picks"])
        fails.extend(f"p/{m['slug']}/index.html: {x}" for x in foot_problems(f.read_text(), "../../", True))
    if man.get("data") != PK["atlas"]["sha256"]:
        fails.append(f"p/index.json: the pages were built from data {man.get('data')}, atlas-v4/picks.v1.json is of {PK['atlas']['sha256']}")
    idx = site / "p" / "index.html"
    if not idx.exists():
        fails.append("p/index.html: the list of every place is missing (build_pages.mjs writes it)")
    else:
        check(idx, base + "/p/", INDEX_TITLE)
        fails.extend(f"p/index.html: {x}" for x in foot_problems(idx.read_text(), "../", False) + index_problems(idx.read_text(), man, PK))
    go = (site / "p" / "go.js").read_text() if (site / "p" / "go.js").exists() else ""
    if "/(^|[?&])text(=|&|$)/.test(location.search)" not in go or "nogl" not in go:
        fails.append("p/go.js: does not keep a ?text visitor on the page, or lost the no-WebGL2 branch")
    for f in sorted((site / "og").glob("*.png")):
        if f.name not in images:
            fails.append(f"og/{f.name}: no page uses it")
    if launch:
        robots = (site / "robots.txt").read_text() if (site / "robots.txt").exists() else ""
        if base.rstrip("/").endswith(".invalid"):
            fails.append(f"the pages point at {base}: build_pages.mjs --site https://ADDRESS, then build_site.py --launch")
        if re.search(r"(?im)^\s*Disallow:\s*/(p/|og/)?\s*$", robots):
            fails.append("robots.txt keeps crawlers from / (or /p/, /og/): X and LinkedIn show no card")
        closed = noindex_places(site)
        if closed and not keep:
            fails.append(f"noindex is still on in {len(closed)} places (the first: {closed[0]}), so search engines skip the site: "
                         "build_site.py --launch without --keep-noindex opens it; for a preview pass --keep-noindex here too")
        if keep and "_headers" not in closed:
            fails.append("--keep-noindex: _headers has no X-Robots-Tag: noindex line, so this build is open to search engines")
    print(f"{pages} pages ({len(man['places'])} place pages, their index and home), {len(images)} card images: "
          + ("all tags, images and links in place" if not fails else f"{len(fails)} failures"))
    for x in fails[:30]:
        print("  FAIL " + x)
    if not launch and base.endswith(".invalid"):
        print(f"  note: the pages point at {base}, a placeholder (build_pages.mjs --site https://ADDRESS sets the real one)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
