# AI Discourse Atlas

A map of what AI builders and HCI researchers talk about, January 2025 to November 2026. 16,967 public items sit
on one map by the meaning of their text: 9,226 research papers (arXiv cs.HC, CHI, UIST, IUI, DIS, C&C,
PACM HCI), 1,539 conference talks, 4,696 Hacker News stories, 1,322 Y Combinator companies and
184 podcast episodes. The map has 14 regions and 64 clusters, found by code; the phrases that set
each place apart, and 49 currents (groups of phrases that turn up together), also come from code. The names of regions,
clusters and currents, the review of which phrases count, and the "about AI" flag on part of the items are a model's
judgement, and are labelled so.

The live page: not public yet.

## What is in this repository

- `scripts/corpus/` the pipeline, one script per stage (the run order is below and in the `Makefile`).
- `scripts/net/polite.py` the rate limiter every fetch goes through (per-host gaps, a hard stop on 403).
- `areas/ai-discourse/labels/` the committed model and human answers the build reuses, with `MANIFEST.json` (what made
  each file, and its sha256).
- `atlas-v3/` the page: `build.py` writes `data.json` and `index.html`; `checks/` recomputes every number it shows.
- `jev-compass/` the optional search compass: a precompute and a small Cloudflare Worker for free-text queries.
- `pipeline/` the design notes (`DESIGN.md`), what can be published (`PUBLISHING.md`) and the parity check.
- `corpus/README.md` the method: sources, rules, what was dropped and why, and the limits.

## Install

Python 3.14 and uv:

```
uv sync --frozen            # .venv with the exact versions in uv.lock (spaCy's en_core_web_sm 3.8.0 included)
cp areas/ai-discourse/exclude_orgs.example.txt areas/ai-discourse/exclude_orgs.local.txt   # may stay empty
```

Node 22 and agent-browser (`atlas-v3/checks/package.json`) are needed only for the browser checks. The embedding model
(google/embeddinggemma-300m, ONNX) downloads from Hugging Face on first use.

Every step runs with the project environment (`.venv/bin/python -I ...`). The heavy steps (embedding, map) run inside a
memory cap on Linux: `systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 ...`; the `Makefile`
does this (set `CAP=` to run without it).

## Run

```
make fetch       # public sources into corpus/raw/ (free, keyless; slow, because every host gets polite gaps)
make enrich      # Hacker News text: self text, linked page, top comments
make build       # corpus, phrases, embedding (about 95 min on CPU), space, map, stranded fix, currents, page, checks
make page        # only the page and its checks, from the committed corpus files (seconds)
make test        # the unit tests: offline, under 10 seconds, and they never import a fetcher
```

In order: `fetch_history.py`, `fetch_venues.py`, `fetch.py`, `fetch_podcasts.py`, `fetch_hn_text.py`, `build_corpus.py`,
`counts.py`, `phrase_candidates.py` and the phrase review, `build_phrases.py`, `embed_rich.py`, `make_space.py`,
`build_map.py`, `fix_stranded.py`, `build_currents.py`, `names_guard.py`, `atlas-v3/build.py`,
`atlas-v3/checks/recompute.py`, `pipeline/parity.py`. `corpus/README.md` lists them with what each writes, and the
studies that are not needed for a build.

The Jev steps (an about-AI answer per item, a contribution label per paper) cost cents and need a key:
`make paid ALLOW_PAID=1` with `JEV_API_KEY` set (see `.env.example`). Their answers are committed, so a rebuild needs
no new spend. A rebuild reuses the committed phrase review and names; `names_guard.py` stops the build when a named
group no longer matches the members it was named on.

`pipeline/parity.py` is the check every change passes: it rebuilds the page, recomputes its numbers independently,
checks the label hashes, and compares `data.json` with the golden copy (or, without it, with
`pipeline/golden-hashes.json`). A full rebuild from freshly fetched sources will differ: stories gain points, papers get
new versions, feeds change. Refitting the map on the same inputs gives byte-identical output on the machine it was
measured on (`pipeline/determinism-refit.json`), and so does rebuilding the currents (fixed tie-breaks; a test builds
them under two hash seeds).

## Data: what is here and what is not

The repository ships code, configuration, the committed labels, ids and keys. Fetched text (abstracts, Hacker News
comments and linked pages, talk descriptions, podcast notes, company descriptions) is not redistributed: it stays in the
local caches the fetch steps write, and `pipeline/PUBLISHING.md` says what may go public and why. Titles, links, dates
and counts are facts and come from the public sources named above.

## Licence

Not chosen yet.

## History

The project started on 30 Nov 2026 as nine design proposals over a smaller corpus; `NOTES-round1.md` describes that
round. The map, the phrases and the currents replaced it from 1 Dec 2026.
