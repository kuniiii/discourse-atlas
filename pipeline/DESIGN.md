# Discourse Atlas pipeline: design

**Status: a plan from December 2026, not yet built.** What runs today is the Makefile and `scripts/corpus/stages.py`
(see README: Run). A few of its steps are done (the `areas/` folder, the committed labels, the rate limiter in
`scripts/net/`); the `dap` package and the 14-stage layout below are not.
The plan cites two working files that are not in the public repository: `research/release-plan.md` and
`research/map-stability/harness/data.py`.

The pipeline has 14 stages, each writing one versioned file that a schema check validates.
Each source kind gets one adapter, with polite fetching, a cache per slice and incremental runs built in.
A domain is one `area.yaml` plus prompt and word-list files. The Discourse Atlas's AI area is the first example.
Nothing paid runs by default. Jev and LLM steps sit behind flags, and their answers are committed as small "labels" files.
`method.json` is written from the run manifest, so the Method page cannot drift from the pipeline.
The migration takes 11 small steps. Each one ends with atlas-v3 rebuilding with identical numbers.

## 0. Spot-checks (read only, 4 Dec; a snapshot: the first two items were fixed by migration steps 2 and 5)

- **Confirmed: the old seed is still read.** `scripts/corpus/build_corpus.py` lines 190-192 read `data/derived/items.json`, `abstracts.json` and `news_text.json`. Lines 193-195 read the dead `venue-abstracts-s2.json` and `arxiv-abstracts.json`.
- **Confirmed: the working files are not in git.** `.gitignore` line 21 is `corpus/work/` (855 MB on disk) and line 22 is `corpus/raw/` (71 MB). `atlas-v3/build.py` lines 110-111 and 869 open `work/names-map.json`, `work/names-currents.json` and `work/ai-audit-history.json`. `scripts/context/context_feed.py` lines 138, 172 and 329 read `corpus/work` too. A clean clone of 341dc53 can build neither the page nor the feed.
- **Confirmed: domain constants are hard-coded in the page build.** In `atlas-v3/build.py`: `LENSES` (line 51), `BRIDGE` (83), `MONTHS[:23]` (97), `STREAMS` (253), `assert len(regs)==14 and len(clus)==64` (345).
- **Confirmed: map and currents counts.** `corpus/map.json` has 14 regions and 64 clusters, and its meta.space is `space-gemma-rich-full-coral0.3.npy`. `corpus/currents.json` has 49 communities.
- **Confirmed: map settings.** `scripts/corpus/build_map.py` sets `LEVELS={"region":14,"cluster":64}` (line 27) and UMAP `random_state=42` (lines 54-55).
- **Confirmed: `fixed.json` has no writer.** Only `jev-compass/worker/src/index.ts` reads it.
- **Confirmed: polite lives outside the repo.** It is imported from a folder outside the repository (`scripts/corpus/fetch_history.py` line 21; since 5 Dec it is `scripts/net/polite.py`).
- **Confirmed: the Method tab is thin.** It is `aboutParts()` at `atlas-v3/src/page.html` line 4352. It prints `MT.phrases_by`, `MT.currents_by` and `MT.names_by` as raw strings, and its only data links point at a private host.
- **Correction: 20 review files, not 36.** There are 20 files matching `corpus/work/review-out-*.tsv`, not 36 as the processing map says.
- **Unclear: whether the builds are deterministic.** Nobody has shown that `build_map.py` (UMAP with numba) or `atlas-v3/build.py` gives the same bytes when run twice. Step 1 of the migration settles this.

## 1. Repo shape and stage contracts

