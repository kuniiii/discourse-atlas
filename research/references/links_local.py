"""(c) Cross-lens links already in the data: URLs. No fetch. Writes out/links_local.json and prints the numbers."""
import collections, json, re, urllib.parse
from common import *

its = items()
by_id = {it["id"]: it for it in its}
L = collections.defaultdict(list)
for it in its:
    L[it["lens"]].append(it)
J = {}

def dom(u):
    try:
        h = urllib.parse.urlparse(u).netloc.lower()
    except Exception:
        return None
    h = re.sub(r"^(www|m|en|old|blog|docs|news|app)\.", "", h)
    return h or None

def arx(u):
    m = re.search(r"arxiv\.org/(?:abs|pdf|html)/([0-9]{4}\.[0-9]{4,5})", u or "")
    return m.group(1) if m else None

def doi_in(u):
    m = re.search(r"(10\.\d{4,9}/[^\s?#]+)", u or "")
    return m.group(1).lower().rstrip("/") if m else None

def yt(u):
    m = re.search(r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/live/)([\w-]{11})", u or "")
    return m.group(1) if m else None

# indexes of the corpus
ARX, DOI, YT = {}, {}, {}
for it in its:
    if it["lens"] == "research":
        a = arx(it.get("url")) or arx(it.get("preprint_url"))
        if a:
            ARX.setdefault(a, it["id"]) if it.get("source_kind") == "preprint" else ARX.__setitem__(a, it["id"])
        d = doi_of(it) if it.get("source_kind") == "venue paper" else (it.get("doi") or "").lower() or None
        if d:
            DOI[d] = it["id"]
    v = yt(it.get("url")) or yt(it.get("ext_url"))
    if v and it["lens"] in ("talks", "podcasts"):
        YT[v] = it["id"]
PLATFORM = set("github.com twitter.com x.com youtube.com linkedin.com medium.com substack.com notion.site google.com apple.com "
               "vercel.app netlify.app github.io huggingface.co ycombinator.com producthunt.com framer.website webflow.io".split())
YCD = collections.defaultdict(list)
for it in L["yc"]:
    d = dom(it.get("ext_url") or "")
    if d and d not in PLATFORM:
        YCD[d].append(it["id"])
YCD1 = {d: v[0] for d, v in YCD.items() if len(v) == 1}
print("corpus indexes: arXiv ids", len(ARX), "| DOIs", len(DOI), "| talk and podcast video ids", len(YT), "| YC sites with their own domain", len(YCD1), "of", len(L["yc"]))

# Hacker News: where the linked URL points
hn = L["news"]
n_ext = sum(1 for it in hn if it.get("ext_url"))
edges = []  # (from, to, kind)
hn_arx = hn_arx_in = hn_doi = hn_doi_in = hn_yt = hn_yt_in = 0
domc = collections.Counter()
for it in hn:
    u = it.get("ext_url") or ""
    d = dom(u)
    if d:
        domc[d] += 1
    a = arx(u)
    if a:
        hn_arx += 1
        if a in ARX:
            hn_arx_in += 1; edges.append((it["id"], ARX[a], "hn links the paper (arXiv)"))
    x = doi_in(u) if ("doi.org" in u or "dl.acm.org" in u) else None
    if x:
        hn_doi += 1
        if x in DOI:
            hn_doi_in += 1; edges.append((it["id"], DOI[x], "hn links the paper (DOI)"))
    v = yt(u)
    if v:
        hn_yt += 1
        if v in YT:
            hn_yt_in += 1; edges.append((it["id"], YT[v], "hn links the talk or episode"))
    if d in YCD1:
        edges.append((it["id"], YCD1[d], "hn links the YC company's site"))
J["hn"] = dict(stories=len(hn), with_url=n_ext, to_arxiv=hn_arx, to_arxiv_in_corpus=hn_arx_in, to_doi=hn_doi, to_doi_in_corpus=hn_doi_in,
               to_youtube=hn_yt, to_corpus_video=hn_yt_in, to_yc_site=sum(1 for e in edges if e[2].startswith("hn links the YC")))
