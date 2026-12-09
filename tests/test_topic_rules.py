"""The word rule of a generic area (scripts/corpus/topic_rules.py)."""
import pytest

import topic_rules as tr


def item(title, text=""):
    return {"title": title, "text": text}


def test_all_keeps_everything():
    assert tr.judge(None, item("x")) is None and tr.judge({"rule": "all"}, item("x")) is None


def test_whole_words_case_and_star():
    rule = {"rule": "words", "include": ["bike lane*", "=BART", "cycl*"], "exclude": ["bicycle day"]}
    assert tr.judge(rule, item("New Bike-Lanes for the town")) is None
    assert tr.judge(rule, item("Cyclists win")) is None
    assert tr.judge(rule, item("BART adds trains")) is None
    assert tr.judge(rule, item("Bart adds trains")) is not None          # "=" keeps the case
    assert tr.judge(rule, item("A recycled idea")) is not None           # not inside a word
    assert "bicycle day" in tr.judge(rule, item("Cycling on Bicycle Day"))


def test_fields_and_min_hits():
    rule = {"rule": "words", "include": ["tram", "bus"], "min_hits": 2, "fields": ["title"]}
    assert tr.judge(rule, item("Tram and bus")) is None
    assert tr.judge(rule, item("Tram", "bus")) is not None


def test_unknown_rule_stops():
    with pytest.raises(SystemExit):
        tr.judge({"rule": "magic"}, item("x"))
