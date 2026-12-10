"""Source adapters: each turns one source entry of area.yaml into records with the same fields, so the normalise stage
needs no source names in code. An adapter reads files only; the fetch stage (fetch_area.py) is what asks the network.

  frozen_jsonl   JSON lines (`path`: in the area folder, the repository or a data root, paths.find), one record per
                 line. `fields` maps the item's fields to the file's, `where` keeps the lines whose fields equal it,
                 `label_from` names a field that gives each record its source label (else the entry's `label`).
  hn             Hacker News stories: `min_points`, and the monthly files of `months_in` (a folder that already holds
                 them) or the area's own raw folder. `queries` (a list of searches) with `query_min_points` adds
                 stories under the bar that answer a search. Every story passes the area's topic rule as usual.
  proceedings    papers from a website with a page that lists them and a page for each: `list` (the list's address),
                 `papers` (a regular expression for a paper's address; its first group is the paper's id), `abstract`
                 (the class of the element that holds the abstract), `date` (the month of the conference). `cap`
                 papers are drawn from the list, and only those are fetched.
  pmlr           a volume of the Proceedings of Machine Learning Research, from its public repository: `volume`
                 (v306), `date`; `cap` papers are drawn from it.
  journals       papers by ISSN from Crossref: `journals`, a list of {name, issn}. Only papers whose publisher gives
                 Crossref the abstract come in.
  feed           RSS or Atom: `feeds`, a list of {name, url, pages}; `drop_titles` leaves entries out, and `cut_text` takes
                 what a site puts under every entry out of its text (both are lists of patterns).

A record: id, title, date (YYYY-MM or YYYY-MM-DD) and label; and, where the source has them, url, text, signal (a
number: points, citations), ref (a line that says where to look), project, key (a stable key, else the item's id).
An item with no url is fine: the page shows its title as plain text.
"""
import glob, gzip, json, os, re, urllib.parse

import parse_area
import paths
import window

NEEDED = ("id", "title", "date")
FIELDS = ("id", "title", "text", "date", "url", "ref", "project", "signal", "key", "ext_url")


def _json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def frozen_jsonl(src):
    path = paths.find(src["path"])
    if not path:
        raise SystemExit(f"{src['path']} is missing: source {src['id']!r} reads it (area.yaml sources: path; looked in "
                         f"{', '.join(paths.data_roots())})")
    fields, where = src.get("fields") or {}, src.get("where") or {}
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        if not line.strip():
            continue
        raw = json.loads(line)
        if any(raw.get(k) != v for k, v in where.items()):
            continue
        rec = {k: raw.get(fields.get(k, k)) for k in FIELDS}
        gone = [k for k in NEEDED if not rec.get(k)]
        if gone:
            raise SystemExit(f"{paths.rel(path)} line {n}: no {', '.join(gone)} (area.yaml sources.{src['id']}.fields)")
        rec["label"] = raw.get(src["label_from"]) if src.get("label_from") else src.get("label", src["id"])
        if not rec["label"]:
            raise SystemExit(f"{paths.rel(path)} line {n}: no {src['label_from']} for the source label")
        rec["fixture"] = bool(raw.get("fixture"))
        yield rec


# ---------------- fetched sources: the raw files ----------------
def hn_points_of(answer):
    """The points bar a monthly file was fetched with."""
    if answer.get("min_points") is not None:
        return int(answer["min_points"])
    m = re.search(r"points>=(\d+)", answer.get("rule") or "")
    return int(m.group(1)) if m else None


def hn_months(src):
    """{month: file} for the monthly files this source can use: its own raw folder first, then `months_in`; a file
    fetched with a higher bar than the source's lacks stories, so it is not used."""
    out = {}
    for d in (paths.find(src["months_in"]) if src.get("months_in") else None, paths.raw(src["id"])):
        for f in sorted(glob.glob(os.path.join(d, "20??-??.json"))) if d else []:
            bar = hn_points_of(_json(f))
            if bar is not None and bar <= int(src.get("min_points", 150)):
                out[os.path.basename(f)[:7]] = f
    return out


def hn(src):
    lo, seen = int(src.get("min_points", 150)), {}
    months = hn_months(src)
    gone = [m for m in window.MONTHS if m not in months]
    if gone and not src.get("queries"):
        raise SystemExit(f"source {src['id']!r}: no file for {', '.join(gone)} (the fetch stage makes them)")
    for f in months.values():
        for r in parse_area.hn_rows(_json(f)):
            if (r["signal"] or 0) >= lo:
                seen[r["id"]] = r
    for f in sorted(glob.glob(paths.raw(src["id"], "query-*.json"))):
        a = _json(f)
        for r in parse_area.hn_rows(a):
            if (r["signal"] or 0) >= int(src.get("query_min_points", lo)):
                seen.setdefault(r["id"], r)
    for r in sorted(seen.values(), key=lambda r: (r["date"], r["id"])):
        yield {**r, "label": src.get("label", "Hacker News")}


