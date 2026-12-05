"""Ties a model's names to the build they were checked on (2 Dec 2026, review S11 and S10).

Every page build that shows the names (atlas/build.py, corpus/page/build.py, corpus/table/build.py,
scripts/context/context_feed.py) calls check(). It fails when:
  1. a region, cluster or current has no name, or a name has no group;
  2. a named group's members now match the members it was named on (labels/names-members.json) at Jaccard under 0.6
     (map groups: item ids; currents: phrases), the same bar the names rule uses, so a name never rides on a changed
     group after a rebuild;
  3. a line that says "Mostly <sources>" is not true: the sources it names must hold half the group's items or more;
     a line that says "mostly" but names no source in SOURCE_WORDS fails too, since its claim cannot be checked.
After a group is named or renamed and checked, stamp() writes the members it was named on:
  python3 -I scripts/corpus/names_guard.py stamp     # only right after the names were checked against this build
  python3 -I scripts/corpus/names_guard.py           # the check alone
"""
import json, os, re, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402  the area: areas/<name>/ (--area or DAP_AREA; default ai-discourse)
C = lambda *p: os.path.join(ROOT, "corpus", *p)
LABELS = paths.LABELS  # committed model and human answers (pipeline/DESIGN.md step 2)
BAR = 0.6
# words a line uses for a source, and the item sources they cover (longest first)
SOURCE_WORDS = [("ai engineer talks", {"AI Engineer talks"}), ("design talks", {"design talks"}),
                ("arxiv preprints", {"arXiv"}), ("arxiv papers", {"arXiv"}), ("venue papers", {"venue papers"}),
                ("hacker news stories", {"Hacker News"}), ("hacker news", {"Hacker News"}), ("yc companies", {"YC"}),
                ("yc startups", {"YC"}), ("yc", {"YC"}), ("podcast episodes", {"podcasts"}), ("podcasts", {"podcasts"}),
                ("talks", {"AI Engineer talks", "design talks"}), ("papers", {"arXiv", "venue papers"})]


def source(it):
    if it["lens"] == "talks":
        return "design talks" if it["source_group"] in ("Figma Config", "Hatch") else "AI Engineer talks"
    if it["lens"] == "research":
        return "arXiv" if it["source_group"] == "arXiv" else "venue papers"
    return {"news": "Hacker News", "yc": "YC", "podcasts": "podcasts"}[it["lens"]]


def groups():
    """{(level, id): (members for the Jaccard, item ids)} for every region, cluster and current of this build."""
    M = json.load(open(C("map.json")))
    out = collections.defaultdict(lambda: (set(), set()))
    by = collections.defaultdict(set)
    for m in M["items"]:
        by[("region", m["region"])].add(m["id"]); by[("cluster", m["cluster"])].add(m["id"])
    for k, ids in by.items():
        out[k] = (ids, ids)
    for c in json.load(open(C("currents.json")))["communities"]:
        out[("current", c["id"])] = (set(c["phrases"]), set(c["ids"]))
    return dict(out)


def names():
    nm = json.load(open(os.path.join(LABELS, "names-map.json"))); nc = json.load(open(os.path.join(LABELS, "names-currents.json")))
    out = {("region", int(k)): v for k, v in nm["regions"].items()}
    out.update({("cluster", int(k)): v for k, v in nm["clusters"].items()})
    out.update({("current", int(k)): v for k, v in nc["currents"].items()})
    return out


def mostly_claim(line):
    """The sources a line says the group is mostly made of, or None. "Mostly arXiv preprints and venue papers on ..."."""
    m = re.search(r"\b[Mm]ostly ((?:(?:and |or |, )?(?:%s)(?:\s|,|:|;))+)" % "|".join(re.escape(w) for w, _ in SOURCE_WORDS),
                  line.lower() + " ")
    if not m:
        return None
    s, srcs = m.group(1), set()
    for w, v in SOURCE_WORDS:
        if w in s:
            srcs |= v; s = s.replace(w, "")
    return srcs or None


MOSTLY = re.compile(r"\bmostly\b", re.I)


def judge(items, G, N, fp):
    """The guard's rules on data already loaded: items {id: item}, G groups(), N names(), fp the stamped members.
    Returns the list of problems (empty when the names fit)."""
    bad = []
    for k in sorted(set(G) ^ set(N)):
        bad.append(f"{k[0]} {k[1]}: " + ("no name" if k in G else "a name with no group"))
    for k in sorted(set(G) & set(N)):
        key = f"{k[0]} {k[1]}"
        if key not in fp:
            bad.append(f"{key}: named, but no members stamped (names_guard.py stamp)"); continue
        a, b = set(fp[key]), G[k][0]
        j = len(a & b) / max(1, len(a | b))
        if j < BAR:
            bad.append(f"{key} \"{N[k]['name']}\": members match the named group at Jaccard {j:.2f} (bar {BAR}); name it again")
        line = N[k].get("line", "")
        srcs = mostly_claim(line)
        if srcs:
            ids = G[k][1]
            share = sum(1 for i in ids if source(items[i]) in srcs) / max(1, len(ids))
            if share < 0.5:
                bad.append(f"{key} \"{N[k]['name']}\": line says mostly {sorted(srcs)}, which hold {share:.0%} of its items")
        elif MOSTLY.search(line):   # a claim the guard cannot read is a claim it cannot check
            bad.append(f"{key} \"{N[k]['name']}\": line says \"mostly\" but names no source the guard knows "
                       f"(SOURCE_WORDS): {line[:80]!r}")
    return bad


def check(strict=True):
    items = {json.loads(l)["id"]: json.loads(l) for l in open(C("items.jsonl"))}
    G, N = groups(), names()
    fp = json.load(open(os.path.join(LABELS, "names-members.json")))["groups"]
    # map-group members are positional item ids: stop if an id now names another item than the one it was checked on
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import idkeys
    idkeys.check([(i, items[i]["key"] if i in items else None) for g, v in sorted(fp.items()) if not g.startswith("current")
                  for i in v], "labels/names-members.json")
    bad = judge(items, G, N, fp)
    if bad and strict:
        sys.exit("names_guard: the names do not fit this build:\n  " + "\n  ".join(bad))
    return bad


def stamp():
    G = groups()
    json.dump({"made": "scripts/corpus/names_guard.py stamp: the members each name was checked on (map groups: item ids; "
                       "currents: phrases). Stamp only right after the names were checked against this build.",
               "groups": {f"{k[0]} {k[1]}": sorted(v[0]) for k, v in sorted(G.items())}},
              open(os.path.join(LABELS, "names-members.json"), "w"))
    print("stamped", len(G), "groups")


if __name__ == "__main__":
    if sys.argv[1:] == ["stamp"]:
        stamp()
    else:
        bad = check(strict=False)
        print("\n".join(bad) if bad else "names fit this build")
        sys.exit(1 if bad else 0)
