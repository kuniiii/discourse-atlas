"""Source adapters (pipeline/DESIGN.md section 2): each turns one source entry of area.yaml into raw records with the
same fields, so the normalise stage needs no source names in code.

  frozen_jsonl   committed JSON lines in the area folder (`path`), one record per line; `fields` maps the item's
                 fields (id, title, text, date, url) to the file's; `label_from` names a field that gives each record
                 its source label (else the entry's `label`). Reads nothing from the network.

The real area's fetchers (fetch_*.py) are not adapters yet: build_corpus.py still builds its sources by name. An adapter
never imports a fetcher.
"""
import json, os

import paths

NEEDED = ("id", "title", "date", "url")


def frozen_jsonl(src):
    """Yield (record, raw) for every line of the source's file, with the fields the item needs."""
    path = os.path.join(paths.AREA, src["path"])
    if not os.path.exists(path):
        raise SystemExit(f"{paths.rel(path)} is missing: source {src['id']!r} reads it (area.yaml sources: path)")
    fields = src.get("fields") or {}
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        if not line.strip():
            continue
        raw = json.loads(line)
        rec = {k: raw.get(fields.get(k, k)) for k in ("id", "title", "text", "date", "url")}
        gone = [k for k in NEEDED if not rec.get(k)]
        if gone:
            raise SystemExit(f"{paths.rel(path)} line {n}: no {', '.join(gone)} (area.yaml sources.{src['id']}.fields)")
        rec["label"] = raw.get(src["label_from"]) if src.get("label_from") else src.get("label", src["id"])
        if not rec["label"]:
            raise SystemExit(f"{paths.rel(path)} line {n}: no {src['label_from']} for the source label")
        rec["fixture"] = bool(raw.get("fixture"))
        yield rec


ADAPTERS = {"frozen_jsonl": frozen_jsonl}


def records(src):
    kind = src.get("kind")
    if kind not in ADAPTERS:
        raise SystemExit(f"source {src['id']!r}: no adapter for kind {kind!r} (adapters.py has {sorted(ADAPTERS)})")
    return ADAPTERS[kind](src)