def read_text(path):
    """A raw page, gzipped or not."""
    with (gzip.open if path.endswith(".gz") else open)(path, "rb") as f:
        return f.read().decode("utf-8", "replace")


def drawn(src):
    """(the papers of a `proceedings` or `pmlr` source that its `cap` draws, how many there are to draw from)"""
    f = paths.raw(src["id"], "list.html.gz" if src["kind"] == "proceedings" else f"{src['volume']}.tar.gz")
    if not os.path.exists(f):
        raise SystemExit(f"source {src['id']!r}: {paths.rel(f)} is missing (the fetch stage makes it)")
    if src["kind"] == "proceedings":
        rows = parse_area.paper_links(read_text(f), src["papers"])
    else:
        with open(f, "rb") as t:
            rows = parse_area.pmlr_rows(t.read(), src["volume"])
    stay = set(parse_area.draw([r["id"] for r in rows], int(src.get("cap") or len(rows)), str(src.get("cap_seed", src["id"]))))
    return [r for r in rows if r["id"] in stay], len(rows)


def proceedings(src):
    rows, _ = drawn(src)
    files = [(r, paths.raw(src["id"], f"paper-{r['id']}.html.gz")) for r in rows]
    here = [(r, f) for r, f in files if os.path.exists(f)]
    if not here:
        raise SystemExit(f"source {src['id']!r}: none of its papers are in {paths.rel(paths.raw(src['id']))} (the fetch stage)")
    short = 0
    for r, f in here:
        text = parse_area.page_abstract(read_text(f), src["abstract"])
        if src.get("need_text", True) and len(text) < 200:
            short += 1
            continue
        yield {"id": r["id"], "title": r["title"], "text": text, "url": urllib.parse.urljoin(src["list"], r["href"]),
               "date": str(src["date"]), "label": src.get("label", src["id"])}
    if short or len(here) < len(files):
        print(f"  {src['id']}: {len(files) - len(here)} of the {len(files)} papers drawn were not fetched, {short} have no abstract")


def pmlr(src):
    for r in drawn(src)[0]:
        if not src.get("need_text", True) or len(r["text"]) >= 200:
            yield {**r, "date": str(src["date"]), "label": src.get("label", src["id"])}


def journals(src):
    name = {i: j["name"] for j in src["journals"] for i in ([j["issn"]] if isinstance(j["issn"], str) else j["issn"])}
    skip = re.compile("|".join(src.get("drop_titles") or ["(?!)"]), re.I)
    seen = set()
    for f in sorted(glob.glob(os.path.join(paths.raw(src["id"]), "page-*.json"))):
        for r in parse_area.crossref_rows(_json(f)):
            label = next((name[i] for i in r["issn"] if i in name), None)
            if r["id"] in seen or not label or not r["title"] or len(r["text"]) < int(src.get("min_text", 200)) or skip.search(r["title"]):
                continue
            seen.add(r["id"])
            yield {k: r[k] for k in ("id", "title", "text", "date", "url", "signal")} | {"label": label}


def feed(src):
    import hashlib
    for fd in src["feeds"]:
        seen = set()
        skip = re.compile("|".join((fd.get("drop_titles") or []) + (src.get("drop_titles") or []) or ["(?!)"]), re.I)
        for f in sorted(glob.glob(os.path.join(paths.raw(src["id"]), f"{slug(fd['name'])}-p*.xml"))):
            try:
                rows = parse_area.feed_rows(open(f, "rb").read())
            except parse_area.ET.ParseError as e:
                print(f"  {paths.rel(f)}: not a feed that can be read ({e}); left out")
                continue
            for r in rows:
                k = r["url"] or r["id"]
                if not k or k in seen or not r["title"] or not r["date"] or skip.search(r["title"]):
                    continue
                seen.add(k)
                text = re.sub("|".join(fd.get("cut_text") or ["(?!)"]), " ", r["text"], flags=re.I | re.S)
                yield {**{x: r[x] for x in ("title", "url", "date")}, "text": text[:int(src.get("max_text", 1500))],
                       "id": f"{slug(fd.get('label') or fd['name'])}-{hashlib.sha256(k.encode()).hexdigest()[:10]}",
                       "label": fd.get("label") or fd["name"]}   # `label`: several feeds under one name ("Personal blogs")


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


ADAPTERS = {"frozen_jsonl": frozen_jsonl, "hn": hn, "proceedings": proceedings, "pmlr": pmlr, "journals": journals, "feed": feed}
FETCHED = ("hn", "proceedings", "pmlr", "journals", "feed")   # kinds the fetch stage fetches


def records(src):
    kind = src.get("kind")
    if kind not in ADAPTERS:
        raise SystemExit(f"source {src['id']!r}: no adapter for kind {kind!r} (adapters.py has {sorted(ADAPTERS)})")
    return ADAPTERS[kind](src)
