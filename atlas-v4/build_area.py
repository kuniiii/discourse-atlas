#!/usr/bin/env python3
"""The map page of any area: a folder of static files, from the area's output folder and its area.yaml.

  python3 atlas-v4/build_area.py --run RUN_DIR --out SITE_DIR [--area-dir AREA_DIR] [--export] [--no-picks]

  --run       the area's output folder (runs/<area>/): export/atlas.v1.json and what it was made from
  --area-dir  the folder that holds area.yaml (default: areas/<the area's name>/)
  --out       the folder to write (its own files are replaced, nothing else in it is touched)
  --export    make RUN_DIR/export/atlas.v1.json again first (atlas-v3/build.py); it is made by itself when missing
  --no-picks  leave the picks out; the page opens without them

docs/AREAS-PAGE.md says what an area can set. The folder holds the page (index.html), its data (atlas.v1.json), the
picks and the keys, the fonts, and a method page made from the area's own numbers (method/). Every link in it is
relative, so it opens at any address depth; it needs a web server, because the page fetches its data. It asks nothing
of any other host (a Content-Security-Policy in the page says so), it is closed to search engines, and it has no link
to the AI area's place pages, cards or Methodology.

build.py's functions make the page; the AI discourse area's own page is build.py's.
"""
import argparse, collections, datetime, hashlib, importlib.util, json, os, pathlib, re, shutil, subprocess, sys
from html import escape

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
VENV = ROOT / ".venv" / "bin" / "python"
try:
    import numpy as np, yaml
except ImportError:   # a Python without PyYAML or numpy: the project's has them
    if VENV.exists() and pathlib.Path(sys.executable).resolve() != VENV.resolve() and not os.environ.get("BUILD_AREA_VENV"):
        os.environ["BUILD_AREA_VENV"] = "1"
        os.execv(str(VENV), [str(VENV), str(pathlib.Path(__file__).resolve()), *sys.argv[1:]])
    sys.exit("build_area.py needs PyYAML and numpy: run it with the project's .venv/bin/python (uv sync --frozen)")
sys.path.insert(0, str(HERE))
from area_words import all_stories, cap, on, page_area  # noqa: E402

REWRITES = [("const METHOD_PAGE = '';", "const METHOD_PAGE = 'method/index.html';"),   # the Methodology link opens the area's own page
            ("const PLACE_PAGES = true;", "const PLACE_PAGES = false;"),               # no place pages: a place's link is its address on the map
            # the rising places are the MCP server's test (rising.py), against every month before, not the AI discourse area's
            ("'Counted source by source: its share of each source’s new works, against that source’s works in the ' + R.rule.BEFORE + ' months before, weighted by the new works. It rose in each of the last ' + R.rule.RECENT + ' months.'",
             "'Its share of one source’s new works, against that source’s works in the ' + R.rule.BEFORE + ' months before. The change is larger than chance usually makes.'")]
RISE_LINE = ("The line across is the year before.", "The line across is the months before.")


MAKER = re.compile(r"/\*\{maker\*/.*?/\*maker\}\*/", re.S)   # the parts of the script only the AI discourse area's page shows (its maker, code and contact)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def area_config(area_dir):
    """area.yaml with area.local.yaml merged over it, as scripts/corpus/paths.py reads them."""
    def merge(a, b):
        out = dict(a)
        for k, v in b.items():
            out[k] = merge(out[k], v) if isinstance(out.get(k), dict) and isinstance(v, dict) else v
        return out
    f = area_dir / "area.yaml"
    if not f.exists():
        sys.exit(f"{f} is missing: --area-dir names the folder that holds the area's area.yaml")
    cfg = yaml.safe_load(f.read_text()) or {}
    if (area_dir / "area.local.yaml").exists():
        cfg = merge(cfg, yaml.safe_load((area_dir / "area.local.yaml").read_text()) or {})
    return cfg


