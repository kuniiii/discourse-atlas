# tests

The offline unit tests of the pipeline. `make test` runs them with pytest (set up in `pyproject.toml`). They never
touch the network.

## What is in it

- `conftest.py`: puts `scripts/corpus/` and `scripts/` on the import path. It stops the run when a test, or anything
  a test imports, pulls in a fetcher (`fetch_*`) or the rate limiter.
- `fixtures/`: five hand-written source samples for `test_parse.py`: an arXiv page, a Crossref answer, a news search
  answer, a linked page and a podcast feed.
- 25 test files, by subject:
  - What enters the corpus: `test_ai_flag.py`, `test_select.py`, `test_sources.py`, `test_window.py`,
    `test_sampling.py`, `test_twins.py`.
  - Parsing and keys: `test_parse.py`, `test_keys.py`.
  - Phrases, currents and the map: `test_phrase_rules.py`, `test_log_odds.py`, `test_currents_graph.py`,
    `test_stranded.py`.
  - Areas with an `area.yaml` alone: `test_area_fetch.py` (the fetch stage with a stand-in for the network, then the
    stages up to the text), `test_area_parse.py`, `test_topic_rules.py`, `test_phrases_code.py`, `test_area_names.py`,
    `test_area_resume.py`.
  - Guards: `test_label_guards.py`, `test_leak_guard.py`, `test_offline_guard.py`, `test_preflight.py`.
  - The whole pipeline on the tiny area: `test_demo.py`, the same run as `make demo AREA=examples/tiny`.
  - What a visitor meets first: `test_repo_front.py` reads the root `README.md`, the `Makefile`, `NOTICE` and
    `pipeline/PUBLISHED.md` and checks what they promise.

## Tests that live elsewhere

- The site and release tests are in `scripts/launch/` (`test_public_build.py`, `test_release.py`,
  `test_data_checks.py`, `picks.test.mjs`). `make launch-check` runs them.
- The checks of the map page are in `atlas-v4/checks/`. See `atlas-v4/README.md`.
- The recompute of the page's numbers is `atlas-v3/checks/recompute.py`. `make check` runs it.

Where to go next: the code under test is in `scripts/corpus/` (`scripts/README.md`).
