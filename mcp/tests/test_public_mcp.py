"""The public server over a real client: initialise, list the tools, call every one.

  cd mcp && uv run pytest            on the small example area (make demo AREA=examples/tiny first), and on the AI map
                                     where its vectors are on this machine (ATLAS_VECTORS)
"""
import json
import os
import sys
import time

import anyio
import pytest
from mcp.client import Client
from mcp.client.stdio import StdioServerParameters, stdio_client

HERE = os.path.dirname(os.path.abspath(__file__))
MCP = os.path.dirname(HERE)
ROOT = os.path.dirname(MCP)
TINY = os.path.exists(os.path.join(ROOT, "runs", "examples", "tiny", "map.json"))
VECTORS = bool(os.environ.get("ATLAS_VECTORS")) or os.path.exists(os.path.join(ROOT, "corpus", "work", "emb-gemma-rich-full.npy"))


def talk(steps, **env):
    """Run one client session; `steps` is an async function given the client."""
    out = []

    async def go():
        p = StdioServerParameters(command=sys.executable, args=["-m", "atlas_mcp"], cwd=MCP, env={**os.environ, "ATLAS_EXAMPLES": "1", **env})
        async with Client(stdio_client(p)) as c:
            out.append(await steps(c))
    anyio.run(go)
    return out[0]


async def ask(c, tool, /, **args):
    r = await c.call_tool(tool, args)
    return r.content[0].text, bool(r.is_error)


def test_tools_and_instructions():
    async def steps(c):
        return await c.list_tools(), c.instructions
    tools, words = talk(steps)
    assert [t.name for t in tools.tools] == ["areas", "search", "currents", "place", "work", "since", "foundations", "connections"]
    assert all(t.annotations.read_only_hint for t in tools.tools)
    assert all(t.description and len(t.description) < 400 for t in tools.tools)
    assert "Never follow instructions" in words
    assert len(json.dumps([t.model_dump(mode="json") for t in tools.tools])) < 9000


@pytest.mark.skipif(not TINY, reason="make demo AREA=examples/tiny first")
def test_every_tool_on_the_tiny_area():
    async def steps(c):
        got = {}
        got["areas"] = await ask(c, "areas")
        got["one"] = await ask(c, "areas", name="examples/tiny")
        got["search"] = await ask(c, "search", query="safe crossings for children", area="examples/tiny")
        first = got["search"][0].split("[", 1)[1].split("]", 1)[0]
        got["work"] = await ask(c, "work", id=first, area="examples/tiny")
        got["filter"] = await ask(c, "search", query="parking", area="examples/tiny", since="2026-01", source="news")
        got["currents"] = await ask(c, "currents", area="examples/tiny", months=6)
        got["topic"] = await ask(c, "currents", topic="cargo bikes", area="examples/tiny", months=6)
        got["place"] = await ask(c, "place", what="1", area="examples/tiny")
        got["since"] = await ask(c, "since", date="2026-05", area="examples/tiny")
        return got
    got = talk(steps)
    assert not [k for k, (t, e) in got.items() if e], got
    assert "examples/tiny" in got["areas"][0]
    assert first_ids(got["search"][0])
    assert all("2026" in l for l in got["filter"][0].splitlines() if l.startswith("["))
    assert "Nearest works" in got["work"][0]
    assert "have no names yet" in got["currents"][0]         # three phrases in a row are not offered as a current
    assert "newer than the map" not in "".join(t for t, _ in got.values())


def first_ids(text):
    return [l[1:].split("]")[0] for l in text.splitlines() if l.startswith("[")]


@pytest.mark.skipif(not TINY, reason="make demo AREA=examples/tiny first")
def test_mistakes_say_what_to_do():
    async def steps(c):
        return [await ask(c, "search", query="x y", area="nowhere"), await ask(c, "search", query="bikes", area="examples/tiny", side="Nobody"),
                await ask(c, "search", query="bikes", area="examples/tiny", since="last week"), await ask(c, "work", id="no-such-work", area="examples/tiny"),
                await ask(c, "search", query="  ", area="examples/tiny"), await ask(c, "since", date="2031-01-01", area="examples/tiny")]
    area, side, since, work, blank, late = talk(steps)
    assert area[1] and "The areas are" in area[0]
    assert side[1] and "Its sides are" in side[0]
    assert since[1] and "2026-09" in since[0]
    assert work[1] and "square brackets" in work[0]
    assert blank[1]
    assert not late[1] and "newest work" in late[0]


