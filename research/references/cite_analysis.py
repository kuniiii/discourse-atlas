"""(a) citations that stay inside the corpus and (d) shared references (bibliographic coupling), from OpenAlex.
Reads out/oa-venue.json and out/oa-arxiv.json (fetch_openalex.py), the corpus, the title space and (for venue papers)
the abstract space of embed_abstracts.py. Writes out/cite_analysis.json, out/top_refs.json and prints the numbers."""
import collections, hashlib, json, random, statistics, sys
import numpy as np
import scipy.sparse as sp
from common import *

its = items(); by_id = {it["id"]: it for it in its}; pos = {it["id"]: k for k, it in enumerate(its)}
J = {}
def say(*a):
    print(*a, flush=True)

# one work per paper: a preprint that has a venue twin is that venue paper
def work(i):
    return by_id[i].get("twin_of") or i
research = [it for it in its if it["lens"] == "research"]
works = sorted({work(it["id"]) for it in research})
rows = json.load(open(os.path.join(OUT, "oa-venue.json"))) + json.load(open(os.path.join(OUT, "oa-arxiv.json")))
OA2W, REFS = {}, {}
for r in rows:
    if r["oa"]:
        OA2W.setdefault(r["oa"], work(r["id"]))
for r in rows:
    if r["oa"] and r["refs"]:
        w = work(r["id"])
        REFS.setdefault(w, set()).update(r["refs"])
kind = lambda w: "venue" if by_id[w].get("source_kind") == "venue paper" else "arXiv"
n_found = collections.Counter(kind(w) for w in set(OA2W.values()))
n_refs = collections.Counter(kind(w) for w in REFS)
n_all = collections.Counter(kind(w) for w in works)
J["coverage"] = dict(research_items=len(research), works=len(works), works_by_kind=dict(n_all), found_in_openalex=dict(n_found),
                     with_reference_list=dict(n_refs), share_of_works_with_reference_list=round(len(REFS) / len(works), 3),
                     share_of_all_corpus_items=round(len(REFS) / len(its), 3))
say("coverage:", J["coverage"])
inst = sum(len(v) for v in REFS.values()); refc = collections.Counter(x for v in REFS.values() for x in v)
J["references"] = dict(instances=inst, distinct_cited_works=len(refc), median_per_paper=statistics.median(len(v) for v in REFS.values()),
                       median_venue=statistics.median(len(v) for w, v in REFS.items() if kind(w) == "venue"),
                       median_arxiv=statistics.median(len(v) for w, v in REFS.items() if kind(w) == "arXiv"),
                       cited_once=sum(1 for c in refc.values() if c == 1), cited_by_3plus=sum(1 for c in refc.values() if c >= 3),
                       cited_by_5plus=sum(1 for c in refc.values() if c >= 5), cited_by_8plus=sum(1 for c in refc.values() if c >= 8),
                       cited_by_10plus=sum(1 for c in refc.values() if c >= 10), cited_by_20plus=sum(1 for c in refc.values() if c >= 20))
say("references:", J["references"])

# ---------------------------------------------------------------- (a) citations inside the corpus
E_in = [(w, OA2W[x]) for w, v in REFS.items() for x in v if x in OA2W and OA2W[x] != w]
E_in = sorted(set(E_in))
outdeg = collections.Counter(a for a, b in E_in); indeg = collections.Counter(b for a, b in E_in)
J["in_corpus"] = dict(edges=len(E_in), share_of_reference_instances=round(len(E_in) / inst, 4),
                      papers_citing_a_corpus_work=len(outdeg), share_of_papers_with_refs=round(len(outdeg) / len(REFS), 3),
                      works_cited_from_inside=len(indeg), share_of_works=round(len(indeg) / len(works), 3),
                      works_touched=len(set(outdeg) | set(indeg)), share_of_works_touched=round(len(set(outdeg) | set(indeg)) / len(works), 3),
                      share_of_all_corpus_items_touched=round(len(set(outdeg) | set(indeg)) / len(its), 3),
                      by_kind=dict(collections.Counter(kind(a) + " -> " + kind(b) for a, b in E_in)),
                      by_citing_year=dict(collections.Counter(by_id[a]["date"][:4] for a, b in E_in)),
                      papers_with_refs_by_year=dict(collections.Counter(by_id[w]["date"][:4] for w in REFS)),
                      median_in_corpus_refs_per_citing_paper=statistics.median(outdeg.values()) if outdeg else 0,
                      most_cited_inside=[(by_id[w]["title"][:90], by_id[w].get("venue") or by_id[w]["source_label"], by_id[w]["date"][:7], c) for w, c in indeg.most_common(15)])
