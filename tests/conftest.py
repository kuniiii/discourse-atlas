"""Shared set-up for the offline unit tests (`make test`).

Puts scripts/corpus and scripts/ on sys.path so the tests import the pipeline modules by name, and stops the run if
any test (or anything it imports) pulled in a fetcher (fetch_*) or the rate limiter (polite): the tests must never
touch the network, and importing a fetcher is how a test would start to.
"""
import pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
for p in (ROOT / "scripts" / "corpus", ROOT / "scripts", ROOT / "atlas-v3"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))


def _network_modules():
    return sorted(m for m in sys.modules if m.split(".")[-1].startswith("fetch_") or m.split(".")[-1] in ("fetch", "polite"))


def pytest_collection_finish(session):
    bad = _network_modules()
    if bad:
        raise RuntimeError(f"tests imported network modules: {bad}; test the parse_* modules instead")


def pytest_sessionfinish(session, exitstatus):
    bad = _network_modules()
    if bad:
        print(f"\nERROR: tests imported network modules: {bad}")
        session.exitstatus = 1
