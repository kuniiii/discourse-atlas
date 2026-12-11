"""What work on a question builds on: the works that the map's nearest papers cite, older ones and ones the map does not
hold included. From the papers' own reference lists (scripts/corpus/graph_rests.py), so it is what researchers on the
subject rest on, and not what reads alike."""
import collections, gzip, json, math, os, threading

import numpy as np

from . import answer as Q
from . import area as A
from . import embed

NEAREST, SHOW = 80, 30
EVERYWHERE = .03        # a work that more than 3% of all the map's papers cite is a method (thematic analysis, a questionnaire), not a subject
_kept, _lock = {}, threading.Lock()


def load(a):
    """{"works": [[title, year, address, the map's id or None]], "papers": {item id: [works]}} of an area, or None."""
    with _lock:
        if a.name not in _kept:
            f = os.path.join(A.ROOT, "runs", "ai-discourse-graph" if a.name == A.DEFAULT else a.name, "rests.json.gz")
            d = json.load(gzip.open(f, "rt", encoding="utf-8")) if os.path.exists(f) else None
            if d:
                d["rows"] = np.array(sorted(a.row[i] for i in d["papers"] if i in a.row and a.has[a.row[i]]), dtype=int)
                d["df"] = collections.Counter(w for s in d["papers"].values() for w in s)
            _kept[a.name] = d
        return _kept[a.name]


def ranked(a, v, k=NEAREST):
    """[(work, how many of the k nearest papers cite it)], those that say most about this question first: cited by many
    of the papers near it and, for that, by few papers elsewhere."""
    d = load(a)
    s = a.E[d["rows"]] @ v
    near = np.argsort(-s)[:k]
    floor, N = s[near[-1]], len(d["papers"])
    score, n = collections.Counter(), collections.Counter()
    for j in near:
        for w in d["papers"][a.items[d["rows"][j]]["id"]]:
            if d["df"][w] > EVERYWHERE * N:
                continue
            score[w] += (s[j] - floor + .02) * math.log(1 + N / d["df"][w])
            n[w] += 1
    return [(w, n[w]) for w, _ in score.most_common() if n[w] >= 2]


def foundations(question, area=None, page=1, per_page=SHOW):
    a = Q.get(area)
    d = load(a)
    if d is None or a.E is None:
        raise Q.Ask(f"The map {a.name} has no reference lists, so it cannot say what its papers build on. The default map (leave `area` out) does.")
    if not question or len(question.split()) < 2:
        raise Q.Ask("Ask with a sentence or a paragraph: what the work is about. The more it says, the better this works.")
    v = embed.embed([question])[0]
    level, told = Q.covered(a, question, v)
    if level == "hardly":
        return f"{told}\nNo list: the papers nearest this question are about something else, and so is what they cite."
    top = ranked(a, v)
    part = top[(page - 1) * per_page:page * per_page]
    if not part:
        raise Q.Ask("Nothing more." if top else "No two of the papers nearest this question cite the same work.")
    out = [f"What the {NEAREST} papers of {a.title} nearest this question build on, by their own reference lists: {(page - 1) * per_page + 1} to {(page - 1) * per_page + len(part)} of {len(top)}. "
           "First the works that many of them cite and papers on other subjects do not. Candidates: choose by their titles; some belong to a neighbouring subject."]
    if told and page == 1:
        out.insert(0, told)
    for w, n in part:
        t, year, url, mine = d["works"][w]
        out.append(f"- {Q.clean(t, 150)} ({year or 'no year'}) | {n} of {NEAREST} cite it | {url}" + (f" | on the map [{mine}]" if mine else ""))
    if len(top) > page * per_page:
        out.append(f"More: page={page + 1}.")
    return "\n".join(out)
