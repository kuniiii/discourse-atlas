"""Compare models on a fixed sample (spaces.sample_mask: 600 talks, 1,500 papers, 900 news, 600 YC, all 184 podcasts),
for models too slow to embed the whole corpus on this CPU. Every model is scored on the same rows; a model embedded on
the whole corpus is cut to the sample. Neighbours are found within the sample only, so the numbers are lower-density
than results.json and compare only with each other. Writes results_sample.json.

  .venv/bin/python -I eval_sample.py
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spaces as S  # noqa: E402

S.restrict(S.sample_mask())
R = {"_n": S.N, "_random": S.random_baseline()}
for m in ["bge-base", "nomic-v1.5", "gemma-300m", "mxbai-large"]:
    for sh in ["title", "full"]:
        src = next((s for s in (f"{m}-{sh}", f"{m}.sample-{sh}") if os.path.exists(os.path.join(HERE, "emb", s + ".npy"))), None)
        if not src:
            continue
        for tf in (["centre"] if sh == "title" else ["centre", "coral"]):
            name = f"{m} {sh} {tf}"
            res, _ = S.score(S.Space({"src": src, "tf": tf}).X)
            R[name] = {"src": src, "tf": tf, "scores": res}
            r, a = res["research"], res["all"]
            print(f"{name:28} paper xlens {r['other_lens']:.3f} phrase {r['phrase']:.3f} region {r['region']:.3f} | "
                  f"all xlens {a['other_lens']:.3f} region {a['region']:.3f} lift {a['region_lift']:.2f} useful {a['useful_mix']:.3f}", flush=True)
json.dump(R, open(os.path.join(HERE, "results_sample.json"), "w"), indent=1)
