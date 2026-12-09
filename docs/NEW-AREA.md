# Make an atlas of another subject

An area is a folder under `areas/` with one file, `area.yaml`. It says where to look, what is on topic and what the page
says. The code is the same for every area.

```
cp -r areas/_template areas/my-area      # then edit areas/my-area/area.yaml
make atlas AREA=my-area                  # fetch, map, names, page data: runs/my-area/
```

The first run needs the network, `uv sync --frozen`, and the embedding model (about 2.4 GB, downloaded once). On 5 threads of a small
desktop, titles embed at about 30 a second and abstracts at 2 to 4. A run that is cut goes on from where it was: a fetched answer is
not fetched again, an embedded text is not embedded again, and a stage with nothing new to read is skipped. `make atlas
AREA=my-area FORCE=1` runs every stage.

## What it goes through

| stage | what it does | leaves in `runs/<area>/` |
|---|---|---|
| fetch | asks the sources, politely, once | `raw/<source>/` |
| normalise | one record shape for every source | `work/normalised.jsonl` |
| select | the window, the topic rule, repeated titles, caps | `items.jsonl`, `counts.json`; `work/dropped.jsonl` says why each item left |
| text, embed | a vector per item, on this machine | `work/emb-gemma.npy` |
| phrases | the phrases items share | `phrases.json`, `item_phrases.json` |
| space, map | regions and places | `map.json` |
| currents | phrases that turn up together | `currents.json` |
| brief, names | what a namer needs; the names put on | `work/brief.txt` |
| export, check, method | the page's data, its numbers counted again, how it was made | `export/atlas.v1.json`, `method.json` |
| page | the folder that opens as the map | `site/` |

One stage alone: `.venv/bin/python -I scripts/corpus/stages.py phrases --area my-area`.

## Sources

| `kind` | what it reads | settings |
|---|---|---|
| `hn` | Hacker News stories | `min_points`, `months_in`, `queries` with `query_min_points` |
| `feed` | RSS and Atom | `feeds`: name, url, pages |
| `journals` | papers by ISSN, from Crossref | `journals`: name, issn; `max_calls` |
| `ml_conference` | NeurIPS, ICML and ICLR papers | `list`, `abstracts`, `site`, `date` |
| `frozen_jsonl` | your own file, one JSON object per line | `path`, `fields`, `where` |

Any source can have `cap` (a seeded random sample spread over the months; `counts.json` says of how many),
`cap_per_label` (the same for each label), and its own `topic`. A source closed by a site's `robots.txt` is not
fetched; the fetch stage says so and goes on. A site that answers 403 is not asked again.

A file too big or too private for the repository can live elsewhere: `area.local.yaml` (never committed) with
`data_root: /another/checkout` adds a place to look for `path` and `months_in`. `DAP_AREA_DIR=/folder DAP_OUT=/folder`
runs an area that is not in the repository at all.

## Looking at the result

Read these before calling it done; each is quick.

1. `work/brief.txt`: every region and place, with its phrases, its central works and a few at random. Is one region half
   the map? Raise `map.grouping.levels.region`. Do two places hold the same thing? Lower `cluster`.
2. `phrases.json`: the first 200 and a random 200. List what says nothing under `phrases.stop_words` or `phrases.drop`.
3. Twenty random lines of `items.jsonl`: are they on topic? If not, the topic rule or the source is wrong.
   `work/dropped.jsonl` shows what the rule left out.

## Names

Until somebody names them, regions and places are called by their top phrases. To name them, read `work/brief.txt` and
write `areas/<area>/labels/names.json`:

```json
{"made_by": "who, when",
 "regions": {"0": {"name": "Transit and its costs", "line": "Subway construction costs, bus lanes, fares and ridership."}},
 "clusters": {"0": {"name": "Bus lanes and bus priority", "line": "..."}}}
```

Names are plain noun phrases that say what the works are about. `line` is optional, and so is any group. `make atlas` then puts them
on and adds `anchors` (some works of each group) to the file, so after a rebuild a name follows its works. A group
whose works scattered, or that joined another, goes back to its phrases, and the names stage says which.

A model can write the file: `make names AREA=my-area` sends `work/naming-prompt.txt` to `claude -p` (another command:
`NAMER=...`). Nothing depends on it. It sends the titles to the model's maker, so do not use it on private writing.
