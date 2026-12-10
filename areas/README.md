# areas

An area is one atlas: a window of time, a set of sources and a topic. What defines an area is data in this folder,
not code. The pipeline scripts in `scripts/corpus/` read the area named by `AREA` in the `Makefile` (default
`ai-discourse`), through `scripts/corpus/paths.py`.

## ai-discourse

The area the public map is built from.

- `area.yaml`: the window, the kinds of source and the two groups the page compares, the topic question, the sources
  (which items each one covers, its topic filter and caps), the venues, the spoken sources, the map and currents
  parameters, the names guard, the dedup rules and the page's source picker. The list of data sources is here.
- `lexicon/topic-words.yaml`: the word rule for "about AI" (`scripts/corpus/topic.py`).
- `lexicon/phrase-fixes.yaml`: plural repairs, renamed keys and synonyms (`scripts/corpus/build_phrases.py`).
- `lexicon/tracks.yaml`: venue proceedings and their track, so companion papers leave the corpus.
- `labels/`: the model and human answers the build reuses, so a rebuild needs no new spend. `labels/MANIFEST.json`
  says what each file is, what made it, what reads it, and its sha256. `scripts/corpus/labels_check.py` compares the
  files with those hashes (`make check` runs it).
- `exclude_orgs.example.txt`: the template of the exclusion list. Copy it to `exclude_orgs.local.txt` (gitignored);
  it may stay empty. `scripts/corpus/build_corpus.py` stops when the copy is missing.

## hn, hn-ml, urbanism and tools-for-thought

Four more areas, made with the generic stages (`make atlas AREA=hn`): Hacker News alone, Hacker News on AI with the
papers of three machine learning conferences, writing about cities, and new ways to think, write and program with
computers (its `collect.py` fetches the papers, the stories and some single pages first). Each is an `area.yaml` and, under `labels/`,
`names.json`: the names of its regions and places, with some works of each (`anchors`) so that a name follows its
works when the map is made again. Their outputs go to `runs/<area>/`, which is not committed.

## _template

The file to copy for a new area, with every choice explained. `docs/NEW-AREA.md` walks through it.

## examples/tiny

A small made-up area about cycling in cities. It runs the whole pipeline offline from the files in `fixtures/`:
`make demo AREA=examples/tiny`. Every item in it is a fixture written by `fixtures/make_fixtures.py`, not a real
paper, post or talk. `tests/test_demo.py` runs it as part of `make test`.

## Where to go next

- To make your own area: `docs/NEW-AREA.md`.
- What each stage does with these files: `scripts/README.md` and `corpus/README.md`.
