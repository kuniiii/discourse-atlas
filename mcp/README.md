# Ask the atlas from Claude (an MCP server)

Seven read-only tools over any built area (the repository's `corpus/`, and every `runs/<area>/` that `make atlas` made):

| Tool | What it answers |
| --- | --- |
| `areas` | Which maps exist, what is in each, how fresh it is |
| `search` | Works on a question, by meaning and by words; filters: months, source, side |
| `currents` | What rises and what falls, with the works behind each, or that an area cannot carry trends; or one topic of your own, counted over time |
| `place` | One region, cluster or current: size, movement, neighbours, central and newest works |
| `work` | One work: its text, link, place and nearest works |
| `connections` | What a thing, an idea or a work connects to, with a work that shows each; with `to`, how two connect; other words are looked for in titles and texts (needs the area's `graph.json`: `make graph`, docs/GRAPH.md) |
| `since` | What is new since a date (for the AI map, with the daily feed) |

## Run it

It needs an area with its vectors (`runs/<area>/work/emb-*.npy`; a fresh clone carries none, so there search is by
words only). The model (EmbeddingGemma, about 1.2 GB) is downloaded on the first question and runs on your machine.

```json
{"mcpServers": {"discourse-atlas": {"command": "uv", "args": ["run", "--project", "mcp", "--directory", "mcp", "python", "-m", "atlas_mcp"]}}}
```

Settings, all optional, are environment variables; the top of `atlas_mcp/area.py` lists them (where the repository is,
vectors kept elsewhere, a daily feed, a cache folder). `ATLAS_AREA` sets the default area.

## How it counts

- **Movement.** The last three months of the map against every month before, inside one source. A source is one label
  (one blog, one journal, arXiv), and it counts only if it runs through both periods at about the same rate; a blog that
  starts halfway or goes quiet would look like a trend in its subjects, so it is left out and named. Small steady
  sources of one kind are counted together, each against its own past (Mantel-Haenszel). An area with no such source
  says it cannot carry trends. A change is listed only when z is 2.5 or more; some 50 to 150 pairs are tested, so one
  listed line may still be chance. Company batches and yearly conferences come last, marked "counted by event". Where
  an area's currents have no names, its places are listed instead.
- **A topic of your own.** The 1.2% of the map nearest the question, counted the same way. One word that 40 works or
  more have is counted as those works.
- **A word or two** is a subject, and it is counted (`atlas_mcp/subject.py`): which works have the words, in the title
  or in the text, and which place holds more of them than its size would give. In meaning a bare word is near to
  everything, and nearest to works with short vague titles, so meaning only helps to choose. When no place stands out
  the answer says so, with the count. `tests/test_subjects.py` asks everyday words and real subjects of every area.
- **Fit and nearness.** How near a question comes to a map, on a scale with two measured ends (`null/<area>.json`,
  made by `make_null.py`; run it again after an area is rebuilt). 0 is where the nearest 5% of texts on unrelated
  subjects come (bread, beehives, dry stone walls: `null/unrelated.txt`); 1 is where the field's own new works
  typically come. A question is judged against texts as short as itself (`null/everyday.txt` for the shortest). For the AI map a question of one sentence is at 0 when its ten nearest works have a mean cosine of
  0.33, and at 1 at 0.52; longer questions come closer, so the ends are kept per length. A question about software
  that is not about AI lands in between.
- **Cover.** The second line of a search, and the first of `foundations`, says whether the map covers the question: how many works come three quarters of
  the way up that scale, and which of the question's words no work has, in title, text or passage (`atlas_mcp/cover.py`).
- **Search.** The question is embedded with the model's question prefix, not the map's clustering prefix. Over 300
  works of the AI map with the title as the question, the work is in the first ten 96% of the time (75% with the
  clustering prefix).
- **What was said.** Where an area has passages of its long texts (`scripts/corpus/passages.py`: a talk's transcript, a
  linked page, a post, a paper), search reads them too. The works of the two nearest passages are among the first five
  answers, each with the time or heading, a sentence or two, and a link that opens there. Of 41 questions about
  something said in the middle of a talk, the talk is in the first eight for 68%, and for 2% without (`docs/TEXT.md`).

## Test

`make demo AREA=examples/tiny`, then `cd mcp && uv run pytest`. A real client starts the server over stdio and calls
every tool.
