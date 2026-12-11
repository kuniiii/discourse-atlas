"""Is this question covered by this map? The line at the top of search's answer (atlas_mcp/cover.py), on the AI map."""
import pytest

from test_public_mcp import VECTORS, ask, talk

COVERED = ["How do people review code that a coding agent wrote?", "How should an AI agent show its uncertainty to the person who relies on it?", "How are teams evaluating LLM agents in production?"]
NOT = ["How should a city lay out protected bike lanes at junctions?", "Which tax rules apply to a holiday home in Portugal?", "How do sourdough starters change with flour type?"]
PART = ["Using language models to plan tram timetables in mid-sized cities", "Programming CNC lathes with G-code and an AI assistant"]


@pytest.mark.skipif(not VECTORS, reason="the AI map's vectors are not on this machine")
def test_the_line_says_when_not_to_rely_on_the_map():
    async def steps(c):
        return {q: (await ask(c, "search", query=q))[0] for q in COVERED + NOT + PART + ["sensemaking"]}
    got = talk(steps)
    head = {q: next((l for l in t.split("\n")[:2] if l.startswith("Covered by this map?")), "") for q, t in got.items()}
    assert all("? Yes:" in head[q] for q in COVERED), head
    assert all("? Hardly:" in head[q] and "look elsewhere" in head[q] for q in NOT), head
    assert all("? In part:" in head[q] for q in PART), head
    assert "so look elsewhere for that" in head[PART[0]]        # for the trams and their timetables
    assert all("no work comes" not in head[q] for q in PART), head        # "in part" and "none" are two verdicts
    assert head["sensemaking"] == ""                # a subject of a word or two is counted in the first line already
