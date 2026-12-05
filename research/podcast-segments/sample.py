"""Pick the test sample (seeded, by show) and write the blind brief a judge labels without seeing any method's output.

  .venv/bin/python -I research/podcast-segments/sample.py   -> research/podcast-segments/sample-ids.json; corpus/work/podcast-segments-judge-brief.md (local: show notes)
"""
import json, os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts", "corpus"))
import paths  # noqa: E402

PLAN = {"Latent Space": 2, "No Priors": 1, "Lenny's Podcast": 2, "The Pragmatic Engineer": 1, "Dive Club": 1,
        "Syntax": 1, "The a16z Show": 1}            # episodes with segments (chapters)
PLAN_NONE = {"Latent Space": 1, "The a16z Show": 1, "Design Better": 1}   # episodes with no chapters and no point list

items = [json.loads(l) for l in open(paths.out("items.jsonl"))]
segs = json.load(open(os.path.join(paths.out("work"), "podcast-segments.json")))
rnd = random.Random("podcast-segments 5 Dec 2026")
pick = []
for show, n in PLAN.items():
    pool = sorted(r["id"] for r in items if r["source"] == show and r["id"] in segs)
    pick += rnd.sample(pool, n)
for show, n in PLAN_NONE.items():
    pool = sorted(r["id"] for r in items if r["source"] == show and r["lens"] == "podcasts" and r["id"] not in segs)
    pick += rnd.sample(pool, n)
json.dump(pick, open(os.path.join(ROOT, "research", "podcast-segments", "sample-ids.json"), "w"))
names = json.load(open(os.path.join(paths.LABELS, "names-map.json")))
mp = json.load(open(paths.out("map.json")))
by = {r["id"]: r for r in items}
lines = ["# Clusters of the map (id: name, in region)", ""]
for c in mp["clusters"]:
    if c["level"] == "cluster":
        lines.append(f"- c{c['id']}: {names['clusters'][str(c['id'])]['name']} (region: {names['regions'][str(c['parent'])]['name']})")
lines += ["", "# Episodes", ""]
for i in pick:
    r = by[i]
    lines += [f"## {i}: {r['title']} ({r['source']}, {round((r.get('duration') or 0) / 60)} min)", "", "Notes: " + (r.get("text") or "")[:700], ""]
    if i in segs:
        lines += ["Segments:"] + [f"- s{s['n']}: {s['title']}" for s in segs[i]]
    lines.append("")
open(os.path.join(paths.out("work"), "podcast-segments-judge-brief.md"), "w").write("\n".join(lines))
print(pick)