say("in-corpus citations:", {k: v for k, v in J["in_corpus"].items() if k != "most_cited_inside"})
for r in J["in_corpus"]["most_cited_inside"]:
    say("    ", r)
# coverage note: a cited corpus work can only be seen if OpenAlex has it under the DOI we asked
J["in_corpus"]["corpus_works_known_to_openalex"] = len(set(OA2W.values()))

# ---------------------------------------------------------------- spaces and regions
T = np.load(os.path.join(ROOT, "corpus", "work", "emb-bge-base-en-v1.5-short-centred.npy")).astype(np.float32)
assert json.load(open(os.path.join(ROOT, "corpus", "work", "emb-ids.json"))) == [it["id"] for it in its]
T /= np.linalg.norm(T, axis=1, keepdims=True)
HEAD = {"talks": "Conference talk", "research": "Research paper", "news": "News item", "yc": "Y Combinator company", "podcasts": "Podcast episode"}
def cb_text(r):  # copy of research/flaneur/probe.py cb_text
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
REG = {w: region(w) for w in works}
say("regions found for", sum(1 for v in REG.values() if v != "?"), "of", len(works), "works")

# the set for neighbour comparisons: works with 10+ references
S = [w for w in works if len(REFS.get(w, ())) >= 10]
si = {w: k for k, w in enumerate(S)}
refs_used = sorted({x for w in S for x in REFS[w]}); ri = {x: k for k, x in enumerate(refs_used)}
M = sp.lil_matrix((len(S), len(refs_used)), dtype=np.float32)
for w in S:
    M.rows[si[w]] = sorted(ri[x] for x in REFS[w]); M.data[si[w]] = [1.0] * len(REFS[w])
M = M.tocsr()
df = np.asarray(M.sum(0)).ravel()
idf = np.log(len(S) / df)                      # a reference everyone cites weighs little
W = M @ sp.diags(idf)
W = sp.diags(1 / np.sqrt(np.asarray(W.multiply(W).sum(1)).ravel())) @ W
C = (W @ W.T).toarray().astype(np.float32); np.fill_diagonal(C, -1)      # coupling strength (idf cosine)
SH = (M @ M.T).toarray().astype(np.int32); np.fill_diagonal(SH, 0)       # number of shared references
n = len(S); iu = np.triu_indices(n, 1)
J["coupling_density"] = dict(papers=n, pairs=int(len(iu[0])), pairs_sharing_1plus=round(float((SH[iu] >= 1).mean()), 4),
                             pairs_sharing_3plus=round(float((SH[iu] >= 3).mean()), 4), pairs_sharing_5plus=round(float((SH[iu] >= 5).mean()), 5),
                             papers_with_a_partner_sharing_5plus=round(float((SH.max(1) >= 5).mean()), 3),
                             papers_with_a_partner_sharing_10plus=round(float((SH.max(1) >= 10).mean()), 3),
                             median_shared_with_best_partner=float(np.median(SH.max(1))),
                             edges_at_5plus=int((SH[iu] >= 5).sum()), edges_at_10plus=int((SH[iu] >= 10).sum()))
say("coupling density:", J["coupling_density"])

K = 10
def topk(Sim, k=K):
    return np.argsort(-Sim, axis=1)[:, :k]
NC = topk(C)
Ts = T[[pos[w] for w in S]]
ST = Ts @ Ts.T; np.fill_diagonal(ST, -9)
NT = topk(ST)
RT = np.argsort(np.argsort(-ST, axis=1), axis=1)   # rank of every other paper by title meaning
reg = np.array([REG[w] for w in S]); knd = np.array([kind(w) for w in S])
def overlap(A, B):
    return float(np.mean([len(set(a) & set(b)) for a, b in zip(A, B)]))
def same_region(N):
    return float(np.mean([(reg[nb] == reg[k]).mean() for k, nb in enumerate(N)]))
