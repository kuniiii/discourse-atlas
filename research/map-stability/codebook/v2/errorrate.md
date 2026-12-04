# Codebook v2: how often the classifier puts a work in the right region

Made on the night of 3 Dec 2026 for the HN bar, check B4 (`research/hn-bar.md`). Every number here is computed by
`gold/score.py` from the saved answers; its full output is `gold/scores.md` and `gold/scores.json`. No Jev call was
made and nothing was fetched.

## Outcome

Jev's top region was one of the regions the readers chose for **93.3% of 300 works (95% interval 90.7 to 95.8%)**.
It was the readers' first choice for 84.0% (80.0 to 88.0%). On the 211 sampled works where Jev is sure (top ≥ 0.7,
near the map's clear-cut band) it is right 97.6% of the time. Under 0.5 it is right about two times in three.

The big caveat: the two readers were two Claude agents, not people. They agreed with each other far more than human
coders do (same first choice 94%, kappa 0.94). So this is an agreement rate between two kinds of model reading the
same written codebook. It measures whether Jev applies the codebook the way a careful reader would, not whether people
would sort the works the same way.

## One sentence for the public page

"Two separate AI readers, blind to the classifier, sorted a stratified sample of 300 works by the written codebook; the
classifier's region was one they chose for 93% of works (91 to 96%) and their first choice for 84% (80 to 88%)."

If Peter wants "checked by hand", it needs people: 50 to 100 works coded by two humans would do (see the end).

## What was done

