"""The generic stages for any area whose sources have adapters (pipeline/DESIGN.md sections 1 and 2). Every input comes
from areas/<area>/ (area.yaml and the files it names); every output goes under the area's output folder (paths.out():
runs/<area>/ by default), never corpus/.

  .venv/bin/python -I scripts/corpus/stages.py STAGE --area NAME

  normalise   each source through its adapter (adapters.py) into one record shape      work/normalised.jsonl
  select      the window, the topic rule, empty and repeated titles; why each left      items.jsonl, counts.json,
                                                                                         work/dropped.jsonl
  text        the text each item is embedded and phrased by (area.yaml text)           work/text.jsonl
  embed       vectors per item: committed ones (kind frozen, checked by text hash) or  work/emb-<kind>.npy (+ ids, meta)
              the real area's model (kind gemma)
  phrases     phrases by code: word n-grams, no model review (area.yaml phrases)       phrases.json, item_phrases.json
  space       make_space.py: each lens centred, CORAL                                  work/space-<kind>-coral0.3.npy
  map         build_map.py: UMAP 2D and 10D, Ward levels (area.yaml map)               map.json
  currents    build_currents.py: phrase communities (area.yaml currents)               currents.json
  export      atlas-v3/build.py with the area's page section                          export/atlas.v1.json
  check       recount the export's main numbers from the stage files, apart from the packer
  method      what made each output: config, inputs and outputs with sha256            method.json, export/method.json

space, map, currents and export run the real area's scripts on this area (they read its config and write under its
output folder). `make demo AREA=examples/tiny` runs every stage in ORDER (phrases come before the map, which reads them).

The real area (ai-discourse) still runs build_corpus.py and build_phrases.py (with a model's phrase review): its
sources are not adapters yet.
"""
import collections, hashlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
import window  # noqa: E402
import sources  # noqa: E402

CFG = paths.config()
W = paths.out("work")