```
discourse-atlas-pipeline/            # new repo; this project becomes its first user
  pyproject.toml  uv.lock            # every version pinned (fastembed, umap-learn, spacy, numpy, networkx)
  dap/
    cli.py                           # dap run AREA [--from S] [--to S] [--only SOURCE] [--allow-paid] [--offline]
    manifest.py                      # run.json: hashes, versions, seeds, counts, cost, runtimes
    contract/                        # JSON Schema per artifact: record.v1, item.v1, map.v1, phrases.v1, ...
    net/polite.py  net/cache.py      # limiter (vendored from polite-fetch, same state dir), slice cache
    sources/  base.py arxiv_oai.py arxiv_api.py crossref_proceedings.py s2_venue.py openalex_venue.py
              hn_algolia.py youtube_data_api.py youtube_ytdlp.py rss.py podcast_rss.py yc_oss.py frozen_jsonl.py
    enrich/   hn_thread.py link_page.py event_abstracts/{aie,sessionize,wayback,jsonld}.py
    models/   embed.py classify.py review.py   # Embedder, Classifier, Reviewer protocols
    stages/   s01_fetch .. s14_method          # one module per stage, pure function of its inputs plus config
    checks/   per-stage validators, recompute.py (generalised), parity.py
  areas/
    ai-discourse/ area.yaml prompts/ lexicon/ limits.md labels/   # labels/ = committed model and human answers
    examples/tiny/ area.yaml fixtures/                            # offline fixtures for CI and the smoke test
  attic/                             # moved-in old code, never deleted
runs/<area>/<run_id>/                # outputs (gitignored apart from export/ and method.json)
```

Every artifact carries `{"schema":"item.v1","run":RUN_ID,"made_by":STAGE@VERSION,"inputs":{path:sha256}}`. A stage reads only the artifacts of the stages before it.

| # | Stage | Artifact (contract) | From today | Fate |
|---|---|---|---|---|
| 1 | fetch | `raw/<source>/<slice>.json` (fetched_at, rule, params, adapter version) | fetch_history.py, fetch_venues.py, fetch.py yc/uist, fetch_podcasts.py, fetch_spoken.py | Rewrite as adapters; drop `fetch.py arxiv` and `fetch.py abstracts` (dead) |
| 2 | normalise | `records.jsonl` (record.v1, stable `key`) | the per-source parts of build_corpus.py and build_spoken.py; build_items.py for the seed | Rewrite. The seed becomes a `frozen_jsonl` source |
| 3 | enrich | `enrich/<name>.jsonl` keyed by `key` | research/hn-text/fetch.py, research/talk-abstracts/{fetch,match}.py, spoken_text.py | Move out of research/ and version it |
| 4 | select | `items.jsonl` (item.v1) and `dropped.jsonl` (with reason) | build_corpus.py: topic flag, dedup, twins, exclude list, cap sample | Keep the logic; constants go to config |
| 5 | text | `texts.jsonl` (embed_text, phrase_text per item) | rich_text.py; item_text in phrase_candidates.py and build_phrases.py | One recipe module; drop embed.py texts() |
| 6 | embed | `emb.npy` plus `emb.json` (model, revision, prefix, rows) | embed_rich.py | Keep; embed.py goes to the attic |
| 7 | space | `space.npy` plus `space.json` (centre, coral shrink, fit set) | make_space.py | Keep; the research/rich-space copies stay as the record of the transform tests |
| 8 | map | `map.json` (map.v1: xy, levels, neighbours, group stats) | build_map.py, map_cap_check.py | Keep; drop the titles branch |
| 8b | stranded | `map.json` meta.stranded | scripts/corpus/fix_stranded.py moves works the layout stranded far from their text neighbours (added 5 Dec 2026; corpus/map.json now has meta.stranded; the old map is corpus/work/map.before-stranded.json) | Keep |
| 9 | phrases | `phrases.json`, `item_phrases.json` | phrase_candidates.py, phrase_review_prep.py, check_review.py, build_phrases.py | Keep; the review becomes a Reviewer step |
| 10 | currents | `currents.json` | build_currents.py, currents_stability.py | Keep; the old-model overlay becomes optional |
| 11 | labels | `names.json` (regions, clusters, currents) and `names-members.json` | naming_brief.py, names_guard.py | Reviewer step plus guard |
| 12 | marks | `marks.json` (terms per zoom, cell labels, contours) | the terms and cell-label code inside atlas-v3/build.py | Move out of the frontend |
| 13 | export | `export/atlas.v1.json` (the frontend contract) and an optional `compass.json` | atlas-v3/build.py packing, jev-compass/precompute.py | Rewrite packing; the compass becomes a plug-in |
| 14 | method | `method.json` | aboutParts() text, corpus/README.md, research/release-plan.md section 6 | New, made from the manifest |

