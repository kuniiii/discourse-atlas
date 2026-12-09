# What this repository publishes, and what it leaves out

Written 5 Dec 2026.

The repository carries the code, the configuration, the answers models gave, and for each work its title, link, date
and position on the map. It carries no text fetched from a source and none of the maintainer's own records. The
reason is rights: the fetched text is not this project's to republish.

## Published

| what | where |
|---|---|
| Code: the pipeline, the map page, the Method page, the tests, the earlier page whose builder still makes the page data | `scripts/`, `pipeline/`, `atlas-v4/`, `method/`, `tests/`, `atlas-v3/` |
| Configuration: the sources, the word lists, the venue tracks | `areas/ai-discourse/area.yaml`, `areas/ai-discourse/lexicon/` |
| Model answers: the phrase review, the names of regions, places and currents, and Jev's answers | `areas/ai-discourse/labels/` |
| For each work: title, link, date, source, the count its source gives (views, citations or points), position on the map, place, phrases and currents | `atlas-v4/atlas.v1.json`, `corpus/map.json`, `corpus/item_phrases.json`, `corpus/currents.json` |
| The phrases and their counts, the counts per source | `corpus/phrases.json`, `corpus/phrase_map.json`, `corpus/counts.json` |
| The picks of each place and the stable key of each work | `atlas-v4/picks.v1.json`, `atlas-v4/keys.v1.json` |
| The first round's frozen seed, with its text field emptied and its newsletter rows left out | `areas/ai-discourse/labels/seed-2026-11-30.jsonl` |
| A made-up example area: no real items | `areas/examples/tiny/` |

A Y Combinator company's title is its name and its one-line description from the directory.

**Model answers go into git** (decided 5 Dec 2026). A rebuild reuses them and needs no key; the guards stop the build
when a name no longer fits its members. Jev's files (`jev-about-ai.json`, `jev-about-ai-raw.json`, `jev-labels.json`, `podcast-segment-labels.json`)
hold Jev's answers by id: for each item the probabilities it gave, and for each podcast passage the place it picked. Three of
the four also record the question asked. They hold no source text.

## Not published

| what | where it would be |
|---|---|
| Fetched text: abstracts, video descriptions and chapters, podcast show notes, Hacker News self text, comments and linked pages | `corpus/items.jsonl`, `corpus/raw/`, `research/hn-text/`, `research/talk-abstracts/abstracts.jsonl` |
| Work files made from that text: the embedding vectors, the caches | `corpus/work/` |
| Built files with the page data packed in | `atlas-v3/data.json`, `atlas-v3/index.html`, `jev-compass/compass.json`, `jev-compass/worker/src/fixed.json` |
| The maintainer's own records: the first round's inputs, his local exclude list, his working notes, any key | `data/`, `areas/ai-discourse/exclude_orgs.local.txt`, `.env` |

The pipeline fetches no transcripts: it keeps only the link to one when a podcast feed gives it.

The built map page, `atlas-v4/index.html`, is also not in the repository: `python3 build.py` in `atlas-v4/` writes it
from the published data.

## Why

Rights. A title, a link, a date and a count are facts, and every work links back to its source. An abstract belongs
to its authors or publisher, a video's description and chapters to its owner, show notes to the show, a comment to
its writer. This project has no licence to republish them, so it publishes none, arXiv abstracts included: one
rule for every source. `LICENSE-data.md` says which licence covers what the project made, and that fields taken from
a source keep that source's rights.

The maintainer's records are left out because they are his, not because of a licence.

## What this means for a rebuild

A rebuild fetches the text again from the sources, onto your own machine (`README.md`: What works from a clone, and
what needs a rebuild). The sources change, so a rebuild gives a close but not identical map.

## How the public copy is made

The public repository is a filtered copy of the project's history. The files left out were taken out of every
commit, not only the newest one. In every version of the seed the text field was emptied and the newsletter rows
(titles and links of posts from a personal feed list) were taken out; the label MANIFEST carries the seed's new hash.

`scripts/export_public.py` (`make export`) makes a narrower thing: a fresh folder with one first commit, from the
allow list in that script, with a leak scan. `scripts/launch/repo-allowlist.txt` is the list for a dry run of such a
fresh export. Neither list is the rule for the public history; this note is.
