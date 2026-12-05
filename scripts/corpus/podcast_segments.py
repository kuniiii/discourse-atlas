"""Podcast segments: the topics of one episode, from the show's own chapters (5 Dec 2026, Peter: "podcasts cover
potentially more topic than a single one").

  .venv/bin/python -I scripts/corpus/podcast_segments.py inventory [--write]   # what text each show gives per episode
  .venv/bin/python -I scripts/corpus/podcast_segments.py label --allow-paid [--budget-usd 0.50]   # Jev, cents
  .venv/bin/python -I scripts/corpus/podcast_segments.py build                 # corpus/podcast-segments.json
  .venv/bin/python -I scripts/corpus/podcast_segments.py check                 # the build's file against the inputs

The rule (tested on 12 episodes against a blind judge, research/podcast-segments/notes.md): an episode stays one item
and one dot, placed by its whole text as before, so every count, phrase and current stays as it was. Its segments say
where else it spends its time: the episode is also listed in every cluster that holds ALSO_SHARE or more of its
chaptered time, with a link to the first minute it gets there.

1. Segments come only from the show's own words. Chapters: the timestamp lines of the episode's description, exactly
   as build_spoken.py reads them (spoken_text.clean on the matched YouTube description or the feed notes). Each runs
   to the next; the last to the episode's end. Intro, sponsor, outro and lightning-round chapters
   (spoken_text.DROP_CHAPTER) and chapters under a minute are left out. No chapters: the show's own key-point list,
   each point one segment of equal weight and no time. Neither, or fewer than 3: no segments, one dot only.
   No transcripts (research/spoken.md: a passing mention would count like a subject; Substack's terms bar storing a
   significant portion), and nothing written by a model.
2. Each segment's cluster is a label: Jev (TypeSafe) picks one of the map's 64 cluster names for "Podcast passage
   (<show>), from the episode "<title>": <chapter title>". Chapter titles are too short to place by embedding: on the
   test, the embedding placement agreed with the judge on 34% of segments, Jev on 63% (both read the names; see the
   notes). The answers are committed (labels/podcast-segment-labels.json, keyed by the episode's stable key, the
   chapter start and a hash of the chapter title), so a rebuild costs nothing; a new or changed chapter is asked on
   the next `label` run, and until then it has no cluster and counts for nothing.
3. Time shares: a chapter weighs its length, a key point 1. A cluster with ALSO_SHARE of the labelled weight, other
   than the dot's own, lists the episode as "also discussed here".

Writes corpus/podcast-segments.json: per episode its segments (n, start, end, title, from, cluster, p) and its "also"
clusters (cluster, share, start); per cluster the episodes also discussed there. Chapter titles are in it as they are
in items.jsonl. Atlas-v3's build does not read it, so the page's numbers and the golden parity do not move.
"""
import collections
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths  # noqa: E402
from spoken_text import DROP_CHAPTER, clean, repeated_lines  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
RAW = os.path.join(ROOT, "corpus", "raw", "spoken")
SRC = paths.config()["spoken"]["podcasts"]
MIN_SEGMENTS = 3          # fewer than this: the episode keeps one dot (YouTube's own rule for chapters is 3 or more)
MIN_SECONDS = 60          # a chapter shorter than a minute is a marker, not a topic
ALSO_SHARE = 0.15         # a cluster holding this share of an episode's labelled time lists the episode too
LABELS_FILE = os.path.join(paths.LABELS, "podcast-segment-labels.json")
OUT = paths.out("podcast-segments.json")


def _yt(show):
    d = os.path.join(RAW, show + "-yt", "v")
    out = {}
    if os.path.isdir(d):
        for f in os.listdir(d):
            v = json.load(open(os.path.join(d, f)))
            out[v["id"]] = v
    return out


