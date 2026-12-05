"""build_corpus.decide_ai (the word rule OR Jev) and why_out (the clean-up), on small dicts."""
import pytest

from build_corpus import ai_only, decide_ai, why_out


def item(**kw):
    return {"id": "X1", "lens": "research", "source_group": "CHI", "ai": False} | kw


@pytest.mark.parametrize("word,p,want_ai,want_by", [
    (True, None, True, "word rule"),
    (False, 0.5, True, "Jev"),                # the threshold counts
    (False, 0.49, False, None),
    (True, 0.9, True, "word rule and Jev"),
    (False, None, False, None),
])
def test_decide_ai_by_id(word, p, want_ai, want_by):
    jev = {} if p is None else {"X1": {"yes": p}}
    r = decide_ai(item(ai=word), jev, {})
    assert (r["ai"], r["ai_by"], r["ai_word"], r["jev_p"]) == (want_ai, want_by, word, p)


def test_history_items_look_up_by_source_key():
    r = decide_ai(item(source_key="arxiv:2501.1"), {"X1": {"yes": 0.1}}, {"arxiv:2501.1": {"yes": 0.8}})
    assert r["ai"] is True and r["jev_p"] == 0.8


def test_seed_talks_are_ai_by_event():
    r = decide_ai(item(lens="talks", ai=True), {}, {})
    assert r["ai_by"] == "event"
    r = decide_ai(item(lens="talks", ai=True, taken_whole=True), {}, {})
    assert r["ai_by"] == "word rule"


@pytest.mark.parametrize("r,want", [
    (item(source_kind="Bluesky", lens="news", source_group="Bluesky"), "social post from a personal list, not an AI source"),
    (item(lens="news", source_group="Simon Willison"), "newsletter post from a personal feed list"),
    (item(lens="news", source_group="Hacker News", ai=True), None),
    (item(lens="news", source_group="Hacker News"), "not about AI by the word rule or Jev, in a source meant to hold AI items"),
    (item(lens="yc", source_group="Y Combinator"), "not about AI by the word rule or Jev, in a source meant to hold AI items"),
    (item(source_group="CHI"), "not about AI by the word rule or Jev, in a source meant to hold AI items"),
    (item(source_group="UIST"), None),                     # UIST stays whole
    (item(lens="talks", source_group="Figma Config"), None),   # design conferences stay whole
    (item(lens="podcasts", source_group="Lenny"), None),
])
def test_why_out(r, want):
    assert why_out(r) == want


def test_ai_only_sources():
    assert ai_only(item(source_group="arXiv")) and not ai_only(item(source_group="UIST"))
