"""A subject of one to three words, and where on a map it is.

A bare word or two comes near to everything in meaning, and nearest to the works with short vague titles: on the map of
AI, "weddings", "wine" and "tax" all came out near the same startups. So a subject is counted: which works hold the
words, in the title or in the text, and which places hold more of those works than their size would give. A place is the
answer when its name has the words, or when it stands out by that count; what the subject is near in meaning only helps
to choose. Otherwise the answer is that no place is about it, with the count.
"""
import json
import os
import re
from typing import NamedTuple

import numpy as np

from . import area as A
from . import embed

SHORT = 3           # more words than this are a question, judged by its meaning (answer.fit)
IN_TEXT = .25       # a work that only mentions the words counts a quarter of one that has them in its title
NEAR = .75          # two or three words no work has may still be a subject by their meaning: as near as this to the map's own works,
NEAR_THERE = .6     # or as this with half of the nearest works in one place ("elderly care robots")
NEAREST = 40        # the works nearest in meaning, for where they sit
HERE = os.path.dirname(os.path.abspath(__file__))


class Place(NamedTuple):
    level: str      # region, cluster or current
    id: int
    name: str
    n: int          # works of it that hold the words, how many in the title, and all its works
    titled: int
    size: int
    z: float        # how far the weighted count stands above what its size would give
    share: float    # of the weighted count on the whole map
    near: int       # of the NEAREST works, how many are here


class Subject(NamedTuple):
    words: list
    n: int          # works of the map that hold the words, and how many have them in the title
    titled: int
    places: list    # the clusters that hold any, most in the title first
    place: Place | None     # the place that is about it
    common: bool    # the words run through the map: many works, and perhaps no one place
    near: float | None = None   # for two or three words few works have: how near they come in meaning (answer.nearness)

    @property
    def fit(self):
        if self.near is not None:
            return "good" if self.near >= NEAR and self.place else "fair" if self.place or self.near >= NEAR else "poor"
        return "good" if self.place or self.common else "fair" if self.titled >= 10 or self.n >= 25 else "poor"


def forms(w):
    """A word, its plural and its singular."""
    out = {w}
    if not re.search(r"[a-z]{3}$", w):
        return out
    if w.endswith("ies"):
        out.add(w[:-3] + "y")
    elif w.endswith("s") and not w.endswith("ss"):
        out |= {w[:-1]} | ({w[:-2]} if re.search(r"(s|x|z|ch|sh)es$", w) else set())
    elif re.search(r"[^aeiou]y$", w):
        out.add(w[:-1] + "ies")
    else:
        out.add(w + ("es" if re.search(r"(s|x|z|ch|sh)$", w) else "s"))
    return {v for v in out if v == w or (len(v) > 2 and v not in A.STOP)}       # "news" is not "new"


def spotter(w):
    """Finds a word, whole, in one of its forms; a hyphen in it may be a space in the text."""
    alts = "|".join(re.escape(v).replace(r"\-", "[- ]?") for v in sorted(forms(w), key=len, reverse=True))
    return re.compile(rf"(?<![a-z0-9])(?:{alts})(?![a-z0-9])", re.I)


def subject_words(text):
    """The words of a short subject, or [] for a question or for nothing but small words."""
    return list(dict.fromkeys(A.words(str(text)))) if text and len(str(text).split()) <= SHORT else []


def holding(a, ws):
    """{row: 1 for the title, IN_TEXT for the text alone} of the map's works that hold all the words, near each other."""
    parts = ['"' + w.replace('"', "") + '"' for w in ws]
    q = parts[0] if len(parts) == 1 else "NEAR(" + " ".join(parts) + ", 8)"
    with a.lock:
        rows = [int(r[0]) - 1 for r in a.fts().execute("select rowid from d where d match ?", (q,))]
    spot, out = [spotter(w) for w in ws], {}        # the index joins "parking" with "park": the words themselves decide
    for n in rows:
        if n < a.n_map:
            t = a.items[n]["title"]
            if all(s.search(t) for s in spot):
                out[n] = 1.0
            elif all(s.search(f"{t} {a.items[n].get('text') or ''}") for s in spot):
                out[n] = IN_TEXT
    return out


_plain = None


def plain():
    """The mean vector of everyday subjects (null/plain.json, made by make_null.py): what any bare word or two has in common."""
    global _plain
    if _plain is None:
        with open(os.path.join(HERE, "..", "null", "plain.json")) as f:
            _plain = np.array(json.load(f), dtype=np.float32)
    return _plain


def near_rows(a, text):
    """The works nearest a subject once what all works share, and all subjects share, is taken out."""
    if a.E is None:
        return np.zeros(0, int)
    if not hasattr(a, "_middle"):
        E, has = a.E[:a.n_map], a.has[:a.n_map]
        mean = E[has].mean(0)
        a._middle = mean, np.where(has, np.sqrt(np.maximum((E * E).sum(1) - 2 * (E @ mean) + mean @ mean, 1e-9)), np.inf)
    mean, length = a._middle
    v = embed.embed([text])[0] - plain()
    s = (a.E[:a.n_map] @ v - mean @ v) / length
    return np.argsort(-np.where(a.has[:a.n_map], s, -9))[:NEAREST]


