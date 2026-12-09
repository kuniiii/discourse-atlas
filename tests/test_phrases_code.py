"""The phrase rule of a generic area (scripts/corpus/phrases_code.py): cleaning, joining forms, choosing."""
import numpy as np

import phrases_code as pc


def test_clean_takes_links_code_and_formulas_out():
    t = pc.clean("Show HN: See https://example.org/a/b.html and `rm -rf` or $x^2$ in src/app/main.py by a@b.org, my_var, load()")
    for junk in ("http", "example", "rm", "x^2", "main", "@", "my_var", "load", "Show"):
        assert junk not in t, (junk, t)
    assert pc.clean("The U.S. and the U.K.").split() == ["The", "US", "and", "the", "UK"]


def test_keys_join_plural_hyphen_and_case():
    assert pc.key_of(["Open-Source", "Models"]) == pc.key_of(["open", "source", "model"]) == "open source model"
    assert pc.key_of(["LLMs"]) == "llm" and pc.key_of(["cities"]) == "city"
    assert pc.singular("Kubernetes") == "Kubernetes" and pc.singular("bus") == "bus" and pc.singular("analysis") == "analysis"


def test_candidates_end_in_a_noun_and_skip_stop_words():
    words = ["new", "bike", "lanes", ".", "fast", "Python", "3.14", "in", "2025"]
    tags = ["ADJ", "NOUN", "NOUN", "PUNCT", "ADJ", "PROPN", "NUM", "ADP", "NUM"]
    got = {" ".join(w) for w in pc.candidates(words, tags, 3, pc.EDGE)}
    assert got == {"bike", "lanes", "bike lanes", "Python", "fast Python", "Python 3.14", "fast Python 3.14"}


def test_choose_drops_a_word_that_is_in_items_about_anything():
    rng = np.random.default_rng(0)
    a, b = np.eye(8)[0], np.eye(8)[1]
    X = np.vstack([a + rng.normal(0, .05, 8) for _ in range(20)] + [b + rng.normal(0, .05, 8) for _ in range(20)])
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    ids = [f"i{n}" for n in range(40)]
    per = {i: [["tram"]] if n < 10 else [] for n, i in enumerate(ids)}
    for n in (0, 1, 2, 3, 4, 20, 21, 22, 23, 24):
        per[f"i{n}"] = per[f"i{n}"] + [["matter"]]
    rows, why = pc.choose(per, {"min_items": 4, "max_share": 0.5}, X, ids)
    assert [r[0] for r in rows] == ["tram"] and why["in items about anything"] == 1


def test_choose_keeps_the_longer_of_two_phrases_for_the_same_items():
    per = {f"i{n}": [["language"], ["model"], ["language", "model"]] if n < 6 else [["model"]] if n < 12 else [] for n in range(40)}
    rows, _ = pc.choose(per, {"min_items": 4, "max_share": 0.5})
    assert [r[0] for r in rows] == ["model", "language model"]
