"""Counts for corpus/README.md, computed from corpus/items.jsonl. Writes corpus/counts.json."""
import json, os, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preflight import need  # noqa: E402
import paths  # noqa: E402  the area's output folder (corpus/ for ai-discourse)
need("counts.py", [(paths.out_rel("items.jsonl"), "make corpus")])
items = [json.loads(l) for l in open(paths.out("items.jsonl"))]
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
# how many talks and episodes carry text beyond their title, per source (a build without the YouTube cache shows here)
spoken = collections.defaultdict(collections.Counter)
for r in items:
    if r["lens"] in ("talks", "podcasts"):
        spoken[f"{r['lens']}|{r.get('source_group')}"][r["text_kind"]] += 1
out["spoken_text"] = {k: dict(sorted(v.items())) for k, v in sorted(spoken.items())}
out["months"] = dict(sorted(collections.Counter(f"{r['lens']}|{r['month']}" for r in items).items()))
json.dump(out, open(paths.out("counts.json"), "w"), indent=1)
print("| Lens | Source | Track | Items | 2025 | 2026 | AI by code |")
print("| --- | --- | --- | ---: | ---: | ---: | ---: |")
for k, v in out["rows"].items():
    p = k.split("|") + [""]
    print(f"| {p[0]} | {p[1]} | {p[2]} | {v['n']:,} | {v.get('2025', 0):,} | {v.get('2026', 0):,} | {v['ai']:,} |")
print("total", out["total"], dict(out["lens"]))
