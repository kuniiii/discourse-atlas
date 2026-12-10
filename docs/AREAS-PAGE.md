# The page's part of an area

What an area gives the map page (`atlas-v4/`). Everything here is optional: an area with no `page:` section at all
still opens, with a filter for every source and one colour for every dot. The page is made from the area's output folder:

```
python3 atlas-v4/build_area.py --run RUN_DIR --area-dir AREA_DIR --out SITE_DIR [--export] [--no-picks]
```

`--area-dir` is the folder that holds `area.yaml`. The result is a folder of static files that opens at any address
depth. It needs a web server (it fetches its data), and no network. The words are read from `area.yaml` each time, so a
changed word needs only this command; `--export` first makes the data again (`atlas-v3/build.py`), and `--no-picks`
leaves the picks out (they are kept as they are when nothing they read has changed).

## area.yaml: `page.words`

```yaml
page:
  words:
    title: Urbanism Atlas
    opening: "{works} pieces of writing about cities, on one map."
    description: "A map of writing about cities, {from} to {to}."
    item: [piece, pieces]
    lenses:
      papers: {head: Papers, one: paper, many: papers}
      posts:  {head: Hacker News, one: Hacker News story, many: Hacker News stories, count: points}
    sides:
      research: {name: Researchers}
      builders: {name: Practitioners}
    about: "One plain sentence on what the map holds and why, for the About tab."
    made_by: "Peter Kun"
```

| key | what it is | default |
|---|---|---|
| `title` | the name in the bar and the browser tab | area.yaml `title`, else the area's name |
| `heading` | the large heading on the map: one text, or a list of two that a small cross joins | the title |
| `opening` | the first line of the About tab. `{works}`, `{from}`, `{to}` and `{title}` are filled in | `{works} <items>, on one map.` |
| `description` | the page's meta description, same fill-ins | `A map of {works} <items> from {from} to {to}.` |
| `item` | what one dot is called: `[one, many]`. Every sentence of the page uses it ("12 stories in view") | `[work, works]` |
| `lenses.<lens>.head` | the kind's name in the Filters tab | the lens key, first letter a capital |
| `lenses.<lens>.one`, `.many` | one item of this lens, and several ("commit", "commits"), in lists and reasons | from the lens key: `commits` gives commit, commits; `research` and `papers` give paper, papers; `news` gives story, stories |
| `lenses.<lens>.a` | the article before `one`, when the guess (an before a vowel) is wrong | guessed |
| `lenses.<lens>.count` | what the item's `signal` number counts: `points`, `views`, `citations`, or any plural word | none: the number is not shown or ranked |
| `lenses.<lens>.verb` | the word for a high count: "Most *upvoted* story in this place" | points: upvoted, views: viewed, citations: cited, stars: starred, else "counted" |
| `lenses.<lens>.rank` | `false` shows the count but ranks nothing by it | `true` when `count` is set |
| `lenses.<lens>.release_news` | `true`: a title that only announces a release is not shown as the work of a rising place | `true` for Hacker News sources |
| `sides.<side>.name` | a side's name as a reader sees it | the side's `label` in `sides` below |
| `sides.<side>.what` | the few words beside its count on the map | the heads of its lenses; a lens with the side's own name by its items ("Hacker News 4,696 stories") |
| `by` | the word before a side's name: "12 *from* researchers, 4 *from* practitioners" | `from` |
| `about` | a short paragraph for the About tab, plain text | none |
| `sources` | what the About tab says the records come from: "15 journals, 22 blogs and Hacker News" | the number of `sources` entries ("3 sources") |
| `method` | a list of sentences for the method page, under its table: where the papers come from, what is missing | none |
| `sample` | the phrase the map's key shows as an example | a big phrase of the map |
| `made_by` | the name in the corner line "Made by ..."; empty hides the line | empty |

Words are plain text, never HTML. Say what a thing literally is. Keep `title` under 30 characters and a side's name
under 20 (they sit in narrow places on a phone).

## area.yaml: other things the page reads

| key | what it does | default |
|---|---|---|
| `title` | see `page.words.title` | the area's name |
| `window: {start, end}` | the months on the time strip; any start month, any length up to 20 years. The strip's shortcuts are All, each of the last two years in the window, last 6 and last 3 months, where the window is long enough | required |
| `lenses` | the kinds of item, in order. 1 to 12 of them | required |
| `sides` | two named sets of lenses the page compares (two colours, shares, the "By" filters). Exactly two sides covering every lens once gives the comparison. One side, or no `sides`: no comparison anywhere and one colour. Any keys will do; the first side takes the violet, the second the orange | none |
| `sources[].series` | `line`: one line on the time charts for the source. `event`: one per source label | `event` |
| `page.groups` | named sets of items, `{key, label, match}` on item fields (a list means one of). They head the Filters list and shorten an address | one group per lens is added for each lens that has none. The sides need no group: an area need not list `research` and `builders` |
| `page.dishes` | which of those groups head the Filters list; inside one, each source label is a row | the lens groups (any lens group left out comes last, for the items nothing above it holds) |
| `page.rising` | `off` leaves out the places rising in the last months. Use it where sources start and stop in different months (an area of blogs). Where it is on, the places are the ones the MCP server calls rising (`atlas-v4/rising.py`): each source against its own past, a change larger than chance usually makes, on 15 new works or more; at most three, from different regions | on |
| `page.preview` | `on`: the Preview tab (below). Never on a public map | `off` |
| `page.private` | `true` for a page only its maker sees: the guard that stops local paths and private hosts in the data is off. Never publish such a page | `false` |
| `page.url_prefixes` | link prefixes the data file stores once. Only saves space | `https://`, `http://` |
| `names` | `{kind: code}` names places by their top phrases; `{kind: labels}` reads `labels/names-map.json` and `labels/names-currents.json` | `code` when the label files are missing |

