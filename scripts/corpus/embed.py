"""Embed every corpus item with a free local model (fastembed, ONNX on CPU). Two text variants:
  short: what every lens has, about one line (talk title, paper title, news title or post start, YC one-liner)
  long:  short plus the first 1,200 characters of the abstract, post or YC description
Writes corpus/work/emb-<model>-<variant>.npy (rows in corpus/items.jsonl order, L2-normalised)."""
import json, os, sys, time
import numpy as np
from fastembed import TextEmbedding

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W = os.path.join(ROOT, "corpus", "work")


def texts(items, variant):
    out = []
    for r in items:
        short = r.get("one_liner") or r["title"] if r["lens"] == "yc" else r["title"]
        if r["lens"] == "yc" and r.get("one_liner"):
            short = f"{r['one_liner']}"
        if r["lens"] == "podcasts":
            short = r["title"] + ". " + "; ".join((r.get("core_points") or [])[:2])
        if variant == "short":
            out.append(short)
        else:
            out.append((short + ". " + (r.get("text") or "")[:1200]).strip())
    return out


def main(model="BAAI/bge-small-en-v1.5", variants=("short", "long")):
    items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
    m = TextEmbedding(model_name=model, threads=4)
    tag = model.split("/")[-1]
    for v in variants:
        t0 = time.time()
        E = np.array(list(m.embed(texts(items, v), batch_size=64)), dtype=np.float32)
        E /= np.linalg.norm(E, axis=1, keepdims=True)
        np.save(os.path.join(W, f"emb-{tag}-{v}.npy"), E)
        json.dump([r["id"] for r in items], open(os.path.join(W, "emb-ids.json"), "w"))
        print(tag, v, E.shape, f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "BAAI/bge-small-en-v1.5", tuple(sys.argv[2:]) or ("short", "long"))
