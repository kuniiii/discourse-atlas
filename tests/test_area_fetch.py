"""The fetch stage (scripts/corpus/fetch_area.py) and the stages up to the text, on a made-up area and a stand-in for
the network: each runs in its own Python, since importing a fetcher into the test run is not allowed (conftest)."""
import json, os, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
AREA = """
area: made-up
title: Made up
window: {start: 2025-01-01, end: 2025-02-28}
fetch: {user_agent: "discourse-atlas-test/0"}
lenses: [posts, notes]
topic: {rule: words, include: [tram*, bus]}
sources:
  - {id: hn, kind: hn, lens: posts, label: Hacker News, min_points: 100, cap: 20}
  - {id: blog, kind: feed, lens: posts, feeds: [{name: Blog, url: "https://b.example/feed", pages: 3}, {name: Closed, url: "https://closed.example/feed"}]}
  - {id: mine, kind: frozen_jsonl, path: notes.jsonl, lens: notes, label: Notes, where: {keep: true}, topic: {rule: all}}
text: {fields: [title, text]}
"""
# the stand-in: answers by address, and a log of what was asked
FAKE = """
import json, sys, types, urllib.parse, runpy, os, socket
asked = []
def get(url, agent, **kw):
    assert "@" not in agent
    asked.append(url)
    u = urllib.parse.urlsplit(url)
    if u.path == "/robots.txt":
        if u.netloc.startswith("closed"):
            return b"User-agent: *\\nDisallow: /\\n"
        raise p.Refused(u.netloc + " answered 404 for it")
    if u.netloc == "hn.algolia.com":
        day = int(urllib.parse.parse_qs(u.query)["numericFilters"][0].split("created_at_i>=")[1].split(",")[0])
        import datetime
        d = datetime.datetime.fromtimestamp(day, datetime.timezone.utc)
        return json.dumps({"hits": [{"objectID": f"{d:%m%d}", "title": f"Tram number {d:%j}", "points": 150, "created_at": f"{d:%Y-%m-%d}T00:00:00Z"}]}).encode()
    if u.netloc == "conf.example":
        if u.path == "/list":
            return "".join(f'<li><a href="/p/{n}.html">Trams number {n}</a></li>' for n in range(9)).encode()
        if u.path == gone_one:
            raise p.Refused(u.netloc + " answered 404 for " + url)
        return f'<div><p class="abs"><p>{"Trams run. " * 30}</p></p></div>'.encode()
    if "paged=2" in url:
        return b"<rss><channel><item><title>Old bus</title><link>https://b.example/0</link><pubDate>Mon, 02 Dec 2024 08:00:00 +0000</pubDate></item></channel></rss>"
    return b"<rss><channel><item><title>A bus</title><link>https://b.example/1</link><pubDate>Mon, 03 Feb 2025 08:00:00 +0000</pubDate></item><item><title>A cat</title><link>https://b.example/2</link><pubDate>Mon, 03 Feb 2025 08:00:00 +0000</pubDate></item></channel></rss>"
p = types.ModuleType("polite")
gone_one = os.environ.get("GONE")
p.rule = lambda host: {"interval": 2.0}
p.Refused, p.Blocked, p.get = type("Refused", (RuntimeError,), {}), type("Blocked", (RuntimeError,), {}), get
sys.modules["polite"] = p
socket.getaddrinfo = lambda *a, **k: []
sys.argv = [sys.argv[1]]
sys.path.insert(0, os.path.dirname(sys.argv[0]))
runpy.run_path(sys.argv[0], run_name="__main__")
open(os.environ["ASKED"], "w").write(json.dumps(asked))
"""


def run(env, *cmd):
    r = subprocess.run([sys.executable, "-I", *cmd], env=env, capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-3000:]
    return r.stdout


