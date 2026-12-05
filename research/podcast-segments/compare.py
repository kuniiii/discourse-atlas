"""Compare the ways to place a multi-topic episode, on the test sample against a blind judge, and over every episode.

  systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \
      .venv/bin/python -I research/podcast-segments/compare.py [--vtt DIR]

Reads corpus/work/podcast-segments-placed.json (embed_place.py), -jev.json (jev_place.py), -judge.json (a blind judge:
a model that saw only the cluster names, the notes and the chapter titles, never a method's output) and
research/podcast-segments/sample-ids.json. Writes research/podcast-segments/results.json (numbers only, cluster ids,
no show text) and corpus/work/podcast-segments-sample-view.json (local: with titles, for the comparison page).

Methods (each gives an episode a set of clusters and a primary one):
  whole      today: one dot from the whole text (map.json)
  dots       (a) every segment its own dot, placed by place_new's rule on "<episode title>: <chapter title>"
  also       (b) the whole dot stays; the episode is also listed in each cluster holding SHARE or more of its time
  dominant   (c) one dot, in the cluster holding most of its time
  jev        (d) the segments labelled by Jev with one of the 64 cluster names (label-based, not geometric)
  bare       (a) with the chapter title alone, to see what the episode title adds
  knnmix     (e) no segments: the whole text's 15 nearest fitted items; every cluster with KNN_SHARE of them is listed
For episodes with no chapters: notes sentences as segments (the show's own words), and, given --vtt, transcript
windows of WINDOW seconds (a test only; transcripts are not part of the corpus).
"""
import collections, json, os, re, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts", "corpus"))
import paths  # noqa: E402

W = paths.out("work")
HERE = os.path.join(ROOT, "research", "podcast-segments")
SHARE = 0.15          # also-listed: a cluster holding at least this share of the episode's chaptered time
WINDOW = 300
JEV_P = 0.25          # no chapters: a cluster Jev gives the whole notes at least this probability
KNN_SHARE = 0.2       # knnmix: a cluster holding at least this share of the whole text's 15 nearest fitted items
K = 15


def weights(segs):
    w = [((s["end"] or s["start"]) - s["start"]) if s.get("start") is not None and s.get("end") else 1.0 for s in segs]
    t = sum(w) or 1.0
    return [x / t for x in w]


def shares(labels, w):
    c = collections.Counter()
    for l, x in zip(labels, w):
        c[l] += x
    return c


def place_texts(texts, lens="podcasts"):
    """Embed texts, take them into the map's space, place by place_new's rule: [(cluster, region)]."""
    from embed_rich import model, run
    mp = json.load(open(paths.out("map.json")))
    stem = os.path.join(W, mp["meta"]["space"][:-4])
    tf = np.load(stem + "-tf.npz")
    L = [str(x) for x in tf["lenses"]]
    mu, M = tf["mu"][L.index(lens)], tf["M"][L.index(lens)]
    S = np.load(stem + ".npy")
    pos = {i: n for n, i in enumerate(json.load(open(stem + ".ids.json")))}
    fit = [o for o in mp["items"] if o["fit"]]
    F, fc = S[[pos[o["id"]] for o in fit]], np.array([o["cluster"] for o in fit])
    parent = {c["id"]: c["parent"] for c in mp["clusters"] if c["level"] == "cluster"}
    Y = (run(model(8), texts, 16) - mu) @ M
    Y /= np.linalg.norm(Y, axis=1, keepdims=True)
    out = []
    for row in np.argsort(-(Y @ F.T), axis=1)[:, :K]:
        c = collections.Counter(fc[row].tolist()).most_common(1)[0][0]
        out.append((int(c), int(parent[c])))
    return out


