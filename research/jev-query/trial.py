"""RUN 2, the pipeline as recommended (3 Dec 2026): what can Jev add to the atlas's search? Run 1 (trial_run1.py,
results-run1.json) asked the same kinds of questions without the filters in between and measured stability and the
latency floor; its lessons are in notes.md.

  python3 -I research/jev-query/trial.py            reads free.json (prep.py), writes results.json
  python3 -I research/jev-query/trial.py --dry      builds every request and prints the token estimate, no call

Per query, in the order a page would make them (each waits for the one before, so every latency is clean):
  read     the query alone (the type-ahead call): intent, one yes/no per kind of source (so "research vs startups" can
           turn on two), time, region (14), "could it mean several unrelated topics?"
  -> code  turns the answers into filters: sources the query names (regex) or Jev says yes to (0.5+), YC when the intent is
           "who" (0.6+), a year named or picked by Jev (0.6+), a named show or event (regex)
  rank     the query against the free side's candidates inside those filters: cluster (64), a 3-level Score per candidate
           term (60; unrelated / neighbouring / same topic), the most promising neighbouring term (Choice over up to 200),
           the best-matching work (Choice over up to 30 filtered works)
  sweep    every one of the 3,475 phrases of the phrase map, in 14 fixed Choice questions of at most 250, "which of these
           should someone exploring the query look at?": a wide net that does not depend on the embedding
  check    the sweep's top 2 per chunk (28 terms) scored with the same 3 levels as in rank
  fact     facts about the filtered 100 nearest works, computed here; Jev picks the one to show first

The key is read from ~/.config/jev/env at run time and never written anywhere. Every call goes through polite (skill
polite-fetch). Budget: run 1 spent $0.02373; this run stops before any call that would take the two runs past $0.095
(task cap $0.10). Price: $0.042 per million input tokens (corpus/README.md).
"""
import collections, json, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, "research", "jev-query")
sys.path.insert(0, os.path.expanduser("~/dotclaude/skills/polite-fetch/scripts"))
import polite  # noqa: E402  every outside request goes through the shared limiter (skill polite-fetch)

AGENT = "canon-atlas/0.4 (jev-query trial)"
URL = "https://api.typesafe.ai/v1/systemone"
MODEL = "jev-1.14.0"
PRICE = 0.042e-6
RUN1 = json.load(open(os.path.join(HERE, "results-run1.json")))["cost_usd"]
CAP = 0.095 - RUN1
DRY = "--dry" in sys.argv

W = os.path.join(ROOT, "corpus", "work")
NAMES = json.load(open(os.path.join(W, "names-map.json")))
REGIONS = {v["name"]: v["line"] for k, v in sorted(NAMES["regions"].items(), key=lambda kv: int(kv[0]))}
CLUSTERS = {v["name"]: v["line"] for k, v in sorted(NAMES["clusters"].items(), key=lambda kv: int(kv[0]))}
RNAME = {int(k): v["name"] for k, v in NAMES["regions"].items()}
ITEMS = {}
for l in open(os.path.join(ROOT, "corpus", "items.jsonl")):
    r = json.loads(l)
    ITEMS[r["id"]] = r
MAP = {m["id"]: m for m in json.load(open(os.path.join(ROOT, "corpus", "map.json")))["items"]}
PH = sorted([p for p in json.load(open(os.path.join(ROOT, "corpus", "phrases.json")))["phrases"]
             if p["keep"] and p["type"] in ("topic", "product", "method") and p["df"] >= 5], key=lambda p: p["key"])
CHUNKS = [PH[i:i + 250] for i in range(0, len(PH), 250)]
LENSNAME = dict(research="research papers", talks="talks", news="Hacker News stories", yc="YC companies", podcasts="podcast episodes")

