#!/usr/bin/env python3
"""Tests for the public build and its scan.   python3 -m unittest scripts/launch/test_public_build.py"""
import json, pathlib, re, sys, tempfile, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_site, scan  # noqa: E402

FONTS = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk&display=swap">'
PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Atlas v4</title>
<link rel="preload" href="atlas.v1.json" as="fetch" crossorigin>
<link rel="preload" href="picks.v1.json" as="fetch" crossorigin>
{{FONTS}}
<style>
body { font-family: "Schibsted Grotesk"; }
</style>
</head>
<body>
<header>AI Discourse Atlas</header>
<script>/*{{JS}}*/</script>
</body>
</html>
"""
JS_CLEAN = """(async function () {
const BUILD = {"worker":"","test":false};
/* ======== src/data.js ======== */
const r = await fetch('atlas.v1.json', { cache: 'force-cache' });
const pk = fetch('picks.v1.json'), ky = () => fetch('keys.v1.json');
const METHOD_PAGE = '';
const PLACE_PAGES = true;
/* ======== src/panel.js ======== */
const LINK = 'https://arxiv.org/abs/2401.00001';
})();
"""
DATA = {"version": "atlas.v1", "meta": {"made": "test"}, "packed": "QUJD" * 200, "items": {"t": ["A paper title"]}}


def fake_v4(root, js=JS_CLEAN, data=DATA):
    v4 = root / "v4"
    v4.mkdir()
    (v4 / "build.py").write_text(f"FONTS = {FONTS!r}\n")
    (v4 / "index.html").write_text(PAGE.replace("{{FONTS}}", FONTS).replace("/*{{JS}}*/", js))
    (v4 / "atlas.v1.json").write_text(json.dumps(data))
    (v4 / "picks.v1.json").write_text(json.dumps({"version": "picks.v1"}))
    (v4 / "keys.v1.json").write_text(json.dumps({"version": "keys.v1", "keys": ["hn:1"]}))
    return v4


def run(root, extra=(), **kw):
    v4 = fake_v4(root, **kw)
    code = build_site.main(["--v4", str(v4), "--out", str(root / "public-site"), "--review", str(root / "review"), *extra])
    f = root / "review" / "scan.json"
    return code, json.loads(f.read_text()) if f.exists() else None


METHOD = """<!doctype html>
<html lang="en">
<head>
<title>Atlas method</title>
<meta name="description" content="How the atlas is made.">
<meta name="robots" content="noindex">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk&display=swap">
<style>body { margin: 0; }</style>
</head>
<body><p>Fonts are served from this site.</p>{{TODO}}</body>
</html>
"""


def fake_plugins(root, site="https://atlas.example", todo=""):
    pl = root / "plugins"
    (pl / "p" / "a-place").mkdir(parents=True)
    (pl / "p" / "index.json").write_text(json.dumps({"site": site, "places": []}))
    (pl / "p" / "a-place" / "index.html").write_text(f'<!doctype html><title>A place</title>\n<meta name="robots" content="noindex, nofollow">\n<link rel="canonical" href="{site}/p/a-place/">')
    (pl / "og").mkdir()
    (pl / "og" / "home.0123456789.png").write_bytes(b"\x89PNG")
    (pl / "method").mkdir()
    (pl / "method" / "index.html").write_text(METHOD.replace("{{TODO}}", todo))
    (pl / "_redirects").write_text("/p/r1/ /p/a-place/ 301\n")
    (pl / "home-head.html").write_text(f'<meta property="og:image" content="{site}/og/home.0123456789.png">\n')
    return pl


class TestBuild(unittest.TestCase):
    def test_clean_build_passes_and_is_self_contained(self):
        with tempfile.TemporaryDirectory() as t:
            root = pathlib.Path(t)
            code, r = run(root)
            self.assertEqual(code, 0, r["summary"])
            site = root / "public-site"
            self.assertTrue(site.is_dir())
            self.assertFalse((root / "public-site.rejected").exists())
            shell = (site / "index.html").read_text()
            self.assertNotIn("<style>", shell)
            self.assertNotIn("<script>", shell)
            self.assertNotIn("googleapis", shell)
            self.assertIn('<meta name="robots" content="noindex, nofollow">', shell)
            self.assertIn("Content-Security-Policy", shell)
            self.assertEqual(shell.count("</head>"), 1)
            js = next(site.glob("assets/app.*.js")).read_text()
            data = next(site.glob("assets/atlas.v1.*.json")).name
            self.assertIn(f"fetch('assets/{data}'", js)
            self.assertIn(re.search(r'src="(assets/app\.[0-9a-f]{10}\.js)"', shell).group(1), shell)
            self.assertIn("Disallow: /", (site / "robots.txt").read_text())
            headers = (site / "_headers").read_text()
            self.assertIn("X-Robots-Tag: noindex", headers)
            self.assertIn("immutable", headers)
            css = next(site.glob("assets/app.*.css")).read_text()
            for m in re.findall(r"url\((fonts/[^)]+)\)", css):
                self.assertTrue((site / "assets" / m).exists(), m)
            self.assertTrue(list(site.glob("licences/*-OFL.txt")))
            self.assertIn("Public build review", (root / "review" / "index.html").read_text())

    def test_hashes_follow_content(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            run(pathlib.Path(a))
            run(pathlib.Path(b), data={**DATA, "meta": {"made": "other"}})
            na = next((pathlib.Path(a) / "public-site/assets").glob("atlas.v1.*.json")).name
            nb = next((pathlib.Path(b) / "public-site/assets").glob("atlas.v1.*.json")).name
            self.assertNotEqual(na, nb)

    def test_dirty_build_fails_and_names_the_module(self):
        js = JS_CLEAN.replace("const LINK", "const W = 'https://canon-jev.example.workers.dev'; const T = 'https://box.tail1234.ts.net:8443/x/';\nconst LINK")
        with tempfile.TemporaryDirectory() as t:
            root = pathlib.Path(t)
            code, r = run(root, js=js)
            self.assertEqual(code, 1)
            self.assertFalse((root / "public-site").exists())
            self.assertTrue((root / "public-site.rejected").is_dir())
            rules = {h["rule"]: h for h in r["hits"]}
            self.assertEqual(rules["workers.dev"]["where"], "src/panel.js:1")
            self.assertEqual(r["summary"]["by_rule"]["tailnet"], 1, "one hit per address, not one per pattern piece")

    def test_rewrite_must_match_once(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(AssertionError):
                run(pathlib.Path(t), js=JS_CLEAN.replace("fetch('atlas.v1.json'", "fetch('data.json'"))


class TestLaunch(unittest.TestCase):
    """--launch: the build for the real address. Draft builds keep noindex and Disallow."""

    def test_draft_without_place_pages_copies_map_links(self):
        with tempfile.TemporaryDirectory() as t:
            code, _ = run(pathlib.Path(t))
            self.assertEqual(code, 0)
            js = next((pathlib.Path(t) / "public-site").glob("assets/app.*.js")).read_text()
            self.assertIn("const PLACE_PAGES = false;", js)
            self.assertNotIn('"public":true', js)

    def test_launch_needs_parts_and_a_real_address(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(run(pathlib.Path(t), extra=["--launch"])[0], 1)
        with tempfile.TemporaryDirectory() as t:
            root = pathlib.Path(t)
            pl = fake_plugins(root, site="https://ai-discourse-atlas.invalid")
            self.assertEqual(run(root, extra=["--launch", "--plugins", str(pl)])[0], 1)

    def test_launch_build_lets_card_crawlers_in(self):
        with tempfile.TemporaryDirectory() as t:
            root = pathlib.Path(t)
            pl = fake_plugins(root)
            code, r = run(root, extra=["--launch", "--plugins", str(pl)])
            self.assertEqual(code, 0, r and r["launch_gate"])
            site = root / "public-site"
            robots = (site / "robots.txt").read_text()
            self.assertNotIn("Disallow: /", robots)
            for bot in ("Twitterbot", "LinkedInBot", "facebookexternalhit"):
                self.assertIn(bot, robots)
            self.assertNotIn('name="robots"', (site / "index.html").read_text())
            self.assertNotIn('name="robots"', (site / "p" / "a-place" / "index.html").read_text())
            self.assertNotIn("X-Robots-Tag", (site / "_headers").read_text())
            self.assertNotIn("interest-cohort", (site / "_headers").read_text())
            self.assertIn('"public":true', next(site.glob("assets/app.*.js")).read_text())
            m = (site / "method" / "index.html").read_text()
            self.assertIn('<meta property="og:url" content="https://atlas.example/method/">', m)
            self.assertIn('og:image" content="https://atlas.example/og/home.0123456789.png"', m)
            self.assertNotIn("googleapis", m)

    def test_launch_keep_noindex(self):
        with tempfile.TemporaryDirectory() as t:
            root = pathlib.Path(t)
            code, _ = run(root, extra=["--launch", "--keep-noindex", "--plugins", str(fake_plugins(root))])
            self.assertEqual(code, 0)
            self.assertIn("X-Robots-Tag: noindex", (root / "public-site" / "_headers").read_text())
            self.assertNotIn("Disallow: /", (root / "public-site" / "robots.txt").read_text())

    def test_launch_fails_on_a_placeholder_or_invalid_address(self):
        with tempfile.TemporaryDirectory() as t:
            root = pathlib.Path(t)
            code, r = run(root, extra=["--launch", "--plugins", str(fake_plugins(root, todo='<span class="todo">Peter decides</span>'))])
            self.assertEqual(code, 1)
            self.assertTrue(any("placeholder" in x for x in r["launch_gate"]))
        with tempfile.TemporaryDirectory() as t:
            root = pathlib.Path(t)
            pl = fake_plugins(root)
            (pl / "p" / "a-place" / "index.html").write_text('<link rel="canonical" href="https://ai-discourse-atlas.invalid/p/a-place/">')
            code, r = run(root, extra=["--launch", "--plugins", str(pl)])
            self.assertEqual(code, 1)
            self.assertTrue(any(".invalid" in x for x in r["launch_gate"]))


class TestScan(unittest.TestCase):
    def site(self, files):
        d = pathlib.Path(tempfile.mkdtemp())
        for name, text in files.items():
            (d / name).parent.mkdir(parents=True, exist_ok=True)
            (d / name).write_text(text)
        return d

    def rules(self, files, waivers=()):
        return [h["rule"] for h in scan.scan(self.site(files), list(waivers)) if not h["waived"]]

    def test_each_rule_fires(self):
        cases = {
            "employer": "a EMPLOYER_REDACTED slide", "dotclaude": "~/dotclaude/skills", "jev-key-path": "~/.config/jev/env",
            "local-path": "/home/pk/Development", "key": "const k = 'sk-ant-abcdefghijklmnopqrstuvwxyz'",
            "bluesky": "my bsky.app post", "google-fonts": "fonts.gstatic.com",
        }
        for rule, text in cases.items():
            self.assertIn(rule, self.rules({"assets/app.0123456789.js": text}), rule)

    def test_requests_to_other_hosts(self):
        self.assertIn("third-party-request", self.rules({"index.html": '<script src="https://cdn.example.com/x.js"></script>'}))
        self.assertIn("third-party-request", self.rules({"assets/app.0123456789.css": "a{background:url(https://x.example/a.png)}"}))
        self.assertIn("third-party-request", self.rules({"assets/app.0123456789.js": "fetch('https://api.example.com/q')"}))
        # an outbound link a visitor clicks is not a request
        self.assertEqual(self.rules({"index.html": '<a href="https://arxiv.org/abs/1">paper</a>'}), [])
        # nor is the maker line's link to the maker's site, on any page type
        maker = '<a href="https://peterkun.com" target="_blank" rel="noopener author">Peter Kun</a>'
        self.assertEqual(self.rules({"index.html": maker, "404.html": maker, "method/index.html": maker, "p/a-place/index.html": maker}), [])

    def test_font_file_names_are_not_keys(self):
        self.assertEqual(self.rules({"assets/app.0123456789.css": "src:url(fonts/schibsted-grotesk-latin-ext-wght-normal.ee9eeb232c.woff2)"}), [])

    def test_long_text_but_not_packed_numbers(self):
        prose = json.dumps({"a": "word " * 80, "b": "QUJD" * 200, "c": "015SE94d-_" * 40})
        hits = [h for h in scan.scan(self.site({"assets/atlas.v1.0123456789.json": prose}), []) if h["rule"] == "long-text"]
        self.assertEqual([h["where"] for h in hits], ["$.a"])

    def test_allowlist(self):
        self.assertEqual(self.rules({"index.html": "ok", "notes.md": "x"}), ["not-allowlisted"])
        self.assertEqual(self.rules({"assets/fonts/x-y.0123456789.woff2": ""}), [])

    def test_waiver_marks_but_keeps_the_hit(self):
        w = [{"rule": "bluesky", "context": "Discourse on Bluesky Across", "why": "a paper title"}]
        files = {"assets/atlas.v1.0123456789.json": '["Discourse on Bluesky Across Trump", "Bluesky posts"]'}
        hits = scan.scan(self.site(files), w)
        self.assertEqual(len(hits), 2)
        self.assertEqual(sorted(bool(h["waived"]) for h in hits), [False, True])


if __name__ == "__main__":
    unittest.main()
