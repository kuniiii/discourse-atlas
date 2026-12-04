# How to build a proposal page

Read this before building or reviewing any of the nine pages. It is the one visual system that makes the
nine read as one site, plus the page contract of Claude artifacts and the data rules from the brief.

## Files of one proposal

```
proposals/NN-slug/
  build.py        reads data/ and data/derived/, computes every number the page shows, writes data.json
  data.json       what the page draws (keep it lean: ids, short fields, precomputed numbers)
  src/page.html   the page fragment: <title>, meta, <style>, markup, <script>; placeholders below
  index.html      written by scripts/assemble.py: full document for the shelf and browser checks
  artifact.html   written by scripts/assemble.py: the fragment published as a Claude artifact
  notes.md        question, inspiration (linked), what was computed and how, what it cannot show, open issues
  screenshot.png  cut from a contact sheet (scripts/sheet.py), never taken by a builder
```

Build: `.venv/bin/python proposals/NN-slug/build.py && python3 scripts/assemble.py proposals/NN-slug && python3 scripts/lint_page.py proposals/NN-slug`.
The venv has numpy, scipy, scikit-learn, umap-learn. Derived data is described in `data/derived/README.md`;
the profile with the traps is `research/data-profile.md`.

## The fragment (src/page.html)

The artifact host wraps the page in its own skeleton, so the fragment has no doctype, html, head or body tags.
Start it like this:

```html
<title>Page Name</title>
<meta name="claude:viewport-fit-sides" content="cover">
{{FONTS}}
<style>
/*{{ATLAS_CSS}}*/
/* this page's own tokens and layout below; reuse the shared tokens, add few new ones */
</style>
<div class="wrap">
  <nav class="atlas-bar"><a class="atlas-brand" href="{{ATLAS_HOME}}">AI canon atlas</a>
    <span class="atlas-nn">Proposal NN of 9</span><span class="spacer"></span>
    <span class="lens-key"><span class="lens-dot" data-lens="talk"></span>Talks</span>
    <span class="lens-key"><span class="lens-dot" data-lens="research"></span>Research</span>
    <span class="lens-key"><span class="lens-dot" data-lens="news"></span>News</span></nav>
  <header class="atlas-head"><h1>Page Name</h1>
    <p class="atlas-question">The one question, as the reader would ask it?</p>
    <p class="atlas-lede">Two or three plain sentences: what you see and what to do first.</p></header>
  <main> ... the visualization and the items ... </main>
  <footer class="atlas-foot">
    <section><h2>How this was made</h2> ... which files, what was computed, by which script ... </section>
    <section><h2>What this cannot show</h2> ... </section>
    <section><h2>Inspired by</h2> ... linked works from research/inspiration.md ... </section>
  </footer>
</div>
<script>/*{{ATLAS_JS}}*/</script>
<script>/*{{DATA}}*/</script>
<script> ... this page's code, using window.DATA and window.Atlas ... </script>
```

Links to another proposal use `{{LINK_NN}}` (NN = 01 to 09), for example `<a href="{{LINK_07}}">07 Reading With Receipts</a>`: the
assembler points it at that page on the shelf, or at its artifact once published. Shelf names are `canon-atlas-NN`.

The title is a real name of 2 to 4 words (the page name from research/selection.md), never "X: explainer".
`window.Atlas` gives: `el(tag, attrs, ...kids)` (safe DOM, textContent only), `svg(tag, attrs)`, `fmt.int/k/pct/month`,
`signal(item)` (views, citations or points with the unit), `itemRow(item, {abstract, extra})` (the standard item row:
lens dot, title linked to the source in a new tab, id, source, date, signal), `tip.show(nodes, x, y)` / `tip.hide()`,
`el` and `svg` both take `class`, `text`, `dataset` and `style` objects (custom properties like `'--x'` work);
`tip.show` skips null and false. `lensKey(lens)` (accepts industry-talk, talks, talk, research, industry-news, news), `lensName(lens)`, `lensColor(lens)` and `cssVar(name)` for canvas drawing.
Shared classes: `atlas-bar`, `atlas-head`, `atlas-question`, `atlas-lede`, `eyebrow`, `lens-dot[data-lens]`, `lens-key`,
`chip[aria-pressed]`, `model-tag`, `controls`, `input`, `btn`, `seg`, `items`/`item`, `panel`, `atlas-foot`, `num`, `mono`.

## Visual system

