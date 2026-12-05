#!/usr/bin/env python3
"""Checks the share pages of a public build (INTENT-AND-PLAN 3.5): every place page and the home page carry their own
title, description, canonical address, og and twitter tags; every card image is a 1200 x 630 PNG under 300 kB that
exists; a place page lists its picks as links and opens the place on the map. Every page type (the map, a place page,
the Method page, the 404 page) links the maker's name to the maker's site, with nothing after the address.

  python3 scripts/launch/check_pages.py [SITE_DIR] [--launch]   (default public-site/; exit 1 on a failure)

--launch also fails when the pages point at a .invalid address or robots.txt keeps a crawler from /, /p/ or /og/
(X and LinkedIn then show no card).
"""
import html.parser, json, pathlib, re, struct, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
NEED = ["og:type", "og:site_name", "og:title", "og:description", "og:url", "og:image", "og:image:width", "og:image:height",
        "og:image:alt", "twitter:card", "twitter:title", "twitter:description", "twitter:image"]
MAKER_SITE = "https://peterkun.com"   # where the maker's name links: stated here, not read from the build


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


def maker_links(p):
    """the links to the maker's site on a parsed page: marked rel="author", or pointing at that host"""
    return [a.get("href", "") for a in p.a
            if "author" in (a.get("rel") or "").split() or re.match(r"https?://(?:www\.)?peterkun\.com\b", a.get("href", ""))]


def maker_fault(links, most=1):
    """why these maker links are wrong, or None: one to `most` of them, each the bare address (no path, no query: no tracking)"""
    if not 1 <= len(links) <= most or any(h.rstrip("/") != MAKER_SITE for h in links):
        return f"the maker link: {links or 'none'} (expected {'one link' if most == 1 else f'one to {most} links'} to {MAKER_SITE}, nothing after the address)"
    return None


def png_size(b):
    assert b[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    return struct.unpack(">II", b[16:24])


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    launch = "--launch" in sys.argv[1:]
    site = pathlib.Path(args[0]) if args else ROOT / "public-site"
    PK = json.loads((ROOT / "atlas-v4" / "picks.v1.json").read_text())
    man = json.loads((site / "p" / "index.json").read_text())
    base = man["site"]
    fails, pages, images, seen_titles, made = [], 0, set(), set(), 0

    def check(path, url, want_title=None, picks=None):
        nonlocal pages, made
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
        mk = maker_links(p)   # the map names its maker in the corner of the map, a place page in its last line
        if maker_fault(mk):
            bad(maker_fault(mk))
        else:
            made += 1
        if picks is not None:
            hrefs = [a.get("href", "") for a in p.a]
            got = [h for h in hrefs if h.startswith("http") and h not in mk]
            if [q["url"] for q in picks] != got:
                bad(f"picks: {len(got)} links, picks.v1.json has {len(picks)}")
            if not any(h.startswith("../../#pl=") for h in hrefs):
                bad("no link that opens the place on the map")
        d = p.meta.get("description", [""])[0]
        if len(d) > 300:
            bad(f"description {len(d)} characters")

    check(site / "index.html", base + "/")
    for m in man["places"]:
        check(site / "p" / m["slug"] / "index.html", f"{base}/p/{m['slug']}/", m["title"], PK["places"][m["key"]]["picks"])
    # the other page types that name the maker, when the build has them: the Method page (at its top and at its foot,
    # never in one view) and the 404 page
    for rel, most in (("method/index.html", 2), ("404.html", 1)):
        if (site / rel).exists():
            p = Page()
            p.feed((site / rel).read_text())
            why = maker_fault(maker_links(p), most)
            if why:
                fails.append(f"{rel}: {why}")
            else:
                made += 1
    for f in sorted((site / "og").glob("*.png")):
        if f.name not in images:
            fails.append(f"og/{f.name}: no page uses it")
    if launch:
        robots = (site / "robots.txt").read_text() if (site / "robots.txt").exists() else ""
        if base.rstrip("/").endswith(".invalid"):
            fails.append(f"the pages point at {base}: build_pages.mjs --site https://ADDRESS, then build_site.py --launch")
        if re.search(r"(?im)^\s*Disallow:\s*/(p/|og/)?\s*$", robots):
            fails.append("robots.txt keeps crawlers from / (or /p/, /og/): X and LinkedIn show no card")
    print(f"{pages} pages ({len(man['places'])} places and home), {len(images)} card images: "
          + ("all tags, images and links in place" if not fails else f"{len(fails)} failures")
          + f"; the maker's name links to {MAKER_SITE} on {made} pages")
    for x in fails[:30]:
        print("  FAIL " + x)
    if not launch and base.endswith(".invalid"):
        print(f"  note: the pages point at {base}; the address is Peter's call (build_pages.mjs --site)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
