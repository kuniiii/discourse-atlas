"""What an area's page says (atlas-v4/area_words.py, build_area.py), and the text its Hacker News stories are placed by
(scripts/corpus/stages.py, area.yaml text.hn_text)."""
import json, os, pathlib, subprocess, sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if not (ROOT / "atlas-v4" / "build_area.py").exists():
    pytest.skip("a narrow export: no map page", allow_module_level=True)
sys.path.insert(0, str(ROOT / "atlas-v4"))
import area_words  # noqa: E402
import build_area  # noqa: E402

DATA = {"lenses": ["papers", "stories"], "lens_n": [2, 2], "streams": ["papers", "stories"], "sources": ["A Journal", "Hacker News"],
        "series": [{"stream": 0}, {"stream": 1}], "url_prefixes": ["https://"], "items": {"p": [0] * 4, "u": ["x"] * 4},
        "vocab": [["reinforcement learning", ""], ["bus lane", "bus lanes"], ["cars", ""]], "terms": [[0, 0, 0, 90, 1, 1, 1, 0], [1, 0, 0, 40, 1, 1, 1, 0], [2, 0, 0, 99, 1, 1, 1, 1]],
        "meta": {"months": ["2025-01"]}, "currents": []}
AREA = {"area": "x", "sides": {"research": {"lenses": ["papers"]}, "builders": {"lenses": ["stories"]}},
        "page": {"words": {"lenses": {"stories": {"head": "Hacker News", "one": "Hacker News story", "many": "Hacker News stories"}},
                           "sides": {"research": {"name": "Journals"}, "builders": {"name": "Hacker News"}}}}}


def test_words_of_an_area():
    p = area_words.page_area(AREA, DATA)
    assert p["sample"] == "bus lanes"                                     # its own biggest phrase that fits the key
    assert [s["what"] for s in p["sides"]] == ["papers", "stories"]       # "Hacker News 4,696 stories", not "Hacker News" twice
    assert p["rising"] is True and p["strong"] == 0.8
    for word in (False, "off"):                                           # YAML reads a bare `off` as false
        assert area_words.page_area({**AREA, "page": {**AREA["page"], "rising": word}}, DATA)["rising"] is False
    hn = area_words.page_area({**AREA, "text": {"fields": ["title"], "hn_text": True}}, DATA)["about"]["read"]
    assert "title, text and first comments and turn them" in hn


def test_the_words_go_by_what_the_vectors_were_made_from(tmp_path):
    """Comments fetched after the vectors were made are in no vector, and the page does not say they are."""
    import hashlib
    import numpy as np
    raw, work = tmp_path / "raw", tmp_path / "work"
    raw.mkdir(), (work / "emb-cache").mkdir(parents=True)
    text = {f"hn:{k}": f"Story {k}" for k in range(4)}
    sha = lambda t: hashlib.sha256(t.encode()).hexdigest()

    def embed(texts, kept):                                    # what the embed stage leaves: its cache by hash, and the rows
        V = np.eye(8, dtype=np.float32)[[kept.index(t) for t in texts.values()]]
        np.save(work / "emb-gemma.npy", V), np.save(work / "emb-cache" / "a.npy", np.eye(8, dtype=np.float32)[:len(kept)])
        (work / "emb-cache" / "a.json").write_text(json.dumps([sha(t) for t in kept]))
        (work / "emb-gemma.ids.json").write_text(json.dumps(list(texts)))

    def write(texts):                                          # the text stage
        (work / "text.jsonl").write_text("".join(json.dumps({"id": i, "text": t, "sha256": sha(t)}) + "\n" for i, t in texts.items()))
    cfg = lambda: build_area.hn_texts({"text": {"fields": ["title"], "hn_text": True}}, tmp_path)["text"]["hn_text"]
    write(text), embed(text, list(text.values()))
    assert cfg() is False                                      # nothing fetched
    (raw / "hn-text.jsonl").write_text("".join(json.dumps({"id": i, "self": "", "comments": [f"A comment on {i}"]}) + "\n" for i in list(text)[:3]))
    assert cfg() is False                                      # fetched, and in no vector yet
    more = {i: t + (f". A comment on {i}" if i != "hn:3" else "") for i, t in text.items()}
    write(more)
    assert cfg() is False                                      # in the texts, and still in no vector
    embed(more, [*text.values(), *list(more.values())[:3]])
    assert cfg() == {"with": 3, "of": 4}
    read = area_words.page_area({**AREA, "text": {"fields": ["title"], "hn_text": cfg()}}, DATA)["about"]["read"]
    assert "title (for 3 of the 4 Hacker News stories also the text and first comments) and turn them" in read


