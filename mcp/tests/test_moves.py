"""What can be counted over time: made-up sources over a made-up year, no files and no model.

  cd mcp && uv run pytest tests/test_moves.py
"""
import os
import sys
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from atlas_mcp import answer as Q  # noqa: E402
from atlas_mcp import moves as M  # noqa: E402

MONTHS = [f"2026-{m:02d}" for m in range(1, 13)]


def area(sources):
    """{name: [works a month, 12 numbers]}; every fourth work of a source is about its own town."""
    items = [{"lens": "posts", "source": "feeds", "source_label": s, "source_group": "feeds", "month": m, "date": m + "-28", "town": k % 4 == 0 and s}
             for s, ns in sources.items() for m, n in zip(MONTHS, ns) for k in range(n)]
    a = SimpleNamespace(title="Made up", items=items, n_map=len(items), months=MONTHS, month_arr=np.array([r["month"] for r in items]),
                        series_of=["posts"] * len(items), by_event={}, phrases=[[f"town of {r['town']}"] if r["town"] else [] for r in items])
    a.about = lambda s: np.array([r["town"] == s for r in items])
    return a


EVEN = [40] * 12


def test_a_blog_that_goes_quiet_makes_no_trend():
    a = area({"Quiet": [40] * 6 + [2] * 6, "North": EVEN, "South": EVEN})
    lines, left = M.lines(a)
    assert [n for n, _ in left] == ["Quiet"]
    assert not any(abs(t.z) > 1 for t in M.moves(a, a.about("Quiet")) + M.moves(a, a.about("North")))
    assert not M.phrase_moves(a)
    assert "Quiet" in M.how_counted(a)


def test_a_blog_that_starts_halfway_is_left_out():
    a = area({"Late": [0] * 7 + [40] * 5, "North": EVEN})
    assert M.lines(a)[1] == [("Late", "not through the whole period")]


def test_a_steady_change_of_mix_is_not_a_trend():
    """Two small sources counted together: one writes a little more now, the other a little less, the same way as ever."""
    a = area({"Up": [10] * 9 + [17] * 3, "Down": [17] * 9 + [10] * 3})
    line = M.lines(a)[0][0]
    assert len(line.parts) == 2 and line.name == "posts"
    assert all(abs(t.z) < 1 for t in M.moves(a, a.about("Up")))


def test_a_real_rise_is_seen():
    a = area({"North": EVEN, "South": EVEN})
    about = np.array([r["town"] == "North" and (r["month"] > "2026-09" or k % 3 == 0) for k, r in enumerate(a.items)])
    t = next(t for t in M.moves(a, about) if t.line == "North")
    assert t.z > 3 and t.ratio > 2 and abs(t.was - t.b / t.B) < 1e-9


def test_no_steady_source_means_no_trends():
    a = area({"Spring": [0, 0, 0, 200] + [0] * 8, "Late": [0] * 9 + [40] * 3})
    assert M.lines(a)[0] == [] and "cannot carry trends" in M.cannot(a) and "Spring" in M.cannot(a)
    assert M.moves(a, a.about("Spring")) == []


def test_yearly_conferences_are_marked():
    a = area({"North": EVEN, "Conf": [0, 0, 80] + [0] * 7 + [90, 0]})
    assert [l.name for l in M.lines(a)[0]] == ["North", "Conf"] and a.by_event == {"North": False, "Conf": True}


def test_a_source_that_is_not_counted_says_why():
    a = area({"Late": [0] * 9 + [40] * 3, "North": EVEN})
    assert M.find_line(a, "north") == "North"
    try:
        M.find_line(a, "late")
    except KeyError as e:
        assert "only in one of the two periods" in e.args[0]
    else:
        raise AssertionError


def test_currents_without_names_are_not_offered():
    a = SimpleNamespace(currents=[], groups={("cluster", 0): {"name": "Trams", "phrases": ["tram"]}, ("cluster", 1): {"name": "Mixed: other", "phrases": []}, ("region", 0): {"name": "All", "phrases": []}},
                        cluster=np.array([0, 0, 1]), n_map=3)
    what, groups = Q.subjects(a)
    assert what == "place" and [g[0] for g in groups] == ["Trams"] and list(groups[0][1]) == [0, 1]
