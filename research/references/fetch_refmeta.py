"""Step 2: who the cited works are. Titles, years, sources and author institutions (OpenAlex types an institution as
company, education and so on) for: the 400 most cited works, the 8 most distinctive per region, and 1,000 random
reference instances. Also the arXiv papers that Hacker News stories link to (are they cited by corpus papers?).

Plan: about 1,500 distinct ids / 50 = 30 calls, plus 3 calls for 124 arXiv DOIs. Same route and gap as step 1."""
import collections, json, re
from common import *

T = json.load(open(os.path.join(OUT, "top_refs.json")))
ids = [x["oa"] for x in T["top"]] + [x["oa"] for r in T["per_region"].values() for x in r["refs"]] + T["random_instances"]
ids = list(dict.fromkeys(ids))
SEL = "id,doi,title,publication_year,type,cited_by_count,primary_location,authorships"
res = oa_works_by_id(ids, SEL, "oa-refmeta")
meta = {}
for w in res:
    inst = [(i.get("display_name"), i.get("type")) for a in (w.get("authorships") or []) for i in (a.get("institutions") or [])]
    src = ((w.get("primary_location") or {}).get("source") or {})
    meta[w["id"].rsplit("/", 1)[-1]] = dict(title=w.get("title"), year=w.get("publication_year"), type=w.get("type"), doi=w.get("doi"),
                                            source=src.get("display_name"), cited_by=w.get("cited_by_count"),
                                            first_author=((w.get("authorships") or [{}])[0].get("author") or {}).get("display_name"),
                                            companies=sorted({n for n, t in inst if t == "company"}), n_inst=len(inst))
json.dump(meta, open(os.path.join(OUT, "refmeta.json"), "w"), ensure_ascii=False)
print("asked", len(ids), "got", len(meta), flush=True)

# arXiv papers that Hacker News stories link to
hn = [it for it in items() if it["lens"] == "news"]
ax = {}
for it in hn:
    m = re.search(r"arxiv\.org/(?:abs|pdf|html)/([0-9]{4}\.[0-9]{4,5})", it.get("ext_url") or "")
    if m:
        ax.setdefault("10.48550/arxiv." + m.group(1), []).append(it["id"])
got = oa_works_by_doi(sorted(ax), "id,doi,title,publication_year,cited_by_count", "oa-hn-arxiv")
rows = []
for w in got:
    d = (w.get("doi") or "").replace("https://doi.org/", "").lower()
    rows.append(dict(oa=w["id"].rsplit("/", 1)[-1], doi=d, title=w.get("title"), hn=ax.get(d, []), cited_by=w.get("cited_by_count")))
json.dump(dict(asked=len(ax), rows=rows), open(os.path.join(OUT, "hn-arxiv-oa.json"), "w"), ensure_ascii=False)
print("HN-linked arXiv papers asked", len(ax), "found", len(rows))
