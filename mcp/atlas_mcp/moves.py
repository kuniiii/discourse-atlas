"""Movement: which sources of an area can be counted over time, and what rises or falls in them.

A source is one source label: one blog, one journal, one podcast, Hacker News, arXiv. Its works now are compared with
its own works before, never with another source's. That needs a source that is there in both periods at about the same
rate. A blog whose feed starts halfway, or that went quiet, would make its own subjects look like a trend of the whole
field, so it is left out and named. Small steady sources of one kind are counted together, each still against its own
past (a Mantel-Haenszel test, so the mix of sources cannot move the number).
"""
import calendar
import collections
import datetime
import math
from typing import NamedTuple

import numpy as np

from . import area as A

ALONE, ALONE_BEFORE = 100, 200      # a source with this many works now and before is a line of its own
LEAST, LEAST_BEFORE = 30, 60        # a line with fewer is not counted at all
ACTIVE = .65                        # a source with works in fewer of the months of its own span comes out by event
SPAN = .7                           # a steady source has works in this share of the months before
SURE = 2.5                          # a change is called one only when z is this large: chance alone makes one in 80 such
UP, DOWN = 1.15, .87                # and the share is at least this many times what it was, or at most


def month(s):
    s = str(s or "")[:7]
    try:
        return datetime.date(int(s[:4]), int(s[5:7]), 1).strftime("%b %Y")
    except ValueError:
        return s or "no date"


def pct(x):
    return f"{100 * x:.1f}%"


class Move(NamedTuple):
    line: str
    n: int          # works of it now, and all works of the line now
    N: int
    b: int          # before
    B: int
    ratio: float
    z: float
    was: float      # the share before, each source weighted as it is now


class Line(NamedTuple):
    name: str
    parts: list     # [(source label, its rows now, its rows before)]
    event: bool


# ---- which sources can be counted --------------------------------------------------------------------------------
def windows(a, months):
    """(the last `months` months of the map, every month before)"""
    k = max(1, min(int(months), max(1, len(a.months) - 1)))
    return set(a.months[-k:]), set(a.months[:-k])


def _sources(a):
    """[(name, lens, rows)] of the map. Dated editions of one thing (batches, yearly conferences) are one source."""
    rows, groups = collections.defaultdict(list), collections.defaultdict(lambda: collections.defaultdict(set))
    for n in range(a.n_map):
        r = a.items[n]
        rows[(r["lens"], str(r.get("source_label") or r.get("source") or r["lens"]), r.get("source_group"))].append(n)
        groups[(r["lens"], r.get("source_group"))][str(r.get("source_label") or r.get("source"))].add(r["month"])
    out = collections.defaultdict(list)
    for (lens, label, group), ns in rows.items():
        labels = groups[(lens, group)]
        dated = group and len(labels) > 1 and all(len(m) == 1 for m in labels.values())
        own = {a.series_of[n] for n in ns}
        # a label that is the whole of a line the area already names goes by that name (arXiv cs.HC, Hacker News)
        name = next(iter(own)) if len(own) == 1 and sum(s in own for s in a.series_of[:a.n_map]) == len(ns) else label
        out[(str(group) if dated else name, lens)] += ns
    return [(name, lens, np.array(sorted(ns))) for (name, lens), ns in out.items()]


def _months(a, ms):
    """How many months these are; the last of the map counts for the part of it that has passed."""
    ms, last = sorted(ms), a.months[-1]
    part = 1.0
    if last in ms:
        days = [int(str(r["date"])[8:10]) for r in a.items[:a.n_map] if r["month"] == last and len(str(r.get("date"))) >= 10]
        y, m = int(last[:4]), int(last[5:7])
        part = max(.1, max(days, default=31) / calendar.monthrange(y, m)[1]) if days else 1.0
        part = 1.0 if part > .85 else part
    return len(ms) - 1 + part if last in ms else float(len(ms))


