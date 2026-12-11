"""The graph of a map (docs/GRAPH.md): the names it finds, the nodes it joins, what goes together, who points to whom."""
import gzip
import json
import os

import pytest

import graph
import graph_names
import graph_refs

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def names(text):
    things = graph_names.load()[0]
    return {things[i]["name"] for i, _, _ in graph_names.find("", text)}


# ---------------- names ----------------
@pytest.mark.parametrize("text, want", [
    ("Porting 100k lines from TypeScript to Rust using Claude Code in a month", {"TypeScript", "Rust", "Claude Code"}),
    ("claude-code, Claude code and Claude Code", {"Claude Code"}),
    ("GPT-4o, GPT 4o and GPT4o", {"GPT-4o"}),
    ("Postgres is PostgreSQL", {"Postgres"}),
    ("Cursor, the editor with an AI agent", {"Cursor"}),
    ("Pointing at small targets with a mouse Cursor", set()),
    ("The notion of a tool", set()), ("A Notion of Place", set()), ("Notes in Notion and Obsidian", {"Notion", "Obsidian"}),
    ("Rewriting it in Go, then in Rust", {"Golang", "Rust"}), ("Go to the source", set()),
    ("A C++ compiler and C# bindings", {"C++", "C#"}),
    ("Taylor Swift sues", set()), ("Swift 6 and SwiftUI", {"Swift", "SwiftUI"}),
    ("Claude Shannon's theory", set()), ("The Amazon rainforest", set()), ("Amazon Bedrock", {"Amazon Bedrock"}),
    ("Meta-analysis of 40 studies", set()), ("Meta lays off 10%", {"Meta"}),
    ("ReAct agents", {"ReAct prompting"}), ("a React app", {"React"}),
    ("ICE agents raid a warehouse", {"ICE"}), ("ICE cars are cheaper than EVs", set()),
    ("see https://openai.com/blog", set()),
    ("Meta Segment Anything Model 3", {"Meta", "SAM"}), ("A Tesla Model 3 in Utah", {"Model 3"}),
    ("Stochastic Convex Optimization", set()), ("An Affinity Tree for Public Discourse", set()), ("Perplexity and Intelligence of a language model", set()),
    ("Kimi Linear attention", {"Kimi"}), ("It reads Slack and Linear", {"Slack", "Linear app"}), ("Poetry Therapy", set()), ("Unstructured Data", set()),
    ("ChatGPT, Perplexity and Gemini", {"ChatGPT", "Perplexity", "Gemini"}), ("Johns Hopkins and Princeton University", {"Johns Hopkins", "Princeton"}),
    ("Eleven Labs and ElevenLabs", {"ElevenLabs"}), ("Mistral AI's models and Mistral's model", {"Mistral AI"}), ("Google Antigravity", {"Antigravity"}),
    ("DeepSeek R1 and R1 from DeepSeek", {"DeepSeek-R1", "DeepSeek"}), ("Apple Silicon in the EU", {"Apple Silicon", "European Union"}),
])
def test_names(text, want):
    assert names(text) == want


def test_every_name_has_a_kind_and_a_stable_id():
    things, _, _ = graph_names.load()
    assert len(things) > 1500
    assert all(t["kind"] in graph_names.KINDS for t in things.values())
    assert len({t["id"] for t in things.values()}) == len(things)
    assert graph_names.slug("C++") != graph_names.slug("C#")


