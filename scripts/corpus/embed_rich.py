"""Step 4b: embed every item's full text (rich_text.py, shape "full") with embeddinggemma-300m (free, local: fastembed,
ONNX on CPU). Moved here from research/rich-space/embed.py on 3 Dec 2026.

  .venv/bin/python -I scripts/corpus/embed_rich.py            # whole corpus (about 95 minutes at 12 threads, peak 3.6 GB)
  .venv/bin/python -I scripts/corpus/embed_rich.py --check 24 # re-embed 24 random items, compare with the saved rows
  .venv/bin/python -I scripts/corpus/embed_rich.py --adopt research/rich-space/emb/gemma-rich-full.npy
  .venv/bin/python -I scripts/corpus/embed_rich.py --add-new  # embed only the items with no saved row (a new source);
                                                              # saved rows are reused by id, after re-embedding a few
                                                              # take vectors made by the research run, after a check

Writes corpus/work/emb-gemma-rich-full.npy (rows in corpus/items.jsonl order, L2-normalised, not centred), its row ids
(emb-gemma-rich-full.ids.json) and how it was made (emb-gemma-rich-full.json). Run it inside the memory cap (README).
--adopt copies a file only when its ids match the corpus and 24 random rows re-embedded here agree at cosine 0.999 or
more (the same text, model and prefix give the same vector up to float noise).

Guards. Before embedding, the count of Hacker News items with fetched text and of talk abstracts used must equal the
counts in the saved emb meta (a missing or partial side file would otherwise change the map quietly); --rebaseline
accepts new counts on purpose. The meta records the runtime (fastembed and onnxruntime versions, the model snapshot and
the sha256 of its ONNX files); --check warns when they differ from this machine's, and --check N --strict fails.
  ... embed_rich.py --record-runtime    add this machine's runtime to the saved meta, marked as recorded after the fact
The model is downloaded from Hugging Face (onnx-community/embeddinggemma-300m-ONNX) on first use, into
FASTEMBED_CACHE_PATH (default ~/.cache/fastembed).
"""
import argparse, glob, hashlib, json, os, resource, shutil, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rich_text as T  # noqa: E402

ROOT = T.ROOT
W = T.paths.out("work")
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


def runtime():
    """fastembed and onnxruntime versions, and the model snapshot with the sha256 of each of its ONNX files."""
    import fastembed, onnxruntime
    cache = os.environ.get("FASTEMBED_CACHE_PATH") or os.path.expanduser("~/.cache/fastembed")
    files = sorted(glob.glob(os.path.join(cache, "models--onnx-community--embeddinggemma-300m-ONNX", "snapshots", "*", "onnx", "model.onnx*")))
    def sha(p):
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 22), b""):
                h.update(b)
        return h.hexdigest()
    return {"fastembed": fastembed.__version__, "onnxruntime": onnxruntime.__version__,
            "snapshot": os.path.basename(os.path.dirname(os.path.dirname(files[0]))) if files else None,
            "model_files": {os.path.basename(p): sha(p) for p in files}}


def meta(items, seconds, extra=None):
    return {"model": MODEL, "prefix": PREFIX, "shape": SHAPE, "rows": len(items), "seconds": round(seconds, 1),
            "peak_rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024,
            "talk_mode": T.TALK_MODE, "talk_abstracts_used": len(T.TALK_ABS), "talk_override": T.OVR_PATH,
            "hn_mode": T.HN_MODE, "hn_items_with_text": len(T.HN), "runtime": runtime(), **(extra or {})}


def same_text_inputs(rebaseline):
    """The side-file counts must equal the saved meta's, unless --rebaseline."""
    if rebaseline or not os.path.exists(OUT + ".json"):
        return
    old = json.load(open(OUT + ".json"))
    now = {"hn_items_with_text": len(T.HN), "talk_abstracts_used": len(T.TALK_ABS), "hn_mode": T.HN_MODE, "talk_mode": T.TALK_MODE}
    diff = {k: (old.get(k), v) for k, v in now.items() if old.get(k) != v}
    if diff:
        raise SystemExit(f"the text inputs differ from the saved embedding's (saved, now): {diff}. A side file is missing or "
                         "changed. Pass --rebaseline to embed with them anyway.")


def same_runtime(strict):
    old = (json.load(open(OUT + ".json")) if os.path.exists(OUT + ".json") else {}).get("runtime")
    now = runtime()
    if not old:
        print("note: the saved meta records no runtime (embed_rich.py --record-runtime adds this machine's)")
        return
    diff = {k: (old.get(k), now.get(k)) for k in ("fastembed", "onnxruntime", "snapshot", "model_files") if old.get(k) != now.get(k)}
    if diff:
        msg = f"runtime differs from the one recorded with the saved embedding (saved, now): {diff}"
        if strict:
            raise SystemExit(msg)
        print("warning: " + msg)


def check(items, E, n, threads, batch):
    rng = np.random.default_rng(3)
    rows = sorted(rng.choice(len(items), n, replace=False).tolist())
    strs = T.shape(items, SHAPE)
    V = run(model(threads), [strs[i] for i in rows], batch)
    cos = (V * E[rows]).sum(1)
    print(f"check: {n} random rows re-embedded; cosine with the saved rows min {cos.min():.5f}, median {np.median(cos):.5f}")
    return float(cos.min())


