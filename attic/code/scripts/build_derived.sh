#!/bin/sh
# In the attic since 5 Dec 2026: build_corpus.py reads the frozen seed (labels/seed-2026-11-30.jsonl) and nothing
# calls this any more. It rebuilt data/derived/items.json, abstracts.json and news_text.json from data/ (round 1). The other round-1 steps (explore_space, build_layout, build_terms,
# build_currents_index, check_derived) moved to attic/code/scripts/ on 5 Dec 2026 (pipeline/DESIGN.md, step 3).
# Needs the project venv: uv venv .venv && uv pip install --python .venv/bin/python numpy scipy scikit-learn umap-learn
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
$PY scripts/build_items.py            # items.json, abstracts.json, news_text.json
