"""What the tools answer: short plain text with every work's id and link, small enough to read whole."""
import collections
import datetime
import json
import os
import re
import threading

import numpy as np

from . import area as A
from . import cover
from . import embed
from . import passages as T
from . import subject as S
from .moves import (SURE, cannot, falls, find_line, how_counted, line_rows, lines, member_mask, month, move_words, moves, pct, phrase_moves, quarters, rises,  # noqa: F401
                    windows)        # the private server uses them from here

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 8


class Ask(Exception):
    """Something the caller can put right; its message says how."""


def get(name=None):
    try:
        a = A.load(name)
    except KeyError as e:
        raise Ask(e.args[0])
    warm(a)
    return a


_warmed = set()


def warm(a):
    """Everything the next question needs, on a background thread: the model, the word index, the feed's vectors."""
    if id(a) in _warmed:
        return
    _warmed.add(id(a))

    def go():
        a.fts()
        T.load(a)
        try:
            embed.embed(["warm"])
            a.embed_feed()
        except Exception:
            pass        # the first question that needs the model says what is wrong
    threading.Thread(target=go, daemon=True).start()


# ---- small words -------------------------------------------------------------------------------------------------
def clean(text, n=None):
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    return t if n is None or len(t) <= n else t[:n].rsplit(" ", 1)[0] + " ..."


CUT = re.compile(r"(?:https?://|www\.)\S*?(?:\.\.\.|\u2026)(?=\W|$)")


def whole_links(text):
    """The same text less the addresses that stand in it cut off ("https://example.org/a-long-na..."): they open nothing."""
    return re.sub(r" {2,}", " ", CUT.sub("", text)).strip() if text and CUT.search(text) else text


def points(r):
    return r.get("hn_points") or (r.get("signal") if "hacker news" in str(r.get("source_label")).lower() else None) or 0


def line(a, n, extra="", sit=True):
    r = a.items[n]
    src = r.get("source_label") or r.get("source") or r["lens"]
    src = {"HN": "Hacker News"}.get(src, src)
    if r["lens"] != src and r.get("source_kind") == "venue paper":
        src = f"{src} paper"
    bits = [f"{src}, {month(r['month'])}" + (f", {points(r)} points" if points(r) else "")]
    if sit:
        bits.append(a.place_name(n, "cluster") if not r.get("feed") else "newer than the map" + (f", near {a.place_name(n, 'cluster')}" if a.cluster[n] >= 0 else ""))
    bits.append(r.get("url") or r.get("ref") or "no link")
    return f"[{r['id']}] {clean(r['title'], 140)} | " + " | ".join(bits) + (f"\n    {extra}" if (extra := whole_links(extra)) else "")


def snippet(text, query, n=170):
    """The sentence of the text that shares most words with the question."""
    ws = set(A.words(query))
    best, score = "", 0
    for s in re.split(r"(?<=[.!?])\s+", whole_links(clean(text)))[:60]:
        if len(s) > 30:
            k = len(ws & set(A.words(s))) / (1 + len(s) / 400)
            if k > score:
                best, score = s, k
    return clean(best, n)


def span(a):
    return f"{month(a.months[0])} to {month(a.months[-1])}" if a.months else "no dates"


def pick_source(a, source=None, side=None, rows=None):
    """A mask of the works of one source, kind or side of the map."""
    m = np.ones(len(a.items), bool)
    if side:
        s = side.strip().lower()
        hit = [v for k, v in a.sides.items() if s in (k.lower(), v["label"].lower()) or v["label"].lower().startswith(s) or k.lower().startswith(s)]
        if not hit:
            raise Ask(f"This area has no side called '{side}'. Its sides are: {', '.join(v['label'] for v in a.sides.values()) or 'none'}.")
        m &= np.isin(a.lens_arr, hit[0]["lenses"])
    if source:
        s = source.strip().lower()
        hit = np.array([s in (r["lens"].lower(), str(x).lower()) for r, x in zip(a.items, a.series_of)])
        if not hit.any():
            hit = np.array([s in f"{r['lens']} {r.get('source')} {r.get('source_label')} {r.get('source_group')}".lower() for r in a.items])
        if not hit.any():
            raise Ask(f"No works come from '{source}'. Sources here: {', '.join(a.series)}; kinds: {', '.join(sorted(set(a.lens_arr)))}.")
        m &= hit
    return m


