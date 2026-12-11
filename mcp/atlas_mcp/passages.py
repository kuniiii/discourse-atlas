"""What was said: the passages of long texts (a talk's transcript, an episode, a linked page, a post, a paper) nearest a
question, each with the work it comes from, the time or heading it starts at, and a link that opens there.

The pipeline writes them (scripts/corpus/passages.py): passages.jsonl, passages-gemma.npy and passages-gemma.ids.json in
the area's work/ folder, or, for the AI map, in runs/<area>-text/work/. ATLAS_PASSAGES ("area=folder" pairs, separated by
";") names another place. An area without them simply has none. The whole texts stay on this machine: an answer quotes
a sentence or two, with the link.
"""
import collections
import json
import os
import re
import sqlite3
import threading

import numpy as np

from . import area as A
from . import embed

QUOTE = 260          # characters of a passage an answer quotes, at most
WHAT = {"transcript": "said", "writeup": "its write-up", "page": "the linked page", "post": "in the text", "paper": "in the paper"}


def folder(a):
    """Where the area's passages are, or None."""
    dirs = [os.path.join(a.dir, "work"), os.path.join(A.ROOT, "runs", a.name + "-text", "work")]
    for pair in (os.environ.get("ATLAS_PASSAGES") or "").split(";"):
        if "=" in pair and pair.split("=", 1)[0].strip() == a.name:
            dirs.insert(0, os.path.expanduser(pair.split("=", 1)[1].strip()))
    return next((d for d in dirs if all(os.path.exists(os.path.join(d, f)) for f in ("passages.jsonl", "passages-gemma.npy", "passages-gemma.ids.json"))), None)


class Passages:
    def __init__(self, a, d):
        self.V = np.load(os.path.join(d, "passages-gemma.npy"), mmap_mode="r")
        with open(os.path.join(d, "passages-gemma.ids.json")) as f:
            ids = json.load(f)
        if len(ids) != len(self.V):
            raise ValueError("passages-gemma.npy and its ids do not match")
        self.ids, self.at = ids, {i: n for n, i in enumerate(ids)}
        self.row = np.array([a.row.get(i.rsplit("#", 1)[0], -1) for i in ids])     # which work of the area each is from
        self.db = self._text(os.path.join(d, "passages.jsonl"))
        self.lock = threading.Lock()

    @staticmethod
    def _text(path):
        """The texts and an index of their words, in a file beside the vectors' cache (made again when they change)."""
        cache = os.path.expanduser(os.environ.get("ATLAS_CACHE") or "~/.cache/discourse-atlas-mcp")
        os.makedirs(cache, mode=0o700, exist_ok=True)
        stamp = f"{int(os.path.getmtime(path))}-{os.path.getsize(path)}"
        name = re.sub(r"\W+", "_", os.path.dirname(os.path.abspath(path)))[-60:]
        f = os.path.join(cache, f"passages-{name}-{stamp}.sqlite")
        if not os.path.exists(f):
            for old in os.listdir(cache):
                if old.startswith(f"passages-{name}-"):
                    os.remove(os.path.join(cache, old))
            tmp = f"{f}.{os.getpid()}"
            db = sqlite3.connect(tmp)
            db.execute("create table p(n integer primary key, id text unique, j text)")
            db.execute("create virtual table w using fts5(body, content='', tokenize='porter unicode61 remove_diacritics 2')")
            with open(path, encoding="utf-8") as src:
                for n, l in enumerate(src, 1):
                    r = json.loads(l)
                    db.execute("insert into p values (?,?,?)", (n, f"{r['id']}#{r['n']}", l))
                    db.execute("insert into w(rowid, body) values (?,?)", (n, r["text"]))
            db.commit()
            db.close()
            os.chmod(tmp, 0o600)
            os.replace(tmp, f)
        return sqlite3.connect(f"file:{f}?mode=ro", uri=True, check_same_thread=False)

    def get(self, i):
        with self.lock:
            r = self.db.execute("select j from p where id = ?", (i,)).fetchone()
        return json.loads(r[0]) if r else None

    def by_words(self, query, limit=150):
        ws = list(dict.fromkeys(A.words(query)))[:24]
        if not ws:
            return []
        with self.lock:
            return [x[0] for x in self.db.execute("select p.id from (select rowid, rank from w where w match ? order by rank limit ?) x join p on p.n = x.rowid order by x.rank",
                                                  (" OR ".join('"' + w.replace('"', "") + '"' for w in ws), limit))]


_made, _lock = {}, threading.Lock()


def load(a):
    """The area's passages, read once; None where it has none."""
    d = folder(a)
    if not d:
        return None
    stamp = os.path.getmtime(os.path.join(d, "passages-gemma.npy"))
    with _lock:
        if _made.get(a.name, (None, None, None))[:2] != (id(a), stamp):
            try:
                made = Passages(a, d)
            except (ValueError, OSError, sqlite3.Error):      # files being written right now: search goes on without
                made = None
            _made[a.name] = (id(a), stamp, made)
        return _made[a.name][2]


