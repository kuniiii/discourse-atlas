# The graph of a map

A map places works, and the words they share, near each other. The graph says what connects them: which idea a work is
about, which named things it speaks of, what goes with what, and which work cites, links to or is the same as which other.
One file per map, `graph.json`, made by code and lists typed by hand: no model, no key, no spend, the same answer each time.

    make graph AREA=hn                                              one map again (a minute or two)
    .venv/bin/python -I scripts/corpus/stages.py graph --area hn    the same, as a stage (make atlas runs it before the page)
    .venv/bin/python -I scripts/corpus/graph_fetch.py --area hn-ml  which paper cites which, fetched once (network, slow)
    .venv/bin/python -I scripts/corpus/graph_check.py --show        how well the names are found, on works checked by hand

Where: `runs/<area>/graph.json`; the AI and HCI map's is `runs/ai-discourse-graph/graph.json`. A private area's is in its
own output folder (`DAP_OUT`).

## The file

| field | what it is |
|---|---|
| `version` | `"graph.v1"` |
| `nodes` | a list, the most named first. `id` is stable from build to build (`c:` an idea, `e:` a named thing); the place in the list is not. `kind`: concept, org, tool (product, library, language), model, method, dataset, standard, venue, project (private). `name` is what to show. `key` is the phrase's key in `phrases.json` when the node is one of the map's phrases (a named thing can have one too). `also` lists other spellings. `n` is how many works on the map are about it or name it |
| `mentions` | item id to a list of places in `nodes`, strongest first: what the title names, then what the text names. A work with none is left out |
| `edges` | between nodes; `a` and `b` are places in `nodes`. `together`: in the same works more than chance; `w` 0 to 1 is how much more, `n` in how many works; a and b can be swapped. The other four go from a to b, with `w` 1, `n` the works that hold both (it can be 0), and `why`, the id of a work that says it: `made-by` (Claude Code, Anthropic), `part-of` (GitHub Actions, GitHub), `version-of` (GPT-4o, GPT), `kind-of` (Claude Code, coding agents; LoRA, fine-tuning) |
| `refs` | between works on this map, `[from, to, kind]`. `cites`: a paper cites a paper. `links`: a story or a post has the other's address in it. `about`: a story about a company on the map. `same`: two records of one work (a paper and its preprint, a post and the story of it). `next`: an earlier and a later piece of one project (private). `same` goes both ways, the others from the first to the second |
| `meta` | `made` (a date), `how` (one line), `counts`, `quality` (what chance would give, what was dropped) |

Every id in `mentions`, `refs` and `why` is the `id` of a row of the area's `items.jsonl`. The works that show a
`together` edge are the works whose `mentions` hold both ends. No person is ever a node on a public map.

A reader must bear: a node with no edges, an edge whose `n` is 0, a kind it does not know (skip it), and no `graph.json`.

## How it is made

**Named things.** `graph_names.txt` lists some 1,900 organisations, tools, models, methods, datasets, standards and
events, each with its kind, its spellings, its maker, and, for a name that is also a word (Cursor, Notion, Go, Apple,
Factory), what must stand near it or must not. A name counts when the title or the work's own text has it; in the
comments on a story or on the page it links to it must turn up twice, in what is said in a talk or in the body of a paper
three times (and there no organisation and no event counts: those are the authors' addresses and the references). A name
that this map mostly writes as a common word ("discourse", "convex": in twice as many works as the name) counts only in the
middle of a sentence, not in a Title Written Like This. Only the list says what is a company or a tool. A sentence that four works or more share word for word (a sponsor, a channel's footer, a biography) names nothing, and neither do
the share buttons of a web page. A thing needs three works on a map to be a node.

**Ideas.** Every phrase of the map, less a short list of pieces of titles (people and rude words stand there as hashes) and
less those that are a thing's name or a spelling of it: these become the thing, which takes the phrase's place on the map
(`key`). A name of two words is the thing; one word is when the texts name the thing in enough of the phrase's works (a
fifth, two fifths when the map writes it in small letters). Where they stay two, the thing's name says so: "notion" and
"Notion (tool)". Spellings are joined: the short form the works themselves give in brackets, one word or
two, British and American, and a few by hand (`graph_kinds.txt`).

**Together.** Pairs by NPMI over works. Chance is measured, not assumed: the nodes are dealt again at random over the
works of each kind, five times, and a pair must stand where at most 1 in 100 of the pairs kept (or two in all five deals) would be chance, and above
a fixed floor. Two ideas need six works (five on a small map), a named thing four. Not joined: a name inside another, and
the two halves of one phrase. Each node keeps its strongest few.

**Typed.** Who makes what and what is a kind of what is typed by hand, for the things that matter most. An edge stays only
where a work on that map names both in one sentence; `why` is that work. That a phrase ends in another ("game design",
"design") is no edge.

**References.** Crossref's and Semantic Scholar's reference lists, matched by DOI, arXiv number or title. The address of a
story, the addresses in its text and first comments, and the links in a post's page or feed, matched to the works' own
addresses; a page that more than six others of its own site link to is a menu and counts for nothing. A company's own
site, or "Launch HN: name (YC batch)".

## Corrections

`areas/<area>/graph-fixes.yaml` holds what a person put right: `join`, `split`, `retype`, `rename`, `drop`, `drop_edges` and
`add`. It is read on every build, so a correction stays; one that fits nothing is printed. The file itself shows the form.

## How good it is (10 December 2026)

Names, on works checked by hand: 201 works read while the list was typed: precision 0.98, recall 0.93. 108 fresh works,
before the list was corrected from them: precision 0.95, recall 0.79. On the same 108 a small local model (GLiNER) had
0.64 and 0.41, and spaCy 0.35 and 0.44: both type "Claude Code" and "Obsidian" as companies and miss half. After correcting the list: 1.00 and
0.97, which is no longer a fair test. After a reader's corrections (11 December): 0.98 and 0.92 on the first set, 1.00
and 0.96 on the second.

Edges that go together: of 120 drawn at random over the four maps, 110 were judged right (28 of 30, 45 of 50, 23 of 25,
14 of 15), by the one who made them.

Better than nearness? For `together`, hardly: nine in ten join two names that are among each other's 50 nearest on the map
anyway. What it adds is the named things, which a map does not show, and the works behind each pair. References do add:
a third of the citations go to a paper that is not among the 500 nearest to it, and half go from one region to another.

## A sample: 20 nodes of the AI and HCI map

Also as a file, `docs/graph.sample.json`. `mentions` and `refs` are cut down to a few works.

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
  {"a": 10, "b": 13, "kind": "made-by", "w": 1, "n": 194, "why": "H12574"},
  {"a": 10, "b": 0, "kind": "kind-of", "w": 1, "n": 93, "why": "A3486"},
  {"a": 14, "b": 12, "kind": "made-by", "w": 1, "n": 262, "why": "H5382"}],
 "refs": [
  ["R798", "A2495", "same"],
  ["R803", "A2631", "same"],
  ["A1", "A1461", "cites"],
  ["A1", "A804", "cites"]],
 "meta": {"made": "2026-12-10", "how": "a sample made by hand: 20 of the nodes of the AI and HCI map, with real counts", "counts": {"nodes": 20, "edges": 21, "mentions": 10, "refs": 4}}}
```
