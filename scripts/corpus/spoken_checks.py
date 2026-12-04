"""Checks after adding spoken sources (the Fable advisor's list in research/spoken.md). Writes corpus/work/spoken_checks.json.
"Before" values were computed on 1 Dec 2026 by the advisor on the corpus before spoken sources (talks titles only)."""
import collections, itertools, json, os, statistics
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
C = lambda *p: os.path.join(ROOT, "corpus", *p)
items = {json.loads(l)["id"]: json.loads(l) for l in open(C("items.jsonl"))}
P = {p["key"]: p for p in json.load(open(C("phrases.json")))["phrases"]}
kept = {k: p for k, p in P.items() if p["keep"]}
CU = json.load(open(C("currents.json")))
M = json.load(open(C("map.json")))
out = {"before": {"phrase_links_share": {"research": 0.75, "yc": 0.18, "talks": 0.036, "news": 0.030},
                  "pair_share": {"research": 0.845, "yc": 0.147, "news": 0.005, "talks": 0.003},
                  "currents_with_10_talks": "4 of 56", "talks_in_any_current": 0.18, "kept_phrases_per_talk": 1.0}}

links = collections.Counter(items[i]["lens"] for p in kept.values() for i in p["ids"])
tot = sum(links.values())
out["phrase_links_share"] = {L: round(n / tot, 3) for L, n in links.most_common()}
per_item = collections.Counter(i for p in kept.values() for i in p["ids"])
for L in ("talks", "podcasts"):
    ids = [i for i, it in items.items() if it["lens"] == L]
    out[f"kept_phrases_per_{L}"] = {"median": statistics.median(per_item.get(i, 0) for i in ids),
                                    "none": round(sum(1 for i in ids if not per_item.get(i)) / len(ids), 3),
                                    "over_15": sum(1 for i in ids if per_item.get(i, 0) > 15)}
pod = {i for i, it in items.items() if it["lens"] == "podcasts"}
with_pod = [k for k, p in kept.items() if set(p["ids"]) & pod]
pod_only = [k for k, p in kept.items() if set(p["ids"]) <= pod]
out["kept_phrases_with_podcasts"] = len(with_pod)
out["kept_phrases_podcast_only"] = {"n": len(pod_only), "sample": sorted(pod_only, key=lambda k: -P[k]["df"])[:25],
                                    "in_two_shows": sum(1 for k in pod_only if len({items[i]["source"] for i in P[k]["ids"]}) >= 2)}
dom = []
for k in with_pod:
    b = [i for i in P[k]["ids"] if items[i]["lens"] in ("talks", "podcasts", "news", "yc")]
    shows = collections.Counter(items[i]["source"] for i in b if items[i]["lens"] == "podcasts")
    if b and shows and shows.most_common(1)[0][1] / len(b) > 0.5 and len(b) >= 3:
        dom.append((k, shows.most_common(1)[0][0], len(b)))
out["phrases_over_half_one_show"] = {"n": len(dom), "examples": dom[:15]}
# pairs that build the currents, by lens (podcasts do not vote, so they should be 0)
keys = set(CU and [k for c in CU["communities"] for k in c["phrases"]])
pairs = collections.Counter()
by = collections.defaultdict(list)
for k in keys:
    for i in P[k]["ids"]:
        by[i].append(k)
for i, ks in by.items():
    n = len(ks) * (len(ks) - 1) // 2
    if items[i]["lens"] != "podcasts":
        pairs[items[i]["lens"]] += n
pt = sum(pairs.values())
out["pair_share"] = {L: round(n / pt, 4) for L, n in pairs.most_common()}
out["currents"] = {"n": len(CU["communities"]),
                   "with_10_talks": sum(1 for c in CU["communities"] if c["lens"].get("talks", 0) >= 10),
                   "with_10_podcasts": sum(1 for c in CU["communities"] if c["lens"].get("podcasts", 0) >= 10),
                   "talks_in_any_current": round(len({i for c in CU["communities"] for i in c["ids"] if items[i]["lens"] == "talks"}) / sum(1 for it in items.values() if it["lens"] == "talks"), 3),
                   "podcasts_in_any_current": round(len({i for c in CU["communities"] for i in c["ids"] if i in pod}) / max(1, len(pod)), 3),
                   "one_show_over_half": [c["id"] for c in CU["communities"]
                                          if (lambda s: s and s.most_common(1)[0][1] > 0.5 * c["n_items"])(collections.Counter(items[i]["source"] for i in c["ids"] if i in pod))]}
# map: podcast dots' neighbours
mi = {m["id"]: m for m in M["items"]}
same, other = [], []
for i in pod:
    nn = mi[i]["nn"][:8]
    same.append(np.mean([items[j]["lens"] == "podcasts" and items[j]["source"] == items[i]["source"] for j in nn]))  # a Latent Space newsletter post is not the show
    other.append(np.mean([items[j]["lens"] != "podcasts" for j in nn]))
out["map_podcast_neighbours"] = {"same_show_of_8": round(float(np.mean(same)), 3), "other_lens_of_8": round(float(np.mean(other)), 3)}
reg = collections.defaultdict(collections.Counter)
for m in M["items"]:
    reg[m["region"]][items[m["id"]]["lens"]] += 1
out["regions_over_40pct_podcasts"] = [r for r, c in reg.items() if c["podcasts"] > 0.4 * sum(c.values())]
out["podcasts_also_in_news"] = sum(1 for i in pod if items[i].get("also_in"))
speakers = {s.lower() for it in items.values() if it["lens"] == "talks" for s in (it.get("speakers") or []) if s}
out["podcast_guests_who_are_talk_speakers"] = sum(1 for i in pod if any((g or "").lower() in speakers for g in (items[i].get("speakers") or [])))
allp = json.load(open(C("raw", "spoken", "podcast-episodes-all.json")))["all"]
out["ai_filter_per_show"] = {s: {"episodes": sum(1 for e in allp if e["source"] == s), "ai": sum(1 for e in allp if e["source"] == s and e["ai"]),
                                 "kept": sum(1 for i in pod if items[i]["source"] == s)} for s in sorted({e["source"] for e in allp})}
json.dump(out, open(C("work", "spoken_checks.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in out.items() if k != "before"}, ensure_ascii=False)[:3000])