def _kind(a, rows, now, before):
    """"steady", "event", or why this source cannot be counted."""
    c = collections.Counter(a.month_arr[rows].tolist())
    n, b = sum(c[m] for m in now), sum(c[m] for m in before)
    if not n or not b:
        return "only in one of the two periods"
    span = a.months[a.months.index(min(m for m in c if m)):a.months.index(max(c)) + 1]
    if sum(c[m] > 0 for m in span) < ACTIVE * len(span):
        return "event" if n >= LEAST_BEFORE and b >= LEAST_BEFORE else "too few"
    if sum(c[m] > 0 for m in before) < SPAN * len(before):
        return "not through the whole period"
    rate = (n / _months(a, now)) / (b / _months(a, before))
    return "steady" if .5 <= rate <= 2 else "not at a steady rate"


def lines(a, months=3):
    """([Line], [(source, why it is left out)]), once per area and window."""
    if not hasattr(a, "_lines"):
        a._lines = {}
    if months in a._lines:
        return a._lines[months]
    now, before = windows(a, months)
    inn, inb = np.isin(a.month_arr, list(now)), np.isin(a.month_arr, list(before))
    out, small, left = [], collections.defaultdict(list), []
    for name, lens, rows in _sources(a):
        rn, rb = rows[inn[rows]], rows[inb[rows]]
        kind = _kind(a, rows, now, before)
        if kind not in ("steady", "event"):
            left.append((name, len(rows), kind))
        elif kind == "event" or (len(rn) >= ALONE and len(rb) >= ALONE_BEFORE):
            out.append(Line(name, [(name, rn, rb)], kind == "event"))
        else:
            small[lens].append((name, rn, rb))
    for lens, parts in small.items():
        name = parts[0][0] if len(parts) == 1 else lens
        if sum(len(p[1]) for p in parts) >= LEAST and sum(len(p[2]) for p in parts) >= LEAST_BEFORE:
            out.append(Line(name, parts, False))
        else:
            left += [(p[0], len(p[1]) + len(p[2]), "too few") for p in parts]
    out.sort(key=lambda l: (l.event, -sum(len(p[1]) for p in l.parts)))
    for l in out:
        a.by_event[l.name] = l.event
    a._lines[months] = out, [(n, why) for n, _, why in sorted(left, key=lambda x: -x[1])]
    return a._lines[months]


def steady(a, months=3):
    return [l for l in lines(a, months)[0] if not l.event]


def find_line(a, text, months=3):
    """The line a source's name means; raises KeyError with the reason when it is not counted."""
    s = text.strip().lower()
    ls, left = lines(a, months)
    for same in (lambda x: x.lower() == s, lambda x: s in x.lower()):
        for l in ls:
            if same(l.name) or any(same(p[0]) for p in l.parts):
                return l.name
        for name, why in left:
            if same(name):
                raise KeyError(f"{name} is not counted over time: {why}.")
    raise KeyError(f"Movement is counted in: {', '.join(l.name for l in ls) or 'no source of this area'}.")


# ---- counting ----------------------------------------------------------------------------------------------------
def compare(counts):
    """(ratio, z, share before) over sources [(n, N, b, B)], each against its own past."""
    if len(counts) == 1:
        n, N, b, B = counts[0]
        return *A.two_shares(n, N, b, B), b / B
    num = den = over = var = was = total = 0.0
    for n, N, b, B in counts:
        T, m = N + B, n + b
        if not N or not B:
            continue
        num, den = num + n * B / T, den + b * N / T
        over += n - m * N / T
        var += m * (T - m) * N * B / (T * T * (T - 1))
        was, total = was + N * b / B, total + N
    if not var:
        return 1.0, 0.0, 0.0
    return (num + .5) / (den + .5), over / math.sqrt(var), was / total


def moves(a, member, months=3):
    """For a mask of works: one Move per line of sources."""
    out = []
    for l in lines(a, months)[0]:
        counts = [(int(member[rn].sum()), len(rn), int(member[rb].sum()), len(rb)) for _, rn, rb in l.parts]
        out.append(Move(l.name, *(sum(x) for x in zip(*counts)), *compare(counts)))
    return out


def rises(t, least=8):
    """Whether a Move is a rise: larger than chance usually makes, on `least` works or more now. The map page's rising
    places (atlas-v4/rising.py) and what the tools call rising are this one test."""
    return t.z >= SURE and t.ratio >= UP and t.n >= least


def falls(t):
    return t.z <= -SURE and t.ratio <= DOWN


