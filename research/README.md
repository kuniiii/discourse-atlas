# research

Working notes behind the method's choices. They were written while the project was private, so they use older names,
name files that are no longer here and describe states that no longer hold. The current method note is
`corpus/README.md`. Study scripts and outputs that these notes mention left the tree; `ARCHIVE.md` at the root says
how to get them back.

| note | what it is | what still points to it |
|---|---|---|
| `ai-flag.md` | The about-AI flag: what an inspection found wrong, the clean-up, and the measured precision and recall. | `corpus/README.md`; `scripts/corpus/ai_flag_eval.py` recomputes its numbers |
| `hn-bar.md` | The quality bar the page is held to: a list of checks, each with a threshold and a way to measure it. | nothing in the pipeline |
| `podcasts-2026-12-05.md` | Which podcasts were added and which were dropped on 5 Dec 2026, and why. | `areas/ai-discourse/area.yaml`, `corpus/README.md` |
| `rights.md` | What each source's terms allow a public atlas to show. Not legal advice. | the root `README.md`, `pipeline/DESIGN.md` |
| `sources-history.md` | One rule per source for how far back the corpus reads, with what was measured. | `corpus/README.md`; `scripts/corpus/fetch_history.py`, `fetch_venues.py`, `history_checks.py` |
| `spoken.md` | Podcasts, talk descriptions and a second conference as sources: what was looked at and what was taken. | `corpus/README.md`; `scripts/corpus/build_corpus.py`, `build_spoken.py`, `spoken_text.py`, `podcast_segments.py` |
| `youtube-api.md` | Whether the YouTube Data API could replace the yt-dlp cache for talk text. | `scripts/corpus/spoken_text.py` |
| `jev-query/notes.md` | A trial of 30 search queries with Jev, a paid model API. | `jev-compass/precompute.py`, `jev-compass/notes.md` |
| `map-stability/codebook/` | A study that cuts the map's works into written regions (a codebook) and lets a model assign each work. `notes.md` is round 1 and `v2/notes.md` round 2. `v2/errorrate.md` says how often the model's region matches two readers' on 300 works. `v2/gold/` holds the readers' packets and scores, `v2/personas/` the seven reader personas' reviews. | the Method page: `method/data/codebook-study.json` holds the study's counts (`scripts/launch/codebook_study.py`), and `scripts/launch/check_method.py` reads `v2/notes.md` when it is there |
| `podcast-segments/notes.md` | How an episode that covers several topics is shown: one dot, also listed in the other places it spends time in. | `scripts/corpus/podcast_segments.py`, `corpus/README.md` |
| `references/notes.md` | A measured look at paper references as one more layer. Verdict: not a map layer. | `areas/ai-discourse/lexicon/phrase-fixes.yaml` |
| `rich-space/notes.md` | The test behind placing items by their full text instead of their title. `rich-space/table.md` is its results table. | the Method page links to it (`method/template.html`), so it must stay at this path; `scripts/corpus/rich_text.py`, `make_space.py`, `corpus/README.md` |
| `talk-abstracts/` | Talk abstracts from the conferences' own sites. `fetch.py` fetches them, `match.py` matches them to corpus talks, `notes.md` reports the coverage, `terms.md` records each site's terms. | `scripts/corpus/rich_text.py` reads its output `abstracts.jsonl` for the embedding text; `tests/test_repo_front.py` reads `match.py` |

Local only, not in the public repository: `release-plan.md` (an earlier working note on licences and credits, kept
as a record), `podcast-segments/inventory.json` and the data files in `talk-abstracts/` (`abstracts.jsonl`,
`sessions.jsonl`, `coverage.json`, `unmatched.json`, `compare.json`).

The pipeline reads two caches under this folder and nothing else here: `talk-abstracts/abstracts.jsonl` and
`hn-text/`. `hn-text/` is not in the tree; `make enrich` writes it.

Where to go next: `corpus/README.md` for the method as it is now, `scripts/README.md` for the code.
