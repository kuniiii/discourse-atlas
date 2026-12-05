# The AI Discourse Atlas pipeline, in run order. Every target is free and needs no key, except `paid`.
#
#   make fetch      public sources into corpus/raw/ (slow: polite rate limits; months already on disk are skipped)
#   make enrich     Hacker News text (self text, linked page, top comments) into research/hn-text/ (slow, polite)
#   make build      corpus -> phrases -> embed -> space -> map -> stranded -> currents -> page -> checks
#   make page       only the page and its checks, from the committed corpus files (seconds)
#   make test       the offline unit tests (seconds; `uv sync --frozen` installs pytest with the dev group)
#   make paid ALLOW_PAID=1   the Jev steps (costs cents; needs JEV_API_KEY): about-AI answers and paper labels
#
# The phrase review and the names of regions, clusters and currents are a model's judgement, committed under
# areas/ai-discourse/labels/; a rebuild reuses them, and the guards stop the build when they no longer fit.
# Steps marked heavy run inside a memory cap (CAP, Linux with systemd; set CAP= to run without it).

PY  ?= .venv/bin/python -I
CAP ?= systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10
SPACE = space-gemma-rich-full-coral0.3.npy

.PHONY: fetch enrich build corpus phrases embed space map stranded currents page check paid test

fetch:
	$(PY) scripts/corpus/fetch_history.py hn
	$(PY) scripts/corpus/fetch_history.py arxiv
	$(PY) scripts/corpus/fetch_venues.py
	$(PY) scripts/corpus/fetch.py uist
	$(PY) scripts/corpus/fetch.py yc
	$(PY) scripts/corpus/fetch_podcasts.py
	@echo "Talks come from the frozen seed and the cached corpus/raw/spoken files (fetch_spoken.py needs --allow-terms-risk)."

enrich:
	$(PY) scripts/corpus/fetch_hn_text.py hn
	$(PY) scripts/corpus/fetch_hn_text.py links
	$(PY) scripts/corpus/fetch_hn_text.py build

build: corpus phrases embed space map stranded currents page

corpus:
	$(PY) scripts/corpus/build_corpus.py
	$(PY) scripts/corpus/counts.py

# phrase_candidates.py and phrase_review_prep.py make review files for new candidates; the review itself is a model's
# (labels/review-out-*.tsv). Candidates without a review are not kept.
phrases:
	$(CAP) $(PY) scripts/corpus/build_phrases.py

embed:   # heavy: about 95 minutes on CPU, peak about 3.6 GB
	$(CAP) $(PY) scripts/corpus/embed_rich.py

space:
	$(CAP) $(PY) scripts/corpus/make_space.py

map:     # heavy
	$(CAP) $(PY) scripts/corpus/build_map.py --space $(SPACE)

stranded:
	$(CAP) $(PY) scripts/corpus/fix_stranded.py

currents:
	$(CAP) $(PY) scripts/corpus/build_currents.py

page: check

check:   # atlas-v3/build.py (with names_guard), recompute.py, the label hashes, then data.json against the golden copy
	$(CAP) $(PY) pipeline/parity.py

test:
	$(PY) -m pytest

paid:
ifneq ($(ALLOW_PAID),1)
	$(error the Jev steps cost money: run `make paid ALLOW_PAID=1` with JEV_API_KEY set)
endif
	$(PY) scripts/corpus/jev_ai_test.py raw --allow-paid
	$(PY) scripts/corpus/jev_ai_test.py all --allow-paid
	$(PY) scripts/corpus/jev_contribution.py --allow-paid
