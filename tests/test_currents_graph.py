"""build_currents.py: the graph rules (parent/child skip, the 3-shared-items floor, NPMI), graph_keys, and that two
builds under different hash seeds write the same bytes."""
import json, math, os, pathlib, subprocess, sys

import build_currents as bc

ROOT = pathlib.Path(__file__).resolve().parents[1]


def toy():
    items = {f"i{n}": {"id": f"i{n}", "lens": "research", "venue": "CHI", "quarter": "2025-Q1", "period": "2025-H1"} for n in range(12)}
    ids = lambda *ns: [f"i{n}" for n in ns]
    P = {"agent": ids(0, 1, 2, 3), "ai agent": ids(0, 1, 2, 3),          # parent and child: never linked
         "p": ids(4, 5, 6, 7), "q": ids(4, 5, 6, 7),                     # always together: npmi 1
         "x": ids(0, 1, 2, 3, 4, 5), "y": ids(3, 4, 5, 6, 7, 8),        # together as often as chance: npmi 0
         "r": ids(8, 9), "s": ids(8, 9, 10)}                             # 2 shared items: under the floor
    return items, P


def test_edges_follow_the_rules():
    items, P = toy()
    G = bc.build_graph({k: {"ids": v} for k, v in P.items()}, list(P), set(items))
    assert not G.has_edge("agent", "ai agent")
    assert not G.has_edge("r", "s")
    assert not G.has_edge("x", "y")
    assert G.has_edge("p", "q")
    d = G["p"]["q"]
    assert d["n"] == 4 and d["npmi"] == 1.0
    # weight = npmi x log(1 + 10 x fractional count); p and q share items with x or y too, so each pair counts 1/(k-1)
    assert d["weight"] > 0


def test_npmi_of_a_partial_pair():
    items, P = toy()
    G = bc.build_graph({k: {"ids": v} for k, v in P.items()}, list(P), set(items))
    pa, pb, pab = 4 / 12, 6 / 12, 4 / 12                  # q: 4 items, y: 6 items, together in 4
    assert G["q"]["y"]["npmi"] == round(math.log(pab / (pa * pb)) / -math.log(pab), 3)
    assert G["q"]["y"]["n"] == 4


def test_graph_keys_bounds_and_exclusions():
    items = {f"i{n}": {"id": f"i{n}", "lens": "research", "in_fit": True} for n in range(700)}
    for n in range(10):
        items[f"pod{n}"] = {"id": f"pod{n}", "lens": "podcasts"}
        items[f"hn{n}"] = {"id": f"hn{n}", "lens": "news", "source_group": "Hacker News"}
        items[f"out{n}"] = {"id": f"out{n}", "lens": "research", "in_fit": False}
    ph = lambda ids, type_="topic", keep=True: {"ids": ids, "type": type_, "keep": keep}
    first = lambda k: [f"i{n}" for n in range(k)]
    P = {"six": ph(first(6)), "five": ph(first(5)), "many": ph(first(600)), "almost": ph(first(599)),
         "product": ph(first(6), "product"), "method": ph(first(6), "method"), "dropped": ph(first(6), keep=False),
         "pods": ph(first(5) + [f"pod{n}" for n in range(10)]),          # podcasts do not count
         "hn": ph(first(5) + [f"hn{n}" for n in range(10)]),             # nor Hacker News titles
         "unfit": ph(first(5) + [f"out{n}" for n in range(10)])}         # nor items outside the fit
    assert sorted(bc.graph_keys(items, P)) == ["almost", "product", "six"]


HASH_RUN = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
import build_currents as bc
items, P = {}, {}
fam = {"a": ["apple", "apricot", "avocado", "almond", "acorn"], "b": ["banana", "blueberry", "bilberry", "blackberry", "boysenberry"]}
n = 0
for f, words in fam.items():
    for i in range(30):
        iid = f"{f}{i}"
        items[iid] = {"id": iid, "lens": "research", "venue": "CHI", "quarter": "2025-Q%d" % (i % 4 + 1), "period": "2025-H1"}
        for w in (words[i % 5], words[(i + 1) % 5], words[(i + 2) % 5]):
            P.setdefault(w, {"key": w, "ids": [], "keep": True, "type": "topic"})["ids"].append(iid)
for k, p in P.items():
    p["df"] = len(p["ids"])
keys = bc.graph_keys(items, P)
comms, stab, agree, G = bc.consensus_draws(items, P, keys, 1.0, ["run0", "run1", "run2"])
import collections
denom = collections.Counter((it["lens"], it["period"]) for it in items.values())
print(json.dumps(bc.describe(comms, stab, G, items, P, denom, {}), sort_keys=False))
"""


def test_two_hash_seeds_give_the_same_bytes():
    outs = []
    for seed in ("1", "2"):
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")} | {"PYTHONHASHSEED": seed}
        r = subprocess.run([sys.executable, "-c", HASH_RUN, str(ROOT / "scripts" / "corpus")], env=env,
                           capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr[-2000:]
        outs.append(r.stdout)
    assert json.loads(outs[0]), "no communities in the toy graph"
    assert outs[0] == outs[1]
