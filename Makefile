# The Discourse Atlas pipeline, in run order. Every target is free and needs no key, except `paid`.
#
# Work from a fresh clone (the repository carries no fetched text):
#   make serve      the map page at http://127.0.0.1:$(PORT)/ (PORT=8000 by default). Needs Python 3 and Node: it builds
#                   atlas-v4/index.html from the shipped data when the file is missing, then serves atlas-v4/
#   make test       the offline unit tests (about 30 s, with the tiny demo). Needs `uv sync --frozen` (it installs pytest)
#   make atlas AREA=hn   any area under areas/, from its sources to its map, in runs/<area>/ (docs/NEW-AREA.md). Network,
#                   and the embedding model for areas that are not frozen
#   make demo AREA=examples/tiny   another area from its committed fixtures to runs/<area>/export/atlas.v1.json (offline).
#                   Needs `uv sync --frozen`
#
# Need the sources fetched again (network, slow; README: What works from a clone, and what needs a rebuild):
#   make fetch      public sources into corpus/raw/ (slow: polite rate limits; months already on disk are skipped)
#   make enrich     Hacker News text (self text, linked page, top comments) into research/hn-text/ (slow, polite)
#   make build      corpus -> phrases -> embed -> space -> map -> stranded -> currents -> segments -> check.
#                   Needs fetch and enrich first, and the talk text caches (README: Talks)
#   make update     corpus -> phrases -> place -> stranded -> currents -> segments -> check: new items on the frozen map (area.yaml
#                   map.fit_keys), no refit, so groups and names stay (place: embed only new items, place_new.py).
#                   Needs a finished build (corpus/work/)
#   make page       the page data and its checks (the same as check). Needs the built corpus (corpus/items.jsonl and
#                   corpus/work/), which a fresh clone does not have
#   make check      atlas-v3/build.py (with names_guard), recompute.py, the label hashes and guards, and poster-check.
#                   Needs the built corpus
#   make poster-check   fails when the map's poster or the home card's map (atlas-v4/poster.webp, og-map.webp) is older
#                   than the data or code that draws the first frame (scripts/launch/check_poster.mjs). Needs Node
#   make parity     check, then data.json against the maintainer's golden copy (a regression check for his data).
#                   Needs the built corpus; without the golden copy it compares with pipeline/golden-hashes.json
#   make browser-check   the browser checks of the atlas-v3 page (Node 22; npm ci, then verify.mjs on its own local server).
#                   Needs the built atlas-v3 page; the checks of the atlas-v4 page are in atlas-v4/README.md
#   make export DEST=../atlas-public   a narrow copy of the tree from the allowlist in scripts/export_public.py, with a
#                   leak scan (pipeline/PUBLISHED.md). Needs git; publishing anything needs the maintainer's OK
#   make launch-check   the step before a deploy: poster-check, the picks tests, recompute.py, the launch unit tests, the Method page's
#                   check and, when public-site/ is built, its page check; stops at the first failure. Needs Node,
#                   the built corpus and `uv sync --frozen`
#   make paid ALLOW_PAID=1   the Jev steps (costs cents; needs JEV_API_KEY): about-AI answers and paper labels
#
# Not targets: the phrase review and the names of regions, places and currents are a model's judgement, committed
# under areas/ai-discourse/labels/; a rebuild reuses them, and the guards stop the build when they no longer fit.
#
# Options:
#   ALLOW_MISSING_RAW=1  build the corpus without corpus/raw/hn, arxiv-hc or venues (keeps the seed's samples; differs)
#   NO_SPOKEN_TEXT=1     build the corpus without the YouTube text cache (talks keep titles only; differs; README: Talks)
#   RICH_HN_MODE=none    embed news items by title only when research/hn-text/ is missing (`make enrich` makes it)
#   CAP=                 run the heavy steps without the memory cap (the default uses systemd-run when it exists)
#   AREA=name            another area under areas/ (README: Another area)

# the area under areas/ (area.yaml, lexicon/, labels/); ai-discourse writes to corpus/ and atlas-v3/ (data.json;
# atlas-v4/build.py --data makes the map page's atlas.v1.json with the same data code), any other area to
# runs/<area>/ (scripts/corpus/paths.py)
AREA ?= ai-discourse
export DAP_AREA := $(AREA)
PY   ?= .venv/bin/python -I
CAP  ?= $(if $(shell command -v systemd-run 2>/dev/null),systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10,)
PORT ?= 8000
ALLOW_MISSING_RAW ?=
NO_SPOKEN_TEXT ?=
SPACE = space-gemma-rich-full-coral0.3.npy
CORPUS_FLAGS = $(if $(ALLOW_MISSING_RAW),--allow-missing-raw) $(if $(NO_SPOKEN_TEXT),--no-spoken-text)

.PHONY: atlas graph names poster-check segments update place demo fetch enrich build corpus phrases embed space map stranded currents page check parity serve test browser-check export paid launch-check

fetch:
	$(PY) scripts/corpus/fetch_history.py hn
	$(PY) scripts/corpus/fetch_history.py arxiv
	$(PY) scripts/corpus/fetch_venues.py
	$(PY) scripts/corpus/fetch.py uist
	$(PY) scripts/corpus/fetch.py yc
	$(PY) scripts/corpus/fetch_podcasts.py
	@echo "Talks come from the frozen seed and the cached corpus/raw/spoken files (fetch_spoken.py needs --allow-terms-risk; README: Talks)."

enrich:
	$(PY) scripts/corpus/fetch_hn_text.py hn
	$(PY) scripts/corpus/fetch_hn_text.py links
	$(PY) scripts/corpus/fetch_hn_text.py build

build: corpus phrases embed space map stranded currents segments check

