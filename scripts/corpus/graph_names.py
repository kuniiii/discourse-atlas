"""Find the named things of graph_names.txt in a text (graph.py's first half). No model: the list says what is what.

  load()                 the list: {id: {"name", "kind", "by", "also"}} and the matcher's tables
  find(text, title="")   [(id, the words found, where it starts)] in the order of the text
"""
import functools, os, re, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "graph_names.txt")
KINDS = ("org", "tool", "model", "method", "dataset", "standard", "venue")
CASED = {"MiniMax", "WebShop"}        # a word written another way; every other name with a capital inside it is the same in any case
PIECE = re.compile(r"[^\W\d_]+|\d+(?:\.\d+)*|\+\+|#|[πτ²]")
LINK = re.compile(r"(?:https?://|www\.)\S+|\b[\w.+-]+@[\w-]+\.\w+")


def slug(name):
    """An id that stays the same from build to build."""
    s = name.replace("++", "pp").replace("#", "sharp").replace("&", "and").replace("+", "plus").lower()
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9π]+", "-", s).strip("-")


def pieces(s):
    return [m.group(0) for m in PIECE.finditer(s)]


def _split(s):
    """Parts between ";" that are not inside /a pattern/."""
    out, cur, inside = [], "", False
    for i, ch in enumerate(s):
        if ch == "/" and (inside and (i + 1 == len(s) or s[i + 1:].lstrip()[:1] in (";", "")) or not inside and not cur.strip()):
            inside = not inside
        if ch == ";" and not inside:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    return [p.strip() for p in out + [cur] if p.strip()]


def _parse(line):
    """(name, spellings, maker, needs, not) of one line."""
    out = {"=": "", "<": "", "?": "", "!": ""}
    at = "name"
    out["name"] = ""
    for tok in re.split(r"(?<= )([=<?!])(?= |$)", line):
        if tok in ("=", "<", "?", "!"):
            at = tok
        else:
            out[at] += tok
    return out["name"].strip(), _split(out["="].strip()), out["<"].strip(), out["?"].strip(), out["!"].strip()


def _rx(p):
    """A pattern; (?i) inside it counts from there to its end."""
    a, _, b = p.partition("(?i)")
    return re.compile(a + (f"(?i:{b})" if b else ""))


@functools.lru_cache(maxsize=4)
def load(path=FILE, more=""):
    """The list, and the tables find() reads. `more`: a second file, for an area with names of its own."""
    things, words, rx, kind = {}, {}, [], None

    def add(name, also=(), by="", needs="", no="", plain=False):
        bare = name.lstrip("~")
        i = "skip" if kind == "skip" else "e:" + slug(bare)
        if kind != "skip":
            t = things.setdefault(i, {"id": i, "name": bare, "kind": kind, "by": "", "also": [], "needs": None, "not": None})
            t["by"] = by or t["by"]
            t["plain"] = plain and t.get("plain", True)
            t["needs"] = _rx(needs) if needs else t["needs"]
            t["not"] = _rx(no) if no else t["not"]
        for w in [name, *also]:
            if w.startswith("/") and w.endswith("/"):
                rx.append((_rx(w[1:-1]), i))
                continue
            ci, w = w.startswith("~") or bool(re.fullmatch(r"\w*[a-z][A-Z]\w*", w) and len(w) > 5 and w not in CASED), w.lstrip("~")
            ps = pieces(w)
            if not ps:
                continue
            if kind != "skip" and w != bare and w not in things[i]["also"]:
                things[i]["also"].append(w)
            words.setdefault(ps[0].lower(), []).append((tuple(p.lower() for p in ps) if ci else tuple(ps), ci, i, w))

    for p in [path] + ([more] if more and os.path.exists(more) else []):
        for line in open(p, encoding="utf-8"):
            line = line.rstrip("\n")
            if not line.strip() or line.startswith("# ") or line.strip() == "#":
                continue
            m = re.fullmatch(r"\[(\w+)\]", line.strip())
            if m:
                kind = m.group(1)
                if kind != "skip" and kind not in KINDS:
                    raise SystemExit(f"{p}: no such kind: {kind}")
            elif kind == "skip":
                for n in _split(line):
                    add(n)
            elif line.startswith("+ "):
                m = re.match(r"\+ (?:<([^>]+)> )?(.*)", line)
                for n in _split(m.group(2)):
                    add(n, by=m.group(1) or "", plain=True)
            else:
                add(*_parse(line))
    # a name on a "+" line that another line gives as a spelling is that other line's
    owned = {ps for v in words.values() for ps, _, i, w in v if i != "skip" and w != things[i]["name"]}
    for i in [i for i, t in things.items() if t["plain"] and tuple(pieces(t["name"])) in owned]:
        del things[i]
        for k in words:
            words[k] = [x for x in words[k] if x[2] != i]
    for k in words:
        words[k].sort(key=lambda x: (-len(x[0]), x[1], "e:" + slug(x[3]) != x[2]))
    ids = {t["name"].lower(): i for i, t in things.items()}
    for t in things.values():
        t["maker"] = ids.get(t["by"].lower()) if t["by"] else None
    return things, words, rx


SEP = {"", " ", "-", "_", ".", "/", "\u2011", "\u2010", "'", " & ", "&", "\u2013", ". ", "\u2019"}


def find(text, title="", path=FILE, more="", patterns=True):
    things, words, rx = load(path, more)
    full = (title + " . " if title else "") + (text or "")
    full = LINK.sub(lambda m: " " * len(m.group(0)), full)
    hits, upto = [], 0
    for m in PIECE.finditer(full):
        w = m.group(0)
        rows = words.get(w.lower())
        if not rows or m.start() < upto:
            continue
        a, got = m.start(), [(w, m.start(), m.end())]
        follow = PIECE.finditer(full, m.end(), m.end() + 80)
        for ps, ci, i, spelt in rows:
            n = len(ps)
            while len(got) < n and (f := next(follow, None)):
                got.append((f.group(0), f.start(), f.end()))
            if len(got) < n:
                continue
            if any((g[0].lower() if ci else g[0]) != p for g, p in zip(got, ps)):
                continue
            if any(full[got[j][2]:got[j + 1][1]] not in SEP for j in range(n - 1)):
                continue
            e = got[n - 1][2]
            before, after = full[a - 1:a] if a else " ", full[e:e + 1]
            if (before.isalnum() or before in "_#@$\\" and before) or (after.isalnum() or after == "_" or (after in "+#" and after and spelt[-1:] not in "+#")):
                continue
            if i != "skip" and not _fits(things[i], full, a, e, title, spelt):
                continue
            hits.append((i, full[a:e], a))
            upto = e
            break
    for r, i in rx if patterns else ():
        for m in r.finditer(full):
            if i == "skip" or _fits(things[i], full, m.start(), m.end(), title):
                hits.append((i, m.group(0), m.start()))
                break
    return sorted((h for h in hits if h[0] != "skip"), key=lambda h: h[2])


def _fits(t, full, a, e, title, spelt=""):
    # a longer spelling ("GLM-5.2" for GLM, "Unreal Engine") may say by itself what the pattern asks for
    by_itself = len(pieces(spelt)) > 1 and t["needs"] and t["needs"].search(full[a:e])
    if t["needs"] and not by_itself and not (t["needs"].search(full[max(0, a - 150):a] + " \u2022 " + full[e:e + 150]) or (title and t["needs"].search(_without(title, full[a:e])))):
        return False
    if t["not"] and t["not"].search(full[max(0, a - 60):e + 60]):
        return False
    return True


def _without(title, name):
    return title.replace(name, " ")
