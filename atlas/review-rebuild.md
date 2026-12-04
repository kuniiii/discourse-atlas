# Review of the chapter-fix rebuild (2 Dec 2026)

An independent recount after YouTube's automatic chapters left the corpus. I did not trust the rebuild report. I
recomputed from `corpus/` and the snapshot in `corpus/work/attic-2026-12-02/` with my own code. The scripts are in
`corpus/work/chapter-fix-2026-12-02/review/` (run from that folder; `chk1*.py` share one loader).

**Verdict.** The rule is applied correctly and almost every stated number recounts. Four kept model names now
describe groups that changed a lot, and one sentence in `research/spoken.md` hides those merges. The Atlas corpus page
still describes the old venue sampling. Those are the must-fixes.

How I checked: my own timestamp parser, independent of `spoken_text.py`; my own counts from `items.jsonl`,
`phrases.json`, `item_phrases.json`, `map.json`, `currents.json` and the names files, old against new. The only project
script I ran was `atlas/checks/recompute.py` (it writes nothing): 7,837 values, 0 fails. Browser: agent-browser,
session ca-review, 1280 x 900, page text only, no screenshots, closed. No outside requests, no Jev calls.

## 1. The rule was applied

- **No automatic chapters are left.** For every talk and episode with a cached video (1,613 of 1,723; 110 episodes come
  from feeds), I counted the description's timestamp lines two ways:
  - a time anywhere in the line, clock times left out;
  - a time at the start of the line.
- **Results:**
  - 0 items have chapters where the description has fewer than 3 timestamp lines.
  - 0 items lack chapters where the description has 3 or more lines that start with a time.
  - 838 items have chapters, and every chapter title is in the description. Five differ only by a time or a cut
    link (T201, T232, T294, T301, T1212).
- **Core points.** Every core point taken from "the longest chapters" is one of the item's own chapters. All 768
  podcast points appear verbatim in the YouTube description or the feed notes.
- **The code.** Nothing reads yt-dlp's `chapters` field. The only `chapters` readers are `build_phrases.py`,
  `phrase_candidates.py` and `build_corpus.py`, and they read the item's own field.
- **The outputs.** I searched the table (`detail.json` and `data.json`), `corpus/page/data.json` and
  `atlas/data.json` for 2,471 yt-dlp chapter titles longer than 25 characters that are not in their description. None
  is there. The one string match is a paper title (A4445).
- **Sample of 20 talks with fewer than 3 timestamp lines** (seed 20261202): T220, C55, T387, T15, C187, T172, T1263,
  T302, T1341, T300, T11, T372, T1221, T1359, T41, T568, C99, T191, T200, T98. All 20 have 0 chapters, and all 20 have
  automatic chapters in yt-dlp (6 to 21 each).
- **Sample of 10 talks with creator timestamps.** In each, the chapters match the description's timestamp lines one
  for one: T1031 13/13, T399 13/13, T1176 9/9, T797 25/25, T773 27/27, T1149 11/11, T1160 11/11, T836 16/16, T966
  7/7, T878 17/17.
- **Feed fallback.** None of the 14 YouTube-matched episodes that now have no chapters has a timestamp list in its feed
  notes, so no creator list was lost there.

## Must-fix

**M1. Current 17 keeps "Voice agents, speech and tool calls", but it holds no tool-call phrase.**
- Its phrases match the old current at Jaccard 0.805, so the rule kept the name.
- But the 8 phrases that left include "tool call" (now in current 47) and "tool calling" (now in current 41).
- Items fell from 646 to 426, and talks from 201 to 80. Item Jaccard is 0.66.
- Its core is now voice agent, speech, voice ai, audio, voice, interruption, transcription, customer support.
- Its line still ends "plus talks on agent tool calls".
- Fix: rename it and rewrite the line. Three current names now say "tool calls" or "tool calling" (17, 41, 47).

**M2. Current 14 keeps "Robots, physical AI and data centers", but it almost doubled.**
- Phrase Jaccard is 0.611, just over the bar. Item Jaccard is 0.55, and items rose from 436 to 794.
- It took all of old "Simulating people and digital twins" and parts of "AI video generation and world models" and
  "Foundation models, vision and synthetic data".
