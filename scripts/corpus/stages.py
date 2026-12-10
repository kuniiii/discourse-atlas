"""The generic stages for any area whose sources have adapters (pipeline/DESIGN.md sections 1 and 2). Every input comes
from areas/<area>/ (area.yaml and the files it names); every output goes under the area's output folder (paths.out():
runs/<area>/ by default), never corpus/.

  .venv/bin/python -I scripts/corpus/stages.py STAGE --area NAME

  fetch       what the sources need from the network (fetch_area.py), kept once         raw/<source>/
  normalise   each source through its adapter (adapters.py) into one record shape      work/normalised.jsonl
  select      the window, the topic rule (topic_rules.py), repeated titles, caps;      items.jsonl, counts.json,
              why each item left                                                         work/dropped.jsonl
  text        the text each item is embedded by (area.yaml text)                       work/text.jsonl
  embed       vectors per item: committed ones (kind frozen, checked by text hash) or  work/emb-<kind>.npy (+ ids, meta)
              the real area's model (kind gemma; a text embedded before is not embedded again)
  phrases     phrases by code (phrases_code.py), no model review (area.yaml phrases)   phrases.json, item_phrases.json
  space       make_space.py: each lens centred, CORAL                                  work/space-<kind>-coral0.3.npy
  map         build_map.py: UMAP 2D and 10D, Ward levels (area.yaml map)               map.json
  currents    build_currents.py: phrase communities (area.yaml currents)               currents.json
  brief       what a namer needs for each region and place (area_names.py)              work/brief.txt, naming-prompt.txt
  names       the names of areas/<area>/labels/names.json, if there is one              into map.json, currents.json
  export      atlas-v3/build.py with the area's page section, then the names            export/atlas.v1.json
  check       recount the export's main numbers from the stage files, apart from the packer
  method      what made each output: config, inputs and outputs with sha256            method.json, export/method.json
  page        atlas-v4/build_area.py: the folder of files that opens as the map        site/
  graph       graph.py: what the works name, what goes together, who cites or links to whom     graph.json
  atlas       all of them in that order (make atlas AREA=name); a stage whose inputs have not changed is skipped

space, map, currents and export run the real area's scripts on this area (they read its config and write under its
output folder). `make demo AREA=examples/tiny` runs the stages that need no network. docs/NEW-AREA.md says how to
make an area.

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


# ---------------- fetch ----------------
def fetch():
    """What the sources need from the network (fetch_area.py, in a process of its own: no other stage may import it)."""
    import adapters
    if any(s.get("kind") in adapters.FETCHED for s in sources.SOURCES):
        _script("scripts/corpus/fetch_area.py")
    else:
        print("fetch: no source of this area is fetched")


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
            i = f"{src['id']}:{rec['id']}"
            rows.append({
                "id": i, "key": rec.get("key") or i, "lens": src["lens"], "source": src["id"],
                "source_label": rec["label"], "source_group": src["id"], "source_kind": src["kind"],
                "date": d, "month": mo, "quarter": f"{mo[:4]}-Q{q}", "period": f"{mo[:4]}-H{1 if q <= 2 else 2}",
                "url": rec.get("url") or "", "title": re.sub(r"\s+", " ", str(rec["title"])).strip(),
                "text": re.sub(r"\s+", " ", str(rec.get("text") or "")).strip(), "fixture": bool(rec.get("fixture")),
                **{k: rec[k] for k in ("ref", "project", "signal", "ext_url") if rec.get(k) not in (None, "")},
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
def off_topic(r):
    """None when the item is on topic, else why not: its source's own topic rule, or the area's (topic_rules.py)."""
    import topic_rules
    src = next((s for s in sources.SOURCES if s["id"] == r["source"]), {})
    rule = src.get("topic") if src.get("topic") is not None else CFG.get("topic")
    why = topic_rules.judge(rule, r)
    return why and ((rule or {}).get("drop_reason") or why)


def capped(rows):
    """Each source's cap (area.yaml sources: `cap`, and `cap_per_label` for each source label): a seeded random sample
    spread over the months in proportion to what each holds (sampling.quarter_sample, with months for quarters).
    Returns the ids that stay and a line per cap for counts.json."""
    from sampling import quarter_sample
    out, said = {r["id"] for r in rows}, []
    for src in sources.SOURCES:
        mine = [r for r in rows if r["source"] == src["id"]]
        seed = str(src.get("cap_seed", src["id"]))
        if src.get("kind") in ("proceedings", "pmlr") and src.get("cap"):   # drawn from the list before the papers were read
            import adapters
            _, of = adapters.drawn(src)
            said.append({"source": src["id"], "of": of, "kept": len(mine), "seed": seed, "how": "a random sample of the list, drawn before the papers were read"})
        groups = []
        if src.get("cap_per_label"):
            by = collections.defaultdict(list)
            for r in mine:
                by[r["source_label"]].append(r)
            groups += [(lab, v, int(src["cap_per_label"]), f"{seed}|{lab}") for lab, v in sorted(by.items())]
        groups.append((None, None, int(src["cap"]) if src.get("cap") else None, seed))
        for lab, v, cap, sd in groups:
            v = [r for r in (v if v is not None else mine) if r["id"] in out]
            if cap is None or len(v) <= cap:
                continue
            months = collections.defaultdict(list)
            for r in v:
                months[r["month"]].append(r["id"])
            stay = set(quarter_sample(months, cap, sd))
            out -= {r["id"] for r in v} - stay
            said.append({"source": src["id"], **({"label": lab} if lab else {}), "of": len(v), "kept": len(stay), "seed": sd,
                         "how": "a random sample, spread over the months in proportion"})
    return out, said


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
    by_title = (CFG.get("dedup") or {}).get("title", True)   # dedup: {title: false} keeps items that share a title
    keep, dropped, seen = [], [], {}

    def leave(r, why):
        dropped.append({"id": r["id"], "why": why, "title": r["title"][:120]})
    for r in sorted(rows, key=lambda r: (r["date"], r["id"])):
        t = re.sub(r"[^\w]+", " ", r["title"].lower()).strip()
        why = ("outside the window, " + window.LABEL if not window.in_window(r["date"])
               else "no title" if not t
               else off_topic(r))
        if why:
            leave(r, why)
            continue
        r.update({"ai": True, "in_fit": True, "pool_weight": 1.0})   # on topic
        k = (r["lens"], t) if by_title else r["id"]
        if k in seen:   # the same title twice: the one with the larger signal (points), else the first
            old = keep[seen[k]]
            if (r.get("signal") or 0) <= (old.get("signal") or 0):
                leave(r, "the same title again in this lens")
                continue
            leave(old, "the same title again in this lens")
            keep[seen[k]] = r
            continue
        seen[k] = len(keep)
        keep.append(r)
    stay, caps = capped(keep)
    for r in keep:
        if r["id"] not in stay:
            leave(r, "over its source's cap (a seeded sample)")
    keep = sorted((r for r in keep if r["id"] in stay), key=lambda r: (r["date"], r["id"]))
    # a large map is fitted on a seeded sample (area.yaml map.fit_cap) and the other items are placed on it
    fit_cap = (CFG.get("map") or {}).get("fit_cap")
    if fit_cap and len(keep) > int(fit_cap):
        from sampling import quarter_sample
        by = collections.defaultdict(list)
        for r in keep:
            by[f"{r['lens']}|{r['month']}"].append(r["id"])
        fit = set(quarter_sample(by, int(fit_cap), "fit"))
        for r in keep:
            r["in_fit"] = r["id"] in fit
    _jsonl(paths.out("items.jsonl"), keep)
    _jsonl(os.path.join(W, "dropped.jsonl"), dropped)
    why = dict(collections.Counter(re.sub(r" \(.*", "", d["why"]) for d in dropped))
    json.dump({**counts(keep), "caps": caps, "left": why}, open(paths.out("counts.json"), "w"), indent=1)
    print(f"select: {len(keep)} kept, {len(dropped)} left ({why}) -> {paths.out_rel('items.jsonl')}, {paths.out_rel('counts.json')}")
    for c in caps:
        print(f"  cap: {c}")


# ---------------- text ----------------
def hn_texts():
    """{item id: {"self", "comments"}}: what fetch_hn_comments.py fetched for the area's Hacker News stories, where
    area.yaml says text.hn_text: true. Empty when it is not there: the stories then have their titles alone."""
    f = paths.raw("hn-text.jsonl")
    if not (CFG.get("text") or {}).get("hn_text") or not os.path.exists(f):
        return {}
    return {r["id"]: r for r in _read(f)}


def text_of(r, said=None):
    """The item's text. With `said` (hn_texts), a story's own text and then its first comments follow its title: they
    place the story on the map, and nothing else reads the comments. area.yaml text.explain adds a few words to a text
    that has a given word (as in topic_rules: "=Fable" keeps its case), for a name the embedding model takes for
    something else; no reader sees them."""
    from topic_rules import hits
    t, cut, join = CFG.get("text") or {}, int((CFG.get("text") or {}).get("max_chars", 8000)), (CFG.get("text") or {}).get("joiner", ". ")
    own = join.join(own_parts(r, t.get("fields", ["title", "text"]), said))[:cut]
    s = join.join([own] + [c for c in (said or {}).get("comments") or [] if c])[:cut]
    more = t.get("explain") or {}
    return s + "".join(f" ({more[w]})" for w in hits(list(more), own))


def own_parts(r, fields, said=None):
    """What the item itself says: its fields, and a story's own text."""
    parts = [p for p in (str(r.get(f) or "").strip() for f in fields) if p]
    mine = str((said or {}).get("self") or "").strip()
    return parts + ([mine] if mine and not any(mine in p for p in parts) else [])


