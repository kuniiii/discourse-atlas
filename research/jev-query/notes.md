# What Jev can do for the atlas's search

3 Dec 2026. A trial of 30 realistic queries against the full-text map (16,057 works), Jev 1.14.0 (TypeSafe).
Every number here is computed by `stats.py` from `results-run1.json`, `results.json` and `verdicts.json`. The
"helped / hurt" calls are Claude's judgement, query by query (`verdicts.json`), not a measurement.

## Findings

**Cost and speed.** 276 Jev calls, 1,882,949 input tokens, $0.0791 in all (run 1 $0.0237, run 2 $0.0553, one probe
$0.00004). A call takes 184 ms at the median (p90 291 ms, slowest 1,223 ms), measured from the box, through polite.
Size barely matters: one tiny question took 166 ms, a call with 60 scores and 3 choices 217 ms, a call over all 3,475
phrases 311 ms. Per query: the "read" call $0.00007, the "rank" call $0.00048, the phrase sweep $0.00115. The
recommended pipeline (read, then rank) is about $0.0006 a query, $0.60 per 1,000; with the sweep about $1.80 per 1,000.
Read then rank, one after the other, takes 390 ms at the median. Fast enough for type-ahead on a pause, not per key.

**What Jev is good at here.**

1. **Cleaning the candidate terms (helped on 21 of 30).** Each of 60 candidate phrases gets a 3-level score: same
   topic, neighbouring, unrelated. It hides the junk the free side brings in: word hits that mean something else
   ("open coding" and "qualitative coding" for "vibe coding"), and the drift of the embedding for short or vague
   queries ("evals": facial recognition, eye movements; "overreliance": depression, loneliness; "MCP vs A2A":
   biomarkers, physicians). It splits the rest into "same topic" chips and "around it" chips. It over-hides when
   it lacks the context: for "MCP vs A2A" it also hid lethal trifecta, access control and vulnerabilities, which
   are the security side of MCP. So hidden terms stay one click away.
2. **Rescuing the embedding when the words are off.** "promt engineering for designers": the typo sends the
   embedding to fabrication and CAD (63% of the vote of the 50 nearest works). Jev reads it as prompt: region
   "Design, creativity and generative images" at 1.0, and it hides cad, fabrication, 3d printing, textiles.
   "overreliance" and "trust": the embedding's nearest work is a hub item; Jev's cluster pick ("Explainable AI,
   trust and reliance", 1.0 and 0.99) is right.
3. **Reading intent that code cannot (helped on 5 of 30, decisive there).** "who is building ai coding agents":
   intent "who" at 0.99 turns on the YC lens, and the view shows Compyle, Codevisor, Current instead of papers.
   "where is the research gap on older adults...": "gap" at 0.99, and the best work it picks is a systematic
   review. "MCP vs A2A" and "how does HCI research see coding agents compared to what startups build": "compare"
   at 1.0 and 0.99, which can switch the results to a split view. On the 21 other queries the intent is
   "explore" and changes nothing.
4. **Picking the best work among 30 (helped on 16 of 30).** "multiplayer agents": "qm - Multiplayer agent harness
   for work" at 0.84 (fuzzy put a YC one-liner first). "design systems and ai": the Schema 2025 talk "The future of
   design systems and AI" at 0.59. "agents that use the browser": Browser Use at 0.9. The median top probability
   is 0.45, so it is a pick to pin, not a ranking.
5. **The region of a free-text query.** Jev's top region agrees with the embedding's vote on 26 of 30. Of the 4
   where they differ, Jev is right on the typo and arguably on "agent ux" (design rather than agent products).
   It is stable: with the options in reverse order the top region changed on 1 of 30 (a 0.51 / 0.42 case) and
   the top cluster on 1 of 30. Run 1 and run 2 gave the same top region on 29 of 30.
6. **The wide net.** All 3,475 phrases in 14 Choice questions of 250, one call, 311 ms, $0.00115. Of the 28
   winners per query a median of 15 are rated not unrelated and were not among the free side's candidates.
   Good hops: "multiplayer agents" gives CSCW, group interactions, real-time collaboration; "trust" gives honesty,
   legitimacy, privacy; "overreliance" gives automation bias, trust calibration, cognitive offloading, cognitive
   surrender; "co-creativity in music" gives real-time collaboration, remixing, group ideation.

**What Jev is bad at here.**

1. **Hard filters from yes/no questions.** One yes/no per source (run 2) agreed with the words of the query on 25
   of 30; one Choice over sources (run 1) on 29 of 30. The yes/no answers added YC to "what hacker news thinks of
   claude code" (0.68: the top of the view became YC companies), made "sensemaking tools for literature review"
   YC only (0.50), and said 0.24 to talks for "AI Engineer talks about RAG". Rule: what the query names outright is
   code's (regular expressions); Jev's source answers are chips, off below 0.8.
2. **Ambiguity.** For "cursor" Jev's "could it mean several unrelated topics?" says 0.92, which is useful. But its
   region and cluster pick only the IDE (0.83, 0.97), and the term scores hide 28 of 60 terms: much of the pointer
   sense (target acquisition, gestures, eye tracking), but also composer and zed, which belong to the IDE sense. The "which do you mean?" row has to come from the embedding's split (two
   regions with 20% or more of the vote), with Jev's flag as the trigger.
