"""Corpus-wide numbers for the chosen rule, from corpus/podcast-segments.json and corpus/map.json.

  .venv/bin/python -I research/podcast-segments/corpus_stats.py   -> research/podcast-segments/corpus-stats.json
"""
import collections, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts", "corpus"))
import paths  # noqa: E402

d = json.load(open(paths.out("podcast-segments.json")))
mp = json.load(open(paths.out("map.json")))
parent = {c["id"]: c["parent"] for c in mp["clusters"] if c["level"] == "cluster"}
names = json.load(open(os.path.join(paths.LABELS, "names-map.json")))
items = {json.loads(l)["id"]: json.loads(l) for l in open(paths.out("items.jsonl"))}
out = collections.Counter()
by_show = collections.defaultdict(collections.Counter)
thr = {t: 0 for t in (0.10, 0.15, 0.20, 0.25, 0.33)}
dot_share = []
for i, e in d["episodes"].items():
    w = collections.Counter()
    for s in e["segments"]:
        if s["cluster"] is not None:
            w[s["cluster"]] += (s["end"] - s["start"]) if s["from"] == "chapter" and s["end"] else 1.0
    tot = sum(w.values())
    sh = {c: x / tot for c, x in w.items()}
    rs = collections.Counter()
    for c, x in sh.items():
        rs[parent[c]] += x
    dot = e["dot_cluster"]
    src = items[i]["source"]
    out["episodes with segments"] += 1
    out["dot cluster holds none of its labelled time"] += dot not in sh
    out["dot cluster is its largest cluster"] += dot == max(sh, key=sh.get)
    out["2+ clusters at 15%+ of time"] += sum(1 for x in sh.values() if x >= 0.15) >= 2
    out["2+ regions at 15%+ of time"] += sum(1 for x in rs.values() if x >= 0.15) >= 2
    out["dot region holds under half its time"] += rs.get(parent[dot], 0) < 0.5
    by_show[src]["episodes with segments"] += 1
    by_show[src]["also-listed"] += bool(e["also"])
    by_show[src]["also entries"] += len(e["also"])
    by_show[src]["dot cluster holds none of its time"] += dot not in sh
    for t in thr:
        thr[t] += sum(1 for c, x in sh.items() if x >= t and c != dot)
    dot_share.append(sh.get(dot, 0))
dot_share.sort()
gain = sorted(((len(v), k) for k, v in d["clusters"].items()), reverse=True)
res = {"totals": dict(out), "by_show": {k: dict(v) for k, v in by_show.items()},
       "also_entries_by_threshold": {str(k): v for k, v in thr.items()},
       "dot_share_median": round(dot_share[len(dot_share) // 2], 3),
       "dot_share_quartiles": [round(dot_share[len(dot_share) // 4], 3), round(dot_share[3 * len(dot_share) // 4], 3)],
       "clusters_with_also": len(d["clusters"]),
       "top_clusters_by_also": [[int(k), names["clusters"][k]["name"], n, next(c["n"] for c in mp["clusters"] if c["level"] == "cluster" and c["id"] == int(k))] for n, k in gain[:10]],
       "meta": d["meta"]}
json.dump(res, open(os.path.join(ROOT, "research", "podcast-segments", "corpus-stats.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "meta"}, indent=1))