rng = np.random.default_rng(3)
NR = np.array([rng.choice(np.delete(np.arange(n), k), K, replace=False) for k in range(n)])
J["neighbours_all"] = dict(papers=n, k=K, mean_overlap_coupling_vs_title_meaning=round(overlap(NC, NT), 2),
                           share_of_papers_with_no_overlap=round(float(np.mean([len(set(a) & set(b)) == 0 for a, b in zip(NC, NT)])), 3),
                           same_region_coupling=round(same_region(NC), 3), same_region_title_meaning=round(same_region(NT), 3),
                           same_region_random=round(same_region(NR), 3),
                           coupling_neighbours_cross_kind=round(float(np.mean([(knd[nb] != knd[k]).mean() for k, nb in enumerate(NC)])), 3))
say("neighbours, all works with 10+ refs (title meaning):", J["neighbours_all"])

# venue papers only: the abstract space
ap = os.path.join(OUT, "emb-small-abs-venue.npy")
if os.path.exists(ap):
    A = np.load(ap); aid = json.load(open(os.path.join(OUT, "emb-small-abs-venue-ids.json")))
    A = A - A.mean(0); A /= np.linalg.norm(A, axis=1, keepdims=True); apos = {i: k for k, i in enumerate(aid)}
    Vs = [w for w in S if w in apos]; vi = np.array([si[w] for w in Vs]); m = len(Vs)
    Cv = C[np.ix_(vi, vi)]; SHv = SH[np.ix_(vi, vi)]
    Av = A[[apos[w] for w in Vs]]; SA = Av @ Av.T; np.fill_diagonal(SA, -9)
    STv = ST[np.ix_(vi, vi)]
    NCv, NAv, NTv = topk(Cv), topk(SA), topk(STv)
    regv = reg[vi]
    def same_region_v(N):
        return float(np.mean([(regv[nb] == regv[k]).mean() for k, nb in enumerate(N)]))
    NRv = np.array([rng.choice(np.delete(np.arange(m), k), K, replace=False) for k in range(m)])
    RA = np.argsort(np.argsort(-SA, axis=1), axis=1)
    # where do the 10 coupling neighbours sit in the abstract-meaning ranking?
    ranks = np.array([RA[k, nb] for k, nb in enumerate(NCv)]).ravel()
    J["neighbours_venue"] = dict(papers=m, k=K,
        mean_overlap_coupling_vs_abstract_meaning=round(overlap(NCv, NAv), 2), mean_overlap_coupling_vs_title_meaning=round(overlap(NCv, NTv), 2),
        mean_overlap_title_vs_abstract_meaning=round(overlap(NTv, NAv), 2), expected_overlap_random=round(K * K / (m - 1), 3),
        share_of_papers_with_no_overlap_abstract=round(float(np.mean([len(set(a) & set(b)) == 0 for a, b in zip(NCv, NAv)])), 3),
        coupling_neighbours_in_meaning_top10=round(float((ranks < 10).mean()), 3), coupling_neighbours_in_meaning_top50=round(float((ranks < 50).mean()), 3),
        coupling_neighbours_beyond_meaning_top200=round(float((ranks >= 200).mean()), 3), median_meaning_rank_of_a_coupling_neighbour=float(np.median(ranks)) + 1,
        same_region_coupling=round(same_region_v(NCv), 3), same_region_abstract_meaning=round(same_region_v(NAv), 3),
        same_region_title_meaning=round(same_region_v(NTv), 3), same_region_random=round(same_region_v(NRv), 3))
    say("neighbours, venue papers (abstract meaning):", J["neighbours_venue"])

    # regions against citation communities (Louvain on the 10-nearest coupling graph), and against the same on meaning
    import networkx as nx
    from sklearn.metrics import adjusted_rand_score as ari, normalized_mutual_info_score as nmi
    def knn_graph(N, Sim):
        G = nx.Graph(); G.add_nodes_from(range(m))
        for k, nb in enumerate(N):
            for j in nb:
                if Sim[k, j] > 0:
                    G.add_edge(k, int(j), weight=float(Sim[k, j]))
        return G
    def communities(G, res, seed):
        cs = nx.community.louvain_communities(G, weight="weight", resolution=res, seed=seed)
        lab = np.zeros(m, int)
        for c, mem in enumerate(cs):
            lab[list(mem)] = c
        return lab, len([c for c in cs if len(c) >= 5])
    Gc, Ga = knn_graph(NCv, Cv), knn_graph(NAv, SA)
    known = regv != "?"
    out = {}
    for name, G in (("coupling", Gc), ("abstract meaning", Ga)):
        runs = [communities(G, 1.0, s) for s in range(5)]
        out[name] = dict(communities_of_5plus=[r[1] for r in runs], nmi_with_regions=round(float(np.mean([nmi(regv[known], r[0][known]) for r in runs])), 3),
                         ari_with_regions=round(float(np.mean([ari(regv[known], r[0][known]) for r in runs])), 3),
                         ari_between_two_runs=round(float(ari(runs[0][0], runs[1][0])), 3))
    lc, la = communities(Gc, 1.0, 0)[0], communities(Ga, 1.0, 0)[0]
    out["coupling_vs_abstract_meaning"] = dict(nmi=round(float(nmi(lc, la)), 3), ari=round(float(ari(lc, la)), 3))
    out["regions_in_this_set"] = len(set(regv[known]))
    J["communities_venue"] = out
    say("citation communities against the 18 regions (venue papers):", out)
    # per region: how much of a paper's coupling neighbourhood stays in its region
    pr = {}
    for r in sorted(set(regv)):
        mk = regv == r
        if mk.sum() >= 15:
            pr[r] = dict(papers=int(mk.sum()), coupling_neighbours_same_region=round(float(np.mean([(regv[NCv[k]] == r).mean() for k in np.where(mk)[0]])), 2),
                         meaning_neighbours_same_region=round(float(np.mean([(regv[NAv[k]] == r).mean() for k in np.where(mk)[0]])), 2),
                         share_of_set=round(float(mk.mean()), 3))
    J["region_purity"] = pr
    say("per region, share of the 10 coupling / meaning neighbours in the same region (and the region's share of the set):")
    for r, v in sorted(pr.items(), key=lambda x: -x[1]["coupling_neighbours_same_region"]):
        say(f"    {r:32s} {v['papers']:4d}  coupling {v['coupling_neighbours_same_region']:.2f}  meaning {v['meaning_neighbours_same_region']:.2f}  base {v['share_of_set']:.3f}")

    # links that meaning misses: a top-3 coupling partner with 8+ shared references, far in abstract meaning
    miss = []
    for k in range(m):
        for j in NCv[k][:3]:
            if k < j and SHv[k, j] >= 8 and RA[k, j] >= 150 and RA[j, k] >= 150:
                miss.append((int(SHv[k, j]), float(Cv[k, j]), int(RA[k, j]) + 1, float(SA[k, j]), Vs[k], Vs[j]))
    miss.sort(reverse=True)
    J["meaning_misses"] = dict(pairs=len(miss), rule="top-3 coupling partner, 8+ shared references, beyond rank 150 by abstract meaning both ways",
                               examples=[dict(shared=a, coupling=round(b, 2), meaning_rank=c, cosine=round(d, 2), a=x, a_title=by_id[x]["title"], a_region=REG[x],
                                              b=y, b_title=by_id[y]["title"], b_region=REG[y],
                                              shared_refs=sorted(REFS[x] & REFS[y], key=lambda r: refc[r])[:8]) for a, b, c, d, x, y in miss[:40]])
    say("links meaning misses:", len(miss))
    for e in J["meaning_misses"]["examples"][:25]:
        say(f"    shared {e['shared']:3d} rank {e['meaning_rank']:5d} | {e['a']} [{e['a_region'][:18]}] {e['a_title'][:75]}  <->  {e['b']} [{e['b_region'][:18]}] {e['b_title'][:75]}")
    # the reverse: nearest by meaning, nothing shared
    top1 = NAv[:, 0]
    J["meaning_without_citation"] = dict(nearest_by_meaning_shares_no_reference=round(float(np.mean([SHv[k, top1[k]] == 0 for k in range(m)])), 3),
                                         nearest_by_meaning_shares_under_3=round(float(np.mean([SHv[k, top1[k]] < 3 for k in range(m)])), 3))
    say("meaning without citation:", J["meaning_without_citation"])