def text():
    _need("text", [("items.jsonl", "stages.py select")])
    items, hn_ = _read(paths.out("items.jsonl")), hn_texts()
    rows = [{"id": r["id"], "text": text_of(r, hn_.get(r["id"]))} for r in items]
    for r in rows:
        r["sha256"] = hashlib.sha256(r["text"].encode()).hexdigest()
    _jsonl(os.path.join(W, "text.jsonl"), rows)
    print(f"text: {len(rows)} texts -> {paths.out_rel('work', 'text.jsonl')}")
    if (CFG.get("text") or {}).get("hn_text"):
        said = [hn_.get(r["id"]) for r in items]
        print(f"  stories fetched: {sum(1 for s in said if s)} of {len(said)}; {sum(1 for s in said if s and s.get('self'))} have a text of their own, "
              f"{sum(1 for s in said if s and s.get('comments'))} have comments"
              + ("" if hn_ else f"; {paths.out_rel('raw', 'hn-text.jsonl')} is not there (scripts/corpus/fetch_hn_comments.py makes it): titles alone"))


# ---------------- embed ----------------
def _gemma(strings):
    os.environ.setdefault("HF_HUB_OFFLINE", "0")
    import embed_rich
    m = embed_rich.model(int(os.environ.get("THREADS", "4")))
    return embed_rich.run(m, strings, 16), embed_rich.MODEL, embed_rich.PREFIX


