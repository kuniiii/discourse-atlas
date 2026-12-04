"""The flaneur test in one small step: would Jev rate "multiplayer" terms as neighbours of Peter's seed query if they were
among the candidates, and where do those terms sit in the free side's ranking? One Jev call (about 700 tokens).

  .venv/bin/python -I research/jev-query/probe_multiplayer.py      appends the call to results.json under "extra"

Free side: each of the 3,475 phrase-map phrases ranked by cosine to the centroid of the seed's 30 nearest works (as
prep.py does). The key is read from ~/.config/jev/env at run time; the call goes through polite.
"""
import json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.expanduser("~/dotclaude/skills/polite-fetch/scripts"))
import polite  # noqa: E402
from trial import TERM_LEVELS, key, MODEL, URL, AGENT, PRICE  # noqa: E402  (importing trial reads the key only in main paths)

W = os.path.join(ROOT, "corpus", "work")
SEED = "interfaces for agentic development environments"
TERMS = ["multiplayer agents", "multiplayer", "agent collaboration", "human-agent collaboration", "multi-agent systems", "real-time collaboration", "pair programming"]

items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
ids = json.load(open(os.path.join(W, "space-gemma-rich-full-coral0.3.ids.json")))
row = {i: n for n, i in enumerate(ids)}
S = np.load(os.path.join(W, "space-gemma-rich-full-coral0.3.npy"))
idx = {r["id"]: n for n, r in enumerate(items)}
work = {r["id"] for r in items if not r.get("twin_of")}
PH = [p for p in json.load(open(os.path.join(ROOT, "corpus", "phrases.json")))["phrases"]
      if p["keep"] and p["type"] in ("topic", "product", "method") and p["df"] >= 5]
pv = np.stack([S[[row[i] for i in p["ids"] if i in work]].mean(0) for p in PH])
pv /= np.linalg.norm(pv, axis=1, keepdims=True)
F = json.load(open(os.path.join(HERE, "free.json")))
Q = [q for q in F["queries"] if q["q"] == SEED][0]
cen = S[[row[i] for i, _ in Q["emb"]["rank"][:30]]].mean(0)
cen /= np.linalg.norm(cen)
order = np.argsort(-(pv @ cen))
rank = {PH[k]["display"]: n + 1 for n, k in enumerate(order)}
free = {t: rank.get(t) for t in TERMS}
print("free-side rank among 3,475 phrases (1 = nearest the seed's 30 nearest works):", free)

body = json.dumps({"model": MODEL, "state": {"query": SEED}, "questions": {
    f"t{i}": {"type": "score", "instructions": f"How does the term \"{t}\" relate to what `query` is looking for?", "criteria": TERM_LEVELS}
    for i, t in enumerate(TERMS)}}).encode()
t0 = time.time()
res = json.loads(polite.get(URL, agent=AGENT, data=body, method="POST", timeout=60,
                            headers={"Authorization": f"Bearer {key()}", "Content-Type": "application/json"}))
ms = round((time.time() - t0) * 1000)
tok = res["usage"]["input_tokens"]
jev = {t: [round(res["answers"][f"t{i}"]["probabilities"].get(str(k), 0), 3) for k in range(3)] for i, t in enumerate(TERMS)}
print("Jev [unrelated, neighbouring, same]:", jev, "| ms", ms, "tokens", tok)
R = json.load(open(os.path.join(HERE, "results.json")))
R.setdefault("extra", []).append({"what": "multiplayer probe on the seed query", "seed": SEED, "free_rank_of_3475": free, "jev_levels": jev,
                                  "call": {"kind": "probe", "ms": ms, "input_tokens": tok, "cost_usd": round(tok * PRICE, 7)}})
R["cost_extra_usd"] = round(sum(e["call"]["cost_usd"] for e in R["extra"]), 7)
R["cost_total_usd"] = round(R["cost_both_runs_usd"] + R["cost_extra_usd"], 5)
json.dump(R, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=1)
print("total cost so far $", R["cost_total_usd"])
