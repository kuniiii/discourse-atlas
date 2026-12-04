# Codebook Map

**2 Dec 2026 (night): the page now shows codebook v2 (18 regions, tuned by seven reader personas) by default; v1 below is one
switch away (`#v1`). The v2 round, its numbers and checks: `v2/notes.md`. Sections below describe v1 as built on 2 Dec.**

Built 2 Dec 2026. Page: https://private-shelf.invalid/pages/canon-codebook-map/ (shelf name
`canon-codebook-map`). Rebuild: `.venv/bin/python research/map-stability/codebook/build.py`. Check:
`.venv/bin/python research/map-stability/codebook/check.py`.

## What it is

The 14 regions written in the stability study (alternative A, wording "main", `../alternatives/A-codebook-jev/common.py`),
with Jev's probabilities for every item (`out/jev-main.json`, jev-1.14.0), drawn on the current atlas map
(`corpus/map.json`). The region names are a written codebook drafted by Claude. The page labels them as such.

## Rules used

- One dot per work, as in the atlas. The 910 arXiv preprints that have a venue paper share its dot. The dot uses the
  paper's answer. Preprint and paper got the same top region 852 times out of 910.
- Every item has an answer: all 16,967 (asserted). Counts are over the 16,057 dots.
- Bands are checked in this order, and each dot gets exactly one:
  1. "None" on top: "None of these" is the highest of the 15 options.
  2. Clear: top region p ≥ 0.7.
  3. Split between two: the top two regions together ≥ 0.8.
  4. No clear home: top < 0.5.
  5. Leaning: everything else.
- Pooled source mix uses the corpus `pool_weight` (arXiv and HN capped at 1,500 each), the same as the atlas. Raw
  counts every work once. Each region row shows both.
- Soft areas: each region's membership p times pool weight, binned on a 150 x 150 grid and blurred (sigma 2.2 cells).
  Labels sit where the region is both dense and dominant (the peak of density² / total).
- Phrases: the atlas's kept phrases, tested with its weighted log-odds (`atlas/build.py` `distinct`, z ≥ 1.96, in at
  least 3 works), counted over dots.
- Colours: 14 OKLCH hues. The dataviz validator passes them on lightness and chroma. No set of 14 can pass the
  all-pairs colour-blind floors, so every colour on the page appears next to its name. Colours are assigned so that
  the pairs with the most split works get colours far apart.

## Headline (16,057 works)

| Band | Works | Share |
| --- | ---: | ---: |
| Clear home (top ≥ 0.7) | 10,877 | 67.7% |
| Split between two (top two ≥ 0.8) | 3,178 | 19.8% |
| Leaning | 628 | 3.9% |
| No clear home (top < 0.5, not split) | 1,198 | 7.5% |
| "None of these" on top | 176 | 1.1% |
| Plain rule, top < 0.5 | 1,654 | 10.3% |

## Findings

- **Crisp regions:** Learning (80.7% clear-cut), Health (78%), Immersive/wearable/sensing (76%) and Robots (76%).
- **Fuzzy region:** How people use and probe LLMs, with only 43.6% clear-cut. It is the region the no-home works
  lean to most (178 works).
- **Fuzziest boundaries** (split works per pair):
  - Agents and business (156)
  - Society and trust (147)
  - Software development and agents (123)
  - Immersive/sensing and health (114)
  - Models and agents (113)
- **No clear home (1,374 works, 8.6%).**
  - The 176 with "None" on top are mostly items that are about something other than this map: a plane crash, e-waste,
    crypto, conference closing remarks. No phrase except "acm" sets them apart.
  - The 1,198 with a low top are different. Their phrases are AI companions, negotiation, personalised AI, writing
    assistants, writers, social norms, technology probe, validity, chatbots, presence and identity exploration.
  - They gather most in these old clusters:
    - 5a "AI engineering and big-picture AI essays" (20%)
    - 10c "Chatbot relationships, disclosure and persuasion" (18%)
    - 9b "Conversational agents, personas and group chat" (17%)
    - 12d "AI writing tools and writers" (17%)
  - This hints at three regions the codebook does not have:
    - AI companions and social relationships with chatbots
    - writing and thinking with AI (writing assistants, tools for thought)
    - LLMs as a research instrument (validity, personas, simulation)
  - This is my reading of the phrases and clusters. It is not a test.
- **The 89% Hacker News region:**
  - Old region 1, "AI labs and their products" (named by a model), was 88.6% HN: 1,045 of 1,180 works, unweighted,
    which matches the study's 0.886.
  - In the codebook its works split up: Models, labs and compute 40%, Software development 21%, Society 12% and
    Agents 8%.
  - The source lean stays, though. "Models, labs and compute" is 84.5% HN by the same count (1,458 of 1,726 works
    on top), or 64% pooled.
  - In the study, the jevfill level (Jev on 13% of rows, the distilled twin on the rest) already had one region at
    75.5% HN unweighted. With Jev on every item it is 84.5%. A written frame does not remove a source lean that comes
    from what a source writes about.
- **Old regions do not map one to one.** Old region 11, "LLM use, retrieval and reasoning", is the most scattered:
  at most 18% of its works go to any one written region. Old region 4 (AI-native firms) is the most intact, with 75%
  going to Business.

## Checks

- `check.py` reads the corpus and Jev's answers directly, with plain Python and none of build.py's code. It
  recomputes:
  - all five bands and the plain top < 0.5 count
  - two region rows, Learning and education and How people use and probe LLMs (works on top, clear-cut, membership
    sum, raw HN on top)
  - old region 1's HN share
  - the cost of the all-items pass

  All match data.json ("ALL MATCH").
- Browser (agent-browser, 1280 x 900, own session, closed after):
  - 0 page errors and 0 console messages.
  - The canvas drew 16,057 dots, which equals the number of works.
  - 14 map labels with 0 overlaps.
  - Clicking a region label lit it up: 13 labels dimmed, the panel opened and the table row was selected.
  - Band, pair, no-home and table-row light-ups all set the state line. Clear reset it.
  - The hover tooltip showed the title, source, date and the top 3 regions with probabilities.
  - The crosswalk drew 210 cells and the pair matrix 91 cells, with no text outside either SVG.
  - Table sort and the raw/pooled switch worked.
  - No horizontal overflow at 1280.
  - Two screenshots: the head and map, and the lower sections.
- Page size: 3.0 MB (data 2.9 MB).

## Cost

- No Jev calls in this build. All answers were cached.
- The earlier all-items pass cost $0.8107 (19,301,419 input tokens).
- The whole study, with its tests, cost $1.0113 (`out/jev-ledger.json`).

## What I could not do

- The colours cannot tell all 14 regions apart, so names carry identity everywhere. The light-up mode is the clean
  way to see one region.
- The "missing region" reading is from phrases and old clusters, not from asking Jev with a candidate new region.
  That test would cost about $0.94 for a full re-ask. Asking only the 1,374 no-home works would cost about $0.08.
