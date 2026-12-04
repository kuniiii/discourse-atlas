"""Step 1: OpenAlex records (id, references) for the research lens, by DOI, 50 DOIs per call.

Plan written before the run (polite-fetch rule for jobs over 100 requests), 3 Dec 2026:
  venue papers   2,867 DOIs  ->  58 calls
  arXiv sample     600 DOIs  ->  12 calls   (python3 fetch_openalex.py sample)
  arXiv rest     5,759 DOIs  -> 116 calls   (python3 fetch_openalex.py all; only if the sample shows references exist)
  route: OpenAlex /works list with an OR filter on doi (its batch route), keyless, no mailto.
  gap: polite's default for an unlisted host, 2 s, one at a time -> about 6 minutes in all.
  cost: OpenAlex bills a list call at $0.0001 against a free keyless budget of $0.10 a day per IP -> under $0.02, free.
"""
import json, os, random, sys
from common import *

SEL = "id,doi,title,publication_year,publication_date,type,cited_by_count,referenced_works_count,referenced_works"
mode = sys.argv[1] if len(sys.argv) > 1 else "sample"
its = items()
venue = [it for it in its if it.get("source_kind") == "venue paper"]
pre = [it for it in its if it.get("source_kind") == "preprint"]
random.seed(20261203)
sample = random.sample(pre, 600)
todo = [("oa-venue", venue), ("oa-arxiv", sample if mode == "sample" else sample + [p for p in pre if p not in sample])]
os.makedirs(OUT, exist_ok=True)
for tag, group in todo:
    dois = [doi_of(it) for it in group]
    res = oa_works_by_doi(dois, SEL, tag)
    by = {}
    for w in res:
        d = (w.get("doi") or "").replace("https://doi.org/", "").lower()
        by[d] = w
    rows = []
    for it, d in zip(group, dois):
        w = by.get(d)
        rows.append({"id": it["id"], "doi": d, "oa": w["id"].rsplit("/", 1)[-1] if w else None,
                     "oa_type": w.get("type") if w else None, "oa_cited_by": w.get("cited_by_count") if w else None,
                     "refs": [r.rsplit("/", 1)[-1] for r in (w.get("referenced_works") or [])] if w else None})
    name = os.path.join(OUT, f"{tag}{'-sample' if (tag == 'oa-arxiv' and mode == 'sample') else ''}.json")
    json.dump(rows, open(name, "w"))
    found = [r for r in rows if r["oa"]]
    withrefs = [r for r in found if r["refs"]]
    print(tag, "asked", len(rows), "found", len(found), "with references", len(withrefs), "->", name, flush=True)