print("HN:", J["hn"])

# Launch HN / "(YC S25)" in the title
ycname = collections.defaultdict(list)
for it in L["yc"]:
    ycname[it["title"].strip().lower()].append(it["id"])
launch = [it for it in hn if re.search(r"\(YC [WSFX]\d\d\)", it.get("raw_title") or it["title"])]
lhit = 0
for it in launch:
    t = it.get("raw_title") or it["title"]
    m = re.search(r"(?:Launch HN:\s*)?(.+?)\s*\(YC ([WSFX]\d\d)\)", t)
    nm = m.group(1).strip().lower() if m else ""
    nm = re.sub(r"^(launch hn|show hn|tell hn):\s*", "", nm)
    if nm in ycname and len(ycname[nm]) == 1:
        lhit += 1; edges.append((it["id"], ycname[nm][0], "hn title names the YC company (YC batch tag)"))
J["hn_yc_tag"] = dict(titles_with_yc_tag=len(launch), matched_to_a_corpus_company=lhit,
                      batches=collections.Counter(re.search(r"\(YC ([WSFX]\d\d)\)", it.get("raw_title") or it["title"]).group(1) for it in launch).most_common(12))
print("HN titles with a YC batch tag:", J["hn_yc_tag"])

# HN linked domains as "who published this"
J["hn_domains_top"] = domc.most_common(40)
J["hn_domain_cover"] = dict(distinct=len(domc), stories_on_domains_with_5plus=sum(c for c in domc.values() if c >= 5),
                            stories_on_domains_with_20plus=sum(c for c in domc.values() if c >= 20))
print("HN domains:", J["hn_domain_cover"]); print("  top:", domc.most_common(25))

# talks: speaker's organisation against YC names (exact, whole string)
torg = collections.Counter((it.get("org") or "").strip() for it in L["talks"] if it.get("org"))
t_yc = [(it["id"], ycname[(it.get("org") or "").strip().lower()][0]) for it in L["talks"]
        if (it.get("org") or "").strip().lower() in ycname and len(ycname[(it.get("org") or "").strip().lower()]) == 1]
for a, b in t_yc:
    edges.append((a, b, "talk speaker's organisation is the YC company"))
J["talks_org"] = dict(talks=len(L["talks"]), with_org=sum(torg.values()), distinct_orgs=len(torg), org_is_a_corpus_yc_company=len(t_yc),
                      top_orgs=torg.most_common(25), yc_examples=[(by_id[a]["title"][:60], by_id[b]["title"]) for a, b in t_yc[:15]])
print("talks:", {k: v for k, v in J["talks_org"].items() if k not in ("top_orgs",)}); print("  top orgs:", torg.most_common(25))

# arXiv ids and DOIs written inside any item's text (talk descriptions had links cut; check what is left)
txt_arx = collections.Counter(); txt_hit = 0
for it in its:
    if it["lens"] in ("talks", "podcasts", "yc"):
        for a in set(re.findall(r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.[0-9]{4,5})", it.get("text") or "")):
            txt_arx[it["lens"]] += 1; txt_hit += a in ARX
J["text_arxiv_links"] = dict(by_lens=dict(txt_arx), in_corpus=txt_hit)
print("arXiv links left in talk, podcast and YC text:", J["text_arxiv_links"])

kinds = collections.Counter(e[2] for e in edges)
J["edges_by_kind"] = dict(kinds); J["n_edges"] = len(edges)
J["edges"] = [dict(a=a, b=b, kind=k, a_title=by_id[a]["title"][:90], b_title=by_id[b]["title"][:90]) for a, b, k in edges]
print("exact URL and tag edges:", len(edges), dict(kinds))
for k in kinds:
    print(" ", k)
    for a, b, kk in [e for e in edges if e[2] == k][:6]:
        print("    ", a, by_id[a]["title"][:70], "->", b, by_id[b]["title"][:70])
json.dump(J, open(os.path.join(OUT, "links_local.json"), "w"), ensure_ascii=False, indent=1)
