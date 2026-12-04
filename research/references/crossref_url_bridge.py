"""Web pages in reference lists against the other lenses (Crossref sample, cache only, no fetch).
1 exact URL: a paper cites the very page a Hacker News story links to (launch posts, blog posts, arXiv pages).
2 YC: a paper cites a page on a YC company's own site.   Writes out/crossref_url_bridge.json."""
import collections, glob, json, re
from common import *
its = {it["id"]: it for it in items()}
KEEPQ = re.compile(r"youtube\.com/watch|openreview\.net|news\.ycombinator|play\.google\.com|apps\.apple\.com")
def nu(u):
    u = re.sub(r"[.,;)\]]+$", "", u.strip()); u = re.sub(r"^https?://(www\.)?", "", u.lower()); u = re.sub(r"#.*$", "", u)
    if not KEEPQ.search(u):
        u = re.sub(r"\?.*$", "", u)
    u = re.sub(r"arxiv\.org/(pdf|html)/", "arxiv.org/abs/", u); u = re.sub(r"(arxiv\.org/abs/[0-9.]+)v\d+$", r"\1", u)
    return u.rstrip("/")
def dom(u):
    m = re.search(r"https?://(?:www\.)?([^/\s:?#]+)", u or ""); return m.group(1).lower().rstrip(".") if m else None
hn = {}
for it in its.values():
    if it["lens"] == "news" and it.get("ext_url"):
        k = nu(it["ext_url"])
        if "/" in k:                       # a page, not a bare home page
            hn.setdefault(k, it)
ycd = {}
for it in its.values():
    if it["lens"] == "yc":
        d = dom(it.get("ext_url"))
        if d and not re.search(r"ycombinator|github\.com|linkedin|twitter|x\.com|notion\.site|google\.com|apple\.com", d):
            ycd.setdefault(d, it)
V = {r["doi"]: r["id"] for r in json.load(open(os.path.join(OUT, "oa-venue.json")))}
n = urls = 0; pairs = set(); ex = {}; yc_hits = []; kinds = collections.Counter()
for f in glob.glob(os.path.join(CACHE, "crossref", "*.json")):
    for w in json.load(open(f))["message"]["items"]:
        i = V.get(w["DOI"].lower())
        if not i or not w.get("reference"):
            continue
        n += 1
        for x in w["reference"]:
            if x.get("DOI"):
                continue
            for u in re.findall(r"https?://[^\s]+", x.get("unstructured") or ""):
                urls += 1
                k = nu(u); d = dom(u)
                if k in hn and (i, hn[k]["id"]) not in pairs:
                    pairs.add((i, hn[k]["id"]))
                    kinds["arXiv page" if "arxiv.org" in k else "company page" if re.search(r"openai|anthropic|claude|google|microsoft|perplexity|apple|meta\.|deepmind|github\.blog|cursor|figma", k) else "other"] += 1
                    ex[(i, hn[k]["id"])] = dict(paper=i, paper_title=its[i]["title"], hn=hn[k]["id"], hn_points=hn[k].get("hn_points"), hn_title=hn[k]["title"], url=k)
                for yd, yit in ycd.items():
                    if d and (d == yd or d.endswith("." + yd)):
                        yc_hits.append((i, yit["title"], u[:90]))
J = dict(papers=n, reference_urls=urls, paper_to_hn_story_links=len(pairs), papers_with_a_link=len({a for a, b in pairs}),
         share_of_papers=round(len({a for a, b in pairs}) / n, 3), hn_stories_reached=len({b for a, b in pairs}), by_kind=dict(kinds),
         hn_pages_tried=len(hn), yc_domains_tried=len(ycd), paper_to_yc_site_links=len(yc_hits), yc_examples=yc_hits[:10],
         examples=sorted(ex.values(), key=lambda e: -(e["hn_points"] or 0)))
json.dump(J, open(os.path.join(OUT, "crossref_url_bridge.json"), "w"), ensure_ascii=False, indent=1)
print({k: v for k, v in J.items() if k != "examples"})
for e in J["examples"][:30]:
    print("   ", e["paper"], e["paper_title"][:55], "|", e["hn"], e["hn_points"], e["hn_title"][:50], "|", e["url"][:60])