INTENT = {
    "find": "Find one specific work, product, company, talk or paper the person already has in mind",
    "explore": "Browse a topic and what is around it, for inspiration",
    "compare": "Compare two things, or two sides such as research and industry",
    "new": "What is new, recent or rising",
    "who": "Who builds it: companies, startups, products",
    "research": "What research papers say about it",
    "gap": "What is missing or understudied: a research or product gap",
}
SOURCE_Q = {
    "research": "Does `query` ask for research papers or what researchers say (CHI, UIST, CSCW, IUI, DIS, arXiv, HCI research)?",
    "talks": "Does `query` ask for conference talks (AI Engineer, Figma Config, Hatch)?",
    "news": "Does `query` ask for Hacker News stories or discussion?",
    "yc": "Does `query` ask for startups, companies or products?",
    "podcasts": "Does `query` ask for podcast episodes?",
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
FACT_RULE = {"who": "companies", "new": "years", "research": "venue", "compare": "lens_mix", "gap": "term", "explore": "term", "find": "region"}


def key():
    s = open(os.path.expanduser("~/.config/jev/env")).read()
    return re.search(r"^\s*(?:export\s+)?(?:JEV|TYPESAFE)_API_KEY\s*=\s*[\"']?([^\"'\s]+)", s, re.M).group(1)


K = None if DRY else key()
LOG = {"calls": [], "input_tokens": 0, "cost_usd": 0.0}


def call(kind, qid, state, questions):
    body = json.dumps({"model": MODEL, "state": state, "questions": questions}).encode()
    est = len(body) / 3.0
    if LOG["cost_usd"] + est * PRICE > CAP:
        sys.exit(f"budget: stopping before {kind} {qid} (this run ${LOG['cost_usd']:.4f}, run 1 ${RUN1})")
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
    """n candidate terms, taken in turn from the fuzzy, nearest and pops lists so the fuzzy noise cannot fill the slots."""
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


def keep(i, flt):
    r = ITEMS[i]
    if flt["lenses"] and r["lens"] not in flt["lenses"]:
        return False
    if flt["year"] and not str(r.get("month") or r.get("date")).startswith(flt["year"]):
        return False
    if flt["venues"] and r["lens"] == "research" and r.get("venue") not in flt["venues"]:
        return False
    if flt["shows"] and not any(str(r.get("source_label", "")).startswith(s) for s in flt["shows"]):
        return False
    return True


def filtered(Q, flt, n):
    """The n nearest works inside the filters: the overall ranking first, then each allowed lens's own ranking."""
    out, seen = [], set()
    pools = [Q["emb"]["rank"]] + [Q["emb"]["rank_lens"][L] for L in (flt["lenses"] or [])]
    for pool in pools:
        for i, z in pool:
            if i not in seen and keep(i, flt):
                out.append((i, z))
                seen.add(i)
    out.sort(key=lambda t: -t[1])
    return [i for i, _ in out[:n]]


BASE_2026 = {}
for L in LENSNAME:
    ws = [r for r in ITEMS.values() if r["lens"] == L and not r.get("twin_of")]
    BASE_2026[L] = sum(1 for r in ws if str(r.get("month") or r.get("date")).startswith("2026")) / len(ws)


def facts(Q, ids):
    """Facts about the filtered nearest works, every number computed here. Jev only picks one."""
    rows = [ITEMS[i] for i in ids]
    n = len(rows)
    if not n:
        return {}
    F = {}
    lc = collections.Counter(r["lens"] for r in rows)
    F["lens_mix"] = f"of the {n} nearest works: " + ", ".join(f"{c} {LENSNAME[L]}" for L, c in lc.most_common())
    rc = collections.Counter(RNAME[MAP[r["id"]]["region"]] for r in rows)
    R, c = rc.most_common(1)[0]
    F["region"] = f"{c} of the {n} sit in the region '{R}'"
    y26 = sum(1 for r in rows if str(r.get("month") or r.get("date")).startswith("2026"))
    base = sum(BASE_2026[r["lens"]] for r in rows) / n
    F["years"] = f"{y26} of the {n} are from 2026; from the same sources, {round(base * 100)}% of all works are from 2026"
    ven = collections.Counter(r.get("venue") for r in rows if r["lens"] == "research")
    if ven:
        v, c = ven.most_common(1)[0]
        F["venue"] = f"the most common research source among them is {v} ({c} of {sum(ven.values())} papers)"
    yc = [r for r in rows if r["lens"] == "yc"]
    if yc:
        F["companies"] = f"{len(yc)} YC companies, the nearest: " + ", ".join(f"{r['title']} ({r['source_label']})" for r in yc[:4])
    hn = [(r.get("hn_points") or 0, r["title"]) for r in rows if r["lens"] == "news"]
    if hn:
        p, t = max(hn)
        F["hn_top"] = f"the most upvoted Hacker News story among them: '{t[:90]}' ({p} points)"
    ip = collections.Counter(k for r in rows for k in IP.get(r["id"], []))
    best = None
    for k, c in ip.most_common(200):
        if c >= 5 and k in PHK and (best is None or c / PHK[k]["df"] > best[1] / PHK[best[0]]["df"]):
            best = (k, c)
    if best:
        F["term"] = f"the term '{PHK[best[0]]['display']}' is in {best[1]} of them, against {PHK[best[0]]['df']} of all works"
    talks = [r for r in rows if r["lens"] == "talks"]
    if talks:
        F["talks"] = f"{len(talks)} conference talks, most from {collections.Counter(r['source_label'] for r in talks).most_common(1)[0][0]}"
    return F


IP = json.load(open(os.path.join(ROOT, "corpus", "item_phrases.json")))
PHK = {p["key"]: p for p in PH}


def main():
    F = json.load(open(os.path.join(HERE, "free.json")))
    out = []
    for Q in F["queries"]:
        q, qid = Q["q"], Q["id"]
        rec = {"id": qid, "q": q, "who": Q["who"]}
        # 1. read
        qs = {"intent": {"type": "choice", "instructions": "What does the person who typed `query` into the search box of a map of AI research, talks, startups and news want?", "criteria": INTENT},
              "time": {"type": "choice", "instructions": "What time does `query` ask about?", "criteria": TIME},
              "region": {"type": "choice", "instructions": "Which region of the map is `query` about?", "criteria": REGIONS},
              "broad": {"type": "noul", "instructions": "Is `query` so broad or ambiguous that it could mean several unrelated topics?"}}
        for L, txt in SOURCE_Q.items():
            qs[f"src_{L}"] = {"type": "noul", "instructions": txt}
        a = call("read", qid, {"query": q}, qs) or {}
        rd = rec["read"] = {k: top(a.get(k), 3) for k in ("intent", "time", "region")}
        rd["broad"] = round(a["broad"]["noul"], 3) if a.get("broad") else None
        rd["sources"] = {L: round(a[f"src_{L}"]["noul"], 3) for L in SOURCE_Q if a.get(f"src_{L}")}
        # 2. filters, in code
        fl = Q["filters"]
        intent = rd["intent"][0] if rd["intent"] else ["explore", 0]
        lenses = set(fl["sources"]) | {L for L, p in rd["sources"].items() if p >= 0.5}
        if intent[0] == "who" and intent[1] >= 0.6:
            lenses.add("yc")
        tim = rd["time"][0] if rd["time"] else ["none", 0]
        year = fl["years"][0] if len(fl["years"]) == 1 else (tim[0] if tim[0] in ("2025", "2026") and tim[1] >= 0.6 else None)
        flt = {"lenses": sorted(lenses), "year": year, "venues": fl["venues"], "shows": fl["shows"],
               "why": {"code": {"sources": fl["sources"], "years": fl["years"], "venues": fl["venues"], "shows": fl["shows"]},
                       "jev": {"sources": sorted(L for L, p in rd["sources"].items() if p >= 0.5), "who->yc": intent[0] == "who" and intent[1] >= 0.6,
                               "year": tim[0] if tim[0] in ("2025", "2026") and tim[1] >= 0.6 else None}}}
        rec["filters"] = flt
        sides = flt["lenses"] if intent[0] == "compare" and len(flt["lenses"]) == 2 else None
        # 3. rank, inside the filters
        cand = interleave(Q["terms"], 60)
        wide = cand + [t for t in Q["terms"] if t not in cand]
        wids = []
        for i in [r["id"] for r in Q["fuzzy"]["works"]] + filtered(Q, flt, 30):
            if i not in wids and keep(i, flt):
                wids.append(i)
        wids = wids[:30]
        wopt = {i: f"{ITEMS[i]['title'][:120]} ({ITEMS[i].get('venue') or ITEMS[i].get('source_label')}, {ITEMS[i].get('month')})" for i in wids}
        qs = {"cluster": {"type": "choice", "instructions": "Which cluster of the map is `query` about?", "criteria": CLUSTERS},
              "adjacent": {"type": "choice", "instructions": "Someone exploring `query` for inspiration wants a related topic they would not have thought to search for. Which term names the most promising such neighbouring topic? It must differ from the query's own topic.",
                           "criteria": {t["display"]: None for t in wide[:200]}}}
        if wopt:
            qs["work"] = {"type": "choice", "instructions": "Which of these works matches `query` best?", "criteria": wopt}
        for i, t in enumerate(cand):
            qs[f"t{i}"] = {"type": "score", "instructions": f"How does the term \"{t['display']}\" relate to what `query` is looking for?", "criteria": TERM_LEVELS}
        a = call("rank", qid, {"query": q}, qs) or {}
        rk = rec["rank"] = {"cluster": top(a.get("cluster"), 4), "adjacent": top(a.get("adjacent"), 6), "work": top(a.get("work"), 3),
                            "n_terms": len(cand), "n_adjacent_pool": len(wide[:200]), "n_works": len(wids)}
        rk["work_titles"] = {w: wopt[w] for w, _ in (rk["work"] or [])}
        rec["terms"] = []
        for i, t in enumerate(cand):
            s = a.get(f"t{i}") or {}
            rec["terms"].append({"term": t["display"], "from": t["from"], "cos": t["cos"], "df": t["df"], "score": round(s.get("score", -1), 3),
                                 "p": [round(s["probabilities"].get(str(k), 0), 3) for k in range(3)] if s.get("probabilities") else None})
        # 4. sweep: the whole phrase vocabulary, then a check of the winners
        qs = {f"c{k}": {"type": "choice", "instructions": "Which of these terms names a topic that someone exploring `query` should look at?",
                        "criteria": {p["display"]: None for p in ch}} for k, ch in enumerate(CHUNKS)}
        a = call("sweep", qid, {"query": q}, qs) or {}
        win = []
        for k in range(len(CHUNKS)):
            for o, p in (top(a.get(f"c{k}"), 2) or []):
                win.append({"term": o, "chunk": k, "p_in_chunk": p})
        in_cand = {t["display"] for t in Q["terms"]}
        qs = {f"w{i}": {"type": "score", "instructions": f"How does the term \"{w['term']}\" relate to what `query` is looking for?", "criteria": TERM_LEVELS}
              for i, w in enumerate(win)}
        a = call("check", qid, {"query": q}, qs) if win else {}
        a = a or {}
        for i, w in enumerate(win):
            s = a.get(f"w{i}") or {}
            w["p"] = [round(s["probabilities"].get(str(k), 0), 3) for k in range(3)] if s.get("probabilities") else None
            w["in_free_candidates"] = w["term"] in in_cand
        rec["sweep"] = win
        # 5. combined view
        ids = filtered(Q, flt, 100)
        fx = facts(Q, ids)
        same = [t["term"] for t in sorted(rec["terms"], key=lambda t: -t["score"]) if t["p"] and t["p"][2] >= 0.5]
        around = [t["term"] for t in sorted(rec["terms"], key=lambda t: -(t["p"][1] if t["p"] else 0)) if t["p"] and t["p"][1] >= 0.5]
        sweep_new = [w["term"] for w in sorted(win, key=lambda w: -(w["p"][1] + w["p"][2] if w["p"] else 0))
                     if w["p"] and w["p"][0] < 0.5 and not w["in_free_candidates"]]
        clus = rk["cluster"] or []
        ask = None
        if rd["broad"] and rd["broad"] >= 0.7 and len(Q["emb"]["regions"]) > 1 and Q["emb"]["regions"][1][1] >= 0.2:
            ask = [Q["emb"]["regions"][0][0], Q["emb"]["regions"][1][0]]  # a "which do you mean?" row: the embedding's two leading regions
        rec["combined"] = {"filters": {k: flt[k] for k in ("lenses", "year", "venues", "shows")}, "sides": sides,
                           "top_works": [f"{ITEMS[i]['lens']}: {ITEMS[i]['title'][:80]}" for i in ids[:6]],
                           "best_work": rk["work"][0] if rk["work"] else None,
                           "same_chips": same[:8], "around_chips": around[:8], "sweep_new": sweep_new[:8],
                           "hidden": [t["term"] for t in rec["terms"] if t["p"] and t["p"][0] >= 0.5],
                           "cluster_chips": [c for c in clus if c[1] >= 0.15], "which_do_you_mean": ask}
        if sides:
            rec["combined"]["per_side"] = {L: [f"{ITEMS[i]['title'][:80]}" for i in filtered(Q, flt | {"lenses": [L]}, 5)] for L in sides}
        if fx:
            a = call("fact", qid, {"query": q, "facts": fx}, {"fact": {"type": "choice", "instructions": "Which of `facts` would the person who searched for `query` find most useful to see first?",
                                                                      "criteria": {k: v for k, v in fx.items()}}}) or {}
            rec["fact"] = top(a.get("fact"), 3)
        rec["facts"] = fx
        rec["fact_rule"] = FACT_RULE.get(intent[0])
        rec["free"] = {"filters": Q["filters"], "corrected": Q["fuzzy"]["corrected"], "fuzzy_all_words": Q["fuzzy"]["n_all_words"],
                       "fuzzy_works": [w["text"][:90] for w in Q["fuzzy"]["works"][:5]], "fuzzy_terms": [w["text"] for w in Q["fuzzy"]["terms"][:6]],
                       "emb_top": [f"{w['lens']}: {w['title'][:80]}" for w in Q["emb"]["top"][:6]],
                       "emb_regions": Q["emb"]["regions"][:3], "emb_clusters": Q["emb"]["clusters"][:3],
                       "terms_near": [t["display"] for t in Q["terms"] if "near" in t["from"]][:10]}
        out.append(rec)
        print(qid, q[:40], "| $", round(LOG["cost_usd"], 5), flush=True)
    calls = [c for c in LOG["calls"] if "ms" in c and not c["error"]]
    lat = {}
    for kind in ("read", "rank", "sweep", "check", "fact"):
        ms = sorted(c["ms"] for c in calls if c["kind"] == kind)
        if ms:
            lat[kind] = {"n": len(ms), "p50": ms[len(ms) // 2], "p90": ms[int(len(ms) * 0.9)], "max": ms[-1],
                         "tokens_median": sorted(c["input_tokens"] for c in calls if c["kind"] == kind)[len(ms) // 2]}
    allms = sorted(c["ms"] for c in calls)
    res = {"made": time.strftime("%Y-%m-%d %H:%M"), "model": MODEL, "dry": DRY, "input_tokens": LOG["input_tokens"],
           "cost_usd": round(LOG["cost_usd"], 5), "cost_per_query_usd": round(LOG["cost_usd"] / max(1, len(out)), 6),
           "cost_run1_usd": RUN1, "cost_both_runs_usd": round(RUN1 + LOG["cost_usd"], 5),
           "latency_ms": lat, "latency_all_p50": allms[len(allms) // 2] if allms else None,
           "errors": [c for c in LOG["calls"] if c.get("error")], "queries": out, "calls": LOG["calls"]}
    json.dump(res, open(os.path.join(HERE, "results.dry.json" if DRY else "results.json"), "w"), ensure_ascii=False, indent=1)
    print("tokens", LOG["input_tokens"], "cost $", round(LOG["cost_usd"], 5), "both runs $", round(RUN1 + LOG["cost_usd"], 5), "latency", lat)


if __name__ == "__main__":
    main()