def named_themes(D, run):
    """Leaves in D only the themes (currents) somebody named. A theme named by its top phrases ("Claude, code, Mythos")
    is a list of words, so the page of an area shows none of those; docs/NEW-AREA.md says how to name them."""
    if (D["meta"].get("area") or {}).get("names_by") == "labels/":   # the names are in the area's own label files
        return
    f = run / "currents.json"
    given = {c["id"] for c in json.loads(f.read_text()).get("communities", []) if c.get("name")} if f.exists() else set()
    keep = [c for c in D["currents"] if c["id"] in given]
    if len(keep) < len(D["currents"]):
        print(f"{len(D['currents']) - len(keep)} of {len(D['currents'])} themes have no given name: the page leaves them out")
    D["currents"] = [{**c, "id": k} for k, c in enumerate(keep)]   # the page finds a theme by its place in the list


def hn_texts(cfg, run):
    """cfg with what this run's vectors really read of the stories (area.yaml text.hn_text asks for their own text and
    first comments): text.hn_text becomes False, or {"with", "of"}, the stories placed by more than their title and all of
    them. That a file of comments was fetched says nothing: it may have come after the vectors. A vector counts when it is
    the one the embed stage kept under the hash of a text that has the story's own text or a comment in it."""
    if (cfg.get("text") or {}).get("hn_text"):
        cfg["text"] = {**cfg["text"], "hn_text": with_comments(run, (cfg.get("embed") or {}).get("kind", "gemma"))}
    return cfg


def with_comments(run, kind="gemma"):
    work, rows = run / "work", lambda f: map(json.loads, f.open())
    said, texts, vec = run / "raw" / "hn-text.jsonl", work / "text.jsonl", work / f"emb-{kind}.npy"
    if not (said.exists() and texts.exists() and vec.exists()):
        return False
    more = {r["id"]: [x[:40] for x in [r.get("self"), *(r.get("comments") or [])[:1]] if x] for r in rows(said)}
    stories = [t for t in rows(texts) if t["id"].startswith("hn:")]
    held = {t["sha256"]: t["id"] for t in stories if any(x in t["text"] for x in more.get(t["id"], []))}
    row, V = {i: n for n, i in enumerate(json.loads(vec.with_suffix(".ids.json").read_text()))}, np.load(vec, mmap_mode="r")
    n = 0
    for f in (work / "emb-cache").glob("*.json"):
        at = [(k, row[held[h]]) for k, h in enumerate(json.loads(f.read_text())) if held.get(h) in row]
        if at and f.with_suffix(".npy").exists():
            kept, made = np.load(f.with_suffix(".npy"), mmap_mode="r")[[k for k, _ in at]], V[[r for _, r in at]]
            n += int(((kept * made).sum(1) > .999 * np.linalg.norm(kept, axis=1) * np.linalg.norm(made, axis=1)).sum())
    return {"with": n, "of": len(stories)} if n else False


def capped(cmd):
    """cmd under the memory cap, where systemd can set one."""
    if shutil.which("systemd-run"):
        return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0", "nice", "-n", "10", *cmd]
    return cmd


# ---------------- what one dot is called, in the words of the page ----------------
def renoun(one, many):
    """text -> text with "work" and "works" replaced by the area's word for one item."""
    an = one[:1].lower() in "aeiou"

    def swap(t):
        if an:
            t = re.sub(r"\b([Aa]) work\b(?![-_])", lambda m: m.group(1) + "n " + one, t)
        return re.sub(r"(?<![-_#.\w])(W|w)(orks?)\b(?![-_=(])", lambda m: (cap if m.group(1) == "W" else str)(many if m.group(2) == "orks" else one), t)
    return swap