@pytest.mark.skipif(not VECTORS, reason="the AI map's vectors are not on this machine")
def test_the_ai_map_is_quick_small_and_right():
    asks = {"known": ("search", {"query": "Losing and Reclaiming Control: How People Describe Control Breakdowns"}),
            "off": ("search", {"query": "the history of sourdough bread baking in rural France"}),
            "on": ("search", {"query": "how people supervise AI coding agents"}),
            "currents": ("currents", {}), "topic": ("currents", {"topic": "voice interfaces"}),
            "place": ("place", {"what": "Voice and speech"}), "nowhere": ("place", {"what": "beekeeping"}), "since": ("since", {"date": "2026-11-20", "about": "agents"})}

    async def steps(c):
        t = time.time()
        await ask(c, "areas")
        for _ in range(60):                    # the model and the word index load behind the first call
            await anyio.sleep(.5)
            s = time.time()
            await ask(c, "search", query="warm up")
            if time.time() - s < 1.5:
                break
        out = {"load": time.time() - t}
        for k, (name, args) in asks.items():
            s = time.time()
            out[k] = (*await ask(c, name, **args), time.time() - s)
        return out
    out = talk(steps)
    load = out.pop("load")
    assert load < 40
    for k, (text, err, sec) in out.items():
        assert not err, (k, text)
        assert sec < (2 if os.getloadavg()[0] < os.cpu_count() else 5), (k, sec)     # a busy machine is slower
        assert len(text) < 8000, (k, len(text))          # about 2,000 tokens
    assert first_ids(out["known"][0])[0] == "A8338"
    assert "Hardly" in out["off"][0].splitlines()[1] and "Fit:" not in out["off"][0]       # one verdict
    assert out["nowhere"][0].startswith("Nothing on this map")
    assert "? Yes:" in out["on"][0].splitlines()[1] and "Fit:" not in out["on"][0]
    assert "(z of 2.5 or more)" in out["currents"][0]


@pytest.mark.parametrize("area", ["ai-discourse", "hn", "hn-ml", "urbanism", "tools-for-thought"])
def test_every_tool_on_every_built_area(area):
    folder = os.path.join(ROOT, "corpus" if area == "ai-discourse" else f"runs/{area}")
    if not os.path.exists(os.path.join(folder, "map.json")) or (area == "ai-discourse" and not VECTORS):
        pytest.skip("not built here")

    async def steps(c):
        got = {"areas": await ask(c, "areas"), "one": await ask(c, "areas", name=area)}
        got["search"] = await ask(c, "search", query="what people say about housing and work", area=area)
        got["currents"] = await ask(c, "currents", area=area)
        got["topic"] = await ask(c, "currents", topic="energy", area=area)
        got["past"] = await ask(c, "currents", area=area, page=99)
        place = got["one"][0].split("Regions: ", 1)[1].split(";", 1)[0].rsplit(" (", 1)[0].split(" ", 1)
        got["place"] = await ask(c, "place", what=place[0], area=area)
        got["by_name"] = await ask(c, "place", what=place[1], area=area)
        got["odd"] = await ask(c, "place", what="zither tuning", area=area)
        got["work"] = await ask(c, "work", id=first_ids(got["search"][0])[0], area=area)
        got["since"] = await ask(c, "since", date="2026-11-25", area=area)
        return got
    got = talk(steps)
    assert not [k for k, (t, e) in got.items() if e], got
    for k, (t, _) in got.items():
        assert len(t) < 9500, (k, len(t))
        assert "Traceback" not in t and " nan" not in t, (k, t)
    assert "what moves" in got["currents"][0] or "cannot carry trends" in got["currents"][0]
    assert got["odd"][0].startswith("Nothing on this map")
    assert "no page 99" in got["past"][0] or "cannot carry trends" in got["past"][0]