def raw_text(items):
    """{item id: spoken_text.clean output with chapter times}, re-read the way build_spoken.py read it, and checked:
    the chapter titles must equal the item's own (so the times belong to the chapters the corpus has)."""
    pods = [r for r in items if r["lens"] == "podcasts"]
    by_show = collections.defaultdict(list)
    for r in pods:
        by_show[r["key"].split(":", 1)[1].split("#", 1)[0]].append(r)
    out, bad = {}, []
    for show, rows in by_show.items():
        E = json.load(open(os.path.join(RAW, show, "episodes.json")))
        Y = _yt(show) if SRC[show].get("youtube") else {}
        drop_s = repeated_lines([e["notes_html"] for e in E] + [v.get("description") or "" for v in Y.values()], 10)
        eg = {e["guid"].strip(): e for e in E}
        for r in rows:
            e = eg[r["key"].split("#", 1)[1]]
            m = re.search(r"youtube\.com/watch\?v=([\w-]+)", r["url"] or "")
            if m and m.group(1) in Y and r["text_kind"].endswith("(YouTube)"):   # a feed may link YouTube itself
                yv = Y[m.group(1)]
                c = clean(yv.get("description") or "", drop_s, youtube=True, duration=yv.get("duration"))
                c0 = clean(e["notes_html"], drop=drop_s)
                if len(c0["points"]) > len(c["points"]):
                    c["points"] = c0["points"]
            else:
                c = clean(e["notes_html"], drop=drop_s)
            if [t for _, t in c["chapters"]] != (r.get("chapters") or []):
                bad.append(r["id"])
            out[r["id"]] = c
    assert not bad, f"chapters re-read differ from the corpus for {len(bad)} episodes: {bad[:5]}"
    return out


def segments(r, c):
    """The episode's segments: [{n, start, end, title, from}] (start/end in seconds, None for key points)."""
    dur = r.get("duration") or 0
    ch = c["chapters"]
    segs = []
    if len(ch) >= MIN_SEGMENTS:
        for k, (t, title) in enumerate(ch):
            end = ch[k + 1][0] if k + 1 < len(ch) else (dur or None)
            if DROP_CHAPTER.match(title.strip()) or (end is not None and end - t < MIN_SECONDS):
                continue
            segs.append({"start": int(t), "end": int(end) if end else None, "title": title, "from": "chapter"})
    if len(segs) < MIN_SEGMENTS and len(c["points"]) >= MIN_SEGMENTS:
        segs = [{"start": None, "end": None, "title": p, "from": "key point"} for p in c["points"]]
    if len(segs) < MIN_SEGMENTS:
        return []
    for n, s in enumerate(segs):
        s["n"] = n
    return segs


def seg_text(r, s):
    """The text the embedding test used (research/podcast-segments/embed_place.py)."""
    return f"{r['title']}: {s['title']}"


def jev_text(r, s):
    """The passage as Jev sees it. Every cached answer was asked on this exact text."""
    return f"Podcast passage ({r['source']}), from the episode \"{r['title']}\": {s['title']}"


def seg_key(r, s):
    """Stable: the episode's key, the chapter start (or the point's place) and the title's hash."""
    where = s["start"] if s["from"] == "chapter" else f"p{s['n']}"
    return f"{r['key']}|{where}|{hashlib.sha1(s['title'].encode()).hexdigest()[:8]}"


def all_segments(items):
    C = raw_text(items)
    return {r["id"]: segments(r, C[r["id"]]) for r in items if r["lens"] == "podcasts"}


def names_sha():
    return sha256(os.path.join(paths.LABELS, "names-map.json"))


