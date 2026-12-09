# Rich-text space: placing items by their full text, not their title

Started 3 Dec 2026 on Peter's decision that items must be placed by their rich text. Everything here is computed by the
scripts in this folder from `corpus/items.jsonl` (read-only), the codebook v2 store
(`research/map-stability/codebook/v2/out/jev-v2c.json`, cached answers, no new Jev call), `research/talk-abstracts/`
and `research/hn-text/`. Free local models only (fastembed, ONNX on CPU). Nothing in `corpus/` or the map was changed.

## Verdict

Recommended space: **embeddinggemma-300m on each item's full text, each lens centred, then CORAL** (each lens's
covariance matched to the pooled one, the lens's own covariance shrunk 30% toward the pooled one first). Variant name
in results.json: `gemma rich full coral0.3`. Files: `emb/gemma-rich-full.npy` (raw vectors); the transform is
`spaces.Space({"src": "gemma-rich-full", "tf": "coral0.3"})`, fitted on the in_fit items like today's centring.

Text per item: paper abstract; YC one-liner plus description; talk title plus conference abstract (961 high or medium
matches) plus the YouTube text; podcast key points plus show notes; Hacker News title plus self text, the linked page
(description, or page text when the description is weak) and the first five comments.

Against today's titles space (bge-base, titles, centred), on the same harness:

| score | titles today | recommended | change |
|---|---:|---:|---:|
| paper neighbours from other lenses | 11.9% | 12.8% | +0.9 pt |
| paper neighbours sharing a rare topic phrase | 45.7% | 50.4% | +4.7 pt |
| paper neighbours in the same codebook region | 48.4% | 56.7% | +8.3 pt |
| all works: same region | 48.6% | 53.4% | +4.8 pt |
| all works: other lens AND same region ("useful mix") | 8.7% | 13.5% | +55% |
| region agreement over what lens alone predicts (lift) | 4.36x | 5.72x | +31% |
| seed probe: collaboration-with-agents dev works in the 100 nearest | 6 | 16 | base rate 1.3% |

It beats titles on every score at once. Nothing else tested does: plain full text (any model) makes papers find only
papers (bge-base full raw: 0.2% other-lens, the old "1%" finding); centring alone brings it to 3 to 5%.

## What was tested (full table: table.md, numbers: results.json, results_sample.json)

1. **Full text, per-lens centring** (the current trick): coherence up a lot (paper region 55%), mixing down (4.6%).
2. **Stronger models.** Whole corpus: bge-base (44 min) and embeddinggemma-300m (94 min). nomic-embed-text-v1.5 ran
   out of the 4 GB cap on its 8k context and, with mxbai-embed-large-v1, was compared on a fixed 3,784-item sample
   (`eval_sample.py`). On the sample, gemma had the best region lift (full coral 4.46, mxbai 4.29, bge-base 4.12,
   nomic 4.01) and best useful mix (20.1%).
3. **Equalised text** (title plus first 64 words) and **chunk mean-pooling** (60-word windows): both between titles and
   full text, never better than full text plus CORAL.
4. **Blends** of title and full-text vectors (weights 0.2 to 0.65): a straight trade, mixing up as coherence goes down.
5. **Alignment after the fact.** Removing top principal components (abtt) and iterative removal of lens-predicting
   directions (INLP) do nothing after centring: the lenses are no longer linearly apart in their means; what keeps
   papers together is their covariance (shared academic style in many directions). CORAL fixes exactly that and is
   the only transform that raised mixing and the lens-controlled coherence together. Its shrink is the dial: 0.5 to
   0.2 trades a little coherence for more mixing.
6. **Other ideas that failed:** CSLS hub penalty at neighbour time (coherence drops), a learned title-to-full-text
   map for title-only items (a ridge map barely beats the title itself, cos 0.706 against 0.697), embedding Hacker
   News titles as search queries (no gain over centring).

Talk abstracts: on the scores, abstract-only, abstract plus YouTube and YouTube-only are within noise (talk region lift
4.12 / 4.23 / 4.24 with bge-base coral). The scores lean toward the YouTube text (the codebook classifier and the
phrases read it), so a tie is a quiet win for abstracts. Concrete case: the talk "Multiplayer agentic engineering"
(T1079): its YouTube text is about a meeting bot; its abstract is about a multiplayer cloud workspace for agents. With
the abstract it becomes the nearest neighbour of Mosaic (YC, "multiplayer AI") and of qm ("multiplayer agent harness").
Recommended: abstract plus YouTube.