1. **Sample** (`gold/sample.py`, seed 20261203, output `gold/sample.json`). 300 of the 16,057 works (items without
   `twin_of`). The works were sorted by stream, then Jev's v2c top option (18 regions or None), then Jev's band, then
   a seeded random key; one random start, then every 53.5th work. Every stream x region x band cell gets its share to
   within one work, so plain shares over the sample estimate shares over the map. The sample has 102 arXiv, 88 Hacker
   News, 53 venue papers, 29 talks, 25 YC companies and 3 podcasts. Bands: 209 clear, 57 split, 8 lean, 22 no clear
   home, 4 None (the map's shares predict 203, 60, 12, 22, 3).
2. **Text.** Each reader saw exactly the text Jev saw (`common.item_text`: title, the first 600 characters, up to five
   key points) plus a line "Source: ...". Many Hacker News works are only a title, for Jev and for the readers.
3. **Readers** (`gold/judge_a.jsonl`, `gold/judge_b.jsonl`; their packets in `gold/packet/`). Two separate Claude
   subagents, run at the same time. Each read only the codebook v2c text (the instruction, 18 regions with their
   descriptions, None) and the 300 texts, in its own shuffled order, in files of 50. Neither saw Jev's answers, the
   other reader, or the project. Each gave a best region and, when a second fit nearly as well, a second; or None.
   They were told not to write code that classifies.
4. **Scoring** (`gold/score.py`). Jev is right for a reader when its top option is in that reader's set of one or two.
   The headline (fixed before the readers answered, logged as a ruling) is the mean over the two readers.
   Intervals: Wilson for a plain share, percentile bootstrap over works (10,000 draws, seed 20261203) for a mean.

## Reader against reader

| Measure | Value |
| --- | --- |
| Same first choice | 94.0% (90.7 to 96.2%), Cohen's kappa 0.936 |
| Sets share a region | 100% (98.7 to 100%) |
| Mean Jaccard of the sets | 0.919 |
| One reader's first choice in the other's set (mean of both ways) | 98.7% (97.7 to 99.5%) |
| Second region given | A 102 works, B 105 |
| None as first choice | A 5, B 5 (the same five works) |

This is too much agreement for two independent coders on an 18-way topic scheme. Human pairs on schemes like this
usually agree a good deal less. The two readers share a model and its habits. Read the 94% as a ceiling
for model readers, not for people.

The readers also gave a second region for about a third of the works, more than the brief's "most items null". A
second region makes the set-based score more lenient, so the first-choice score (84%) is shown beside the headline
everywhere.

## Jev against the readers

| Measure | Value |
| --- | --- |
| Against reader A | 92.3% (88.8 to 94.8%) |
| Against reader B | 94.3% (91.1 to 96.4%) |
| **Mean of the two (headline)** | **93.3% (90.7 to 95.8%)** |
| Strict: right for both readers | 91.0% (87.2 to 93.7%) |
| Lenient: right for at least one | 95.7% (92.7 to 97.5%) |
| Jev's top is the reader's first choice (mean of the two) | 84.0% (80.0 to 88.0%) |
| On the 282 works where both readers chose the same first region, Jev's top is it | 86.5% (82.0 to 90.0%) |

The two readers' sets overlap on all 300 works, so "in the overlap" equals the strict figure (91.0%).

For scale: one reader's first choice is in the other's set 98.7% of the time; Jev's top is in a reader's set 93.3% of
the time. Jev is about five points short of a second model reader.

## By Jev's confidence

| Jev's top probability | Works | Mean top p | Right (mean of readers) | Strict | Lenient | Reader's first choice |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| 0.7 or more | 211 | 0.90 | 97.6% (95.7 to 99.3%) | 96.7% | 98.6% | 94.1% |
| 0.5 to 0.7 | 63 | 0.60 | 89.7% (83.3 to 95.2%) | 84.1% | 95.2% | 64.3% |
| under 0.5 | 26 | 0.41 | 67.3% (50.0 to 82.7%) | 61.5% | 73.1% | 50.0% |

By the map's own bands: clear 98.1% right (209 works), split 93.0% (57), lean 68.8% (8), no clear home 65.9% (22),
None on top 50.0% (4). For split works, Jev's top or second region is in the reader's set 99.1% of the time: a split
dot really sits between two regions the readers also see.

**Calibration.** Jev is underconfident. Its mean top probability is 0.79 while its set-based accuracy is 0.93. The
expected calibration error (10 bins of 0.1) is 0.142 against the mean of the readers, 0.118 strict, 0.165 lenient, and
0.079 against the readers' first choice only. In the 0.9 to 1.0 bin (121 works) it was right every time; in 0.6 to 0.9
it is right 93 to 96% while saying 0.65 to 0.85. The probabilities are a fair ranking of how sure to be, not a
literal chance of being right. The bands on the map use them as a ranking, which is the safe use.

| Top p bin | Works | Mean top p | Right (mean) | Strict | Lenient | First choice |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.2 to 0.3 | 2 | 0.26 | 100% | 100% | 100% | 100% |
| 0.3 to 0.4 | 8 | 0.36 | 81.2% | 75.0% | 87.5% | 62.5% |
| 0.4 to 0.5 | 16 | 0.46 | 56.2% | 50.0% | 62.5% | 37.5% |
| 0.5 to 0.6 | 30 | 0.54 | 85.0% | 80.0% | 90.0% | 43.3% |
| 0.6 to 0.7 | 33 | 0.65 | 93.9% | 87.9% | 100% | 83.3% |
| 0.7 to 0.8 | 41 | 0.75 | 92.7% | 90.2% | 95.1% | 79.3% |
| 0.8 to 0.9 | 49 | 0.85 | 95.9% | 93.9% | 98.0% | 91.8% |
| 0.9 to 1.0 | 121 | 0.97 | 100% | 100% | 100% | 100% |

**By stream** (right, mean of readers): venue papers 96.2% (53), arXiv 95.1% (102), talks 94.8% (29), YC 94.0% (25),
Hacker News 89.2% (88), podcasts 83.3% (3, too few). Hacker News is the weakest stream; many of its works are a bare
title.

## Per region

Precision: of the works Jev puts in a region, the share the readers accept (mean of readers; uses their sets). Recall:
of the reader choices where a reader's first choice is the region, the share where Jev's top is that region (uses
first choices only, so it is stricter than precision). n under 10 is too few to tell; 10 to 14 is thin, read the
figure as rough (an interval at n = 12 spans 30 points or more).

| Region | Jev puts here | Precision | Readers' first choice here (A+B) | Recall | Enough to tell | Jev put the misses in |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| AI business and jobs | 29 | 86% | 48 (23+25) | 94% | yes | design 2, agents 1 |
| AI models and compute | 27 | 100% | 55 (27+28) | 87% | yes | agents 3, business 2, chatbots 2 |
| Building AI agents | 25 | 92% | 55 (29+26) | 78% | yes | security 3, models 2, behaviour 2 |
| Health and accessibility | 22 | 95% | 48 (24+24) | 85% | yes | coding 2, design 2, business 2 |
| AI coding | 21 | 100% | 45 (23+22) | 84% | yes | business 3, design 2, security 2 |
| Society and policy | 20 | 88% | 32 (16+16) | 91% | yes | none 2, business 1 |
| Trust and reliance | 20 | 90% | 35 (17+18) | 94% | yes | society 2 |
| UI and product design | 20 | 82% | 28 (14+14) | 96% | yes | chatbots 1 |
| VR, wearables and sensing | 19 | 100% | 46 (25+21) | 76% | yes | health 2, agents 2, learning 2 |
| AI in education | 18 | 100% | 34 (17+17) | 100% | yes | |
| Creative AI and games | 13 | 92% | 28 (14+14) | 82% | thin | models 2, chatbots 2, business 1 |
| Security and privacy | 12 | 96% | 25 (11+14) | 76% | thin | society 2, xr 2, agents 1 |
| Model behaviour and evals | 12 | 100% | 24 (12+12) | 83% | thin | trust 4 |
| Research and writing tools | 10 | 85% | 23 (12+11) | 65% | thin | design 4, society 4 |
| Chatbots and companions | 9 | 100% | 18 (8+10) | 72% | too few | design 2, models 2, business 1 |
| Robots and self-driving | 9 | 100% | 19 (9+10) | 89% | too few | health 1, society 1 |
| Data visualization | 6 | 100% | 15 (7+8) | 80% | too few | behaviour 2, research 1 |
| Voice and speech | 4 | 100% | 12 (7+5) | 67% | too few | business 2, trust 1, design 1 |
| None of these | 4 | 50% | 10 (5+5) | 40% | too few | creative 2, research 2, society 2 |

**Weakest regions, where n allows:**
- **Research and writing tools** (precision 85%, recall 65%, thin). Its works leak to UI and product design and to
  Society and policy. The same region was fuzzy on the map (56% clear-cut); it is a merge forced by the 18 cap.
- **UI and product design** has the lowest precision (82%): it takes in works the readers put in research tools,
  coding or chatbots. This matches the magnet effect already in notes.md.
- **VR, wearables and sensing** (recall 76%) and **Building AI agents** (recall 78%) lose works to neighbours: sensing
  papers to health, agent works to security, models and evals.
- **AI business and jobs** precision 86%: it pulls in coding, creative, health and companion works that involve a company.
- Too few to tell on their own: Chatbots and companions, Robots, Data visualization, Voice, None. A per-region top-up
  sample (about 15 more works each) would settle them.

## The ten clearest disagreements

Jev's top was in neither reader's set for 13 works. The ten below put works where both readers agreed first, then by
how sure Jev was. "Fault" is my reading: codebook wording (the written regions leave the call open or point the wrong
way), classifier (the codebook is clear and Jev missed it), or thin text (too little text to judge).

| # | Work (stream) | Jev (p) | Readers | Fault |
| ---: | --- | --- | --- | --- |
| 1 | "A Practitioner's Guide to Graphs" (talk) | None (0.77) | agents, agents | Codebook. v1 named knowledge graphs under agents; v2 dropped the words, so a graph talk at an AI engineering conference looks homeless. |
| 2 | "AV1@Scale: Film Grain Synthesis, The Awakening" (HN) | Creative (0.75) | None, None | Classifier, and a corpus question. A video codec post with little AI; Jev matched "video generation". |
| 3 | "HARP: The Human-AI Research Platform" (arXiv) | Design (0.56) | research, research | Codebook. A platform for studying how people use LLMs sits between "prototyping" (design) and "AI used for research"; the research region does not name tools for studying people's use of AI. |
| 4 | "Scaling Context-Aware Task Assistants that Learn from Demonstration..." (UIST) | Agents (0.53) | xr; design/xr | Codebook. The agents tie-break ("how something is built belongs here, whatever industry it serves") pulls a sensing system paper into agents. |
| 5 | "Artificial Societies" (YC) | Society (0.51) | business/research, business/research | Classifier. The codebook says a company goes by the market it serves; Jev followed the word "societies" in the name. |
| 6 | "Low Frequency Tweeters Have More to Say!" (arXiv) | None (0.49) | society, society | Classifier, and a corpus question. "Social media platforms" is in Society; the paper has little AI. |
| 7 | "LLMs corrupt your documents when you delegate" (HN, title only) | Trust (0.47) | behaviour, behaviour | Thin text. "Delegate" points to trust, "LLMs corrupt" to failure modes; the title alone leaves it open. |
| 8 | "Foundation Models for Cross-Domain EEG Analysis Application: A Survey" (arXiv) | Health (0.42) | xr, xr | Codebook. "Brain sensing" (VR, wearables and sensing) and "medicine" (health) overlap for EEG; no tie-break. |
| 9 | "The Third Hard Problem" (HN, title only) | Society (0.41) | None, None | Thin text. Nobody can know the subject from the title. |
| 10 | "The Mythical Man-Month in the Age of AI" (HN, title only) | Business (0.40) | coding, coding | Classifier on thin text. "How AI changes developers' work" names this; Jev read it as jobs and productivity. |

The other three where Jev missed both readers: "Toad is a unified experience for AI in the terminal" (Jev design,
readers coding), "I counted all of the yurts in Mongolia using machine learning" (Jev research, readers None),
"Meta is killing off its AI-powered Instagram and Facebook profiles" (Jev business at 0.82, readers chatbots/society).

Tally of the ten: codebook wording 4, classifier 4 (two of them on works that are barely about AI), thin text 2. The
fixes are cheap in wording: put knowledge graphs back under agents, add an EEG and brain-sensing tie-break, say that
platforms for studying people's use of AI go to research tools, and scope the agents tie-break to LLM apps.

## What this does not show

- **No human readers.** Both readers were Claude. Their 94% agreement is a sign of shared habits, and any blind spot
  they share with Jev (also a language model) is invisible here. The error rate against people is likely higher.
- **Set-based scoring is lenient** when readers give a second region a third of the time. The first-choice figure
  (84%) is the stricter reading.
- **Small regions** have under 10 works each; their precision and recall are not known.
- **One sample of 300.** The interval covers sampling error, not the choice of readers.

## Next step, if Peter wants a human check

Take 60 works from `gold/sample.json` (every fifth), have two people code them from `gold/packet/codebook.md` and
`gold/packet/items.jsonl` in about 45 minutes each, and run `score.py` against their answers. That gives a human
interval of about plus or minus 8 points and shows how far the model readers drift from people.

## Files

- `gold/sample.py`: draws the sample and writes the packets. `gold/sample.json`: the 300 works with sample ids.
- `gold/packet/codebook.md`, `gold/packet/items.jsonl`: what the readers read. `gold/packet/judge-a/`,
  `gold/packet/judge-b/`: each reader's own files in its own order.
- `gold/judge_a.jsonl`, `gold/judge_b.jsonl`: the readers' answers (best, second, note).
- `gold/score.py`: recomputes every number here. `gold/scores.md`, `gold/scores.json`: its output.
