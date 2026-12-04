# Review: 07 Reading With Receipts

Critic who did not build it, 30 Nov 2026. Inputs: BRIEF.md, site/BAR.md, site/DESIGN.md, research/data-profile.md
section 9, the spec (selection.json, nn 07), notes.md, src/page.html, build.py, data.json, the 1280 x 900 screenshot,
and the lead's browser report. The browser guard was full (other agents held both slots), so the interaction checks
below come from the code and the screenshot, not from a second browser run.

## Verdict: fix

The numbers are right. `scripts/verify/verify_07.py` recomputed every number from `data/*.jsonl`, `data/themes-*.json`
and `data/currents.json` and found 0 mismatches in 52,060 checks (`verify.txt`). All 21 links resolve
(`links-checked.tsv`). The approach is sound and worth keeping.

What needs fixing is how the verdicts are framed. The page marks 32 of 74 checks "not as written". By my count the
data contradict the words in only 6 of them. In 25 the counts the model gives are right, and the page only fails
to show the trend they suggest. One more (claim 4) is an interpretive claim that code cannot test. So the page's
loudest message, "32 not as written" in the panel, is unfair to the model's text. Add to that a failing self-test,
one label overlap at 1280, clipped index names, index glyphs a keyboard cannot reach, two numbers typed by hand,
and two misdescriptions of the method.

## Data truth (verify.txt)

- Denominators match the profile: talks 375 / 17 / 914 / 53, research 421 / 173 / 754 / 1,243, venue 2026-H2 248,
  like for like 392 / 967 talks and 594 / 1,002 venue papers, titled talks 390 / 949.
- The model's text is reproduced unchanged. The reading paragraph and the 14 x 4 fields were rebuilt from the page's
  segments and are identical to `currents.json`. Each of the 60 claim spans occurs once.
- All 60 claims were recomputed: counts, arXiv counts, venue half-year shares, like-for-like shares, z, moves, ranks,
  the word searches ("friction" 1 of 1,339 talk titles, T727; "permission" 6 of 2,591 papers), groupings and news
  counts. The count-claim verdicts were re-derived from the rules in notes.md and all agree.
- I read 945 numbers in margin notes, receipt lines and set labels. Each is one of the recomputed numbers.
- I checked all 14 trajectory labels and the 28 share dots, including the Wilson 95% intervals.
- Per current: section-head counts, cited ids, key ids, themes and map-legend counts all match.
- Mentions: 127 (125 distinct; 77 industry, 50 research). All exist, and 10 are grouped in another current.
- All 4,907 item rows match the source on id, lens, url, date, source label, signal, kind, theme, current and map
  point (against layout.json). The 49 abstract snippets are true prefixes and end with an ellipsis.
- Tally: 18 / 6 / 20 / 16 for the 60 claims, and 19 / 6 / 32 / 17 for claims plus labels, as in the screenshot.
- The foot's kinds are 25, 6, 7, 8, 2, 3, 9. Its other numbers (127, 77, 50, 125, 10, 92 days, 6 venues, 4,861
  placed, 46 unplaced) are correct.
- The talk-title word counts rightly leave out speaker and org tails. "Factory" as an org (T144, T437, ...) and "MCP
  Apps" (T937) are not counted.
- The map method in the foot ("TF-IDF and SVD of the full text with each lens centred, then UMAP") matches
  `layout.json`'s own description.

## Links (links-checked.tsv)

I checked 21 links: 16 item urls (5 talks, 6 papers, 5 news, spread across sources) and the 5 inspiration links.
- Every item url equals the url of that id in `data/*.jsonl`.
- YouTube, arXiv, HN, Latent Space and Bluesky return 200.
- The 4 doi.org links redirect to the matching dl.acm.org DOI and get 403 from ACM's bot wall. They count as resolving.
- The AINews url redirects to its new home on latent.space.
- All 5 inspiration links appear in `research/inspiration.md` and return 200.

## Must-fix

