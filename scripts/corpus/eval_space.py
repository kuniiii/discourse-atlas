"""Compare map spaces: how often an item's 15 nearest neighbours (a) share its old theme (same lens; round 1's
measure), (b) come from another lens, (c) share at least one kept topic phrase with it (a model-free measure).
Writes corpus/work/space_eval.json.

  .venv/bin/python -I scripts/corpus/eval_space.py space-gemma-rich-full-coral0.3.npy   # the map's space since 3 Dec 2026
Give it a space as the map uses it (centred, or centred and CORAL-mapped): it scores the file as it is."""
import json, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W = os.path.join(ROOT, "corpus", "work")
items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
ip = json.load(open(os.path.join(ROOT, "corpus", "item_phrases.json")))
P = {p["key"]: p for p in json.load(open(os.path.join(ROOT, "corpus", "phrases.json")))["phrases"]}
topics = [set(k for k in ip.get(r["id"], []) if P[k]["type"] == "topic" and P[k]["df"] < 400) for r in items]
lens = np.array([r["lens"] for r in items]); theme = [r.get("theme_old") for r in items]
K = 15
rng = np.random.default_rng(0)
res = {}
for name in sys.argv[1:]:
    E = np.load(os.path.join(W, name))
    _idf = os.path.join(W, name[:-4] + ".ids.json")  # a space's own row ids (make_space.py), else the shared file
    _ids = json.load(open(_idf if os.path.exists(_idf) else os.path.join(W, "emb-ids.json"))); _row = {i: n for n, i in enumerate(_ids)}
    E = E[[_row[r["id"]] for r in items]]
    E = E.astype(np.float32)
    twin = np.array([bool(r.get("twin_of")) for r in items])
    out = {"theme_same_lens": {}, "other_lens": {}, "share_phrase": {}, "share_phrase_random": {}}
    for L in ["talks", "research", "news", "yc", "podcasts"]:
        idx = np.where(lens == L)[0]
        Srow = E[idx] @ E.T  # one lens at a time: a full matrix would not fit in memory
        Srow[np.arange(len(idx)), idx] = -9
        Srow[:, twin] = -9  # a preprint is its venue paper's twin, not a neighbour
        # same-lens neighbours for theme agreement (old items only)
        sub = Srow[:, idx]
        nn = np.argpartition(-sub, K, axis=1)[:, :K]
        agree = [np.mean([theme[idx[j]] == theme[i] for j in row]) for i, row in zip(idx, nn) if theme[i]]
        out["theme_same_lens"][L] = round(float(np.mean(agree)), 3) if agree else None
        nn_all = np.argpartition(-Srow, K, axis=1)[:, :K]
        del Srow, sub
        out["other_lens"][L] = round(float(np.mean(lens[nn_all] != L)), 3)
        sp = [np.mean([bool(topics[i] & topics[j]) for j in row]) for i, row in zip(idx, nn_all) if topics[i]]
        out["share_phrase"][L] = round(float(np.mean(sp)), 3)
        rnd = [np.mean([bool(topics[i] & topics[j]) for j in rng.choice(len(items), K)]) for i in idx if topics[i]]
        out["share_phrase_random"][L] = round(float(np.mean(rnd)), 3)
    res[name] = out
    print(name, json.dumps(out))
json.dump(res, open(os.path.join(W, "space_eval.json"), "w"), indent=1)
