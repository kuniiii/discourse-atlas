"""Write the recommended rich-text space to map/space.npy for the map build (build_map_rich.py).

  .venv/bin/python -I map/make_space.py [SRC] [TF]      defaults: gemma-rich-full coral0.3   (run from research/rich-space)

The space is spaces.Space({"src": SRC, "tf": TF}): each lens centred on its in_fit items, then (coral*) each lens's
covariance matched to the pooled one, then unit length. Rows in corpus/items.jsonl order (emb/ids.json checked by
spaces.py). Also writes map/space_tf.npz (the lens centres and per-lens maps, so a free query can be placed "as if" it
were an item of each lens) and map/space.json (what was used).
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import spaces as S  # noqa: E402

src = sys.argv[1] if len(sys.argv) > 1 else "gemma-rich-full"
tf = sys.argv[2] if len(sys.argv) > 2 else "coral0.3"
sp = S.Space({"src": src, "tf": tf})
out = os.path.join(HERE, "map")
np.save(os.path.join(out, "space.npy"), sp.X.astype(np.float32))
d = sp.X.shape[1]
np.savez(os.path.join(out, "space_tf.npz"), lenses=np.array(S.LENSES),
         mu=np.stack([np.asarray(sp.mu[L], dtype=np.float32) for L in S.LENSES]),
         M=np.stack([sp.M.get(L, np.eye(d, dtype=np.float32)) for L in S.LENSES]))
meta = {"src": f"emb/{src}.npy", "src_meta": json.load(open(os.path.join(HERE, "emb", src + ".json"))), "tf": tf,
        "how": "each lens minus its mean over in_fit items; coralA: then each lens times inv_sqrt(cov_L shrunk A toward pooled) "
               "@ sqrt(cov_pooled), fitted on in_fit; then unit length",
        "rows": int(sp.X.shape[0]), "dims": int(d)}
json.dump(meta, open(os.path.join(out, "space.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in meta.items() if k != "src_meta"}))