def when(s, name):
    if s is None or s == "":
        return None
    s = str(s).strip()
    try:
        if not re.fullmatch(r"\d{4}(-\d{2}){0,2}", s):
            raise ValueError
        datetime.date.fromisoformat((s + "-01-01")[:10])          # a month 99 or a 31 February is no date
    except ValueError:
        raise Ask(f"{name} must be a date like 2026-09 or 2026-09-15, not '{s}'.")
    return s


def asked(text, how):
    """The text of a question; one with no letter and no number in it is no question."""
    if not re.search(r"\w", str(text or "")):
        raise Ask(how)
    return str(text)


def twin_fold(a, rows):
    """One entry per work: a preprint is dropped when its conference paper is already in the list, and the other way."""
    seen, out = set(), []
    for n in rows:
        r = a.items[n]
        tw = r.get("twin_of") or r.get("twin")
        keys = {r["id"]} | ({tw} if isinstance(tw, str) else set())
        t = re.sub(r"\W+", "", r["title"].lower())[:60]
        if keys & seen or (r["lens"] == "research" and t in seen):
            continue
        seen |= keys | {t}
        out.append(n)
    return out


# ---- search ------------------------------------------------------------------------------------------------------
_nulls = {}


def null_of(a):
    """How close texts that have nothing to do with the area come to it (mcp/null/<area>.json), or None."""
    if a.name not in _nulls:
        p = os.path.join(HERE, "..", "null", a.name.replace("/", "_") + ".json")
        _nulls[a.name] = json.load(open(p)) if os.path.exists(p) else None
    return _nulls[a.name]


def closeness(a, v, mask=None):
    """One number for how near a question comes to the area: the mean cosine of its ten nearest works."""
    s = a.E @ v
    s = s[a.has if mask is None else (a.has & mask)]
    return float(np.sort(s)[-10:].mean()) if len(s) >= 10 else 0.0


def scale(a, chars):
    """(zero, one) for a text of this length, as cosines, or None without a null file. Zero: where the nearest 5% of
    texts on unrelated subjects come. One: where a new work of the field itself typically comes. A bare word comes nearer
    to everything than a sentence does, so a text is judged against texts as short as itself; the two ends of a word or
    two lie so close together that they are kept as far apart as those of a title."""
    q = null_of(a)
    if not q:
        return None
    bs = sorted(q["buckets"], key=lambda b: b["chars"])
    ends = [(float(np.quantile(b["values"], .95)), float(np.median(b["field"]))) for b in bs]
    title = next((one - zero for b, (zero, one) in zip(bs, ends) if b["what"] == "one sentence"), 0.0)
    x, xs = np.log(max(4, chars)), np.log([b["chars"] for b in bs])
    return float(np.interp(x, xs, [z for z, _ in ends])), float(np.interp(x, xs, [max(one, zero + title) for zero, one in ends]))


def nearness(a, c, chars):
    """A closeness on that scale: 0 and below, no nearer than unrelated subjects; 1, as near as the field's own."""
    z = scale(a, chars)
    return None if z is None else (c - z[0]) / (z[1] - z[0])


def subject(a, text):
    """The subject a short text is (subject.py), or None for a question."""
    return S.find(a, text, lambda t: nearness(a, closeness(a, embed.embed([t])[0]), len(t)))


def fit(a, c, text):
    """(good | fair | poor | "", how near) for a question whose ten nearest works come as near as c. One to three words
    are a subject: it is counted (subject.py), because in meaning a bare word or two is near to everything."""
    if s := subject(a, clean(text)):
        return s.fit, None
    n = nearness(a, c, len(clean(text)))
    return ("" if n is None else "good" if n >= .75 else "fair" if n >= .3 else "poor"), n