def _cache_dir():
    return os.path.join(W, "emb-cache")


def _cached():
    """{text sha256: vector} of every text this area has embedded with gemma (work/emb-cache/: one file per 512)."""
    import numpy as np
    out = {}
    for f in sorted(os.listdir(_cache_dir())) if os.path.isdir(_cache_dir()) else []:
        if f.endswith(".json") and os.path.exists(os.path.join(_cache_dir(), f[:-5] + ".npy")):
            V = np.load(os.path.join(_cache_dir(), f[:-5] + ".npy"))
            out.update(zip(json.load(open(os.path.join(_cache_dir(), f))), V))
    return out


def _reused():
    """{item key: vector} from vectors another area already made (area.yaml embed.reuse: a list of {vectors, items,
    sources}). `vectors` is an .npy of unit rows with its .ids.json beside it, `items` the JSON lines that give each
    id its key; only the items of `sources` take them. They must come from the same model."""
    import numpy as np
    out = {}
    for spec in (CFG.get("embed") or {}).get("reuse") or []:
        vec, rows = paths.find(spec["vectors"]), paths.find(spec["items"])
        if not vec or not rows:
            print(f"embed: {spec['vectors']} or {spec['items']} is not on this machine; its items are embedded here")
            continue
        meta = json.load(open(vec[:-4] + ".json"))
        key = {r["id"]: r.get("key", r["id"]) for r in _read(rows)}
        V = np.load(vec, mmap_mode="r")
        for n, i in enumerate(json.load(open(vec[:-4] + ".ids.json"))):
            for src in spec["sources"]:
                out[(src, key.get(i))] = (V, n, meta["model"])
    return out


