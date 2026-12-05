"""The guard in conftest.py: no fetcher and no rate limiter may be imported by the tests."""
import sys

import conftest


def test_no_network_module_loaded():
    assert conftest._network_modules() == []


def test_guard_sees_a_fetcher(monkeypatch):
    monkeypatch.setitem(sys.modules, "fetch_history", object())
    assert conftest._network_modules() == ["fetch_history"]
