"""Can Semantic Scholar fill what OpenAlex misses? One batch call (the route the venue fetch already uses):
200 random arXiv preprints and all venue papers that OpenAlex did not return, asked for referenceCount only.
Plan: 1 request (345 ids at most; the batch limit is 500). Cached in cache/s2-gap/."""
import json, random, sys
from common import *
sys.path.insert(0, os.path.expanduser("~/dotclaude/skills/polite-fetch/scripts"))
import polite
its = {it["id"]: it for it in items()}
ven = json.load(open(os.path.join(OUT, "oa-venue.json"))); arx = json.load(open(os.path.join(OUT, "oa-arxiv.json")))
found = {r["id"] for r in ven + arx if r.get("oa")}
miss_v = [it for it in its.values() if it["lens"] == "research" and it.get("source_kind") == "venue paper" and it["id"] not in found]
miss_a = [it for it in its.values() if it["lens"] == "research" and it.get("source_kind") != "venue paper" and not it.get("twin_of") and it["id"] not in found and doi_of(it)]
random.seed(20261203)
samp = random.sample(miss_a, 200)
ids = [("DOI:" + doi_of(it), it) for it in miss_v] + [("ARXIV:" + doi_of(it).split("arxiv.")[1], it) for it in samp]
print("asking", len(ids), "venue", len(miss_v), "arXiv", len(samp), flush=True)
p = os.path.join(CACHE, "s2-gap", "batch.json"); os.makedirs(os.path.dirname(p), exist_ok=True)
if not os.path.exists(p):
    body = polite.get("https://api.semanticscholar.org/graph/v1/paper/batch?fields=referenceCount,externalIds", agent=AGENT,
                      data=json.dumps({"ids": [i for i, _ in ids]}).encode(), headers={"Content-Type": "application/json"}, timeout=90)
    open(p, "wb").write(body)
res = json.load(open(p))
def tally(rows):
    f = [r for r in rows if r]
    return dict(asked=len(rows), found=len(f), with_references=sum(1 for r in f if (r.get("referenceCount") or 0) > 0),
                with_10plus=sum(1 for r in f if (r.get("referenceCount") or 0) >= 10),
                median_refs=sorted((r.get("referenceCount") or 0) for r in f)[len(f) // 2] if f else None)
J = dict(venue_missing_from_openalex=tally(res[:len(miss_v)]), arxiv_missing_from_openalex_sample=tally(res[len(miss_v):]),
         by_venue={})
import collections
bv = collections.defaultdict(list)
for (i, it), r in zip(ids[:len(miss_v)], res):
    bv[(it.get("venue"), it["date"][:4])].append(r)
J["by_venue"] = {f"{k[0]} {k[1]}": tally(v) for k, v in bv.items()}
bq = collections.defaultdict(list)
for (i, it), r in zip(ids[len(miss_v):], res[len(miss_v):]):
    bq[it["date"][:4]].append(r)
J["arxiv_by_year"] = {k: tally(v) for k, v in sorted(bq.items())}
json.dump(J, open(os.path.join(OUT, "s2_gap_sample.json"), "w"), indent=1)
for k, v in J.items():
    print(k, v)