1. **The "not as written" class is unfair to the model's text** (build.py `CLASS`, `check_count`,
   `check_themes_years`, the label loop; page legend, tally and foot). The page's own rule is asymmetric. A count that
   is off while the move holds is "Partly holds". A count that is right while the move is not shown is "not as
   written". The audit (verify.txt section J) sorts the 32:
   - **The data contradict the words (6). Keep these as not as written.**
     - Claim 30, "the bubble debate dominates recent news (46 stories)": it ranks sixth of 19 named themes.
     - Claim 28, "Talks rose from 41 to 66": the share fell, 10.9% to 7.2%, z -2.2.
     - Claim 35, "voice talks held at 19 and then 25": the share fell, 5.1% to 2.7%, z -2.1.
     - Labels 3 (steady, but the talk share rose, z +2.6), 6 (steady, but it fell, z -2.0) and 8 (rising, but the
       talk share fell, z -2.1).
     - For 28 and 35, change the chip to "Counts right, share fell", so the reader sees the counts were right.
   - **The counts are right and only the trend is not shown (25). Give these a new class.**
     - 11 "Inflated by arXiv" claims: 3, 12, 15, 17, 20, 24, 25, 33, 34, 41, 43. For example, "Research on agent
       oversight went from 20 papers in 2026-H1 to 90 in 2026-H2". The counts are 20 and 90, exactly as written.
     - Claim 31, "Share flat": "kept growing (35, 61, 82)". The counts are exact.
     - 4 "Inflated by more talks" claims: 32, 47, 51, 58. "Tripled from 20 to 65" is right as a count.
     - 9 labels: "rising", but no side rises beyond noise.
     - None of these is contradicted. "Within noise" is no evidence of no rise, and the profile notes that 5 of the 11
       rising currents do gain share from 2026-H1 to 2026-H2.
     - Name the class "Not shown like for like" (or "Counts right, trend not shown") and give it its own ink shape.
       For example, a circle with a horizontal bar, distinct from the empty circle.
     - Define it in the foot: "The counts are right, but the rise they suggest is not there in shares: among venue
       papers 2025 against 2026, or among all talks, it is within noise, or most of it is arXiv preprints collected
       only from 2 Aug 2026."
   - **Interpretive (1). Move to "Cannot be checked".** Claim 4, "both arrived at the same bottleneck: humans
     understanding and checking what machines produce", is a convergence reading. A current's share test cannot
     check it. Keep the two shares in its receipt as context and label them "context, not a test". This is the
     empty circle a reader meets on the first screen.
   - Expected tally after the fix, claims plus labels: holds 19, partly 5, not shown 25, not as written 6, cannot be
     checked 19 (74). Item 2 moves claim 6 to "cannot be checked".
   - Update the panel sentence ("18 claims and 1 label hold"), the legend chips, the foot's verdict list, the
     filter's titles and notes.md. Assert the new tally in build.py.
2. **Claim 6 is scored like a test, but it only restates the grouping.** The claim is "which neither the
   conference stage nor the papers yet fully reflect" (`check_voices_grouping`), now "Partly holds". Like the 8
   other grouping checks it only restates where the model put these news themes. "Yet fully" is interpretive: the
   papers sitting in the same currents (264, 164 and 71 papers) is consistent with "not yet fully". Make it
   "Grouping only" (cannot be checked) and keep its lines as context.
3. **The self-test fails at step 9, "map hover shows no card"** (src/page.html, self test). Step 8 starts a smooth
   scroll (`scrollToEl(..., 'start')`) and waits one frame. The window `scroll` listener (`A.tip.hide()`) then hides
   the card that step 9's mousemove just showed. jsdom stubs scrolling, so the builder's run passed.
   - In the self-test, wait for scrolling to settle before steps 6, 9 and 11. Poll `scrollY` until it is unchanged
     for 3 frames (cap 2 s), or await `scrollend`. Or run the map step before any step that scrolls.
   - Then confirm in the real browser that an idle hover on a map dot shows the card. If it still fails, look at
     `RR.nearest` coordinates against `cv.getBoundingClientRect()`.
4. **A label overlaps in the panel at 1280** (screenshot, panel, index header). The model tag "currents grouped by
   a model" runs into the "Claims" column head, because `.model-tag` is `nowrap` in a 172 px `1fr` cell. Fix one
   of two ways:
   - shorten it to "grouped by a model";
   - or move the tag into the "Receipts" eyebrow row and keep the header row to "Current / Claims / Label".
5. **Current names are clipped in the index** (`.rr-row-name` with `text-overflow: ellipsis`). At 1280, 7 of 15
   names are cut, for example "Generation is cheap, un...", "Who decides what 'goo...", "Whose side is the assist...".
   Readers cannot tell the currents apart. Let names wrap to two lines (`white-space: normal`, `-webkit-line-clamp:
   2`, line-height 1.25). Or free width: drop the 60 px "Label" word column to a 14 px glyph and put the word in the
   glyph's accessible name and tooltip.