Hacker News text: comments help, not hurt (bge-base coral, region lift 5.12 link only, 5.13 self+link, 5.24 with
comments; paper other-lens 9.6 / 9.2 / 10.1%). The news-lens scores are measured against labels made from titles
only, so they understate any HN gain.

## Why these scores, and how far to trust them

- other-lens share and phrase share are today's two scores (`scripts/corpus/eval_space.py`), recomputed here with the
  same rules; this harness gives 11.9% and 45.7% for today's space, matching the published 12% and 46%.
- Codebook region: the top region of codebook v2 (Jev classifier, cached answers) per item. Regions are lopsided by
  lens (51% of YC companies are "AI business and jobs"), so plain region agreement rewards same-lens neighbours. The
  **region lift** divides observed agreement by what each neighbour's lens alone predicts; it is the fairest single
  coherence score here. On plain agreement YC drops (50% to 48%) as YC companies now neighbour papers on the same
  problem (example below); on lift every lens gains.
- Both the phrases and the codebook read item text (the codebook saw title plus 600 characters), so full-text spaces
  have a home advantage on them. The neighbourhoods below are the check that does not depend on either.

## Example neighbourhoods (probe.txt has all of them)

Paper, "Steerable Chatbots: direct manipulation interfaces for LLM personalization" (R797): already good with titles
(chatbot papers); with full text the neighbours are about controlling and steering model behaviour (Words to Widgets,
Un-default behaviour tuning, Neural Transparency) rather than anything with "chatbot" in the title.

YC, "AI Mobile App Quality Assurance Tester" (Y274): titles: four YC testing startups and two HN posts. Recommended:
a paper on human-AI collaborative game testing, two YC testing companies, talks "AI writes more PRs. Who validates
them?" and "Why AI didn't actually make you ship faster", a paper on simulated users.

HN, "qm: Multiplayer agent harness for work" (H16702): titles: agent harness posts, agent sandboxes, Qwen3.6.
Recommended: papers "When to hand off, when to work together: concurrent human-agent interaction" and "Human-multi-agent
team formation", YC "The task list for your team of AI agents", HN "Agent harness to run an office of your clones".

YC, Mosaic, "Defining the frontier of multiplayer AI" (Y1139): titles: AI game engines and game benchmarks (the word
"multiplayer"). Recommended: human-AI co-creation papers, OpenCrawl ("Multiplayer for your coding agents"), "Multiplayer
AI app builder", "Agents' next frontier: agent-to-agent".

## Peter's use case: "interfaces for agentic development environments"

