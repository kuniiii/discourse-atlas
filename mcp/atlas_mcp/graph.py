"""What connects to what on a map: the graph the pipeline makes (docs/GRAPH.md), asked in words.

  connections(of)        an idea or a named thing: what it is here, since when, what it goes with and the works that show
                         it; a work: what it names, and the works it cites, links to or is cited by
  connections(of, to)    how two of them connect, through which works

The file is graph.json in the area's folder, or runs/ai-discourse-graph/graph.json for the AI map; ATLAS_GRAPH
("area=file" pairs, separated by ";") names another. An area without one says so.
"""
import collections
import difflib
import heapq
import json
import math
import os
import re

import numpy as np

from . import answer as Q
from . import area as A
from . import moves as M

SHOW = 8             # connections an answer lists
SAID = {"cites": ("cites", "is cited by"), "links": ("links to", "is linked from"), "about": ("is a story about", "is the subject of"),
        "same": ("is the same work as", "is the same work as"), "next": ("comes before", "comes after")}
# a typed edge, said from the first and from the second ("part" is how a private graph may say part-of)
SAYS = {"made-by": ("made by", "It makes"), "part-of": ("part of", "Its parts"), "part": ("part of", "Its parts"), "version-of": ("a version of", "Its versions"), "kind-of": ("a kind of", "Kinds of it")}
A_KIND = {"org": "an organisation", "tool": "a tool or product", "model": "a model", "method": "a method", "dataset": "a dataset or benchmark",
          "standard": "a standard or rule", "venue": "an event", "concept": "an idea", "project": "a project"}


def path_of(a):
    for pair in (os.environ.get("ATLAS_GRAPH") or "").split(";"):
        if "=" in pair and pair.split("=", 1)[0].strip() == a.name:
            return os.path.expanduser(pair.split("=", 1)[1].strip())
    for f in (os.path.join(a.dir, "graph.json"), os.path.join(A.ROOT, "runs", a.name + "-graph", "graph.json")):
        if os.path.exists(f):
            return f
    return None


def flat(s):
    return re.sub(r"[\W_]+", " ", str(s).lower()).strip()


class Graph:
    def __init__(self, a, d):
        self.nodes, self.meta = d["nodes"], d.get("meta") or {}
        self.of = {}                                             # row -> its nodes, strongest first
        self.rows = [[] for _ in self.nodes]                     # node -> [(how far down the work's list, row)]
        for i, v in d["mentions"].items():
            n = a.row.get(i)
            if n is not None:
                self.of[n] = v
                for k, x in enumerate(v):
                    self.rows[x].append((k, n))
        for v in self.rows:
            v.sort()
        self.sets = [frozenset(n for _, n in v) for v in self.rows]
        self.why = {}                                            # (node, node) -> the work that says their typed edge
        self.edges = [[] for _ in self.nodes]                    # node -> [(other, kind, w, n, outward)]
        for e in d["edges"]:
            self.edges[e["a"]].append((e["b"], e["kind"], e["w"], e["n"], True))
            self.edges[e["b"]].append((e["a"], e["kind"], e["w"], e["n"], False))
            if e.get("why"):
                self.why[e["a"], e["b"]] = e["why"]
        self.refs = collections.defaultdict(list)                # row -> [(other row, kind, outward)]
        for x, y, kind, *_ in d["refs"]:
            if x in a.row and y in a.row:
                self.refs[a.row[x]].append((a.row[y], kind, True))
                self.refs[a.row[y]].append((a.row[x], kind, False))
        self.names = {}                                          # every way of writing a node -> the node
        for field in ("name", "key", "also"):
            for k, d1 in enumerate(self.nodes):
                for w in ([d1[field]] if isinstance(d1.get(field), str) else d1.get(field) or []):
                    for v in {flat(w), flat(w).replace(" ", "")}:
                        self.names.setdefault(v, k)
        for k, d1 in enumerate(self.nodes):
            self.names.setdefault(d1["id"], k)

    def find(self, what):
        s = flat(what)
        for v in (str(what).strip(), s, s.replace(" ", ""), re.sub(r"s$", "", s), re.sub(r"ies$", "y", s), s + "s"):
            if v in self.names:
                return self.names[v]
        return None

    def like(self, what, n=6):
        """Nodes with a name close to these words."""
        s = flat(what)
        ws = set(s.split())
        hit = sorted((k for k, d in enumerate(self.nodes) if ws & set(flat(d["name"]).split())), key=lambda k: (-len(ws & set(flat(self.nodes[k]["name"]).split())), -self.nodes[k]["n"]))
        near = [self.names[w] for w in difflib.get_close_matches(s, [w for w in self.names if ":" not in w], n=4, cutoff=.8)] if s else []
        return list(dict.fromkeys(near + hit))[:n]

    def shared(self, x, y, n=3):
        """The works that name both, those that name both most first."""
        rank = [dict((r, k) for k, r in self.rows[z]) for z in (x, y)]
        return sorted(self.sets[x] & self.sets[y], key=lambda r: (rank[0][r] + rank[1][r], r))[:n]

    def name(self, k):
        return self.nodes[k]["name"]