6. **The index glyphs cannot be reached by keyboard** (`renderIndex`). The claim glyphs and label glyphs are
   `<span aria-hidden="true">` with `onclick`, so the overview's 74 marks are mouse-only and hidden from screen
   readers. Make each one a `<button type="button" class="g ...">` with `aria-label="Claim: <span>. Verdict: <label>.
   Open the receipt."`. Or give the glyph list one tab stop with arrow keys and Enter, as the pilot does. Give them
   a visible focus ring; `:focus-visible` from atlas.css applies to buttons.
7. **Numbers are typed by hand** (DESIGN.md: no number typed into the HTML).
   - "abstracts stop at 700 characters" in the foot (`renderFoot`).
   - The same "700" is typed into build.py's receipt line for claim 46 ("Abstracts stop at 700 characters...").
   - "95%" in the dots caption ("lines: 95% intervals"), the dots tooltip and the foot.
   - Compute them in build.py and read them from `data.json`. Add `meta.abstract_cap` = the longest abstract
     (700), `meta.abstract_cap_n` = how many stop there (2,539 of 2,572), and `meta.ci_level` = 95 from the Wilson
     z of 1.96.
   - Optional: the years "2025" and "2026" in captions could come from `meta.years`.
   - "T729" in the lede is an id that exists and is cited, so it is fine.
8. **The method is described wrongly in two places** (foot and notes).
   - "Which words make a checkable claim, and which theme or word each is about, was read by hand". This reads as if
     a person did it. The CLAIMS table was written by the model that built this page. Say so plainly, and tag it
     like the rest: "picked by the model that built this page (Claude), typed into a table in build.py, not checked
     by a person". Also in the receipts' "Which theme a phrase means was read by hand".
   - "arXiv preprints exist only from Aug 2026 on" (`renderFoot`) is false. They were *collected* only from 2 Aug
     2026, as the receipts correctly say. Use "were collected only from".
9. **The main caveat is only in the foot** (BAR 1). Put one plain sentence under the tally in the panel, for
   example: "Holds means the counts agree, not that the reading is right. Which theme each phrase means was picked
   by the model that built this page. Research trends are judged on venue papers, 2025 against 2026."
10. **Margin notes give bare percentages** (BAR 1: n in plain words). Examples: "Share of talks: 10.9% to 7.2%, a
    fall", "2025 titles: agent 31.3%, RAG 3.3%, MCP 4.4%", "talks 24.2% to 24.0%; venue papers 4.2% to 5.4%".
    Put the counts in the note's second line, for example "41 of 375 talks to 66 of 914 (10.9% to 7.2%)" or "agent
    in 122 of 390 titles". Where space is short, keep the counts and drop the percentages. Build the string in
    build.py `short`.
11. **The 02 links go to the atlas home.** "Every slope: 02 Rising, Honestly" (`renderTraj`), the label receipt
    ("... 02 Rising, Honestly, on the atlas home") and `renderLabelSummary` all use `{{ATLAS_HOME}}`. The link text
    promises 02, and the assembler now supports `{{LINK_02}}`. Use it, and drop "on the atlas home".
12. **A number sits under the wrong section.** With the opening reading in view, the panel says "Now reading: The
    opening reading. 125 items cited, 8 claims checked here". The opening reading cites none, as its own tag says.
    Write "Cites no items (the 14 currents cite 125). 8 claims checked here."

## Should-fix

- **Notes drift away from their claims.** The opening paragraph is about 290 px tall but carries 8 notes, so notes
  5 to 8 sit 150 to 180 px below their claims. In the screenshot, "Partly holds, Stage: 3 of 4 absent" sits beside
  empty space. Number each claim mark and its note with the same small mono number (1 to 8). Cut notes to two
  lines: verdict, then the deciding count with n. The pairing then reads even when the collision pass pushes notes
  down.
- **Make the filter navigate, not only dim** (`setOnly`). On a 12,448 px page, dimming does not help a reader find
  the 6 contradicted claims. When a verdict is pressed, list its claims in the panel: a short span excerpt plus the
  note, each a button that scrolls to and opens the receipt. Or add previous and next buttons.
- **Does the length earn itself?** Partly. The material is the model's 2,507 words in 56 paragraphs, and the
  receipts are the value. But 37 of the 52 section claims sit in the trajectory paragraphs, and 12 paragraphs have
  neither a claim nor a cited id. Offer a "Receipts only" view that collapses paragraphs with no claim behind a
  one-line "Show the model's industry paragraph" toggle. The text stays unchanged and one click away, and the page
  roughly halves. With the navigating filter above, the length becomes a reference, not a chore.
