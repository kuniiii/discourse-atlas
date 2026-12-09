# Ask the atlas from Claude (an MCP server)

Six read-only tools over any built area (the repository's `corpus/`, and every `runs/<area>/` that `make atlas` made):

| Tool | What it answers |
| --- | --- |
| `areas` | Which maps exist, what is in each, how fresh it is |
| `search` | Works on a question, by meaning and by words; filters: months, source, side |
| `currents` | What rises and what falls, with the works behind each; or one topic of your own, counted over time |
| `place` | One region, cluster or current: size, movement, neighbours, central and newest works |
| `work` | One work: its text, link, place and nearest works |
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

- **Movement.** The last three months of the map against every month before, inside one source. Listed only when the
  two-proportion z is 2.5 or more; about 100 to 200 pairs of a current and a source are tested, so one listed line may
  still be chance. Conferences and company batches move with the calendar and come last, marked "counted by event".
- **A topic of your own.** The 1.2% of the map nearest the question, counted the same way.
- **Fit and nearness.** How near a question comes to a map, on a scale with two measured ends (`null/<area>.json`, made
  by `make_null.py`). 0 is where the nearest 5% of texts on unrelated subjects come (bread, beehives, dry stone walls:
  `null/unrelated.txt`); 1 is where the field's own new works typically come. For the AI map a question of one sentence
  is at 0 when its ten nearest works have a mean cosine of 0.33, and at 1 at 0.52; longer questions come closer, so the
  ends are kept per length. A question about software that is not about AI lands in between.
- **Search.** The question is embedded with the model's question prefix, not the map's clustering prefix. Over 300
  works of the AI map with the title as the question, the work is in the first ten 96% of the time (75% with the
  clustering prefix).

## Test

`make demo AREA=examples/tiny`, then `cd mcp && uv run pytest`. A real client starts the server over stdio and calls
every tool.