- Lens colours, fixed: talks blue `--talk`, research orange `--research`, news aqua `--news` (dark variants are in the
  tokens). Colour follows the lens everywhere, never rank. A fourth colour only for "made by a model": violet
  `--model`, used sparingly (the `model-tag`). Everything else is ink and greys. Sequential magnitude: one hue, light to dark.
- Text wears ink tokens, never a lens colour. A dot, bar or mark beside the text carries the lens. News aqua is under
  3:1 on the light surface, so a lens is always also named in text (legend, label, tooltip), never colour alone.
- Type: Bricolage Grotesque for the page title, section heads and big numbers (sparingly); IBM Plex Sans for text and UI;
  IBM Plex Mono for ids (T729, R26), counts, dates and axis ticks. Scale tokens `--t-xs` to `--t-3xl`. Running text near 66ch.
- Marks: thin. 2px lines, dots at least 6px, a 2px surface gap between adjacent fills, hairline grid and axes (solid,
  never dashed), one axis per chart (never dual-axis), selective direct labels, every chart has a hover layer
  (tooltip with the value first) and the same details on keyboard focus.
- Both themes from tokens: every colour comes from a var; canvas code reads colours with `Atlas.cssVar` and redraws on
  `matchMedia('(prefers-color-scheme: dark)')` change. Body background is set by atlas.css.
- Layout sound for phones by construction (we only check at 1280): flex/grid that wraps, `min-width: 0` on text children,
  wide charts inside their own `overflow-x: auto`, no fixed widths over the screen. The page body never scrolls sideways.
- The page is complete at rest: the first screen shows the overview with real data, no empty shell, nothing at opacity 0
  waiting for a scroll. Motion is optional, one deliberate moment at most, and respects reduced motion.
- No emojis. No em dashes anywhere (use a comma, a colon or a new sentence). Plain words, short sentences, active voice.
  Name things by what readers recognise ("papers", "talks", "news"), not by field names ("lens", "industry-talk").

## Data rules (from the brief; the critic checks each)

- Every number on the page is computed by code from `data/` (in build.py, or in the page's JS from data.json). No number
  typed by hand into the HTML. Every link comes from the data (`url` fields) or from research/inspiration.md.
- Every mark leads to its items, and every item to its source link (`Atlas.itemRow` does the second part).
- Themes and currents are a model's clustering (Claude Opus, 30 Nov 2026): wherever their names or groupings appear,
  label them "grouped by a model" (the `model-tag`), once per view is enough.
- Sampling: talks cluster at conference dates (2025-H2 is thin), news covers only Sep to Nov 2026, arXiv only the last
  120 days (2026-H2 research is inflated). Never show raw counts per period as a trend. Show shares within a lens and
  period, and say the denominator ("share of 2026-H1 talks"). Where a cell has a tiny denominator, say so or grey it.
- Talks are titles only (plus speaker and views). Never claim what a talk said beyond its title.
- Nothing about Peter, his sessions, his family or his employer. Only the public data in `data/`.

## Artifact page contract (the host enforces it)

- Scripts only from cdnjs.cloudflare.com (preferred), cdn.jsdelivr.net/npm, unpkg.com, pinned to an exact version
  (for example `https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js`). Stylesheets only from Google Fonts (via
  `{{FONTS}}`). No fetch of other hosts, no iframes, no images from other sites (inline SVG or data: URIs only).
- Links to sources are plain `<a href target="_blank" rel="noopener">`. No `alert`, `confirm`, `prompt`, `window.print`.
- Only a plain `#name` hash works for routing. localStorage only for conveniences, wrapped in try/catch.
- Keep artifact.html under about 3 MB (hard limit 16 MB).

## Checking

- `python3 scripts/lint_page.py proposals/NN-slug` checks the fragment statically: script syntax (node --check), em dashes,
  emojis, hosts, title, size, placeholders, links in data.json.
- Builders do not open a browser or take screenshots: the box is short of memory and the session has a small screenshot
  budget. The lead renders all pages together on a contact sheet at 1280 and hands each critic its screenshot.
- Every page defines `window.atlasSelfTest = async () => ({...})`. It drives the page's main interactions through the
  same paths a reader uses (dispatch real `click`, `input` or `keydown` events on the real elements, then wait a frame),
  checks what changed in the DOM, restores the starting state, and returns a small JSON object, for example
  `{steps: [{did: "clicked word agent", saw: "list of 449 titles, 449 source links"}], ok: true, errors: []}`.
  The lead runs it in a real browser at 1280 to confirm the page is interactive. It must never navigate away or open links.
