"""What research on a question builds on (rests.py), on a small made-up map."""
import numpy as np
from atlas_mcp import rests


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
