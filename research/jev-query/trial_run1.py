"""RUN 1 (kept as it ran, 3 Dec 2026; writes results-run1.json). The current pipeline is trial.py (run 2).

Jev's side of the query trial: what can a classifier that answers choice questions add to the atlas's search?

  python3 -I research/jev-query/trial.py            reads free.json (prep.py), writes results.json
  python3 -I research/jev-query/trial.py --dry       builds every request and prints the token estimate, no call

Per query, four requests to Jev (jev-1.14.0), one after another so each latency is clean:
  read     the query alone, the type-ahead call: intent, source, time, region (14), "too broad?"
  rank     the query against what the free side found: cluster (64), a 3-level Score for each of 60 candidate terms
           (unrelated / neighbouring / same topic), one Choice for the most promising neighbouring term over a wider
           pool (up to 200), one Choice for the best-matching work among 30 candidates
  fact     facts about the combined result, computed by code here; Jev picks the one most worth showing
  shuffle  region and cluster again with the options in reverse order (a stability check, not a product call)
Plus 5 repeats of a one-question call on q01, to see the floor for type-ahead latency.

The key is read from ~/.config/jev/env at run time and never written anywhere. Every call goes through polite (skill
polite-fetch). Hard budget: the run stops before any call that would take the total past $0.09 (task cap $0.10).
Price: $0.042 per million input tokens (corpus/README.md, the TypeSafe price used in every Jev script here).
"""
import collections, json, math, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, "research", "jev-query")
sys.path.insert(0, os.path.expanduser("~/dotclaude/skills/polite-fetch/scripts"))
import polite  # noqa: E402  every outside request goes through the shared limiter (skill polite-fetch)

AGENT = "canon-atlas/0.4 (jev-query trial)"
URL = "https://api.typesafe.ai/v1/systemone"
MODEL = "jev-1.14.0"
PRICE = 0.042e-6
CAP = 0.09
DRY = "--dry" in sys.argv

W = os.path.join(ROOT, "corpus", "work")
NAMES = json.load(open(os.path.join(W, "names-map.json")))
REGIONS = {v["name"]: v["line"] for k, v in sorted(NAMES["regions"].items(), key=lambda kv: int(kv[0]))}
CLUSTERS = {v["name"]: v["line"] for k, v in sorted(NAMES["clusters"].items(), key=lambda kv: int(kv[0]))}
ITEMS = {}
for l in open(os.path.join(ROOT, "corpus", "items.jsonl")):
    r = json.loads(l)
    ITEMS[r["id"]] = r
MAP = {m["id"]: m for m in json.load(open(os.path.join(ROOT, "corpus", "map.json")))["items"]}
RNAME = {int(k): v["name"] for k, v in NAMES["regions"].items()}

INTENT = {
    "find": "Find one specific work, product, company, talk or paper the person already has in mind",
    "explore": "Browse a topic and what is around it, for inspiration",
    "compare": "Compare two things, or two sides such as research and industry",
    "new": "What is new, recent or rising",
    "who": "Who builds it: companies, startups, products",
    "research": "What research papers say about it",
    "gap": "What is missing or understudied: a research or product gap",
}
SOURCE = {
    "any": "No kind of source is asked for, or several are",
    "research": "Research papers (CHI, UIST, CSCW, IUI, DIS, arXiv): asks what research or researchers say",
    "talks": "Conference talks (AI Engineer, Figma Config, Hatch)",
    "news": "Hacker News stories and discussion",
    "yc": "Startups and companies (Y Combinator)",
    "podcasts": "Podcast episodes",
}
TIME = {
    "none": "No time is mentioned",
    "2025": "Asks about 2025",
    "2026": "Asks about 2026",
    "both": "Compares 2025 with 2026, or asks how it changed",
    "recent": "Asks for what is new or recent, without naming a year",
}
TERM_LEVELS = ["Unrelated to the query, or only shares a word with it",
               "A neighbouring topic: not what the query asks for, but useful to someone exploring it",
               "The same topic as the query, or a part of it"]


def key():
    s = open(os.path.expanduser("~/.config/jev/env")).read()
    return re.search(r"^\s*(?:export\s+)?(?:JEV|TYPESAFE)_API_KEY\s*=\s*[\"']?([^\"'\s]+)", s, re.M).group(1)