def nearest(a, query, v=None, mask=None, k=60):
    """The best passage of each of the k works whose passages answer the question best: [{"row", "cos", "id"}], best
    first. By meaning and by words, each by rank, as search ranks works. `mask`: which works may be taken."""
    P = load(a)
    if P is None:
        return []
    v = embed.embed([query])[0] if v is None else v
    s = np.zeros(len(P.V), dtype=np.float32)
    for n in range(0, len(s), 20000):                      # stored in half precision: a slice at a time
        s[n:n + 20000] = P.V[n:n + 20000].astype(np.float32) @ v
    ok = P.row >= 0
    if mask is not None:
        ok &= np.where(P.row >= 0, mask[P.row], False)
    s = np.where(ok, s, -9)
    score, best, cos = collections.defaultdict(float), {}, {}

    def rank(order, weight):
        place, seen = 0, set()
        for n in order:
            w = int(P.row[n])
            if s[n] < -5 or w in seen:
                continue
            seen.add(w)
            score[w] += weight / (20 + place)
            best.setdefault(w, int(n))
            place += 1
            if place >= 2 * k:
                break
    rank(np.argsort(-s)[:60 * k], 1.0)
    rank([P.at[i] for i in P.by_words(query) if i in P.at], .5)
    out = sorted(score, key=lambda w: -score[w])[:k]
    return [{"row": w, "cos": float(s[best[w]]), "id": P.ids[best[w]]} for w in out]


SLOTS, NEAR = (2, 4, 5), .4   # where the two nearest passages' works come at the latest (third and fifth), then the nearest
#                               thing said aloud (sixth) when neither of the two is a talk or an episode; and how near
#                               a passage must be for that: the nearest passage to a question on an unrelated subject
#                               has a cosine of .34 or less 19 times in 20, to a question about a passage .40 or more


CLOSE = .45                   # a passage this near says something about the question itself


def lifted(a, hits):
    """The two nearest passages, and the nearest one that was said aloud: a paper's passages outnumber a talk's five to one."""
    two = hits[:2]
    if any(a.items[h["row"]]["lens"] in ("talks", "podcasts") for h in two):
        return two
    return two + [h for h in hits[2:] if a.items[h["row"]]["lens"] in ("talks", "podcasts")][:1]


def bring_up(rows, hits):
    """The works with the passages nearest the question are among the first six: what was said in the middle of a talk
    is often in no title or abstract, so the order by those alone would never show it."""
    rows = list(rows)
    for slot, h in zip(SLOTS, hits):
        if h["cos"] >= NEAR and h["row"] not in rows[:slot + 1]:
            if h["row"] in rows:
                rows.remove(h["row"])
            rows.insert(slot, h["row"])
    return rows


def clock(t):
    h, m, s = t // 3600, t // 60 % 60, t % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def quote(text, query, n=QUOTE):
    """The sentences of a passage that share most words with the question, n characters at most."""
    ws = set(A.words(query))
    text = re.sub(r"\b(?:[Uu]h|[Uu]m)\b[,.]?\s*", "", text)      # as people speak: these say nothing
    ss = [x for x in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text).strip()) if x]
    hit = [len(ws & set(A.words(x))) / (1 + len(x) / 300) for x in ss]
    k = max(range(len(ss)), key=lambda i: (hit[i], len(ss[i]) > 40, -i))
    out = ss[k]
    while k + 1 < len(ss) and len(out) + len(ss[k + 1]) + 1 <= n:
        k += 1
        out += " " + ss[k]
    return out if len(out) <= n else out[:n].rsplit(" ", 1)[0] + " ..."


def shown(a, hit, query):
    """One passage as a line under its work: where it is, a short quote, a link that opens there."""
    p = load(a).get(hit["id"])
    if not p:
        return ""
    where = WHAT.get(p["from"], "in the text")
    if p.get("t") is not None:
        where += f" at {clock(int(p['t']))}"
    elif p.get("h"):
        where += f", under \"{p['h'][:60]}\""
    url = p.get("url") or ""
    own = a.items[hit["row"]].get("url")
    return f"{where}: \"{quote(p['text'], query)}\"" + (f" {url}" if url and url != own else "")


def find(query, area=None, k=8, mask=None):
    """For other tools: the passages nearest a question, each as {id, title, url, from, t, h, text, cos}."""
    a = A.load(area)
    P = load(a)
    out = []
    if P is None:
        return out
    for h in nearest(a, query, mask=mask, k=k):
        p, r = P.get(h["id"]), a.items[h["row"]]
        out.append({"id": r["id"], "title": r["title"], "cos": round(h["cos"], 3), **{x: p.get(x) for x in ("url", "from", "t", "h", "text")}})
    return out
