"""The passages of long texts (atlas_mcp/passages.py), on four made-up ones: no model, no built area."""
import json
import types

import numpy as np
import pytest

from atlas_mcp import passages as T

TEXTS = [("a", 0, {"from": "transcript", "t": 754, "url": "https://www.youtube.com/watch?v=x&t=754s", "text": "We keep bread in a drawer. The oven was cold on Monday, so nothing rose. Then we waited."}),
         ("a", 1, {"from": "transcript", "t": 3700, "url": "https://www.youtube.com/watch?v=x&t=3700s", "text": "Questions from the room about flour and prices."}),
         ("b", 0, {"from": "paper", "h": "Findings", "url": "https://arxiv.org/abs/2501.00001", "text": "People left the dough alone for a day and liked it better."}),
         ("gone", 0, {"from": "page", "url": "https://example.org", "text": "A passage of a work that is no longer on the map."})]


@pytest.fixture
def area(tmp_path, monkeypatch):
    monkeypatch.setenv("ATLAS_CACHE", str(tmp_path / "cache"))
    work = tmp_path / "run" / "work"
    work.mkdir(parents=True)
    (work / "passages.jsonl").write_text("".join(json.dumps({"id": i, "n": n, **d}) + "\n" for i, n, d in TEXTS))
    (work / "passages-gemma.ids.json").write_text(json.dumps([f"{i}#{n}" for i, n, _ in TEXTS]))
    np.save(work / "passages-gemma.npy", np.eye(4, dtype=np.float16))
    items = [{"id": "c", "url": "https://c"}, {"id": "a", "url": "https://www.youtube.com/watch?v=x"}, {"id": "b", "url": "https://arxiv.org/abs/2501.00001"}]
    T._made.clear()
    return types.SimpleNamespace(name="made-up", dir=str(tmp_path / "run"), items=items, row={r["id"]: n for n, r in enumerate(items)})


def test_one_passage_a_work_best_first(area):
    v = np.array([.2, .9, .3, .95], dtype=np.float32)
    got = T.nearest(area, "zzz", v=v)
    assert [(h["row"], h["id"]) for h in got] == [(1, "a#1"), (2, "b#0")]       # the work that left the map never comes
    assert T.nearest(area, "zzz", v=v, mask=np.array([True, False, True]))[0]["id"] == "b#0"


def test_words_count_too(area):
    got = T.nearest(area, "dough", v=np.array([.5, 0, .45, 0], dtype=np.float32))
    assert got[0]["id"] == "b#0"


def test_a_passage_is_shown_with_its_time_a_short_quote_and_its_link(area):
    s = T.shown(area, {"row": 1, "id": "a#0"}, "cold oven")
    assert s.startswith('said at 12:34: "The oven was cold on Monday') and s.endswith("https://www.youtube.com/watch?v=x&t=754s")
    s = T.shown(area, {"row": 2, "id": "b#0"}, "dough")
    assert s.startswith('in the paper, under "Findings": "People left the dough') and "http" not in s     # the work's own link is on the line above
    assert T.clock(3700) == "1:01:40"


def test_a_quote_is_short():
    assert len(T.quote("word " * 500, "word")) <= T.QUOTE + 4
    assert T.quote("One. Two.", "nothing in common") == "One. Two."


def test_an_area_without_passages_has_none(tmp_path):
    a = types.SimpleNamespace(name="none", dir=str(tmp_path), items=[], row={})
    assert T.load(a) is None and T.nearest(a, "x") == []


def test_changed_texts_are_read_again(area, tmp_path):
    T.load(area)
    f = tmp_path / "run" / "work" / "passages.jsonl"
    f.write_text(f.read_text().replace("dough", "bicycle wheel"))
    T._made.clear()
    assert "bicycle" in T.load(area).get("b#0")["text"]
    assert len(list((tmp_path / "cache").glob("*.sqlite"))) == 1


def test_the_nearest_passages_works_come_up_but_never_first():
    hits = [{"row": 9, "cos": .6}, {"row": 2, "cos": .5}, {"row": 7, "cos": .9}]
    assert T.bring_up([1, 2, 3, 4, 5, 6, 7], hits) == [1, 2, 9, 3, 4, 7, 5, 6]          # 2 is there already, 7 comes sixth
    assert T.bring_up([1, 2, 3, 9], [{"row": 9, "cos": .3}]) == [1, 2, 3, 9]            # not near enough
    assert T.bring_up([], [{"row": 9, "cos": .6}]) == [9]


def test_a_talk_is_heard_beside_the_papers():
    class a:
        items = [{"lens": "research"}, {"lens": "research"}, {"lens": "talks"}]
    hit = lambda n: {"row": n, "cos": .6}
    assert T.lifted(a, [hit(0), hit(1), hit(2)]) == [hit(0), hit(1), hit(2)]      # two papers: the nearest talk comes too
    assert T.lifted(a, [hit(2), hit(1), hit(0)]) == [hit(2), hit(1)]              # a talk is there already
