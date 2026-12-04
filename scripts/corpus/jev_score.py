"""Score the Jev trial. Gold = items where two independent Opus passes agree. Contenders: Jev (top probability),
a free local classifier (logistic regression on bge-small embeddings of title + text, 5-fold cross-validation on the
gold items), a rule (ai_role only: code's AI flag and whether AI words are in the title) and the majority class.
Drop rules set before the run (advisor, 1 Dec 2026): Jev is dropped if it beats the local classifier by under
5 points, agrees with gold under 80%, flips over 5% on repeat or shuffle, or its confident half is under 15 points
more accurate than its other half. Writes corpus/work/jev-trial/result.json."""
import json, os, re, collections
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import KFold

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, "corpus", "work", "jev-trial")
items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
pos = {r["id"]: i for i, r in enumerate(items)}
# The trial ran on 1 Dec 2026 against the corpus before deduplication; result.json is the record. Rerunning needs
# that corpus order (emb-bge-small-en-v1.5-long.6724rows.npy rows follow it), so this script is kept for reading.
E = np.load(os.path.join(ROOT, "corpus", "work", "emb-bge-small-en-v1.5-long.6724rows.npy"))
_ids = json.load(open(os.path.join(ROOT, "corpus", "work", "emb-ids.json"))); E = E[[{i: n for n, i in enumerate(_ids)}[r["id"]] for r in items]]
S = json.load(open(os.path.join(T, "sample.json")))
A, B = (json.load(open(os.path.join(T, f"gold-{t}.json"))) for t in "AB")
J = {p: json.load(open(os.path.join(T, f"jev-{p}.json"))) for p in ("plain", "repeat", "shuffled")}
TITLE_AI = re.compile(r"\b(AI|LLMs?|agents?|agentic|GPT|ChatGPT|Claude|generative|language models?|chatbots?|copilot)\b", re.I)


def top(p, iid, q):
    a = J[p]["answers"].get(iid, {}).get("answers", {}).get(q)
    if not a or not a.get("probabilities"):
        return None, None
    k, v = max(a["probabilities"].items(), key=lambda x: x[1])
    return k, v


res = {"cost_usd": round(sum(J[p]["cost_usd"] for p in J), 4), "input_tokens": sum(J[p]["input_tokens"] for p in J), "questions": {}}
for q, d in S["questions"].items():
    ids = [it["id"] for it in S["items"] if (d["all"] or it["lens"] == "research") and it["id"] in pos]
    agree = [i for i in ids if A[i].get(q) and A[i].get(q) == B[i].get(q)]
    gold = {i: A[i][q] for i in agree}
    jp = {i: top("plain", i, q) for i in agree}
    acc_j = np.mean([jp[i][0] == gold[i] for i in agree])
    flips_rep = np.mean([top("plain", i, q)[0] != top("repeat", i, q)[0] for i in ids])
    flips_shuf = np.mean([top("plain", i, q)[0] != top("shuffled", i, q)[0] for i in ids])
    conf = sorted(agree, key=lambda i: -(jp[i][1] or 0))
    half = len(conf) // 2
    acc_hi = np.mean([jp[i][0] == gold[i] for i in conf[:half]]); acc_lo = np.mean([jp[i][0] == gold[i] for i in conf[half:]])
    X = np.array([E[pos[i]] for i in agree]); y = np.array([gold[i] for i in agree])
    pred = np.empty(len(y), dtype=object)
    for tr, te in KFold(5, shuffle=True, random_state=0).split(X):
        if len(set(y[tr])) < 2:
            pred[te] = y[tr][0]; continue
        m = LogisticRegression(max_iter=2000, C=4.0).fit(X[tr], y[tr]); pred[te] = m.predict(X[te])
    acc_l = float(np.mean(pred == y))
    maj = collections.Counter(y).most_common(1)[0]
    out = {"items": len(ids), "opus_agree": round(len(agree) / len(ids), 3), "gold_items": len(agree),
           "gold_classes": dict(collections.Counter(y)), "majority": round(maj[1] / len(y), 3),
           "jev": round(float(acc_j), 3), "local": round(acc_l, 3), "jev_flip_repeat": round(float(flips_rep), 3),
           "jev_flip_shuffled": round(float(flips_shuf), 3), "jev_confident_half": round(float(acc_hi), 3), "jev_other_half": round(float(acc_lo), 3)}
    if q == "ai_role":
        rule = {}
        for i in agree:
            r = items[pos[i]]
            rule[i] = "none" if not r["ai"] else ("subject" if TITLE_AI.search(r["title"]) or r["lens"] in ("talks",) else "component")
        out["rule"] = round(float(np.mean([rule[i] == gold[i] for i in agree])), 3)
    out["drop_if"] = {"beats local by < 5 points": out["jev"] - out["local"] < 0.05, "gold agreement < 80%": out["jev"] < 0.8,
                      "flips > 5%": max(out["jev_flip_repeat"], out["jev_flip_shuffled"]) > 0.05,
                      "confident half < 15 points better": out["jev_confident_half"] - out["jev_other_half"] < 0.15}
    res["questions"][q] = out
    print(q, json.dumps(out))
res["verdict"] = {q: ("drop" if any(o["drop_if"].values()) else "keep") for q, o in res["questions"].items()}
print("cost $", res["cost_usd"], "tokens", res["input_tokens"], "verdict", res["verdict"])
json.dump(res, open(os.path.join(T, "result.json"), "w"), indent=1)