def sha256(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def label(items, argv):
    """Ask Jev for every segment with no answer (one choice among the 64 cluster names); answers go to LABELS_FILE."""
    import jev
    allow, budget, _ = jev.paid_flags(argv)
    names = json.load(open(os.path.join(paths.LABELS, "names-map.json")))
    crit = {f"c{k}": v["name"] for k, v in sorted(names["clusters"].items(), key=lambda x: int(x[0]))}
    q = {"cluster": {"type": "choice", "instructions": "Which topic of an atlas of AI discourse is this podcast passage about?",
                     "criteria": crit}}
    cache = json.load(open(LABELS_FILE)) if os.path.exists(LABELS_FILE) else \
        {"about": "Jev's pick of one of the map's cluster names for each podcast segment (scripts/corpus/podcast_segments.py)",
         "model": jev.MODEL, "names_sha256": names_sha(), "question": q["cluster"]["instructions"], "answers": {},
         "input_tokens": 0}
    assert cache["names_sha256"] == names_sha(), "the cluster names changed since these labels were asked: ask again into a new file"
    by = {r["id"]: r for r in items}
    text = {}
    for i, segs in all_segments(items).items():
        for s in segs:
            text[seg_key(by[i], s)] = jev_text(by[i], s)
    todo = sorted(k for k in text if k not in cache["answers"])
    print("segments", len(text), "to ask", len(todo), flush=True)

    def pick(k, res):
        p = res["answers"]["cluster"]["probabilities"]
        top = sorted(p.items(), key=lambda x: -x[1])[:3]
        return {"c": int(top[0][0][1:]), "p": round(top[0][1], 3), "next": [[int(c[1:]), round(v, 3)] for c, v in top[1:]]}

    stats = jev.ask_many(todo, lambda k: ({"item": text[k]}, q), pick, cache, LABELS_FILE,
                         agent=paths.user_agent("podcast_segments"), allow_paid=allow, budget_usd=budget,
                         save_every=500, label="podcast segments")
    print("labelled", sum(1 for k in text if k in cache["answers"]), "of", len(text), "; file tokens",
          cache["input_tokens"], "cost $", cache.get("cost_usd"))
    jev.report(stats, LABELS_FILE)


def build(items):
    mp = json.load(open(paths.out("map.json")))
    MI = {o["id"]: o for o in mp["items"]}
    lab = json.load(open(LABELS_FILE)) if os.path.exists(LABELS_FILE) else {"answers": {}, "names_sha256": names_sha()}
    assert lab["names_sha256"] == names_sha(), "labels/podcast-segment-labels.json was asked on other cluster names"
    clusters = {c["id"] for c in mp["clusters"] if c["level"] == "cluster"}
    by = {r["id"]: r for r in items}
    eps, per_cluster = {}, collections.defaultdict(list)
    n_seg = n_lab = 0
    for i, segs in sorted(all_segments(items).items(), key=lambda x: int(x[0][1:])):
        if not segs:
            continue
        r = by[i]
        rows, wsum = [], collections.Counter()
        first = {}
        for s in segs:
            a = lab["answers"].get(seg_key(r, s))
            n_seg += 1
            w = (s["end"] - s["start"]) if s["from"] == "chapter" and s["end"] else 1.0
            row = {**s, "cluster": a["c"] if a else None, "p": a["p"] if a else None}
            rows.append(row)
            if a:
                assert a["c"] in clusters, f"{i}: label names cluster {a['c']}, not on the map"
                n_lab += 1
                wsum[a["c"]] += w
                first.setdefault(a["c"], s["start"])
        tot = sum(wsum.values())
        dot = MI[i]["cluster"]
        also = [{"cluster": c, "share": round(x / tot, 3), "start": first[c]}
                for c, x in wsum.most_common() if tot and x / tot >= ALSO_SHARE and c != dot]
        eps[i] = {"key": r["key"], "dot_cluster": dot,
                  "dot_share": round(wsum.get(dot, 0) / tot, 3) if tot else None, "segments": rows, "also": also}
        for a in also:
            per_cluster[a["cluster"]].append({"id": i, "share": a["share"], "start": a["start"]})
    out = {"meta": {"made_by": "scripts/corpus/podcast_segments.py build", "also_share": ALSO_SHARE,
                    "min_segments": MIN_SEGMENTS, "min_seconds": MIN_SECONDS,
                    "labels": paths.rel(LABELS_FILE), "labels_sha256": sha256(LABELS_FILE) if os.path.exists(LABELS_FILE) else None,
                    "map_sha256": sha256(paths.out("map.json")),
                    "episodes": sum(1 for r in items if r["lens"] == "podcasts"), "episodes_with_segments": len(eps),
                    "segments": n_seg, "segments_labelled": n_lab,
                    "episodes_also_listed": sum(1 for e in eps.values() if e["also"]),
                    "also_entries": sum(len(e["also"]) for e in eps.values())},
           "episodes": eps,
           "clusters": {str(c): sorted(v, key=lambda x: -x["share"]) for c, v in sorted(per_cluster.items())}}
    json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=0)
    print(json.dumps(out["meta"], indent=1))


