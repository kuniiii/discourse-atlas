"""Embeddings for the free twin, with the corpus's own model (BAAI/bge-base-en-v1.5 through fastembed, local, cached in
/tmp/fastembed_cache; no download).

  python twin_embed.py desc        the codebook descriptions, both wordings, with and without BGE's query instruction
  python twin_embed.py sample      the text Jev sees (common.item_text) for every sample item, now and snapshot
  python twin_embed.py all         the text Jev sees for every item of both versions (for the harness run)

Writes out/emb-desc.npz, out/emb-text-sample.npz, out/emb-text-all.npz (rows keyed by text hash, L2-normalised).
"""
import json, os, sys, time
os.environ.setdefault("HF_HUB_OFFLINE", "1")
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import codebook, load_items, item_text, text_hash, jpath  # noqa: E402

MODEL = "BAAI/bge-base-en-v1.5"
INSTR = "Represent this sentence for searching relevant passages: "     # BGE's query instruction for retrieval


def model():
    from fastembed import TextEmbedding
    return TextEmbedding(model_name=MODEL, threads=2, cache_dir="/tmp/fastembed_cache")


def emb(m, texts):
    E = np.array(list(m.embed(texts, batch_size=32)), dtype=np.float32)
    return E / np.linalg.norm(E, axis=1, keepdims=True)


def desc():
    m = model()
    out = {}
    for w in ("main", "para"):
        _, opts = codebook(w)
        txt = [f"{n}: {d}" for n, d in opts]
        out[f"{w}_plain"] = emb(m, txt)
        out[f"{w}_instr"] = emb(m, [INSTR + t for t in txt])
    np.savez(jpath("emb-desc.npz"), **out)
    print({k: v.shape for k, v in out.items()})


def texts_of(keys_by_version):
    seen = {}
    for v, keys in keys_by_version.items():
        items = load_items(v)
        for k in keys:
            if k in items:
                t = item_text(items[k])
                seen.setdefault(text_hash(t), t)
    return seen


def run(name, keys_by_version):
    seen = texts_of(keys_by_version)
    hs = sorted(seen)
    t0 = time.time()
    E = emb(model(), [seen[h] for h in hs])
    np.savez(jpath(f"emb-text-{name}.npz"), hashes=np.array(hs), E=E)
    print(name, E.shape, f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "desc":
        desc()
    elif what == "sample":
        S = json.load(open(jpath("sample.json")))
        run("sample", {"now": S["main"] + S["s4"], "snapshot": S["s4"]})
    else:
        run("all", {"now": list(load_items("now")), "snapshot": list(load_items("snapshot"))})
