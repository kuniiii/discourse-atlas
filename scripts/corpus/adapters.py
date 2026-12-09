"""Source adapters: each turns one source entry of area.yaml into records with the same fields, so the normalise stage
needs no source names in code. An adapter reads files only; the fetch stage (fetch_area.py) is what asks the network.

  frozen_jsonl   JSON lines (`path`: in the area folder, the repository or a data root, paths.find), one record per
                 line. `fields` maps the item's fields to the file's, `where` keeps the lines whose fields equal it,
                 `label_from` names a field that gives each record its source label (else the entry's `label`).
  hn             Hacker News stories: `min_points`, and the monthly files of `months_in` (a folder that already holds
                 them) or the area's own raw folder. `queries` (a list of searches) with `query_min_points` adds
                 stories under the bar that answer a search. Every story passes the area's topic rule as usual.
  ml_conference  one conference's list of papers: `list` and, when the list has no abstracts, `abstracts` (two files
                 of the conference's site), `site`, and `date` (a month given to every paper, when the list's own
                 dates are not wanted).
  journals       papers by ISSN from Crossref: `journals`, a list of {name, issn}. Only papers whose publisher gives
                 Crossref the abstract come in.
  feed           RSS or Atom: `feeds`, a list of {name, url, pages}.

A record: id, title, date (YYYY-MM or YYYY-MM-DD) and label; and, where the source has them, url, text, signal (a
number: points, citations), ref (a line that says where to look), project, key (a stable key, else the item's id).
An item with no url is fine: the page shows its title as plain text.
"""
import glob, json, os, re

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


def ml_conference(src):
    d = paths.raw(src["id"])
    if not os.path.exists(os.path.join(d, "list.json")):
        raise SystemExit(f"source {src['id']!r}: {paths.rel(os.path.join(d, 'list.json'))} is missing (the fetch stage)")
    ab = os.path.join(d, "abstracts.json")
    for r in parse_area.conference_rows(_json(os.path.join(d, "list.json")), src["site"],
                                        _json(ab) if os.path.exists(ab) else None, src.get("drop_events") or ()):
        if src.get("need_text", True) and len(r["text"]) < 200:
            continue
        yield {"id": r["id"], "title": r["title"], "text": r["text"], "url": r["url"],
               "date": str(src["date"]) if src.get("date") else r["date"], "label": src.get("label", src["id"])}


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
                yield {**{x: r[x] for x in ("title", "url", "date")}, "text": r["text"][:int(src.get("max_text", 1500))],
                       "id": f"{slug(fd['name'])}-{hashlib.sha256(k.encode()).hexdigest()[:10]}", "label": fd["name"]}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


ADAPTERS = {"frozen_jsonl": frozen_jsonl, "hn": hn, "ml_conference": ml_conference, "journals": journals, "feed": feed}
FETCHED = ("hn", "ml_conference", "journals", "feed")   # kinds the fetch stage fetches


def records(src):
    kind = src.get("kind")
    if kind not in ADAPTERS:
        raise SystemExit(f"source {src['id']!r}: no adapter for kind {kind!r} (adapters.py has {sorted(ADAPTERS)})")
    return ADAPTERS[kind](src)