- Joined phrases: simulation, world model, foundation model, generated video, video model, AI-generated video,
  digital twin, generative agent, human behavior, market research, physics, AI scientist, agent evals.
- Its core now: robot, robotics, simulation, manufacturing, data center, human-robot interaction, physical ai,
  foundation model, world model, logistics, generated video, physics.
- Fix: name it again. The name and line miss half of what it holds.

**M3. Current 1 keeps "Trust, explanations and AI-assisted decisions", but it took in a whole current.**
- It absorbed 16 of the 18 phrases of old "Human-AI teams and collaboration": collaboration, human-AI team,
  teamwork, AI teammate, human-AI teaming, team dynamics, group dynamics, common ground and more.
- Its phrases rose from 42 to 62 (Jaccard 0.625). "collaboration" and "human-ai team" are in its core.
- The teams theme now has no name anywhere among the currents.
- Fix: name it again, for example around trust, explanations and human-AI teams.

**M4. Region 4 keeps "AI business, work and risks", but its business part left.**
- Item Jaccard is 0.716, but the 22% that left is exactly the business part.
- 349 items and both YC business clusters (16 and 17) went to new region 3, "AI-native firms and business software".
- Region 4's YC items fell from 362 to 145.
- Its top phrases now: ai coding, engineer, coding assistant, security, ai agent, vulnerability, ai engineering.
  Before they were: ai native, ai agent, ai coding, engineer, startup, coding assistant, law firm.
- Its line still says "plus YC AI-native finance, sales, legal and insurance startups". Those now live in region 3.
- Fix: name it again, or at least rewrite the line. Two neighbouring regions now both claim "business".

**M5. `research/spoken.md` says "Two new currents each hold half or more of two old ones". The recount gives
seven.**
- New currents 0, 1, 3, 8, 11, 14 and 16 each hold half or more of the phrases of two old currents.
- Five of them kept one old name: 0 (took old 47), 1 (old 30), 8 (half of old 12), 11 (old 37) and 14 (old 45).
- "5 of them into a current that kept another old name" is true, but it reads as minor. It is the merges M2 and M3
  come from.
- Fix: say that 7 new currents merge two old ones, and that 5 of them kept one name. The rebuild report has the same
  sentence.

**M6. The Atlas corpus page states the old venue method.** This predates the chapter fix: `corpus/page/src/page.html`
was last edited on 1 Dec at 22:18, before the venues were taken whole. It is wrong method text on a page, so it
belongs here.
- In Sources (src line 594): "The other venues were selected by AI keywords when they were fetched".
- In the Jev note (line 1301): "while the other venues were picked by AI keywords".
- In Limits: "Venue companions (adjunct, companion tracks) are keyword samples, not whole tracks". Companion and
  adjunct tracks were dropped.
- Also in Limits: currents use "a fixed sample spread over quarters" of arXiv. The currents now draw a new sample in
  each of the 30 runs, as the same page's Currents section says.
- Fact (README, `sources-history.md`): CHI, DIS, IUI, C&C and PACM HCI are taken whole from Crossref, and papers
  not about AI are dropped.

## Should-fix

**S1. "What shapes the currents: venue papers 41%" comes from a script with the wrong phrase set.**
- `chapter-fix-2026-12-02/shapes.py` puts a phrase in range by counting every non-podcast item. That includes
  Hacker News and every arXiv paper, so it uses 2,982 phrases. `build_currents.py` counts only fitted voters, which
  gives the graph's 2,120.
- With the build's set: venue papers 40.3%, talks 26.9%, arXiv 22.8%, YC 10.0%. That rounds to 40/27/23/10, not
  41/27/23/10.
- The snapshot recounts at 39.1/29.0/22.1/9.8 either way, which matches the old text.
- Whole counting for talks is 35.8% either way, so the stated 36% holds.
- Fix `shapes.py`, then the four places that say 41%: README twice, `spoken.md`, `sources-history.md`.

