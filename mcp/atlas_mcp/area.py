"""One area's output folder, loaded for questions: its works, their vectors, regions, clusters, currents and phrases.

Where areas are: the repository's corpus/ (the AI map, area `ai-discourse`) and every folder under runs/ that holds an
items.jsonl and a map.json. Environment:
  ATLAS_ROOT      the repository (default: the folder above mcp/)
  ATLAS_VECTORS   "area=folder" pairs, separated by ";", for vectors kept outside the area's own work/ folder
  ATLAS_FEED      a daily feed for the AI area (JSON lines: key, stream, date, title, url, text, ai, points); its works
                  can be newer than the map. Default: context/state/recent.jsonl under ATLAS_ROOT, when it is there
  ATLAS_CACHE     where vectors of feed works are kept (default ~/.cache/discourse-atlas-mcp)
"""
import collections
import glob
import json
import math
import os
import re
import sqlite3
import threading

import numpy as np

ROOT = os.path.abspath(os.environ.get("ATLAS_ROOT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DEFAULT = "ai-discourse"
WORD = re.compile(r"[a-z0-9][a-z0-9+#.\-]*[a-z0-9+#]|[a-z0-9]")
STOP = set("""a an and are as at be been but by can do does did for from had has have how i if in into is it its just me
my no not of on or our so than that the their them then there these they this to was we were what when where which who
whom why will with would you your about all also any because being between both could each few get got give like make
more most much new now off one only other out over people same should some such take too under up use using used very
want way s t re ve ll don""".split())


def words(text):
    return [w for w in WORD.findall(text.lower()) if w not in STOP and len(w) > 1]


def _json(path):
    with open(path) as f:
        return json.load(f)


def _yaml(path):
    if not os.path.exists(path):
        return {}
    import yaml
    with open(path) as f:
        return yaml.safe_load(f) or {}


def find_areas():
    """{name: folder} of every built area, the AI map first."""
    found = {}
    home = os.path.join(ROOT, "corpus")
    if os.path.exists(os.path.join(home, "items.jsonl")):
        found[DEFAULT] = home
    runs = os.path.join(ROOT, "runs")
    for p in sorted(glob.glob(os.path.join(runs, "*", "map.json")) + glob.glob(os.path.join(runs, "examples", "*", "map.json"))):
        d = os.path.dirname(p)
        name = os.path.relpath(d, runs)
        if os.path.exists(os.path.join(d, "items.jsonl")) and (not name.startswith("examples") or os.environ.get("ATLAS_EXAMPLES")):
            found[name] = d
    return found


class Area:
    def __init__(self, name, folder, config=None, feed=None):
        self.name, self.dir = name, folder
        self.config = config if config is not None else _yaml(os.path.join(ROOT, "areas", name, "area.yaml"))
        self.title = str(self.config.get("title") or name)
        self.lock = threading.RLock()
        self.items = [json.loads(l) for l in open(os.path.join(folder, "items.jsonl")) if l.strip()]
        self.n_map = len(self.items)
        for r in self.items:
            r["month"] = str(r.get("month") or r.get("date") or "")[:7]
        self._feed(feed)
        self.row = {r["id"]: n for n, r in enumerate(self.items)}
        self.by_key = {r["key"]: n for n, r in enumerate(self.items) if r.get("key")}
        self._vectors()
        self._map()
        self._phrases()
        self._currents()
        self._series()
        self._fts = None
        # feed works, and works added to the map after its vectors were made; not a whole map (that is the pipeline's work)
        missing = [int(n) for n in np.flatnonzero(~self.has)]
        self._feed_vectors_wanted = missing if self.E is not None and len(missing) <= 1500 else []

    # ---- loading -------------------------------------------------------------------------------------------------
    def _feed(self, path):
        """Works the daily feed has and the map has not."""
        self.feed_path = path if path and os.path.exists(path) else None
        if not self.feed_path:
            return
        have = {r.get("key") for r in self.items}
        kinds = {"hn": ("news", "Hacker News"), "arxiv": ("research", "arXiv")}
        for l in open(path):
            r = json.loads(l)
            if r.get("ai") and r["key"] not in have and r.get("stream") in kinds:
                lens, label = kinds[r["stream"]]
                self.items.append({"id": r["key"], "key": r["key"], "lens": lens, "source": label, "source_label": label, "date": r["date"],
                                   "month": r["date"][:7], "url": r["url"], "title": r["title"], "text": r.get("text") or "",
                                   "hn_points": r.get("points"), "feed": True})
                have.add(r["key"])

    def _vector_files(self):
        dirs = [os.path.join(self.dir, "work")]
        for pair in (os.environ.get("ATLAS_VECTORS") or "").split(";"):
            if "=" in pair and pair.split("=", 1)[0].strip() == self.name:
                dirs.insert(0, os.path.expanduser(pair.split("=", 1)[1].strip()))
        for d in dirs:
            for stem in ["emb-gemma", "emb-gemma-rich-full"] + sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(d, "emb-*.npy"))):
                if os.path.exists(os.path.join(d, stem + ".npy")) and os.path.exists(os.path.join(d, stem + ".ids.json")):
                    yield os.path.join(d, stem)

    def _vectors(self):
        n = len(self.items)
        self.E, self.has, self.own = None, np.zeros(n, bool), np.zeros(n, bool)
        for stem in self._vector_files():
            ids = _json(stem + ".ids.json")
            V = np.load(stem + ".npy", mmap_mode="r")
            if V.shape[1] != 768 or len(ids) != len(V):
                continue
            pairs = [(self.row[i], k) for k, i in enumerate(ids) if i in self.row]
            if len(pairs) < 0.5 * self.n_map:
                continue
            self.E = np.zeros((n, V.shape[1]), dtype=np.float32)
            a, b = zip(*pairs)
            self.E[list(a)] = np.asarray(V[list(b)], dtype=np.float32)
            self.has[list(a)] = True
            break
        self.own = self.has.copy()           # the rows the area's own vectors cover; the rest are made here, once
        if self.E is not None and not self.own.all():
            cached = self._feed_cache()
            for k in np.flatnonzero(~self.own):
                v = cached.get(self.items[k].get("key") or self.items[k]["id"])
                if v is not None:
                    self.E[k], self.has[k] = v, True

    def _cache_file(self):
        d = os.path.expanduser(os.environ.get("ATLAS_CACHE") or "~/.cache/discourse-atlas-mcp")
        return os.path.join(d, f"feed-{self.name.replace('/', '_')}.npz")

    def _feed_cache(self):
        p = self._cache_file()
        if not os.path.exists(p):
            return {}
        try:
            z = np.load(p)
            return dict(zip([str(k) for k in z["keys"]], z["vecs"]))
        except Exception:
            return {}

    def embed_feed(self):
        """Vectors for works that have none yet (the feed's, and any the map's vectors miss), kept for the next start."""
        want = self._feed_vectors_wanted
        if not want or self.E is None:
            return 0
        from . import embed
        for k in range(0, len(want), 2):      # two at a time, so a question never waits long for the model
            part = want[k:k + 2]
            V = embed.embed([(self.items[n]["title"] + ". " + self.items[n]["text"])[:4000] for n in part], prefix=embed.ROW)
            self.E[part] = V
            self.has[part] = True
            if k % 40 == 38:                  # kept as it goes: a session can end at any time
                self._keep_feed()
        self._place_feed()
        self._keep_feed()
        self._feed_vectors_wanted = []
        return len(want)

    def _keep_feed(self):
        keep = [int(n) for n in np.flatnonzero(self.has & ~self.own)]
        p = self._cache_file()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = f"{p}.{os.getpid()}.npz"
        np.savez(tmp, keys=np.array([self.items[n].get("key") or self.items[n]["id"] for n in keep]), vecs=self.E[keep])
        os.replace(tmp, p)

    def _map(self):
        n = len(self.items)
        self.region, self.cluster = np.full(n, -1), np.full(n, -1)
        m = _json(os.path.join(self.dir, "map.json"))
        for r in m["items"]:
            k = self.row.get(r["id"])
            if k is not None:
                self.region[k] = -1 if r.get("region") is None else r["region"]
                self.cluster[k] = -1 if r.get("cluster") is None else r["cluster"]
        self.nn = {r["id"]: r for r in m["items"] if "nn" in r}
        self.groups = {}                      # ("region"|"cluster", id) -> {name, line, code, central, phrases}
        for g in m.get("clusters") or []:
            ph = [p["key"] for p in (g.get("phrases") or [])[:8] if isinstance(p, dict)]
            self.groups[(g["level"], g["id"])] = {"name": g.get("name") or ", ".join(ph[:3]) or f"{g['level']} {g['id']}", "line": g.get("line") or "",
                                                  "code": g.get("code") or str(g["id"]), "central": g.get("central") or {}, "phrases": ph, "parent": g.get("parent")}
        for p in (os.path.join(self.dir, "export", "atlas.v1.json"), os.path.join(ROOT, "atlas-v4", "atlas.v1.json") if self.name == DEFAULT else ""):
            if p and os.path.exists(p):
                d = _json(p)
                break
        else:
            d = {}
        self.current_names = {}               # the currents someone named; three phrases in a row (the export's stand-in) are not a name
        for level, key in (("region", "regions"), ("cluster", "clusters")):
            for g in d.get(key) or []:
                at = self.groups.setdefault((level, g["id"]), {"central": {}, "phrases": [], "parent": g.get("region"), "line": "", "name": ""})
                at["code"] = str(g.get("code") or g["id"])
                at["name"] = g.get("name") or ", ".join(g.get("label") or []) or at["name"]
                at["line"] = g.get("line") or at["line"]
        for c in d.get("currents") or []:
            name, label = c.get("name") or "", ", ".join(c.get("label") or [])
            if name and name.lower() != label.lower():
                self.current_names[int(c["id"])] = (name, c.get("line") or "")
        self._place_feed()

    def _place_feed(self):
        """A feed work sits where most of its 15 nearest works on the map sit."""
        if self.E is None:
            return
        on = np.flatnonzero(self.has[:self.n_map] & (self.cluster[:self.n_map] >= 0))
        for n in range(self.n_map, len(self.items)):
            if self.has[n] and self.cluster[n] < 0 and len(on):
                near = on[np.argsort(-(self.E[on] @ self.E[n]))[:15]]
                c = collections.Counter(self.cluster[near].tolist()).most_common(1)[0][0]
                self.cluster[n] = c
                parent = self.groups.get(("cluster", c), {}).get("parent")
                self.region[n] = -1 if parent is None else parent

    def _phrases(self):
        p = os.path.join(self.dir, "item_phrases.json")
        raw = _json(p) if os.path.exists(p) else {}
        raw = raw.get("items", raw) if isinstance(raw, dict) else {}
        self.phrases = [list(raw.get(r["id"], [])) for r in self.items]
        self.display = {}
        self.phrase_type = {}
        p = os.path.join(self.dir, "phrases.json")
        if os.path.exists(p):
            for x in _json(p).get("phrases", []):
                self.display[x["key"]] = x.get("display") or x["key"]
                self.phrase_type[x["key"]] = x.get("type")

    def _currents(self):
        p = os.path.join(self.dir, "currents.json")
        self.currents = []
        for c in (_json(p).get("communities") or []) if os.path.exists(p) else []:
            if int(c["id"]) not in self.current_names:
                continue
            name, line = self.current_names[int(c["id"])]
            self.currents.append({"id": int(c["id"]), "name": name, "line": line, "core": c["core"], "phrases": set(c["phrases"]),
                                  "rows": np.array(sorted(self.row[i] for i in c["ids"] if i in self.row), dtype=int)})

    def _series(self):
        """The lines a share is counted in. One per lens; a large source with works in most months is its own line (so
        arXiv is not mixed with conference papers, which all carry their conference's month). This names a work's source in
        lists and filters; what is counted over time is in moves.py."""
        self.months = sorted({r["month"] for r in self.items[:self.n_map] if r["month"]})
        lens_of = collections.defaultdict(collections.Counter)
        src_months = collections.defaultdict(set)
        for r in self.items[:self.n_map]:
            lens_of[r["lens"]][r.get("source")] += 1
            src_months[(r["lens"], r.get("source"))].add(r["month"])
        labels = collections.defaultdict(set)
        for r in self.items[:self.n_map]:
            labels[(r["lens"], r.get("source"))].add(r.get("source_label"))
        name = lambda l, s: str(next(iter(labels[(l, s)]))) if len(labels[(l, s)]) == 1 and len(str(s)) < 6 else str(s)     # "hn" reads as Hacker News
        own = {}
        for lens, c in lens_of.items():
            if len(c) > 1:
                for s, n in c.items():
                    if n >= 1000 and len(src_months[(lens, s)]) >= 0.6 * len(self.months):
                        own[(lens, s)] = name(lens, s)
        self.series_of = []
        for r in self.items:
            s = own.get((r["lens"], r.get("source")))
            if s is None and r.get("feed"):
                s = next((v for (l, v0), v in own.items() if l == r["lens"]), None)
            only = len(lens_of[r["lens"]]) == 1
            self.series_of.append(s or (name(r["lens"], next(iter(lens_of[r["lens"]]))) if only else (f"other {r['lens']}" if any(l == r["lens"] for l, _ in own) else r["lens"])))
        self.series_arr = np.array(self.series_of)
        self.month_arr = np.array([r["month"] for r in self.items])
        self.lens_arr = np.array([r["lens"] for r in self.items])
        self.lenses = sorted(set(self.lens_arr))
        self.series = [s for s, _ in collections.Counter(self.series_of[:self.n_map]).most_common()]
        self.by_event = {}                    # filled by moves.lines: which of its lines are made of dated events
        self.sides = {}
        for key, v in (self.config.get("sides") or {}).items():
            self.sides[key] = {"label": v.get("label", key), "lenses": v.get("lenses") or []}

    # ---- search --------------------------------------------------------------------------------------------------
    def fts(self):
        with self.lock:
            if self._fts is None:
                db = sqlite3.connect(":memory:", check_same_thread=False)
                db.execute("create virtual table d using fts5(title, body, tokenize='porter unicode61 remove_diacritics 2')")
                db.executemany("insert into d(rowid, title, body) values (?,?,?)",
                               ((n + 1, r["title"], " ".join([r.get("text") or "", " ".join(r.get("speakers") or []), r.get("org") or ""])) for n, r in enumerate(self.items)))
                self._fts = db
            return self._fts

    def word_rows(self, text, limit=200):
        """Rows by words (BM25, the title counting 4 times), best first; works that hold more of the words come first."""
        ws = list(dict.fromkeys(words(text)))[:24]
        if not ws:
            return []
        q = " OR ".join('"' + w.replace('"', "") + '"' for w in ws)
        with self.lock:
            return [int(x[0]) - 1 for x in self.fts().execute("select rowid from d where d match ? order by bm25(d, 4.0, 1.0) limit ?", (q, limit))]

    def near(self, v):
        """Closeness of every work to a question vector: (cosine, cosine in spreads above its own lens's mean). The
        second is what search ranks by, so a lens written in another style is not pushed out by its style alone."""
        s = self.E @ v
        z = np.full(len(s), -9.0, dtype=np.float32)
        for l in self.lenses:
            m = (self.lens_arr == l) & self.has
            if m.sum() > 2:
                z[m] = (s[m] - s[m].mean()) / (s[m].std() + 1e-9)
        return s, z

    def place_name(self, n, level="region"):
        g = self.groups.get((level, int((self.region if level == "region" else self.cluster)[n])))
        return f"{g['name']}" if g else "not on the map yet"


