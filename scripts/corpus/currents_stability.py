"""How stable are the bottom-up currents, and how much do the method's choices move them?

The reference is build_currents.py's consensus: 30 runs, each with its own quarter-balanced draw of 1,500 arXiv papers,
fractional counting, podcasts, HN titles and preprints of venue papers not voting. Each test rebuilds currents one
way and compares with the reference by adjusted Rand index over the phrases (1 = identical):
  resample   five random 90% samples of the always-voting items (venues, talks, YC), same arXiv draws
  draw       three consensus builds with other sets of 30 arXiv draws
  uncapped   every arXiv paper votes (one graph, 30 seeds)
  no_arxiv   no arXiv paper votes (one graph, 30 seeds)
  whole      whole counting instead of fractional (30 draws)
If a choice moves the currents no more than resampling does, it does not matter much. Writes
corpus/work/currents_stability.json."""
import json, os, sys, random
import networkx as nx
from sklearn.metrics import adjusted_rand_score
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_currents import consensus, consensus_draws, base_voters, build_graph, RUNS

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ITEMS = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))}
P = {p["key"]: p for p in json.load(open(os.path.join(ROOT, "corpus", "phrases.json")))["phrases"]}
voter = lambda i: ITEMS[i]["lens"] != "podcasts" and ITEMS[i].get("source_group") != "Hacker News" and ITEMS[i].get("in_fit", True)
keys = [k for k, p in P.items() if p["keep"] and p["type"] in ("topic", "product") and 6 <= sum(1 for i in p["ids"] if voter(i)) < 600]
RES = 3.0
SEEDS = [f"run{n}" for n in range(RUNS)]
labels = lambda comms: {k: n for n, c in enumerate(comms) for k in c}


def ari(ref, other):
    common = sorted(set(ref) & set(other))
    return round(adjusted_rand_score([ref[k] for k in common], [other[k] for k in common]), 3)


ref = labels(consensus_draws(ITEMS, P, keys, RES, SEEDS)[0])
base = sorted(base_voters(ITEMS))
arx = {i for i, r in ITEMS.items() if r.get("venue") == "arXiv cs.HC" and not r.get("twin_of")}
out = {"resample": [], "draw": []}
for b in range(5):
    keep = set(random.Random(100 + b).sample(base, int(0.9 * len(base))))
    out["resample"].append(ari(ref, labels(consensus_draws(ITEMS, P, keys, RES, SEEDS, base=keep)[0])))
    print("resample", b, out["resample"][-1], flush=True)
for d in range(3):
    out["draw"].append(ari(ref, labels(consensus_draws(ITEMS, P, keys, RES, [f"alt{d}run{n}" for n in range(RUNS)])[0])))
    print("other draws", d, out["draw"][-1], flush=True)
out["uncapped"] = ari(ref, labels(consensus(build_graph(P, keys, set(base) | arx), RES)[0])); print("uncapped", out["uncapped"], flush=True)
out["no_arxiv"] = ari(ref, labels(consensus(build_graph(P, keys, set(base)), RES)[0])); print("no arXiv", out["no_arxiv"], flush=True)
out["whole"] = ari(ref, labels(consensus_draws(ITEMS, P, keys, RES, SEEDS, fractional=False)[0])); print("whole counting", out["whole"], flush=True)
out["mean"] = {k: round(sum(v) / len(v), 3) for k, v in out.items() if isinstance(v, list) and v}
json.dump(out, open(os.path.join(ROOT, "corpus", "work", "currents_stability.json"), "w"), indent=1)
print(out["mean"], {k: out[k] for k in ("uncapped", "no_arxiv", "whole")})
