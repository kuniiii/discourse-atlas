#!/usr/bin/env python3
"""Tests for the public build and its scan.   python3 -m unittest scripts/launch/test_public_build.py"""
import contextlib, hashlib, io, json, pathlib, re, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_site, scan, site_maps  # noqa: E402

FONTS = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk&display=swap">'
PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Discourse Atlas</title>
<link rel="preload" href="atlas.v1.json" as="fetch" crossorigin>
<link rel="preload" href="picks.v1.json" as="fetch" crossorigin>
{{FONTS}}
<style>
body { font-family: "Schibsted Grotesk"; }
</style>
</head>
<body>
<header>Discourse Atlas, made by <a href="https://peterkun.com" rel="author">Peter Kun</a></header>
<script>/*{{JS}}*/</script>
</body>
</html>
"""
JS_CLEAN = """(async function () {
const BUILD = {"worker":"","test":false,"data":"{{DATA}}"};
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
OLD_NAME = "AI " + "Discourse Atlas"   # in two pieces, so this file passes a search for it


def sha(data=DATA, n=16):
    """The hash every part records: of atlas.v1.json as fake_v4 writes it."""
    return hashlib.sha256(json.dumps(data).encode()).hexdigest()[:n]


def picks_text(data=DATA, pairs=()):
    fresh = {"fresh": {"pairs": [{"now": {"id": i}} for i in pairs]}} if pairs else {}
    return json.dumps({"version": "picks.v1", "atlas": {"version": "atlas.v1", "sha256": sha(data)}, **fresh})


def fake_v4(root, js=JS_CLEAN, data=DATA, body=""):
    """A built atlas-v4 folder whose page, picks and keys all name the data's hash. body: more markup for the page."""
    v4 = root / "v4"
    v4.mkdir()
    (v4 / "build.py").write_text(f"FONTS = {FONTS!r}\n")
    page = PAGE.replace("{{FONTS}}", FONTS).replace("/*{{JS}}*/", js.replace("{{DATA}}", sha(data, 12)))
    (v4 / "index.html").write_text(page.replace("</header>", "</header>" + body))
    (v4 / "atlas.v1.json").write_text(json.dumps(data))
    (v4 / "picks.v1.json").write_text(picks_text(data))
    (v4 / "keys.v1.json").write_text(json.dumps({"version": "keys.v1", "atlas": {"sha256": sha(data)}, "keys": ["hn:1"]}))
    return v4


def run(root, extra=(), v4=None, **kw):
    v4 = v4 or fake_v4(root, **kw)
    with mock.patch.object(build_site, "ROOT", root):   # a fake build sees only its own folder, never the repo's Method page
        code = build_site.main(["--v4", str(v4), "--out", str(root / "public-site"), "--review", str(root / "review"), *extra])
    f = root / "review" / "scan.json"
    return code, json.loads(f.read_text()) if f.exists() else None


def said(root, extra=(), v4=None, **kw):
    """run(), with what the build printed: (exit code, text)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code, _ = run(root, extra, v4, **kw)
    return code, out.getvalue()


METHOD = """<!doctype html>
<html lang="en">
<head>
<title>Atlas method</title>
<meta name="description" content="How the atlas is made.">
<meta name="robots" content="noindex">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk&display=swap">
<style>body { margin: 0; }</style>
</head>
<body><p>Fonts are served from this site.</p>{{MAKER}}{{TODO}}</body>
</html>
"""


MAKER = '<p>Made by <a href="https://peterkun.com" rel="author">Peter Kun</a> and his agent buddies</p>'


def fake_plugins(root, site="https://atlas.example", todo="", maker=MAKER, data=DATA):
    """What og.py and build_pages.mjs make, from the same data and picks as fake_v4's."""
    pl = root / "plugins"
    (pl / "p" / "a-place").mkdir(parents=True)
    picks = hashlib.sha256(picks_text(data).encode()).hexdigest()[:16]
    (pl / "p" / "index.json").write_text(json.dumps({"site": site, "data": sha(data), "picks": picks, "places": [{"slug": "a-place", "image": "c1.0123456789.png"}]}))
    (pl / "p" / "p.css").write_text("@font-face{src:url(../assets/fonts/schibsted.woff2)}\n@font-face{src:url(../assets/fonts/spline-mono.woff2)}\n")
    (pl / "p" / "a-place" / "index.html").write_text(f'<!doctype html><title>A place</title>\n<meta name="robots" content="noindex, nofollow">\n<link rel="canonical" href="{site}/p/a-place/">')
    (pl / "og").mkdir()
    for card in ("home.0123456789.png", "c1.0123456789.png"):
        (pl / "og" / card).write_bytes(b"\x89PNG")
    (pl / "og" / "index.json").write_text(json.dumps({"data": sha(data), "home": "home.0123456789.png", "c:1": "c1.0123456789.png"}))
    (pl / "method").mkdir()
    (pl / "method" / "index.html").write_text(METHOD.replace("{{MAKER}}", maker).replace("{{TODO}}", todo))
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
            self.assertIn("  Strict-Transport-Security: max-age=31536000\n", headers)
            self.assertIn("/og/*\n  Cache-Control: public, max-age=31536000, immutable\n", headers)
            for icon in ("favicon.svg", "favicon.ico", "apple-touch-icon.png"):
                self.assertTrue((site / icon).stat().st_size > 0, icon)
            self.assertIn('<link rel="apple-touch-icon" href="apple-touch-icon.png">', shell)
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
            pl = fake_plugins(root, site="https://discourse-atlas.invalid")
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
            self.assertFalse((site / "og" / "index.json").exists(), "the cards' index is a build input, it does not ship")
            fonts = re.findall(r"url\(\.\./(assets/fonts/[^)]+)\)", (site / "p" / "p.css").read_text())
            self.assertEqual(len(fonts), 2)
            for f in fonts:
                self.assertTrue((site / f).exists(), f)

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
            (pl / "p" / "a-place" / "index.html").write_text('<link rel="canonical" href="https://discourse-atlas.invalid/p/a-place/">')
            code, r = run(root, extra=["--launch", "--plugins", str(pl)])
            self.assertEqual(code, 1)
            self.assertTrue(any(".invalid" in x for x in r["launch_gate"]))

    def test_launch_fails_without_the_maker_link(self):
        with tempfile.TemporaryDirectory() as t:
            root = pathlib.Path(t)
            code, r = run(root, extra=["--launch", "--plugins", str(fake_plugins(root, maker="<p>Made by Peter Kun</p>"))])
            self.assertEqual(code, 1)
            self.assertEqual([x for x in r["launch_gate"] if "peterkun.com" in x][0].split(" ")[0], "method/index.html")


class TestStale(unittest.TestCase):
    """Parts made from other data stop the build before anything is copied, with the part and the command to run."""

    def stops(self, part, cmd, change, plugins=False, **kw):
        with tempfile.TemporaryDirectory() as t:
            root = pathlib.Path(t)
            v4 = fake_v4(root, **kw)
            pl = fake_plugins(root, data=kw.get("data", DATA)) if plugins else None
            change(v4, pl)
            code, text = said(root, ["--plugins", str(pl)] if pl else [], v4)
            self.assertEqual(code, 1, part)
            lines = [l for l in text.splitlines() if l.startswith("STALE: ")]
            self.assertEqual(len(lines), 1, text)
            self.assertIn(part, lines[0])
            self.assertTrue(lines[0].endswith("run " + cmd), lines[0])
            self.assertEqual(sorted(x.name for x in root.iterdir() if x.name.startswith(("public-site", "review"))), [], "something was copied")

    def test_page(self):
        other = lambda v4, pl: (v4 / "index.html").write_text((v4 / "index.html").read_text().replace(sha(n=12), "0" * 12))
        none = lambda v4, pl: (v4 / "index.html").write_text((v4 / "index.html").read_text().replace(',"data":"' + sha(n=12) + '"', ""))
        for change in (other, none):
            self.stops("index.html (the page)", "python3 atlas-v4/build.py", change)

    def test_picks_and_keys(self):
        self.stops("picks.v1.json", "node scripts/launch/build_picks.mjs",
                   lambda v4, pl: (v4 / "picks.v1.json").write_text(picks_text({**DATA, "meta": {"made": "before"}})))
        self.stops("keys.v1.json", ".venv/bin/python scripts/launch/build_keys.py",
                   lambda v4, pl: (v4 / "keys.v1.json").write_text(json.dumps({"version": "keys.v1", "keys": []})))

    def test_page_built_before_the_picks(self):
        rows = '<ol><li class="echo" data-dir="lag" data-now="A1" data-then="H1">a</li><li class="echo" hidden data-dir="echo" data-now="H2" data-then="V2">b</li></ol>'
        self.stops("index.html (the page) was built before picks.v1.json changed", "python3 atlas-v4/build.py",
                   lambda v4, pl: (v4 / "picks.v1.json").write_text(picks_text(pairs=["H2", "A1"])), body=rows)
        with tempfile.TemporaryDirectory() as t:   # the same pairs in the page's order: nothing is stale
            root = pathlib.Path(t)
            v4 = fake_v4(root, body=rows)
            (v4 / "picks.v1.json").write_text(picks_text(pairs=["A1", "H2", "A3"]))
            self.assertEqual(run(root, v4=v4)[0], 0)

    def test_cards_and_place_pages(self):
        def edit(name, **new):
            def change(v4, pl):
                d = json.loads((pl / name).read_text())
                (pl / name).write_text(json.dumps({**d, **new}))
            return change
        pages = "node scripts/launch/build_pages.mjs --site https://ADDRESS"
        self.stops("og/ (the share cards)", ".venv/bin/python scripts/launch/og.py", edit("og/index.json", data="0" * 16), plugins=True)
        self.stops("og/ (the share cards)", ".venv/bin/python scripts/launch/og.py", lambda v4, pl: (pl / "og" / "index.json").rename(pl / "og.json"), plugins=True)
        self.stops("p/ (the place pages) was made from data", pages, edit("p/index.json", data="0" * 16), plugins=True)
        self.stops("p/ (the place pages) was made from other picks", pages, edit("p/index.json", picks="0" * 16), plugins=True)
        self.stops("p/ (the place pages) names 1 share cards that are not in og/ (the first: c1.0123456789.png)", pages,
                   lambda v4, pl: (pl / "og" / "c1.0123456789.png").rename(pl / "og" / "c1.9876543210.png"), plugins=True)

    def test_method_page(self):
        cmd = ".venv/bin/python -I scripts/launch/build_method.py"
        counted = {**DATA, "meta": {"made": "test", "works": 1234}}
        facts = lambda d: (lambda v4, pl: (pl / "method" / "facts.json").write_text(json.dumps(d)))
        self.stops("method/ (the Method page) was made from data", cmd, facts({"data": "0" * 16, "facts": {"works": "1,234"}}), plugins=True, data=counted)
        self.stops("method/ (the Method page) counts 1,200 works, atlas.v1.json has 1,234", cmd, facts({"facts": {"works": "1,200"}}), plugins=True, data=counted)
        with tempfile.TemporaryDirectory() as t:   # the page's count is the data's, and facts.json does not ship
            root = pathlib.Path(t)
            pl = fake_plugins(root, data=counted)
            (pl / "method" / "facts.json").write_text(json.dumps({"data": sha(counted), "facts": {"works": "1,234"}}))
            self.assertEqual(run(root, ["--plugins", str(pl)], data=counted)[0], 0)
            self.assertFalse((root / "public-site" / "method" / "facts.json").exists())


class TestOldName(unittest.TestCase):
    def test_old_name_fails_the_build(self):
        for text in (OLD_NAME, "the " + OLD_NAME.upper() + " page", "https://" + OLD_NAME.lower().replace(" ", "-") + ".example/"):
            with tempfile.TemporaryDirectory() as t:
                root = pathlib.Path(t)
                code, out = said(root, body=f"<p>{text}</p>")
                self.assertEqual(code, 1, text)
                self.assertFalse((root / "public-site").exists())
                r = json.loads((root / "review" / "scan.json").read_text())
                self.assertEqual(r["summary"]["by_rule"], {"old-name": 1})
                line = [l for l in out.splitlines() if l.startswith("OLD NAME: ")][0]
                self.assertIn("PNG cards", line)

    def test_the_name_alone_passes(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(run(pathlib.Path(t), body="<p>Back to Discourse Atlas. About AI: the Discourse Atlas.</p>")[0], 0)


class TestPreviews(unittest.TestCase):
    """The text of an area's items beside its page (atlas-v4/build_area.py previews): a private map's only."""

    def setUp(self):
        self.B = build_site.importlib.util.spec_from_file_location("build_area", HERE.parents[1] / "atlas-v4" / "build_area.py")
        m = build_site.importlib.util.module_from_spec(self.B)
        self.B.loader.exec_module(m)
        self.m, self.tmp = m, tempfile.TemporaryDirectory()
        self.made, self.out = pathlib.Path(self.tmp.name) / "run", pathlib.Path(self.tmp.name) / "out"
        (self.made / "preview").mkdir(parents=True)
        self.D = {"items": {"id": [f"a:{k}" for k in range(50)]}}
        (self.made / "preview" / "one.json").write_text(json.dumps({"a:0": {"md": "x", "kind": "Commit", "meta": [["Project", 1]], "other": 1}, "gone:1": {"md": "y"}}))
        (self.made / "preview" / "two.json").write_text(json.dumps({"a:30": {"md": "line\n" * 20_000}}))

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, page, site=False):
        with contextlib.redirect_stdout(io.StringIO()):
            return self.m.previews({"page": page}, self.D, self.made, self.out, site)

    def test_the_public_site_refuses(self):
        for page, site in (({"preview": True, "private": True}, True), ({"preview": True}, False), ({"preview": "on"}, True), ({"preview": True, "private": False}, False)):
            with self.assertRaises(SystemExit):
                self.make(page, site)
            self.assertFalse((self.out / "preview").exists())

    def test_off_leaves_none_behind(self):
        (self.out / "preview").mkdir(parents=True)
        (self.out / "preview" / "0.json").write_text("{}")
        for page in ({"private": True}, {"private": True, "preview": False}, {}):
            self.assertIsNone(self.make(page))
            self.assertFalse((self.out / "preview").exists())

    def test_small_files_in_the_order_of_the_data(self):
        self.assertEqual(self.make({"preview": True, "private": True}), {"per": 24, "files": 3})
        files = {f.name: json.loads(f.read_text()) for f in (self.out / "preview").iterdir()}
        self.assertEqual({n: list(d) for n, d in files.items()}, {"0.json": ["a:0"], "1.json": ["a:30"], "2.json": []})
        self.assertEqual(files["0.json"]["a:0"], {"kind": "Commit", "md": "x", "meta": [["Project", "1"]]})
        self.assertLess(len(files["1.json"]["a:30"]["md"]), 60_200)
        self.assertIn("Only its first part", files["1.json"]["a:30"]["md"])

    def test_the_markdown_comes_out_as_text(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("no node")
        r = subprocess.run([node, str(HERE.parents[1] / "atlas-v4" / "checks" / "markdown.mjs")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class TestGraph(unittest.TestCase):
    """The page's copy of the graph (atlas-v4/graph_file.py)."""

    def setUp(self):
        s = build_site.importlib.util.spec_from_file_location("graph_file", HERE.parents[1] / "atlas-v4" / "graph_file.py")
        self.m = build_site.importlib.util.module_from_spec(s)
        s.loader.exec_module(self.m)
        self.D = {"items": {"id": ["a", "b", "c"]}, "vocab": [["coding agent", "coding agents"], ["sensemaking", ""]]}
        self.G = {"version": "graph.v1", "nodes": [
            {"id": "c:coding-agent", "kind": "concept", "name": "coding agents", "key": "coding agent", "n": 3},
            {"id": "e:once", "kind": "tool", "name": "Once", "n": 1},                  # in one work: left out
            {"id": "e:odd", "kind": "colour", "name": "Odd", "n": 9},                  # a kind the page does not know
            {"id": "e:claude-code", "kind": "tool", "name": "Claude Code", "also": ["claude-code"], "n": 2}],
            "mentions": {"a": [3, 0], "b": [2, 0, 1, 3], "gone": [0]},
            "edges": [{"a": 3, "b": 0, "kind": "together", "w": 0.5, "n": 2}, {"a": 0, "b": 3, "kind": "kind-of", "w": 1, "n": 0, "why": "b"}, {"a": 0, "b": 3, "kind": "odd", "w": 1, "n": 0}, {"a": 1, "b": 0, "kind": "together", "w": 1, "n": 1}],
            "refs": [["a", "b", "cites"], ["a", "gone", "links"], ["a", "a", "same"], ["b", "a", "unknown"]]}

    def test_what_the_page_gets(self):
        g = self.m.compact(self.G, self.D, "hash")
        self.assertEqual(g["nodes"]["id"], ["", "e:claude-code"])
        self.assertEqual(g["nodes"]["p"], [0, -1])
        self.assertEqual(g["nodes"]["also"], {"1": ["claude-code"]})
        self.assertEqual(g["m"], [[1, 0], [0, 1], 0])
        self.assertEqual(sorted(g["e"]), [[0, 1, 0, 50, 2], [0, 1, 3, 100, 0, 1]])
        self.assertEqual(g["r"], [[0, 1, 0]])
        self.assertEqual(g["data"], "hash")

    def test_no_person_or_project_in_public(self):
        for kind in ("person", "project"):
            self.G["nodes"][3]["kind"] = kind
            with self.assertRaises(SystemExit):
                self.m.compact(self.G, self.D, "hash")
        self.assertIn("e:claude-code", self.m.compact(self.G, self.D, "hash", public=False)["nodes"]["id"])   # a project, on a private map

    def test_the_sample_of_the_contract(self):
        G = json.loads((HERE.parents[1] / "docs" / "graph.sample.json").read_text())
        ids = [*G["mentions"], *(x for r in G["refs"] for x in r[:2] if x not in G["mentions"])]
        D = {"items": {"id": list(dict.fromkeys(ids))}, "vocab": [[n["key"], n["name"]] for n in G["nodes"] if n.get("key")]}
        g = self.m.compact(G, D, "hash")
        self.assertEqual(len(g["r"]), len(G["refs"]))
        self.assertTrue(g["e"])

    def test_the_site_carries_it_under_a_hashed_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            js = JS_CLEAN.replace('"test":false,', '"test":false,"graph":true,').replace("})();", "const g = () => fetch('graph.v1.json');\n})();")
            v4 = fake_v4(root, js)
            self.assertTrue(any("graph.v1.json" in x for x in build_site.stale_parts(v4)))    # on the page, but not there
            (v4 / "graph.v1.json").write_text(json.dumps({"version": "graph.v1", "data": sha(n=12)}))
            self.assertEqual(build_site.stale_parts(v4), [])
            stage = root / "stage"
            stage.mkdir()
            build_site.build(v4, stage)
            f = next((stage / "assets").glob("graph.v1.*.json"))
            self.assertIn(f"fetch('assets/{f.name}')", next((stage / "assets").glob("app.*.js")).read_text())
            self.assertTrue(scan.ALLOW_RE.match(f"assets/{f.name}"))


class TestScan(unittest.TestCase):
    def site(self, files):
        d = pathlib.Path(tempfile.mkdtemp())
        for name, text in files.items():
            (d / name).parent.mkdir(parents=True, exist_ok=True)
            (d / name).write_text(text)
        return d

    def rules(self, files, waivers=(), local=()):
        return [h["rule"] for h in scan.scan(self.site(files), list(waivers), list(local)) if not h["waived"]]

    def test_each_rule_fires(self):
        cases = {
            "old-name": "the " + OLD_NAME + " page", "dotclaude": "~/dotclaude/skills", "jev-key-path": "~/.config/jev/env",
            # the made-up key is written in two pieces so release_scan.py, which reads this file, finds no key in it
            "local-path": "/home/pk/Development", "key": "const k = 'sk-" + "ant-abcdefghijklmnopqrstuvwxyz'",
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
        hits = [h for h in scan.scan(self.site({"assets/atlas.v1.0123456789.json": prose}), [], []) if h["rule"] == "long-text"]
        self.assertEqual([h["where"] for h in hits], ["$.a"])

    def test_allowlist(self):
        self.assertEqual(self.rules({"index.html": "ok", "notes.md": "x"}), ["not-allowlisted"])
        self.assertEqual(self.rules({"assets/fonts/x-y.0123456789.woff2": ""}), [])

    def test_waiver_marks_but_keeps_the_hit(self):
        w = [{"rule": "bluesky", "context": "Discourse on Bluesky Across", "why": "a paper title"}]
        files = {"assets/atlas.v1.0123456789.json": '["Discourse on Bluesky Across Trump", "Bluesky posts"]'}
        hits = scan.scan(self.site(files), w, [])
        self.assertEqual(len(hits), 2)
        self.assertEqual(sorted(bool(h["waived"]) for h in hits), [False, True])

    def test_old_name_in_any_case(self):
        for text in (OLD_NAME, OLD_NAME.lower(), OLD_NAME.upper(), OLD_NAME.replace(" ", "-").lower(), OLD_NAME.replace(" ", "\n")):
            self.assertEqual(self.rules({"p/a-place/index.html": text}), ["old-name"], text)
        for text in ("Discourse Atlas", "the Discourse Atlas", "about AI. Discourse Atlas", "AI discourse, an atlas"):
            self.assertEqual(self.rules({"p/a-place/index.html": text}), [], text)

    def test_working_title(self):
        self.assertEqual(self.rules({"404.html": "<title>Atlas " + "v4</title>"}), ["working-title"])
        for text in ("atlas-v4/index.html", "Discourse Atlas", "Atlas v40"):   # a folder name in a path is not the title
            self.assertEqual(self.rules({"404.html": text}), [], text)


class TestLocalList(unittest.TestCase):
    """The organisations kept out of the data: named in a git ignored file, never in the scan or its report."""
    LOCAL = [(scan.LOCAL_RULE, "acme corp", re.I, "on the list")]

    def site(self, text):
        d = pathlib.Path(tempfile.mkdtemp())
        (d / "index.html").write_text(text)
        return d

    def test_a_hit_says_where_but_not_what(self):
        w = [{"rule": scan.LOCAL_RULE, "context": "ACME Corp", "why": "nobody can wave this through"}]
        hits = scan.scan(self.site("line one\na slide from ACME Corp, 2026"), w, self.LOCAL)
        self.assertEqual([(h["rule"], h["file"], h["line"], h["waived"]) for h in hits], [(scan.LOCAL_RULE, "index.html", 2, None)])
        self.assertNotIn("acme", json.dumps(hits).lower())
        self.assertEqual(scan.summary(hits)["failing"], 1)

    def test_no_list_no_rule(self):
        self.assertEqual(scan.scan(self.site("a slide from ACME Corp"), [], []), [])

    def test_the_list_is_read_from_the_checkout_or_its_main_checkout(self):
        with tempfile.TemporaryDirectory() as t:
            main, tree = pathlib.Path(t) / "main", pathlib.Path(t) / "tree"
            (main / "areas" / "one").mkdir(parents=True)
            tree.mkdir()
            rules, note = scan.local_rules(main)
            self.assertEqual(rules, [])
            self.assertIn("exclude_orgs.local.txt", note)
            self.assertNotIn("\n", note)
            (main / "areas" / "one" / "exclude_orgs.local.txt").write_text("# who\n\nacme corp\n(?:globex|initech)\n")
            rules, note = scan.local_rules(main)
            self.assertEqual((rules, note), ([(scan.LOCAL_RULE, "acme corp", re.I, rules[0][3]), (scan.LOCAL_RULE, "(?:globex|initech)", re.I, rules[0][3])], None))
            (tree / ".git").write_text(f"gitdir: {main}/.git/worktrees/tree\n")   # a worktree has no ignored files of its own
            self.assertEqual(scan.local_rules(tree), (rules, None))
            hits = scan.scan(self.site("Globex and INITECH"), [], rules)
            self.assertEqual([h["rule"] for h in hits], [scan.LOCAL_RULE] * 2)

    def test_a_broken_line_is_named_by_number(self):
        with tempfile.TemporaryDirectory() as t:
            (pathlib.Path(t) / "areas" / "one").mkdir(parents=True)
            (pathlib.Path(t) / "areas" / "one" / "exclude_orgs.local.txt").write_text("acme corp\n(globex\n")
            with self.assertRaises(SystemExit) as e:
                scan.local_rules(pathlib.Path(t))
            self.assertIn("line 2", str(e.exception))
            self.assertNotIn("globex", str(e.exception))



class TestMaps(unittest.TestCase):
    """The other maps of the site (site_maps.py): only listed, committed, public areas ever get in."""

    def folder(self, tmp, name="open", yaml="area: open\n", item=None):
        root = pathlib.Path(tmp)
        (root / "areas" / name).mkdir(parents=True)
        (root / "areas" / name / "area.yaml").write_text(yaml)
        (root / "runs" / name).mkdir(parents=True)
        (root / "runs" / name / "items.jsonl").write_text(json.dumps(item or {"id": "a:1", "url": "https://example.org/"}) + "\n")
        return root

    def guard(self, root, name="open", tracked=True):
        return site_maps.guard({"path": name, "area": name}, root / "areas", root / "runs", lambda f: tracked)

    def test_a_public_area_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.guard(self.folder(tmp))

    def test_a_private_area_is_refused(self):
        for yaml, item, tracked in (("page: {private: true}\n", None, True),                       # marked private
                                    ("area: open\n", None, False),                                 # not committed
                                    ("area: open\n", {"id": "chats:1", "url": ""}, True),           # a work with no public address
                                    ("area: open\n", {"id": "a:1", "url": "https://e.org/", "ref": "repo@1"}, True),
                                    ("area: open\n", {"id": "a:1", "url": "https://e.org/", "project": "x"}, True)):
            with tempfile.TemporaryDirectory() as tmp, self.assertRaises(site_maps.Refused):
                self.guard(self.folder(tmp, yaml=yaml, item=item), tracked=tracked)

    def test_previews_never_go_public(self):
        for yaml in ("page: {preview: on}\n", "page: {preview: 'on'}\n", "page: {preview: yes, private: false}\n"):
            with tempfile.TemporaryDirectory() as tmp, self.assertRaises(site_maps.Refused) as e:
                self.guard(self.folder(tmp, yaml=yaml))
            self.assertIn("preview", str(e.exception))
        with tempfile.TemporaryDirectory() as tmp:   # plainly off is no reason to refuse
            self.guard(self.folder(tmp, yaml="page: {preview: off}\n"))
        with tempfile.TemporaryDirectory() as tmp:   # and in the settings of this machine only
            root = self.folder(tmp)
            (root / "areas" / "open" / "area.local.yaml").write_text("page: {preview: on}\n")
            with self.assertRaises(site_maps.Refused):
                self.guard(root)
        with tempfile.TemporaryDirectory() as tmp:   # on a built site: the files, and a page with the tab
            stage = pathlib.Path(tmp)
            (stage / "hn" / "preview").mkdir(parents=True)
            self.assertTrue(any("previews" in x for x in site_maps.check(stage)))
            shutil.rmtree(stage / "hn" / "preview")
            self.assertFalse(any("previews" in x for x in site_maps.check(stage)))
            (stage / "hn" / "index.html").write_text('<button data-tab="preview">')
            self.assertTrue(any("previews" in x for x in site_maps.check(stage)))
        self.assertIsNone(scan.ALLOW_RE.match("hn/preview/0.json"))
        self.assertIsNone(scan.ALLOW_RE.match("preview/0.json"))

    def test_a_graph_names_no_person(self):
        for kinds, wrong in ((["concept", "org"], False), (["concept", "person"], True), (["project"], True)):
            with tempfile.TemporaryDirectory() as tmp:
                stage = pathlib.Path(tmp)
                (stage / "hn").mkdir()
                (stage / "hn" / "graph.v1.json").write_text(json.dumps({"kinds": kinds, "nodes": {"k": [len(kinds) - 1]}}))
                self.assertEqual(any("its graph names" in x for x in site_maps.check(stage)), wrong)

    def test_a_link_out_of_the_repository_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as away:
            root, other = self.folder(tmp), self.folder(away, "mine")
            for part in ("areas", "runs"):
                (root / part / "mine").symlink_to(other / part / "mine")
            with self.assertRaises(site_maps.Refused):
                self.guard(root, "mine")
            with self.assertRaises(site_maps.Refused):
                site_maps.guard({"path": "x", "area": "../x"}, root / "areas", root / "runs", lambda f: True)

    def test_an_unlisted_map_fails_the_site(self):
        with tempfile.TemporaryDirectory() as tmp:
            stage = pathlib.Path(tmp)
            rows = site_maps.maps()
            data = {"meta": {"works": 1}, "items": {"id": []}}
            for m in rows:
                (stage / m["path"]).mkdir(exist_ok=True)
                (stage / m["path"] / "index.html").write_text(site_maps.menu(rows, {r["path"]: 1 for r in rows}, m["path"]))
            self.assertEqual(site_maps.check(stage), [])
            (stage / "mine").mkdir()
            (stage / "mine" / "atlas.v1.json").write_text(json.dumps(data))
            self.assertTrue(any("does not list" in x for x in site_maps.check(stage)))
            shutil.rmtree(stage / "mine")
            (stage / rows[1]["path"] / "atlas.v1.json").write_text(json.dumps({"meta": {"page": {"private": True}}, "items": {"id": [], "ref": []}}))
            self.assertTrue(any("more than a public map" in x for x in site_maps.check(stage)))

    def test_the_menu_is_plain_links_that_work_at_any_depth(self):
        rows = site_maps.maps()
        n = {r["path"]: 1234 for r in rows}
        home, hn = site_maps.menu(rows, n, ""), site_maps.menu(rows, n, "hn")
        self.assertIn('<a href="./" aria-current="page">', home)
        self.assertIn('<a href="hn/">', home)
        self.assertIn('<a href="../">', hn)
        self.assertIn('<a href="../tools-for-thought/">', hn)
        self.assertNotIn("style=", home + hn)
        self.assertIn("1,234", home)

    def test_the_scan_knows_the_listed_maps_only(self):
        self.assertTrue(scan.ALLOW_RE.match("hn/atlas.v1.json"))
        self.assertIsNone(scan.ALLOW_RE.match("mine/atlas.v1.json"))


if __name__ == "__main__":
    unittest.main()