def check(items):
    """The file on disk matches its inputs: the same map and labels, every episode still in the corpus with the same
    dot cluster, every label inside the map."""
    d = json.load(open(OUT))
    mp = json.load(open(paths.out("map.json")))
    MI = {o["id"]: o for o in mp["items"]}
    by = {r["id"]: r for r in items}
    bad = []
    if d["meta"]["map_sha256"] != sha256(paths.out("map.json")):
        bad.append("map.json changed since the build: run build again")
    if os.path.exists(LABELS_FILE) and d["meta"]["labels_sha256"] != sha256(LABELS_FILE):
        bad.append("the labels changed since the build: run build again")
    for i, e in d["episodes"].items():
        if i not in by or by[i]["key"] != e["key"]:
            bad.append(f"{i}: not the same episode any more")
        elif MI[i]["cluster"] != e["dot_cluster"]:
            bad.append(f"{i}: its dot moved to another cluster")
    for b in bad[:10]:
        print("FAIL", b)
    print("podcast segments:", "ok" if not bad else f"{len(bad)} problems")
    return not bad


def inventory(items):
    C = raw_text(items)
    rows = collections.defaultdict(collections.Counter)
    nch = collections.defaultdict(list)
    for r in items:
        if r["lens"] != "podcasts":
            continue
        c, S = C[r["id"]], r["source"]
        rows[S]["episodes"] += 1
        rows[S]["chapters with times (3+)"] += len(c["chapters"]) >= MIN_SEGMENTS
        rows[S]["key-point list (3+)"] += len(c["points"]) >= MIN_SEGMENTS
        rows[S]["transcript link in feed"] += bool(r.get("transcript_url"))
        sg = segments(r, c)
        rows[S]["segments from chapters"] += bool(sg) and sg[0]["from"] == "chapter"
        rows[S]["segments from key points"] += bool(sg) and sg[0]["from"] == "key point"
        rows[S]["notes only (one dot)"] += not sg
        if sg:
            nch[S].append(len(sg))
    for S in rows:
        L = sorted(nch[S])
        rows[S]["median segments"] = L[len(L) // 2] if L else 0
    return {S: dict(v) for S, v in sorted(rows.items(), key=lambda x: -x[1]["episodes"])}


def main(argv):
    items = [json.loads(l) for l in open(paths.out("items.jsonl"))]
    cmd = argv[:1]
    if cmd == ["inventory"]:
        inv = inventory(items)
        print(json.dumps(inv, indent=1))
        if "--write" in argv:
            json.dump(inv, open(os.path.join(ROOT, "research", "podcast-segments", "inventory.json"), "w"), indent=1)
    elif cmd == ["label"]:
        label(items, argv[1:])
    elif cmd == ["build"]:
        if not os.path.isdir(os.path.join(RAW, "latentspace")) and os.path.exists(OUT):
            print("corpus/raw/spoken is not here (a clean clone): kept the committed", paths.rel(OUT))
            return
        build(items)
    elif cmd == ["check"]:
        sys.exit(0 if check(items) else 1)
    elif cmd == ["segments"]:   # the bare segments for the research scripts (corpus/work/podcast-segments.json)
        out = {i: sg for i, sg in all_segments(items).items() if sg}
        json.dump(out, open(os.path.join(paths.out("work"), "podcast-segments.json"), "w"), ensure_ascii=False)
        print(len(out), "episodes with segments,", sum(len(v) for v in out.values()), "segments")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
