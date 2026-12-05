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
/* ======== src/data.js ======== */
const r = await fetch('atlas.v1.json', { cache: 'force-cache' });
const pk = fetch('picks.v1.json'), ky = () => fetch('keys.v1.json');
const METHOD_PAGE = '';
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


def run(root, **kw):
    v4 = fake_v4(root, **kw)
    code = build_site.main(["--v4", str(v4), "--out", str(root / "public-site"), "--review", str(root / "review")])
    return code, json.loads((root / "review" / "scan.json").read_text())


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
