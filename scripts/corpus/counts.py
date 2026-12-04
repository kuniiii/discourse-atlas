"""Counts for corpus/README.md, computed from corpus/items.jsonl. Writes corpus/counts.json."""
import json, os, collections
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
out = {"total": len(items), "lens": collections.Counter(r["lens"] for r in items)}
rows = collections.defaultdict(lambda: collections.Counter())
for r in items:
    if r["lens"] == "research":
        k = f"research|{r['venue']}|{r['track']}"
    elif r["lens"] == "yc":
        k = f"yc|{r['batch']}"
    elif r["lens"] == "talks":
        k = f"talks|{r['source_label']}"
    elif r["lens"] == "podcasts":
        k = f"podcasts|{r['source_label']}"
    else:
        k = f"news|{r['source_group']}"
    rows[k]["n"] += 1; rows[k]["ai"] += r["ai"]; rows[k][r["date"][:4]] += 1
    if r["lens"] == "research":
        rows[k]["full_abstract"] += r["text_kind"] == "title and full abstract"
out["rows"] = {k: dict(v) for k, v in sorted(rows.items())}
out["months"] = dict(sorted(collections.Counter(f"{r['lens']}|{r['month']}" for r in items).items()))
json.dump(out, open(os.path.join(ROOT, "corpus", "counts.json"), "w"), indent=1)
print("| Lens | Source | Track | Items | 2025 | 2026 | AI by code |")
print("| --- | --- | --- | ---: | ---: | ---: | ---: |")
for k, v in out["rows"].items():
    p = k.split("|") + [""]
    print(f"| {p[0]} | {p[1]} | {p[2]} | {v['n']:,} | {v.get('2025', 0):,} | {v.get('2026', 0):,} | {v['ai']:,} |")
print("total", out["total"], dict(out["lens"]))
