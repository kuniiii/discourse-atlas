# The page's part of an area

What an area gives the map page (`atlas-v4/`). Everything here is optional: an area with no `page:` section at all
still opens, with one filter per source and one colour for every dot. The page is made from the area's output folder:

```
python3 atlas-v4/build_area.py --run RUN_DIR --area-dir AREA_DIR --out SITE_DIR
```

`--area-dir` is the folder that holds `area.yaml`. The result is a folder of static files that opens at any address
depth. It needs a web server (it fetches its data), and no network.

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
| `opening` | the first line of the About tab. `{works}`, `{from}`, `{to}` and `{title}` are filled in | `{works} <items>, on one map.` |
| `description` | the page's meta description, same fill-ins | `A map of {works} <items> from {from} to {to}.` |
| `item` | what one dot is called: `[one, many]` | `[work, works]` |
| `lenses.<lens>.head` | the kind's name in the Filters tab | the lens key, first letter a capital |
| `lenses.<lens>.one`, `.many` | one item of this lens, and several ("commit", "commits"), in lists and reasons | `one`: the lens key without a final s; `many`: the lens key |
| `lenses.<lens>.a` | the article before `one`, when the guess (an before a vowel) is wrong | guessed |
| `lenses.<lens>.count` | what the item's `signal` number counts: `points`, `views`, `citations`, or any plural word | none: the number is not shown or ranked |
| `lenses.<lens>.rank` | `false` shows the count but says no rank from it | `true` when `count` is set |
| `sides.<side>.name` | a side's name as a reader sees it | the side's `label` in `sides` below |
| `about` | a short paragraph for the About tab, plain text | none |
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
| `page.groups` | the named sets the Filters tab can pick: `{key, label, match}` on item fields (a list means one of) | one group per lens, plus one per source label when a lens has 2 to 12 of them. The sides' groups are added by themselves, so an area need not list `research` and `builders` |
| `page.dishes` | which of those groups are the leaves of the Filters list | the groups by source label, or by lens where a lens has none |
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

Sizes: up to about 20,000 items; `lens` up to 12; page groups up to 30 in all.

## What else comes out of RUN_DIR

`build_area.py` reads `items.jsonl`, `map.json`, `phrases.json`, `item_phrases.json`, `currents.json`, `counts.json`,
`export/atlas.v1.json` (it makes that file when it is missing), `work/emb-gemma.npy` with `work/emb-gemma.ids.json`
(for the picks; without them the map opens with no picks) and `method.json` (for the area's method page; without it
that page has the counts and dates only).

The page carries no links to the AI area's place pages, share cards or Methodology, makes no request outside its own
folder, and says noindex.
