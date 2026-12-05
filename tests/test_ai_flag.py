"""The about-AI word rule (build_corpus.ai_flag): strong words count alone; weak words (embedding, inference, agent,
fine-tuning, computer vision, ...) need a second, different signal."""
import pytest

from build_corpus import ai_flag

CASES = [  # (text, about AI by the word rule)
    ("A large language model for code review", True),
    ("Using ChatGPT in a writing class", True),
    ("Human-AI collaboration in design teams", True),
    ("Our NLP pipeline for clinical notes", True),
    ("Retrieval-augmented generation for search", True),
    ("Vibe coding with Claude Code", True),
    ("Building an MCP server for your docs", True),
    ("We study haptic embedding of textures", False),        # weak word alone
    ("Statistical inference in survey research", False),     # weak word alone
    ("Software agents negotiate prices", False),             # weak word alone
    ("A transformers-based parser", False),                  # weak word alone
    ("Fine-tuning and inference at scale", True),            # two different weak words
    ("Embedding and inference costs", True),
    ("A study of sidewalk accessibility", False),
    ("", False),
]


@pytest.mark.parametrize("text,want", CASES)
def test_word_rule(text, want):
    assert ai_flag(text)[0] is want


def test_why_lists_the_words_found():
    assert ai_flag("Agentic coding with LLMs")[1] == ["agentic", "LLMs"]
    assert ai_flag("nothing here")[1] == []


def test_texts_are_joined():
    assert ai_flag("Statistical inference", None, "with embeddings")[0] is True


# Known faults: fixing them changes the corpus and the map, so the code change waits for the maintainer's go.
@pytest.mark.xfail(strict=True, reason="one weak word in two forms (agent, agents) counts as two signals")
def test_one_weak_word_in_two_forms_is_one_signal():
    assert ai_flag("An agent and two agents walk into a bar")[0] is False


@pytest.mark.xfail(strict=True, reason="bare MCP also means the metacarpophalangeal joint")
def test_bare_mcp_is_not_enough():
    assert ai_flag("MCP joint flexion in hand rehabilitation")[0] is False
