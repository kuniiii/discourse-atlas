# The graph of a map

A map places works, and the words they share, near each other. The graph says what connects them: which work is about
which idea, which named things it speaks of, which ideas and things go together, and which work cites, links to or is
the same as which other. One file per map, `graph.json`, made by `scripts/corpus/graph.py` (stage `graph`).

Where: `runs/hn/graph.json`, `runs/hn-ml/graph.json`, `runs/tools-for-thought/graph.json`; the AI and HCI map's is
`runs/ai-discourse-graph/graph.json`. A private area's is in its own output folder (`DAP_OUT`). No key, no spend.

## The file

| field | what it is |
|---|---|
| `version` | `"graph.v1"` |
| `nodes` | a list, the most named first. `id` is stable from build to build (`c:` an idea, `e:` a named thing); the index in the list is not. `kind`: concept, org, tool (product, library, language), model, method, dataset, standard, venue, project (private). `name` is what to show. `key` is the phrase's key in `phrases.json` when the node is one of the map's phrases (a named thing can have one too). `also` lists other spellings. `n` is how many works on the map are about it or name it |
| `mentions` | item id to a list of indexes into `nodes`, strongest first: what the title names, then what the text names. A work with none is left out |
| `edges` | between nodes, `a` and `b` are indexes. `together`: in the same works more than chance; `w` 0 to 1 is how much more, `n` in how many works; a and b can be swapped. `kind-of`: a is a kind of b (coding agents, agents). `part`: a is a part of b or made by it (Claude Code, Anthropic). For these two `w` is 1 and `n` is the works that hold both, which can be 0 |
| `refs` | between works on this map, `[from, to, kind]`. `cites`: a paper cites a paper. `links`: a story or a post has the other's address in it. `about`: a story about a company on the map, or about the other work. `same`: two records of one work (a paper and its preprint, a talk and its paper). `next`: an earlier and a later piece of one project (private). `same` goes both ways, the others from the first to the second |
| `meta` | `made` (a date), `how` (one line), `counts`, `quality` (measured: see below) |

Every id in `mentions` and `refs` is the `id` of a row of the area's `items.jsonl`. The works that show an edge are the
works whose `mentions` hold both ends. No person is ever a node on a public map.

A reader must bear: a node with no edges, an edge whose `n` is 0 (`kind-of`, `part`), a kind it does not know (skip it), and no
`graph.json` at all.

## A sample: 20 nodes of the AI and HCI map

Also as a file, `docs/graph.sample.json`. The counts are real; `mentions` and `refs` are cut down to a few works.

```json
{"version": "graph.v1",
 "nodes": [
  {"id": "c:coding-agent", "kind": "concept", "name": "coding agents", "key": "coding agent", "n": 348},
  {"id": "c:llm-agent", "kind": "concept", "name": "LLM agents", "key": "llm agent", "n": 179},
  {"id": "c:agent-harness", "kind": "concept", "name": "agent harness", "key": "agent harness", "n": 58},
  {"id": "c:vibe-coding", "kind": "concept", "name": "vibe coding", "key": "vibe coding", "n": 100},
  {"id": "c:prompt-engineering", "kind": "concept", "name": "prompt engineering", "key": "prompt engineering", "n": 115},
  {"id": "c:sensemaking", "kind": "concept", "name": "sensemaking", "key": "sensemaking", "n": 111},
  {"id": "c:accessibility", "kind": "concept", "name": "accessibility", "key": "accessibility", "n": 255},
  {"id": "c:generative-ai", "kind": "concept", "name": "generative AI", "key": "generative ai", "n": 1367},
  {"id": "c:creativity", "kind": "concept", "name": "creativity", "key": "creativity", "n": 310},
  {"id": "c:multi-agent-system", "kind": "concept", "name": "multi-agent systems", "key": "multi-agent system", "n": 127},
  {"id": "e:claude-code", "kind": "tool", "name": "Claude Code", "also": ["claude-code"], "n": 274},
  {"id": "e:cursor", "kind": "tool", "name": "Cursor", "n": 130},
  {"id": "e:openai", "kind": "org", "name": "OpenAI", "n": 431},
  {"id": "e:anthropic", "kind": "org", "name": "Anthropic", "n": 258},
  {"id": "e:chatgpt", "kind": "tool", "name": "ChatGPT", "n": 480},
  {"id": "e:gpt-4o", "kind": "model", "name": "GPT-4o", "n": 124},
  {"id": "e:model-context-protocol", "kind": "standard", "name": "Model Context Protocol", "also": ["MCP"], "n": 288},
  {"id": "e:figma", "kind": "tool", "name": "Figma", "n": 129},
  {"id": "e:github-copilot", "kind": "tool", "name": "GitHub Copilot", "also": ["Copilot"], "n": 123},
  {"id": "e:swe-bench", "kind": "dataset", "name": "SWE-bench", "n": 17}],
 "mentions": {
  "T315": [16, 11, 13, 9],
  "T678": [16, 11, 14, 18],
  "T715": [11, 16, 0, 7],
  "A36": [14, 15, 4, 6],
  "R798": [7],
  "R803": [8],
  "R804": [6],
  "A2495": [7],
  "A2631": [8],
  "A2575": [6]},
 "edges": [
  {"a": 7, "b": 8, "kind": "together", "w": 0.52, "n": 116},
  {"a": 12, "b": 13, "kind": "together", "w": 0.58, "n": 50},
  {"a": 12, "b": 14, "kind": "together", "w": 0.38, "n": 46},
  {"a": 0, "b": 10, "kind": "together", "w": 0.52, "n": 37},
  {"a": 10, "b": 11, "kind": "together", "w": 0.73, "n": 32},
  {"a": 10, "b": 13, "kind": "together", "w": 0.49, "n": 27},
  {"a": 0, "b": 16, "kind": "together", "w": 0.35, "n": 23},
  {"a": 10, "b": 16, "kind": "together", "w": 0.39, "n": 22},
  {"a": 11, "b": 16, "kind": "together", "w": 0.5, "n": 17},
  {"a": 0, "b": 11, "kind": "together", "w": 0.45, "n": 17},
  {"a": 12, "b": 15, "kind": "together", "w": 0.39, "n": 16},
  {"a": 0, "b": 2, "kind": "together", "w": 0.6, "n": 15},
  {"a": 0, "b": 3, "kind": "together", "w": 0.41, "n": 12},
  {"a": 1, "b": 9, "kind": "together", "w": 0.42, "n": 9},
  {"a": 11, "b": 18, "kind": "together", "w": 0.47, "n": 8},
  {"a": 3, "b": 18, "kind": "together", "w": 0.45, "n": 6},
  {"a": 0, "b": 19, "kind": "together", "w": 0.55, "n": 5},
  {"a": 2, "b": 10, "kind": "together", "w": 0.35, "n": 5},
  {"a": 2, "b": 0, "kind": "part", "w": 1, "n": 15}],
 "refs": [
  ["R798", "A2495", "same"],
  ["R803", "A2631", "same"],
  ["R804", "A2575", "same"]],
 "meta": {"made": "2026-12-10", "how": "a sample made by hand: 20 of the nodes of the AI and HCI map, with real counts", "counts": {"nodes": 20, "edges": 19, "mentions": 10, "refs": 3}}}
```