def test_fetch_then_select(tmp_path):
    area, out = tmp_path / "area", tmp_path / "out"
    area.mkdir()
    (area / "area.yaml").write_text(AREA)
    notes = [{"id": "n1", "title": "A note with no address", "date": "2025-01-09", "ref": "folder/file.md", "project": "p1", "keep": True},
             {"id": "n2", "title": "Left", "date": "2025-01-09", "keep": False}]
    (area / "notes.jsonl").write_text("\n".join(json.dumps(n) for n in notes))
    env = {**os.environ, "DAP_AREA": "made-up", "DAP_AREA_DIR": str(area), "DAP_OUT": str(out), "ASKED": str(tmp_path / "asked.json")}
    fetch = ("-c", FAKE, str(ROOT / "scripts/corpus/fetch_area.py"))
    said = run(env, *fetch)
    asked = json.loads((tmp_path / "asked.json").read_text())
    assert sum("algolia" in u for u in asked) == 59                 # one per day of January and February 2025
    assert "Closed (closed by the host's robots.txt)" in said and not any(u == "https://closed.example/feed" for u in asked)
    assert [u for u in asked if "b.example/feed" in u] == ["https://b.example/feed", "https://b.example/feed?paged=2"]  # page 2 is before the window
    run(env, *fetch)                                               # a second run asks for nothing that is on disk
    assert json.loads((tmp_path / "asked.json").read_text()) == []
    for s in ("normalise", "select", "text"):
        run(env, str(ROOT / "scripts/corpus/stages.py"), s)
    items = [json.loads(l) for l in open(out / "items.jsonl")]
    c = json.loads((out / "counts.json").read_text())
    by = {}
    for r in items:
        by.setdefault(r["source"], []).append(r)
    assert len(by["hn"]) == 20 and {r["month"] for r in by["hn"]} == {"2025-01", "2025-02"}   # the cap, over both months
    assert c["caps"][0] == {"source": "hn", "of": 59, "kept": 20, "seed": "hn", "how": "a random sample, spread over the months in proportion"}
    assert [r["title"] for r in by["blog"]] == ["A bus"]            # the cat is off topic, the old bus outside the window
    note = by["mine"][0]
    assert note["url"] == "" and note["ref"] == "folder/file.md" and note["project"] == "p1"
    assert c["total"] == len(items) == 22 and c["lens"] == {"posts": 21, "notes": 1}


PAPERS = """
area: made-up
title: Made up
window: {start: 2025-01-01, end: 2025-12-31}
fetch: {user_agent: "discourse-atlas-test/0"}
lenses: [papers]
topic: {rule: all}
sources:
  - {id: conf, kind: proceedings, lens: papers, label: Conf 2025, list: "https://HOST/list", papers: "^/p/(.+).html$", abstract: abs, date: 2025-12, cap: 5}
text: {fields: [title, text]}
"""


def test_a_conference_is_drawn_from_its_list_before_it_is_fetched(tmp_path):
    area, out = tmp_path / "area", tmp_path / "out"
    area.mkdir()
    (area / "area.yaml").write_text(PAPERS.replace("HOST", "conf.example"))
    sys.path.insert(0, str(ROOT / "scripts/corpus"))
    import parse_area
    ids = parse_area.draw([str(n) for n in range(9)], 5, "conf")
    env = {**os.environ, "DAP_AREA": "made-up", "DAP_AREA_DIR": str(area), "DAP_OUT": str(out), "ASKED": str(tmp_path / "asked.json"),
           "GONE": f"/p/{ids[0]}.html"}
    fetch = ("-c", FAKE, str(ROOT / "scripts/corpus/fetch_area.py"))
    run(env, *fetch)
    asked = json.loads((tmp_path / "asked.json").read_text())
    assert [u for u in asked if "/p/" in u] == [f"https://conf.example/p/{i}.html" for i in ids]     # only the drawn ones
    run(env, *fetch)
    assert json.loads((tmp_path / "asked.json").read_text()) == []                                   # the missing one is not asked again
    for s in ("normalise", "select"):
        run(env, str(ROOT / "scripts/corpus/stages.py"), s)
    items = [json.loads(l) for l in open(out / "items.jsonl")]
    assert [r["id"] for r in items] == [f"conf:{i}" for i in ids[1:]] and items[0]["text"].startswith("Trams run.")
    assert items[0]["url"] == f"https://conf.example/p/{ids[1]}.html" and items[0]["title"] == f"Trams number {ids[1]}"
    assert json.loads((out / "counts.json").read_text())["caps"] == [
        {"source": "conf", "of": 9, "kept": 4, "seed": "conf", "how": "a random sample of the list, drawn before the papers were read"}]


def test_a_list_closed_to_robots_is_not_asked_for(tmp_path):
    area = tmp_path / "area"
    area.mkdir()
    (area / "area.yaml").write_text(PAPERS.replace("HOST", "closed.example"))
    env = {**os.environ, "DAP_AREA": "made-up", "DAP_AREA_DIR": str(area), "DAP_OUT": str(tmp_path / "out"), "ASKED": str(tmp_path / "asked.json")}
    r = subprocess.run([sys.executable, "-I", "-c", FAKE, str(ROOT / "scripts/corpus/fetch_area.py")], env=env, capture_output=True, text=True, cwd=ROOT)
    assert r.returncode != 0 and "robots.txt closes https://closed.example/list" in r.stderr
