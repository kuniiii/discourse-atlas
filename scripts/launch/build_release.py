#!/usr/bin/env python3
"""Write the data release atlas-data-v1 (a draft; nothing is published).

  python3 scripts/launch/build_release.py [--atlas atlas-v4/atlas.v1.json] [--corpus corpus] [--out release/atlas-data-v1]

Reads the page contract atlas.v1.json (positions, groups, phrases per work, currents, names) and, from corpus/, the
items (keys, links, dates, signals, arXiv abstracts), map.json (neighbours), phrases.json (types, merges, counts per
half-year), phrase_map.json, counts.json and the raw fetch files (only their fetched_at dates). Writes CSV files, a
datapackage.json with the rights of every column, README.md, CREDITS.md, LICENCE.md, manifest.json (row
counts, sizes, sha256) and atlas-data-v1.zip. The field list is release_fields.py. Every number in the README is
counted here. Standard library only.
"""
import argparse, array, base64, csv, hashlib, io, json, os, pathlib, sys, zipfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from release_fields import RELEASE, RIGHTS, FILES, SIGNAL_RIGHTS, LEFT_OUT, LICENCE, MAKER, CONTACT, AFFILIATION  # noqa: E402

PERIODS = ["2025-H1", "2025-H2", "2026-H1", "2026-H2"]
ZIP_TIME = (2026, 12, 5, 0, 0, 0)      # fixed, so the zip's bytes depend only on its content


def sha(b):
    return hashlib.sha256(b).hexdigest()


def unpack(b64, code):
    a = array.array(code)
    a.frombytes(base64.b64decode(b64))
    if sys.byteorder != "little":
        a.byteswap()
    return a


def load(atlas_path, corpus):
    a = json.loads(pathlib.Path(atlas_path).read_text())
    assert a.get("version") == "atlas.v1", "not an atlas.v1 file"
    items = {}
    with open(corpus / "items.jsonl") as f:
        for line in f:
            r = json.loads(line)
            items[r["id"]] = r
    src = {
        "map": json.loads((corpus / "map.json").read_text()),
        "phrases": json.loads((corpus / "phrases.json").read_text()),
        "phrase_map": json.loads((corpus / "phrase_map.json").read_text()),
        "counts": json.loads((corpus / "counts.json").read_text()),
    }
    return a, items, src


def fetch_dates(corpus):
    """Day each signal was read: HN story id -> fetched_at day, DOI -> fetched_at day (venue files). UIST came from a
    Semantic Scholar file with no fetched_at, so its cites get no date."""
    hn, doi = {}, {}
    for p in sorted((corpus / "raw" / "hn").glob("*.json")):
        d = json.loads(p.read_text())
        day = (d.get("fetched_at") or "")[:10]
        for s in d.get("stories", []):
            k = str(s.get("objectID"))
            if day and day > hn.get(k, ""):
                hn[k] = day
    for p in sorted((corpus / "raw" / "venues").glob("*.json")):
        d = json.loads(p.read_text())
        day = (d.get("fetched_at") or "")[:10]
        for s in d.get("papers", []):
            if s.get("doi") and day:
                doi[s["doi"].lower()] = max(day, doi.get(s["doi"].lower(), ""))
    return hn, doi


def stream_of(it):
    if it["lens"] == "research":
        return "venue" if it.get("track") == "main" else "arxiv"
    return it["lens"]


def cell(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, tuple)):
        return " | ".join(str(x) for x in v)
    return v