def vtt_windows(path, dur):
    cues = []
    for block in open(path).read().split("\n\n"):
        m = re.search(r"(\d+):(\d+):(\d+)\.\d+ -->", block)
        if m:
            t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
            cues.append((t, " ".join(l for l in block.splitlines()[2:])))
    out = collections.defaultdict(list)
    for t, x in cues:
        out[t // WINDOW].append(x)
    return [(k * WINDOW, " ".join(v)) for k, v in sorted(out.items())]


def main(argv):
    items = {json.loads(l)["id"]: json.loads(l) for l in open(paths.out("items.jsonl"))}
    mp = json.load(open(paths.out("map.json")))
    MI = {o["id"]: o for o in mp["items"]}
    parent = {c["id"]: c["parent"] for c in mp["clusters"] if c["level"] == "cluster"}
    placed = json.load(open(os.path.join(W, "podcast-segments-placed.json")))
    jevc = json.load(open(os.path.join(W, "podcast-segments-jev.json")))["answers"]
    judge = json.load(open(os.path.join(W, "podcast-segments-judge.json")))
    sample = json.load(open(os.path.join(HERE, "sample-ids.json")))
    names = json.load(open(os.path.join(paths.LABELS, "names-map.json")))
    cname = lambda c: names["clusters"][str(c)]["name"]
    rname = lambda r: names["regions"][str(r)]["name"]
    jtop = lambda k: int(max(jevc[k].items(), key=lambda x: x[1])[0][1:])

    stem = os.path.join(W, mp["meta"]["space"][:-4])
    S = np.load(stem + ".npy")
    spos = {x: n for n, x in enumerate(json.load(open(stem + ".ids.json")))}
    fit = [o for o in mp["items"] if o["fit"]]
    F, fc = S[[spos[o["id"]] for o in fit]], np.array([o["cluster"] for o in fit])

    def knnmix(i):
        row = np.argsort(-(F @ S[spos[i]]))[:K]
        c = collections.Counter(fc[row].tolist())
        return {cl: n / K for cl, n in c.items()}

    res = {"share": SHARE, "knn_share": KNN_SHARE, "episodes": {}, "totals": {}}
    view = {}
    T = collections.defaultdict(lambda: collections.Counter())
    for i in sample:
        r, J = items[i], judge[i]
        expect = [int(c[1:]) for c in J["expect"]]
        whole = MI[i]["cluster"]
        segs = placed.get(i, [])
        ep = {"source": r["source"], "whole": whole, "expect": expect, "n_segments": len(segs)}
        vw = {"title": r["title"], "source": r["source"], "minutes": round((r.get("duration") or 0) / 60),
              "whole": [whole, cname(whole), rname(parent[whole])], "expect": [[c, cname(c)] for c in expect],
              "segments": []}
        T["all"]["episodes"] += 1
        T["all"]["whole in expect"] += whole in expect
        T["all"]["whole is first expect"] += whole == expect[0]
        km = knnmix(i)
        kl = {c for c, x in km.items() if x >= KNN_SHARE} | {whole}
        ep["knnmix"] = sorted(kl)
        vw["knnmix"] = [[c, cname(c), round(km.get(c, 0), 2)] for c in sorted(kl, key=lambda c: -km.get(c, 0))]
        T["knnmix"]["episodes"] += 1
        T["knnmix"]["listed"] += len(kl)
        T["knnmix"]["expect found"] += len(kl & set(expect))
        T["knnmix"]["expect total"] += len(expect)
        if segs:
            want0 = set(expect) | {int(g[1:]) for g in J["segments"].values() if g}
            T["knnmix chaptered"]["listed"] += len(kl)
            T["knnmix chaptered"]["listed the judge used"] += len(kl & want0)
            T["knnmix chaptered"]["expect found"] += len(kl & set(expect))
            T["knnmix chaptered"]["expect total"] += len(expect)
        if segs:
            w = weights(segs)
            lab = {"dots": [s["ctx"]["cluster"] for s in segs], "bare": [s["bare"]["cluster"] for s in segs],
                   "jev": [jtop(f"{i}#s{s['n']}") for s in segs]}
            for m, L in lab.items():
                sh = shares(L, w)
                ep[m] = {"clusters": sorted(set(L)), "dominant": sh.most_common(1)[0][0],
                         "shares": {str(c): round(x, 3) for c, x in sh.most_common()}}
            sh = shares(lab["dots"], w)
            ep["also"] = {"primary": whole, "also": sorted(c for c, x in sh.items() if x >= SHARE and c != whole)}
            ep["dominant"] = sh.most_common(1)[0][0]
            shj = shares(lab["jev"], w)
            ep["also_jev"] = {"primary": whole, "also": sorted(c for c, x in shj.items() if x >= SHARE and c != whole)}
            # per segment against the judge
            jseg = J["segments"]
            for m, L in lab.items():
                for s, l in zip(segs, L):
                    g = jseg.get(f"s{s['n']}")
                    if g is None:
                        continue
                    g = int(g[1:])
                    T[m]["judged segments"] += 1
                    T[m]["same cluster"] += l == g
                    T[m]["same region"] += parent[l] == parent[g]
            judged = {int(g[1:]) for g in jseg.values() if g}
            want = set(expect) | judged
            for m in ("dots", "jev", "bare"):
                cl = set(ep[m]["clusters"])
                T[m]["listed"] += len(cl)
                T[m]["listed the judge used"] += len(cl & want)
                T[m]["expect found"] += len(cl & set(expect))
                T[m]["expect total"] += len(expect)
            for m in ("also", "also_jev"):
                cl = {whole} | set(ep[m]["also"])
                T[m]["listed"] += len(cl); T[m]["listed the judge used"] += len(cl & want)
                T[m]["expect found"] += len(cl & set(expect)); T[m]["expect total"] += len(expect)
            for m, c in (("whole", whole), ("dominant", ep["dominant"]), ("jev dominant", ep["jev"]["dominant"])):
                T["primary " + m]["chaptered episodes"] += 1
                T["primary " + m]["in expect"] += c in expect
                T["primary " + m]["first expect"] += c == expect[0]
            for s, w1, a, b, j in zip(segs, w, lab["dots"], lab["bare"], lab["jev"]):
                g = jseg.get(f"s{s['n']}")
                vw["segments"].append({"n": s["n"], "title": s["title"], "start": s["start"], "share": round(w1, 3),
                                       "dots": [a, cname(a)], "bare": [b, cname(b)], "jev": [j, cname(j)],
                                       "judge": [int(g[1:]), cname(int(g[1:]))] if g else None})
            vw["also"] = [[c, cname(c), round(sh[c], 2)] for c in ep["also"]["also"]]
            vw["also_jev"] = [[c, cname(c), round(shj[c], 2)] for c in sorted(ep["also_jev"]["also"], key=lambda c: -shj[c])]
            vw["jev_clusters"] = [[c, cname(c), round(x, 2)] for c, x in shj.most_common()]
            vw["dominant"] = [ep["dominant"], cname(ep["dominant"]), round(sh[ep["dominant"]], 2)]
            vw["dots_clusters"] = [[c, cname(c), round(x, 2)] for c, x in sh.most_common()]
        else:
            jt = sorted(jevc[i].items(), key=lambda x: -x[1])
            vw["jev_episode"] = [[int(c[1:]), cname(int(c[1:])), p] for c, p in jt[:3]]
            ep["jev_episode"] = [[int(c[1:]), p] for c, p in jt[:3]]
            jl = {int(c[1:]) for c, p in jt if p >= JEV_P} | {whole}
            T["jev episode (no chapters)"]["episodes"] += 1
            T["jev episode (no chapters)"]["listed"] += len(jl)
            T["jev episode (no chapters)"]["expect found"] += len(jl & set(expect))
            T["jev episode (no chapters)"]["expect total"] += len(expect)
        res["episodes"][i] = ep
        view[i] = vw

    # episodes with no chapters: notes sentences, and transcript windows when given
    vtt = argv[argv.index("--vtt") + 1] if "--vtt" in argv else None
    none = [i for i in sample if not placed.get(i)]
    texts, owner = [], []
    for i in none:
        r = items[i]
        for s in re.split(r"(?<=[.!?])\s+", r.get("text") or ""):
            if len(s.split()) >= 6:
                texts.append(f"{r['title']}: {s}"); owner.append((i, "notes", s[:90]))
        if vtt and os.path.exists(os.path.join(vtt, i + ".vtt")):
            for t, x in vtt_windows(os.path.join(vtt, i + ".vtt"), r.get("duration")):
                texts.append(x); owner.append((i, "transcript", f"{t // 60} min"))
    if texts:
        P = place_texts(texts)
        for (i, kind, what), (c, reg) in zip(owner, P):
            res["episodes"][i].setdefault(kind, []).append(c)
            view[i].setdefault(kind, []).append({"what": what if kind == "transcript" else None, "cluster": [c, cname(c)]})
        for i in none:
            for kind in ("notes", "transcript"):
                L = res["episodes"][i].get(kind)
                if L:
                    sh = collections.Counter(L)
                    view[i][kind + "_summary"] = [[c, cname(c), round(n / len(L), 2)] for c, n in sh.most_common()]
                    T[kind]["episodes"] += 1
                    T[kind]["expect found"] += len(set(L) & set(res["episodes"][i]["expect"]))
                    T[kind]["expect total"] += len(res["episodes"][i]["expect"])
                    T[kind]["listed"] += len(set(L))

    # every chaptered episode: how often the whole dot sits outside every one of its segments' clusters
    allc = collections.Counter()
    for i, segs in placed.items():
        w = weights(segs)
        sh = shares([s["ctx"]["cluster"] for s in segs], w)
        rsh = shares([parent[s["ctx"]["cluster"]] for s in segs], w)
        whole = MI[i]["cluster"]
        allc["episodes with segments"] += 1
        allc["segments"] += len(segs)
        allc["whole dot in a cluster none of its segments is in"] += whole not in sh
        allc["whole dot in its dominant cluster"] += whole == sh.most_common(1)[0][0]
        allc["episodes with 2+ clusters at 15%+ of time"] += sum(1 for x in sh.values() if x >= SHARE) >= 2
        allc["episodes with 2+ regions at 15%+ of time"] += sum(1 for x in rsh.values() if x >= SHARE) >= 2
        allc["also-listed entries (clusters at 15%+ besides the dot's)"] += sum(1 for c, x in sh.items() if x >= SHARE and c != whole)
        allc["distinct clusters over all segments"] += len(sh)
    res["totals"] = {k: dict(v) for k, v in T.items()}
    res["all_episodes"] = dict(allc)
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    json.dump(view, open(os.path.join(W, "podcast-segments-sample-view.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(res["totals"], indent=1))
    print(json.dumps(res["all_episodes"], indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