K = None if DRY else key()
LOG = {"model": MODEL, "price_per_token": PRICE, "calls": [], "input_tokens": 0, "cost_usd": 0.0}


def call(kind, qid, state, questions):
    body = json.dumps({"model": MODEL, "state": state, "questions": questions}).encode()
    est = len(body) / 3.5
    if LOG["cost_usd"] + est * PRICE > CAP:
        sys.exit(f"budget: stopping before {kind} {qid} (spent ${LOG['cost_usd']:.4f})")
    if DRY:
        LOG["calls"].append({"kind": kind, "q": qid, "est_tokens": round(est)})
        LOG["input_tokens"] += round(est)
        LOG["cost_usd"] += est * PRICE
        return None
    t0 = time.time()
    try:
        res = json.loads(polite.get(URL, agent=AGENT, data=body, method="POST", timeout=60,
                                    headers={"Authorization": f"Bearer {K}", "Content-Type": "application/json"}))
        err = None
    except polite.Blocked as e:  # Jev refused us: stop, never retry
        sys.exit(f"stopped: {e}")
    except Exception as e:  # noqa: BLE001
        res, err = {}, str(e)[:300]
    ms = round((time.time() - t0) * 1000)
    tok = (res.get("usage") or {}).get("input_tokens") or 0
    LOG["input_tokens"] += tok
    LOG["cost_usd"] += tok * PRICE
    LOG["calls"].append({"kind": kind, "q": qid, "ms": ms, "input_tokens": tok, "cost_usd": round(tok * PRICE, 7), "n_questions": len(questions),
                         "body_bytes": len(body), "error": err, "usage": res.get("usage"), "model": res.get("model")})
    return res.get("answers")


def top(ans, n=3):
    if not ans or "probabilities" not in ans:
        return None
    return [[o, round(p, 3)] for o, p in sorted(ans["probabilities"].items(), key=lambda kv: -kv[1])[:n]]


def interleave(terms, n):
    """60 candidate terms, taken in turn from the fuzzy, nearest and pops lists so the fuzzy noise cannot fill the slots."""
    lists = {f: [t for t in terms if f in t["from"]] for f in ("fuzzy", "near", "pops")}
    out, seen = [], set()
    while len(out) < n and any(lists.values()):
        for f in ("fuzzy", "near", "pops"):
            while lists[f] and lists[f][0]["key"] in seen:
                lists[f].pop(0)
            if lists[f] and len(out) < n:
                t = lists[f].pop(0)
                out.append(t)
                seen.add(t["key"])
    return out


def facts(Q, lens_pick, year_pick):
    """Facts about the combined result, computed here from the free side's 40 nearest works (after the hard filters).
    Each fact is a sentence with its numbers; Jev only picks one."""
    rows = [w for w in Q["emb"]["top"]]
    if lens_pick:
        rows = [w for w in rows if w["lens"] == lens_pick] or rows
    if year_pick:
        rows = [w for w in rows if str(w["date"]).startswith(year_pick)] or rows
    n = len(rows)
    F = {}
    lc = collections.Counter(w["lens"] for w in rows)
    L, c = lc.most_common(1)[0]
    F["lens_mix"] = f"{c} of the {n} nearest works are {dict(research='research papers', talks='talks', news='Hacker News stories', yc='YC companies', podcasts='podcast episodes')[L]}"
    rc = collections.Counter(RNAME[w["region"]] for w in rows)
    R, c = rc.most_common(1)[0]
    F["region"] = f"{c} of the {n} sit in the region '{R}'"
    y = collections.Counter(str(w["date"])[:4] for w in rows)
    F["years"] = f"{y.get('2026', 0)} are from 2026 and {y.get('2025', 0)} from 2025"
    ven = collections.Counter(w["src"] for w in rows if w["lens"] == "research")
    if ven:
        v, c = ven.most_common(1)[0]
        F["venue"] = f"the most common research source among them is {v} ({c} papers)"
    yc = [w for w in rows if w["lens"] == "yc"]
    if yc:
        F["companies"] = f"{len(yc)} YC companies, e.g. " + ", ".join(w["title"].split(":")[0] for w in yc[:3])
    hn = [(ITEMS[w["id"]].get("points") or 0, w["title"]) for w in rows if w["lens"] == "news"]
    if hn:
        p, t = max(hn)
        F["hn_top"] = f"the most upvoted Hacker News story among them: '{t[:90]}' ({p} points)"
    terms = Q["terms"]
    pops = sorted([t for t in terms if t.get("logodds") is not None and t["in_top100"] >= 5], key=lambda t: -t["logodds"])
    if pops:
        t = pops[0]
        F["term"] = f"the term '{t['display']}' is in {t['in_top100']} of the 100 nearest works, against {t['df']} of 16,057 in the whole corpus"
    talks = [w for w in rows if w["lens"] == "talks"]
    if talks:
        F["talks"] = f"{len(talks)} conference talks, most from {collections.Counter(w['src'] for w in talks).most_common(1)[0][0]}"
    return F