_cache = {}
_cache_lock = threading.RLock()


def load(name=None):
    """The area by name, loaded once. Raises KeyError with the names that exist."""
    areas = find_areas()
    name = (name or os.environ.get("ATLAS_AREA") or DEFAULT).strip()
    if name not in areas:
        close = [a for a in areas if name.lower() in a.lower()]
        if len(close) == 1:
            name = close[0]
        else:
            raise KeyError(f"There is no built area called '{name}'. The areas are: {', '.join(areas) or 'none built yet'}.")
    with _cache_lock:
        stamp = os.path.getmtime(os.path.join(areas[name], "map.json"))
        feed = None
        if name == DEFAULT:
            feed = os.environ.get("ATLAS_FEED") or os.path.join(ROOT, "context", "state", "recent.jsonl")
            stamp = (stamp, os.path.getmtime(feed) if os.path.exists(feed) else 0)
        if name not in _cache or _cache[name][0] != stamp:     # a rebuilt area or a newer feed is read again
            _cache[name] = (stamp, Area(name, areas[name], feed=feed))
        return _cache[name][1]


def two_shares(a, A, b, B):
    """(ratio, z) of a/A now against b/B before. z is the two-proportion test, with half a count added to each."""
    if not A or not B:
        return None, 0.0
    p1, p0 = (a + .5) / (A + 1), (b + .5) / (B + 1)
    p = (a + b + 1) / (A + B + 2)
    return p1 / p0, (p1 - p0) / math.sqrt(p * (1 - p) * (1 / (A + 1) + 1 / (B + 1)))


def datetime_key(r):
    """A work's date as a number, newest largest."""
    d = re.sub(r"\D", "", str(r.get("date") or r.get("month") or ""))
    return int((d + "00000000")[:8])