# ---------------- a small map ----------------
def small(tmp_path):
    items, ip = [], {}
    for k in range(60):
        pair = k % 3 == 0
        items.append({"id": f"a:{k}", "key": f"a:{k}", "lens": "posts", "date": "2026-01", "month": "2026-01", "url": f"https://example.org/post/{k}", "title": f"Post {chr(97 + k // 26)}{chr(97 + k % 26)} {'on Obsidian' if pair else 'of the garden'}",
                      "text": (f"Linked notes in vault {chr(97 + k // 26)}{chr(97 + k % 26)}. " if pair else f"Something else, about gardens and {chr(97 + k // 26)}{chr(97 + k % 26)}. ") + ("Our sponsor is Cloudflare, the best of all sponsors." if k < 10 else "")})
        ip[f"a:{k}"] = ["linked note", "note"] if pair else ["garden"]
    items[1]["text"] += " See https://example.org/post/7/ for more."
    items.append({"id": "n:1", "key": "n:1", "lens": "news", "date": "2026-02", "month": "2026-02", "url": "https://news.ycombinator.com/item?id=1", "ext_url": "https://www.example.org/post/7", "title": "Somebody's post about gardens", "text": ""})
    ph = [{"key": k, "display": k + "s", "type": "topic", "keep": True, "df": n} for k, n in (("linked note", 20), ("note", 20), ("garden", 40))]
    for name, v in (("phrases.json", {"phrases": ph}), ("item_phrases.json", ip)):
        (tmp_path / name).write_text(json.dumps(v))
    (tmp_path / "items.jsonl").write_text("".join(json.dumps(r) + "\n" for r in items))
    return items


def test_a_small_graph(tmp_path):
    items = small(tmp_path)
    g = graph.build(items, str(tmp_path))
    by = {n["name"]: k for k, n in enumerate(g["nodes"])}
    assert g["version"] == "graph.v1" and set(g) == {"version", "nodes", "mentions", "edges", "refs", "meta"}
    assert "Cloudflare" not in by                       # only in a line ten posts share
    assert g["nodes"][by["Obsidian"]]["kind"] == "tool" and g["nodes"][by["Obsidian"]]["n"] == 20
    assert g["mentions"]["a:0"][0] == by["Obsidian"]       # the title's name first
    joined = {frozenset((e["a"], e["b"])) for e in g["edges"] if e["kind"] == "together"}
    assert frozenset((by["Obsidian"], by["linked notes"])) in joined
    assert frozenset((by["notes"], by["linked notes"])) not in joined      # one name is inside the other
    assert not any(by["gardens"] in p and by["Obsidian"] in p for p in joined)
    assert ["a:1", "a:7", "links"] in g["refs"] and ["n:1", "a:7", "links"] in g["refs"]
    ids = {r["id"] for r in items}
    assert all(i in ids and all(0 <= k < len(g["nodes"]) for k in v) for i, v in g["mentions"].items())
    assert not {n["kind"] for n in g["nodes"]} - {*graph_names.KINDS, "concept"}


def test_the_same_twice(tmp_path):
    items = small(tmp_path)
    a, b = (json.dumps(graph.build(items, str(tmp_path))) for _ in range(2))
    assert a == b


def test_corrections_survive_a_rebuild(tmp_path):
    items = small(tmp_path)
    f = tmp_path / "graph-fixes.yaml"
    f.write_text("rename: {Obsidian: The vault}\nretype: {e:obsidian: method}\ndrop: [gardens, nothing like it]\ndrop_edges: [[Obsidian, linked notes]]\n"
                 "add:\n  - {a: Obsidian, b: notes, kind: kind-of, why: 'a:3'}\nsplit:\n  linked notes: {odd notes: [ad, ag]}\n")
    for _ in range(2):
        g = graph.build(items, str(tmp_path), {"fixes": graph.fixes(str(f))})
        by = {n["name"]: k for k, n in enumerate(g["nodes"])}
        assert "gardens" not in by and g["nodes"][by["The vault"]] == {"id": "e:obsidian", "kind": "method", "name": "The vault", "also": ["Obsidian"], "n": 20}
        edges = {(g["nodes"][e["a"]]["name"], g["nodes"][e["b"]]["name"], e["kind"]): e for e in g["edges"]}
        assert edges["The vault", "notes", "kind-of"]["why"] == "a:3"
        assert ("The vault", "linked notes", "together") not in edges and ("linked notes", "The vault", "together") not in edges
        assert g["nodes"][by["odd notes"]]["n"] == 2 and g["nodes"][by["linked notes"]]["n"] == 18
        assert g["meta"]["quality"]["corrections_undone"] == ["drop nothing like it"]
    f.write_text("remove: [x]")
    with pytest.raises(SystemExit):
        graph.fixes(str(f))
    with open(os.path.join(ROOT, "areas", "hn", "graph-fixes.yaml")) as h:
        assert "join" in h.read()


