"""Which vector should a talk have now that its transcript is here? (docs/TEXT.md has the answer.)

  DAP_OUT=runs/ai-discourse-text .venv/bin/python -I research/full-text/test_vectors.py [N]

N (default 110): the talks tested, taken in an order fixed by a hash of their keys; `all` for every one. Everything else on the map keeps the vector it
has. For each way of making a talk's vector:
  found      questions.json: each question was written from a passage in the middle of a transcript. Is that talk among
             the first 1 and first 10, by cosine, of the talks and of all works? (mrr: the mean of 1 / its place)
  map        after the map's own steps (each kind centred, CORAL): of a tested talk's 15 nearest works, the share from
             another kind of source, and the share with a phrase in common (eval_space.py's measures); and the same
             for papers, because long text once made papers find only papers
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "scripts", "corpus"))
N = sys.argv[1] if len(sys.argv) > 1 else "110"
sys.argv = sys.argv[:1]
import make_space, passages as P, paths  # noqa: E401,E402

VEC = paths.find("corpus/work/emb-gemma-rich-full.npy") or "corpus/work/emb-gemma-rich-full.npy"
unit = lambda X: X / np.linalg.norm(X, axis=-1, keepdims=True)
QUESTION = "task: search result | query: "


def main():
    VEC = os.environ.get("VECTORS") or paths.find("corpus/work/emb-gemma-rich-full.npy")
    items = P.items()
    row = {i: n for n, i in enumerate(json.load(open(VEC[:-4] + ".ids.json")))}
    E = np.load(VEC)[[row[r["id"]] for r in items]].astype(np.float32)
    at = {r["id"]: n for n, r in enumerate(items)}
    lens = np.array([r["lens"] for r in items])
    T = [r for r in items if r["lens"] == "talks" and P._file("aie", r["key"][3:] + ".md")]
    T.sort(key=lambda r: P.sha(r["key"]))
    done = P.cached("cluster")
    Q = json.load(open(os.path.join(HERE, "questions.json")))["questions"]
    if N != "all":
        ask = {q[0] for q in Q}
        T = [r for r in T if r["id"] in ask] + [r for r in T if r["id"] not in ask]
        T = T[:int(N)]
    talk, text, ways = [], {}, {}
    for r in T:
        d = P.talk_page(P._read(P._file("aie", r["key"][3:] + ".md")))
        t = [P.PREFIX["cluster"] + x for _, x in P.cut(d["transcript"])]
        w = [P.PREFIX["cluster"] + x for _, x in P.cut(d["writeup"])]
        doc = [P.PREFIX["doc"].format(title=r["title"]) + x for _, x in P.cut(d["transcript"])]
        if t and all(P.sha(x) in done for x in t):
            talk.append(r["id"])
            text[r["id"]] = (t, w, doc)
    rows = np.array([at[i] for i in talk])
    print(f"{len(talk)} talks, {sum(len(v[0]) for v in text.values())} passages of their transcripts")
    have_w = all(P.sha(x) in done for v in text.values() for x in v[1])
    done_doc = P.cached("doc")
    have_doc = all(P.sha(x) in done_doc for v in text.values() for x in v[2])
    tr = {i: P.rows_of(done, [P.sha(x) for x in text[i][0]]) for i in talk}
    mean = np.stack([unit(tr[i].mean(0)) for i in talk])
    base = E[rows]
    ways["title and abstract (today)"] = base
    ways["mean of the transcript's passages"] = mean
    for w in (.25, .5, .75):
        ways[f"today {1 - w:g} + transcript {w:g}"] = unit((1 - w) * base + w * mean)
    if have_w:
        wm = np.stack([unit(P.rows_of(done, [P.sha(x) for x in text[i][1]]).mean(0)) if text[i][1] else base[k] for k, i in enumerate(talk)])
        ways["mean of the write-up's passages"] = wm
        ways["today 0.5 + write-up 0.5"] = unit(.5 * base + .5 * wm)
        ways["today 0.5 + write-up 0.25 + transcript 0.25"] = unit(.5 * base + .25 * wm + .25 * mean)
    q = [x for x in Q if x[0] in text]
    QV = P.vectors([QUESTION + x[1] for x in q], "question")
    goal = np.array([at[x[0]] for x in q])
    isT = lens == "talks"

    def places(score):   # score: questions x items
        g = score[np.arange(len(q)), goal][:, None]
        return 1 + (score > g).sum(1)

    def show(p):
        return f"{(p == 1).mean():4.0%} {(p <= 10).mean():4.0%} {(1 / p).mean():5.2f}"
    ip = json.load(open(os.path.join(ROOT, "corpus", "item_phrases.json")))
    ph = {p["key"]: p for p in json.load(open(os.path.join(ROOT, "corpus", "phrases.json")))["phrases"]}
    topics = [set(k for k in ip.get(r["id"], []) if ph[k]["type"] == "topic" and ph[k]["df"] < 400) for r in items]
    twin, fit = np.array([bool(r.get("twin_of")) for r in items]), np.array([bool(r.get("in_fit")) for r in items])
    papers = np.random.default_rng(0).choice(np.flatnonzero((lens == "research") & ~twin), 1500, replace=False)

    def near(S, idx):
        B = S[idx] @ S.T
        B[np.arange(len(idx)), idx] = -9
        B[:, twin] = -9
        nn = np.argpartition(-B, 15, axis=1)[:, :15]
        other = np.mean(lens[nn] != lens[idx][:, None])
        share = np.mean([np.mean([bool(topics[i] & topics[j]) for j in r]) for i, r in zip(idx, nn) if topics[i]])
        return other, share, nn
    print("way | found among talks: first, first 10, mrr | among all works | a talk's 15 nearest: other kinds, phrase shared, talks tested | a paper's: other kinds, phrase shared | cosine to today's")
    for name, X in ways.items():
        F = E.copy()
        F[rows] = X
        s = QV @ F.T
        pt, pa = places(np.where(isT, s, -9)), places(s)
        mu, M = make_space.fit(F, lens, fit, .3)
        S = make_space.apply(F, lens, mu, M)
        o, sh, nn = near(S, rows)
        tested = np.isin(nn, rows).mean()
        o2, sh2, _ = near(S, papers)
        print(f"{name:45s} | {show(pt)} | {show(pa)} | {o:4.0%} {sh:4.0%} {tested:4.0%} | {o2:5.1%} {sh2:4.0%} | {(X * base).sum(1).mean():.2f}", flush=True)
    # the passage search: a talk's score is its best passage's; other works by their own vector
    for name, kind, j in (("transcript passages, clustering prefix", done, 0), ("transcript passages, document prefix", done_doc if have_doc else None, 2)):
        if kind is None:
            continue
        s = QV @ E.T
        best = np.stack([(QV @ P.rows_of(kind, [P.sha(x) for x in text[i][j]]).T).max(1) for i in talk], 1)
        only = np.full_like(s, -9)
        only[:, rows] = best
        print(f"{name}: among the {len(rows)} tested talks, by passage {show(places(only))}; by today's vectors {show(places(np.where(np.isin(np.arange(len(items)), rows), s, -9)))}")


main()