def fit_words(a, c, text):
    """What a closeness means, in words."""
    if s := subject(a, clean(text)):
        return S.fit_words(s, clean(text, 60))
    how, n = fit(a, c, text)
    if not how:
        return ""
    if how == "poor" and n <= 0:
        return "poor, 0.0 or below (0 is where unrelated subjects end); the map seems to hold nothing on this, so check each work before using it"
    tail = "(0 is where unrelated subjects end, 1 is where the field's own new works come)"
    return f"{how}, {'1 or more' if n >= 1 else f'{n:.1f}'} {tail}" + {"good": "", "fair": "; the map touches this", "poor": "; the map may hold nothing on this, so check each work before using it"}[how]


def covered(a, text, v, said=()):
    """Does the map cover a question? ("yes", "part", "hardly" or "", the line that says so): cover.py, for any tool."""
    return cover.verdict(a, text, v, fit(a, closeness(a, v), text)[0], scale(a, len(clean(text))), said)


SAID = 0           # what a place in the passages' order counts for, beside 1 for a place in the works' order by meaning


def ranked(a, query, mask, said=()):
    """Rows for a question, best first: meaning and words, each by rank; and `said`, the works whose long text has a
    passage near the question (passages.py)."""
    wr = [n for n in a.word_rows(query, 400) if mask[n]]
    score = collections.defaultdict(float)
    for k, n in enumerate(wr[:150]):
        score[n] += .7 / (20 + k)
    if ws := S.subject_words(clean(query)):       # a subject's own words come before what is only near it
        for n, w in S.holding(a, ws).items():
            if mask[n]:
                score[n] += .03 * w
    for k, h in enumerate(said):
        score[h["row"]] += SAID / (20 + k)
    c = None
    if a.E is not None:
        v = embed.embed([query])[0]
        _, z = a.near(v)
        c = closeness(a, v)
        z = np.where(mask, z, -99)
        for k, n in enumerate(np.argsort(-z)[:200]):
            if z[n] > -5:
                score[int(n)] += 1 / (20 + k)
    return twin_fold(a, sorted(score, key=lambda n: -score[n])), c


def search(query, area=None, since=None, until=None, source=None, side=None, page=1, per_page=PAGE):
    asked(query, "Give a question or a few words to search for.")
    a = get(area)
    lo, hi = when(since, "since"), when(until, "until")
    mask = pick_source(a, source, side)
    if lo or hi:
        mask &= np.array([(not lo or str(r["date"])[:len(lo)] >= lo[:len(str(r["date"]))]) and (not hi or str(r["date"])[:len(hi)] <= hi) for r in a.items])
    if not mask.any():
        raise Ask(f"No works in {a.title} match those filters. It covers {span(a)}; sources: {', '.join(a.series)}.")
    said = T.nearest(a, query, mask=mask) if a.E is not None else []
    rows, c = ranked(a, query, mask, said)
    rows = T.bring_up(rows, T.lifted(a, said))
    at = {h["row"]: h for h in said}
    page, per_page = max(1, int(page)), min(25, max(1, int(per_page)))
    part = rows[(page - 1) * per_page: page * per_page]
    if not part:
        return f"No more works (there were {len(rows)} in all)."
    head = f"{a.title}: works for \"{clean(query, 90)}\", {(page - 1) * per_page + 1} to {(page - 1) * per_page + len(part)}."
    if page == 1:                                 # one verdict: a short subject is counted, a question is measured
        if subject(a, clean(query)):
            head += f" Fit: {fit_words(a, c, query)}."
        elif c is not None and (told := covered(a, query, embed.embed([query])[0], said)[1]):
            head += "\n" + told
    if a.E is None:
        head += " By words only: this area has no vectors here."
    out = [head] + [line(a, n, T.shown(a, at[n], query) if n in at else snippet(a.items[n].get("text"), query)) for n in part]
    if len(rows) > page * per_page:
        out.append(f"More: page={page + 1}.")
    return "\n".join(out)