- **The first screen cuts the panel's map at the fold.** The header takes 330 px, so the panel starts at y 337 and
  "Now reading" is cut. Two options:
  - Start the panel beside the header (grid row span), or tighten the header (lede to 2 lines at full width).
  - Or reconsider the 140 px map. It is fiddly to hover (the self-test failure point), its axes mean nothing, and it
    does not help answer "which claims does the data back". The share dots and the label summary would use the space
    better. If it stays, make it at least 200 px.
- **The lede points at something that is not on screen.** "Hover an id like T729" names an id the first screen does
  not show (the opening reading cites none). Lead with the first-screen action: "Click a verdict in the margin for
  its receipt: the counts, the test, and the items."
- **On load, the panel shows no items** (BAR 2). Show 3 to 5 real item rows for the section in view: cited items
  first, linked. Then the panel holds items without hover.
- **Phone width, by construction.** Below 860 px the panel becomes `position: static; order: -1`. A 15-row index, the
  map and the dots then come before the essay, and the "now reading" detail updates off screen as the reader
  scrolls. On narrow screens keep only the tally, legend and index at the top. Show the section detail inline
  under each section head, or in a slim sticky bar with the section name and its glyphs.
- **The map legend's count differs from the section head.** The legend says "this current's 584 in their colours"
  while the head says 586 items. Write "584 of its 586 items placed".
- **The dots show n tersely.** The sublabel "n 392 / 967" should read "of 392 and 967 talks" (or "venue papers").
- **One count is scored more leniently than the rest.** "news covers only the last 90 days" holds, but the data
  span 92 days (31 Aug to 30 Nov). Elsewhere a count off by 2 (51 against 53 November talks) makes "Partly holds".
  Either say in the receipt that 90 is read as approximate, or score it the same way.
- **The presence checks are lenient** (claims 0 and 1, holds at 1% or more of 2025 titles or venue papers). Print
  the threshold in the note ("each at least 1% of 2025 venue papers") so "Holds" is not read as more than it is.
- **The mark leaves a gap before punctuation** ("MCP ● , and" in the screenshot). Shrink `.rr-mark` to 12 px with
  no right margin, or place the mark after trailing punctuation.
- **Move focus into the receipt when it opens** (its heading, with `tabindex="-1"`). Keep Escape returning focus to
  the note. `.rr-glyphs` has `aria-label` on a plain span; give it `role="img"` or make it a list of the buttons from
  must-fix 6.
- Update notes.md after the fixes: the verdict classes, the tally, "read by hand", and "Not yet seen in a real
  browser".

## What is good (keep it)

- **Data truth is excellent.** 0 mismatches in 52,060 independent checks. The model's text is shown verbatim.
  build.py asserts every span, every stated number and the spot checks from the profile (81 of 90 arXiv, 20 of 754
  and 9 of 248 venue).
- **The receipt drawer** is the heart of the page: "The text says" quote, a "Text says / Data has" table, the
  deciding test with the other tests shown beside it, then the items, each linked to its source. Every mark reaches
  its source in two clicks.
- **The research method.** It judges like for like (venue papers 2025 against 2026, the same 6 venues), prints the
  venue half-year shares and the arXiv count beside the result, and says why ("2026-H2 mostly UIST, 149 of 248").
  This is exactly the profile's caution, made visible.
- **Verdicts as shape, not colour**, in ink. The lens colours stay with items, and every colour comes from a token
  (no literal colours; all vars defined). The canvas and SVG legends redraw on a theme change.
- **Live mentions.** All 127 work, with hover and focus cards. Cross-current arrows name the other current. The
  talk card says "Known by its title only", and abstract snippets end with an ellipsis.
- **Speaker-free title matching** keeps org names like "Factory" and "MCP Apps" out of the word counts.
- **The collision pass for margin notes** (0 overlaps). The guided scroll lock that keeps the panel from flickering
  on index jumps. Hash routing, Escape, and reduced motion are respected.
- **The model's labels** sit beside the code's verdict in the index ("rising" next to its glyph). The model tags are
  used consistently.
- **The foot is specific to this page.** It names files, script, rules, thresholds and claim kinds, and lists five
  linked inspirations, each saying what was borrowed.
