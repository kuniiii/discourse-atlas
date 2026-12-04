"""Step 4b: embed every item's full text (rich_text.py, shape "full") with embeddinggemma-300m (free, local: fastembed,
ONNX on CPU). Moved here from research/rich-space/embed.py on 3 Dec 2026.

  .venv/bin/python -I scripts/corpus/embed_rich.py            # whole corpus (about 95 minutes at 12 threads, peak 3.6 GB)
  .venv/bin/python -I scripts/corpus/embed_rich.py --check 24 # re-embed 24 random items, compare with the saved rows
  .venv/bin/python -I scripts/corpus/embed_rich.py --adopt research/rich-space/emb/gemma-rich-full.npy
                                                              # take vectors made by the research run, after a check

Writes corpus/work/emb-gemma-rich-full.npy (rows in corpus/items.jsonl order, L2-normalised, not centred), its row ids
(emb-gemma-rich-full.ids.json) and how it was made (emb-gemma-rich-full.json). Run inside the memory cap:
  systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 .venv/bin/python -I scripts/corpus/embed_rich.py
--adopt copies a file only when its ids match the corpus and 24 random rows re-embedded here agree at cosine 0.999 or
more (the same text, model and prefix give the same vector up to float noise).
"""
import argparse, json, os, resource, shutil, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rich_text as T  # noqa: E402

ROOT = T.ROOT
W = os.path.join(ROOT, "corpus", "work")
MODEL, PREFIX, SHAPE = "google/embeddinggemma-300m", "task: clustering | query: ", "full"
OUT = os.path.join(W, "emb-gemma-rich-full")


def model(threads):
    os.environ.setdefault("FASTEMBED_CACHE_PATH", os.path.expanduser("~/.cache/fastembed"))
    from fastembed import TextEmbedding
    return TextEmbedding(model_name=MODEL, threads=threads)


def run(m, strings, batch):
    order = np.argsort([len(s) for s in strings])  # similar lengths per batch: far less padding
    vecs = list(m.embed([PREFIX + strings[i] for i in order], batch_size=batch))
    out = np.zeros((len(strings), len(vecs[0])), dtype=np.float32)
    out[order] = np.array(vecs, dtype=np.float32)
    return out / np.linalg.norm(out, axis=1, keepdims=True)


def meta(items, seconds, extra=None):
    return {"model": MODEL, "prefix": PREFIX, "shape": SHAPE, "rows": len(items), "seconds": round(seconds, 1),
            "peak_rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024,
            "talk_mode": T.TALK_MODE, "talk_abstracts_used": len(T.TALK_ABS), "talk_override": T.OVR_PATH,
            "hn_mode": T.HN_MODE, "hn_items_with_text": len(T.HN), **(extra or {})}


def check(items, E, n, threads, batch):
    rng = np.random.default_rng(3)
    rows = sorted(rng.choice(len(items), n, replace=False).tolist())
    strs = T.shape(items, SHAPE)
    V = run(model(threads), [strs[i] for i in rows], batch)
    cos = (V * E[rows]).sum(1)
    print(f"check: {n} random rows re-embedded; cosine with the saved rows min {cos.min():.5f}, median {np.median(cos):.5f}")
    return float(cos.min())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", type=int, default=0)
    ap.add_argument("--adopt", default=None)
    ap.add_argument("--threads", type=int, default=12)
    ap.add_argument("--batch", type=int, default=8)
    a = ap.parse_args()
    items = T.load_items()
    ids = [r["id"] for r in items]
    if a.adopt:
        src = os.path.join(ROOT, a.adopt)
        src_ids = json.load(open(os.path.join(os.path.dirname(src), "ids.json")))
        assert src_ids == ids, "the adopted file's rows are not the corpus's items"
        E = np.load(src)
        lo = check(items, E, 24, a.threads, a.batch)
        assert lo >= 0.999, f"adopted vectors differ from this text build (min cosine {lo:.5f}): re-embed"
        shutil.copyfile(src, OUT + ".npy")
        src_meta = json.load(open(src[:-4] + ".json"))
        json.dump(ids, open(OUT + ".ids.json", "w"))
        json.dump(meta(items, src_meta.get("seconds", 0), {"adopted_from": a.adopt, "adopted_meta": src_meta, "check_min_cosine": round(lo, 5)}),
                  open(OUT + ".json", "w"), indent=1)
        print("adopted", a.adopt, E.shape)
        return
    if a.check:
        assert json.load(open(OUT + ".ids.json")) == ids, "saved rows are not the corpus's items: re-embed"
        check(items, np.load(OUT + ".npy"), a.check, a.threads, a.batch)
        return
    t0 = time.time()
    E = run(model(a.threads), T.shape(items, SHAPE), a.batch)
    np.save(OUT + ".npy", E)
    json.dump(ids, open(OUT + ".ids.json", "w"))
    json.dump(meta(items, time.time() - t0), open(OUT + ".json", "w"), indent=1)
    print("embedded", E.shape, f"{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