# the frozen map (area.yaml map.fit_keys): items that are not in the fit are embedded alone and placed on it
update: corpus phrases place stranded currents segments check

place:   # heavy-ish: embeds only the items without a saved row, then places them (place_new.py)
	$(CAP) $(PY) scripts/corpus/embed_rich.py --add-new
	$(CAP) $(PY) scripts/corpus/place_new.py

corpus:
	$(PY) scripts/corpus/build_corpus.py $(CORPUS_FLAGS)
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

# podcast segments (scripts/corpus/podcast_segments.py): an episode stays one dot and is also listed in each cluster
# that holds 15% or more of its chaptered time, by the committed Jev labels (labels/podcast-segment-labels.json); a
# new chapter needs `scripts/corpus/podcast_segments.py label --allow-paid` (cents) and counts for nothing until then
segments:
	$(PY) scripts/corpus/podcast_segments.py build
	$(PY) scripts/corpus/podcast_segments.py check

page: check

check:   # atlas-v3/build.py (with names_guard), recompute.py, the label hashes; no golden comparison
	node scripts/launch/check_poster.mjs
	$(CAP) $(PY) pipeline/parity.py --check

# the poster and the home card's map are pictures of the first frame (scripts/launch/poster.mjs takes them in a browser):
# a hash of each input, kept in atlas-v4/poster.json, must still match
poster-check:
	node scripts/launch/check_poster.mjs

parity:  # check, then atlas-v3/data.json against the golden copy (or pipeline/golden-hashes.json)
	$(CAP) $(PY) pipeline/parity.py

# the map page (atlas-v4). System Python and Node are enough: no .venv, no corpus. The page is built only when it is
# missing, so a page built with other flags (build.py --compass) is served as it is.
serve:
	@test -f atlas-v4/index.html || (cd atlas-v4 && python3 build.py)
	@echo "open http://127.0.0.1:$(PORT)/ (Ctrl-C stops it)"
	python3 -m http.server $(PORT) --bind 127.0.0.1 --directory atlas-v4

test:    # the tiny demo test fits a small UMAP: under the cap too
	$(CAP) $(PY) -m pytest

browser-check:
	cd atlas-v3/checks && npm ci && node verify.mjs

# the step before a deploy: each line must pass before the next runs. recompute.py reads the built corpus; the page
# check reads the built site (scripts/launch/build_site.py) and is skipped, with a line that says so, when it is missing
launch-check:
	node scripts/launch/check_poster.mjs
	node --test scripts/launch/picks.test.mjs
	$(CAP) $(PY) atlas-v4/checks/recompute.py
	$(CAP) $(PY) -m pytest scripts/launch/test_public_build.py scripts/launch/test_release.py scripts/launch/test_data_checks.py
	$(CAP) $(PY) scripts/launch/check_method.py
	@if [ -d public-site ]; then echo "$(PY) scripts/launch/check_pages.py public-site --launch --keep-noindex"; \
	  $(PY) scripts/launch/check_pages.py public-site --launch --keep-noindex; \
	else echo "public-site/ is not built: check_pages.py skipped"; fi

# any area with an area.yaml (docs/NEW-AREA.md): fetch to the page, in runs/<area>/. A stage with nothing new to read is
# skipped, so a cut or repeated run goes on from where it was; FORCE=1 runs them all
THREADS ?= 5
export THREADS
export OMP_NUM_THREADS ?= $(THREADS)
# the graph of a built area (docs/GRAPH.md); any area, the AI one too
graph:
	$(CAP) $(PY) scripts/corpus/graph.py --area $(AREA)

atlas:
ifeq ($(AREA),ai-discourse)
	$(error make atlas is for another area (make atlas AREA=hn); this area builds with make build)
endif
	$(CAP) $(PY) scripts/corpus/stages.py atlas

# names for an area's regions and places, asked of a model (NAMER reads the prompt and answers with JSON); the titles in
# the prompt leave this machine, so never for a private area. Look at the file before the next make atlas
NAMER ?= claude -p
names:
	$(PY) scripts/corpus/stages.py brief
	mkdir -p areas/$(AREA)/labels
	$(NAMER) < runs/$(AREA)/work/naming-prompt.txt | $(PY) -c "import sys,json,re; t=sys.stdin.read(); d=json.loads(t[t.index('{'):t.rindex('}')+1]); assert d['regions'] and d['clusters']; json.dump(d,open('areas/$(AREA)/labels/names.json','w'),ensure_ascii=False,indent=1)"
	@echo "areas/$(AREA)/labels/names.json written: read it, then make atlas AREA=$(AREA)"

# a generic area from committed files, offline (README: Make an atlas for another area): every stage of scripts/corpus/stages.py, in order, under the cap
DEMO_STAGES = normalise select text phrases embed space map currents export check method
demo:
ifeq ($(AREA),ai-discourse)
	$(error make demo is for another area (make demo AREA=examples/tiny); this area builds with make build)
endif
	@for s in $(DEMO_STAGES); do echo "== $$s"; $(CAP) $(PY) scripts/corpus/stages.py $$s || exit 1; done
	@echo "the page data: runs/$(AREA)/export/atlas.v1.json (README, Make an atlas for another area, says what the map page can do with it)"

export:
ifndef DEST
	$(error give the folder: make export DEST=../atlas-public)
endif
	$(PY) scripts/export_public.py $(DEST)

paid:
ifneq ($(ALLOW_PAID),1)
	$(error the Jev steps cost money: run `make paid ALLOW_PAID=1` with JEV_API_KEY set)
endif
	$(PY) scripts/corpus/jev_ai_test.py raw --allow-paid
	$(PY) scripts/corpus/jev_ai_test.py all --allow-paid
	$(PY) scripts/corpus/jev_contribution.py --allow-paid