# in-corpus citation edges against meaning (title space, all research works that have a vector)
if E_in:
    wl = works; wi = {w: k for k, w in enumerate(wl)}
    Tw = T[[pos[w] for w in wl]]
    rk = []
    random.seed(5)
    for a, b in random.sample(E_in, min(3000, len(E_in))):
        s = Tw @ Tw[wi[a]]
        rk.append(int((s > s[wi[b]]).sum()))      # 0 would be the paper itself; 1 = nearest
    rk = np.array(rk)
    J["in_corpus_vs_meaning"] = dict(edges_checked=len(rk), cited_work_among_15_nearest=round(float((rk <= 15).mean()), 3),
                                     among_100_nearest=round(float((rk <= 100).mean()), 3), beyond_1000=round(float((rk > 1000).mean()), 3),
                                     median_rank=float(np.median(rk)), of_works=len(wl),
                                     same_region=round(float(np.mean([REG[a] == REG[b] for a, b in E_in])), 3))
    say("in-corpus citation edges against title meaning:", J["in_corpus_vs_meaning"])
    # region to region: which pairs of regions do in-corpus citations tie together, against what their sizes predict
    fl = collections.Counter((REG[a], REG[b]) for a, b in E_in)
    outr = collections.Counter(REG[a] for a, b in E_in); inr = collections.Counter(REG[b] for a, b in E_in)
    cross = [(round(c / (outr[ra] * inr[rb] / len(E_in)), 2), c, ra, rb) for (ra, rb), c in fl.items() if ra != rb and c >= 15]
    J["region_flow"] = dict(cross_region_edges=sum(c for (a, b), c in fl.items() if a != b), edges=len(E_in),
                            by_lift=sorted(cross, reverse=True)[:12], by_count=sorted(cross, key=lambda x: -x[1])[:12],
                            cited_from_other_regions_share={r: round(1 - fl[(r, r)] / inr[r], 2) for r in inr if inr[r] >= 100})
    say("region flow:", {k: v for k, v in J["region_flow"].items() if k not in ("by_lift", "by_count")})
    for x in J["region_flow"]["by_count"]:
        say("     count", x)
    for x in J["region_flow"]["by_lift"]:
        say("     lift ", x)
    # how soon: months between the cited corpus paper and the citing one
    def ym(d):
        return int(d[:4]) * 12 + int(d[5:7])
    lag = [ym(by_id[a]["date"]) - ym(by_id[b]["date"]) for a, b in E_in if len(by_id[a]["date"]) >= 7 and len(by_id[b]["date"]) >= 7]
    J["lag_months"] = dict(median=statistics.median(lag), within_6=round(sum(1 for x in lag if 0 <= x <= 6) / len(lag), 3),
                           negative=round(sum(1 for x in lag if x < 0) / len(lag), 3))
    say("months from cited to citing:", J["lag_months"])