def js_literals(js):
    """(start, end) of every string literal of a script, quotes included; comments and regexes are passed over."""
    i, n, prev, out = 0, len(js), "", []
    while i < n:
        c = js[i]
        if js.startswith("//", i):
            i = js.find("\n", i)
            i = n if i < 0 else i
        elif js.startswith("/*", i):
            i = js.index("*/", i) + 2
        elif c in "'\"`":
            j = i + 1
            while js[j] != c:
                j += 2 if js[j] == "\\" else 1
            out.append((i, j + 1))
            i, prev = j + 1, c
        elif c == "/" and (prev in "(,=:[!&|?{};+" or prev == "" or re.search(r"\b(return|typeof|case)\s*$", js[max(0, i - 10):i])):
            j, group = i + 1, False
            while js[j] != "/" or group:
                group = True if js[j] == "[" else False if js[j] == "]" else group
                j += 2 if js[j] == "\\" else 1
            i, prev = j + 1, "/"
        else:
            if not c.isspace():
                prev = c
            i += 1
    return out


# literals that hold the word as a verb or as a name in the code
KEEP = {"work", "Work", "works"}


def renoun_js(js, one, many):
    swap, out, at = renoun(one, many), [], 0
    for a, b in js_literals(js):
        lit = js[a:b]
        if lit[0] != "`" and lit[1:-1] not in KEEP and re.search(r"\b[Ww]orks?\b", lit):
            q = lit[0]   # the area's word goes in as text of this literal
            new = swap(lit[1:-1].replace("\\" + q, "\u0000")).replace(q, "\\" + q).replace("\u0000", "\\" + q)
            out += [js[at:a], q, new, q]
            at = b
    return "".join(out) + js[at:]


def renoun_html(p, one, many):
    """The shell's words: text between tags, and the attributes a reader meets."""
    swap = renoun(one, many)
    head, body = p.split("<body", 1)
    body = re.sub(r'((?:aria-label|title|placeholder|alt)=")([^"]*)"', lambda m: m.group(1) + escape(swap(m.group(2))) + '"', body)
    return head + "<body" + re.sub(r">([^<>]*\b[Ww]orks?\b[^<>]*)<", lambda m: ">" + swap(m.group(1)) + "<", body)


# ---------------- the method page ----------------
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
METHOD_CSS = """
:root { --paper: #EEEAE0; --ink: #1E1E2E; --ink-2: #3B372F; --muted: #6B6557; --line: rgba(30, 30, 46, .22); }
* { box-sizing: border-box; }
body { margin: 0; background: var(--paper); color: var(--ink); font: 400 17px/1.5 "Schibsted Grotesk", system-ui, sans-serif; }
main { max-width: 720px; margin: 0 auto; padding: 28px 16px 72px; }
h1 { font-weight: 500; font-size: 34px; line-height: 1.1; letter-spacing: -.02em; margin: 26px 0 10px; }
h2 { font-weight: 600; font-size: 20px; margin: 38px 0 8px; }
p { margin: 0 0 12px; } a { color: inherit; text-underline-offset: 3px; }
.back { font-size: 15px; } .sub { color: var(--muted); font-size: 15px; }
ol { padding-left: 1.3em; margin: 0; } li { margin: 0 0 10px; }
.tw { overflow-x: auto; } table { border-collapse: collapse; width: 100%; font-size: 15px; }
th { text-align: left; font-weight: 600; border-bottom: 1.5px solid var(--ink); padding: 4px 12px 4px 0; }
td { border-bottom: 1px solid var(--line); padding: 5px 12px 5px 0; vertical-align: top; overflow-wrap: anywhere; }
.n { text-align: right; font-family: "Spline Sans Mono", ui-monospace, monospace; font-size: 13.5px; white-space: nowrap; }
"""


