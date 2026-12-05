# AI Discourse Atlas

> This is the maintainer's private working copy: it holds fetched text and a long history, and is not the public
> repository. The public one is made from it with `make export` (pipeline/PUBLISHING.md says what goes in).

A map of what AI builders and HCI researchers talk about, January 2025 to November 2026. 16,967 public items sit
on one map by the meaning of their text: 9,226 research papers (arXiv cs.HC, CHI, UIST, IUI, DIS, C&C,
PACM HCI), 1,539 conference talks, 4,696 Hacker News stories, 1,322 Y Combinator companies and
184 podcast episodes. The map has 14 regions and 64 clusters, found by code; the phrases that set
each place apart, and 49 currents (groups of phrases that turn up together), also come from code. The names of regions,
clusters and currents, the review of which phrases count, and the "about AI" flag on part of the items are a model's
judgement, and are labelled so. The 16,967 items are 16,057 works: 910 arXiv preprints are the same paper as a venue
paper, linked as twins; each counts in its own source's series, and the map and the phrase and current counts use the
venue paper once.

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

uv, and nothing else: uv downloads Python 3.14 itself when it is not installed (`requires-python` is pinned to 3.14,
the version every committed output was made with; 3.12 and 3.13 are untested).

```
uv sync --frozen            # .venv with the exact versions in uv.lock (spaCy's en_core_web_sm 3.8.0 from GitHub; pytest)
cp areas/ai-discourse/exclude_orgs.example.txt areas/ai-discourse/exclude_orgs.local.txt   # may stay empty
```

Sizes measured on the maintainer's Linux machine: the environment is about 820 MB and Python 3.14 about 115 MB. The
embedding model (google/embeddinggemma-300m, ONNX) downloads from Hugging Face on first use of `make embed`; its cache
here is 2.3 GB. Node 22 is needed only for the browser checks (`make browser-check`, which installs agent-browser from
the committed `package-lock.json`).

Every step runs with the project environment (`.venv/bin/python -I ...`). The heavy steps (embedding, map) run inside a
memory cap when `systemd-run` exists (Linux): `systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10
...`. Elsewhere (macOS) the `Makefile` runs them without it; `CAP=` turns it off on Linux too.

## Run

```
make fetch       # public sources into corpus/raw/ (free, keyless; slow, because every host gets polite gaps)
make enrich      # Hacker News text: self text, linked page, top comments
make build       # corpus, phrases, embedding (about 95 min on CPU), space, map, stranded fix, currents, then make check
make page        # only the page and its checks, from the committed corpus files (seconds)
make serve       # the page at http://127.0.0.1:8000/ (PORT=... for another port)
make test        # the unit tests: offline, under 10 seconds, and they never import a fetcher
make check       # the page build, an independent recompute of every number it shows, the label hashes and guards
make parity      # make check, then data.json against the maintainer's golden copy
make browser-check   # the browser checks (Node 22)
make export DEST=../atlas-public   # the public repository: the allowlist, a fresh history, the leak guard
```

`make build` ends with `make check`, which anyone's rebuild can pass; `make parity` is the maintainer's regression
check against his own data, which a rebuild from freshly fetched sources will not match.