def times(b, r):
    return f"{r:.1f} times" if b >= 3 else f"{b} works before"


def move_words(a, t):
    sure = "" if abs(t.z) >= SURE else ", too close to call"
    ev = ", counted by event" if a.by_event.get(t.line) else ""
    return f"{t.line}: {t.n} of {t.N} now ({pct(t.n / t.N)}), {pct(t.was)} before ({times(t.b, t.ratio)}{sure}{ev})"


def quarters(a, member, name, months=3):
    """The share in one source, quarter by quarter; "" for several sources together, whose mix changes."""
    l = next(l for l in lines(a, months)[0] if l.name == name)
    if len(l.parts) > 1:
        return ""
    q = lambda m: f"{m[:4]} Q{(int(m[5:7]) + 2) // 3}"
    tot, hit = collections.Counter(), collections.Counter()
    for n in np.concatenate(l.parts[0][1:]):
        k = q(a.month_arr[n])
        tot[k] += 1
        hit[k] += bool(member[n])
    return ", ".join(f"{k} {pct(hit[k] / tot[k])}" for k in sorted(tot) if tot[k] >= 20)


def how_counted(a, months=3):
    now, before = windows(a, months)
    ls, left = lines(a, months)
    out = (f"Now = {month(min(now))} to {month(max(now))}; before = {month(min(before))} to {month(max(before))}. A share is the part of one "
           "source's works; a source is compared only with its own past, never with another source.")
    if any(len(l.parts) > 1 for l in ls):
        out += " Together, each against its own past: " + "; ".join(f"{l.name} = {len(l.parts)} sources" for l in ls if len(l.parts) > 1) + "."
    if left:
        out += (f" Left out, as {'it does' if len(left) == 1 else 'they do'} not run through both periods at a steady rate or {'has' if len(left) == 1 else 'have'} too few works: "
                + ", ".join(n for n, _ in left[:4]) + (f" and {len(left) - 4} more" if len(left) > 4 else "") + ".")
    return out


def cannot(a, months=3):
    """Why an area cannot carry trends, in words, or ""."""
    if steady(a, months):
        return ""
    now, _ = windows(a, months)
    _, left = lines(a, months)
    return (f"{a.title} cannot carry trends: none of its sources runs through both {month(min(now))} to {month(max(now))} and the months before at a steady rate with enough works"
            + (f" ({'; '.join(f'{n}: {why}' for n, why in left[:4])})" if left else "") + ". Use place and since, or a longer window (months).")


def member_mask(a, rows):
    m = np.zeros(len(a.items), bool)
    m[rows] = True
    return m


def line_rows(a, name, months=3):
    """The rows of one line in the recent window."""
    l = next((l for l in lines(a, months)[0] if l.name == name), None)
    return set(np.concatenate([p[1] for p in l.parts]).tolist()) if l else set()


def phrase_moves(a, months=3, only=None, least=8):
    """Phrases whose share of a line moved: [(Move, phrase)], the strongest rise first."""
    out = []
    for l in lines(a, months)[0]:
        if (only and l.name != only) or (not only and l.event):
            continue
        sizes = [(len(rn), len(rb)) for _, rn, rb in l.parts]
        if sum(s[0] for s in sizes) < 60 or sum(s[1] for s in sizes) < 60:
            continue
        cn, cb = [], []
        for _, rn, rb in l.parts:
            for rows, into in ((rn, cn), (rb, cb)):
                c = collections.Counter()
                for n in rows:
                    c.update(set(a.phrases[n]))
                into.append(c)
        alln, allb = sum(cn, collections.Counter()), sum(cb, collections.Counter())
        for k in alln.keys() | allb.keys():
            if alln[k] + allb[k] >= 12 and (alln[k] >= least or allb[k] >= 3 * least):
                counts = [(x[k], N, y[k], B) for x, y, (N, B) in zip(cn, cb, sizes)]
                t = Move(l.name, alln[k], sum(s[0] for s in sizes), allb[k], sum(s[1] for s in sizes), *compare(counts))
                if abs(t.z) >= 3:
                    out.append((t, k))
    return sorted(out, key=lambda x: -x[0].z)