3. **Clusters.** Jev's top cluster agrees with the embedding's on 17 of 30. Some differences are Jev being right
   (drift cases), some Jev being wrong ("vibe coding" put in "AI product teams and deployment" at 0.71).
4. **Product knowledge.** It rated "lovable" unrelated to vibe coding (0.81). It knows words, not this year's tools.
5. **The sweep's noise and its check.** The sweep also brings generic terms ("artificial intelligence", "machine
   learning", "deep learning") and odd ones ("mood" for vibe coding, "cosine similarity" for RAG talks). The
   3-level check of the 28 winners rarely says unrelated, so it does not filter them. Show sweep terms as a
   separate, quieter row, or drop it.
6. **Choosing which fact to show.** Jev's pick matched a simple intent rule on 8 of 30, with a median top
   probability of 0.52. Twice it picked a fact that only restated the filter ("100 of 100 are from 2026").
   Not needed: map intent to fact type in code.

**The flaneur test (Peter's seed: "interfaces for agentic development environments").** Jev does not make
"multiplayer" pop out on its own. Neither the free side's 60 candidates nor the sweep had it. On the free side
"multiplayer agents" ranks 148 of 3,475 phrases by nearness to the seed's 30 nearest works ("agent collaboration"
56, "human-agent collaboration" 76, "multiplayer" 196); the rank call saw only the nearest 80. When shown to Jev
(`probe_multiplayer.py`, 164 ms, 900 tokens), it rates "multiplayer agents" neighbouring at 0.68, "agent
collaboration" 0.86, "real-time collaboration" 0.85, "pair programming" 0.83. So the recipe is: widen the free
pool to the nearest 250 phrases and let Jev mark the neighbours. The embedding finds the area, Jev sorts it.