def build(atlas_path, corpus, out):
    a, items, src = load(atlas_path, corpus)
    A = a["items"]
    N = len(A["id"])
    lenses = a["lenses"]
    meta = a["meta"]
    assert N == meta["total"], (N, meta["total"])
    hn_day, doi_day = fetch_dates(corpus)
    rows = {name: [] for name in FILES}

    # works and signals, in the page's order
    region_of = {c["id"]: c["region"] for c in a["clusters"]}
    for k in range(N):
        wid = A["id"][k]
        it = items[wid]
        assert lenses[A["l"][k]] == it["lens"], wid
        cl = A["c"][k]
        twin = it.get("twin") or it.get("twin_of")
        rows["works.csv"].append({
            "id": wid, "key": it["key"], "lens": it["lens"], "stream": stream_of(it), "source": it["source"],
            "month": it["month"], "date": it.get("date") or it["month"], "title": it["title"], "url": it["url"],
            "ext_url": it.get("ext_url"), "twin": twin,
            "yc_batch": it.get("batch"), "yc_status": it.get("status"), "yc_tags": it.get("tags"),
            "x": round(A["x"][k] / 10000, 4), "y": round(A["y"][k] / 10000, 4),
            "region": region_of[cl], "cluster": cl, "in_fit": bool(it.get("in_fit")),
            "pool_weight": round(float(it.get("pool_weight") or 0), 4), "ai": bool(it.get("ai")),
            "ai_by": it.get("ai_by"), "ai_why": it.get("ai_why") or None,
        })
        if it["lens"] == "news" and it.get("hn_points") is not None:
            rows["signals.csv"].append({"id": wid, "key": it["key"], "signal": "hn_points", "value": int(it["hn_points"]),
                                        "as_of": hn_day.get(it["key"].split(":", 1)[1], "")})
        if it["lens"] == "research" and it.get("track") == "main" and it.get("cites") is not None:
            rows["signals.csv"].append({"id": wid, "key": it["key"], "signal": "cites", "value": int(it["cites"]),
                                        "as_of": doi_day.get(it["key"].split(":", 1)[1].lower(), "")})
        if it["lens"] == "research" and it.get("track") == "preprint":
            rows["arxiv_abstracts.csv"].append({"id": wid, "arxiv_id": it["key"].split(":", 1)[1],
                                                "abstract": " ".join((it.get("text") or "").split())})

    # phrases per work, decoded from the page's packed arrays
    vocab = a["vocab"]
    off = unpack(a["ph"]["off"], "I")
    flat = unpack(a["ph"]["flat"], "H")
    assert len(off) == N + 1 and off[-1] == len(flat)
    works_with = [0] * len(vocab)
    for k in range(N):
        for v in flat[off[k]:off[k + 1]]:
            rows["work_phrases.csv"].append({"id": A["id"][k], "phrase": vocab[v][0]})
            works_with[v] += 1
    ph_items = sum(1 for k in range(N) if off[k + 1] > off[k])

    ph_by_key = {p["key"]: p for p in src["phrases"]["phrases"]}
    types = {}
    for key, display, t in vocab:
        p = ph_by_key[key]
        types.setdefault(t, p["type"])
        assert types[t] == p["type"], (key, t, p["type"])
    for v, (key, display, t) in enumerate(vocab):
        p = ph_by_key[key]
        rows["phrases.csv"].append({"phrase": key, "display": display, "type": types[t], "head_parent": p.get("head_parent"),
                                    "mod_parent": p.get("mod_parent"), "works": works_with[v]})
        bp = p.get("by_period") or {}
        for lens in lenses:
            for per in PERIODS:
                n = bp.get(f"{lens}|{per}", 0)
                if n:
                    rows["phrase_counts.csv"].append({"phrase": key, "lens": lens, "period": per, "works": n})
    for p in src["phrase_map"]["phrases"]:
        rows["phrase_positions.csv"].append({"phrase": p["key"], "x": p["x"], "y": p["y"]})

    # groups
    for level, gs in (("region", a["regions"]), ("cluster", a["clusters"])):
        for g in gs:
            r = {"level": level, "id": g["id"], "code": g.get("code"), "parent": g.get("region") if level == "cluster" else None,
                 "n": g["n"], "works": g.get("works"), "label_by_code": g.get("label"),
                 "name_by_model": g.get("name"), "line_by_model": g.get("line")}
            r.update({lens: g["lens"][i] for i, lens in enumerate(lenses)})
            rows["groups.csv"].append(r)

    # currents
    for c in a["currents"]:
        rows["currents.csv"].append({"id": c["id"], "works": c["n"], "stability": c["stability"], "label_by_code": c["label"],
                                     "name_by_model": c.get("name"), "line_by_model": c.get("line")})
        core = set(c["core"])
        for v in c["phrases"]:
            rows["current_phrases.csv"].append({"current": c["id"], "phrase": vocab[v][0], "core": v in core})

    # neighbours
    for mi in src["map"]["items"]:
        for r, nb in enumerate(mi.get("nn", []), 1):
            rows["neighbours.csv"].append({"id": mi["id"], "rank": r, "neighbour": nb})

    # counts
    for key, v in sorted(src["counts"]["rows"].items()):
        rows["counts.csv"].append({"row": key, "works": v.get("n"), "ai": v.get("ai"), "y2025": v.get("2025", 0),
                                   "y2026": v.get("2026", 0)})

    # the release agrees with the page
    checks = {
        "works = atlas total": (len(rows["works.csv"]), meta["total"]),
        "work-phrase links = atlas ph_links": (len(rows["work_phrases.csv"]), meta["ph_links"]),
        "works with a phrase = atlas ph_items": (ph_items, meta["ph_items"]),
        "phrases = atlas vocab": (len(rows["phrases.csv"]), len(vocab)),
        "groups = regions + clusters": (len(rows["groups.csv"]), len(a["regions"]) + len(a["clusters"])),
        "currents = atlas currents": (len(rows["currents.csv"]), len(a["currents"])),
        "twins = atlas twins": (sum(1 for r in rows["works.csv"] if r["twin"]) // 2, meta["twins_n"]),
        "neighbour rows = 8 per work": (len(rows["neighbours.csv"]), 8 * N),
        "arXiv abstracts = arXiv works": (len(rows["arxiv_abstracts.csv"]), sum(1 for r in rows["works.csv"] if r["stream"] == "arxiv")),
        "work ids unique": (len({r["id"] for r in rows["works.csv"]}), N),
        "keys unique": (len({r["key"] for r in rows["works.csv"]}), N),
    }
    bad = {k: v for k, v in checks.items() if v[0] != v[1]}
    assert not bad, f"release disagrees with the page: {bad}"

    out.mkdir(parents=True, exist_ok=True)
    blobs = {}
    for name, (_, cols) in FILES.items():
        names = [c[0] for c in cols]
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=names, lineterminator="\n")
        w.writeheader()
        for r in rows[name]:
            assert set(r) == set(names), (name, set(r) ^ set(names))
            w.writerow({k: cell(v) for k, v in r.items()})
        blobs[name] = buf.getvalue().encode()

    sources = source_table(rows, items)
    blobs["datapackage.json"] = (json.dumps(datapackage(sources), indent=1, ensure_ascii=False) + "\n").encode()
    blobs["README.md"] = readme(rows, sources, meta, a).encode()
    blobs["CREDITS.md"] = credits(sources).encode()
    blobs["LICENCE.md"] = licence().encode()
    for name, b in blobs.items():
        (out / name).write_bytes(b)

    files = {name: {"bytes": len(b), "sha256": sha(b), "rows": len(rows[name]) if name in rows else None}
             for name, b in blobs.items()}
    zpath = out / f"{RELEASE}.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(blobs):
            zi = zipfile.ZipInfo(f"{RELEASE}/{name}", ZIP_TIME)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, blobs[name])
    manifest = {
        "release": RELEASE, "made_by": "scripts/launch/build_release.py",
        "inputs": {"atlas.v1.json": sha(pathlib.Path(atlas_path).read_bytes()), "atlas_made": a.get("made"),
                   "items.jsonl": sha((corpus / "items.jsonl").read_bytes())},
        "checks": {k: {"release": v[0], "page": v[1]} for k, v in checks.items()},
        "files": files, "zip": {"bytes": zpath.stat().st_size, "sha256": sha(zpath.read_bytes())},
        "sources": sources,
        "signals": {s: sum(1 for r in rows["signals.csv"] if r["signal"] == s) for s in SIGNAL_RIGHTS},
        "signals_undated": {s: sum(1 for r in rows["signals.csv"] if r["signal"] == s and not r["as_of"]) for s in SIGNAL_RIGHTS},
        "left_out": LEFT_OUT,
        "map": {"model": meta.get("model"), "text": src["map"]["meta"].get("text"), "layout": meta.get("layout"),
                "clusters": meta.get("clusters"), "stranded_moved": (meta.get("stranded") or {}).get("moved")},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n")
    return manifest


def source_table(rows, items):
    """Works per source, with the as-of range of their fetch, counted from the rows."""
    by = {}
    for r in rows["works.csv"]:
        key = (r["stream"], r["source"])
        by.setdefault(key, 0)
        by[key] += 1
    out = []
    for (stream, source), n in sorted(by.items(), key=lambda kv: (kv[0][0], -kv[1])):
        out.append({"stream": stream, "source": source, "works": n})
    return out


def datapackage(sources):
    res = []
    for name, (what, cols) in FILES.items():
        fields = []
        for col, typ, rights, desc in cols:
            f = {"name": col, "type": typ, "description": desc, "rights": rights}
            if name == "signals.csv" and col == "value":
                f["rights"] = "per row: " + ", ".join(f"{k} -> {v}" for k, v in SIGNAL_RIGHTS.items())
            fields.append(f)
        res.append({"name": name[:-4].replace("_", "-"), "path": name, "format": "csv", "mediatype": "text/csv",
                    "encoding": "utf-8", "description": f"One row is {what}.", "schema": {"fields": fields}})
    return {
        "name": RELEASE, "title": "Discourse Atlas: data, version 1", "version": "1.0.0-draft",
        "licenses": [{"name": LICENCE["data"]["id"], "path": LICENCE["data"]["url"], "title": LICENCE["data"]["name"],
                      "scope": "what this project made (rights classes project and project-model); other fields keep their own rights"}],
        "rights": RIGHTS,
        "sources": [{"title": s["source"], "stream": s["stream"], "works": s["works"]} for s in sources],
        "left_out": LEFT_OUT,
        "resources": res,
    }


def fmt(n):
    return f"{n:,}"


def readme(rows, sources, meta, a):
    W = rows["works.csv"]
    per_stream = {}
    for r in W:
        per_stream[r["stream"]] = per_stream.get(r["stream"], 0) + 1
    months = sorted({r["month"] for r in W})
    lines = [
        f"# {RELEASE}: the data behind the Discourse Atlas",
        "",
        f"Draft. Not released yet. Licence: {LICENCE['data']['name']} for what this project made (LICENCE.md); "
        "third-party fields keep their own rights.",
        "",
        f"{fmt(len(W))} works from {months[0]} to {months[-1]}: "
        + ", ".join(f"{fmt(per_stream[s])} {lab}" for s, lab in (
            ("talks", "talks"), ("venue", "venue papers"), ("arxiv", "arXiv preprints"), ("news", "Hacker News stories"),
            ("yc", "YC companies"), ("podcasts", "podcast episodes")) if s in per_stream) + ".",
        "",
        "A work is a dot on the map. Near means similar text. The axes mean nothing. "
        f"Regions ({len(a['regions'])}) and clusters ({len(a['clusters'])}) were found by code; their names were written by a model "
        "and the columns that hold them end in `_by_model`.",
        "",
        "## Files",
        "",
        "| File | Rows | One row is |",
        "| --- | ---: | --- |",
    ]
    for name, (what, _) in FILES.items():
        lines.append(f"| `{name}` | {fmt(len(rows[name]))} | {what} |")
    lines += ["", "Every column, its type and whose rights it carries: `datapackage.json` (field `rights`, classes below).", "",
              "## Rights classes", ""]
    for k, v in RIGHTS.items():
        lines.append(f"- `{k}`: {v}")
    lines += ["", "## Left out, and why", ""]
    for k, v in LEFT_OUT.items():
        lines.append(f"- `{k}`: {v}")
    lines += ["", "## How the map was made", "",
              f"- Embeddings: {meta.get('model')} on each work's text, centred per source ({meta.get('transform')}).",
              f"- Layout: {meta.get('layout')}.",
              f"- Groups: {meta.get('clusters')}.",
              f"- Fitted on {fmt(meta.get('fit_n'))} works (arXiv and HN capped at {fmt(meta.get('cap'))} each); the rest placed onto the fit.",
              f"- {fmt((meta.get('stranded') or {}).get('moved', 0))} works the layout put far from their text neighbours were moved to them (rule in the method page).",
              "- The text that placed the works (abstracts, descriptions, linked pages, comments) is not in this release. "
              "Positions can be checked against it, not rebuilt from it: the code fetches it again under each source's terms.",
              "", "## Ids", "",
              "`id` holds within this release only. Join across releases on `key`.", ""]
    return "\n".join(lines)


def credits(sources):
    n = {}
    for s in sources:
        n[s["stream"]] = n.get(s["stream"], 0) + s["works"]
    shows = [s["source"] for s in sources if s["stream"] == "podcasts"]
    return "\n".join([
        "# Credits", "",
        "The atlas is built on other people's work. Each title links to its source.", "",
        f"- **arXiv** ({fmt(n.get('arxiv', 0))} preprints): Thank you to arXiv for use of its open access interoperability. "
        "arXiv metadata, CC0. Not endorsed by arXiv.",
        f"- **Crossref** ({fmt(n.get('venue', 0))} venue papers): bibliographic metadata from Crossref (crossref.org).",
        "- **Semantic Scholar**: citation counts from Semantic Scholar (semanticscholar.org). Their data, their terms.",
        f"- **Hacker News** ({fmt(n.get('news', 0))} stories): stories and points from Hacker News (news.ycombinator.com), via its "
        "public API and Algolia's HN Search. Not affiliated with Y Combinator.",
        f"- **Y Combinator** ({fmt(n.get('yc', 0))} companies): companies from the Y Combinator company directory "
        "(ycombinator.com/companies), via the yc-oss mirror. Not affiliated with Y Combinator.",
        f"- **Talks** ({fmt(n.get('talks', 0))}): talks by AI Engineer, Figma (Config) and Hatch, on YouTube; each title links "
        "to its video. Descriptions belong to the channels.",
        f"- **Podcasts** ({fmt(n.get('podcasts', 0))} episodes): " + ", ".join(shows) + "; each title links to its episode. "
        "Notes belong to the shows.",
        "- **Models**: embeddings by EmbeddingGemma (google/embeddinggemma-300m, Gemma Terms of Use; Google claims no rights "
        "in outputs). About-AI flag: Jev 1.14.0 by TypeSafe, a model. Group and current names, phrase types: Claude by "
        "Anthropic, a model.",
        f"- **Maker**: {MAKER} Corrections and takedowns: {CONTACT}. {AFFILIATION}", "",
    ])


def licence():
    d = LICENCE["data"]
    return "\n".join([
        f"# Licence: {d['name']} ({d['id']})", "",
        f"What this project made (rights classes `project` and `project-model` in datapackage.json) is licensed under "
        f"{d['name']}: {d['url']}", "",
        d["plain"], "",
        "Third-party fields keep their own rights: titles belong to their owners, Semantic Scholar's citation counts are "
        "under Semantic Scholar's terms, and arXiv metadata is CC0. datapackage.json names the rights of every column.", "",
        f"Credit: Discourse Atlas ({RELEASE}). {MAKER} {AFFILIATION}", ""])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--atlas", default=str(ROOT / "atlas-v4" / "atlas.v1.json"))
    ap.add_argument("--corpus", default=os.environ.get("ATLAS_CORPUS", str(ROOT / "corpus")))
    ap.add_argument("--out", default=str(ROOT / "release" / RELEASE))
    args = ap.parse_args()
    m = build(args.atlas, pathlib.Path(args.corpus), pathlib.Path(args.out))
    for name, f in m["files"].items():
        print(f"{name:24} {f['rows'] if f['rows'] is not None else '':>8} rows {f['bytes'] / 1e6:7.2f} MB")
    print(f"zip {m['zip']['bytes'] / 1e6:.2f} MB; checks: {len(m['checks'])} agree with the page")


if __name__ == "__main__":
    main()
