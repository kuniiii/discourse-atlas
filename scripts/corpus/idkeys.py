"""Guard for the label and side files that are still keyed by positional item id.

Positional ids (R12, H40, ...) are given in build order and can move when the corpus is rebuilt from a new fetch; the
stable `key` (arxiv:ID, doi:DOI, hn:ID, yt:VIDEO, yc:SLUG, rss:SHOW#GUID; pipeline/DESIGN.md section 2) does not.
Several committed files still use ids: labels/jev-about-ai.json, jev-labels.json, names-members.json,
candidates_merged.json, and research/talk-abstracts/abstracts.jsonl. labels/id-keys.json records, for every id they
use, the key that id meant when they were made (null: the item had no key, or has left the corpus).

Readers call check() on the ids they use: when an id now names another item, the build stops instead of silently
giving one item another item's label. Scripts that write new id-keyed answers call add() for the new ids. Moving the
files themselves to `key` is the later re-key step (DESIGN.md section 7); this map is its translation table.

  .venv/bin/python scripts/corpus/idkeys.py make DROPPED.jsonl...   write id-keys.json (once; refuses to overwrite)
  .venv/bin/python scripts/corpus/idkeys.py check                    check every id-keyed file against corpus/items.jsonl
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402  the area: areas/<name>/ (--area or DAP_AREA; default ai-discourse)
LABELS = paths.LABELS
PATH = os.path.join(LABELS, "id-keys.json")
_M = None


def load():
    global _M
    if _M is None:
        if not os.path.exists(PATH):
            raise SystemExit(f"{PATH} is missing: it ties the id-keyed label files to their items (idkeys.py make)")
        _M = json.load(open(PATH))["ids"]
    return _M


def check(pairs, what):
    """pairs: (id, key it names now; None when the item has left the corpus). Stops the run when an id is unknown or
    now names another item. An id whose item has left names nothing, so it cannot give its label to another item: it
    is not a stop (a source dropped from area.yaml, such as How I AI on 5 Dec 2026); readers skip ids not in the corpus."""
    M, bad = load(), []
    for i, k in pairs:
        if i not in M:
            bad.append(f"{i}: not in id-keys.json")
        elif M[i] != k and k is not None:
            bad.append(f"{i}: was {M[i]}, now {k}")
    if bad:
        raise SystemExit(f"{what}: {len(bad)} item ids no longer name the item their label was made for, e.g. "
                         + "; ".join(bad[:5]) + ". The corpus ids moved: re-key the labels by `key` before building.")


def add(pairs):
    """Record new ids (for labels just written). An id that is known already must keep its key."""
    M = load()
    check([(i, k) for i, k in pairs if i in M], "idkeys.add")
    new = {i: k for i, k in pairs if i not in M}
    if new:
        M.update(new)
        save(M)
    return len(new)


def save(M, made=None):
    doc = json.load(open(PATH)) if os.path.exists(PATH) else {}
    out = {"made": made or doc.get("made"), "ids": dict(sorted(M.items(), key=lambda x: (x[0][:1], int("0" + "".join(c for c in x[0] if c.isdigit())), x[0])))}
    with open(PATH, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=0)
        f.write("\n")


def _items():
    return {r["id"]: r for r in map(json.loads, open(os.path.join(ROOT, "corpus", "items.jsonl")))}


def _used():
    """Every id the id-keyed files use, by file."""
    L = lambda n: json.load(open(os.path.join(LABELS, n)))
    used = {"jev-about-ai.json": set(L("jev-about-ai.json")["answers"]),
            "jev-labels.json": set(L("jev-labels.json")["answers"]),
            "names-members.json": {i for g, v in L("names-members.json")["groups"].items() if not g.startswith("current") for i in v},
            "candidates_merged.json": {i for c in L("candidates_merged.json") for i in c["ids"]}}
    ab = os.path.join(ROOT, "research", "talk-abstracts", "abstracts.jsonl")
    if os.path.exists(ab):
        used["talk-abstracts/abstracts.jsonl"] = {json.loads(l)["id"] for l in open(ab)}
    return used


def make(dropped_paths):
    if os.path.exists(PATH):
        raise SystemExit(f"{PATH} exists; it is written once (new ids are added by the scripts that label them)")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from build_corpus import item_key
    M = {}
    for p in dropped_paths:   # full rows build_corpus dropped (they are looked up by id too); history rows go by source_key
        for r in map(json.loads, open(p)):
            if not r.get("source_key"):
                M.setdefault(r["id"], item_key(r))
    for i, r in _items().items():
        M[i] = r["key"]
    for name, ids in _used().items():
        for i in ids:
            M.setdefault(i, None)   # used by a label, but the item has left the corpus: no later item may take its label
    save(M, made="scripts/corpus/idkeys.py make, 5 Dec 2026: the key each positional id named when the id-keyed label "
                  "files were made (null: no key, or no longer in the corpus)")
    print(f"id-keys.json: {len(M)} ids, {sum(v is None for v in M.values())} without a key")


def check_all():
    items = _items()
    for name, ids in _used().items():
        check([(i, items[i]["key"] if i in items else load().get(i)) for i in sorted(ids)], name)
        print(f"{name}: {len(ids)} ids, all name the items they were made for")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "make":
        make(sys.argv[2:])
    elif cmd == "check":
        check_all()
    else:
        print(__doc__)
