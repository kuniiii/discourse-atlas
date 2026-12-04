"""Recompute A's measurement numbers from its saved Jev answers (no Jev calls): repeat and paraphrase agreement.

Options are compared by position (the paraphrased codebook keeps the order of the regions).
"""
import json, os
import numpy as np
from sklearn.metrics import adjusted_rand_score

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "alternatives", "A-codebook-jev", "out")


def load(f):
    a = json.load(open(os.path.join(OUT, f)))["answers"]
    return {h: np.array(list(v["p"].values()), float) for h, v in a.items()}


main, rep, para = load("jev-main.json"), load("jev-repeat.json"), load("jev-para.json")
res = {}
for name, other in (("repeat", rep), ("paraphrase", para)):
    hs = [h for h in other if h in main]
    A = np.stack([main[h] / main[h].sum() for h in hs])
    B = np.stack([other[h] / other[h].sum() for h in hs])
    res[name] = {"n": len(hs), "top1_same": round(float((A.argmax(1) == B.argmax(1)).mean()), 3),
                 "ari": round(float(adjusted_rand_score(A.argmax(1), B.argmax(1))), 3),
                 "tv": round(float(0.5 * np.abs(A - B).sum(1).mean()), 3)}
P = np.stack(list(main.values()))
P = P / P.sum(1, keepdims=True)
top = np.sort(P, 1)[:, ::-1]
res["main"] = {"n": len(P), "top_ge_0.9": round(float((top[:, 0] >= 0.9).mean()), 3),
               "top_lt_0.5": round(float((top[:, 0] < 0.5).mean()), 3),
               "second_ge_0.2": round(float((top[:, 1] >= 0.2).mean()), 3),
               "none_top": round(float((P.argmax(1) == P.shape[1] - 1).mean()), 4)}
print(json.dumps(res, indent=1))
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_A_jev.json"), "w"), indent=1)
