# AI Discourse Atlas: the design space (round 2)

Working name: "AI Discourse Atlas" (the name is still open, see memory `naming`). Written 2 Dec 2026, overnight, by
an agent. Nothing here is Peter's decision unless it is in quotation marks.

## The question for this round

What should the public atlas be, so that a builder or researcher who lands on it from Hacker News gets it in ten
seconds, trusts it after two minutes, and shares a link to something they found?

Peter, 2 Dec 2026: "my goal for this AI discourse atlas is now to make it to the level that it could go to hackernews
front page. define what that means for quality and expectations and let's target it. for sure it needs to be
desloppified and make the methodology and frontend solid and performant."

What is fixed (his standing verdicts, not reopened here): one complete map of AI interfaces, products and design,
never industry against science; the map comes first, lists and facets only inside a region; phrases (two or three
words), not single words; time is real and shows concepts moving together, with no bands and no hidden thin points;
model groupings are labelled and the map is branded as opinionated; every number is computed from the corpus.

New since round 1: regions are a written codebook (14 regions, drafted by Claude) with soft membership from Jev
(every work has a probability for each region). On v1, 67.7% of works sit clearly in one region, 19.8% split between
two, and 8.6% have no clear home. Region names on every board are marked as a draft.

## How this round differs from round 1 and from Tott's rounds

- A framing board comes first (`Main.dc.html`): the dimensions as rows, the nine options as columns, and the layers.
  Peter can compare the stances on one screen before opening any option.
- Options differ in stance, not in paint. Each one takes a position on every dimension below, and the positions are
  written in the same words, so two options can be compared row by row.
- Every option is judged against the same HN bar (research/hn-bar.md, written the same night by another agent) and says where it risks failing.
- Each option draws the map its own way from the real data, so the picture is part of the idea.

## The dimensions

Ids S1 to S9 (S for stance) so they do not clash with the HN bar's check ids (A1 to F5).

Each row: what is being decided, then the real range, from one end to the other.

| # | Dimension | The range |
| --- | --- | --- |
| S1 | **Front door** (the first 10 seconds) | Full-bleed map, nothing else / map with one headline sentence computed from the data / what moved this month, with the map beside it / an essay opening that leads into the map / a query field over the map |
| S2 | **Regions under soft membership** | Hard outlines (today) / soft colour fields that fade where membership thins / contour lines at set probabilities (core and edge) / equal-size tiles coloured by the region on top / no region shapes at all, names and phrases only |
| S3 | **Time** | A brushable strip under the map (today) / the map shaded by change against the year before / small multiples, one map per quarter / a river of regions over months / per-region lines inside the region layer only |
| S4 | **Method on the page** | A foot section (today) / notes in the margin next to what they qualify / the uncertainty drawn into the marks themselves / a separate method page with a one-line link / a guided essay that teaches the method by showing it |
| S5 | **Tool or publication** (look and density) | Dense instrument: every control visible, small type, keyboard / reference atlas: cartographic plate, legend, index / editorial: big type, few controls, one story per screen |
| S6 | **Identity and voice** | Neutral data lab / cartographer's atlas / news desk with dates and editions / engineer's console, mono type / a reading list with a point of view |
| S7 | **Phone** | Laptop only with a note / a static map image plus the region list / tiles that reflow into a column / the essay scrolls, the map is one figure per step |
| S8 | **What a shared link opens** | The whole state in the address (today) / one page per region / one page per phrase / a dated edition / a query string anyone can read and edit |
| S9 | **Weight and first paint** | One 3.5 MB file (today) / a static picture first, the 16,057 dots after / tiles and summaries only, items fetched per region / a binary column store with a small first payload |

## The layers

A visitor goes down through four layers. Time, light-up, method and sharing cut across all four.

| Layer | What it must answer | Default unit | HN bar checks it carries (research/hn-bar.md) |
| --- | --- | --- | --- |
| **L0 Glance** (whole field) | What is this map of, how big is it, what are its parts, what moved | 14 regions, 16,057 works | A1 says what it is; A2 map and time in the first screen at 1280 x 800; A3 near and axes explained; A4 two or three findings up front; D1 to D3 payload, first map, no layout shift; C4 no AI look |
| **L1 Region** | What lives here, how sure is the grouping, which sources carry it, how it moved | one written region with its core and its edge | B3 regions admitted as soft, agreement stated; B4 model labels tagged, error measured; B5 shares with n of N; B7 limits |
| **L2 Phrase** (cluster or phrase) | Which two- and three-word phrases define this place, which move together | kept phrases, currents | B5 denominators; B6 constants argued (minimum weights, windows); C2 no jargon |
| **L3 Work** | What is this talk, paper, story, company or episode, where does it sit, what is near it | one work, linked to its source | A5 find yourself by title; C3 every number clicks through to works; E5 no personal data |
| Time (across) | When did it grow or fade, and together with what | months, Jan 2025 to Nov 2026 | B5 thin points lighter with n; D4 window change under 100 ms |
| Find and light up (across) | Where is this phrase, source, venue or title | any kept phrase, source, region, title | A5; D4 typing under 100 ms |
| Method (across) | How was this made, what can't it show | one place, linked from every claim | B1, B2, B7; C1 no pipeline diary; C5 who made it; E1 to E4 data, code, method, credits |
| Share (across) | Can I send someone exactly what I see | the address | E6 every view a link; F5 og title and image per view |

Not a layer but a bar on all of them: D8, the page works on a phone at 375 px (each option states its phone strategy, S7 above).
