# pipeline

Notes and one check about the pipeline as a whole. The pipeline's code is not here: the stages are in
`scripts/corpus/` and the `Makefile` at the root runs them.

## What is in it

- `PUBLISHED.md`: what the public repository carries, what it does not, and why. `tests/test_repo_front.py` checks
  that every path it lists as published exists.
- `parity.py`: the regression check. It runs the page build (`atlas-v3/build.py`), recomputes the page's numbers
  with separate code (`atlas-v3/checks/recompute.py`), compares the committed labels with their hashes, and compares
  the page data with a baseline. Its docstring lists the flags.
- `golden-hashes.json`: the sha256 of the baseline files. `parity.py` falls back to it when the baseline folder
  (`attic/golden-2026-12-05/`, local only) is missing.
- `determinism-refit.json`: the result of fitting the map and the currents twice on the same inputs
  (`parity.py --refit`, 5 Dec 2026).
- `DESIGN.md`: a design plan for the pipeline from December 2026: 14 stages, one adapter per kind of source, one
  `area.yaml` per area. Most of it is not built yet. Its first lines say which steps are done.
- `PUBLISHING.md`: an older working note on the same subject as `PUBLISHED.md`. Local only; `PUBLISHED.md` is the
  rule.

## What runs it

- `make check` runs `parity.py --check`: the build, the recompute, the label hashes and the guards, with no baseline
  comparison. Every `make build` and `make update` ends with it.
- `make parity` runs `parity.py` in full, with the baseline comparison.

## Where to go next

- The stages and their order: `scripts/README.md` and the root `README.md`, section "Run".
- What each stage writes and why: `corpus/README.md`.
- What defines an area: `areas/README.md`.
