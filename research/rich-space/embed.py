"""Embed every corpus item in one or more text shapes with a free local model (fastembed, ONNX on CPU).

  .venv/bin/python -I embed.py MODEL SHAPE [SHAPE ...] [--prefix "clustering: "] [--tag NAME] [--batch 32]

Shapes come from texts.py (title, body, full, eqN, chunks). Writes emb/<tag>-<shape>.npy: rows in corpus/items.jsonl
order, L2-normalised, not centred. `chunks` embeds each body window alone and mean-pools them (items with no body get
their title vector). Timing and peak memory go to emb/<tag>-<shape>.json. Run inside the memory cap:
  systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 .venv/bin/python -I embed.py ...
"""
import argparse, json, os, resource, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import texts as T  # noqa: E402
from fastembed import TextEmbedding  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("model")
ap.add_argument("shapes", nargs="+")
ap.add_argument("--prefix", default="")
ap.add_argument("--tag", default=None)
ap.add_argument("--batch", type=int, default=32)
ap.add_argument("--threads", type=int, default=8)
ap.add_argument("--base", default=None, help="copy emb/<base>-<shape>.npy and re-embed only --lens rows (cheap swaps)")
ap.add_argument("--lens", default=None)
ap.add_argument("--sample", action="store_true", help="embed only the model-comparison sample (spaces.sample_mask)")
a = ap.parse_args()
tag = a.tag or a.model.split("/")[-1]
os.makedirs(os.path.join(HERE, "emb"), exist_ok=True)
items = T.load_items()
if a.sample:
    import spaces as SP
    keep = SP.sample_mask()
    items = [r for r, k in zip(items, keep) if k]
    tag += ".sample"
m = TextEmbedding(model_name=a.model, threads=a.threads)


def run(strings):
    order = np.argsort([len(s) for s in strings])  # similar lengths per batch: far less padding
    out = np.zeros((len(strings), 0), dtype=np.float32)
    vecs = list(m.embed([a.prefix + strings[i] for i in order], batch_size=a.batch))
    out = np.zeros((len(strings), len(vecs[0])), dtype=np.float32)
    out[order] = np.array(vecs, dtype=np.float32)
    return out


for sh in a.shapes:
    t0 = time.time()
    if sh == "chunks":
        parts, owner = [], []
        for n, r in enumerate(items):
            for c in T.chunks(r):
                parts.append(c)
                owner.append(n)
        P = run(parts)
        P /= np.linalg.norm(P, axis=1, keepdims=True)
        E = np.zeros((len(items), P.shape[1]), dtype=np.float32)
        np.add.at(E, np.array(owner), P)
        empty = np.linalg.norm(E, axis=1) == 0
        if empty.any():
            E[empty] = run([T.title(items[i]) for i in np.where(empty)[0]])
        n_strings = len(parts) + int(empty.sum())
    elif a.base:
        E = np.load(os.path.join(HERE, "emb", f"{a.base}-{sh}.npy"))
        rows = [n for n, r in enumerate(items) if r["lens"] == a.lens]
        strs = T.shape(items, sh)
        E[rows] = run([strs[n] for n in rows])
        n_strings = len(rows)
    else:
        E = run(T.shape(items, sh))
        n_strings = len(items)
    E /= np.linalg.norm(E, axis=1, keepdims=True)
    np.save(os.path.join(HERE, "emb", f"{tag}-{sh}.npy"), E)
    meta = {"model": a.model, "prefix": a.prefix, "shape": sh, "rows": len(items), "strings": n_strings,
            "seconds": round(time.time() - t0, 1), "peak_rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024,
            "talk_override": T.OVR_PATH, "overridden_items": len(T.OVR),
            "hn_mode": T.HN_MODE, "hn_items_with_text": len(T.HN),
            "talk_mode": T.TALK_MODE, "talk_abstracts_used": len(T.TALK_ABS), "base": a.base, "lens": a.lens}
    json.dump(meta, open(os.path.join(HERE, "emb", f"{tag}-{sh}.json"), "w"), indent=1)
    print(json.dumps(meta), flush=True)
if not a.sample:
    json.dump([r["id"] for r in items], open(os.path.join(HERE, "emb", "ids.json"), "w"))