def _embed_gemma(T):
    """Vectors for texts, from the cache where it has them; the others in lots of 512, each kept as soon as it is made,
    so a run that is cut goes on from there."""
    import numpy as np, time
    import embed_rich
    items = {r["id"]: r for r in _read(paths.out("items.jsonl"))}
    ready, reuse, have = {}, _reused(), _cached()
    for t in T:
        k = (items[t["id"]]["source"], items[t["id"]]["key"])
        if k in reuse:
            V, n, model = reuse[k]
            if model != embed_rich.MODEL:
                raise SystemExit(f"embed: the vectors to reuse are from {model}, not {embed_rich.MODEL}")
            ready[t["id"]] = np.array(V[n], dtype=np.float32)
        elif t["sha256"] in have:
            ready[t["id"]] = have[t["sha256"]]
    from_reuse = sum(1 for t in T if (items[t["id"]]["source"], items[t["id"]]["key"]) in reuse)
    todo = {t["sha256"]: t["text"] for t in T if t["id"] not in ready}
    left = sorted(todo.items(), key=lambda x: (len(x[1]), x[0]))
    print(f"embed: {len(T)} texts; {from_reuse} reused from another area, {len(ready) - from_reuse} embedded before, {len(left)} to do", flush=True)
    if left:
        os.makedirs(_cache_dir(), exist_ok=True)
        m, t0 = embed_rich.model(int(os.environ.get("THREADS", "4"))), time.time()
        for a in range(0, len(left), 512):
            lot = left[a:a + 512]
            V = embed_rich.run(m, [x for _, x in lot], 8 if len(lot[-1][1]) > 1500 else 32)
            stem = os.path.join(_cache_dir(), hashlib.sha256("".join(s for s, _ in lot).encode()).hexdigest()[:16])
            np.save(stem + ".npy", V)
            json.dump([s for s, _ in lot], open(stem + ".json", "w"))
            have.update(zip((s for s, _ in lot), V))
            print(f"  {a + len(lot)} of {len(left)}, {time.time() - t0:.0f} s", flush=True)
        for t in T:
            if t["id"] not in ready:
                ready[t["id"]] = have[t["sha256"]]
    X = np.stack([ready[t["id"]] for t in T]).astype(np.float32)
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    return X, {"model": embed_rich.MODEL, "prefix": embed_rich.PREFIX, "kind": "gemma", "rows": len(T), "reused": from_reuse}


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
        X, m = _embed_gemma(T)
    else:
        raise SystemExit(f"area.yaml embed.kind {kind!r}: use frozen or gemma")
    if E.get("passages"):   # the long texts count too: the share of each vector that is the mean of its passages
        X, m = _with_passages(X, m, float(E["passages"]), T)
    name = f"emb-{kind}"
    os.makedirs(W, exist_ok=True)
    np.save(os.path.join(W, name + ".npy"), X.astype(np.float32))
    json.dump([t["id"] for t in T], open(os.path.join(W, name + ".ids.json"), "w"))
    json.dump(m, open(os.path.join(W, name + ".json"), "w"), indent=1)
    print(f"embed: {X.shape} ({kind}, {m['model']}) -> {paths.out_rel('work', name + '.npy')}")


