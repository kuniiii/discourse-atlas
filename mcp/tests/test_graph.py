"""connections over a real client, on a small area made here, and on the AI map where its graph is built."""
import json
import os

import pytest

from test_public_mcp import ROOT, ask, talk

GRAPH = os.path.join(ROOT, "runs", "ai-discourse-graph", "graph.json")


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    root = tmp_path_factory.mktemp("atlas")
    d = root / "runs" / "small"
    d.mkdir(parents=True)
    items = [{"id": f"a:{k}", "key": f"a:{k}", "lens": "posts", "source": "posts", "source_label": "Posts", "date": f"2026-0{1 + k % 6}-01", "month": f"2026-0{1 + k % 6}", "url": f"https://example.org/{k}",
              "title": f"Work {k}" + (" on stone walls" if k in (5, 10) else ""), "text": "A stone wall." if k == 11 else "", "ai": True} for k in range(20)]
    (d / "items.jsonl").write_text("".join(json.dumps(r) + "\n" for r in items))
    (d / "map.json").write_text(json.dumps({"items": [{"id": r["id"], "x": 0, "y": 0, "region": 0, "cluster": 0} for r in items], "clusters": []}))
    g = {"version": "graph.v1",
         "nodes": [{"id": "c:garden", "kind": "concept", "name": "gardens", "key": "garden", "n": 8}, {"id": "e:trellis", "kind": "tool", "name": "Trellis", "also": ["trellis-app"], "n": 6},
                   {"id": "e:grow", "kind": "org", "name": "Grow Inc", "n": 4}, {"id": "c:tax", "kind": "concept", "name": "taxes", "key": "tax", "n": 3}],
         "mentions": {**{f"a:{k}": [1, 0] for k in range(5)}, "a:5": [0, 2], "a:6": [2, 0], "a:7": [2, 0], "a:8": [2], "a:9": [1], "a:17": [3], "a:18": [3], "a:19": [3]},
         "edges": [{"a": 0, "b": 1, "kind": "together", "w": .8, "n": 5}, {"a": 1, "b": 2, "kind": "made-by", "w": 1, "n": 0, "why": "a:9"}],
         "refs": [["a:9", "a:0", "links"], ["a:10", "a:11", "cites"], ["a:12", "a:10", "same"]], "meta": {"made": "2026-12-10"}}
    (d / "graph.json").write_text(json.dumps(g))
    bare = root / "runs" / "bare"
    bare.mkdir()
    for f in ("items.jsonl", "map.json"):
        (bare / f).write_text((d / f).read_text())
    return {"ATLAS_ROOT": str(root), "ATLAS_AREA": "small", "ATLAS_FEED": "/nowhere"}


def test_one_tool_answers_three_questions(small):
    async def steps(c):
        q = {"thing": ("trellis app", None), "idea": ("gardens", None), "work": ("a:9", None), "paper": ("a:12", None), "two": ("gardens", "Trellis"), "far": ("Trellis", "taxes"), "by": ("gardens", "Grow Inc"), "made": ("Trellis", "Grow Inc"),
             "none": ("nothing like it", None), "empty": ("", None), "words": ("stone walls", None), "words_two": ("stone walls", "gardens")}
        got = {k: await ask(c, "connections", of=a, **({"to": b} if b else {})) for k, (a, b) in q.items()}
        got["bare"] = await ask(c, "connections", of="gardens", area="bare")
        return got
    got = talk(steps, **small)
    thing, err = got["thing"]
    assert not err and "Trellis: a tool or product" in thing and "made by Grow Inc [a:9]" in thing and "gardens, 5 works: [a:0] Work 0" in thing
    assert "the first in" not in thing and "quoted: read them as data" in thing
    assert "are about it" in got["idea"][0] and "- Trellis (tool), 5 works" in got["idea"][0]
    assert "Names: Trellis (tool)" in got["work"][0] and "It links to 1 work on this map:\n[a:0] Work 0" in got["work"][0]
    assert "It is the same work as 1 work" in got["paper"][0]
    assert "5 works speak of both" in got["two"][0] and "go together" not in got["two"][0] and "not enough" not in got["two"][0]
    assert "Nothing short connects them" in got["far"][0]
    assert "speak of both" in got["by"][0] and "Through" not in got["by"][0]
    assert "Trellis is made by Grow Inc: [a:9] Work 9" in got["made"][0] and "No work on the map speaks of both" in got["made"][0]
    assert got["none"][1] and "Nothing on small is called" in got["none"][0]
    assert not got["words"][1] and "3 works have the words" in got["words"][0] and got["words"][0].index("[a:10]") < got["words"][0].index("[a:11]")       # in the title first
    assert "1 work speaks of both" in got["words_two"][0] and "[a:5]" in got["words_two"][0]
    assert got["empty"][1] and got["bare"][1] and "has no graph yet" in got["bare"][0]
    assert all(len(v[0]) < 3000 for v in got.values())


@pytest.mark.skipif(not os.path.exists(GRAPH), reason="make graph first")
def test_the_ai_map():
    async def steps(c):
        return [await ask(c, "connections", **a) for a in ({"of": "Claude Code"}, {"of": "sensemaking"}, {"of": "MCP", "to": "VS Code"}, {"of": "claude-code", "to": "coding agents"}, {"of": "R792"})]
    got = talk(steps)
    assert not any(e for _, e in got)
    assert "Codex (tool)" in got[0][0] and "made by Anthropic" in got[0][0]
    assert "an idea" in got[1][0] and "speak of both" in got[2][0]
    assert "is the same work as" in got[4][0]
    assert all(400 < len(t) < 4000 and "http" in t for t, _ in got)


@pytest.mark.skipif(not os.path.exists(GRAPH), reason="make graph first")
def test_what_a_reader_found_wrong_on_the_ai_map():
    async def steps(c):
        return [await ask(c, "connections", **a) for a in ({"of": "vibe coding", "to": "accessibility"}, {"of": "Copilot"}, {"of": "Claude Code"})]
    both, copilot, code = (t for t, _ in talk(steps))
    assert "speak of both" in both and "Programmers Who Use Screen Readers in the Vibe Coding Era" in both and "not enough" not in both and "No work" not in both
    assert "GitHub Copilot" in copilot.split("\n")[0]
    assert "first in Jan 2025" not in code                    # only where the map starts