def test_every_typed_edge_has_a_work_that_says_it(tmp_path):
    items = small(tmp_path)
    items[0]["title"] = "Microsoft's Excel on one page"
    for k in (3, 6, 9):
        items[k]["text"] += " Excel is a kind of note. Microsoft Teams is out."
    for k in (12, 15, 18):
        items[k]["text"] += " Microsoft. Nothing else."
    g = graph.build(items, str(tmp_path))
    name = lambda k: g["nodes"][k]["name"]
    made = [e for e in g["edges"] if e["kind"] == "made-by"]
    assert [(name(e["a"]), name(e["b"]), e["why"]) for e in made] == [("Excel", "Microsoft", "a:0")]
    assert all(e.get("why") for e in g["edges"] if e["kind"] != "together")


def test_only_the_list_says_what_kind_a_thing_is(tmp_path):
    items = small(tmp_path)
    p = json.loads((tmp_path / "phrases.json").read_text())
    p["phrases"][2]["type"] = "product"               # an older review's word for "gardens"
    (tmp_path / "phrases.json").write_text(json.dumps(p))
    g = graph.build(items, str(tmp_path))
    assert {n["name"]: n["kind"] for n in g["nodes"]}["gardens"] == "concept"


def test_a_name_that_is_a_word_counts_where_its_capital_means_it(tmp_path):
    items = small(tmp_path)
    for k in range(20, 32):
        items[k]["text"] += f" We join the public discourse on forum software {k}."
    for k in (20, 21, 22):
        items[k]["title"] = "How Public Discourse Shapes Forum Software"
    for k in (24, 25, 26):
        items[k]["text"] += f" We moved our forum software to Discourse in year {k}, a pleasant change."
    g = graph.build(items, str(tmp_path))
    thing = next(k for k, n in enumerate(g["nodes"]) if n["id"] == "e:discourse")
    assert sorted(i for i, v in g["mentions"].items() if thing in v) == ["a:24", "a:25", "a:26"]
    assert graph.in_a_sentence("Notes in Figma, Notion and Obsidian", 16, "Notion")
    assert not graph.in_a_sentence("Notion is a word", 0, "Notion")


def test_one_thing_is_one_node(tmp_path):
    items = small(tmp_path)
    ip = json.loads((tmp_path / "item_phrases.json").read_text())
    p = json.loads((tmp_path / "phrases.json").read_text())
    for key, display, text, rows in (("rlhf", "rlhf", "We train it with RLHF and it works.", range(10)), ("app store", "app store", "It is in the App Store.", range(10, 20)),
                                     ("scratch", "scratch", "It was written from scratch.", range(20, 30)), ("dpo", "DPO", "We prefer DPO for alignment.", range(40, 50))):
        p["phrases"].append({"key": key, "display": display, "type": "topic", "keep": True, "df": 10})
        for k in rows:
            items[k]["text"] += f" {text[:-1]} {chr(97 + k // 26)}{chr(97 + k % 26)}."          # no sentence twice: that would be a footer
            ip[f"a:{k}"].append(key)
    for k in (50, 51, 52):
        items[k]["text"] += f" We teach children block-based programs in Scratch at school {k}."
        ip[f"a:{k}"] += ["direct preference optimization"]
        items[k]["text"] += f" It uses direct preference optimization for alignment {k}."
    p["phrases"].append({"key": "direct preference optimization", "display": "direct preference optimization", "type": "topic", "keep": True, "df": 3})
    (tmp_path / "phrases.json").write_text(json.dumps(p))
    (tmp_path / "item_phrases.json").write_text(json.dumps(ip))
    g = graph.build(items, str(tmp_path))
    by = {n["name"]: n for n in g["nodes"]}
    assert {"RLHF", "App Store", "DPO"} <= set(by) and not {"rlhf", "app store", "direct preference optimization"} & set(by)
    assert by["RLHF"]["key"] == "rlhf" and by["App Store"]["key"] == "app store"      # the phrase's place on the map
    assert by["DPO"]["key"] == "dpo" and by["DPO"]["n"] == 13
    assert by["scratch"]["kind"] == "concept" and by["Scratch (tool)"]["kind"] == "tool"       # two things of one name can be told apart
    assert "Scratch" in by["Scratch (tool)"]["also"]


