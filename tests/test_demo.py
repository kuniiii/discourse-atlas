"""The tiny example area (areas/examples/tiny) runs from its committed fixtures to an atlas.v1.json, offline, in under
two minutes, and leaves corpus/ alone (README: Make an atlas for another area).

Every stage runs in its own Python (as `make demo` runs it) behind a guard that makes any network connection fail and
fails the stage if it imported a fetcher or the rate limiter. The outputs go to a temporary folder (DAP_OUT).
"""
import hashlib, json, os, pathlib, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[1]
AREA = "examples/tiny"

# the guard: no socket can connect, no fetcher may be imported; then the stage runs as __main__
GUARD = """
import socket, sys, runpy
def _no_net(*a, **k):
    raise OSError("the demo must not touch the network")
socket.socket.connect = socket.socket.connect_ex = _no_net
socket.create_connection = socket.getaddrinfo = _no_net
script = sys.argv[1]
sys.argv = sys.argv[1:]
sys.path.insert(0, __import__("os").path.dirname(script))
try:
    runpy.run_path(script, run_name="__main__")
finally:
    bad = sorted(m for m in sys.modules if m.split(".")[-1].startswith("fetch_") or m.split(".")[-1] in ("fetch", "polite"))
    if bad:
        raise SystemExit(f"the stage imported network modules: {bad}")
"""

STEPS = [  # (script, args): stages.py ORDER, with the real area's scripts called directly so the guard covers them
    ("scripts/corpus/stages.py", ["normalise"]),
    ("scripts/corpus/stages.py", ["select"]),
    ("scripts/corpus/stages.py", ["text"]),
    ("scripts/corpus/stages.py", ["phrases"]),
    ("scripts/corpus/stages.py", ["embed"]),
    ("scripts/corpus/make_space.py", ["emb-frozen.npy"]),
    ("scripts/corpus/build_map.py", ["--space", "space-frozen-coral0.3.npy"]),
    ("scripts/corpus/build_currents.py", []),
    ("atlas-v3/build.py", []),
    ("scripts/corpus/stages.py", ["check"]),
    ("scripts/corpus/stages.py", ["method"]),
]
CONTRACT = ["version", "meta", "lenses", "lens_n", "streams", "groups", "dishes", "sources", "url_prefixes", "series",
            "items", "ph", "vocab", "twins", "clusters", "regions", "currents", "cells", "owner", "terrain", "marks",
            "terms", "term_r", "term_levels"]   # atlas.v1's top-level keys, as atlas-v4's page reads them
COMMITTED = ["corpus/items.jsonl", "corpus/counts.json", "corpus/map.json", "corpus/phrases.json", "corpus/currents.json"]


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def test_tiny_demo_offline(tmp_path):
    before = {f: _sha(ROOT / f) for f in COMMITTED}
    env = {**os.environ, "DAP_AREA": AREA, "DAP_OUT": str(tmp_path / "out"), "HF_HUB_OFFLINE": "1",
           "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS", "4")}
    t0 = time.time()
    for script, args in STEPS:
        r = subprocess.run([sys.executable, "-I", "-c", GUARD, str(ROOT / script), *args], cwd=ROOT, env=env,
                           capture_output=True, text=True)
        assert r.returncode == 0, f"{script} {args}:\n{r.stdout[-2000:]}\n{r.stderr[-3000:]}"
    took = time.time() - t0
    assert took < 120, f"the tiny demo took {took:.0f} s"

    out = tmp_path / "out"
    d = json.loads((out / "export" / "atlas.v1.json").read_text())
    assert [k for k in CONTRACT if k not in d] == []
    assert d["version"] == "atlas.v1"
    items = [json.loads(l) for l in open(out / "items.jsonl")]
    n = len(items)
    assert 300 <= n <= 600 and all(it["fixture"] for it in items)
    assert all(len(col) == n for col in d["items"].values())
    assert d["lenses"] == ["talks", "research", "news"] and sum(d["lens_n"]) == n
    assert len(d["regions"]) == 6 and len(d["clusters"]) == 18
    assert {g["key"] for g in d["groups"]} >= {"research", "builders"} and all(g["n"] > 0 for g in d["groups"])
    assert d["meta"]["area"]["name"] == AREA and len(d["terms"]) > 0 and len(d["vocab"]) > 0
    m = json.loads((out / "method.json").read_text())
    assert m["fixture"] is True and "export/atlas.v1.json" in m["outputs"]
    # the real area's committed files are untouched
    assert {f: _sha(ROOT / f) for f in COMMITTED} == before