Every stage first checks its inputs and names each missing one with the target that makes it. Without some caches a
build still runs, on purpose and with a different result: `make corpus ALLOW_MISSING_RAW=1` (no Hacker News, arXiv or
venue files: keeps the seed's samples), `make corpus NO_SPOKEN_TEXT=1` (no YouTube text: see Talks) and
`make embed RICH_HN_MODE=none` (no `make enrich`: news items embed by title only).

In order: `fetch_history.py`, `fetch_venues.py`, `fetch.py`, `fetch_podcasts.py`, `fetch_hn_text.py`, `build_corpus.py`,
`counts.py`, `phrase_candidates.py` and the phrase review (a model's step, committed, not a target), `build_phrases.py`,
`embed_rich.py`, `make_space.py`,
`build_map.py`, `fix_stranded.py`, `build_currents.py`, `names_guard.py`, `atlas-v3/build.py`,
`atlas-v3/checks/recompute.py`, `pipeline/parity.py`. The names of regions, clusters and currents are a model's step
too, committed under `areas/ai-discourse/labels/`. `corpus/README.md` lists them with what each writes, and the
studies that are not needed for a build.

The Jev steps (an about-AI answer per item, a contribution label per paper) cost cents and need a key:
`make paid ALLOW_PAID=1` with `JEV_API_KEY` set (see `.env.example`). Their answers are committed, so a rebuild needs
no new spend. A rebuild reuses the committed phrase review and names; `names_guard.py` stops the build when a named
group no longer matches the members it was named on.

`pipeline/parity.py` is the check every change passes (`make parity`): it rebuilds the page, recomputes its numbers
independently, checks the label hashes, and compares `data.json` with the golden copy (or, without it, with
`pipeline/golden-hashes.json`). Its "inputs" line says which inputs differ from the golden snapshot and why; today
`corpus/items.jsonl` does, because every item gained a stable `key`, which the page does not read. A full rebuild from freshly fetched sources will differ: stories gain points, papers get
new versions, feeds change. Refitting the map on the same inputs gives byte-identical output on the machine it was
measured on (`pipeline/determinism-refit.json`), and so does rebuilding the currents (fixed tie-breaks; a test builds
them under two hash seeds).

## Talks

The talks and the podcasts' YouTube text (descriptions and chapter lines) come from a yt-dlp cache,
`corpus/raw/spoken/<source>/v/`. `make fetch` does not make it: YouTube's terms do not cover yt-dlp, so
`fetch_spoken.py` runs only with `--allow-terms-risk`, on the maintainer's call. Without the cache `make corpus` stops and
says so; `make corpus NO_SPOKEN_TEXT=1` builds anyway, with the AI Engineer talks by title only, no Figma Config or Hatch
talks, and podcasts from their feed notes, and `corpus/counts.json` (`spoken_text`) shows how many items lost their text.
The clean route is the YouTube Data API (`playlistItems` and `videos`, with a key of your own); it is planned as an
adapter (pipeline/DESIGN.md, section 2) and not written yet.

## Another area

The atlas is one area, `areas/ai-discourse/`. What defines it is data, not code:

- `area.yaml`: the window, the lenses and the sides, the topic question and its classifier, the sources (which items
  each covers, its topic filter, caps, points bar, arXiv category), the venues, the spoken sources, the currents and
  map parameters, the names guard and the dedup rules.
- `lexicon/topic-words.yaml` (the word rule for "on topic"), `lexicon/phrase-fixes.yaml` (plural repairs, synonyms,
  acronyms, words with two meanings), `lexicon/tracks.yaml` (venue tracks).
- `labels/` (the model's phrase review and names, committed with their hashes).

Today, a new area means: copy `areas/ai-discourse/` to `areas/<name>/`, edit those files, and run with
`make ... AREA=<name>` (or `DAP_AREA`, or `--area <name>` on a script). Be honest with yourself about what is still
fixed in code: the fetchers know their own sources (arXiv, Crossref venues, Hacker News, YC, podcasts), the corpus step
still builds the AI Engineer seed, UIST and YC records by name, the page build (`atlas-v3/build.py`) has the page's
source picker and its checks written for these five lenses, and every area writes into the same `corpus/` and
`atlas-v3/` folders. Making those generic is planned (pipeline/DESIGN.md sections 1 to 3 and step 7: source adapters,
outputs under `build/<area>/`, a page packer that reads the config), with a tiny example area as the proof.

## Data: what is here and what is not

The repository ships code, configuration, the committed labels, ids and keys. Fetched text (abstracts, Hacker News
comments and linked pages, talk descriptions, podcast notes, company descriptions) is not redistributed: it stays in the
local caches the fetch steps write, and `pipeline/PUBLISHING.md` says what may go public and why. Titles, links, dates
and counts are facts and come from the public sources named above.

## Licence

Not chosen yet (the maintainer decides; proposed: MIT or Apache-2.0 for the code, CC BY 4.0 for the committed labels once
Jev's terms are checked for its answers).

## History

The project started on 30 Nov 2026 as nine design proposals over a smaller corpus; `NOTES-round1.md` describes that
round. The map, the phrases and the currents replaced it from 1 Dec 2026.