These go to the attic (git mv, never deleted):
- atlas/ and atlas-v2/ (v1 build.py stays until the public preview moves to v3; redeploy needs the maintainer's go)
- the round-1 scripts: scripts/{space,build_layout,build_terms,explore_space,build_currents_index,check_derived,profile}.py and scripts/verify/
- the research/rich-space and map-stability code
- jev_score.py
- the corpus/work/*.before-* code copies

Done another way on 8 and 9 Dec 2026: the old rounds left the working tree and stay in the history. `ARCHIVE.md` lists
them and how to get them back. `attic/` now holds only the parity baseline.

The context feed (`scripts/context/context_feed.py`) becomes `dap run ai-discourse --incremental --sources hn,arxiv_rss --to s04` plus a "place" step. That removes its copied HN, arXiv and Jev code.

## 2. Source adapter interface

```python
@dataclass
class Record:                      # record.v1
    key: str                       # stable: "arxiv:2501.01234", "doi:10.1145/..", "hn:4123", "yt:VIDEOID", "yc:slug", "rss:<feed>#<guid>"
    source: str; kind: str         # config source name; paper|preprint|story|talk|episode|company|post
    title: str; date: str; date_rule: str          # e.g. "first arXiv version", "issue date", "upload date"
    url: str; text: dict[str, str]                 # abstract, description, notes, one_liner ...
    signals: dict[str, float]                      # views, cites, points (named, never merged)
    ids: dict[str, str]                            # doi, arxiv, s2, openalex: for twin linking
    extra: dict

class Source(Protocol):
    kind: ClassVar[str]                            # "arxiv_oai", "crossref_proceedings", "hn_algolia", ...
    hosts: ClassVar[dict[str, HostRule]]           # gap seconds, slots: fed to polite
    terms: ClassVar[Literal["open", "needs_key", "needs_owner_ok"]]
    def plan(self, cfg: dict, window: Window, done: SliceIndex) -> list[Slice]: ...   # month, day, venue-year, feed, playlist
    def fetch(self, s: Slice, http: Polite) -> RawSlice: ...                        # writes nothing itself
    def records(self, raw: RawSlice) -> Iterator[Record]: ...                       # pure parse, testable on fixtures
```

- **Incremental.** A slice is "closed" once its end is `settle_days` in the past (default 14) and its file exists. Closed slices are never fetched again. Open slices are fetched again and the old file goes to `raw/<source>/attic/`. `--refresh SLICE` forces one.
- **Politeness and cache.**
  - Every request goes through `Polite`: per-host gaps from the adapter, honest User-Agent from config, a hard stop on 403 with a block file.
  - A raw file records the full request params plus the adapter version.
  - `--offline` runs every stage from the cache alone.
- **Terms.**
  - `youtube_ytdlp` (terms `needs_owner_ok`) refuses to run unless `allow_terms_risk: true`. research/rights.md says not to run yt-dlp without the maintainer's OK.
  - `youtube_data_api` (`needs_key`) reads its key from an env var, never from config.
- **arXiv.** `arxiv_oai` (OAI-PMH, set cs.HC) is the default. `arxiv_api` stays for small queries.
- **Enrichers.** They use the same pattern: `Enricher.plan(items) / fetch / rows()`. They are keyed by `key` and written to `enrich/<name>.jsonl`, with a `publishable: bool` per field (see research/release-plan.md section 7).

## 3. Domain config (first example)

```yaml
# areas/ai-discourse/area.yaml
area: ai-discourse
title: Discourse Atlas
window: {start: 2025-01-01, end: 2026-11-30}
sides:                                   # N named groups, not a hard-coded pair
  research: {label: Research, lenses: [research]}
  builders: {label: Builders, lenses: [talks, news, yc, podcasts]}
lenses: [talks, research, news, yc, podcasts]
sources:
  - {name: arXiv cs.HC, kind: arxiv_oai, lens: research, set: cs, category: cs.HC, primary_only: true, cap: 1500}
  - {name: CHI, kind: crossref_proceedings, lens: research, titles_file: lexicon/proceedings.yaml, years: [2025, 2026]}
  - {name: PACM HCI, kind: crossref_issn, lens: research, issn: 2573-0142}
  - {name: UIST, kind: crossref_proceedings, lens: research, topic_filter: off}   # one route for every venue
  - {name: Hacker News, kind: hn_algolia, lens: news, min_points: 150, cap: 1500, enrich: [hn_thread, link_page]}
  - {name: YC, kind: yc_oss, lens: yc, batches: "^(Winter|Spring|Summer|Fall) 202[56]$"}
  - {name: AI Engineer, kind: youtube_data_api, lens: talks, playlists_file: lexicon/aie-playlists.txt, topic_filter: always_in}
  - {name: Figma Config, kind: youtube_data_api, lens: talks, playlists_file: lexicon/config.txt, topic_filter: off}
  - {name: Lenny's Podcast, kind: podcast_rss, lens: podcasts, feed: "https://...", cap_per_quarter: 8}
  - {name: Round 1 seed, kind: frozen_jsonl, path: labels/seed-2026-11-30.jsonl}   # until talks have an adapter
topic:                                   # what "on topic" means for this area
  question: Is this item about AI?
  words: lexicon/topic-words.txt         # strong words; weak words need a second signal
  classifier: {kind: none}               # or {kind: jev, threshold: 0.5, budget_usd: 0.50}
exclude_orgs: lexicon/exclude-orgs.txt   # the maintainer's exclude list, kept outside the repo for this area
dedup: {twins: [doi, title], news: title}
text: {embed: rich, phrases: corpus}     # recipe names in dap/stages/s05_text.py
embed: {model: google/embeddinggemma-300m, revision: <sha>, prefix: "task: clustering | query: "}
space: {centre: per_lens, coral_shrink: 0.3, fit: in_fit}
map: {umap2: {n_neighbors: 30, min_dist: 0.08, seed: 42}, umap10: {min_dist: 0.0},
      grouping: {kind: ward, levels: {region: 14, cluster: 64}}}   # or {kind: codebook, file: codebook.yaml}
phrases: {spacy: en_core_web_sm==3.8.0, floor: 3, fixes: lexicon/phrase-fixes.yaml, reviewer: file}
currents: {min_items: 6, npmi: 0.1, resolution: 3.0, runs: 30, consensus: 0.6, voters: [research, talks, yc]}
names: {reviewer: file, prompt: prompts/naming.md, keep_if_jaccard: 0.6}   # file | claude_cli | code
marks: {bridge: human-ai team, term_min: 8, levels: 4}
compass: {enabled: false}                # paid Jev precompute; opt in with a budget
method: {limits: limits.md, contact: none}
```

For another area (say climate tech) you write the same file with these changes:
- arXiv `physics.ao-ph`
- RSS newsletters
- two YouTube channels
- a topic question such as "Is this item about climate technology?"
- `grouping: ward` with other levels

The hard-coded parts listed in the maps move into `lexicon/`:
- AI_WORDS
- the HEADFIX, OF and TYPE_FIX lists, and the "cursor" rule
- names_guard SOURCE_WORDS
- compass.js SOURCE_RULES
- worker SOURCE_Q

## 4. Models, cost, reproducibility

- **Default is local and free.** fastembed with a pinned model revision, spaCy with a pinned model, UMAP, networkx. The embed stage runs in chunks and can resume. The CLI wraps it in `systemd-run ... MemoryMax=4G` when `DAP_MEMCAP=1`.
- **Classifier protocol** (`none | words | local_logreg | jev`). `jev` needs `--allow-paid` and a `budget_usd`. Spend is checked before each batch and logged per stage in the manifest.
- **Reviewer protocol** for phrase typing and naming. It works like this today: Claude in a session, with no stored prompt.

  ```python
  class Reviewer(Protocol):
      def review(self, brief: Path, prompt: Path, out: Path) -> ReviewResult: ...
  # backends: file (a human or session fills out/ from the brief; today's way), claude_cli (`claude -p` with the stored prompt), code (top log-odds phrases)
  ```

- **Labels are committed.** Model and human answers live under `areas/<area>/labels/` and are small, keyed by stable `key` and hashed:
  - ai-flag.jsonl
  - contribution.jsonl
  - phrase-types.tsv (the 20 review files merged)
  - names.json
  - names-members.json
  - audit.json

  Each row stores the prompt hash and model id. A clean clone rebuilds with no new spend. Embeddings and spaces are not committed: they are free and can be rebuilt (about 95 minutes).
- **Manifest** (`run.json`), the only source for the Method page. It records:
  - git sha, config sha256, uv.lock sha256, python and OS
  - each model id and revision
  - every seed
  - per stage: input and output hashes, row counts, wall time, peak memory, cost in USD
  - per source: slices, fetched_at range, rule, adapter version, terms flag
- **Stable ids.** Public ids become `key`, with positional ids kept only as an alias column. That ends the drift where 17 HN ids moved on 2 Dec (corpus/README.md).

## 5. Checks

- **Every stage.**
  - The schema validates.
  - Keys are unique.
  - Dates fall inside the window.
  - Row counts are equal to the stage before, after accounting for `dropped.jsonl` by reason.
  - The manifest hashes match.
- **fetch.** Each slice is complete against `total_reported` or `nbHits` where the API gives one. A day holding 1,000 HN hits fails loudly instead of truncating.
- **select.** Twin and dedup counts are recorded. The cap sample is reproducible from the seed. Topic-flag precision and recall come from `labels/audit.json` (today: ai_flag_eval.py and the ai_flag_audit_* scripts).
- **map.** The level counts match the config (no more literal `14` or `64` asserts). Every item is placed. A seed-stability ARI is reported, not asserted. map-stability measured it on the old titles space only, so it has to be re-run on gemma.
- **phrases.** Every candidate has a review row (check_review.py).
- **labels.** names_guard: Jaccard of at least 0.6 to the members each name was checked on, and the "Mostly X" lines are true.
- **export.** `checks/recompute.py`, generalised from atlas-v3/checks/recompute.py, recomputes every number the page shows from stages 4-12 independently and compares it with `atlas.v1.json`. Its constants come from config, not copies.
- **method.** Every digit in the rendered method text must come from a `{{placeholder}}`. A regex fails on any typed number.

## 6. Method page from the manifest

`s14_method` writes `method.json`: sections, each with prose from `dap/method/*.md` templates plus the area's `limits.md`, filled only from `run.json` and the stage stats. The page renders it and types no numbers of its own.

1. **What is on the map.** Items per group, lens (the kind of source) and source, and the window (from select).
2. **Sources.** One row per source: rule, route (adapter kind), fetched_at range, listed, kept, dropped by reason, date rule, signal named.
3. **Topic filter.** The question, the word rule, the classifier and its threshold, audited precision and recall per source, and cost.
4. **Dedup and twins.** Counts, and the rule (DOI, then normalised title).
5. **Pooling.** The cap per stream, the pool weights, and the in_fit size.
6. **The text behind each dot.** The recipe per kind, and enrichment coverage (for example HN link text 3,824 of 4,696, per research/hn-text/coverage.json).
7. **Embedding and space.** Model and revision, prefix, per-lens centring, CORAL shrink and why (the research against builders style gap).
8. **Layout and groups.** UMAP parameters and seeds, the grouping method and levels, the measured stability, and "region edges are not findings".
9. **Phrases.** spaCy model, floor, the review backend and prompt hash, and the audit result.
10. **Currents.** The NPMI graph, fractional counting, 30 Louvain runs, the consensus, and the stability range.
11. **Names.** Who or what named each group, the prompt (linked), and the Jaccard guard. This replaces the raw `made_by` strings.
12. **Marks and labels.** The term placement rule and log-odds with an informative prior (Monroe et al. 2008).
13. **Compass**, if enabled. What the rings mean, the model, the cost, and that live calls go to a worker.
14. **Reproduce.** Commands, versions, seeds, total paid cost, the licence and publishable flag per field.
15. **Redo it for another area.** What sits in area.yaml and lexicon/, and what code never needs to change.

## 7. Migration plan

Each step ends with `dap parity`. It runs `atlas-v3/build.py` and `atlas-v3/checks/recompute.py`, then compares `atlas-v3/data.json` with the golden copy as canonical sorted JSON, and also compares the About numbers. Refits (UMAP, Louvain) are frozen during the migration. The stage code is checked against the frozen `map.json` and `currents.json`. Refitting comes last, as its own measured step.

1. **Golden snapshot.** Copy `atlas-v3/data.json`, the 7 corpus files and the 4 work files the page reads to `attic/golden-2026-12-04/`. Run the build twice. Check: identical, or record which keys are not deterministic (unclear today).
2. **Labels into git.** Copy the work files the page and feed need (names-map, names-currents, names-members, ai-audit-history, jev-about-ai*, jev-labels, review-out-*.tsv, candidates_merged) to `areas/ai-discourse/labels/`. Point build.py, names_guard.py and context_feed.py there. Check: parity, plus a clean clone builds the page.
3. **Attic.** git mv the dead and duplicate code listed in section 1 and the two dead fetch modes. Check: parity, and `build_corpus.py` still rebuilds `items.jsonl` with the same sha256.
4. **Stable keys.** Add `key` to items.jsonl. Check: parity, keys unique, and a key exists on all 16,967 items (today source_key covers 13,465).
5. **Cut the seed link.** Freeze the 1,339 AI Engineer talk rows and their old ids into `labels/seed-2026-11-30.jsonl` and read them through `frozen_jsonl`. Stop the build_corpus reads of data/derived and the dead raw abstract files at lines 190-195. Check: items.jsonl identical (sorted by key).
6. **Adapters over the existing cache.** Wrap each fetcher as an adapter, run with `--offline` on `corpus/raw`, and make normalise and select replace build_corpus.py. Check: items.jsonl identical, one source at a time, then parity.
7. **Config.** Move the constants into area.yaml and lexicon/ from build_corpus, build_map, build_phrases, build_currents, names_guard and atlas-v3/build.py. Check: every stage artifact has the same hash, and parity.
8. **One text module.** Make rich_text the only text builder, with `phrase_text` kept as today's corpus text so nothing changes. Check: phrases.json identical.
9. **Marks out of the frontend.** Move terms, cell labels and contours to s12. atlas-v3/build.py only packs. Check: parity.
10. **Method stage.** Write method.json. The new frontend renders it; the current page reads it for its About numbers. Check: every About number equals the method.json value, and the digit check passes.
11. **Split the repo.** Make `discourse-atlas-pipeline` its own repo, with this project depending on it by path. Check two things:
    - A clean clone plus a copied raw cache reproduces parity.
    - `areas/examples/tiny` runs all 14 stages offline on fixtures in under 2 minutes.
    (5 Dec 2026: `make demo AREA=examples/tiny` runs eleven stages offline on 480 fixture items in 20 to 40 seconds,
    `tests/test_demo.py` checks it; README: Make an atlas for another area.)

After that, and not part of parity:
- refit on gemma with a stability report
- the `arxiv_oai` adapter
- `youtube_data_api` (needs a key the maintainer makes)
- the context feed as an incremental run that can append to the corpus

## 8. Open choices for the maintainer (the recommendation first)

- **Region method.** Keep Ward 14 and 64 as the default, with codebook as a config option. Re-run the stability study on gemma before choosing. Its "Fails" verdict was measured on the old titles space (research/map-stability/harness/data.py).
- **Publishing rights.** The repo ships code, config, labels and keys only. Fetched text (HN comments, link text, talk descriptions, podcast notes) stays local, with `publishable` flags per field.
- **The Jev compass.** Make it an optional plug-in, off by default. Keep a free embedding-only fallback for other areas. `fixed.json` gets a generator in the export stage.
- **The talk route.** The YouTube Data API needs a key the maintainer makes. Until then the talks come from the frozen seed. yt-dlp stays off.