def _jsonl(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def _read(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _need(stage, files):
    from preflight import need
    need(stage, [(paths.out_rel(f), how) for f, how in files])


# ---------------- normalise ----------------
def normalise():
    import adapters
    rows = []
    for src in sources.SOURCES:
        if src.get("lens") not in CFG["lenses"]:
            raise SystemExit(f"source {src['id']!r}: lens {src.get('lens')!r} is not in area.yaml lenses {CFG['lenses']}")
        n = 0
        for rec in adapters.records(src):
            d = str(rec["date"])
            if not re.fullmatch(r"\d{4}-\d{2}(-\d{2})?", d):
                raise SystemExit(f"source {src['id']!r}, item {rec['id']}: date {d!r} is not YYYY-MM or YYYY-MM-DD")
            mo = d[:7]
            q = (int(mo[5:]) - 1) // 3 + 1
            rows.append({
                "id": f"{src['id']}:{rec['id']}", "key": f"{src['id']}:{rec['id']}", "lens": src["lens"], "source": src["id"],
                "source_label": rec["label"], "source_group": rec["label"], "source_kind": src["kind"],
                "date": d, "month": mo, "quarter": f"{mo[:4]}-Q{q}", "period": f"{mo[:4]}-H{1 if q <= 2 else 2}",
                "url": rec["url"], "title": re.sub(r"\s+", " ", str(rec["title"])).strip(),
                "text": re.sub(r"\s+", " ", str(rec.get("text") or "")).strip(), "fixture": rec["fixture"],
            })
            n += 1
        print(f"normalise: {src['id']} {n} records ({src['kind']})")
    ids = collections.Counter(r["id"] for r in rows)
    dup = [i for i, n in ids.items() if n > 1]
    if dup:
        raise SystemExit(f"normalise: the same id twice within a source: {dup[:5]}")
    _jsonl(os.path.join(W, "normalised.jsonl"), rows)
    print(f"normalise: {len(rows)} records -> {paths.out_rel('work', 'normalised.jsonl')}")


# ---------------- select ----------------
def on_topic(r):
    rule = (CFG.get("topic") or {}).get("rule", "all")
    if rule == "all":
        return True
    raise SystemExit(f"area.yaml topic.rule {rule!r}: only `all` is written for a generic area (the real area's word "
                     "rule and classifier run in build_corpus.py)")


def counts(items):
    """counts.json for any area: totals per lens, rows per lens and source label (with a column per year), months."""
    out = {"total": len(items), "lens": dict(collections.Counter(r["lens"] for r in items))}
    rows = collections.defaultdict(collections.Counter)
    for r in items:
        k = f"{r['lens']}|{r['source_label']}"
        rows[k]["n"] += 1
        rows[k]["ai"] += int(bool(r["ai"]))
        rows[k][r["date"][:4]] += 1
    out["rows"] = {k: dict(v) for k, v in sorted(rows.items())}
    out["months"] = dict(sorted(collections.Counter(f"{r['lens']}|{r['month']}" for r in items).items()))
    return out


def select():
    _need("select", [("work/normalised.jsonl", "stages.py normalise")])
    rows = _read(os.path.join(W, "normalised.jsonl"))
    keep, dropped, seen = [], [], set()
    for r in sorted(rows, key=lambda r: (r["date"], r["id"])):
        t = re.sub(r"[^a-z0-9]+", " ", r["title"].lower()).strip()
        why = ("outside the window, " + window.LABEL if not window.in_window(r["date"])
               else "no title" if not t
               else "the same title again in this lens" if (r["lens"], t) in seen
               else (CFG.get("topic") or {}).get("drop_reason", "not on topic") if not on_topic(r)
               else None)
        if why:
            dropped.append({"id": r["id"], "why": why})
            continue
        seen.add((r["lens"], t))
        r.update({"ai": True, "in_fit": True, "pool_weight": 1.0})   # on topic; no source is capped in a generic area yet
        keep.append(r)
    if any(s.get("cap") for s in sources.SOURCES):
        raise SystemExit("select: caps (sources.cap) are only written for the real area so far (build_corpus.py)")
    _jsonl(paths.out("items.jsonl"), keep)
    _jsonl(os.path.join(W, "dropped.jsonl"), dropped)
    json.dump(counts(keep), open(paths.out("counts.json"), "w"), indent=1)
    print(f"select: {len(keep)} kept, {len(dropped)} left ({dict(collections.Counter(d['why'] for d in dropped))}) "
          f"-> {paths.out_rel('items.jsonl')}, {paths.out_rel('counts.json')}")


# ---------------- text ----------------
def text_of(r):
    t = CFG.get("text") or {}
    parts = [str(r.get(f) or "").strip() for f in t.get("fields", ["title", "text"])]
    return t.get("joiner", ". ").join(p for p in parts if p)


def text():
    _need("text", [("items.jsonl", "stages.py select")])
    rows = [{"id": r["id"], "text": text_of(r)} for r in _read(paths.out("items.jsonl"))]
    for r in rows:
        r["sha256"] = hashlib.sha256(r["text"].encode()).hexdigest()
    _jsonl(os.path.join(W, "text.jsonl"), rows)
    print(f"text: {len(rows)} texts -> {paths.out_rel('work', 'text.jsonl')}")


# ---------------- embed ----------------
def _gemma(strings):
    os.environ.setdefault("HF_HUB_OFFLINE", "0")
    import embed_rich
    import numpy as np
    m = embed_rich.model(int(os.environ.get("THREADS", "4")))
    return embed_rich.run(m, strings, 16), embed_rich.MODEL, embed_rich.PREFIX


def embed():
    import numpy as np
    _need("embed", [("work/text.jsonl", "stages.py text")])
    T = _read(os.path.join(W, "text.jsonl"))
    E = CFG.get("embed") or {}
    kind = E.get("kind", "gemma")
    if kind == "frozen":
        vec = os.path.join(paths.AREA, E["vectors"])
        stem = vec[:-4]
        for f in (vec, stem + ".ids.json", stem + ".json"):
            if not os.path.exists(f):
                raise SystemExit(f"{paths.rel(f)} is missing: the committed vectors (make them with "
                                 f"`stages.py embed-fixture --area {paths.NAME}`, which needs the model)")
        V = np.load(vec).astype(np.float32)
        ids = json.load(open(stem + ".ids.json"))
        meta = json.load(open(stem + ".json"))
        row = {i: n for n, i in enumerate(ids)}
        stale = [t["id"] for t in T if t["id"] not in row or meta["text_sha256"].get(t["id"]) != t["sha256"]]
        if stale:
            raise SystemExit(f"embed: {len(stale)} items have no committed vector for their text (e.g. {stale[:3]}): the "
                             f"fixtures changed; run `stages.py embed-fixture --area {paths.NAME}` (needs the model)")
        X = V[[row[t["id"]] for t in T]]
        X /= np.linalg.norm(X, axis=1, keepdims=True)
        m = {"model": meta["model"], "prefix": meta["prefix"], "kind": "frozen", "from": paths.rel(vec),
             "vectors_sha256": sha256(vec), "rows": len(T)}
    elif kind == "gemma":
        X, model, prefix = _gemma([t["text"] for t in T])
        m = {"model": model, "prefix": prefix, "kind": "gemma", "rows": len(T)}
    else:
        raise SystemExit(f"area.yaml embed.kind {kind!r}: use frozen or gemma")
    name = f"emb-{kind}"
    os.makedirs(W, exist_ok=True)
    np.save(os.path.join(W, name + ".npy"), X.astype(np.float32))
    json.dump([t["id"] for t in T], open(os.path.join(W, name + ".ids.json"), "w"))
    json.dump(m, open(os.path.join(W, name + ".json"), "w"), indent=1)
    print(f"embed: {X.shape} ({kind}, {m['model']}) -> {paths.out_rel('work', name + '.npy')}")


def embed_fixture():
    """Make the committed vectors of a frozen area once, with the model (no other stage needs it)."""
    import numpy as np
    _need("embed-fixture", [("work/text.jsonl", "stages.py text")])
    T = _read(os.path.join(W, "text.jsonl"))
    X, model, prefix = _gemma([t["text"] for t in T])
    vec = os.path.join(paths.AREA, (CFG.get("embed") or {})["vectors"])
    np.save(vec, X.astype(np.float16))
    json.dump([t["id"] for t in T], open(vec[:-4] + ".ids.json", "w"))
    json.dump({"model": model, "prefix": prefix, "dtype": "float16", "rows": len(T),
               "made_by": "scripts/corpus/stages.py embed-fixture (fastembed, ONNX, CPU)",
               "text_sha256": {t["id"]: t["sha256"] for t in T}}, open(vec[:-4] + ".json", "w"), indent=1)
    print(f"embed-fixture: {X.shape} -> {paths.rel(vec)}")


# ---------------- phrases ----------------
STOP = set("""a an the and or but of in on at to for from by with without about into over after before under between
through during against among as is are was were be been being it its this that these those their our we you they he she
his her them us do does did done not no so than then too very can could should would may might will shall what which who
whom whose why how when where again also more most less least one two ten year years decade first finally just""".split())


def phrases():
    _need("phrases", [("work/text.jsonl", "stages.py text"), ("items.jsonl", "stages.py select")])
    P = CFG.get("phrases") or {}
    if P.get("kind", "ngrams") != "ngrams":
        raise SystemExit("area.yaml phrases.kind: only ngrams is written for a generic area (the real area: build_phrases.py)")
    maxw, min_items, max_share = int(P.get("max_words", 3)), int(P.get("min_items", 4)), float(P.get("max_share", 0.25))
    items = {r["id"]: r for r in _read(paths.out("items.jsonl"))}
    T = _read(os.path.join(W, "text.jsonl"))
    stop = STOP | set(str(P.get("stop_words") or "").split())   # area.yaml phrases.stop_words: the area's own
    grams = {}
    for t in T:
        g = set()
        for part in re.split(r"[.,;:!?()\[\]\"]+", t["text"].lower()):   # a phrase never crosses punctuation
            words = re.findall(r"[a-z][a-z0-9\-']*[a-z0-9]|[a-z]", part)
            for n in range(1, maxw + 1):
                for k in range(len(words) - n + 1):
                    w = words[k:k + n]
                    if w[0] in stop or w[-1] in stop or len(w[-1]) < 3 or any("'" in x for x in w):
                        continue
                    g.add(" ".join(w))
        grams[t["id"]] = g
    df = collections.defaultdict(set)
    for i, g in grams.items():
        for k in g:
            df[k].add(i)
    N = len(T)
    cand = {k: v for k, v in df.items() if min_items <= len(v) <= max_share * N}
    # a phrase inside a longer kept phrase with the same items says nothing more: keep the longer one
    by_ids = collections.defaultdict(list)
    for k, v in cand.items():
        by_ids[frozenset(v)].append(k)
    keep = set()
    for same in by_ids.values():
        keep |= {k for k in same if not any(k != o and f" {k} " in f" {o} " for o in same)}
    rows = []
    for k in sorted(keep, key=lambda k: (-len(cand[k]), k)):
        ids = sorted(cand[k])
        rows.append({"key": k, "display": k, "type": "topic", "keep": True, "words": len(k.split()), "df": len(ids),
                     "df_lens": dict(collections.Counter(items[i]["lens"] for i in ids)),
                     "by_period": dict(collections.Counter(f"{items[i]['lens']}|{items[i]['period']}" for i in ids)),
                     "ids": ids})
    ip = collections.defaultdict(list)
    for r in rows:
        for i in r["ids"]:
            ip[i].append(r["key"])
    json.dump({"made_by": f"code: word n-grams of 1 to {maxw} words in {min_items} or more items and at most "
                          f"{max_share:g} of them; no model review (scripts/corpus/stages.py phrases)",
               "phrases": rows}, open(paths.out("phrases.json"), "w"), ensure_ascii=False)
    json.dump({i: sorted(v) for i, v in sorted(ip.items())}, open(paths.out("item_phrases.json"), "w"), ensure_ascii=False)
    print(f"phrases: {len(rows)} phrases (of {len(df)} n-grams), {sum(len(v) for v in ip.values())} item-phrase links, "
          f"{len(ip)} of {N} items carry one -> {paths.out_rel('phrases.json')}")


# ---------------- method ----------------
OUTPUTS = ["items.jsonl", "counts.json", "phrases.json", "item_phrases.json", "map.json", "currents.json",
           "export/atlas.v1.json"]


def method():
    _need("method", [("export/atlas.v1.json", "make demo (the export stage)")])
    files = {}
    for f in [paths.rel(paths.CONFIG)] + [paths.rel(os.path.join(paths.AREA, s["path"])) for s in sources.SOURCES if s.get("path")]:
        files[f] = sha256(os.path.join(paths.ROOT, f))
    E = CFG.get("embed") or {}
    if E.get("kind") == "frozen":
        files[paths.rel(os.path.join(paths.AREA, E["vectors"]))] = sha256(os.path.join(paths.AREA, E["vectors"]))
    emb = json.load(open(os.path.join(W, f"emb-{E.get('kind', 'gemma')}.json")))
    m = {
        "schema": "method.v1", "area": paths.NAME, "title": CFG.get("title", paths.NAME),
        "fixture": all(r.get("fixture") for r in _read(paths.out("items.jsonl"))),
        "window": window.LABEL, "lenses": CFG["lenses"],
        "sources": [{k: s.get(k) for k in ("id", "kind", "lens", "label")} for s in sources.SOURCES],
        "inputs": files,
        "stages": ORDER,
        "by_code": ["selection", "phrases (n-grams)", "space (centre + CORAL)", "map (UMAP, Ward)", "currents (Louvain)",
                    "the page's numbers"],
        "by_model": {"embedding": emb["model"] + (" (committed vectors)" if emb["kind"] == "frozen" else ""),
                     "names": "none: regions, clusters and currents are named by their top phrases (code)"
                     if (CFG.get("names") or {}).get("kind") == "code" else "a model's names, committed under labels/"},
        "outputs": {f: sha256(paths.out(f)) for f in OUTPUTS if os.path.exists(paths.out(f))},
    }
    for f in ("method.json", "export/method.json"):
        json.dump(m, open(paths.out(f), "w"), indent=1, ensure_ascii=False)
    print(f"method: {len(m['inputs'])} inputs, {len(m['outputs'])} outputs -> {paths.out_rel('method.json')}")


# ---------------- the real area's scripts, on this area ----------------
def _script(path, *args):
    import subprocess
    cmd = [sys.executable, "-I", os.path.join(paths.ROOT, path), *args, "--area", paths.NAME]
    r = subprocess.run(cmd, env={**os.environ, "DAP_AREA": paths.NAME})
    if r.returncode:
        raise SystemExit(f"{path} failed (exit {r.returncode})")


def _kind():
    return (CFG.get("embed") or {}).get("kind", "gemma")


def space():
    _script("scripts/corpus/make_space.py", f"emb-{_kind()}.npy")


def map_():
    _script("scripts/corpus/build_map.py", "--space", f"space-{_kind()}-coral0.3.npy")


def currents():
    _script("scripts/corpus/build_currents.py")


def export():
    _script("atlas-v3/build.py")


def check():
    """Recount the export's main numbers from the stage files (items.jsonl, map.json, item_phrases.json, currents.json),
    with code apart from the packer's, and stop on any difference. Not yet the full independent recompute the AI area
    has (atlas-v3/checks/recompute.py runs the page's own pure functions on fixed cases)."""
    import base64, struct
    _need("check", [("export/atlas.v1.json", "stages.py export")])
    D = json.load(open(paths.out("export", "atlas.v1.json")))
    items = {r["id"]: r for r in _read(paths.out("items.jsonl"))}
    mp = json.load(open(paths.out("map.json")))
    ip = json.load(open(paths.out("item_phrases.json")))
    cur = json.load(open(paths.out("currents.json")))
    I = D["items"]
    bad = []

    def same(what, a, b):
        if a == b:
            return
        if isinstance(a, list) and isinstance(b, list) and len(a) == len(b) and len(a) > 8:
            diff = [k for k in range(len(a)) if a[k] != b[k]]
            bad.append(f"{what}: {len(diff)} of {len(a)} differ, first at {diff[0]}: export {a[diff[0]]!r}, recount {b[diff[0]]!r}")
        else:
            bad.append(f"{what}: export {a!r}, recount {b!r}"[:300])
    ids = I["id"]
    same("items", sorted(ids), sorted(items))
    same("lenses", D["lenses"], CFG["lenses"])
    same("lens_n", D["lens_n"], [sum(1 for r in items.values() if r["lens"] == l) for l in CFG["lenses"]])
    same("lens per item", [D["lenses"][k] for k in I["l"]], [items[i]["lens"] for i in ids])
    same("month per item", [D["meta"]["months"][k] for k in I["mo"]], [items[i]["month"] for i in ids])
    pos = {m["id"]: m for m in mp["items"]}
    same("cluster per item", I["c"], [pos[i]["cluster"] for i in ids])
    same("x per item", I["x"], [int(round(pos[i]["x"] * 10000)) for i in ids])
    for c in D["clusters"]:
        same(f"cluster {c['id']} n", c["n"], sum(1 for m in mp["items"] if m["cluster"] == c["id"]))
    for r in D["regions"]:
        same(f"region {r['id']} n", r["n"], sum(1 for m in mp["items"] if m["region"] == r["id"]))
    for b, g in enumerate(D["groups"]):   # each group's count from the item masks, and from area.yaml's match
        spec = next(x for x in CFG["page"]["groups"] if x["key"] == g["key"])

        def hit(it, m=spec["match"]):
            return all((it.get(k) in v) if isinstance(v, list) else (not hit(it, v)) if k == "not" else it.get(k) == v
                       for k, v in m.items())
        same(f"group {g['key']} n (mask)", g["n"], sum(1 for m in I["m"] if m >> b & 1))
        same(f"group {g['key']} n (area.yaml)", g["n"], sum(1 for i in ids if hit(items[i])))
    same("series n", sum(s_["n"] for s_ in D["series"]), len(items))
    off = struct.unpack(f"<{len(ids) + 1}I", base64.b64decode(D["ph"]["off"]))
    flat = struct.unpack(f"<{off[-1]}H", base64.b64decode(D["ph"]["flat"])) if off[-1] else ()
    voc = [v[0] for v in D["vocab"]]
    same("phrases per item", [sorted(voc[t] for t in flat[off[k]:off[k + 1]]) for k in range(len(ids))],
         [sorted(ip.get(i, [])) for i in ids])
    same("currents", len(D["currents"]), len(cur["communities"]))
    for c, cm in zip(D["currents"], cur["communities"]):
        same(f"current {c['id']} n", c["n"], cm["n_items"])
    if bad:
        raise SystemExit("check: the export differs from a recount\n  " + "\n  ".join(bad[:20]))
    print(f"check: {len(items)} items, {len(D['clusters'])} clusters, {len(D['groups'])} groups, {len(D['currents'])} "
          f"currents, {off[-1]} item-phrase links recounted; every number matches")


ORDER = ["normalise", "select", "text", "phrases", "embed", "space", "map", "currents", "export", "check", "method"]
STAGES = {"normalise": normalise, "select": select, "text": text, "embed": embed, "embed-fixture": embed_fixture,
          "phrases": phrases, "space": space, "map": map_, "currents": currents, "export": export, "check": check, "method": method}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in STAGES:
        sys.exit(f"usage: stages.py {{{','.join(STAGES)}}} --area NAME")
    if paths.out_dir() == os.path.join(paths.ROOT, "corpus"):
        sys.exit("stages.py writes a generic area's outputs; this area writes to corpus/ (the real area: make build)")
    os.makedirs(W, exist_ok=True)
    STAGES[sys.argv[1]]()