**Verdicts by query** (Claude's reading): helped 14, mixed 7, not needed 8, hurt 1. Not needed is where code
read the filters (CHI 2026, UIST 2025, Lenny's Podcast, talks) and the embedding was already right.

## How the trial ran

- `queries.json`: 30 queries, written for designers, engineers, founders and HCI researchers: the flaneur seed,
  vague ones (evals, trust, overreliance), typos (agent memroy, promt engineering), sources and years named (CHI
  2026, UIST 2025, Lenny's podcast, AI Engineer talks, hacker news), comparisons, an ambiguous word (cursor).
- `prep.py` (free, local): typo-tolerant word match on titles and phrases, filters read from the words
  (years, venues, sources, named shows), the query placed in the map's space (embeddinggemma-300m, 14 ms a query
  once loaded), the nearest works and the region and cluster vote of the 50 nearest, candidate phrases (fuzzy,
  nearest to the centroid of the 30 nearest works, over-represented in the 100 nearest). Writes `free.json`.
- `trial_run1.py` (run 1, `results-run1.json`): read, rank, fact, plus a reversed-order repeat and a latency floor.
- `trial.py` (run 2, `results.json`, the pipeline as recommended): read, filters in code, rank inside the
  filters, the sweep and its check, a fact. Run 2 fixed what run 1 showed: the rank call now sees only works inside
  the filters, a named show is a filter, and facts are counted over the 100 nearest inside the filters.
- `probe_multiplayer.py`: the one-call flaneur probe above. `stats.py` computes every number here into
  `stats.json`. `show.py` and `show2.py` print the runs for reading.
- Every Jev call went through polite with the key read at run time. The scripts stop before any call that would
  pass the budget.

## Three designs

All three keep the instant part in the browser: fuzzy match on titles, names and phrases, filters read from the
words, and each work's precomputed nearest phrases (as on board 13). Jev arrives about 200 to 400 ms after the
person stops typing.

### 1. The reading line

The ⌘K palette as today: as you type, fuzzy rows of works, terms and groups appear at once. When you pause
(150 ms), a line appears under the input, in words, each word a chip:

`Reading this as: [who builds it 0.99] [YC companies] in [AI coding and software engineering 0.95]`

- Chips from the words you typed (CHI, 2026, "hacker news") are solid and fixed. Chips from Jev are outlined, with
  their probability as a small bar. Below 0.8 a chip is shown but off; click to turn on, click x to remove.
- A second row, a moment later: "Same topic" chips (add to the query) and "Around it" chips (hop), from the term
  scores. "12 terms hidden as unrelated, show" keeps the removal honest.
- Jev's best work is pinned on top with "picked by a model, 0.84".
- When "could it mean several things" is 0.7 or more and the embedding's vote splits, the line asks instead:
  "Which do you mean? [AI coding] [Sensing, pointing and input]".

### 2. The compass (for the flaneur)

You type a term or pick one. The map pins its place, and around the pin three rings of phrases:

- inner ring: same topic (Jev 0.5 or more on "same");
- middle ring: neighbours: the nearest 250 phrases by meaning, kept where Jev says "neighbouring" (this is where
  "multiplayer agents" would sit for Peter's seed);
- outer ring, quieter, marked "from the whole vocabulary": the sweep's terms that the embedding did not offer.

Each chip's weight is its probability. Click a chip to hop: the pin moves, the rings recompute, the trail stays as a
breadcrumb ("agentic development environments, agent collaboration, multiplayer agents"). Right-click "not this"
removes a chip and the rings fill from the next candidates. The results list under the compass is the works that
carry the current term, grouped by source, so "who are the competitors" (YC, talks) and "what has HCI research
done" (papers) sit side by side.

### 3. Ask and split

When Jev reads a question with confidence (0.8 or more), the results change shape:

- compare: two columns, one per side (research and YC for query 30; MCP and A2A for query 12), with the terms both
  sides share in a strip between them;
- who: a company list with batches;
- gap: what research has and talks and YC lack, counted by code, plus the reviews first;
- new: 2026 against 2025 within each source, counted by code.

The reading line from design 1 heads it, so a wrong reading is one click to fix.

**The one I would pick: the compass, with the reading line as its header.** Peter's own case is the flaneur, and
the trial says the reliable gain is Jev sorting the embedding's neighbourhood into same, neighbouring and junk
(21 of 30). The compass is that gain made visible and walkable. The reading line costs one small call and fixes the
"who" and "compare" questions on the way. Design 3 can come later as two of its shapes (compare, who), since only
5 of 30 queries needed it.

### What it needs to run on the site (needs Peter's OK; nothing was built)

- A small server that holds the Jev key, for example a Cloudflare Worker with the key as a secret: `POST /read {q}`
  and `POST /rank {q, candidates}`, both a fixed question set, so the page cannot send arbitrary questions on
  Peter's key. A cache by normalised query, a rate limit per visitor, and a daily spend cap (read and rank cost
  $0.00055 a query at the median, so $1 a day is about 1,800 searches).
- The embedding of free text: either the same server runs embeddinggemma (a 300M-parameter model held in
  memory), or the page skips it and builds candidates from the fuzzy matches' precomputed nearest phrases, which
  ship with the page. The second needs no model at query time.
- A no-server option: run the rank call once ahead of time for every phrase of the phrase map as the query (3,475
  calls; about $1.70 at the rank call's median size) and ship the answers as JSON. Then every query that resolves
  to a phrase (most palette queries, by design) has Jev's chips with no live call; only free sentences ("where is
  the research gap...") would miss. That spend is above the cents of this trial, so it needs Peter's OK too.
- The project rule says model calls only through this session; a live site calling Jev is a new use, so it needs
  his explicit OK before anything is deployed.

## Limits

- One run per query and one judge (Claude). The "helped / hurt" calls are a reading, not a score against gold.
- Latency is from the box in Copenhagen through polite, one call at a time; a visitor's round trip adds their
  own network and the server's.
- The free side here is Python written for the trial (word match with edit distance); a browser library would
  rank a little differently. The filtered sets use the 300 nearest overall and the 150 nearest per source, so a
  tight filter (UIST 2025 voice) leaves few works (6).
- The facts are a small set chosen by code for this trial.
- Jev sees only the query and the option names (and the region and cluster lines). It does not see the works, so
  its "best work" reads titles only.
- Model labels: region and cluster names, phrases' types and Jev's answers are a model's.
