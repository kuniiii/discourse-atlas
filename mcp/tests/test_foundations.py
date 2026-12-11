"""What research on a question builds on (rests.py), on a small made-up map, and on the AI map where it is built."""
import os

import numpy as np
import pytest
from atlas_mcp import answer, rests
from test_public_mcp import ROOT, VECTORS, ask, talk


class Map:
    name, title, has = "made-up", "Made-up", np.ones(6, bool)
    items = [{"id": f"p{n}"} for n in range(6)]
    row = {f"p{n}": n for n in range(6)}
    E = np.array([[1, 0], [.9, .1], [.8, .2], [0, 1], [.1, .9], [.2, .8]], dtype=np.float32)


def test_the_works_the_nearest_papers_share_come_first(monkeypatch):
    d = {"works": [["On subject", 2010, "u0", None], ["A method everyone cites", 2006, "u1", None], ["Other subject", 2012, "u2", None]],
         "papers": {"p0": [0, 1], "p1": [0, 1], "p2": [0, 1], "p3": [2, 1], "p4": [2, 1], "p5": [2, 1]}}
    d["rows"] = np.arange(6)
    d["df"] = {0: 3, 1: 6, 2: 3}
    monkeypatch.setitem(rests._kept, "made-up", d)
    monkeypatch.setattr(rests, "EVERYWHERE", .9)
    top = [w for w, _ in rests.ranked(Map(), np.array([1, 0], dtype=np.float32), k=4)]
    assert top[0] == 0 and 1 not in top


@pytest.mark.skipif(not VECTORS or not os.path.exists(os.path.join(ROOT, "runs", "ai-discourse-graph", "rests.json.gz")), reason="the AI map's lists are not on this machine")
def test_it_says_when_the_map_does_not_cover_a_question():
    async def steps(c):
        return [(await ask(c, "foundations", question=q))[0] for q in ("How do sourdough starters change with flour type?", "How people review and steer code that an AI agent wrote for them")]
    bread, code = talk(steps)
    assert bread.startswith("Covered by this map? Hardly") and "\n- " not in bread
    assert code.startswith("Covered by this map?") and code.count("\n- ") == 30


def test_an_address_is_never_cut():
    assert answer.whole_links("See https://example.org/a-long-na... for more") == "See for more"
    assert answer.whole_links("See https://example.org/a-long-name for more ...") == "See https://example.org/a-long-name for more ..."
    assert "http" not in answer.snippet("Read about gardens here https://example.org/gar... and then some more of it.", "gardens")
