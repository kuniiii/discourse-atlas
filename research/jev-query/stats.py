"""Every number in notes.md, computed from results-run1.json, results.json and verdicts.json. Writes stats.json.

  python3 -I research/jev-query/stats.py
"""
import collections, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
R1 = json.load(open(os.path.join(HERE, "results-run1.json")))
R2 = json.load(open(os.path.join(HERE, "results.json")))
V = json.load(open(os.path.join(HERE, "verdicts.json")))
F = {q["id"]: q for q in json.load(open(os.path.join(HERE, "free.json")))["queries"]}
S = {}


def pct(a, b):
    return f"{a} of {b}"


# cost and latency
calls = [c for c in R1["calls"] + R2["calls"] + [e["call"] for e in R2.get("extra", [])] if "ms" in c and not c.get("error")]
ms = sorted(c["ms"] for c in calls)
S["calls"] = len(calls)
S["cost_usd"] = {"run1": R1["cost_usd"], "run2": R2["cost_usd"], "extra": R2.get("cost_extra_usd", 0), "total": R2.get("cost_total_usd")}
S["tokens"] = R1["input_tokens"] + R2["input_tokens"] + sum(e["call"]["input_tokens"] for e in R2.get("extra", []))
S["latency_all"] = {"p50": ms[len(ms) // 2], "p90": ms[int(len(ms) * 0.9)], "max": ms[-1], "min": ms[0]}
S["latency_by_kind"] = {**{f"run1 {k}": v for k, v in R1["latency_ms"].items()}, **{f"run2 {k}": v for k, v in R2["latency_ms"].items()}}
per = collections.defaultdict(list)
for c in R2["calls"]:
    per[c["q"]].append(c)
chain = sorted(sum(c["ms"] for c in cs if c["kind"] in ("read", "rank")) for cs in per.values())
S["read_then_rank_ms_p50"] = chain[len(chain) // 2]
full = sorted(sum(c["ms"] for c in cs) for cs in per.values())
S["all_five_calls_sequential_ms_p50"] = full[len(full) // 2]
S["cost_per_query_usd"] = {k: round(sorted(c["input_tokens"] for c in R2["calls"] if c["kind"] == k)[15] * 0.042e-6, 6) for k in ("read", "rank", "sweep", "check", "fact")}

# region and cluster: Jev against the embedding's vote of the 50 nearest works
reg_agree = sum(1 for q in R2["queries"] if q["read"]["region"][0][0] == F[q["id"]]["emb"]["regions"][0][0])
clu_agree = sum(1 for q in R2["queries"] if q["rank"]["cluster"][0][0] == F[q["id"]]["emb"]["clusters"][0][0])
S["region_jev_vs_embedding_top1"] = pct(reg_agree, 30)
S["cluster_jev_vs_embedding_top1"] = pct(clu_agree, 30)
S["region_disagreements"] = [(q["id"], q["q"], q["read"]["region"][0], F[q["id"]]["emb"]["regions"][0]) for q in R2["queries"]
                             if q["read"]["region"][0][0] != F[q["id"]]["emb"]["regions"][0][0]]
S["region_top1_p_median"] = sorted(q["read"]["region"][0][1] for q in R2["queries"])[15]
S["region_top1_p_ge_0.9"] = pct(sum(1 for q in R2["queries"] if q["read"]["region"][0][1] >= 0.9), 30)
# stability (run 1): the same question with the options in reverse order
rf = [q for q in R1["queries"] if q["read"]["region"][0][0] != q["shuffle"]["region"][0][0]]
cf = [q for q in R1["queries"] if q["rank"]["cluster"][0][0] != q["shuffle"]["cluster"][0][0]]
S["shuffle_region_flips"] = pct(len(rf), 30)
S["shuffle_region_flip_cases"] = [(q["id"], q["read"]["region"][:2], q["shuffle"]["region"]) for q in rf]
S["shuffle_cluster_flips"] = pct(len(cf), 30)
S["shuffle_cluster_flip_cases"] = [(q["id"], q["rank"]["cluster"][:2], q["shuffle"]["cluster"]) for q in cf]
same_reg = [q for q in R1["queries"] if q["read"]["region"][0][0] == [x for x in R2["queries"] if x["id"] == q["id"]][0]["read"]["region"][0][0]]
S["region_same_top1_run1_vs_run2"] = pct(len(same_reg), 30)

# sources: run 1 asked one Choice, run 2 one yes/no per source; code's regex is the reference where it fires
src1, src2 = [], []
for q1, q2 in zip(R1["queries"], R2["queries"]):
    code = set(F[q1["id"]]["filters"]["sources"])
    c1 = q1["read"]["source"][0]
    j1 = {c1[0]} if c1[0] != "any" and c1[1] >= 0.6 else set()
    j2 = {L for L, p in q2["read"]["sources"].items() if p >= 0.5}
    src1.append((q1["id"], sorted(code), sorted(j1)))
    src2.append((q2["id"], sorted(code), sorted(j2), {L: p for L, p in q2["read"]["sources"].items() if p >= 0.2}))
S["source_choice_run1"] = {"agree_with_code": pct(sum(1 for i, c, j in src1 if set(c) == set(j)), 30),
                           "differ": [x for x in src1 if set(x[1]) != set(x[2])]}
S["source_nouls_run2"] = {"agree_with_code": pct(sum(1 for i, c, j, p in src2 if set(c) == set(j)), 30),
                          "differ": [x for x in src2 if set(x[1]) != set(x[2])]}

# intent
S["intent_top1"] = dict(collections.Counter(q["read"]["intent"][0][0] for q in R2["queries"]))
S["intent_by_query"] = {q["id"]: q["read"]["intent"][0] for q in R2["queries"]}
S["broad_ge_0.7"] = [(q["id"], q["q"], q["read"]["broad"]) for q in R2["queries"] if q["read"]["broad"] >= 0.7]

# term scores (run 2): 60 candidates per query
lv = collections.Counter()
by_src = collections.defaultdict(lambda: collections.Counter())
for q in R2["queries"]:
    for t in q["terms"]:
        if not t["p"]:
            continue
        k = max(range(3), key=lambda i: t["p"][i])
        lv[k] += 1
        for f in t["from"]:
            by_src[f][k] += 1
S["term_scores"] = {"scored": sum(lv.values()), "top_level": {"unrelated": lv[0], "neighbouring": lv[1], "same": lv[2]},
                    "unrelated_share_by_origin": {f: f"{c[0]} of {sum(c.values())}" for f, c in by_src.items()}}
S["hidden_per_query"] = {q["id"]: len(q["combined"]["hidden"]) for q in R2["queries"]}

# sweep
sw_new, sw_ok = [], []
for q in R2["queries"]:
    ok = [w for w in q["sweep"] if w["p"] and w["p"][0] < 0.5]
    sw_ok.append(len(ok))
    sw_new.append(sum(1 for w in ok if not w["in_free_candidates"]))
S["sweep"] = {"winners_per_query": len(R2["queries"][0]["sweep"]), "not_unrelated_median": sorted(sw_ok)[15],
              "not_unrelated_and_new_median": sorted(sw_new)[15], "not_unrelated_and_new_total": sum(sw_new)}

# fact pick
agree = sum(1 for q in R2["queries"] if q.get("fact") and q["fact"][0][0] == q["fact_rule"])
S["fact_jev_equals_intent_rule"] = pct(agree, sum(1 for q in R2["queries"] if q.get("fact")))
S["fact_top_p_median"] = sorted(q["fact"][0][1] for q in R2["queries"] if q.get("fact"))[15]
S["fact_picks"] = dict(collections.Counter(q["fact"][0][0] for q in R2["queries"] if q.get("fact")))

# best work
S["best_work_p_median"] = sorted(q["rank"]["work"][0][1] for q in R2["queries"] if q["rank"]["work"])[15]

# verdicts (Claude's judgement per query and per part, see verdicts.json)
parts = collections.defaultdict(collections.Counter)
for v in V["queries"]:
    for part, val in v["parts"].items():
        parts[part][val] += 1
S["verdicts"] = {p: dict(c) for p, c in parts.items()}
S["verdicts_overall"] = dict(collections.Counter(v["overall"] for v in V["queries"]))
S["multiplayer_probe"] = R2.get("extra")

json.dump(S, open(os.path.join(HERE, "stats.json"), "w"), ensure_ascii=False, indent=1)
for k, v in S.items():
    if k not in ("multiplayer_probe",):
        print(k, ":", json.dumps(v, ensure_ascii=False)[:600])