def test_the_last_word_of_a_phrase_is_no_edge_and_a_count_is_the_works_that_hold_both(tmp_path):
    items = small(tmp_path)
    g = graph.build(items, str(tmp_path))
    name = lambda k: g["nodes"][k]["name"]
    assert not [e for e in g["edges"] if e["kind"] == "kind-of" and {name(e["a"]), name(e["b"])} == {"notes", "linked notes"}]
    for e in g["edges"]:
        if e["kind"] == "together":
            assert e["n"] == sum(e["a"] in v and e["b"] in v for v in g["mentions"].values())


def test_a_hashed_phrase_is_no_idea(tmp_path):
    items = small(tmp_path)
    (tmp_path / "phrases.json").write_text(json.dumps({"phrases": [{"key": "garden", "display": "damn", "type": "topic", "keep": True, "df": 40}]}))
    assert "damn" not in {n["name"] for n in graph.build(items, str(tmp_path))["nodes"]}
    assert all(len(h) == 12 and set(h) <= set("0123456789abcdef") for h in graph.kinds_file()["not ideas, hashed"])       # spelt out nowhere


def test_spellings_of_one_idea():
    ph = [{"key": k, "df": n} for k, n in (("fine tuning", 9), ("finetuning", 3), ("visualization", 8), ("visualisation", 2), ("llm", 50), ("large language model", 20))]
    T = {str(k): ("", "We study Large Language Models (LLMs) here.", "", "", "") for k in range(6)}
    group, short = graph.ideas(ph, T, [])
    assert short == {"llm": "large language model"}
    assert group["finetuning"] == "fine tuning" and group["visualisation"] == "visualization" and group["large language model"] == "llm"


# ---------------- references ----------------
@pytest.mark.parametrize("a, b", [
    ("https://www.arxiv.org/pdf/2501.01234v2.pdf", "http://arxiv.org/abs/2501.01234"),
    ("https://dl.acm.org/doi/abs/10.1145/3746059.3747635", "https://doi.org/10.1145/3746059.3747635"),
    ("https://youtu.be/abcdefghijk", "https://www.youtube.com/watch?v=abcdefghijk&t=4s"),
    ("https://Example.org/a/index.html", "http://www.example.org/a/"),
    ("https://example.org/a?utm_source=x#y", "https://example.org/a"),
])
def test_one_address(a, b):
    assert graph_refs.address(a) == graph_refs.address(b)


def test_addresses_that_differ():
    assert graph_refs.address("https://news.ycombinator.com/item?id=1") != graph_refs.address("https://news.ycombinator.com/item?id=2")
    assert graph_refs.address("https://example.org/a/very-long...") is None
    assert graph_refs.address("not an address") is None


def test_papers_cite_papers(tmp_path):
    items = [{"id": "p:1", "lens": "papers", "date": "2026", "title": "A study of one thing and its effects", "url": "https://doi.org/10.1145/1.1"},
             {"id": "p:2", "lens": "papers", "date": "2025", "title": "An older study of the very same thing", "url": "https://doi.org/10.1145/2.2"},
             {"id": "p:3", "lens": "papers", "date": "2025", "title": "Something that has only an arXiv number", "url": "https://arxiv.org/abs/2501.01234"}]
    refs = [{"DOI": "10.1145/2.2"}, {"unstructured": "Doe. 2025. Something that has only an arXiv number. arXiv:2501.01234"}, {"DOI": "10.1145/9.9"}]
    with gzip.open(tmp_path / "crossref-x.json.gz", "wb") as f:
        f.write(json.dumps({"message": {"items": [{"DOI": "10.1145/1.1", "reference": refs}]}}).encode())
    out, _ = graph_refs.cites(items, str(tmp_path))
    assert sorted(out) == [("p:1", "p:2", "cites"), ("p:1", "p:3", "cites")]