def _with_passages(X, m, weight, T):
    """area.yaml embed.passages: the works with a long text (passages.py make, then embed) are placed by it too."""
    import numpy as np
    import passages
    stem = os.path.join(W, "passages-gemma")
    if not os.path.exists(stem + ".npy"):
        print("embed: work/passages-gemma.npy is not there (passages.py make, embed): the items' own texts do it alone")
        return X, m
    lens = {r["id"]: r["lens"] for r in _read(paths.out("items.jsonl"))}
    said, n = passages.means(stem, [t["id"] for t in T]), 0
    for one in sorted(set(lens.values())):
        rows = [k for k in sorted(said) if lens[T[k]["id"]] == one]
        if rows:
            X[rows] = passages.settled(X[rows], np.stack([said[k] for k in rows]), weight)
            n += len(rows)
    print(f"embed: {n} of {len(T)} vectors are {weight:g} the mean of their long text's passages")
    return X, {**m, "passages": {"weight": weight, "works": n, "sha256": sha256(stem + ".npy")}}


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


def _write_phrases(found, items, N, made_by, of):
    """phrases.json and item_phrases.json from [(key, display, [ids])]."""
    rows = []
    for k, shown, ids in found:
        rows.append({"key": k, "display": shown, "type": "topic", "keep": True, "words": len(k.split()), "df": len(ids),
                     "df_lens": dict(collections.Counter(items[i]["lens"] for i in ids)),
                     "by_period": dict(collections.Counter(f"{items[i]['lens']}|{items[i]['period']}" for i in ids)),
                     "ids": ids})
    ip = collections.defaultdict(list)
    for r in rows:
        for i in r["ids"]:
            ip[i].append(r["key"])
    json.dump({"made_by": made_by, "phrases": rows}, open(paths.out("phrases.json"), "w"), ensure_ascii=False)
    json.dump({i: sorted(v) for i, v in sorted(ip.items())}, open(paths.out("item_phrases.json"), "w"), ensure_ascii=False)
    print(f"phrases: {len(rows)} phrases ({of}), {sum(len(v) for v in ip.values())} item-phrase links, "
          f"{len(ip)} of {N} items carry one -> {paths.out_rel('phrases.json')}")


def noun_phrases(P):
    """Phrases by phrases_code.py: nouns and the words before them, forms joined, words found in items about anything
    left out (that rule reads the vectors, so the embed stage comes first)."""
    import numpy as np
    import phrases_code as pc
    items = {r["id"]: r for r in _read(paths.out("items.jsonl"))}
    fields = P.get("fields") or (CFG.get("text") or {}).get("fields", ["title", "text"])
    stop = pc.EDGE | STOP | set(str(P.get("stop_words") or "").split())
    ids = list(items)
    hn_ = hn_texts()   # a story's own text has phrases; its comments never do
    texts = [pc.clean(" . ".join(own_parts(items[i], fields, hn_.get(i))))[:int(P.get("max_chars", 6000))] for i in ids]
    per = {i: pc.candidates(tok, tag, int(P.get("max_words", 3)), stop) for i, (tok, tag) in zip(ids, pc.tagged(texts))}
    stem = os.path.join(W, f"emb-{_kind()}")
    X = order = None
    if os.path.exists(stem + ".npy"):
        X, order = np.load(stem + ".npy"), json.load(open(stem + ".ids.json"))
        if set(order) != set(ids):
            raise SystemExit("phrases: the vectors are not of today's items (run the embed stage first)")
        lens = np.array([items[i]["lens"] for i in order])   # each kind of item less its own mean: else a word that
        for one in set(lens):                                # only papers use looks like a subject
            X[lens == one] -= X[lens == one].mean(0)
    found, why = pc.choose(per, P, X, order)
    _write_phrases(found, items, len(ids), "code: adjectives and nouns that end in a noun, in "
                   f"{P.get('min_items', 4)} or more items; plural and hyphen forms joined; no model review "
                   "(scripts/corpus/phrases_code.py)", "; ".join(f"{k} {v}" for k, v in why.items()))