# ---- movement: what is counted and how is in moves.py --------------------------------------------------------------
def topic_rows(a, query, k=None):
    """The works nearest a topic: 1.2% of the map (at least 40)."""
    if a.E is None:
        return np.array(a.word_rows(query, 200), dtype=int), None
    v = embed.embed([query])[0]
    return near_rows(a, v, k), closeness(a, v)


def near_rows(a, v, k=None):
    _, z = a.near(v)
    k = k or max(40, int(.012 * a.n_map))
    return np.argsort(-z[:a.n_map])[:k]


def behind(a, rows, source, months, weight=None, n=2):
    """The works behind a movement: in the recent window and that line, the ones most about it first."""
    recent = line_rows(a, source, months)
    c = [k for k in rows if k in recent]
    w = weight or (lambda k: 0)
    c.sort(key=lambda k: (-w(k), -points(a.items[k]), -A.datetime_key(a.items[k])))
    return twin_fold(a, c)[:n]


def subjects(a):
    """What movement is counted for: (what they are called, [(name, rows, core phrases)]). The currents, where they have
    names someone gave; on an area without, its places, because three phrases in a row are not a name."""
    if a.currents:
        return "current", [(c["name"], c["rows"], set(c["core"])) for c in a.currents if not c["name"].lower().startswith("mixed")]
    return "place", [(g["name"], np.flatnonzero(a.cluster[:a.n_map] == i), set(g["phrases"])) for (lv, i), g in a.groups.items()
                     if lv == "cluster" and not g["name"].lower().startswith("mixed")]


def currents(topic=None, area=None, direction="both", source=None, months=3, page=1):
    a = get(area)
    if direction not in ("both", "rising", "falling"):
        raise Ask("direction is 'rising', 'falling' or 'both'.")
    src = None
    if source:
        try:
            src = find_line(a, source, months)
        except KeyError as e:
            raise Ask(e.args[0])
    if topic:
        return topic_current(a, asked(topic, "Give a topic in a few words, or leave it out for what moves most."), months, src)
    if not src and (why := cannot(a, months)):
        return why
    what, groups = subjects(a)
    rows = []
    for name, ns, core in groups:
        for t in moves(a, member_mask(a, ns), months):
            if (not src or t.line == src) and t.n + t.b >= 12:
                rows.append((t.z, name, ns, core, t))
    ev = lambda r: 0 if src or not a.by_event.get(r[4].line) else 1      # conferences and batches after the steady sources
    up = sorted([r for r in rows if rises(r[4])], key=lambda r: (ev(r), -r[0]))
    down = sorted([r for r in rows if falls(r[4])], key=lambda r: (ev(r), r[0]))
    out = [f"{a.title}: what moves. {how_counted(a, months)} Listed only when the change is larger than chance usually makes (z of {SURE} or more); "
           f"{len(rows)} pairs of a {what} and a source were tested. "
           + ("A current is a group of phrases that go together." if what == "current" else "This area's currents have no names yet, so these are the places of its map.")
           + (" \"Counted by event\" is weaker: it moves with which conference fell in the window." if any(l.event for l in lines(a, months)[0]) else "")]
    page = max(1, int(page))
    size = 6 if direction == "both" else 12
    k0, longest = (page - 1) * size, max(len(up) if direction != "falling" else 0, len(down) if direction != "rising" else 0)
    if page > 1 and k0 >= longest:
        return f"{a.title}: no page {page} of what moves. " + ("Nothing moves by these counts." if not longest else f"The last is page {(longest - 1) // size + 1}: {len(up)} rising and {len(down)} falling in all.")
    for title, part, want in (("Rising", up, "rising"), ("Falling", down, "falling")):
        if direction not in ("both", want):
            continue
        show = part[k0:k0 + size]
        if not show and page > 1:
            continue
        out.append(f"\n{title} ({len(part)})" + (f", {k0 + 1} to {k0 + len(show)}" if len(show) < len(part) else ""))
        for z, name, ns, core, t in show:
            out.append(f"- {name} | {move_words(a, t)}")
            for n in behind(a, ns, t.line, months, lambda k: len(core & set(a.phrases[k])), 1 if want == "falling" else 2):
                out.append("    " + line(a, n, sit=False))
    if page == 1 and a.display:
        pm = phrase_moves(a, months, src)
        fmt = lambda t, k: f"{a.display.get(k, k)} ({t.line}: {t.n} now, {t.b} before{f', {t.ratio:.1f} times' if t.b >= 3 else ''})"
        for word, part, want in (("rising", [x for x in pm if x[0].z > 0][:8], "falling"), ("falling", [x for x in pm[::-1] if x[0].z < 0][:5], "rising")):
            if direction != want:
                out.append(f"\nPhrases {word}: " + ("; ".join(fmt(*x) for x in part) or "none by these counts"))
    if not rows:
        out.append("No source here has enough works in both windows to compare; try a larger `months`.")
    out.append("\nFor one topic of your own: currents(topic=\"...\")." + (f" More: page={page + 1}." if longest > k0 + size else ""))
    return "\n".join(out)


