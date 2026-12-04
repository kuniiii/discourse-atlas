#!/bin/sh
# Rebuild everything in data/derived/ from data/ (about 2 minutes, peak memory about 0.6 GB).
# Needs the project venv: uv venv .venv && uv pip install --python .venv/bin/python numpy scipy scikit-learn umap-learn
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
$PY scripts/build_items.py            # items.json, abstracts.json, news_text.json
$PY scripts/explore_space.py          # space_eval.json (how the meaning space was chosen)
$PY scripts/build_layout.py           # layout.json, layout_titles.json, neighbors.json
$PY scripts/build_terms.py            # terms.json, theme_terms.json
$PY scripts/build_currents_index.py   # currents_index.json
$PY scripts/check_derived.py          # sanity checks