## What an item may carry (items.jsonl)

| field | use | when it is missing |
|---|---|---|
| `id`, `lens`, `source_label`, `date`, `month`, `title` | required | the build stops and says which |
| `key` | the stable key in an address to one item | the `id` |
| `url` | the link on the title | empty or missing: the title is plain text, no link |
| `ref` | one line under the title that says where to look (a session, `repo@commit`, a path). Plain text, never a link. Up to 160 characters | no line |
| `signal` | a number: points, views, citations (see `count` above) | no count, no rank |
| `project` | nothing by itself; a `page.groups` `match` can use it (`{project: atlas}`) | nothing |
| `source_group`, `quarter`, `pool_weight`, `in_fit` | as the stages write them | `pool_weight` 1, `in_fit` true |

A lens on no side, or a side with no items, means no comparison, with a note in the build's output.

Themes (phrases that turn up together, `currents.json`) are on the page only when somebody named them
(`labels/names.json` `currents`, docs/NEW-AREA.md): by their top phrases alone they read as lists of words.

Sizes: up to about 20,000 items; `lens` up to 12; page groups up to 30 in all.

In the data (`export/atlas.v1.json`) `meta.page` holds all of this, worked out; `atlas-v4/area_words.py` is the code.
Each entry of `groups` carries its `match`, so a check can recount the groups the page added by itself.

## Previews: the text of an item on the page

`page.preview: on` in an area's `area.yaml` gives the page a Preview tab, the first one and the one that is open at the
start: pointing at a dot shows what the item says, clicking keeps it. It is for a map only its maker sees. **A public
map never carries previews**: `build_area.py --site` and `scripts/launch/site_maps.py` stop when an area asks for
them, and `build_site.py` stops when a built site holds any.

The text comes from `RUN_DIR/preview/*.json`, written by whoever makes the area. Any number of files, any names
(`00.json`, `chats.json`), any size; an item may be in only one of them. `build_area.py` sorts them into small files
beside the page (`preview/0.json`, `preview/1.json`, ... 24 items each, in the order of the data), so the page loads a
little at a time and only when a reader asks. An id the map does not hold is left out, with a count in the output.

Each file is one object, `{item id: preview}`:

```json
{
  "decisions:0192": {
    "kind": "Decision",
    "md": "We keep the **old layout** until the new one is measured.\n\n## Why\n\n- it reads well on a phone\n- nobody asked for a change\n\n> Try it on real data first.\n\n```\nmake atlas AREA=tiny\n```",
    "meta": [["Project", "tiny atlas"], ["When", "3 Nov 2026, 14:20"], ["Where", "notes/layout.md"]],
    "links": [["The page it is about", "https://example.org/layout"]]
  },
  "commits:88ab01c": {
    "kind": "Commit",
    "md": "Draw the borders first\n\nThe names are placed after them, so a name never sits on a line.",
    "meta": [["Project", "tiny atlas"], ["Files", "3 changed, 41 lines in, 12 out"]]
  }
}
```

| key | what it is | when it is missing |
|---|---|---|
| `md` | the text itself, in simple Markdown: `#` headings, `-` and `1.` lists, `[links](https://...)`, `code` and fenced code, `>` quotes, bold, italic, tables, rules. Everything else is shown as it is written: HTML is never run. Leave out the title when it is the first line (the page shows it above). Up to about 60,000 characters; longer is cut with a line that says so | "No text is kept for this one." |
| `kind` | what kind of thing, one or two words, a capital first | the lens's `one` ("commit") |
| `meta` | pairs of label and value, plain text, shown in this order under the title. The date and the `ref` from items.jsonl are added by the page when no pair says them (labels `When`, `Where`) | the project, the date and the ref |
| `links` | `[label, address]` pairs, shown after the text. Only `https://` and `http://` become links | none |

What the item names, what it is connected to and its nearest neighbours come from the graph (`docs/GRAPH.md`) and the
map itself, not from these files.

## What else comes out of RUN_DIR

`build_area.py` reads `items.jsonl`, `map.json`, `phrases.json`, `item_phrases.json`, `currents.json`, `counts.json`,
`graph.json` (`docs/GRAPH.md`: what goes with what; without it the page has no lines and no "Connected to"), `preview/*.json` (above, a private area only),
`export/atlas.v1.json` (it makes that file when it is missing), `work/emb-gemma.npy` with `work/emb-gemma.ids.json`
(for the picks; without them the map opens with no picks) and `method.json` (for the area's method page; without it
that page has the counts and dates only).

The page carries no links to the AI area's place pages, share cards or Methodology, makes no request outside its own
folder, and says noindex.
