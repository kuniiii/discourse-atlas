"""Does search find more when it reads the passages too, and does it lose anything?  (docs/TEXT.md has the answer.)

  ATLAS_VECTORS=ai-discourse=FOLDER PYTHONPATH=mcp PYTHON_OF_THE_MCP research/full-text/test_search.py

For each weight of the passages (answer.py SAID; 0 is search as it was), and with the nearest passages' works brought up
(passages.py bring_up), as search does it:
  questions   questions.json, each written from the middle of a transcript: that talk first, among the first 8, mrr
  titles      200 works of every kind with their title as the question: the work first, among the first 8
  mix         30 plain topics: what kinds the first 8 works are
"""
import collections, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "mcp"))
from atlas_mcp import answer as Q, area as A, passages as T  # noqa: E402

TOPICS = """how people supervise coding agents; accessibility for blind users; voice interfaces; evaluating language models; prompt injection;
memory for agents; generative UI; children and chatbots; creativity support tools; vibe coding; retrieval augmented generation; trust in AI;
explainable AI; AI in education; design systems; human AI collaboration in writing; small language models; GPU costs; AI companions;
medical diagnosis; legal work; robots at home; data labelling; open source models; model context protocol; hiring engineers; AI slop;
mental health support; image generation; reinforcement learning""".replace("\n", " ").split(";")


def main():
    a = A.load("ai-discourse")
    rng = np.random.default_rng(7)
    q = [x for x in json.load(open(os.path.join(HERE, "questions.json")))["questions"]]
    P = T.load(a)
    print(f"{len(P.ids)} passages of {len(set(P.row.tolist()) - {-1})} works")
    titles = [int(n) for n in rng.choice([n for n in range(a.n_map) if not a.items[n].get("twin_of") and len(a.items[n]["title"]) > 25], 200, replace=False)]
    every = np.ones(len(a.items), bool)
    asks = [(x[1], a.row[x[0]]) for x in q] + [(a.items[n]["title"], n) for n in titles] + [(t.strip(), None) for t in TOPICS]
    said = {t: T.nearest(a, t, mask=every) for t, _ in asks}
    use = Q.SAID
    for w, up in ((0, False), (.25, False), (.5, False), (1, False), (use, True)):
        Q.SAID = w
        got = [Q.ranked(a, t, every, said[t] if w else ())[0] for t, _ in asks]
        got = [T.bring_up(r, T.lifted(a, said[t])) for r, (t, _) in zip(got, asks)] if up else got
        place = [(r.index(n) + 1 if n in r else 999) if n is not None else None for r, (_, n) in zip(got, asks)]
        p, t = np.array(place[:len(q)]), np.array(place[len(q):len(q) + 200])
        mix = collections.Counter(a.items[n]["lens"] for r in got[len(q) + 200:] for n in r[:8])
        print(f"passages {w:<4}{' and up' if up else '':7} | questions: first {np.mean(p == 1):.0%}, first 8 {np.mean(p <= 8):.0%}, mrr {np.mean(1 / p):.2f} | titles: first {np.mean(t == 1):.0%}, first 8 {np.mean(t <= 8):.1%}"
              f" | topics: {', '.join(f'{k} {v}' for k, v in mix.most_common())}", flush=True)


main()