# the most cited works, overall and per region (ids only here; titles come from fetch_refmeta.py)
top = [x for x, c in refc.most_common(400)]
regc = collections.defaultdict(collections.Counter); regn = collections.Counter()
for w, v in REFS.items():
    regn[REG[w]] += 1
    for x in v:
        regc[REG[w]][x] += 1
tot = sum(regn.values()); per = {}
for r, cnt in regc.items():
    if r == "?" or regn[r] < 30:
        continue
    sc = []
    for x, c in cnt.items():
        if c >= 5:
            rest = refc[x] - c
            lo = np.log((c + 0.5) / (regn[r] - c + 0.5)) - np.log((rest + 0.5) / (tot - regn[r] - rest + 0.5))
            sc.append((float(lo) * np.log(c), x, c, refc[x]))
    sc.sort(reverse=True)
    per[r] = dict(papers=regn[r], refs=[dict(oa=x, in_region=c, in_all=a) for _, x, c, a in sc[:8]])
random.seed(11)
flat = [x for v in REFS.values() for x in v]
samp = random.sample(flat, 1000)
json.dump(dict(top=[dict(oa=x, cited_by=refc[x]) for x in top], per_region=per, random_instances=samp,
               corpus_oa={k: v for k, v in OA2W.items()}), open(os.path.join(OUT, "top_refs.json"), "w"))
J["top_refs"] = dict(top_400_cover_share_of_instances=round(sum(refc[x] for x in top) / inst, 3), top1_cited_by=refc[top[0]], top400_cited_by=refc[top[-1]],
                     regions_with_30plus_papers=len(per))
say("top references:", J["top_refs"])
json.dump(J, open(os.path.join(OUT, "cite_analysis.json"), "w"), ensure_ascii=False, indent=1)
