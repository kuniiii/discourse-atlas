"""Examples for (a): where do the papers that cite one corpus paper sit (regions), and citations between corpus papers
that title meaning would not suggest. Reads the OpenAlex rows, the codebook answers and the title space. No fetch."""
import collections, hashlib, json, random
import numpy as np
from common import *
its = items(); by_id = {it["id"]: it for it in its}; pos = {it["id"]: k for k, it in enumerate(its)}
work = lambda i: by_id[i].get("twin_of") or i
rows = json.load(open(os.path.join(OUT, "oa-venue.json"))) + json.load(open(os.path.join(OUT, "oa-arxiv.json")))
OA2W = {}; REFS = {}
for r in rows:
    if r["oa"]:
        OA2W.setdefault(r["oa"], work(r["id"]))
for r in rows:
    if r["oa"] and r["refs"]:
        REFS.setdefault(work(r["id"]), set()).update(r["refs"])
E = sorted({(w, OA2W[x]) for w, v in REFS.items() for x in v if x in OA2W and OA2W[x] != w})
HEAD = {"talks": "Conference talk", "research": "Research paper", "news": "News item", "yc": "Y Combinator company", "podcasts": "Podcast episode"}
def cb_text(r):
    head = HEAD[r["lens"]]
    if r["lens"] == "research":
        head += f" ({r.get('venue')})"
    elif r["lens"] in ("news", "podcasts"):
        head += f" ({r.get('source_label')})"
    body = (r.get("one_liner") or "") + (". " if r.get("one_liner") else "") + (r.get("text") or "")
    s = f"{head}: {r['title']}" + (f"\n{body[:600]}" if body.strip() else "")
    pts = [p for p in (r.get("core_points") or []) if p][:5]
    if pts:
        s += "\nKey points: " + "; ".join(pts)
    return s
CB = json.load(open(os.path.join(ROOT, "research", "map-stability", "codebook", "v2", "out", "jev-v2c.json")))["answers"]
def region(i):
    p = CB.get(hashlib.sha1(cb_text(by_id[i]).encode()).hexdigest()[:16], {}).get("p")
    return max(p, key=p.get) if p else "?"
J = {}
indeg = collections.Counter(b for a, b in E)
# 1 the regions of the papers that cite the most cited corpus papers
J["spread"] = []
for b, c in indeg.most_common(8):
    rc = collections.Counter(region(a) for a, x in E if x == b)
    J["spread"].append(dict(id=b, title=by_id[b]["title"], region=region(b), cited_by=c, regions_of_citing=rc.most_common(6), n_regions=len(rc)))
    print(c, b, by_id[b]["title"][:70], "| own region:", region(b), "|", len(rc), "regions:", rc.most_common(5))
# 2 how many works have a 'cited from 3+ other regions' story
multi = 0
for b in indeg:
    rc = {region(a) for a, x in E if x == b} - {region(b)}
    multi += len(rc) >= 3
J["works_cited_from_3plus_other_regions"] = multi
print("works cited from 3+ other regions:", multi, "of", len(indeg))
# 3 citations title meaning does not suggest: other region, cited paper beyond rank 1000 of 8,316 by title meaning
T = np.load(os.path.join(ROOT, "corpus", "work", "emb-bge-base-en-v1.5-short-centred.npy")).astype(np.float32)
T /= np.linalg.norm(T, axis=1, keepdims=True)
works = sorted({work(it["id"]) for it in its if it["lens"] == "research"}); wi = {w: k for k, w in enumerate(works)}
Tw = T[[pos[w] for w in works]]
random.seed(3); ex = []
for a, b in random.sample(E, 400):
    s = Tw @ Tw[wi[a]]; rk = int((s > s[wi[b]]).sum())
    if rk > 1000 and region(a) != region(b):
        ex.append(dict(rank=rk, citing=a, citing_title=by_id[a]["title"], citing_region=region(a), cited=b, cited_title=by_id[b]["title"], cited_region=region(b)))
J["far_citations_sample"] = dict(sampled=400, far_and_other_region=len(ex), examples=ex[:25])
print("of 400 sampled in-corpus citations, far in title meaning and in another region:", len(ex))
for e in ex[:14]:
    print("   rank %5d | %s [%s] %s  ->  %s [%s] %s" % (e["rank"], e["citing"], e["citing_region"][:16], e["citing_title"][:60], e["cited"], e["cited_region"][:16], e["cited_title"][:60]))
json.dump(J, open(os.path.join(OUT, "examples_in_corpus.json"), "w"), ensure_ascii=False, indent=1)
