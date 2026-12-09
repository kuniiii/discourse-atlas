# Discourse Atlas

A map of what AI builders talk about, next to HCI research, from January 2025 to November 2026. It places 16,338
public works (research papers, conference talks, Hacker News stories, Y Combinator companies and podcast episodes) by
what their text says, so works that say similar things sit near each other.

- The map: https://discourse-atlas.peterkun.com
- Method: https://discourse-atlas.peterkun.com/method/

Made by [Peter Kun](https://peterkun.com) and his agent buddies. Contact: peter@peterkun.com. No affiliation with any
source.

Code: Apache 2.0. Data this project made: CC BY-NC 4.0. See [Licence](#licence).

## See the map in one minute

```
git clone https://github.com/kuniiii/discourse-atlas
cd discourse-atlas/atlas-v4
python3 build.py
```

This writes `index.html` beside the data file it reads (`atlas.v1.json`). It needs Python 3 and Node on your path
(checked with Python 3.12 and Node 22). It needs no key, no package install and no download. Then serve the folder
`atlas-v4/` with any static file server and open it in a browser with WebGL2. The page fetches its data, so opening
`index.html` straight from disk does not work.

From the repository root, `make serve` does both steps with Python's own file server: it builds the page when it is
missing and serves `atlas-v4/` at http://127.0.0.1:8000/.

## Where things are

- **The app** (the map page): `atlas-v4/`. Start at `atlas-v4/README.md`.
- **The data pipeline**: the stages in `scripts/corpus/`, run by the `Makefile` (see [Run](#run)). `areas/` holds what
  defines an area. `pipeline/` holds the parity check and `pipeline/DESIGN.md`, a design plan that is not built yet.
- **The data docs**: `corpus/README.md` (the long method note), `pipeline/PUBLISHED.md` (what is published and what
  is not), `LICENSE-data.md` (the data licence) and `research/rights.md` (what each source's terms allow a public
  atlas to show).
- **The Methodology page**: its source is in `method/`. `scripts/launch/build_method.py` builds it,
  `scripts/launch/check_method.py` checks it and `scripts/launch/build_site.py` puts it on the site.

| folder | what it is | start at |
|---|---|---|
| `atlas-v4/` | The map page. `build.py` joins the modules in `src/` into one `index.html`; `atlas.v1.json` is its data. | `atlas-v4/README.md` |
| `scripts/` | `scripts/corpus/` is the pipeline, one script per stage. `scripts/launch/` makes the public site from the map page: a page per place, the share cards, the Method page. `scripts/net/polite.py` is the rate limiter every fetch goes through (per-host gaps, a hard stop on 403). | `scripts/README.md` |
| `areas/` | What defines an area, as data. `areas/ai-discourse/` has `area.yaml` (window, sources, parameters), the word lists in `lexicon/`, and `labels/`, the model and human answers the build reuses, with `MANIFEST.json` (what made each file, and its sha256). `areas/examples/tiny/` is a small made-up area that runs the whole pipeline offline. | `areas/README.md` |
| `corpus/` | The built map, phrases and currents, by id, without fetched text. | `corpus/README.md` |
| `pipeline/` | What the repository publishes and what it does not (`PUBLISHED.md`), the parity check (`parity.py`) and the design plan (`DESIGN.md`). | `pipeline/README.md` |
| `method/` | The Method page: its template, the facts it shows, the data behind its figures and the built page. | the list above |
| `atlas-v3/` | The page before `atlas-v4/`. Its `build.py` still turns the corpus into the page data and its `checks/` recompute the numbers. | `atlas-v3/README.md` |
| `jev-compass/` | An optional free-text search: a precompute and a small Cloudflare Worker. The default page build leaves it out. | `jev-compass/README.md` |
| `research/` | Working notes behind the method's choices, and two caches the pipeline reads. | `research/README.md` |
| `tests/` | The offline unit tests (`make test`). | `tests/README.md` |

Why there are two page folders: `atlas-v4/` is the app. `atlas-v3/` stays because `atlas-v4/build.py --data` imports
`atlas-v3/build.py` to make the page data, `pipeline/parity.py` and `make demo` run it, and the checks in
`atlas-v4/checks/` read `atlas-v3/checks/cases.json`.

At the root: the `Makefile` (every target), `pyproject.toml` and `uv.lock` (the Python environment), `.env.example`
(the one key the paid steps need), `LICENSE`, `LICENSE-data.md` and `NOTICE`.

The notes in `research/` were written while the project was private, so they use older names and describe states
that no longer hold. The pipeline reads two caches under `research/` (`hn-text/`, which `make enrich` writes, and
`talk-abstracts/`, both described below) and nothing else there.

Earlier rounds of the page, the design proposals and finished one-off studies are not in the tree. `ARCHIVE.md` lists
what left, when, and how to get a file back.

The maintainer's working copy also holds `attic/`, `context/`, `data/`, `deploy/` and `launch-checks/`. They are local
only: the public repository does not carry them.

## What the map holds

17,248 public items: 9,226 research papers (arXiv cs.HC, CHI, UIST, IUI, DIS, C&C, PACM HCI), 1,539 conference talks,
4,696 Hacker News stories, 1,322 Y Combinator companies and 465 podcast episodes from eight shows. The 17,248 items
are 16,338 works: 910 arXiv preprints are the same paper as a venue paper and are linked as twins. Each twin counts in
its own source's series; the map and the phrase and current counts use the venue paper once.

The page compares two groups of sources: Research (the papers) and Builders (talks, Hacker News, YC companies,
podcasts).

Code finds the 14 regions and the 64 places inside them, the phrases that set each place apart, and 49 currents
(groups of phrases that turn up together). A model made three things: the names of regions, places and currents (the
page tags them "named by a model"), the review of which phrases count, and the "about AI" flag on part of the items.
The Method page says how each was made. In code and data a place is called a `cluster`.

`corpus/README.md` is the long method note: sources, rules, what was dropped and why, and the limits.

## What works from a clone, and what needs a rebuild

The repository does not carry fetched text (abstracts, comments, linked pages, talk descriptions, show notes). So
some targets work at once and others need the sources fetched again first.

Works from a fresh clone (`build.py`, `make test` and `make demo` were run on a fresh copy of the public repository
on 5 Dec 2026, the last two with an environment that was already installed):

| command | what it does | needs |
|---|---|---|
| `cd atlas-v4 && python3 build.py` | builds the map page from the shipped data, in under a second | Python 3, Node |
| `make serve` | builds that page when it is missing and serves `atlas-v4/` | Python 3, Node |
| `make test` | the unit tests, offline, about 30 seconds | `uv sync --frozen` |
| `make demo AREA=examples/tiny` | the whole pipeline on a small made-up area, offline, 20 to 40 seconds | `uv sync --frozen` |

Needs a full rebuild first (`make fetch`, `make enrich`, `make build`):

- `make page`, `make check`, `make parity` and `make update` read `corpus/items.jsonl` and the working files under
  `corpus/work/`. Only the fetch and build steps write those. On a fresh clone each stage stops and names its missing
  inputs.
- `make check` also compares the label files with their stamped hashes. In the public repository the seed talk list
  ships without its text, so its stamp does not match and `make check` fails on it, even after a rebuild. The search
  compass's built files (`jev-compass/compass.json`) are not shipped either; the check says so and skips that step.
  `make build` and `make update` end with `make check`, so there they end on this failure after their other steps ran.
- `make parity` compares the page data with the maintainer's own copy, which holds fetched text and is not public.
  Without it the comparison falls back to the hashes in `pipeline/golden-hashes.json`, which a rebuild from freshly
  fetched sources will not match.
- `make browser-check` drives the older `atlas-v3` page, which a full rebuild writes. The checks of the current page
  are in `atlas-v4/README.md`.

What a full rebuild costs. The numbers are from the maintainer's Linux machine; "not measured" means the repository
has no record of it.

| step | what it downloads | rough time | peak memory | key needed |
|---|---|---|---|---|
| `uv sync --frozen` | Python 3.14 (about 120 MB) and the packages (the environment is about 860 MB) | not measured | not measured | none |
| `make fetch` | lists and abstracts from arXiv, Crossref, Semantic Scholar, Hacker News (Algolia), the yc-oss mirror of YC companies and eight podcast feeds | not measured; slow on purpose, every host gets polite gaps | not measured | none |
| `make enrich` | Hacker News self text, top comments and the linked pages | not measured; slow on purpose | not measured | none |
| `make corpus`, `make phrases` | nothing | not measured | not measured | none |
| `make embed` | the embedding model google/embeddinggemma-300m (ONNX) from Hugging Face on first use; its cache is about 2.4 GB | about 95 minutes on CPU (12 threads) | about 3.6 GB | none |
| `make space`, `make map`, `make stranded`, `make currents`, `make segments` | nothing | not measured | not measured (all but `segments` run under a 4 GB cap) | none |
| `make paid ALLOW_PAID=1` | answers from Jev, a paid model API (costs cents) | not measured | not measured | `JEV_API_KEY` |

A rebuild from this repository gives a close map, not an identical one. Four reasons:

1. The sources move. Stories gain points, papers get new versions, feeds change, so a new fetch is not the old one.
2. Talk text is not shipped and `make fetch` does not fetch it (see Talks). The seed talk list ships with titles,
   links and dates only.
3. The embedding step also reads talk abstracts from conference sites (`research/talk-abstracts/abstracts.jsonl`,
   made by `fetch.py` and `match.py` in that folder). Without the file it stops; `RICH_TALK_MODE=youtube` runs without
   it and gives a different map.
4. `make build` fits the map again. The committed names of regions, places and currents were written for the
   published fit, and `names_guard.py` stops the build when a named group no longer matches the members it was named
   on.

A full rebuild from the public repository has not been run end to end. The maintainer's builds ran on a machine that
holds the fetched caches.

## Install

uv, and nothing else: uv downloads Python 3.14 itself when it is not installed (`requires-python` is pinned to 3.14,
the version every committed output was made with; 3.12 and 3.13 are untested). The map page alone needs none of this
(see the top).

```
uv sync --frozen            # .venv with the exact versions in uv.lock (spaCy's en_core_web_sm 3.8.0 from GitHub; pytest)
cp areas/ai-discourse/exclude_orgs.example.txt areas/ai-discourse/exclude_orgs.local.txt   # may stay empty
```

Node is needed for the map page build (`atlas-v4/build.py`) and, as Node 22, for the browser checks. Every pipeline
step runs with the project environment (`.venv/bin/python -I ...`). The heavy steps (embedding, map) run inside a
memory cap when `systemd-run` exists (Linux):
`systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 ...`. Elsewhere (macOS) the `Makefile` runs
them without it; `CAP=` turns it off on Linux too.

## Run

```
make serve       # the map page at http://127.0.0.1:8000/ (PORT=... for another port); works from a clone
make test        # the unit tests: offline, about 30 seconds (the tiny area's whole run is one), never a fetcher
make demo AREA=examples/tiny   # another area, from committed fixtures to its map data; works from a clone

make fetch       # public sources into corpus/raw/ (free, keyless; slow, because every host gets polite gaps)
make enrich      # Hacker News text into research/hn-text/: self text, linked page, top comments
make build       # corpus, phrases, embedding (about 95 min on CPU), space, map, stranded fix, currents, podcast segments, then make check
make update      # new items on the frozen map: corpus, phrases, embed and place only the new ones, stranded, currents, segments, check
make page        # the page data and its checks (the same as make check); needs the built corpus
make check       # the page data, an independent recompute of every number it shows, the label hashes and guards
make poster-check    # the map's poster pictures against the hashes of what they were taken from (make check runs it first)
make parity      # make check, then the page data against the maintainer's own copy
make browser-check   # the browser checks of the atlas-v3 page (Node 22)
make launch-check    # the step before a deploy: the launch tests and checks in order, stopping at the first failure
make export DEST=../atlas-public   # a narrow copy of the tree from an allowlist, with a leak scan (see pipeline/PUBLISHED.md)
```

Every stage first checks its inputs and names each missing one with the target that makes it. Without some caches a
build still runs, on purpose and with a different result: `make corpus ALLOW_MISSING_RAW=1` (no Hacker News, arXiv or
venue files: keeps the seed's samples), `make corpus NO_SPOKEN_TEXT=1` (no YouTube text: see Talks) and
`make embed RICH_HN_MODE=none` (no `make enrich`: news items embed by title only).

In order: `fetch_history.py`, `fetch_venues.py`, `fetch.py`, `fetch_podcasts.py`, `fetch_hn_text.py`, `build_corpus.py`,
`counts.py`, `phrase_candidates.py` and the phrase review (a model's step, committed, not a target), `build_phrases.py`,
`embed_rich.py`, `make_space.py`, `build_map.py`, `fix_stranded.py`, `build_currents.py`, `podcast_segments.py`,
`names_guard.py`, `atlas-v3/build.py`, `atlas-v3/checks/recompute.py`, `pipeline/parity.py`. The names of regions,
places and currents are a model's step too, committed under `areas/ai-discourse/labels/`. `corpus/README.md` lists the scripts with what each writes, and the
studies that are not needed for a build.

The Jev steps (an about-AI answer per item, a contribution label per paper) cost cents and need a key:
`make paid ALLOW_PAID=1` with `JEV_API_KEY` set (see `.env.example`). Their answers are committed, so a rebuild needs
no new spend. A rebuild reuses the committed phrase review and names.

`pipeline/parity.py` is the maintainer's regression check (`make parity`): it rebuilds the page data, recomputes its
numbers independently, checks the label hashes, and compares the data with his own earlier copy. Refitting the map on
the same inputs gives byte-identical output on the machine it was measured on (`pipeline/determinism-refit.json`),
and so does rebuilding the currents (fixed tie-breaks; a test builds them under two hash seeds).

## Talks

The talks and the podcasts' YouTube text (descriptions and chapter lines) come from a yt-dlp cache,
`corpus/raw/spoken/<source>/v/`. `make fetch` does not make it: YouTube's terms do not cover yt-dlp, so
`fetch_spoken.py` runs only with `--allow-terms-risk`, and that choice is yours. Without the cache `make corpus` stops
and says so; `make corpus NO_SPOKEN_TEXT=1` builds anyway, with the AI Engineer talks by title only, no Figma Config or
Hatch talks, and podcasts from their feed notes, and `corpus/counts.json` (`spoken_text`) shows how many items lost
their text. The clean route is the YouTube Data API (`playlistItems` and `videos`, with a key of your own); it is
planned as an adapter (`pipeline/DESIGN.md`, section 2) and not written yet.

## Another area

The atlas is one area, `areas/ai-discourse/`. What defines it is data, not code:

- `area.yaml`: the window, the kinds of source and the two groups, the topic question and its classifier, the sources
  (which items each covers, its topic filter, caps, points bar, arXiv category), the venues, the spoken sources, the
  currents and map parameters, the names guard, the dedup rules, and the page's source picker and small maps (`page`).
- `lexicon/topic-words.yaml` (the word rule for "on topic"), `lexicon/phrase-fixes.yaml` (plural repairs, synonyms,
  acronyms, words with two meanings), `lexicon/tracks.yaml` (venue tracks).
- `labels/` (the model's phrase review and names, committed with their hashes).

The AI discourse area writes to `corpus/` (`outputs: corpus` in its area.yaml) and `atlas-v3/`. Every other area
writes under `runs/<area>/` (gitignored), so trying another area never touches the committed corpus.

## Make an atlas for another area

`areas/examples/tiny/` is a whole area that runs from its source files to the map's data offline, in 20 to 40 seconds
(the first run compiles UMAP's code):

```
make demo AREA=examples/tiny      # writes runs/examples/tiny/, ending in export/atlas.v1.json and method.json
```

Its items are **fixtures**: 480 made-up titles and one-line descriptions about cycling in cities (bike lanes, winter
maintenance, cargo bikes, safety, bike share, school streets), written by `fixtures/make_fixtures.py` (453 stay after
`select`: 27 repeat a title). The towns, journals, blogs and talks do not exist; every item says `"fixture": true`.
They are there to show the pipeline, not to say anything about cycling.

To make your own area, copy the folder to `areas/<name>/`, put your items in, edit `area.yaml`, and run
`make demo AREA=<name>`. What each part of `area.yaml` does, in the tiny example's words:

| part | what it sets | in the tiny example |
|---|---|---|
| `area`, `title` | the area's name (its folder under `areas/`) and the page's title | `examples/tiny`, Cycling Cities Atlas (fixture) |
| `outputs` | where the stages write (optional) | left out: `runs/examples/tiny/` |
| `window` | the months the atlas covers; items outside it leave in `select` | Jan 2025 to Jun 2026 |
| `lenses` | the kinds of source, in the page's order | `talks`, `research`, `news` |
| `sides` | the two groups the page compares, each a set of kinds; keep the keys `research` and `builders` (the page reads them), name the groups as you like | Research against Practice (talks and posts) |
| `topic` | the question an item must answer yes to; `rule: all` keeps every item | every fixture is on topic |
| `sources` | one entry per source: `kind` (the adapter), `path`, `lens`, `label` or `label_from` (a field naming each item's source, such as a venue), `series` (`line`: one series on the time strip, `event`: one per label), `fields` (which of your fields is the id, title, text, date and url), `match` (how later stages recognise its items) | papers, posts and talks, three JSON-lines files |
| `text` | which fields make the text each item is embedded and phrased by | title, then description |
| `embed` | `kind: frozen` reads committed vectors (checked against each text's sha256); `kind: gemma` runs google/embeddinggemma-300m (about 2.4 GB, downloaded on first use) | frozen vectors, made once with gemma by `stages.py embed-fixture` |
| `phrases` | phrases by code: word n-grams, how many items they need, and the area's own stop words | 1 to 3 words, in 4 or more items |
| `currents` | the phrase co-occurrence graph and its consensus communities | 5 runs, resolution 1.0 |
| `map` | UMAP 2D for the page, UMAP 10D and Ward linkage for the regions and places, cut at two levels | 6 regions, 18 places |
| `names` | `kind: code` names each region, place and current by its top phrases; the real area commits a model's names under `labels/` instead | by code |
| `page` | the page's source picker (`groups`, each a `match` on item fields; a list means one of), the small maps (`dishes`) and link prefixes | the three kinds, both groups, the two journals |

A source is a JSON-lines file with one item per line; with `kind: frozen_jsonl` (`scripts/corpus/adapters.py`) nothing
is fetched. A line of the tiny example's papers:

```
{"local_id": "paper-033", "title": "Who benefits from charging points? A survey of riders in Old Harbour",
 "description": "The piece covers charging points, speed pedelecs and how last-mile delivery changed the debate.",
 "date": "2025-01-01", "link": "https://example.org/papers/033", "fixture": true, "venue": "Street Design Review (fixture)"}
```

The stages (`scripts/corpus/stages.py`, one Python process each, every input from `areas/<name>/`, every output under
`runs/<name>/`): `normalise` (each source through its adapter), `select` (the window, the topic rule, empty and repeated
titles; why each item left is in `work/dropped.jsonl`), `text`, `phrases`, `embed`, `space` (each kind of source
centred, then CORAL), `map`, `currents`, `export` (`atlas-v3/build.py` with the area's `page` section), `check` (the
export's counts, groups, places, phrases and currents recounted from the stage files by other code) and `method` (what
made each output, with sha256). `tests/test_demo.py` runs them all behind a guard that fails any network connection,
in under two minutes, and checks that `corpus/` is unchanged.

**Opening the result.** `export/atlas.v1.json` follows the data contract of the map page (`atlas-v4/`), but the page
does not open another area yet. `atlas-v4/build.py` stops when `picks.v1.json` and `keys.v1.json` were made for other
data, and the two scripts that remake them (`scripts/launch/build_picks.mjs`, `scripts/launch/build_keys.py`) read the
AI area's corpus files. Some words on the page are also still written for the AI area and do not come from the data:
the site title, the opening line, the source units in lists, the Hacker News recall note, and the "named by a model"
tag on place names (with `names: {kind: code}` the names come from code, which the data says in `meta.area.names_by`).

What is still fixed in code for the AI discourse area: its fetchers know their own sources (arXiv, Crossref venues,
Hacker News, YC, podcasts) and are not adapters yet, `build_corpus.py` still builds the AI Engineer seed, UIST and YC
records by name, its phrases need a model's review (`build_phrases.py`), its page's streams, series, signals and the
checks against its own counts are written in `atlas-v3/build.py` (`page: {built_in: ai-discourse}`; its source picker
and small maps are in its area.yaml like any area's), and `atlas-v3/checks/recompute.py` is written for its five kinds
of source (a generic area has the `check` stage's recount, not yet a recompute of the page's own functions on fixed
cases).

## Data: what is here and what is not

The repository ships code, configuration, the committed labels (model answers among them), ids and keys, and for each
work its title, link, date and position on the map. Fetched text (abstracts, Hacker News comments and linked pages,
talk descriptions, podcast notes, the long descriptions of companies) is not redistributed: it stays in the local
caches the fetch steps write. One short text is shipped: a Y Combinator company's title is its name and its one-line
description. `pipeline/PUBLISHED.md` says what is published, what is not, and why.

## Credits

`NOTICE` credits the lens and the fonts. The Method page credits the sources, the models and the tools.

## Licence

Code: Apache 2.0 (`LICENSE`, `NOTICE`). Data this project made (map positions, places, phrases, picks, committed
labels): CC BY-NC 4.0 (`LICENSE-data.md`); commercial use of the data needs the maker's permission. Titles, links and
counts taken from a source keep that source's rights. The fonts in `atlas-v4/fonts/` are under the SIL Open Font
License 1.1 (the licence texts are beside them).

## History

The project started on 30 Nov 2026 as nine design proposals over a smaller corpus. The map, the phrases and the
currents replaced them from 1 Dec 2026. The proposals and the earlier rounds of the page are no longer in the tree:
`ARCHIVE.md` lists them and says how to get a file back.