def phrases():
    _need("phrases", [("work/text.jsonl", "stages.py text"), ("items.jsonl", "stages.py select")])
    P = CFG.get("phrases") or {}
    if P.get("kind", "noun_phrases") == "noun_phrases":
        return noun_phrases(P)
    if P["kind"] != "ngrams":
        raise SystemExit("area.yaml phrases.kind: a generic area has noun_phrases and ngrams (the AI area: build_phrases.py)")
    maxw, min_items, max_share = int(P.get("max_words", 3)), int(P.get("min_items", 4)), float(P.get("max_share", 0.25))
    items = {r["id"]: r for r in _read(paths.out("items.jsonl"))}
    T = _read(os.path.join(W, "text.jsonl"))
    hn_ = hn_texts()
    if hn_:   # no phrase from a comment
        T = [{**t, "text": text_of(items[t["id"]], {**hn_.get(t["id"], {}), "comments": []})} for t in T]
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
    _write_phrases([(k, k, sorted(cand[k])) for k in sorted(keep, key=lambda k: (-len(cand[k]), k))], items, len(T),
                   f"code: word n-grams of 1 to {maxw} words in {min_items} or more items and at most {max_share:g} of "
                   "them; no model review (scripts/corpus/stages.py phrases)", f"of {len(df)} n-grams")


# ---------------- method ----------------
OUTPUTS = ["items.jsonl", "counts.json", "phrases.json", "item_phrases.json", "map.json", "currents.json",
           "export/atlas.v1.json"]