def test_the_rising_places_are_the_servers(tmp_path):
    """The page lists what the MCP server calls rising, and nothing it calls too close to call."""
    import rising
    # one source, 50 works a month for a year; what grows in the last three months, and what grows a little
    new, items, where = {"Trams": 8, "Bridges": 4, "The rest": 38}, [], []
    for m in range(1, 13):
        late = m > 9
        for name, n in (new if late else {"Trams": 2, "Bridges": 2, "The rest": 46}).items():
            for k in range(n):
                i = f"w{len(items)}"
                items.append({"id": i, "lens": "stories", "source": "hn", "source_label": "Hacker News", "date": f"2026-{m:02d}-28", "month": f"2026-{m:02d}", "title": i, "text": "", "url": ""})
                where.append({"id": i, "region": 0, "cluster": list(new).index(name)})
    (tmp_path / "items.jsonl").write_text("".join(json.dumps(r) + "\n" for r in items))
    (tmp_path / "map.json").write_text(json.dumps({"items": where, "clusters": [{"level": "cluster", "id": i, "name": x} for i, x in enumerate(new)]}))
    a = rising.A.Area("made-up", str(tmp_path), config={})
    d = rising.rising(a)
    assert [p["place"] for p in d["places"]] == [0] and d["rule"]["BEFORE"] == 9
    t = {g["name"]: rising.M.moves(a, a.cluster == i)[0] for (_, i), g in a.groups.items()}
    assert 1.5 < t["Bridges"].z < rising.M.SURE and "too close to call" in rising.M.move_words(a, t["Bridges"])
    p = d["places"][0]
    assert (p["n"], p["N"], p["b"], p["B"]) == (24, 150, 18, 450) and p["whole"] and len(p["ids"]) == 24
    assert p["months"]["from"] == "2026-03" and len(p["months"]["rise"]) == 10 and p["months"]["rise"][-1] == 4


def test_only_named_themes_are_on_the_page(tmp_path):
    (tmp_path / "currents.json").write_text(json.dumps({"communities": [{"id": 0}, {"id": 1, "name": "Buses and their lanes"}]}))
    D = {"meta": {"area": {"names_by": "labels/names.json"}}, "currents": [{"id": 0, "name": "Claude, code, Mythos"}, {"id": 1, "name": "Buses and their lanes"}]}
    build_area.named_themes(D, tmp_path)
    assert D["currents"] == [{"id": 0, "name": "Buses and their lanes"}]


def test_the_makers_own_lines_leave_an_areas_script():
    js = "".join((ROOT / "atlas-v4" / "src" / f"{m}.js").read_text() for m in ("panel", "cards", "main", "entry", "share"))
    assert "peterkun.com" in js and js.count("/*{maker*/") == js.count("/*maker}*/")
    left = build_area.MAKER.sub("", js)
    assert "peterkun" not in left and "kuniiii" not in left and "CODE_PAGE" not in left


YAML = """
area: made-up
window: {start: 2025-01-01, end: 2025-02-28}
lenses: [stories]
sources: [{id: hn, kind: frozen_jsonl, path: hn.jsonl, lens: stories, label: Hacker News}]
text: {fields: [title], hn_text: true, max_chars: 120, explain: {"=Fable": the model}}
embed: {kind: gemma}
phrases: {kind: ngrams, max_words: 1, min_items: 1, max_share: 1}
"""


def test_a_storys_comments_place_it_and_are_nowhere_else(tmp_path):
    area, out = tmp_path / "area", tmp_path / "out"
    area.mkdir()
    (area / "area.yaml").write_text(YAML)
    (area / "hn.jsonl").write_text("".join(json.dumps({"id": i, "title": t, "date": "2025-01-05"}) + "\n" for i, t in
                                           [("1", "Ask about trams"), ("2", "Bridges"), ("3", "Not fetched")]))
    env = {**os.environ, "DAP_AREA": "made-up", "DAP_AREA_DIR": str(area), "DAP_OUT": str(out)}

    def run(*stages):
        for s in stages:
            r = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "corpus" / "stages.py"), s], env=env, capture_output=True, text=True, cwd=ROOT)
            assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-3000:]
        return r.stdout
    assert "titles alone" in run("normalise", "select", "text")
    said = [{"id": "hn:1", "self": "Which towns run them?", "comments": ["Zanzibar Fable", "x" * 300]}, {"id": "hn:2", "self": "", "comments": ["Wobbly"]}]
    (out / "raw").mkdir(exist_ok=True)
    (out / "raw" / "hn-text.jsonl").write_text("".join(json.dumps(x) + "\n" for x in said))
    assert "2 of 3" in run("text")
    T = {t["id"]: t["text"] for t in map(json.loads, open(out / "work" / "text.jsonl"))}
    assert T["hn:1"].startswith("Ask about trams. Which towns run them?. Zanzibar Fable. xxx") and len(T["hn:1"]) == 120   # a word explained only where the story itself has it
    assert T["hn:2"] == "Bridges. Wobbly" and T["hn:3"] == "Not fetched"
    run("phrases")
    keys = {p["key"] for p in json.load(open(out / "phrases.json"))["phrases"]}
    assert {"trams", "towns", "bridges"} <= keys and not keys & {"zanzibar", "wobbly"}
    for f in ("items.jsonl", "phrases.json", "item_phrases.json", "counts.json"):
        assert "anzibar" not in (out / f).read_text() and "obbly" not in (out / f).read_text(), f