def add_new(items, ids, threads, batch, n_check=12):
    """Rows for items the saved file lacks (a source added after the embedding, e.g. the podcasts of 5 Dec 2026), with
    the same model, prefix and text recipe; every other row is the saved one, matched by id. Before writing, n_check
    saved rows of the same lens as the new items are embedded again from today's text and must agree at cosine 0.999
    (same text, same model). Rows of items that left the corpus are dropped; the old file is kept beside it."""
    old_ids = json.load(open(OUT + ".ids.json"))
    E0 = np.load(OUT + ".npy")
    row = {i: n for n, i in enumerate(old_ids)}
    new = [n for n, i in enumerate(ids) if i not in row]
    if not new:
        print("no new items: nothing to embed"); return
    strs = T.shape(items, SHAPE)
    lenses = {items[n]["lens"] for n in new}
    same = [n for n, r in enumerate(items) if r["lens"] in lenses and r["id"] in row]
    rng = np.random.default_rng(5)
    probe = sorted(rng.choice(same, min(n_check, len(same)), replace=False).tolist())
    m = model(threads)
    t0 = time.time()
    V = run(m, [strs[n] for n in probe + new], batch)
    cos = (V[:len(probe)] * E0[[row[ids[n]] for n in probe]]).sum(1)
    print(f"check: {len(probe)} saved rows of {sorted(lenses)} re-embedded; cosine min {cos.min():.5f}")
    assert cos.min() >= 0.999, "today's text or model gives other vectors than the saved rows: re-embed everything"
    E = np.zeros((len(ids), E0.shape[1]), dtype=np.float32)
    for n, i in enumerate(ids):
        if i in row:
            E[n] = E0[row[i]]
    E[new] = V[len(probe):]
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for ext in (".npy", ".ids.json", ".json"):
        shutil.copy2(OUT + ext, f"{OUT}.before-add-{stamp}{ext}")
    M = json.load(open(OUT + ".json"))
    M.setdefault("added", []).append({"date": time.strftime("%Y-%m-%d"), "rows": len(new), "lenses": sorted(lenses),
                                      "reused": len(ids) - len(new), "dropped": len(set(old_ids) - set(ids)),
                                      "check_min_cosine": round(float(cos.min()), 5), "seconds": round(time.time() - t0, 1),
                                      "runtime": runtime()})
    M["rows"] = len(ids)
    np.save(OUT + ".npy", E)
    json.dump(ids, open(OUT + ".ids.json", "w"))
    json.dump(M, open(OUT + ".json", "w"), indent=1)
    print(f"added {len(new)} rows, reused {len(ids) - len(new)}, dropped {len(set(old_ids) - set(ids))}; old files kept as "
          f"{os.path.basename(OUT)}.before-add-{stamp}.*")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", type=int, default=0)
    ap.add_argument("--adopt", default=None)
    ap.add_argument("--threads", type=int, default=12)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--rebaseline", action="store_true", help="accept new side-file counts (HN text, talk abstracts)")
    ap.add_argument("--strict", action="store_true", help="with --check: fail when the runtime differs")
    ap.add_argument("--record-runtime", action="store_true", help="add this machine's runtime to the saved meta")
    ap.add_argument("--add-new", action="store_true", help="embed only items without a saved row; reuse the rest by id")
    a = ap.parse_args()
    if a.record_runtime:
        M = json.load(open(OUT + ".json"))
        shutil.copy2(OUT + ".json", OUT + ".before-runtime.json")
        M["runtime"] = {**runtime(), "recorded_after_the_fact": time.strftime("%Y-%m-%d") + ": the runtime installed when "
                        "this was written, not measured at embedding time"}
        json.dump(M, open(OUT + ".json", "w"), indent=1)
        print("runtime recorded:", M["runtime"]["fastembed"], M["runtime"]["onnxruntime"], M["runtime"]["snapshot"])
        return
    from preflight import need
    need("embed_rich.py", [(T.paths.out_rel("items.jsonl"), "make corpus")])
    items = T.load_items()
    ids = [r["id"] for r in items]
    if a.adopt:
        same_text_inputs(a.rebaseline)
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
    if a.add_new:
        add_new(items, ids, a.threads, a.batch)
        return
    if a.check:
        assert json.load(open(OUT + ".ids.json")) == ids, "saved rows are not the corpus's items: re-embed"
        same_runtime(a.strict)
        check(items, np.load(OUT + ".npy"), a.check, a.threads, a.batch)
        return
    same_text_inputs(a.rebaseline)
    t0 = time.time()
    strs = T.shape(items, SHAPE)   # the texts first: a missing side file stops here, before the model download
    E = run(model(a.threads), strs, a.batch)
    np.save(OUT + ".npy", E)
    json.dump(ids, open(OUT + ".ids.json", "w"))
    json.dump(meta(items, time.time() - t0), open(OUT + ".json", "w"), indent=1)
    print("embedded", E.shape, f"{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