def main():
    F = json.load(open(os.path.join(HERE, "free-run1.json")))
    out = []
    # latency floor: one tiny question, five times
    for i in range(5):
        a = call("floor", "q01", {"query": F["queries"][0]["q"]}, {"intent": {"type": "choice", "instructions": "What does the person who typed `query` into a search box want?", "criteria": INTENT}})
    for Q in F["queries"]:
        q, qid = Q["q"], Q["id"]
        rec = {"id": qid, "q": q, "who": Q["who"]}
        # 1. read: the query alone
        qs = {
            "intent": {"type": "choice", "instructions": "What does the person who typed `query` into the search box of a map of AI research, talks, startups and news want?", "criteria": INTENT},
            "source": {"type": "choice", "instructions": "Which kind of source does `query` ask for?", "criteria": SOURCE},
            "time": {"type": "choice", "instructions": "What time does `query` ask about?", "criteria": TIME},
            "region": {"type": "choice", "instructions": "Which region of the map is `query` about?", "criteria": REGIONS},
            "broad": {"type": "noul", "instructions": "Is `query` so broad or ambiguous that it could mean several unrelated topics?"},
        }
        a = call("read", qid, {"query": q}, qs) or {}
        rec["read"] = {k: top(a.get(k), 3) for k in ("intent", "source", "time", "region")}
        rec["read"]["broad"] = round(a["broad"]["noul"], 3) if a.get("broad") else None
        # 2. rank: the query against the free side's candidates
        cand = interleave(Q["terms"], 60)
        wide = cand + [t for t in Q["terms"] if t not in cand]
        works = []
        for w in [{"id": r["id"]} for r in Q["fuzzy"]["works"][:10]] + Q["emb"]["top"][:25]:
            if w["id"] not in [x["id"] for x in works]:
                works.append(ITEMS[w["id"]] | {"id": w["id"]})
        works = works[:30]
        wopt = {w["id"]: f"{w['title'][:120]} ({w.get('venue') or w.get('source_label')}, {w.get('month') or w.get('date')})" for w in works}
        qs = {"cluster": {"type": "choice", "instructions": "Which cluster of the map is `query` about?", "criteria": CLUSTERS},
              "adjacent": {"type": "choice", "instructions": "Someone exploring `query` for inspiration wants a related topic they would not have thought to search for. Which term names the most promising such neighbouring topic? It must differ from the query's own topic.",
                           "criteria": {t["display"]: None for t in wide[:200]}},
              "work": {"type": "choice", "instructions": "Which of these works matches `query` best?", "criteria": wopt}}
        for i, t in enumerate(cand):
            qs[f"t{i}"] = {"type": "score", "instructions": f"How does the term \"{t['display']}\" relate to what `query` is looking for?", "criteria": TERM_LEVELS}
        a = call("rank", qid, {"query": q}, qs) or {}
        rec["rank"] = {"cluster": top(a.get("cluster"), 4), "adjacent": top(a.get("adjacent"), 6), "work": top(a.get("work"), 3),
                       "n_terms": len(cand), "n_adjacent_pool": len(wide[:200]), "n_works": len(works)}
        rec["rank"]["work_titles"] = {w: wopt[w] for w, _ in (rec["rank"]["work"] or [])}
        rec["terms"] = []
        for i, t in enumerate(cand):
            s = a.get(f"t{i}") or {}
            rec["terms"].append({"term": t["display"], "from": t["from"], "cos": t["cos"], "df": t["df"], "score": round(s.get("score", -1), 3),
                                 "p": [round(s["probabilities"].get(str(k), 0), 3) for k in range(3)] if s.get("probabilities") else None})
        # 3. combined: hard filters from code; Jev's source and time become chips (applied when p >= 0.6)
        src = rec["read"]["source"][0] if rec["read"]["source"] else ["any", 0]
        tim = rec["read"]["time"][0] if rec["read"]["time"] else ["none", 0]
        lens_pick = (Q["filters"]["sources"][0] if len(Q["filters"]["sources"]) == 1 else None) or (src[0] if src[0] != "any" and src[1] >= 0.6 else None)
        year_pick = (Q["filters"]["years"][0] if len(Q["filters"]["years"]) == 1 else None) or (tim[0] if tim[0] in ("2025", "2026") and tim[1] >= 0.6 else None)
        fx = facts(Q, lens_pick, year_pick)
        rec["combined"] = {"lens_filter": lens_pick, "year_filter": year_pick,
                           "same_chips": [t["term"] for t in sorted(rec["terms"], key=lambda t: -t["score"]) if t["p"] and t["p"][2] >= 0.5][:8],
                           "around_chips": [t["term"] for t in sorted(rec["terms"], key=lambda t: -(t["p"][1] if t["p"] else 0)) if t["p"] and t["p"][1] >= 0.5][:8],
                           "hidden": [t["term"] for t in rec["terms"] if t["p"] and t["p"][0] >= 0.5]}
        # 4. fact: which computed fact to show
        a = call("fact", qid, {"query": q, "facts": fx}, {"fact": {"type": "choice", "instructions": "Which of `facts` would the person who searched for `query` find most useful to see first?",
                                                                  "criteria": {k: v for k, v in fx.items()}}}) or {}
        rec["facts"] = fx
        rec["fact"] = top(a.get("fact"), 3)
        # 5. shuffle: region and cluster with reversed option order
        a = call("shuffle", qid, {"query": q}, {
            "region": {"type": "choice", "instructions": "Which region of the map is `query` about?", "criteria": dict(reversed(list(REGIONS.items())))},
            "cluster": {"type": "choice", "instructions": "Which cluster of the map is `query` about?", "criteria": dict(reversed(list(CLUSTERS.items())))}}) or {}
        rec["shuffle"] = {"region": top(a.get("region"), 2), "cluster": top(a.get("cluster"), 2)}
        rec["free"] = {"filters": Q["filters"], "corrected": Q["fuzzy"]["corrected"], "fuzzy_all_words": Q["fuzzy"]["n_all_words"],
                       "fuzzy_works": [w["text"][:90] for w in Q["fuzzy"]["works"][:5]], "fuzzy_terms": [w["text"] for w in Q["fuzzy"]["terms"][:6]],
                       "emb_top": [f"{w['lens']}: {w['title'][:80]}" for w in Q["emb"]["top"][:6]],
                       "emb_regions": Q["emb"]["regions"][:3], "emb_clusters": Q["emb"]["clusters"][:3],
                       "terms_near": [t["display"] for t in Q["terms"] if "near" in t["from"]][:10]}
        out.append(rec)
        print(qid, q[:40], "| $", round(LOG["cost_usd"], 5), flush=True)
    calls = [c for c in LOG["calls"] if "ms" in c and not c["error"]]
    lat = {}
    for kind in ("floor", "read", "rank", "fact", "shuffle"):
        ms = sorted(c["ms"] for c in calls if c["kind"] == kind)
        if ms:
            lat[kind] = {"n": len(ms), "p50": ms[len(ms) // 2], "p90": ms[int(len(ms) * 0.9)], "max": ms[-1],
                         "tokens_median": sorted(c["input_tokens"] for c in calls if c["kind"] == kind)[len(ms) // 2]}
    allms = sorted(c["ms"] for c in calls)
    res = {"made": time.strftime("%Y-%m-%d %H:%M"), "model": MODEL, "dry": DRY, "input_tokens": LOG["input_tokens"],
           "cost_usd": round(LOG["cost_usd"], 5), "cost_per_query_usd": round(LOG["cost_usd"] / max(1, len(out)), 6),
           "latency_ms": lat, "latency_all_p50": allms[len(allms) // 2] if allms else None,
           "errors": [c for c in LOG["calls"] if c.get("error")], "queries": out, "calls": LOG["calls"]}
    json.dump(res, open(os.path.join(HERE, "results-run1.dry.json" if DRY else "results-run1.json"), "w"), ensure_ascii=False, indent=1)
    print("tokens", LOG["input_tokens"], "cost $", round(LOG["cost_usd"], 5), "latency", lat)


if __name__ == "__main__":
    main()
