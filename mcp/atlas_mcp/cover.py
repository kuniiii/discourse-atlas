"""Whether a map covers a question, in one line at the top of an answer (search, foundations), so that a caller knows when not
to rely on the map: how many works come near the question, and which of its words hardly any work speaks of.

A work is near when its meaning comes three quarters of the way from where unrelated subjects end to where the field's
own new works come (answer.scale). A word is missing when two works or fewer have it, in the title or the text, or
in three or more passages of their long text. A subject of one to three words is counted already (subject.py) and gets no second line.
"""
import collections
import re

from . import area as A
from . import passages as T

FEW = 2             # works; a word that more works have is spoken of here
PLAIN = set("""help helps helping best better good great work works working find found finding question questions answer answers tell know think
thing things way ways people person someone something really actually right wrong new old today year years month months week weeks
would could should might need needs wanted looking look build building built using used use make made making take tell say said
example examples approach approaches research paper papers talk talks story stories project projects idea ideas kind kinds instead
during across without within between often many much lot lots keep keeps kept few hint hints original bring up whole""".split())


def word_count(a, w):
    """How many works of the map have a word, in the title, the text or the passages (word stems, as search reads them)."""
    kept = a.__dict__.setdefault("_cover_words", {})
    if w not in kept:
        q = '"' + w.replace('"', "") + '"'
        with a.lock:
            rows = {int(r[0]) - 1 for r in a.fts().execute("select rowid from d where d match ? limit 50", (q,))}
        if len(rows) <= FEW and (P := T.load(a)) is not None:
            with P.lock:
                at = collections.Counter(a.row.get(r[0].rsplit("#", 1)[0], -1) for r in P.db.execute("select p.id from (select rowid from w where w match ? limit 400) x join p on p.n = x.rowid", (q,)))
            rows |= {n for n, k in at.items() if n >= 0 and k > 2}      # a word said in passing, or as a name, is no subject
        kept[w] = len(rows)
    return kept[w]


def telling(query):
    """The words of a question that say what it is about."""
    return [w for w in dict.fromkeys(A.words(query)) if w not in PLAIN and len(w) > 2 and not re.fullmatch(r"[\d.\-]+", w)]


def missing(a, query):
    """The words of a question that hardly any work here has, with how many have them."""
    return [(w, n) for w in telling(query) if (n := word_count(a, w)) <= FEW]


def line(a, query, v, how, at, said=()):
    """The line, or ""."""
    return verdict(a, query, v, how, at, said)[1]


def verdict(a, query, v, how, at, said=()):
    """("yes", "part" or "hardly", the line), or ("", "") where the area has no scale. `how`: answer.fit's word; `at`:
    answer.scale's two ends; `said`: the passages nearest the question, when search read them: a talk can answer what no
    title or abstract speaks of."""
    if not how or not at:
        return "", ""
    cos = (a.E @ v)[a.has]
    near = int((cos >= at[0] + .75 * (at[1] - at[0])).sum())
    gone = missing(a, query)
    none = [w for w, n in gone if n == 0]
    words = (f"no work here speaks of {_list(none)}" if none else "") or (f"hardly any work here speaks of {_list([w for w, _ in gone])}" if gone else "")
    works = f"{near:,} works come" if near > 1 else "one work comes" if near else "no work comes"
    heard = sum(h["cos"] >= T.CLOSE for h in said)
    if how == "poor" and heard:
        return "part", ("Covered by this map? In part: no work as a whole is about it, but " + (f"{heard} works say" if heard > 1 else "one work says")
                + " something near it inside a longer text; read what is quoted.")
    if how == "poor" or (near == 0 and words and len(gone) >= .12 * len(telling(query))):       # one odd word in a paragraph decides nothing
        return "hardly", f"Covered by this map? Hardly: {works} near the question" + (f", and {words}" if words else "") + ". Do not rely on it here; look elsewhere."
    if how == "fair" or near < 10 or words:
        works = f"{works} near the question" if near else "the nearest works come only part of the way to the question, so check each"
        return "part", f"Covered by this map? In part: {works}" + (f"; {words}, so look elsewhere for that" if words else "") + "."
    return "yes", f"Covered by this map? Yes: {works} near the question."


def _list(ws):
    return ", ".join(f"\"{w}\"" for w in ws[:4]) + (f" and {len(ws) - 4} more of its words" if len(ws) > 4 else "")
