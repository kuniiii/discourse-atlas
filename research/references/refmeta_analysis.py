"""Who the cited works are (reads out/refmeta.json, out/top_refs.json, out/hn-arxiv-oa.json; no fetch).
1 the most cited works, by name; 2 age and company authorship of a random 1,000 reference instances;
3 company-authored works among the top 400; 4 what each region stands on; 5 Hacker News-linked arXiv papers
that corpus papers cite (a cross-lens link through a work outside the corpus)."""
import collections, json, re
from common import *
M = json.load(open(os.path.join(OUT, "refmeta.json")))
T = json.load(open(os.path.join(OUT, "top_refs.json")))
its = {it["id"]: it for it in items()}
rows = json.load(open(os.path.join(OUT, "oa-venue.json"))) + json.load(open(os.path.join(OUT, "oa-arxiv.json")))
refs = {r["id"]: set(x.rsplit("/", 1)[-1] for x in (r.get("refs") or [])) for r in rows if r.get("refs")}
J = {}
def short(c):
    return re.sub(r"\s*\(.*?\)", "", c)

# 1 top works
top = []
for x in T["top"][:40]:
    m = M.get(x["oa"], {})
    top.append(dict(cited_by_corpus_papers=x["cited_by"], title=m.get("title"), year=m.get("year"), companies=[short(c) for c in m.get("companies", [])]))
J["top40"] = top
print("most cited works (papers in the corpus citing it | year | title | company authors)")
for t in top[:30]:
    print("   %4d | %s | %s | %s" % (t["cited_by_corpus_papers"], t["year"], (t["title"] or "?")[:80], ", ".join(t["companies"][:3])))

# 2 random reference instances
R = [M[i] for i in T["random_instances"] if i in M]
def bucket(y):
    return "unknown" if not y else "to 2014" if y <= 2014 else "2015-19" if y <= 2019 else "2020-22" if y <= 2022 else "2023-24" if y <= 2024 else "2025-26"
yb = collections.Counter(bucket(m.get("year")) for m in R)
co = collections.Counter(short(c) for m in R for c in m.get("companies", []))
with_inst = [m for m in R if m.get("n_inst")]
J["random_instances"] = dict(n=len(T["random_instances"]), with_metadata=len(R), by_year={k: round(v / len(R), 3) for k, v in yb.items()},
                             with_any_institution=len(with_inst), with_company_author=sum(1 for m in R if m.get("companies")),
                             share_company_author_of_those_with_institutions=round(sum(1 for m in with_inst if m.get("companies")) / max(1, len(with_inst)), 3),
                             arxiv_as_source=sum(1 for m in R if "arxiv" in (m.get("source") or "").lower() or "arxiv" in (m.get("doi") or "")),
                             top_companies=co.most_common(15))
print("random reference instances:", {k: v for k, v in J["random_instances"].items()})

# 3 company-authored works in the top 400
t400 = [(x["cited_by"], M.get(x["oa"], {})) for x in T["top"]]
cw = [(n, m) for n, m in t400 if m.get("companies")]
cc = collections.Counter(); ce = collections.defaultdict(list)
for n, m in cw:
    for c in {short(c) for c in m["companies"]}:
        cc[c] += n; ce[c].append((n, m["title"], m["year"]))
J["top400"] = dict(with_metadata=sum(1 for n, m in t400 if m), company_authored=len(cw), share_of_top400_citations=round(sum(n for n, m in cw) / sum(n for n, m in t400), 3),
                   by_year={k: v for k, v in collections.Counter(bucket(m.get("year")) for n, m in t400 if m).items()},
                   by_company={c: dict(citations=v, works=len(ce[c]), examples=[(n, t[:70], y) for n, t, y in sorted(ce[c], reverse=True)[:3]]) for c, v in cc.most_common(12)})
print("top 400:", {k: v for k, v in J["top400"].items() if k != "by_company"})
for c, v in J["top400"]["by_company"].items():
    print("   ", c, v["citations"], v["works"], v["examples"][:2])

# 4 what each region stands on
J["per_region"] = {}
print("regions: the references that set each region apart (cited inside the region / in all)")
for reg, r in T["per_region"].items():
    l = [dict(title=(M.get(x["oa"], {}).get("title") or "?"), year=M.get(x["oa"], {}).get("year"), in_region=x["in_region"], in_all=x["in_all"]) for x in r["refs"]]
    J["per_region"][reg] = dict(papers=r["papers"], refs=l)
    print("   %s (%d papers): " % (reg, r["papers"]) + " ; ".join("%s (%s) %d/%d" % (x["title"][:50], x["year"], x["in_region"], x["in_all"]) for x in l[:4]))

# 5 Hacker News-linked arXiv papers cited by corpus papers
H = json.load(open(os.path.join(OUT, "hn-arxiv-oa.json")))
hn_title = {}
for it in its.values():
    if it["lens"] == "news" and "arxiv.org" in (it.get("ext_url") or ""):
        hn_title[it["id"]] = it
cit = collections.Counter()
for pid, s in refs.items():
    for r in H["rows"]:
        if r["oa"] in s:
            cit[r["oa"]] += 1
hrows = sorted(({**r, "corpus_papers_citing": cit[r["oa"]]} for r in H["rows"]), key=lambda r: -r["corpus_papers_citing"])
J["hn_arxiv"] = dict(hn_linked_arxiv_papers=H["asked"], found_in_openalex=len(H["rows"]), cited_by_a_corpus_paper=sum(1 for r in hrows if r["corpus_papers_citing"]),
                     cited_by_3plus=sum(1 for r in hrows if r["corpus_papers_citing"] >= 3), edges=sum(cit.values()),
                     top=[dict(title=r["title"], hn=r["hn"], corpus_papers_citing=r["corpus_papers_citing"]) for r in hrows[:15]])
print("HN-linked arXiv papers:", {k: v for k, v in J["hn_arxiv"].items() if k != "top"})
for r in hrows[:12]:
    print("    %3d | %s | %s" % (r["corpus_papers_citing"], (r["title"] or "")[:80], ",".join(r["hn"])))
json.dump(J, open(os.path.join(OUT, "refmeta_analysis.json"), "w"), ensure_ascii=False, indent=1)