def method_page(B, cfg, D, area, run):
    """What is on the map, what was left out, how it was made: from the area's data, method.json and counts.json."""
    I, MT = D["items"], D["meta"]
    e = lambda t: escape(str(t))
    one, many = area["item"]
    num = lambda n: f"{n:,}"
    read = lambda f: json.loads((run / f).read_text()) if (run / f).exists() else {}
    meth, counts = read("method.json"), read("counts.json")
    month = lambda d: f"{MON[int(d[5:7]) - 1]} {d[:4]}"
    twins = {t for t, _ in D["twins"]}
    by = collections.defaultdict(list)
    for i, s in enumerate(I["s"]):
        if i not in twins:
            by[(I["l"][i], s)].append(I["d"][i])
    rows, SHOWN = [], 25
    for l in area["kinds_order"]:
        mine = sorted(((s, v) for (k, s), v in by.items() if k == l), key=lambda x: (-len(x[1]), D["sources"][x[0]]))
        for s, v in mine[:SHOWN]:
            rows.append((area["kinds"][l]["name"], D["sources"][s], len(v), f"{month(min(v))} to {month(max(v))}" if min(v)[:7] != max(v)[:7] else month(min(v))))
        if len(mine) > SHOWN:
            rows.append((area["kinds"][l]["name"], f"{len(mine) - SHOWN} more", sum(len(v) for _, v in mine[SHOWN:]), ""))
    many_kinds = len({r[0] for r in rows}) > 1
    table = ('<div class="tw"><table><thead><tr>' + ("<th>Kind</th>" if many_kinds else "") + f'<th>Source</th><th class="n">{e(cap(many))}</th><th>Dates</th></tr></thead><tbody>'
             + "".join("<tr>" + (f"<td>{e(k)}</td>" if many_kinds else "") + f'<td>{e(s)}</td><td class="n">{num(n)}</td><td>{e(d)}</td></tr>' for k, s, n, d in rows) + "</tbody></table></div>")
    left = counts.get("left") or {}
    lines = []
    if left:
        lines.append(f"{num(sum(left.values()))} more were read and left out: " + "; ".join(f"{num(n)} {e(w)}" for w, n in sorted(left.items(), key=lambda x: -x[1])) + ".")
    called = {s["id"]: s.get("label") for s in cfg.get("sources") or []}
    for c in counts.get("caps") or []:
        lines.append(f"{e(c.get('label') or called.get(c.get('source')) or c.get('source'))} is a sample: {num(c['kept'])} of {num(c['of'])}" + (", spread over the months in proportion." if "months" in (c.get("how") or "months") else "."))
    tx = cfg.get("text") or {}
    text = tx.get("fields") or ["title", "text"]
    hn, most = tx.get("hn_text"), f" ({num(tx['max_chars'])} characters at most)" if tx.get("max_chars") else ""
    of = " and ".join(text) + (f" (the first {num(tx['max_chars'])} characters)" if tx.get("max_chars") else "") if not hn else \
        ("title, its own text where it has one, and its first comments" if all_stories(hn) else f"title and, for {num(hn['with'])} of the {num(hn['of'])} Hacker News stories, its own text and first comments") + most + ". The comments are not shown here"
    again, kind = [], (cfg.get("embed") or {}).get("kind", "gemma")   # vectors made for another map (area.yaml embed.reuse)
    for r in ((cfg.get("embed") or {}).get("reuse") or []) if read(f"work/emb-{kind}.json").get("reused") else []:
        n_ = collections.Counter(D["sources"][D["items"]["s"][i]] for i in range(len(I["l"])) if I["id"][i].split(":")[0] in r["sources"])
        if n_:
            again.append(f"The {num(sum(n_.values()))} from {e(' and '.join(n_))} are the exception: they reuse the vectors of {e(r.get('from', 'another map'))}, by the same model"
                         + (f", made from {e(r['text'])}" if r.get("text") else "") + ".")
    model = str(MT.get("model") or "").split("/")[-1]
    u2, gr = (cfg.get("map") or {}).get("umap2") or {}, (cfg.get("map") or {}).get("grouping") or {}
    ph = cfg.get("phrases") or {}
    steps = [f"Each {e(one)} is turned into a list of numbers (a vector) by the model {e(model)}, from its {e(of)}." + "".join(" " + x for x in again) if model else ""]
    if len([n for n in D["lens_n"] if n]) > 1:
        steps.append("Each kind is centred on its own average first, so the kinds mix on the map by what they are about, not by how they are written.")
    steps.append(f"UMAP lays the vectors out in two dimensions{' (' + num(u2['n_neighbors']) + ' neighbours, ' + e(u2.get('metric', 'cosine')) + ' distance)' if u2.get('n_neighbors') else ''}: near on the map means similar text."
                 + (f" The layout was found on {num(MT['fit_n'])} of them, and the others were placed on it." if 0 < MT["fit_n"] < MT["total"] else ""))
    steps.append(f"{'Ward clustering' if gr.get('kind', 'ward') == 'ward' else 'Clustering'} in more dimensions than the two drawn groups them into {len(D['regions'])} regions and {len(D['clusters'])} places.")
    if D["vocab"]:
        steps.append(f"The {num(len(D['vocab']))} phrases are {'runs of words' if ph.get('kind') != 'noun_phrases' else 'short noun phrases'} that {num(ph['min_items']) + ' or more ' + e(many) if ph.get('min_items') else 'several ' + e(many)} share. Each is written on the map where its {e(many)} crowd.")
    if D["currents"]:
        steps.append(f"Phrases that turn up together form {len(D['currents'])} themes.")
    outside = MT["works"] - MT["inside_total"]
    made = meth.get("made") or meth.get("date")
    when = str(made)[:10] if made and re.match(r"\d{4}-\d\d-\d\d", str(made)) else datetime.date.fromtimestamp((run / "export" / "atlas.v1.json").stat().st_mtime).isoformat()
    when = f"{int(when[8:])} {MON[int(when[5:7]) - 1]} {when[:4]}"
    out = ["<!doctype html>", '<html lang="en">', "<head>", '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">',
           '<meta name="robots" content="noindex, nofollow">', '<meta name="referrer" content="no-referrer">', f"<title>Methodology, {e(area['title'])}</title>",
           '<link rel="icon" href="../favicon.svg" type="image/svg+xml">', B.FONTS.replace("fonts/", "../fonts/").replace('<link rel="preload" href="../fonts/source-serif-4-latin-opsz-italic.woff2" as="font" type="font/woff2" crossorigin>', ""),
           f"<style>{METHOD_CSS}</style>", "</head>", "<body><main>", '<p class="back"><a href="../index.html">Back to the map</a></p>', f"<h1>How {e(area['title'])} is made</h1>",
           f"<p>{e(area['about']['text'])}</p>" if area["about"].get("text") else "",
           "<h2>What is on it</h2>", f"<p>{num(MT['works'])} {e(many)} from {month(MT['months'][0])} to {month(MT['months'][-1])}.</p>", table, *[f'<p class="sub" style="margin-top:12px">{x}</p>' for x in lines],
           *[f"<p>{e(x)}</p>" for x in ((cfg.get("page") or {}).get("words") or {}).get("method") or []],
           "<h2>How it is made</h2>", "<ol>" + "".join(f"<li>{s}</li>" for s in steps if s) + "</ol>",
           "<h2>What it cannot show</h2>", f"<p>The borders are not exact: {num(outside)} of {num(MT['works'])} dots sit outside their own place’s outline, because places are found in more dimensions than the map can draw.</p>",
           f'<p class="sub">Made on {when}.</p>', "</main></body>", "</html>"]
    return "\n".join(x for x in out if x) + "\n"


