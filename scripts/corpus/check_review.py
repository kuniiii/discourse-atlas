"""Validate a phrase review file: python3 -I scripts/corpus/check_review.py K  (checks review-out-K.tsv against review-in-K.tsv)."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402  the area: areas/<name>/ (--area or DAP_AREA; default ai-discourse)
W = os.path.join(ROOT, "corpus", "work")
LABELS = paths.LABELS  # committed model and human answers (pipeline/DESIGN.md step 2)
TYPES = {"topic", "product", "org", "person", "method", "generic", "fragment"}
k = sys.argv[1]
keys_in = [l.split("\t")[0] for l in open(os.path.join(W, f"review-in-{k}.tsv")).read().splitlines()[1:]]
allk = set(open(os.path.join(W, "all-keys.txt")).read().split("\n"))
rows = [l.split("\t") for l in open(os.path.join(LABELS, f"review-out-{k}.tsv")).read().splitlines()[1:] if l.strip()]
errs = []
seen = {}
for r in rows:
    if len(r) < 3:
        errs.append(f"short row: {r}"); continue
    key, typ, merge = r[0], r[1], r[2]
    if key in seen: errs.append(f"duplicate: {key}")
    seen[key] = 1
    if typ not in TYPES: errs.append(f"bad type {typ!r} for {key}")
    if merge and merge not in allk: errs.append(f"merge target not a candidate: {key} -> {merge}")
    if merge == key: errs.append(f"merges into itself: {key}")
missing = [x for x in keys_in if x not in seen]
extra = [x for x in seen if x not in set(keys_in)]
print(f"{len(rows)} rows, {len(missing)} missing, {len(extra)} not in input, {len(errs)} errors")
for e in (errs + [f"missing: {m}" for m in missing[:20]] + [f"extra: {x}" for x in extra[:10]])[:40]:
    print(" ", e)
sys.exit(1 if errs or missing or extra else 0)