**S2. Current 8, "AI assistants, writing and authorship", took half of old "Games, NPCs and interactive
storytelling".**
- Joined phrases: narrative, storytelling, interactive narrative, interactive storytelling, authoring tool and more.
- Phrases rose from 25 to 37 and items from 671 to 923.
- The name still fits writing. Consider adding storytelling.

**S3. Current 11, "Natural language interfaces and user intent", took all of old "Model behavior, alignment and
training".**
- alignment, model behavior and misalignment are 3 of its 12 core phrases. The name does not say so.

**S4. Pull quotes now count as chapters.**
- The time-at-start rule takes `(1:48) "GitHub is effectively an archive of SLOP PRs..."` as a chapter.
- T1087 gains 4 quote "chapters", T1092 gains 5 and T1207 gains 5. YouTube itself did not make these chapters
  (T1087: 15 against YouTube's 11).
- 3 of T1087's 5 core points are pull quotes. Across talks and podcasts, 18 items have chapters that open with a
  quote mark (11 before).
- `spoken.md` says the rule "keeps pull-quote times like (9:46) in the prose". That holds only for a time in
  brackets in mid-line.
- T294 gets 16 "chapters" where YouTube made 8: its prose paragraphs with bracketed times count too.
- YouTube's rule, as quoted in `spoken.md`, also needs the first time at 0:00 and times in ascending order. The code
  checks neither.
- The words are still the channel's own, so the corpus rule holds. But core points and chapter counts are off for
  these items.

**S5. Item ids are no longer stable.**
- 17 Hacker News stories have new H ids.
- Six old H ids now name different stories: H19792, H19812, H19813, H19815, H19818 and H19830.
- P54 to P60 shifted.
- The README still says "existing items keep their ids". A saved link like `#item=H19792` now opens another story.
- Jev's answers are safe: Hacker News answers are keyed by source key, and the P answers were moved with their
  episodes.
- Before links are shared: build H ids from the Hacker News objectID and P ids from show and date. At least, state
  that ids can change.

**S6. The updated agreement counts in `ai-flag.md` come from mispaired items.**
- The note says "(2 Dec 2026: ... 5,684 both, 787 neither, 342 word rule alone, 225 Jev alone)".
- `ai_flag_eval.py` pairs the 1 Dec word flag (`items.before-ai-clean.jsonl`, by id) with Jev's answers, which are
  now rekeyed.
- In the 1 Dec file, P55 is "From Uber to Apple" (word rule yes). Jev's P55 is now Composio (yes).
- So the one item that moved from "word rule alone" to "both" is a pairing artefact, not a measurement.
- Fix: keep the 1 Dec numbers, or recompute by episode.

**S7. The Atlas corpus page says "1,521 of 1,539 talks carry the YouTube description and chapters their channel
wrote".**
- 1,521 talks have a description. Only 778 have chapters now (1,477 before).
- Fix: split the sentence (`corpus/page/src/page.html` line 624).

**S8. The Cluster Atlas foot leaves out the podcasts' map line.**
- It says "Each item is one line (a talk or paper title, a YC one-liner, a Hacker News title)".
- Podcasts are the title plus the first two core points. That is the only map input this fix changed.
- The names line "(map 15 of 78, currents 8 of 52)" reads as if there are 52 currents.

**S9. `spoken.md` says the 79 phrases that fell under the floor are "most only in builder text".**
- 35 of the 79 have no research items. 76 of the 79 have talk items.
- All three examples have research items ("real-time AI": 19 of its 30).
- Say "76 of 79 had talk items; 35 were builder-only".

**S10. Some newly written names and lines overstate.**
- Current 16's line says "Mostly AI Engineer talks", at 45%.
- Cluster 36's line says "Mostly YC startups", at 37%.
- Current 47's name says "agent loops and learning agents", but its 5 phrases are tool call, observability tool,
  ACP, model provider and exfiltration.
- Clusters 9 and 12 say "Mostly AI Engineer talks" at 46% and 48%. They were already at 48% before the rebuild.

**S11. Nothing ties the names to the build.**
- The atlas guard now reads the currents count from `currents.json`, so it checks the file against itself
  (`build.py` line 632).
- Nothing stops `names-*.json` from riding on new ids after a rebuild.
- Fix: store a member fingerprint with each name, and fail the build when a named group matches its fingerprint at
  Jaccard under 0.6.
- `atlas/SPEC.md` line 61 still says "the 52 currents".

## Notes (no change needed now)

- 61 AI Engineer talk descriptions read as third-person summaries ("The presenter notes", "The video highlights").
  They are probably written by the channel's own tools. In 5 of them (T250, T294, T301, T964, T965), such text is
  also in the chapters or core points. The README says descriptions may be machine-written; a later round could flag
  these.
- The map's move is noise, as the report says. `map_sensitivity.json`: the old inputs rebuild exactly (1.0), and with
  the old podcast lines put back it gives 0.815 and 0.723. My own ARI against the snapshot is 0.746 for regions and
  0.708 for clusters (0.732 and 0.695 on fitted items only). So 24 map names changed because of fit noise, not the
  fix.
- The name rule's Jaccards match mine to within 0.02 (they likely counted works rather than items). No decision flips.
  Cluster 61 ("Human-AI teaming and collaboration") is 0.643 on all items but 0.581 on fitted items. It is borderline,
  and its top phrases still fit the name.
- About 12 chapter lines with a domain name are in kept chapter lists, consistent with the 12 cut titles.

## 2. Numbers recounted (all match unless listed above)

**corpus/README.md**
- Items: 16,967 in all; talks 1,539; research 9,226 (venue 2,867, arXiv 6,359); Hacker News 4,696; YC 1,322;
  podcasts 184.
- Every row of the source table matches, with its 2025, 2026 and about-AI counts: AI Engineer 1,339/390/949; Config
  177/92/85/70; Hatch 23/13/10/14; UIST 457/206/251/251; podcasts 90/94.
- `ai_by`: word rule and Jev 12,083; word rule 756; Jev 2,467; event 1,339; not about AI 322 (UIST 206, design
  talks 107 + 9).
- Twins 910. Fitted 8,912, placed 8,055. 10 papers have no abstract.
- Raw files: Hacker News 20,568 (November 977 against 974 at first fetch); arXiv 13,725 listed, 8,968 filed under
  cs.HC first.
- Dropped: YC 151, Bluesky 135, newsletters 85. Venues 5,130 in all, 2,410 about AI.
- Talks: 1,322 AI Engineer talks with text, median 164 words; 767 keep chapters. 32 are tagged `host_own`. Design
  talks about AI: 84 of 200.
- Podcasts: 675 episodes, 446 about AI, 184 kept, 74 from YouTube. Core points from the show's list 56, from
  chapters 98, none 30. 768 points.
- Phrases: 10,832; kept 3,402 topic, 314 product, 210 method, 178 org (4,104); not kept 5,935 generic, 609 fragment,
  184 person. 12,078 links added. 3 single-show phrases and 19 self-naming phrases dropped. The 7 new candidates are
  in `review-out-new16.tsv`.
- Examples: agent into AI agents 1,009, coding 324, conversational 291, LLM 177, voice 81; agent systems 158, agent
  harness 54. engineering into prompt 114, software 106, AI 49, context 30, harness 10.
- Phrase map: 3,475 phrases. Space eval: 12% of neighbours from other lenses, 46% share a phrase, 4% at random.
- Map cap check: region ARI 0.501, cluster ARI 0.457; uncapped 91% and 78% Hacker News; capped 89%.
- Currents: 48 from 2,120 phrases; stability 0.66 to 1.00. Talks in any current 91.7%, podcasts 91.8%. Currents with
  10 or more talks: 39 of 48. Single-stream phrases: 7.0% (talks 188, YC 44, venues 43, arXiv 12, podcasts 1).
- Stability: resamples 0.714; other draws 0.831 to 0.846; every arXiv paper 0.453; no arXiv 0.654; whole counting
  0.814.
- Jev: 3,464,367 tokens, $0.1455. Added this run: 1,508 tokens for the item cache and 1,191 for the raw cache, 2,699
  in all.
- A podcast's 8 nearest neighbours: 5% same show, 93% other lenses.

**research/spoken.md, new section.** Every cell of the source table matches.
- AI Engineer 526 / 77 / 556 (525) / 15,594 to 10,607. Config 158 / 0 / 158 (158) / 1,470 to 76.
- Hatch 15 / 1 / 15 (15) / 197 to 46. Latent Space 9 / 7 / 10 (9) / 590 to 483.
- Dive Club 2 / 1 / 1 (1) / 422 to 390, counted over the 42 matched episodes (415 with the 2 new ones).
- All sources: 710 / 86 / 740 (708) / 19,795 to 13,124.
- 796 texts changed, 3 proses changed. 17 design talks lost the flag (Config 15, Hatch 2); Jev's top answer among
  them is 0.43.
- Podcasts: 446 about AI (was 447). 2 left (P55, P60) and 2 joined (P54, P57); ids P54 to P60 shifted.
- Phrases: 11,068 to 10,832; kept 4,177 to 4,104; 7 new kept phrases; 80 dropped (79 under the floor, 1 now
  generic); 717 changed and 3,380 unchanged.
- Counts: AI agents 1,039 to 1,009, MCP 217 to 198, testing 244 to 224, "ai native" 210 to 209.
- Kept phrases per talk, median 12 to 11. Talks' share of links 15.2% to 14.0%. Their share of phrase pairs 26% to
  24%.
- Currents with 10 or more talks: 43 of 52 to 39 of 48. Talks in any current 95.5% to 91.7%; podcasts 93.5% to
  91.8%.
- Map ARI 0.75 and 0.71. 13 podcast map lines changed. 32 currents keep a name and 16 are new. 4 regions and 20
  clusters were renamed.

**research/sources-history.md and research/ai-flag.md**
- The 2 Dec additions match: 20,565 then 20,568 stories; 0.50 and 0.46; 91%, 78% and 89%; 48 currents from 2,120
  phrases; stability as above; 4,104 kept phrases at 7.0%.
- In `ai-flag.md`, Config 70 of 177, Hatch 14 of 23 and the `ai_by` line all match. The exceptions are S1 (41%) and
  S6 (agreement counts).

**atlas/notes.md and atlas/index.html**
- 16,057 dots; 3,519 outside their own cluster's outline (12,538 inside).
- Average kept phrases per item: venue 9.9, arXiv 10.4, Hacker News 1.2.
- Weights: arXiv 1,500 / 5,449 = 0.2753; Hacker News 1,500 / 4,696 = 0.3194.
- 43 series. Cell labels: 115 and 292 cells; single-word leads 7 and 43 (before: 4 of 105 and 30 of 268).
- Starting box: 342 works and 365 items. 11a is the largest of the 5 even clusters (my own pooled recount: 11a, 11b,
  8b, 14e, 5f).
- File sizes: data.json 3,273,749 bytes, index.html 3,484,554, artifact.html 3,484,127.
- Page text: box rows 30 + 62 + 130 + 136 + 7 + 0 = 365. Rank denominators: CHI 2026 876 have citations (of 880);
  UIST 2026 251; DIS 2026 141.
- Model names on the atlas and corpus pages equal the names files: 0 mismatches.

**corpus/page and corpus/table**
- Every number on the page is filled from data, and the data recounts.
- Talks by event, design conferences 84 of 200, research rows, YC batches and podcasts all match: 446 of 675 (66%);
  core points 56/98/30 and 154 with points.
- "agent": 3,137 items (talks 888, papers 1,392, news 244, YC 542, podcasts 71).
- Currents: 48 with 5 to 82 phrases; 569 podcast placements across 39 currents; ARI 0.71 and 0.84.
- The exceptions are M6, S7 and the "1.7%" design share. That share is computed on the page with /\bdesign/; a
  case-blind count gives 1.8%.
- Corpus table filters: every source count matches `items.jsonl`.