def _places(a, held, near):
    W = np.zeros(a.n_map)
    W[list(held)] = list(held.values())
    total, squares = W.sum(), (W ** 2).sum()

    def of(level, i, name, rows):
        rows = np.asarray(rows, int)
        w, p = W[rows], len(rows) / a.n_map
        z = (w.sum() - total * p) / np.sqrt(squares * p * (1 - p) + 1e-9) if total and 0 < p < 1 else 0.0
        return Place(level, i, name, int((w > 0).sum()), int((w == 1).sum()), len(rows), float(z), float(w.sum() / total) if total else 0.0, int(np.isin(near, rows).sum()))
    arr = {"region": a.region[:a.n_map], "cluster": a.cluster[:a.n_map]}
    out = [of(lv, i, g["name"], np.flatnonzero(arr[lv] == i)) for (lv, i), g in a.groups.items() if lv in arr]
    return out + [of("current", c["id"], c["name"], [n for n in c["rows"] if n < a.n_map]) for c in a.currents if not c["name"].lower().startswith("mixed")]


def stands_out(p, s_n, s_titled):
    """Whether a place is about the subject by the count: it holds a good part of the works that have the words, and
    they are a part of it one would notice; less is asked where the meaning points there too. A place of link lists has
    the words of everything in its texts and hardly any in its titles."""
    part, there, lists = p.n / p.size, p.near >= 30, s_titled >= 5 and p.titled < .15 * s_titled
    if there and s_n >= 10 and p.n >= 2:
        return True
    if lists or p.n < 3 or (p.n < 5 and p.share < .6):
        return False
    return ((p.z >= 10 and p.share >= .3 and part >= .025) or (p.z >= 6 and p.near >= 12 and (p.share >= .3 and part >= .02 or p.share >= .2 and part >= .08))
            or (there and p.share >= .5 and part >= .012))


def find(a, text, nearness=None):
    """The Subject a short text is, or None for a question. Kept per area. `nearness(text)` says how near its meaning comes
    to the map (answer.nearness), asked only where two or three words are in few works: a bare word is near to everything."""
    ws = subject_words(text)
    if not ws:
        return None
    kept = a.__dict__.setdefault("_subjects", {})
    key = " ".join(ws)
    if key not in kept:
        held = holding(a, ws)
        ps = _places(a, held, near_rows(a, text))
        n, titled = len(held), sum(1 for w in held.values() if w == 1)
        score = lambda p: min(p.z, 40) / 40 + p.near / NEAREST + p.share / 2 - (.5 if p.level != "cluster" else 0)       # the smaller place, where it will do
        spot = [spotter(w) for w in ws]
        named = [p for p in ps if all(s.search(p.name) for s in spot) and (p.z >= 3 or n < 10)]
        out = [p for p in ps if p.level == "cluster" and stands_out(p, n, titled)]
        best = max(named, key=score, default=None) or max(out, key=score, default=None)
        clusters = sorted([p for p in ps if p.level == "cluster" and p.n], key=lambda p: (-p.titled, -p.n, -p.z))
        common = titled >= max(20, .005 * a.n_map) or n >= max(40, .015 * a.n_map)
        r = nearness(text) if nearness and a.E is not None and len(ws) > 1 and not best and not common and n < 10 else None
        if r is not None and r >= NEAR_THERE:
            top = max((p for p in ps if p.level == "cluster"), key=lambda p: p.near)
            best = top if top.near >= NEAREST / 2 else None
        kept[key] = Subject(ws, n, titled, clusters, best, common, r if r is not None and r >= NEAR_THERE else None)
    return kept[key]


def count_words(s, text):
    """'34 works mention "tax", 7 of them in the title'"""
    if not s.n:
        return f"no work mentions \"{text}\""
    title = "" if not s.titled else "" if s.titled == s.n else f", {s.titled:,} of them in the title"
    return f"{s.n:,} work{'' if s.n == 1 else 's'} mention{'s' if s.n == 1 else ''} \"{text}\"{title}"


def fit_words(s, text):
    """What the map holds on a subject, after "Fit:"."""
    if s.near is not None:
        return f"{s.fit}; {count_words(s, text)}, but " + (f"the nearest in meaning are in {s.place.name}" if s.place else "some come near it in meaning") + ", so check each work before using it"
    if s.place:
        return f"{s.fit}; {count_words(s, text)}, and its place is {s.place.name}" + (f", with {s.place.n:,} of them" if s.place.n else "")
    if s.common:
        return f"{s.fit}; {count_words(s, text)}, with no one place for it"
    return f"{s.fit}; {count_words(s, text)}, and no place on this map is about it" + ("" if s.fit == "fair" else ", so check each work before using it")


def nowhere_words(s, text, title):
    """Why no place on the map is the answer, and where the works that have the words are."""
    said, most = count_words(s, text), ", ".join(f"{p.name} ({p.n:,})" for p in s.places[:3] if p.n)
    if s.common:
        return f"\"{text}\" has no one place on this map ({title}): {said}, spread over {len(s.places)} places. Most in {most}. search finds them, and currents(topic=...) counts them over time."
    if not s.n:
        return f"Nothing on this map ({title}) is about \"{text}\": no place or current has that name, and no work mentions it. areas lists the other maps."
    return f"Nothing on this map ({title}) is about \"{text}\": no place or current has that name, and none stands out among the works that have the words. {said[0].upper() + said[1:]}: {most}{' and others' if len(s.places) > 3 else ''}. search shows them."