_kept = {}


def load(a):
    """The area's graph, read again when its file or the area is new. Asks for nothing when there is none."""
    f = path_of(a)
    if not f or not os.path.exists(f):
        raise Q.Ask(f"{a.title} has no graph yet (make graph AREA={a.name}); search and place still work.")
    stamp = (f, os.path.getmtime(f), id(a))
    if _kept.get(a.name, (None,))[0] != stamp:
        with open(f) as fh:
            _kept[a.name] = (stamp, Graph(a, json.load(fh)))
    return _kept[a.name][1]


def resolve(a, g, what):
    """("node", k) or ("work", row) for what somebody typed."""
    Q.asked(what, "Say what: an idea, a named thing (a company, tool, model, method) or a work by its id, link or title.")
    s = str(what).strip().strip("[]\"")
    if s in a.row:
        return "work", a.row[s]
    k = g.find(s)
    if k is not None:
        return "node", k
    try:
        n = Q.find_work(a, s)
        if a.items[n]["title"].lower() == s.lower() or s.startswith("http") or ":" in s or len(s) > 25:
            return "work", n
    except Q.Ask:
        pass
    like = g.like(s)
    raise Q.Ask(f"Nothing on {a.title} is called \"{Q.clean(s, 60)}\" (an idea or thing needs {min((d['n'] for d in g.nodes), default=3)} works or more to be in the graph). "
                + (f"Near by name: {', '.join(g.name(x) for x in like)}. " if like else "") + "For anything else use search.")


def proof(a, g, rows, n=1):
    return "; ".join(f"[{a.items[r]['id']}] {Q.clean(a.items[r]['title'], 90)}" for r in rows[:n])


def first_seen(a, rows):
    ms = sorted(a.items[r]["month"] for r in rows if a.items[r]["month"])
    return Q.month(ms[0]) if ms else "no date"


def connections(of, to=None, area=None):
    a = Q.get(area)
    g = load(a)
    kind, x = resolve(a, g, of)
    if to:
        kind2, y = resolve(a, g, to)
        return between(a, g, (kind, x), (kind2, y))
    return of_node(a, g, x) if kind == "node" else of_work(a, g, x)


