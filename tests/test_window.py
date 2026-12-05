"""window.py and paths.py: the window and the area come from config, not from code."""
import datetime, sys

import paths
import window


def test_window_matches_the_committed_outputs():
    assert window.MONTHS[0] == "2025-01" and window.MONTHS[-1] == "2026-11" and len(window.MONTHS) == 23
    assert window.QUARTERS == [f"{y}-Q{q}" for y in (2025, 2026) for q in range(1, 5)]
    assert window.YEARS == ["2025", "2026"] and window.LABEL == "Jan 2025 to Nov 2026"


def test_months_across_a_year_end():
    assert list(window.months(datetime.date(2025, 11, 5), datetime.date(2026, 2, 1))) == [(2025, 11), (2025, 12), (2026, 1), (2026, 2)]


def test_in_window():
    assert window.in_window("2025-01-01") and window.in_window("2026-11-30") and window.in_window("2026-11")
    assert not window.in_window("2024-12-31") and not window.in_window("2026-12-01")


def test_area_argument_is_taken_out_of_argv():
    argv = ["x.py", "--area", "tiny", "--other"]
    assert paths._take_area_arg(argv) == "tiny" and argv == ["x.py", "--other"]
    argv = ["x.py", "--area=tiny"]
    assert paths._take_area_arg(argv) == "tiny" and argv == ["x.py"]
    assert paths._take_area_arg(["x.py"]) is None


def test_user_agent_refuses_without_one(monkeypatch):
    monkeypatch.delenv("DAP_USER_AGENT", raising=False)
    monkeypatch.setattr(paths, "config", lambda: {"fetch": {}})
    try:
        paths.user_agent("t")
    except SystemExit as e:
        assert "fetch.user_agent is not set" in str(e)
    else:
        raise AssertionError("no refusal")
    monkeypatch.setenv("DAP_USER_AGENT", "me/1")
    assert paths.user_agent("t") == "me/1 (t)"