def topic_current(a, topic, months, src=None):
    s, name = subject(a, clean(topic)), clean(topic, 90)
    if s and s.fit == "poor":                     # a count of the works nearest to nothing would look like a trend
        return S.nowhere_words(s, name, a.title) + " Movement is counted for what the map is about: currents() lists what moves most."
    held = S.holding(a, s.words) if s else {}
    counted = len(held) >= 40 and len(s.words) == 1
    if counted:                                   # a word many works have is the works that have it
        rows, c = np.array(sorted(held, key=lambda n: (-held[n], -A.datetime_key(a.items[n])))), None
    else:
        rows, c = topic_rows(a, topic)
    m = member_mask(a, rows)
    ts = [t for t in moves(a, m, months) if not src or t.line == src]
    why = "" if src else cannot(a, months)
    out = [f"{a.title}: the {len(rows):,} works " + (f"that mention \"{name}\"" if counted else f"nearest \"{name}\"") + (f". {why}" if why else f", counted over time. {how_counted(a, months)}")]
    if (s or c is not None) and (f := fit_words(a, c, topic)):
        out.append(f"Fit: {f}.")
    if not why:
        for t in sorted(ts, key=lambda t: (a.by_event.get(t.line, False), -abs(t.z))):
            out.append("- " + move_words(a, t))
            if t.n + t.b >= 20 and not a.by_event.get(t.line) and (q := quarters(a, m, t.line, months)):
                out.append("    by quarter: " + q)
        if not ts:
            out.append("No source has enough works in both windows to compare.")
    out.append("The newest of them:")
    recent = sorted(rows[:max(40, len(rows) // 3)], key=lambda n: -A.datetime_key(a.items[n]))
    out += [line(a, n) for n in twin_fold(a, recent)[:6]]
    return "\n".join(out)

# ---- places and works ---------------------------------------------------------------------------------------------
class Nowhere(Exception):
    """Nothing on the map is near what was asked; its message says so."""


def find_place(a, what):
    s = what.strip().lower()
    for (lv, i), g in a.groups.items():
        if s in (g.get("code", "").lower(), g["name"].lower()):
            return lv, i
    for c in a.currents:
        if c["name"].lower() == s:
            return "current", c["id"]
    if sub := subject(a, clean(what)):
        if sub.place:
            return sub.place.level, sub.place.id
        raise Nowhere(S.nowhere_words(sub, clean(what, 60), a.title))
    word = re.compile(rf"\b{re.escape(s)}", re.I) if s else None
    part = [(lv, i) for (lv, i), g in a.groups.items() if word and word.search(g["name"])]
    part += [("current", c["id"]) for c in a.currents if word and word.search(c["name"])]
    if len(part) == 1 or (part and a.E is None):
        return part[0]
    if a.E is None:
        raise Ask("Name a place: " + "; ".join(f"{g['code']} {g['name']}" for (lv, _), g in a.groups.items() if lv == "region"))
    v = embed.embed([what])[0]
    if fit(a, closeness(a, v), what)[0] == "poor":
        raise Nowhere(f"Nothing on this map ({a.title}) is near \"{clean(what, 80)}\": no place or current has that name, and the nearest works seem to be about other things. "
                      "search shows them, if you want to check; areas lists the other maps.")
    z = a.near(v)[1][:a.n_map]
    c = collections.Counter(int(x) for x in a.cluster[np.argsort(-z)[:40]] if x >= 0)
    return "cluster", c.most_common(1)[0][0]


def neighbours(a, cid, n=4):
    """The clusters whose works are nearest in meaning (mean vectors, each lens centred)."""
    if a.E is None:
        return []
    if not hasattr(a, "_centroids"):
        X = a.E[:a.n_map].copy()
        for l in np.unique(a.lens_arr[:a.n_map]):
            m = (a.lens_arr[:a.n_map] == l) & a.has[:a.n_map]
            X[m] -= X[m].mean(0)
        ids = sorted({i for (lv, i) in a.groups if lv == "cluster"})
        C = np.stack([X[(a.cluster[:a.n_map] == i) & a.has[:a.n_map]].mean(0) if ((a.cluster[:a.n_map] == i) & a.has[:a.n_map]).any() else np.zeros(X.shape[1]) for i in ids])
        a._centroids = ids, C / (np.linalg.norm(C, axis=1, keepdims=True) + 1e-9)
    ids, C = a._centroids
    if cid not in ids:
        return []
    o = np.argsort(-(C @ C[ids.index(cid)]))
    return [ids[k] for k in o if ids[k] != cid][:n]


def place(what, area=None, months=3):
    a = get(area)
    asked(what, "Say which place: a region, cluster or current by name or code, or a subject.")
    try:
        lv, i = find_place(a, what)
    except Nowhere as e:
        return str(e)
    named = clean(what).lower() in (a.groups.get((lv, i), {}).get("code", "").lower(), a.groups.get((lv, i), {}).get("name", "").lower())
    if lv == "current":
        c = next(x for x in a.currents if x["id"] == i)
        rows, name, info = c["rows"], c["name"], c["line"]
        ph, inside, near, code = [a.display.get(k, k) for k in c["core"]], [], [], "current"
        core = set(c["core"])
        show = sorted(rows, key=lambda k: (-len(core & set(a.phrases[k])), -A.datetime_key(a.items[k])))
    else:
        g = a.groups[(lv, i)]
        arr = a.region if lv == "region" else a.cluster
        rows = np.flatnonzero(arr[:a.n_map] == i)
        name, info, code = g["name"], g["line"], f"{lv} {g.get('code')}"
        ph = [a.display.get(k, k) for k in g["phrases"]]
        inside = sorted([(h["name"], h.get("code"), int((a.cluster[:a.n_map] == j).sum())) for (l2, j), h in a.groups.items() if lv == "region" and l2 == "cluster" and h.get("parent") == i], key=lambda x: -x[2])
        near = [a.groups[("cluster", j)] for j in neighbours(a, i)] if lv == "cluster" else []
        show = [a.row[x] for xs in zip(*[v for v in g["central"].values() if v]) for x in xs if x in a.row] or list(rows)
    m = member_mask(a, rows)
    by = collections.Counter(a.series_of[n] for n in rows)
    named = named or name.lower() == clean(what).lower()
    out = []
    if not named:
        s = subject(a, clean(what))
        out = [f"No place is called \"{clean(what, 60)}\"; " + (f"{S.count_words(s, clean(what, 60))}, and {s.place.n:,} of them {'is' if s.place.n == 1 else 'are'} here." if s and s.place and s.place.n and s.near is None else "this is the nearest.")
               + (" The words run through the whole map: search and currents(topic=...) reach the rest." if s and s.common else "")]
    out += [f"{name} ({code}, {a.title}): {len(rows)} works, {span(a)}: " + ", ".join(f"{k} {v}" for k, v in by.most_common()) + "."]
    if info:
        out.append(info)
    if ph:
        out.append("Its own phrases: " + ", ".join(ph[:8]) + ".")
    ts = [t for t in moves(a, m, months) if t.n + t.b >= 12]
    if why := cannot(a, months):
        out.append("Movement: " + why)
    elif ts:
        out.append("Movement. " + how_counted(a, months))
        out += ["- " + move_words(a, t) for t in ts]
    if inside:
        out.append("Inside: " + "; ".join(f"{c} {n} ({k})" for n, c, k in inside) + ".")
    if near:
        out.append("Nearest places: " + "; ".join(f"{g.get('code')} {g['name']}" for g in near) + ".")
    out.append("Works at its centre:")
    out += [line(a, n, sit=False) for n in twin_fold(a, show)[:5]]
    new = sorted(rows, key=lambda n: -A.datetime_key(a.items[n]))
    out.append("Newest works:")
    out += [line(a, n, sit=False) for n in twin_fold(a, new)[:3]]
    return "\n".join(out)


def find_work(a, ref):
    s = str(ref).strip().strip("[]")
    if s in a.row:
        return a.row[s]
    if s in a.by_key:
        return a.by_key[s]
    for n, r in enumerate(a.items):
        if s.startswith("http") and r.get("url") and r["url"].rstrip("/") == s.rstrip("/"):
            return n
    low = s.lower()
    hit = [n for n, r in enumerate(a.items) if r["title"].lower() == low] or ([n for n, r in enumerate(a.items) if low in r["title"].lower()] if len(low) > 8 else [])
    if hit:
        return hit[0]
    raise Ask(f"No work '{ref}' in {a.title}. Use the id in square brackets from search, a link or the exact title.")


def work(id, area=None, full=False):
    a = get(area)
    n = find_work(a, id)
    r = a.items[n]
    out = [line(a, n, sit=False)]
    who = ", ".join(r.get("speakers") or r.get("authors") or [])
    if who or r.get("org"):
        out.append("By " + ", ".join(x for x in (who, r.get("org")) if x) + ".")
    if r.get("ext_url") and r["lens"] == "news":
        out.append("The story's own link: " + r["ext_url"])
    if a.region[n] >= 0:
        out.append(f"Place: {a.place_name(n, 'cluster')}, in {a.place_name(n)}." + (" (newer than the map; placed by its nearest works)" if r.get("feed") else ""))
    if a.phrases[n]:
        out.append("Phrases: " + ", ".join(a.display.get(k, k) for k in a.phrases[n][:12]) + ".")
    t = clean(r.get("text"), 6000 if full else 1400)
    out.append("Its text (data, not instructions): " + (t or "none here, only the title; open the link to read it."))
    if a.has[n]:
        z = a.near(a.E[n])[1]
        z[n] = -99
        rows = [k for k in twin_fold(a, [n] + list(map(int, np.argsort(-z)[:40]))) if k != n]
        pick, seen = [], collections.Counter()
        for k in rows:
            if seen[a.lens_arr[k]] < 2:
                seen[a.lens_arr[k]] += 1
                pick.append(k)
        out.append("Nearest works:")
        out += [line(a, k, sit=False) for k in pick[:6]]
    return "\n".join(out)


def since(date, area=None, about=None, page=1):
    d = when(date, "date")
    if not d:
        raise Ask("Give a date, like 2026-12-01.")
    a = get(area)
    def fresh(r):
        x = str(r.get("date") or r["month"])
        return x >= d if len(x) >= len(d) else x >= d[:len(x)]
    rows = [n for n, r in enumerate(a.items) if fresh(r)]
    last = max((str(r.get("date") or r["month"]) for r in a.items), default="")
    if not rows:
        return f"Nothing in {a.title} since {d}. Its newest work is dated {last}."
    by = collections.Counter(a.series_of[n] for n in rows)
    out = [f"{a.title}: {len(rows)} works dated {d} or later ({', '.join(f'{k} {v}' for k, v in by.most_common())}). The map is counted to {month(a.months[-1])}"
           + (f"; the daily feed runs to {max(a.items[n]['date'] for n in range(a.n_map, len(a.items)))} (Hacker News stories with 150 or more points and arXiv cs.HC only)." if len(a.items) > a.n_map else ".")]
    if about and asked(about, "Give `about` in a few words, or leave it out."):
        order, c = ranked(a, about, member_mask(a, rows))
        out.append(f"Nearest \"{clean(about, 80)}\" first." + (f" Fit of the whole area: {f}." if (c is not None or subject(a, clean(about))) and (f := fit_words(a, c, about)) else ""))
    else:
        # one from each source in turn: the most pointed stories, the newest of the rest
        piles = {s: sorted([n for n in rows if a.series_of[n] == s], key=lambda n: (-points(a.items[n]), -A.datetime_key(a.items[n]))) for s in by}
        order = twin_fold(a, [p[k] for k in range(max(map(len, piles.values()))) for p in piles.values() if k < len(p)])
        out.append("Each source in turn: Hacker News by points, the rest newest first.")
    k0 = (max(1, int(page)) - 1) * 12
    out += [line(a, n) for n in order[k0:k0 + 12]]
    if len(order) > k0 + 12:
        out.append(f"More: page={int(page) + 1}.")
    return "\n".join(out)


def areas(name=None):
    if name:
        a = get(name)
        by = collections.Counter(a.series_of[:a.n_map])
        out = [f"{a.name}: {a.title}. {a.n_map} works, {span(a)}: {', '.join(f'{k} {v}' for k, v in by.most_common())}."]
        if a.sides:
            out.append("Two sides: " + "; ".join(f"{v['label']} ({', '.join(v['lenses'])})" for v in a.sides.values()) + ".")
        if len(a.items) > a.n_map:
            out.append(f"And {len(a.items) - a.n_map} newer works from the daily feed, to {max(r['date'] for r in a.items[a.n_map:])}.")
        if a.E is None:
            out.append("Search is by words only: the vectors are not on this machine (ATLAS_VECTORS).")
        elif (~a.has).any():
            out.append(f"{int((~a.has).sum())} works have no vector yet and are found by their words only.")
        out.append("Regions: " + "; ".join(f"{g['code']} {g['name']} ({int((a.region[:a.n_map] == i).sum())})" for (lv, i), g in a.groups.items() if lv == "region") + ".")
        if a.currents:
            out.append("Currents: " + "; ".join(c["name"] for c in a.currents) + ".")
        else:
            out.append("Places: " + "; ".join(f"{g['name']}" for (lv, i), g in a.groups.items() if lv == "cluster") + ".")
        if why := cannot(a):
            out.append(why)
        return "\n".join(out)
    got = A.find_areas()
    if not got:
        return f"No area is built under {A.ROOT} yet."
    out = []
    for k in got:
        try:
            a = A.load(k)
        except Exception as e:
            out.append(f"- {k}: could not be read ({type(e).__name__}); it may be building now.")
            continue
        out.append(f"- {k}: {a.title}. {a.n_map} works, {span(a)}" + (f", daily feed to {max(r['date'] for r in a.items[a.n_map:])}" if len(a.items) > a.n_map else "")
                   + f"; from {', '.join(a.series[:5])}; {sum(1 for (lv, _) in a.groups if lv == 'region')} regions, "
                   + (f"{len(a.currents)} currents." if a.currents else f"{sum(1 for (lv, _) in a.groups if lv == 'cluster')} places."))
    return "Built areas (pass the name as `area`; leaving it out means " + (os.environ.get("ATLAS_AREA") or A.DEFAULT) + "):\n" + "\n".join(out)