def method():
    _need("method", [("export/atlas.v1.json", "make demo (the export stage)")])
    files = {}
    for f in [paths.CONFIG] + [paths.find(s["path"]) for s in sources.SOURCES if s.get("path")]:
        files[paths.rel(f)] = sha256(f)
    fetched = {}   # what the fetch stage kept: how many files per source, and one hash over them
    for s in sources.SOURCES:
        d = paths.raw(s["id"])
        fs = sorted(os.listdir(d)) if os.path.isdir(d) else []
        if fs:
            fetched[s["id"]] = {"files": len(fs), "sha256": hashlib.sha256("".join(sha256(os.path.join(d, f)) for f in fs).encode()).hexdigest()}
    E = CFG.get("embed") or {}
    if E.get("kind") == "frozen":
        files[paths.rel(os.path.join(paths.AREA, E["vectors"]))] = sha256(os.path.join(paths.AREA, E["vectors"]))
    emb = json.load(open(os.path.join(W, f"emb-{E.get('kind', 'gemma')}.json")))
    m = {
        "schema": "method.v1", "area": paths.NAME, "title": CFG.get("title", paths.NAME),
        "fixture": all(r.get("fixture") for r in _read(paths.out("items.jsonl"))),
        "window": window.LABEL, "lenses": CFG["lenses"],
        "sources": [{k: s.get(k) for k in ("id", "kind", "lens", "label")} for s in sources.SOURCES],
        "inputs": files, "fetched": fetched, "caps": json.load(open(paths.out("counts.json"))).get("caps", []),
        "stages": ORDER,
        "by_code": ["selection", "phrases (n-grams)" if (CFG.get("phrases") or {}).get("kind") == "ngrams" else "phrases (nouns)", "space (centre + CORAL)", "map (UMAP, Ward)", "currents (Louvain)",
                    "the page's numbers"],
        "by_model": {"embedding": emb["model"] + (" (committed vectors)" if emb["kind"] == "frozen" else ""),
                     "names": "a model's names, in labels/names.json" if os.path.exists(os.path.join(paths.LABELS, "names.json"))
                     else "none: regions, clusters and currents are named by their top phrases (code)"
                     if (CFG.get("names") or {}).get("kind", "code") == "code" else "a model's names, committed under labels/"},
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


def brief():
    import area_names
    area_names.brief()


def names():
    import area_names
    area_names.names()


def export():
    _script("atlas-v3/build.py")
    import area_names
    f = paths.out("export", "atlas.v1.json")
    D = json.load(open(f))
    n = area_names.on_export(D, json.load(open(paths.out("map.json"))), json.load(open(paths.out("currents.json"))))
    if n:
        D["meta"].setdefault("area", {})["names_by"] = "labels/names.json"
    items = {r["id"]: r for r in _read(paths.out("items.jsonl"))}
    for k in ("ref", "project"):   # where to look and which project, for the areas whose items say
        if any(r.get(k) for r in items.values()):
            D["items"][k] = [items[i].get(k) or "" for i in D["items"]["id"]]
    with open(f, "w", encoding="utf-8") as out:
        out.write(json.dumps(D, ensure_ascii=False, separators=(",", ":")))
    print(f"export: {n} groups carry a given name -> {paths.out_rel('export', 'atlas.v1.json')}")


def page():
    """The folder of static files that opens as the map (atlas-v4/build_area.py), in <outputs>/site."""
    import subprocess
    tool = os.path.join(paths.ROOT, "atlas-v4", "build_area.py")
    if not os.path.exists(tool):
        print("page: atlas-v4/build_area.py is not here; the export is the result")
        return
    r = subprocess.run([sys.executable, tool, "--run", paths.out_dir(), "--area-dir", paths.AREA, "--out", paths.out("site")],
                       env={**os.environ, "DAP_AREA": paths.NAME}, cwd=paths.ROOT)
    if r.returncode:
        raise SystemExit(f"atlas-v4/build_area.py failed (exit {r.returncode})")


# ---------------- the whole run, with resume ----------------
# what each stage reads: area.yaml sections, files under the output folder, and code. A stage whose reading is the same
# as at its last good run is skipped (work/stamps.json); fetch, brief and names are cheap and always run.
READS = {
    "normalise": (["lenses", "sources"], ["raw"], ["adapters.py", "parse_area.py"]),
    "select": (["window", "topic", "sources", "dedup", "map.fit_cap"], ["work/normalised.jsonl"], ["topic_rules.py", "sampling.py"]),
    "text": (["text"], ["items.jsonl", "raw/hn-text.jsonl"], ["topic_rules.py"]),
    "embed": (["embed"], ["work/text.jsonl", "work/passages-gemma.npy"] if (CFG.get("embed") or {}).get("passages") else ["work/text.jsonl"], []),
    "phrases": (["phrases", "text"], ["items.jsonl", "work/text.jsonl", "raw/hn-text.jsonl", "work/emb-*.npy"], ["phrases_code.py"]),
    "space": ([], ["items.jsonl", "work/emb-*.npy"], ["make_space.py"]),
    "map": (["map"], ["items.jsonl", "work/space-*.npy", "phrases.json"], ["build_map.py"]),
    "currents": (["currents"], ["items.jsonl", "phrases.json"], ["build_currents.py"]),
    "export": (["lenses", "sides", "window", "sources", "page", "names", "map", "title"],
               ["items.jsonl", "map.json", "currents.json", "phrases.json", "item_phrases.json", "counts.json"],
               ["../../atlas-v3/build.py", "area_names.py"]),
    "check": ([], ["export/atlas.v1.json", "map.json"], []),
    "method": ([], ["export/atlas.v1.json", "counts.json"], []),
    "graph": (["graph"], ["items.jsonl", "phrases.json", "item_phrases.json", "raw/hn-text.jsonl", "raw/s2-refs/*", "work/passages.jsonl"],
              ["graph.py", "graph_refs.py", "graph_names.py", "graph_names.txt", "graph_kinds.txt"]),
}
MAKES = {"normalise": "work/normalised.jsonl", "select": "items.jsonl", "text": "work/text.jsonl", "embed": "work/emb-{kind}.npy",
         "phrases": "phrases.json", "space": "work/space-{kind}-coral0.3.npy", "map": "map.json", "currents": "currents.json",
         "export": "export/atlas.v1.json", "method": "method.json", "graph": "graph.json"}


def reads(stage):
    """A hash of everything a stage reads."""
    import glob
    cfg, files, code = READS[stage]
    h = hashlib.sha256()
    for k in cfg:
        v = CFG
        for part in k.split("."):
            v = (v or {}).get(part)
        h.update(f"{k}={json.dumps(v, sort_keys=True, default=str)}\n".encode())
    look = [g for f in files for g in (sorted(glob.glob(paths.out(f, "**"), recursive=True)) if os.path.isdir(paths.out(f)) else sorted(glob.glob(paths.out(f))))]
    if stage == "normalise":   # the files of frozen and shared sources, wherever they are
        for s in sources.SOURCES:
            for k in ("path", "months_in"):
                f = paths.find(s[k]) if s.get(k) else None
                look += sorted(glob.glob(os.path.join(f, "*.json"))) if f and os.path.isdir(f) else [f] if f else []
    look += [os.path.join(paths.ROOT, "scripts", "corpus", c) for c in code]
    for f in look:
        if os.path.isfile(f):
            h.update(f"{os.path.basename(f)} {sha256(f)}\n".encode())
    return h.hexdigest()


def atlas():
    """Every stage in order, each in its own process; the ones with nothing new to read are skipped. FORCE=1 runs
    them all; NO_PAGE=1 stops before the page."""
    import subprocess, time
    path, force = os.path.join(W, "stamps.json"), bool(os.environ.get("FORCE"))
    stamps = json.load(open(path)) if os.path.exists(path) else {}
    for st in ATLAS:
        if st == "page" and os.environ.get("NO_PAGE"):   # the page's own build takes minutes on a large map
            print("== page: left out (NO_PAGE)")
            continue
        key = reads(st) if st in READS else None
        made = paths.out(MAKES[st].format(kind=_kind())) if st in MAKES else None
        if key and not force and stamps.get(st) == key and (made is None or os.path.exists(made)):
            print(f"== {st}: nothing new")
            continue
        print(f"== {st}", flush=True)
        t0 = time.time()
        r = subprocess.run([sys.executable, "-I", os.path.abspath(__file__), st, "--area", paths.NAME], env={**os.environ, "DAP_AREA": paths.NAME})
        if r.returncode:
            raise SystemExit(f"make atlas stopped at {st} (exit {r.returncode}). Run it again when the cause is fixed: it goes on from here.")
        if key:
            stamps = {**stamps, st: key}
            json.dump(stamps, open(path, "w"), indent=1)
        print(f"   {time.time() - t0:.0f} s", flush=True)
    print(f"atlas: {paths.NAME} is in {paths.rel(paths.out_dir())}")


def graph():
    """The graph of the map (docs/GRAPH.md). It reads what graph_fetch.py and passages.py kept, where they ran."""
    _script("scripts/corpus/graph.py")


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
        spec = next((x for x in (CFG.get("page") or {}).get("groups") or [] if x["key"] == g["key"]), None)

        def hit(it, m=spec and spec["match"]):
            return all((it.get(k) in v) if isinstance(v, list) else (not hit(it, v)) if k == "not" else it.get(k) == v
                       for k, v in m.items())
        same(f"group {g['key']} n (mask)", g["n"], sum(1 for m in I["m"] if m >> b & 1))
        if spec:   # a group the page adds by itself has no match in area.yaml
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


ORDER = ["normalise", "select", "text", "embed", "phrases", "space", "map", "currents", "export", "check", "method"]
ATLAS = ["fetch", "normalise", "select", "text", "embed", "phrases", "space", "map", "currents", "brief", "names", "export",
         "check", "method", "graph", "page"]
STAGES = {"fetch": fetch, "normalise": normalise, "select": select, "text": text, "embed": embed, "embed-fixture": embed_fixture,
          "phrases": phrases, "space": space, "map": map_, "currents": currents, "brief": brief, "names": names, "export": export,
          "check": check, "method": method, "graph": graph, "page": page, "atlas": atlas}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in STAGES:
        sys.exit(f"usage: stages.py {{{','.join(STAGES)}}} --area NAME")
    if paths.out_dir() == os.path.join(paths.ROOT, "corpus"):
        sys.exit("stages.py writes a generic area's outputs; this area writes to corpus/ (the real area: make build)")
    if os.environ.get("DAP_AREA_DIR") and not os.environ.get("DAP_OUT") and not CFG.get("outputs"):
        sys.exit("DAP_AREA_DIR names an area outside the repository: set DAP_OUT to a folder for its outputs too")
    os.makedirs(W, exist_ok=True)
    STAGES[sys.argv[1]]()
