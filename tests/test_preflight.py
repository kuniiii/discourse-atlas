import pytest

from preflight import missing, need


def test_missing_names_each_absent_input(tmp_path):
    (tmp_path / "a.json").write_text("{}")
    (tmp_path / "raw").mkdir()
    (tmp_path / "raw" / "2025-01.json").write_text("{}")
    got = missing([("a.json", "make a"), ("b.json", "make b"), ("raw/*.json", "make fetch"), ("hn/*.json", "make fetch")], tmp_path)
    assert got == [("b.json", "make b"), ("hn/*.json", "make fetch")]


def test_need_exits_with_targets(tmp_path):
    with pytest.raises(SystemExit) as e:
        need("stage.py", [("x.json", "make x")], tmp_path)
    assert "stage.py cannot start" in str(e.value) and "x.json" in str(e.value) and "make x" in str(e.value)
