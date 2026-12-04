# Spoken sources: podcasts, talk descriptions and a second conference (1 Dec 2026)

Peter asked whether the talks side could grow with core podcasts (Lenny's, a design show he called "Deep Dive",
Latent Space, Machine Learning Street Talk, The Pragmatic Engineer) and maybe a second conference as impactful as
AI Engineer. His worry: a talk, a paper or a company is about one specific thing, while an episode covers many,
though it may boil down to three to five core points. He asked for a broad look first, a Fable advisor to push back
on skew, and calls taken against his intent. Nothing downstream of the corpus changes in this step.

## What the look around found

Two scouts measured shows and conferences with yt-dlp and public RSS feeds (no keys, nothing paid); a Fable advisor
reasoned about skew from the corpus as it stood. Every link below was opened in this run.

**The builder side was thin for a simpler reason than missing sources.** The corpus kept only the titles of the
1,339 AI Engineer talks (8 words each, 10,337 words in all, against 521,171 in research). But their YouTube
descriptions are rich: in a sample of 12, the median description had 310 words and all 12 had chapters (5 to 23).
Talks got 3.6% of all phrase-to-item links and 0.3% of the phrase pairs that build currents.

**Podcasts** (episodes from 1 Jan 2025, counted from each show's RSS feed):

| Show | Episodes | Own key points | Chapters | Notes | Call |
| --- | ---: | --- | --- | --- | --- |
| [Lenny's Podcast](https://api.substack.com/feed/podcast/10845.rss) | 141 | "We discuss:" list in 86% | 138 of 141 | Guest bio, key points, chapters; free transcripts in the feed | **in** (AI episodes) |
| [How I AI](https://anchor.fm/s/1035b1568/podcast/rss) (Claire Vo, Lenny's network) | 130 | "What you'll learn" in some | 126 of 130 | Practice: how people actually work with AI | **in**, counted with Lenny as one family |
| [Dive Club](https://media.rss.com/diveclub/feed.xml) ([YouTube](https://www.youtube.com/channel/UCkCnraWwlnBw1_i7C9-3p0w/videos)) | 131 | "Some highlights" on YouTube | on YouTube only | The design show; Peter's "Deep Dive" (shows literally called Deep Dive are tiny and not about AI) | **in** |
| [Latent Space](https://podcast.latent.space/feed.xml) ([YouTube](https://www.youtube.com/@LatentSpacePod/videos)) | 197 | none | on YouTube only | Same community as AI Engineer (swyx runs both); feed notes are a teaser | **in**, family "AI Engineer" |
| [The Pragmatic Engineer](https://api.substack.com/feed/podcast/458709.rss) | 76 | takeaways in 19% | 76 of 76 | Engineering leaders at product companies | **in** (AI episodes) |
| [Machine Learning Street Talk](https://anchor.fm/s/1e4a0eac/podcast/rss) | 84 | table of contents | 82 of 84 | ML research and the philosophy of intelligence | **out** (see below) |

Also measured and left out: No Priors and Training Data (investor-hosted; YC is already a whole lens of investor
taste), Dwarkesh (frontier-lab ideas, not practice), The Cognitive Revolution (its show notes are written by a
model), AI & I, Unsupervised Learning, TWIML, Practical AI, Design Better, The Changelog (thin chapters or tiny
reach), Hard Fork and The AI Daily Brief (news commentary: they duplicate the news lens; the Daily Brief alone has
604 episodes, half the size of the talks lens, from one voice).

**Conferences.** No builder conference is a peer of AI Engineer. The vendor events with comparable reach (Code with
Claude, OpenAI DevDay, Google I/O, Microsoft Build) repeat its agent agenda ("agent" is in 35% of AI Engineer titles
and 40 to 70% of theirs) and would turn one host's product names into phrases. What AI Engineer lacks is design:
1.7% of its titles say "design", against 39% at Figma Config.

| Event | Talks 2025-26 | Call |
| --- | ---: | --- |
| Figma Config: [2025](https://www.youtube.com/playlist?list=PLXDU_eVOJTx6rKQR1JEIktXodeHUawC_T), [2025 sessions](https://www.youtube.com/playlist?list=PLXDU_eVOJTx5c9DxIoWJZVh3dVZwIhBGB), [London 2025](https://www.youtube.com/playlist?list=PLXDU_eVOJTx4dr_d1vsmf81lj9voCGJUP), [Schema 2025](https://www.youtube.com/playlist?list=PLXDU_eVOJTx4w2uvC2CAoftEUM7V2Scmw), [2026](https://www.youtube.com/playlist?list=PLXDU_eVOJTx65_s_f3kbLB12X_LB_Qtp1), [2026 sessions](https://www.youtube.com/playlist?list=PLXDU_eVOJTx6erPKfFHtCNbyCmcCn4zrp), [India 2026](https://www.youtube.com/playlist?list=PLWlhoP-AXFI8), plus the 2025 track playlists | 178 | **in**, taken whole like UIST; Figma's own keynotes and deep dives tagged as the host's |
| Hatch: [2025](https://www.youtube.com/playlist?list=PL7WbSozefCEzFHwsMbiU4ozLZuxrBP153), [2026](https://www.youtube.com/playlist?list=PLHaM8N04zP9w) | 23 | **in**, the independent design-community voice |
| LangChain Interrupt, Code with Claude, OpenAI DevDay, AI Dev, MCP Dev Summit | 33 to 136 | out: vendor-framed or one topic |
| YC AI Startup School, Sequoia AI Ascent | 30 each | out: investor taste, celebrity keynotes |
| Google I/O, Microsoft Build, GitHub Universe, WWDC; PyTorch, Ray, GTC; UXDX, Mind the Product | many | out: product catalogues, infra, or tiny reach |

## The advisor's pushback (Fable)

- **Fatal if done naively:** transcripts as text (a passing mention would count like a paper's subject; 100
  transcripts would double the phrase graph, and currents would become "said in the same hour"), and model-written
  points feeding phrases (the summariser's vocabulary would become the builders').
- **Manageable:** the unit mismatch (one episode, many topics), host taste (each show is one editor, so treat it
  like a venue and cap it), sponsor reads and recurring segments, double counting with newsletters already in news,
  the AI flag firing on long text, views (they measure a show's audience, not a topic), and the map's centring.
- **Benefits:** a builder vocabulary of its own, a designer and product voice the corpus lacks, and an even weekly
  clock (mild, since Peter does not want lead-lag).
- **Disagreements with Peter:** podcasts are not talks (a talk is a prepared claim picked by a committee; an episode
  is a conversation steered by a host); talk descriptions come first; MLST conflicts with his own canon; Latent Space
  does not widen the view; a design conference adds a missing voice where a second AI Engineer would add volume.

## The calls

1. **Talks get their own descriptions.** Every AI Engineer talk keeps its title and gains its YouTube description
   (cleaned of links, handles and promotion) and chapter titles as text. Same items, same lens, much more of the
   builders' own words.
2. **Design conferences join the talks lens.** Figma Config 2025-26 (all editions) and Hatch 2025-26: the same unit
   as an AI Engineer talk. Taken whole, with "mentions AI" flagged by code, as UIST is, so "share of design talks
   about AI" is a real number. Sessions with Figma staff on stage or a Figma product as the subject are tagged
   `host_own`.
3. **Podcasts are a fifth lens, small and capped.** A separate lens keeps every existing number true and keeps the
   map's centring per lens clean. Shows: Lenny's Podcast and How I AI (one family), Dive Club, Latent Space (family
   "AI Engineer"), The Pragmatic Engineer. Machine Learning Street Talk is left out although Peter named it: it is
   ML research and the philosophy of intelligence, outside his canon of AI engineering plus user-facing HCI, and its
   vocabulary would form an island. It is one feed line away if he wants it.
4. **One episode is one item, and its words are the show's own.** Text: the episode title, the cleaned show notes,
   the show's own key-point list ("We discuss:", "Some highlights:", "What you'll learn:") and its chapter titles.
   No transcripts (their links are kept), and no points written by a model.
5. **Three to five core points, picked by code from the source.** If the show lists its own points, the first five
   of them; otherwise the five longest chapters after dropping intro, sponsor, lightning-round and outro chapters, in
   time order. Each episode says which (`points_from`).
6. **Only AI episodes, capped.** An episode counts if code flags its title as AI (the word list, or a builder tool
   or "agents" named in it) or two of its core points (never a transcript). At most 6 per show per quarter; Lenny's
   Podcast and How I AI share one family cap of 8 per quarter instead. Drawn at random with a fixed seed,
   not by views, so no show can dominate the lens. The full lists stay in `corpus/raw/spoken/`.
7. **Guards in the vocabulary and the currents.** A phrase found only in podcasts must appear in two shows (or it is
   a show's own boilerplate). Podcasts do not vote in the currents in this round: currents are built from the other
   lenses, then episodes are placed into them by the usual membership rule.
8. **One episode, one item across lenses.** A Latent Space post in the news lens that is a podcast episode kept in
   the podcasts lens leaves news (`also_in` records it).
9. **Employer filter.** Any item that names Peter's employer is dropped. Items on the maintainer's local exclude list are dropped.

## Checks after adding

(Measured on 1 Dec 2026, with YouTube's automatic chapters still in; the numbers after they left are in "Automatic
chapters left" below.) Measured on the rebuilt corpus (`corpus/work/spoken_checks.json`); "before" is the corpus without spoken sources.

| Check | Before | After |
| --- | --- | --- |
| Share of phrase-item links: research / talks / YC / podcasts / news | 75% / 3.6% / 18% / none / 3.0% | 48% / 33% / 12% / 4.3% / 2.1% |
| Kept phrases per talk (median) | 1 (32% had none) | 12 (0.5% have none) |
| Kept phrases per podcast episode (median) | none | 14 (71 episodes over 15) |
| Phrase pairs that build the currents: talks / research / YC / news | 0.3% / 84.5% / 14.7% / 0.5% | 52.2% / 39.3% / 8.2% / 0.2% (podcasts do not vote) |
| Currents with 10 or more talks | 4 of 56 | 45 of 47 |
| Talks in any current | 18% | 96% (podcasts placed: 93%) |
| Current stability on 90% samples (ARI, consensus / one run) | 0.65 / 0.56 | 0.66 / 0.57 |
| A podcast's 8 nearest map neighbours: same show / other lenses | | 8% / 88% (no island) |
| Map regions over 40% podcasts | | none |
| Phrases found only in podcasts | | 1 kept (in two shows); 4 single-show ones dropped |
| Phrases where one show holds over half the builder items | | 14, all small |
| Episodes also in news / guests who also gave an AI Engineer talk | | 0 / 22 |

AI filter per show (episodes since 1 Jan 2025, AI by code, kept after the cap):

| Show | Episodes | AI | Kept |
| --- | ---: | ---: | ---: |
| Dive Club | 131 | 60 | 44 |
| How I AI | 130 | 121 | 38 |
| Latent Space | 197 | 150 | 48 |
| Lenny's Podcast | 141 | 85 | 23 |
| The Pragmatic Engineer | 76 | 31 | 31 |

What the checks say:
- The builder side now has its own vocabulary: talks went from 3.6% to a third of all phrase links, and almost
  every current now holds talks. That was the point.
- Podcasts joined without forming an island and without taking over a region; their share of links (4.6%) is
  small by design. An independent check found the first AI rule missed clear AI episodes (MCPs, Cursor, vibe
  coding in the title), so titles naming a builder tool or agents now count too (414 became 447).
- A new skew to watch: talks now make more of the currents' phrase pairs than papers (53% against 39%), because
  chapter lists give a talk many phrases. If the next round finds currents tilted to builder vocabulary, weight
  each item's pairs by 1 / (number of its phrases) so every item has one vote.
- Show names, sponsor names and course plugs surfaced as phrases and were cut by code: 23 self-naming phrases, 16
  lines that recur across AI Engineer descriptions, the sentence types that recur within one source, the sponsor
  blocks and taglines of each show, ticket and call-for-papers plugs, promo codes and hashtag runs.

## After the about-AI clean-up (1 Dec 2026, evening)

The clean-up in `research/ai-flag.md` removed 500 items, none of them talks or podcasts (Bluesky posts, and news,
YC companies and papers that neither the word rule nor Jev calls about AI). The checks above, measured again on the
6,538 items left (`corpus/work/spoken_checks.json`): share of phrase links research 49%, talks 33%, YC 12%,
podcasts 4.4%, news 1.6%; phrase pairs that build the currents talks 52%, research 40%; currents with 10 or more
talks 42 of 45; talks in any current 95% (podcasts placed: 93%); a podcast's 8 nearest map neighbours are from the
same show 7% of the time and from other lenses 88% (Latent Space newsletter posts no longer count as the show); no region over 40% podcasts. Design talks about AI are now 101
of 200, by the word rule or Jev (99 by the word rule alone); 84 since automatic chapters left on 2 Dec, see below.

## Automatic chapters left (2 Dec 2026)

**What was wrong.** yt-dlp returns a video's chapters in one field, whether the channel wrote them or YouTube made
them. YouTube makes creator chapters from timestamps in the description ("at least three timestamps", the first at
00:00; [YouTube Help](https://support.google.com/youtube/answer/9884579), opened for `research/youtube-api.md`).
Without them it may add automatic chapters, which its own machine writes. `spoken_text.clean()` used yt-dlp's
chapters whenever there were any. So in 813 of the 1,936 cached videos (counted with the old parser) the chapter
titles were YouTube's words, not the channel's. They went into talk and podcast text, phrases, the about-AI word
rule, core points and the podcasts' map line. That broke call 4 above: the text is the source's own.

**The rule.** A video's chapters are its creator's only when its description has 3 or more timestamp lines. Chapters
now come only from the description's own timestamp lines. yt-dlp's `chapters` field is never used. The YouTube Data
API has no chapters field either, so the rule holds after a switch to the API. A timestamp line has a time at its
start, also after a bullet or bold marks ("- 00:00 Intro", "* **0:12** Intro"), or at its end ("Intro 05:28"). Only
in a description with fewer than 3 such lines, a time in brackets anywhere ("Intro [00:00]: ...") also counts, so a
pull quote's "(9:46)" in the middle of a line next to a chapter list stays prose. Clock times ("9:00 AM",
"10:30-11:00") are a schedule, not a timestamp. Feed notes keep their parser. Code: `scripts/corpus/spoken_text.py`
(`YT_MIN_LINES`, `yt_chapter`), `scripts/corpus/build_spoken.py`. A review then found that a pull quote on its own
line after the list still counted, because the parser did not check the order YouTube needs; see "Review fixes"
below.

The old parser also missed bullets and bracketed times: 41 of the 813 are the channel's own lists written as
"- 00:00 Title" or "Title [00:00]", which it did not see. With the wider parser 772 cached videos lose their
chapters: AI Engineer 526, Config 159, Hatch 15, Dive Club 18, Latent Space 54.

**In the corpus** (talks and podcasts; an episode is matched across builds by show, date and title):

| Source | Items | Lost all chapters | Own list read again | Core points changed (now none) | Chapter titles before / after |
| --- | ---: | ---: | ---: | ---: | ---: |
| AI Engineer talks | 1,339 | 526 | 77 | 556 (525) | 15,594 / 10,607 |
| Figma Config | 177 | 158 | 0 | 158 (158) | 1,470 / 76 |
| Hatch | 23 | 15 | 1 | 15 (15) | 197 / 46 |
| Latent Space | 48 | 9 | 7 | 10 (9) | 590 / 483 |
| Dive Club | 44 (42 the same episodes) | 2 | 1 | 1 (1) | 422 / 390 |
| Lenny's Podcast, How I AI, The Pragmatic Engineer | 92 | 0 | 0 | 0 | 1,522 / 1,522 |
| All | 1,723 | 710 | 86 | 740 (708) | 19,795 / 13,124 |

"Own list read again": the channel's list, now read from the description, differs a little from YouTube's copy of
it (a "<Untitled Chapter 1>" placeholder gone, a few entries more or fewer). In 12 titles the link rule now cuts a
company name written as a domain ("Traversal.ai's Novel Approach" loses "Traversal.ai"), as it already did in feed
notes. The text of 796 items changed, almost all in chapters; the prose changed for 3 (lines that are now chapters).
767 of the 1,339 AI Engineer talks keep chapters. All 768 podcast core points appear verbatim in the source text
(checked by code; the independent check of 1 Dec covered the 818 points before).

**What followed from it.**
- About AI: 17 design talks (Config 15, Hatch 2) were about AI by the word rule only because of words in YouTube's
  automatic chapters; Jev says no to all 17. Design talks about AI: 84 of 200 (was 101).
- Podcasts: one Dive Club episode lost its AI flag (two of its core points were automatic chapter titles), so 446
  episodes count as AI (was 447). Its quarter's seeded draw changed: 2 Dive Club episodes left and 2 joined, still
  184 kept. Ids P54 to P60 moved. Jev's cached answers moved with their episodes; Jev was asked about the 2 new
  episodes and 1 talk whose first 600 characters changed (2,699 input tokens with the 3 Hacker News stories of the
  November refetch, $0.0001). Core points from the show's own list 56, longest chapters 98, none 30 (was 55,
  109, 20).
- Phrases: 7 new candidates, typed like the earlier reviews (`corpus/work/review-out-new16.tsv`; every earlier
  verdict reused). "AI native" kept its spaced key, so both spellings still count (`build_phrases.py` `FIX_KEYS`).

**Numbers before and after** (before: `corpus/work/attic-2026-12-02/`; after: the rebuilt corpus; the scripts that
measured the change and their outputs: `corpus/work/chapter-fix-2026-12-02/`):

| Measure | Before | After |
| --- | --- | --- |
| Phrases after merges / kept | 11,068 / 4,177 | 10,832 / 4,104 |
| Kept phrases that fell under the floor | | 79 (76 had talk items, 35 had no research items; "real-time AI" 30 items, 19 of them research; "big tech" 16; "threat modeling" 10) |
| Kept phrases whose counts changed | | 717 (AI agents 1,039 to 1,009, MCP 217 to 198, testing 244 to 224) |
| Kept phrases per talk (median) | 12 | 11 |
| Share of phrase-item links from talks | 15.2% | 14.0% |
| Phrase pairs that build the currents, from talks | 26% | 24% |
| What shapes the currents (fractional, one draw): venue papers / talks / arXiv / YC | 39% / 29% / 22% / 10% | 40% / 27% / 23% / 10% |
| The same with whole counting: talks | 39% | 36% |
| Currents | 52 from 2,187 phrases | 48 from 2,120 phrases |
| Currents with 10+ talks | 43 of 52 | 39 of 48 |
| Talks / podcasts in any current | 95.5% / 93.5% | 91.7% / 91.8% |
| Currents on 90% resamples (ARI) | 0.72 | 0.71 |
| Other sets of 30 arXiv draws | 0.81 to 0.84 | 0.83 to 0.85 |
| Every arXiv paper votes / no arXiv / whole counting | 0.45 / 0.62 / 0.73 | 0.45 / 0.65 / 0.81 |
| Map against the old map (ARI): regions / clusters | | 0.75 / 0.71 |
| Most one-sided capped region | 70% Hacker News | 89% Hacker News |
| A podcast's 8 nearest neighbours: same show / other lenses | 5% / 93% | 5% / 93% |

**Currents, old to new** (members are phrases): 32 of the 48 match an old current at Jaccard 0.6 or more and keep its
name. Seven new currents each hold half or more of the phrases of two old ones (a review recounted this; the first
count here said two). Two of them were named again: one holds "Mixed: AI in society and governance" and "Mixed: HCI
research and responsible AI", the other "Agent security and MCP servers" and "MCP, A2A and agent tool access". The
other five kept the name of one of their two old currents, and that name hid the other one: "AI in teaching and
learning" took "Children, parents and language learning"; "Trust, explanations and AI-assisted decisions" took
"Human-AI teams and collaboration"; "AI assistants, writing and authorship" took half of "Games, NPCs and interactive
storytelling"; "Natural language interfaces and user intent" took "Model behavior, alignment and training"; "Robots,
physical AI and data centers" took "Simulating people and digital twins". The review fixes below named the last four
again; the first still fits its name. Three old currents split in two: "Coding agents, harnesses and sandboxes"
(into coding agents and code review, and agent sandboxes and harnesses), "Prompting and image generation", and
"Foundation models, vision and synthetic data". The other 13 old currents went mostly into one new current each (the
five absorbed above among them). One new current ("Mixed: agent orchestration, tool calling and developer
experience") gets less than half of its phrases from any old current. 16 currents got new names from a model
(`corpus/work/naming-run-2026-12-02-chapters.json`), and the review fixes renamed 6 more.

**The map moved more than its input.** The map is placed from one line per item (titles; for podcasts the title and
two core points), so only 13 podcast lines changed. Yet regions agree with the old map at ARI 0.75 and clusters at
0.71, and 4 of 14 regions and 20 of 64 clusters got new names. The build itself is exact: on the old inputs it gives
the old map (ARI 1.0). With the old lines put back for the 11 episodes that stayed, it still gives 0.82 and 0.72
against the old map. So most of the move is the fit's sensitivity to tiny input changes (2 episodes swapped and the
order of a few podcast rows), not the fix. The map's groups need their own stability check, as the currents have,
before a page treats a region's or cluster's edge as meaningful. With this fit the cap no longer keeps every region
under 70% Hacker News: "AI labs and their products" is 89% Hacker News.

## Review fixes (2 Dec 2026)

Two independent checks read the rebuild above (`atlas/review-rebuild.md`, `atlas/review-pages.md`). This section
says what changed, what was taken back and what was declined. The snapshot before these fixes is in
`corpus/work/attic-2026-12-02/before-review-fixes/`; the scripts are in `corpus/work/review-fix-2026-12-02/`.

**Chapters follow YouTube's whole rule (review S4).** YouTube keeps a timestamp line as a chapter only when its time
is later than the chapter before it and before the video's end. The parser did not check the order, so a pull quote
after a chapter list ("(1:48) "GitHub is effectively an archive of SLOP PRs...") or a summary line out of order
became a chapter. `spoken_text.yt_run` now applies the order and the end. A timestamp line outside YouTube's list
stays in the text as prose, time cut, because the words are the channel's. Measured against the chapter lists
YouTube serves for these videos (a yardstick only, never an input), the times agree exactly for 1,068 of the 1,089
cached videos with a chapter list, against 1,039 before. The first-at-0:00 part of YouTube's rule is not applied:
YouTube itself adds an untitled first chapter when a list starts later (for example "<Untitled Chapter 1>" before a
list that starts at 00:33), so the list is still the creator's.

- 9 items changed: talks T7, T149, T253, T294, T1087, T1092, T1207 and Latent Space episodes P143 and P162.
- Chapter titles over talks and podcasts: 13,149 to 13,121. Items with a chapter that opens with a quote mark: 18 to
  15, and the 15 are real chapter titles in order ("Looks good to me" isn't a test suite).
- 6 talks have new core points (T1087 had 3 pull quotes among its 5). No podcast's core points changed.
- T7 and T149 gained prose, so 1,324 AI Engineer talks have text (was 1,322). 767 keep chapters, as before.
- The words moved within each item, so nothing downstream moved: the same 4,104 kept phrases with the same items;
  `map.json` and `phrase_map.json` byte for byte; the 48 currents with the same phrases, cores, stability and items
  (only the order of tied phrases in the file differs). `spoken_checks.json` and `counts.json` came out unchanged.
  The stability, cap and space checks were not rerun: their inputs did not change.
- Jev: the first 600 characters of T7, T149 and T1092 changed, so Jev was asked again. T1092 went from 0.02 to 0.76;
  it is an AI Engineer talk, so its flag is the event either way.

**A fix that was taken back: link tails (page check 6).** Cutting a link leaves "Learn more at" in 11 talk texts. A
rule that dropped sentences that only point to a link, and the "at" before any cut link, fixed them. But it also
dropped bio sentences ("You can find him tweeting at @x and in his spare time ... photography"), so "photography" fell
under the graph's floor of 6 voting items and the graph went from 2,120 to 2,119 phrases. That one phrase turned the 48
currents into 49 (adjusted Rand index 0.93 against the current ones; several split or merged, so several would need
new names). A cosmetic fix should not reshape the currents, so the rule was taken back. Jev had been asked about the
12 texts it changed; they have their old answers back (all 15 asks: 7,213 tokens, $0.0003; the cache now holds
3,471,580 tokens, $0.1458).

This is a finding about the method. The consensus is stable against resampling the voters (0.71), but one phrase
crossing the floor still reshapes several currents. So current ids and names cannot be trusted to survive any
rebuild, which is why the names now have a guard (below).

**Names that no longer fit (M1 to M4, S2, S3, S10).** Named again by Claude (Opus), the rebuilder, from code facts
(source mix, phrases, core) and 18 seeded sample items per renamed group, with no separate checker pass
(`corpus/work/naming-run-2026-12-02-review.json`).

| Group | Was | Now | Why |
| --- | --- | --- | --- |
| Current 17 | Voice agents, speech and tool calls | Voice agents, speech and audio | its tool-call phrases now sit in currents 41 and 47 (M1) |
| Current 14 | Robots, physical AI and data centers | Robots, simulation and world models | it took simulation, digital twins, world and video models (M2) |
| Current 1 | Trust, explanations and AI-assisted decisions | Trust, explanations and human-AI teams | it took old "Human-AI teams and collaboration" (M3) |
| Region 4 | AI business, work and risks | AI coding, security and the AI economy | its YC business part left for region 3 (M4) |
| Current 8 | AI assistants, writing and authorship | AI writing, storytelling and authorship | it took half of the games and storytelling current (S2) |
| Current 11 | Natural language interfaces and user intent | User intent, natural language and model alignment | it took old "Model behavior, alignment and training" (S3) |
| Current 47 | Mixed: tool calls, agent loops and learning agents | Mixed: tool calls, ACP and model providers | its 5 phrases are tool call, ACP, model provider, observability tool, exfiltration (S10) |
| Current 16, current 30, clusters 9, 12 and 36 | | lines only | each line said "mostly" a source that holds 45%, 47%, 46%, 48% and 37%; now "led by" (S10; current 30 was found by the guard) |

**Names tied to the build (S11).** `scripts/corpus/names_guard.py` keeps the members each name was checked on
(`corpus/work/names-members.json`: item ids for map groups, phrases for currents). The Cluster Atlas, Atlas corpus
and Corpus table builds and the context feed call it, and it stops them when a group has no name, a name has no
group, a named group matches its stamped members at Jaccard under 0.6 (the bar of the names rule), or a line says
"mostly" sources that hold under half of the group's items. Run on the build before the chapter fix, it fails with
133 problems, as it should. `atlas/SPEC.md` no longer says "the 52 currents".

**Numbers corrected.**
- What shapes the currents (S1): `chapter-fix-2026-12-02/shapes.py` counted every non-podcast item to choose its
  phrases, Hacker News and every arXiv paper included, so it used 2,982 phrases instead of the graph's 2,120. It now
  uses the graph's own set (`build_currents.graph_keys`, shared with the build): venue papers 40%, talks 27%, arXiv
  23%, YC 10% (was given as 41%). Whole counting for talks is 36%, as stated. Corrected in the README twice, in the
  table above and in `research/sources-history.md`.
- Seven new currents, not two, hold half or more of two old ones (M5, the paragraph above).
- Phrases under the floor: 76 of the 79 had talk items and 35 had no research items (S9, the table above).
- `research/ai-flag.md` keeps the 1 Dec agreement counts: the recount paired the 1 Dec word flags with Jev's answers
  by id after podcast ids moved (S6).
- `corpus/README.md` now says ids can move in a rebuild (S5, see Declined).

**Pages.**
- Cluster Atlas, the shade: a side with fewer than 8 (weighted) items in its window has no shares to compare. With
  none, every cluster got the flat prior, and the page printed "AI Engineer talks are 5.8 times as common here as
  UIST main papers" over "0 of 0". Now the map stays grey, and the key and the panel say "No UIST main papers in Apr
  2025 to Jun 2025, so there is nothing to compare". The same holds for Change when the window or its base is empty.
  UIST papers sit in two months only, so 17 of the 21 windows that Play steps through had none, and event sources
  (each venue, talk event and YC batch) are alike. The self-test covers one
  empty side and one empty base, and `atlas/checks/recompute.py` checks the empty side in Python.
- Cluster Atlas, also: shares below 0.5% read "under 0.5%" (was "under 1%"); a rank among the items that have a
  signal says so when some have none ("#19 of 876 with a citation count, CHI 2026"); the foot says a podcast's map
  line is its title and first two core points; the names notes are shown for both names files, and no longer read
  as if there were 52 currents (S8).
- Atlas corpus (M6, S7): the venues are said to be taken whole from Crossref, papers not about AI dropped; the
  companion tracks are said to be out; the limit on the cap says how the map, the vocabulary and the currents each
  use it (the currents draw a new arXiv sample in each of 30 runs); "1,523 of 1,539 talks carry the YouTube
  description their channel wrote ... and 778 also carry the chapter list the channel wrote into it".
- `context/now.md`: a phrase with no item before is listed apart as new ("jev (10 now, 0 before)") instead of "103
  times"; the research under each current is the arXiv papers whose main current it is, with a multi-word phrase of
  it or three of its phrases, those most in it first. One weak pick is left ("Odor Map by LLM Inference" under open
  models and inference).

**Declined, and why.**
- Stable ids (S5): building H ids from the Hacker News id and P ids from show and date would change every H and P id
  today, which breaks every saved link at once and moves Jev's podcast answers again. No link has been shared yet, so
  the README now says ids can move, and the right fix is one step before links go out: an id registry that keeps every
  id already given.
- Bios in talk descriptions (page check 6): by the page check's rough rule, 124 of the 750 talks with text and no
  chapters hold bio sentences, which give T1 phrases like "computer science" and "meta". They are the channel's words, so the corpus rule holds,
  but they describe the speaker, not the talk. A rule for them needs an audit on a sample before it touches one talk
  in six, and any text change can reshape the currents (above). It belongs in the next corpus round, with the link
  tails.
- The "1.7%" design share on the Atlas corpus page is right: titles are lowercased before the test, and the 1.8%
  count also took "Redesigning" as "design".
- "tool call" and "tool calling" are two phrases in two currents (41 and 47). Merging them is a vocabulary change
  that rebuilds the currents; next vocabulary round.
- Third-person summaries in 61 AI Engineer descriptions and the map's sensitivity were notes; no change.

**Checks after the fixes.** `atlas/checks/recompute.py`: 8,251 values, 0 fails (7,837 before; the new ones are UIST
change cases). Self-tests in Chrome at 1280 x 900 (agent-browser, one session, no screenshots): Cluster Atlas ok, 31
steps, 0 errors (`atlas/checks/selftest-browser.json`; 0 overlaps and crossings at every label level, with and
without names); Atlas corpus ok, 17 steps; Corpus table ok, 14 steps. On all three: 0 console and page errors, no
"undefined", "NaN" or "null" in the text, no horizontal scroll. `names_guard.py`: the names fit this build.