def test_a_paper_and_its_preprint_cite_once():
    items = [{"id": "R1", "lens": "research", "date": "2026", "title": "The paper that came out", "url": "https://doi.org/10.1/a", "twin": "A1"},
             {"id": "A1", "lens": "research", "date": "2025", "title": "The paper that came out", "url": "https://arxiv.org/abs/2501.00001", "twin_of": "R1"}]
    assert graph_refs.all_refs(items, {}, None, None) == [["A1", "R1", "same"]]


def test_company_and_its_story():
    items = [{"id": "Y1", "lens": "yc", "date": "2026", "title": "Acme Bots", "source_label": "YC X25", "url": "https://www.ycombinator.com/companies/acme", "ext_url": "https://acme.dev/"},
             {"id": "H1", "lens": "news", "date": "2026", "title": "Launch HN: Acme Bots (YC X25) – robots", "url": "https://news.ycombinator.com/item?id=1"},
             {"id": "H2", "lens": "news", "date": "2026", "title": "How we did it", "url": "https://news.ycombinator.com/item?id=2", "ext_url": "https://blog.acme.dev/how"},
             {"id": "H3", "lens": "news", "date": "2026", "title": "Launch HN: Acme Bots (YC W22) – another", "url": "https://news.ycombinator.com/item?id=3"}]
    assert sorted(graph_refs.companies(items)) == [("H1", "Y1", "about"), ("H2", "Y1", "about")]


# ---------------- the maps on this machine ----------------
BUILT = [p for p in ("runs/hn/graph.json", "runs/hn-ml/graph.json", "runs/tools-for-thought/graph.json", "runs/ai-discourse-graph/graph.json") if os.path.exists(os.path.join(ROOT, p))]


@pytest.mark.parametrize("path", BUILT)
def test_a_built_graph(path):
    with open(os.path.join(ROOT, path)) as f:
        g = json.load(f)
    folder = "corpus" if "ai-discourse" in path else os.path.dirname(path)
    with open(os.path.join(ROOT, folder, "items.jsonl")) as f:
        ids = {json.loads(l)["id"] for l in f}
    N = len(g["nodes"])
    assert set(g["mentions"]) <= ids and {x for e in g["refs"] for x in e[:2]} <= ids
    assert all(0 <= k < N for v in g["mentions"].values() for k in v)
    assert all(0 <= e["a"] < N and 0 <= e["b"] < N and e["a"] != e["b"] and 0 < e["w"] <= 1 for e in g["edges"])
    assert len({n["id"] for n in g["nodes"]}) == N
    assert "person" not in {n["kind"] for n in g["nodes"]} and "project" not in {n["kind"] for n in g["nodes"]}
    assert len({tuple(e[:2]) for e in g["refs"]}) == len(g["refs"])
    assert {e["kind"] for e in g["edges"]} <= {"together", "made-by", "part-of", "version-of", "kind-of"}
    assert all(e.get("why") in ids for e in g["edges"] if e["kind"] != "together")
    things = graph_names.load()[0]
    assert all(n["id"] in things for n in g["nodes"] if n["kind"] != "concept")          # only the list says what is a company or a tool
    names = [n["name"].lower() for n in g["nodes"]]
    assert len(set(names)) == len(names)


@pytest.mark.skipif(len(BUILT) < 4, reason="the maps are not on this machine")
def test_names_on_works_checked_by_hand():
    import graph_check
    T = graph_check.texts()
    for f, cut in graph_check.GOLD.items():
        gold = [g for g in graph_check.rows(os.path.join(ROOT, "tests", "fixtures", "graph", f)) if (g["area"], g["id"]) in T]
        if len(gold) > 90:
            p, r, *_ = graph_check.score(gold, T, cut)
            assert p > .93 and r > .85, (f, p, r)
