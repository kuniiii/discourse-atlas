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
    got = {" ".join(w) for w, _ in pc.candidates(words, tags, 3, pc.EDGE)}
    assert got == {"bike", "lanes", "bike lanes", "Python", "fast Python", "Python 3.14", "fast Python 3.14"}


def test_new_york_is_a_name_and_a_new_york_thing_is_not_new():
    got = {" ".join(w) for w, _ in pc.candidates(["New", "York", "subway", "new", "lanes"], ["PROPN", "PROPN", "NOUN", "ADJ", "NOUN"], 2, pc.EDGE)}
    assert "New York" in got and "new lanes" not in got and "York" in got


def test_a_word_may_end_a_phrase_and_not_be_one():
    got = {" ".join(w) for w, _ in pc.candidates(["climate", "change", "process"], ["NOUN", "NOUN", "NOUN"], 2, pc.EDGE)}
    assert got == {"climate", "climate change"}


def test_choose_drops_a_word_that_is_in_items_about_anything():
    rng = np.random.default_rng(0)
    X = np.vstack([np.eye(8)[n // 30] + rng.normal(0, .05, 8) for n in range(120)])
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    ids = [f"i{n}" for n in range(120)]
    per = {i: [([f"tram{n // 5}"], True)] for n, i in enumerate(ids)}        # 24 words, each in five items of one kind
    for n in (0, 1, 31, 32, 61, 62, 91, 92):
        per[f"i{n}"] = per[f"i{n}"] + [(["matter"], True)]                  # and one in items of every kind
    rows, why = pc.choose(per, {"min_items": 4, "max_share": 0.5, "general_share": 0.04}, X, ids)
    assert len(rows) == 24 and "matter" not in [r[0] for r in rows] and why["in items about anything"] == 1


def test_choose_keeps_the_longer_of_two_phrases_for_the_same_items():
    per = {f"i{n}": [(["language"], False), (["model"], True), (["language", "model"], True)] if n < 6 else [(["model"], True)] if n < 12 else [] for n in range(40)}
    rows, _ = pc.choose(per, {"min_items": 4, "max_share": 0.5})
    assert [r[0] for r in rows] == ["model", "language model"]


def test_choose_leaves_out_a_word_that_only_starts_longer_phrases():
    per = {f"i{n}": [(["raspberry"], False), (["raspberry", "pie"], n % 2 == 0)] if n < 8 else [] for n in range(40)}
    rows, why = pc.choose(per, {"min_items": 4, "max_share": 0.5})
    assert [r[0] for r in rows] == ["raspberry pie"] and why["only the start of longer phrases"] == 1