def of_node(a, g, k):
    d, rows = g.nodes[k], [r for _, r in g.rows[k]]
    by = collections.Counter(a.series_of[r] for r in rows)
    also = [w for w in d.get("also") or [] if flat(w) != flat(d["name"])][:4]
    shown = lambda x, y: f" [{g.why[x, y]}]" if (x, y) in g.why else ""
    up = [f"{SAYS[kd][0]} {g.name(o)}{shown(k, o)}" for o, kd, _, _, outward in g.edges[k] if outward and kd in SAYS]
    out = [f"{d['name']}: {A_KIND.get(d['kind'], d['kind'])} on {a.title}" + "".join(f", {x}" for x in up) + "." + (f" Also written {', '.join(also)}." if also else "")]
    out.append(f"{d['n']:,} works {'are about' if d['kind'] == 'concept' else 'name'} it, the first in {first_seen(a, rows)}: " + ", ".join(f"{s} {n}" for s, n in by.most_common(6)) + ".")
    if M.cannot(a):
        pass                                    # place and currents say why; here the first month is enough
    else:
        ts = [t for t in M.moves(a, Q.member_mask(a, rows)) if t.n + t.b >= 12]
        if ts:
            out.append("Movement (last three months against all before, inside one source): " + "; ".join(M.move_words(a, t) for t in ts[:3]) + ".")
    goes = [(o, w, n) for o, kd, w, n, _ in g.edges[k] if kd == "together"]
    goes.sort(key=lambda x: (-x[1] - .03 * math.log(x[2]), x[0]))
    if goes:
        out.append("Goes with (in the same works more than chance gives; each with a work that shows it):")
        for o, w, n in goes[:SHOW]:
            e = g.nodes[o]
            out.append(f"- {e['name']}" + (f" ({e['kind']})" if e["kind"] != "concept" else "") + f", {n} works: {proof(a, g, g.shared(k, o, 1))}")
        if len(goes) > SHOW:
            out.append("  and: " + ", ".join(g.name(o) for o, _, _ in goes[SHOW:SHOW + 10]) + ".")
    else:
        out.append("It goes with nothing more than chance would give.")
    for kd, (_, label) in SAYS.items():
        v = sorted(((g.nodes[o]["n"], g.name(o), shown(o, k)) for o, kd2, _, _, outward in g.edges[k] if kd2 == kd and not outward), reverse=True)
        if v:
            out.append(f"{label}: " + ", ".join(f"{n}{w}" for _, n, w in v[:8]) + ("." if len(v) <= 8 else f" and {len(v) - 8} more."))
    out.append("The works most about it, the newest first:" if rows else "")
    best = Q.twin_fold(a, sorted(rows[:max(8, len(rows) // 10)], key=lambda r: -A.datetime_key(a.items[r])))
    out += [Q.line(a, r, sit=False) for r in best[:4]]
    return "\n".join(x for x in out if x)


def of_work(a, g, r):
    out = [Q.line(a, r, sit=False)]
    nodes = g.of.get(r, [])
    things = [g.nodes[k] for k in nodes if g.nodes[k]["kind"] != "concept"]
    ideas = [g.nodes[k] for k in nodes if g.nodes[k]["kind"] == "concept"]
    if things:
        out.append("Names: " + ", ".join(f"{d['name']} ({d['kind']})" for d in things[:10]) + ".")
    if ideas:
        out.append("Ideas: " + ", ".join(d["name"] for d in ideas[:10]) + ".")
    by = collections.defaultdict(list)
    for o, kind, outward in g.refs.get(r, []):
        by[SAID.get(kind, (kind, kind))[0 if outward else 1]].append(o)
    for say in sorted(by, key=lambda s: ("same" not in s, s)):
        v = sorted(by[say], key=lambda o: -len(g.refs.get(o, [])))
        out.append(f"It {say} {len(v)} work{'s' if len(v) > 1 else ''} on this map:")
        out += [Q.line(a, o, sit=False) for o in v[:5]]
    if not by:
        out.append("No work on this map cites or links to it, and it to none.")
    # works that share its rarer things, which nearness alone would not put first
    score, why = collections.Counter(), collections.defaultdict(list)
    for k in nodes[:15]:
        if 2 <= g.nodes[k]["n"] <= 60:
            for x in g.sets[k]:
                if x != r:
                    score[x] += 1 / math.log(2 + g.nodes[k]["n"])
                    why[x].append(g.name(k))
    near = set()
    if a.E is not None and a.has[r]:
        near = set(np.argsort(-a.near(a.E[r])[1])[:12].tolist())
    skip = {o for o, _, _ in g.refs.get(r, [])} | near
    pick = [x for x, _ in score.most_common(60) if x not in skip and len(why[x]) >= 2]
    pick = [x for x in Q.twin_fold(a, [r] + pick) if x != r][:4]
    if pick:
        out.append("Shares rare things with (and not among the works nearest in meaning):")
        out += [Q.line(a, x, sit=False, extra="both: " + ", ".join(why[x][:4])) for x in pick]
    return "\n".join(out)


# ---- how two connect ---------------------------------------------------------------------------------------------
TOP, STEPS = 10, 3   # a step between a work and one of its strongest ten; a chain longer than three steps proves nothing


def way(a, g, start, end, without=()):
    """The cheapest chain of at most STEPS steps from start to end over mentions, edges and references, as [(kind, which),
    ...], or None. A node that many works name is a dear step: a path through "AI" says nothing."""
    N = max(2, len(a.items))
    common = lambda x: math.log(1 + g.nodes[x]["n"]) / math.log(N)

    def steps(p):
        kind, x = p
        if kind == "node":
            for o, kd, w, n, _ in g.edges[x]:
                yield ("node", o), (2.2 - w if kd == "together" else 1.4) + common(o)
            for k, r in g.rows[x]:
                if k < TOP:
                    yield ("work", r), 1.1 + common(x) + k * .05
        else:
            for o, kd, _ in g.refs.get(x, []):
                yield ("work", o), .2 if kd == "same" else 1.0
            for k, o in enumerate(g.of.get(x, [])[:TOP]):
                yield ("node", o), 1.1 + common(o) + k * .05
    best, came, heap = {(start, 0): 0.0}, {}, [(0.0, start, 0)]
    while heap:
        c, p, n = heapq.heappop(heap)
        if c > best.get((p, n), 1e9):
            continue
        if p == end:
            chain = [p]
            while n:
                p, n = came[(p, n)], n - 1
                chain.append(p)
            return chain[::-1]
        if n == STEPS:
            continue
        for q, d in steps(p):
            if q not in without and c + d < min(best.get((q, m), 1e9) for m in range(n + 2)):
                best[(q, n + 1)], came[(q, n + 1)] = c + d, p
                heapq.heappush(heap, (c + d, q, n + 1))
    return None


def step_words(a, g, p, q):
    """One step of a chain, with what shows it."""
    say = lambda p: f"\"{Q.clean(a.items[p[1]]['title'], 90)}\" [{a.items[p[1]]['id']}]" if p[0] == "work" else g.name(p[1])
    if p[0] == q[0] == "node":
        e = next(e for e in sorted(g.edges[p[1]], key=lambda e: e[1] == "together") if e[0] == q[1])
        if e[1] in SAYS:
            x, y = (p, q) if e[4] else (q, p)
            why = g.why.get((x[1], y[1]))
            return f"{say(x)} is {SAYS[e[1]][0]} {say(y)}" + (f": {proof(a, g, [a.row[why]])}" if why in a.row else "")
        return f"{say(p)} and {say(q)} go together in {e[3]} works: {proof(a, g, g.shared(p[1], q[1], 2), 2)}"
    if p[0] == q[0] == "work":
        o, kind, out = next(x for x in g.refs[p[1]] if x[0] == q[1])
        return f"{say(p)} {SAID.get(kind, (kind, kind))[0 if out else 1]} {say(q)}"
    w, n = (p, q) if p[0] == "work" else (q, p)
    return f"{say(w)} {'names' if g.nodes[n[1]]['kind'] != 'concept' else 'is about'} {say(n)}"


def between(a, g, p, q):
    if p == q:
        raise Q.Ask("Both names are the same thing here.")
    say = lambda p: f"\"{Q.clean(a.items[p[1]]['title'], 80)}\"" if p[0] == "work" else g.name(p[1])
    out = [f"{say(p)} and {say(q)} on {a.title}:"]
    if p[0] == q[0] == "node":
        both = g.sets[p[1]] & g.sets[q[1]]
        x, y, N = g.nodes[p[1]]["n"], g.nodes[q[1]]["n"], max(1, len(g.of))
        if both:
            e = next((e for e in g.edges[p[1]] if e[0] == q[1]), None)
            chance = x * y / N
            out.append(f"{len(both)} works name both; {chance:.0f} would by chance ({x:,} and {y:,} of {N:,} works)." + ("" if e else " That is not enough to call it a connection." if len(both) < 2 * chance else ""))
            out += [Q.line(a, r, sit=False) for r in g.shared(p[1], q[1], 4)]
        else:
            out.append(f"No work names both ({x:,} and {y:,} of {N:,} works).")
    direct = p[0] == q[0] == "node" and g.sets[p[1]] & g.sets[q[1]]
    without, seen = {("work", r) for r in direct or ()}, []      # those are said above
    for _ in range(2):
        w = way(a, g, p, q, without)
        if not w:
            break
        inner = w[1:-1]
        if not inner and (p[0], q[0]) == ("node", "node") and seen == []:
            seen.append(w)
            out.append("They are joined: " + step_words(a, g, p, q) + ".")
            break
        seen.append(w)
        out.append((f"Through {', '.join(say(i) for i in inner)}:" if inner else "Directly:"))
        out += ["- " + step_words(a, g, u, v) for u, v in zip(w, w[1:])]
        if not inner:
            break
        without |= set(inner)
    if not seen and not direct:
        out.append("Nothing short connects them: no shared work, idea or reference within a few steps. Say so; do not guess.")
    return "\n".join(out)


def register(server, tool, Area):
    """The graph's one tool, on any server (`tool` is server.tool's wrapper)."""
    from typing import Annotated
    from pydantic import Field

    def graph(of: Annotated[str, Field(description="An idea, a named thing (company, tool, model, method, dataset, standard), or a work by id, link or title.")],
              to: Annotated[str | None, Field(description="A second one: how the two connect, through which works.")] = None, area: Area = None) -> str:
        """What a thing, an idea or a work connects to on the map, with a work that shows each: what it goes with, parts and kinds, who cites or links to it, since when. With `to`: how two connect."""
        return connections(of, to, area)
    tool(server, graph, "connections", "What connects to what")