The seed is embedded as a search query (each model's query prefix) and placed as if it were an item of each lens.
Of 202 works about collaboration with agents in software development (the flaneur probe's regexes, full text), 16 are
in the 100 nearest (titles: 6; base rate 1.3%), median rank 1,725 (titles 3,149). The nearest are papers: Vibe-GUIDE,
Interactive Debugging and Steering of Multi-Agent AI Systems, Zoro, XAgen, Project Progress Desk (Claude Code and
Codex projects at a glance); per lens, the talk "Building Agent Interfaces", YC "The IDE for Tokenmaxxers",
HN "Herdr: agent multiplexer". Not better: the 8 hand-picked "multiplayer with agents" works sit at median rank 888
(titles 618). The seed lands among papers (26 of 30 nearest), so a search box should keep per-lens lists.

## Cost

- embeddinggemma-300m, whole corpus: title 5 min, full text 94 min at 12 threads, peak 3.6 GB inside the 4 GB cap
  (batch 8). bge-base full text: 44 min, 2.9 GB. Re-embedding one lens (talks, news) with bge-base: 4 to 8 minutes.
  CORAL and scoring: seconds. Vectors: 768 floats per item, 52 MB per file.
- New items only need their own rows embedded; the lens centres and CORAL maps are refitted in seconds.
- embeddinggemma is under Google's Gemma terms (free, runs locally); the model was downloaded from Hugging Face.

## What would change the verdict

- If Peter's eye finds the CORAL neighbourhoods noisier than the numbers say, use `gemma rich full centre` (best
  coherence, paper region 59.6%) and accept 3% mixing, or shrink CORAL less (`coral0.5`).
- When the 420 missing GitHub pages arrive, rerun with `RICH_HN_MODE=self+link+comments` (the embed reads the file).
- The map itself is not rebuilt: layout and groups will move, so names need the usual Jaccard guard.

## Files

`texts.py` (text shapes and swap hooks), `embed.py`, `spaces.py` (transforms and scores), `eval.py`, `eval_sample.py`,
`table.py`, `probe.py`, `run_all.sh`, `run_sample.sh`; outputs `results.json`, `results_sample.json`, `table.md`,
`probe.txt` / `probe.json` (seed as query), `probe-astext.*` (seed embedded like an item), `emb/` (vectors and run
metadata; `emb/stale/` holds HN runs made before the link_text fix), `logs/`.

In the repository: the scripts (with `map/`), `results.json`, `results_sample.json`, `table.md` and these notes.
`table.py --lens talks,news,yc` prints `table.md`'s rows from `results.json` exactly. Not in the repository: `emb/`,
`logs/`, the probe outputs and the outputs in `map/`. The scripts also read fetched text that the public repository
leaves out (`research/talk-abstracts/`, `research/hn-text/`) and the codebook answers in
`research/map-stability/codebook/v2/out/`, so they do not run from a public clone. From 5 to 9 Dec 2026 the scripts
sat in `attic/code/research/rich-space/`.


## How to rerun

```
cd research/rich-space
uv venv .venv && uv pip install --python .venv/bin/python fastembed numpy scikit-learn
sh run_all.sh                 # every embedding, one at a time, each in the 4 GB cap; skips files that exist
sh run_sample.sh              # the larger models, on the fixed sample only
.venv/bin/python -I eval.py   # scores every variant whose files exist -> results.json (eval.py force: rescore)
.venv/bin/python -I eval_sample.py   # model comparison on the sample -> results_sample.json
.venv/bin/python -I table.py --lens talks,news,yc
.venv/bin/python -I probe.py "VARIANT" ...   # the seed probe and example neighbourhoods -> probe.txt / probe.json
```

Swapping text in later: talks read `research/talk-abstracts/abstracts.jsonl` (high and medium matches;
`RICH_TALK_MODE=abstract` or `abstract+youtube`), or any `research/talk-abstracts/overrides.json` (id to text, wins over
both). Hacker News reads `research/hn-text/hn_text.jsonl` (`RICH_HN_MODE=link`, `self+link`, `self+link+comments`).
`embed.py ... --base bge-base --lens talks` re-embeds one lens and copies the rest, so a swap costs minutes, not the
45 minutes of a full run.

## Rerun with the complete HN text, and the map on this space (3 Dec 2026, afternoon)

- `emb/gemma-rich-full.npy` re-embedded after the 420 GitHub pages arrived (94.5 min, peak 3.5 GB). 419 rows changed
  (all news), median cosine with the old row 0.985. Old file: `emb/stale/gemma-rich-full.2026-12-03-1150.*`; old
  results, table and seed probe: `results-stale/`. Scores rounded to 0.1 pt are the same as above; coral0.3 still wins
  (beats titles on every score; highest paper region of the variants that do). Seed probe: 16 in the 100 nearest,
  median rank 1,676.
- `map/`: `make_space.py` (space.npy = centred + CORAL 0.3, space_tf.npz for queries), `build_map_rich.py` (copy of
  scripts/corpus/build_map.py, reads space.npy, writes map.json, phrase_map.json, cluster-brief.json here),
  `compare.py` (today's map against this one: compare.txt, compare.json, before-after.png, before-after-regions.png),
  `probe_rich.py` (research/flaneur/probe.py with this space's transform; outputs in
  research/flaneur/out-gemma-rich-coral0.3-richmap and ...-richmap-searchq). corpus/ and atlas/ untouched.

## Made official (3 Dec 2026, evening)

The space and map are now built by `scripts/corpus/` (`rich_text.py`, `embed_rich.py`, `make_space.py`,
`build_map.py --space`); `corpus/map.json` is the map of this space. See `corpus/README.md`, "The map". The vectors here
were adopted after 24 re-embedded rows matched at cosine 1.00000, and the official build reproduces `map/map.json`
exactly (positions, groups, neighbours); only the phrase map and cluster phrases differ, by the "cursor" phrase fix.
