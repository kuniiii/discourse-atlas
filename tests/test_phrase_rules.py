"""Phrase rules: the plural rule (phrase_candidates.singular) and its repairs (HEADFIX in the area lexicon) must agree;
fix_key, phrase_rx, and the disambiguate rule."""
import pytest

import build_phrases as B
from phrase_candidates import singular

# the plural each HEADFIX key comes from: singular() must still produce the key, and fix_key must repair it.
# A new HEADFIX entry needs a row here.
PLURAL_OF = {"biase": "biases", "quizz": "quizzes", "siz": "sizes", "mytho": "mythos", "postgre": "postgres",
             "ainew": "ainews", "saa": "saas", "analyse": "analyses", "neurip": "neurips", "politic": "politics",
             "proxemic": "proxemics", "live": "lives"}


def test_every_headfix_key_has_a_plural_row():
    assert set(PLURAL_OF) == {k for k, v in B.HEADFIX.items() if k != v}


@pytest.mark.parametrize("key,plural", sorted(PLURAL_OF.items()))
def test_singular_still_breaks_it_and_fix_key_repairs_it(key, plural):
    assert singular(plural) == key
    assert B.fix_key("data " + singular(plural)) == "data " + B.HEADFIX[key]


def test_live_alone_stays_live():
    assert B.fix_key("live") == "live"            # "live" (a live demo) is a word of its own
    assert B.fix_key("work live") == "work life"
    assert B.fix_key("everyday live") == "everyday life" and B.fix_key("ai-native") == "ai native"


@pytest.mark.parametrize("w,want", [("agents", "agent"), ("studies", "study"), ("boxes", "box"), ("analysis", "analysis"),
                                     ("class", "class"), ("bus", "bus"), ("evals", "evals"), ("gas", "gas"), ("its", "its")])
def test_singular(w, want):
    assert singular(w) == want


@pytest.mark.parametrize("key,text,hit", [
    ("coding agent", "two coding agents work", True),
    ("coding agent", "coding-agent", True),
    ("coding agent", "decoding agents", False),             # no match inside a word
    ("coding agent", "coding agentic", False),
    ("user study", "three user studies", True),
    ("user study", "user study.", True),
    ("llm", "llms and more", True),
    ("llm", "allm", False),
])
def test_phrase_rx(key, text, hit):
    assert bool(B.phrase_rx(key).search(text)) is hit


RULE = {"key": "cursor", "pattern": r"(?<![A-Za-z0-9])Cursor(?![A-Za-z])",
        "near": {"lenses": ["research"], "pattern": r"\b(IDEs?|Windsurf|coding)\b", "chars": 100}}


@pytest.mark.parametrize("r,keep", [
    ({"lens": "talks", "title": "Shipping with Cursor", "text": ""}, True),
    ({"lens": "talks", "title": "Move the cursor", "text": ""}, False),          # lower case: the pointer
    ({"lens": "research", "title": "Bubble Cursor revisited", "text": "Pointing at targets."}, False),
    ({"lens": "research", "title": "Developers in IDEs like Cursor and Windsurf", "text": ""}, True),
])
def test_disambiguate(r, keep):
    assert B.keeps_meaning(RULE, r) is keep