# ---------------- the text of an item, for the Preview tab ----------------
PER, LONGEST = 24, 60_000   # items in one preview file; characters of one text


def previews(cfg, D, run, out, site):
    """Writes OUT/preview/<k>.json, PER items each in the order of the data, from RUN_DIR/preview/*.json (docs/AREAS-PAGE.md),
    when area.yaml says page.preview: on; otherwise makes sure there are none. Returns what the page is told, or None.
    Only a private map ever carries them."""
    folder = out / "preview"
    shutil.rmtree(folder, ignore_errors=True)
    page = cfg.get("page") or {}
    if not on(page.get("preview")):
        return None
    if site or not page.get("private"):
        sys.exit("page.preview is on: a map that shows its items' text is never public (docs/AREAS-PAGE.md). Say page.private: true, or leave page.preview out")
    kept, twice = {}, 0
    for f in sorted((run / "preview").glob("*.json")):
        for i, p in json.loads(f.read_text(encoding="utf-8")).items():
            twice += i in kept
            md, kind = str(p.get("md") or "").strip(), str(p.get("kind") or "").strip()
            if len(md) > LONGEST:
                md = md[:LONGEST].rsplit("\n", 1)[0] + "\n\n---\n\n*The text goes on. Only its first part is kept here.*"
            pairs = lambda key: [[str(a), str(b)] for a, b in p.get(key) or [] if str(b).strip()]
            kept[i] = {k: v for k, v in (("kind", kind), ("md", md), ("meta", pairs("meta")), ("links", pairs("links"))) if v}
    ids = D["items"]["id"]
    if not kept:
        print(f"page.preview is on, but {run / 'preview'} holds no texts yet: the tab shows titles only")
        return {"per": PER, "files": 0}
    folder.mkdir(parents=True)
    n = 0
    for k in range(0, len(ids), PER):
        part = {i: kept[i] for i in ids[k:k + PER] if i in kept}
        n += len(part)
        (folder / f"{k // PER}.json").write_text(json.dumps(part, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    lost = len(set(kept) - set(ids))
    print(f"previews: {n:,} of {len(ids):,} items have a text" + (f"; {lost} texts are for items the map does not hold" if lost else "") + (f"; {twice} items are in two files" if twice else ""))
    return {"per": PER, "files": -(-len(ids) // PER)}


def graph_file(D, dh, run, out, site, private):
    """Writes OUT/graph.v1.json from RUN_DIR/graph.json (docs/GRAPH.md); whether there is one."""
    f, to = run / "graph.json", out / "graph.v1.json"
    to.unlink(missing_ok=True)
    if not f.exists():
        return False
    m = load(HERE / "graph_file.py", "graph_file")
    b = json.dumps(m.compact(json.loads(f.read_text()), D, dh, public=site or not private), ensure_ascii=False, separators=(",", ":")).encode()
    to.write_bytes(b)
    print(f"graph.v1.json: {len(b) / 1e6:.1f} MB, fetched only when something is picked")
    return True


# ---------------- the folder ----------------
def build(run, area_dir, out, export=False, picks=True, site=False):
    B = load(HERE / "build.py", "v4build")
    cfg = hn_texts(area_config(area_dir), run)
    made = run / "export" / "atlas.v1.json"
    if export or not made.exists():
        env = {**os.environ, "DAP_AREA": str(cfg.get("area") or area_dir.name), "DAP_AREA_DIR": str(area_dir), "DAP_OUT": str(run)}
        subprocess.run(capped([str(VENV if VENV.exists() else sys.executable), "-I", str(ROOT / "atlas-v3" / "build.py")]), env=env, check=True)
    D = json.loads(made.read_text())
    assert D.get("version") == "atlas.v1", f"{made} has no version atlas.v1"
    if (run / "map.json").exists() and made.stat().st_mtime < (run / "map.json").stat().st_mtime:
        print(f"note: {made} is older than map.json: --export makes it again")
    named_themes(D, run)
    D["meta"]["page"] = area = page_area(cfg, D)
    if site:   # a map of the public site: it says who made it, and its licences are the site's
        assert not (cfg.get("page") or {}).get("private"), "a private area is never built for the public site"
        area["maker"] = True
    D["meta"].setdefault("area", {"name": area["name"], "title": area["title"]})
    out.mkdir(parents=True, exist_ok=True)
    texts = previews(cfg, D, run, out, site)
    if texts:
        area["preview"] = texts
    raw = json.dumps(D, ensure_ascii=False, separators=(",", ":")).encode()
    data = out / "atlas.v1.json"
    data.write_bytes(raw)
    dh = B.data_hash(raw)

    pf, pk = out / "picks.v1.json", None
    emb = json.loads((run / "map.json").read_text())["meta"].get("embedding") if (run / "map.json").exists() else None
    if picks and not (emb and (run / "work" / emb).exists()):
        print("no picks: the area's vectors are not under work/" + (f" ({emb})" if emb else ""))
        picks = False
    if picks:
        scripts = [ROOT / "scripts" / "launch" / "build_picks.mjs", HERE / "src" / "picks.js", HERE / "src" / "model.js", HERE / "rising.py", ROOT / "mcp" / "atlas_mcp" / "moves.py", run / "work" / emb]
        kept = json.loads(pf.read_text()) if pf.exists() else {}
        if not (str((kept.get("atlas") or {}).get("sha256")).startswith(dh) and all(pf.stat().st_mtime > f.stat().st_mtime for f in scripts)):
            near, rise = run / "work" / "neighbours.u32", run / "work" / "rising.json"
            env = {**os.environ, "OMP_NUM_THREADS": os.environ.get("THREADS", "4")}
            r = subprocess.run(capped([str(VENV if VENV.exists() else sys.executable), "-I", str(HERE / "neighbours.py"), str(run), str(data), str(near)]), env=env)
            rise.unlink(missing_ok=True)
            if area["rising"]:   # without it (or where it fails) the page names no rising place
                subprocess.run(capped([str(VENV if VENV.exists() else sys.executable), "-I", str(HERE / "rising.py"), str(run), str(area_dir), str(rise)]))
            subprocess.run(capped(["node", str(scripts[0]), "--corpus", str(run), "--atlas", str(data), "--out", str(pf),
                                   *(["--neighbours", str(near)] if r.returncode == 0 else []), *(["--rising", str(rise)] if rise.exists() else [])]), check=True)   # without numpy: the slow way, in node
        pk = json.loads(pf.read_text())
        assert pk["atlas"]["sha256"].startswith(dh), "the picks are for other data"
    else:
        pf.write_text('{"version":"none"}')   # the page asks for the file and goes on without picks
    subprocess.run([sys.executable, str(ROOT / "scripts" / "launch" / "build_keys.py"), "--corpus", str(run), "--atlas", str(data), "--out", str(out / "keys.v1.json")], check=True)

    graph = graph_file(D, dh, run, out, site, bool((cfg.get("page") or {}).get("private")))
    modules = [x for m in B.MODULES for x in ([m, "preview"] if m == "share" and texts else [m])]
    js = B.script(modules, {"public": True, "worker": "", "test": False, "data": dh, "compass": None, "poster": None, **({"graph": True} if graph else {})})
    for old, new in REWRITES:
        assert js.count(old) == 1, f"{old!r} is in the script {js.count(old)} times, expected once"
        js = js.replace(old, new)
    js = js.replace("METHOD_PAGE + '#rights'", "'../method/#rights'") if site else MAKER.sub("", js)
    one, many = area["item"]
    shell = lambda p: p
    if (one, many) != ("work", "works"):
        js = renoun_js(js, one, many)
        shell = lambda p: renoun_html(p, one, many)
        tmp = out / "_check.js"
        tmp.write_text(js)
        r = subprocess.run(["node", "--check", str(tmp)], capture_output=True, text=True)
        tmp.unlink()
        assert r.returncode == 0, r.stderr[:3000]
    page = B.page(js, D, raw, False, pk, area=area, poster=False, shell=shell, graph=graph).replace(*RISE_LINE)
    policy = B.csp(page, "")
    meta = ('<meta name="robots" content="noindex, nofollow">\n<meta name="referrer" content="no-referrer">\n'
            f'<meta http-equiv="Content-Security-Policy" content="{policy.split("; frame-ancestors")[0]}">\n')
    assert page.count('<meta charset="utf-8">\n') == 1
    page = page.replace('<meta charset="utf-8">\n', '<meta charset="utf-8">\n' + meta)
    (out / "index.html").write_text(page)
    shutil.copytree(HERE / "fonts", out / "fonts", dirs_exist_ok=True)
    shutil.copy(HERE / "favicon.svg", out / "favicon.svg")
    (out / "method").mkdir(exist_ok=True)
    (out / "method" / "index.html").write_text(method_page(B, cfg, D, area, run))
    (out / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
    (out / "_headers").write_text(f"# for a static host that reads it; the page carries the same policy itself\n/*\n  X-Robots-Tag: noindex, nofollow\n  Referrer-Policy: no-referrer\n  X-Content-Type-Options: nosniff\n")
    problems = check(out, D, dh, bool((cfg.get("page") or {}).get("private")) and not site)
    for x in problems:
        print("PROBLEM: " + x)
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"{out}/index.html: {area['title']}, {D['meta']['works']:,} {many}, {len(D['regions'])} regions, {len(D['clusters'])} places, "
          f"{'two sides' if area['sides'] else 'no sides'}, {sum(len(p['picks']) for p in pk['places'].values()) if pk else 0} picks; {size / 1e6:.1f} MB in all")
    return not problems


def check(out, D, dh, private=False):
    """What would break or leak, read from the folder itself. An empty list when clean."""
    bad, page = [], (out / "index.html").read_text()
    if f'"data":"{dh}"' not in page or B_hash(out / "atlas.v1.json") != dh:
        bad.append("index.html was built for other data")
    for f in (out / "index.html", out / "method" / "index.html"):
        t = re.sub(r"<script>.*?</script>", "", f.read_text(), flags=re.S)
        for u in re.findall(r"""(?:href|src)=["']([^"']+)["']""", t):
            if u.startswith("/"):
                bad.append(f"{f.relative_to(out)}: {u} starts at the root, so the folder would not open at another address")
            elif not re.match(r"https?:|#", u):
                p = (f.parent / u.split("#")[0]).resolve()
                if not (p.is_dir() or p.exists()):
                    bad.append(f"{f.relative_to(out)}: {u} is not in the folder")
        if re.search(r"<(?:link|script|img|iframe)\b[^>]*(?:href|src)=[\"']https?:", t) or re.search(r"url\([\"']?https?:", t):
            bad.append(f"{f.relative_to(out)} loads something from another host")
        if 'content="noindex' not in t:
            bad.append(f"{f.relative_to(out)} does not say noindex")
    if not private and ((out / "preview").exists() or 'data-tab="preview"' in page):
        bad.append("the folder holds previews of its items' text, and the area is not private")
    n = len(D["items"]["id"])
    bad += [f"items.{k} has {len(v)} rows, not {n}" for k, v in D["items"].items() if len(v) != n]
    if len(json.loads((out / "keys.v1.json").read_text())["keys"]) != n:
        bad.append("keys.v1.json does not have a key per item")
    return bad


def B_hash(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()[:12]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", type=pathlib.Path, required=True)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    ap.add_argument("--area-dir", type=pathlib.Path)
    ap.add_argument("--export", action="store_true")
    ap.add_argument("--no-picks", action="store_true")
    ap.add_argument("--site", action="store_true", help="a map of the public site (scripts/launch/site_maps.py)")
    a = ap.parse_args(argv)
    run = a.run.expanduser().resolve()
    area_dir = a.area_dir
    if area_dir is None:
        f = run / "export" / "atlas.v1.json"
        name = (json.loads(f.read_text())["meta"].get("area") or {}).get("name") if f.exists() else None
        if not name:
            sys.exit("--area-dir is needed: the run does not say which area it is")
        area_dir = ROOT / "areas" / name
    out = a.out.expanduser().resolve()
    if out in (ROOT, HERE, run) or out in HERE.parents or out in run.parents:
        sys.exit(f"--out {out}: give the site a folder of its own")
    return 0 if build(run, area_dir.expanduser().resolve(), out, a.export, not a.no_picks, a.site) else 1


if __name__ == "__main__":
    sys.exit(main())
