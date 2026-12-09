"""The words and the shape an area gives the map page, from its area.yaml (docs/AREAS-PAGE.md has the keys).

page_area(cfg, D) returns what the page reads as `meta.page`: the title and the opening line, the two sides it compares
(or none), what one item of each lens is called and what its count counts. D is the area's atlas.v1.json (its lenses,
streams, series, how many items have a link). atlas-v3/build.py writes it into the data, build_area.py again from the
area.yaml of the day. The AI discourse area does not come this way: its own is atlas-v4/area.json, in the same shape.
"""
VERB = {"points": "upvoted", "upvotes": "upvoted", "views": "viewed", "plays": "played", "citations": "cited", "stars": "starred",
        "comments": "commented", "reads": "read", "likes": "liked"}
# what one item of a lens is called when area.yaml does not say
LENS = {"talks": ("Talks", "talk", "talks"), "research": ("Papers", "paper", "papers"), "papers": ("Papers", "paper", "papers"),
        "news": ("News", "story", "stories"), "stories": ("Stories", "story", "stories"), "podcasts": ("Podcasts", "episode", "episodes"),
        "companies": ("Companies", "company", "companies"), "docs": ("Documents", "document", "documents")}


def cap(s):
    return s[:1].upper() + s[1:]


def mid(name):
    """A name inside a sentence: "Researchers" to "researchers"; a name with another capital in it stays ("AI builders")."""
    return name[:1].lower() + name[1:] if name[1:] == name[1:].lower() else name


def single(word):
    if word.endswith("ies"):
        return word[:-3] + "y"
    return word[:-1] if word.endswith("s") and not word.endswith("ss") else word


def article(word):
    return "an" if word[:1].lower() in "aeiou" else "a"


def and_list(xs, word="and"):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + f" {word} " + xs[-1]


def two_sides(cfg, D):
    """The area's two sides as [(key, spec), (key, spec)], or [] where it compares nothing: no `sides`, one side, a lens
    that is on neither side or on both, or a side with no item."""
    sides, lenses = list((cfg.get("sides") or {}).items()), D["lenses"]
    n = dict(zip(lenses, D["lens_n"]))
    if len(sides) != 2:
        return []
    held = [l for _, s in sides for l in s.get("lenses") or []]
    if sorted(held) != sorted(lenses):
        print(f"page: the two sides do not hold every lens once ({held} of {lenses}): the page compares no sides")
        return []
    if any(not sum(n[l] for l in s["lenses"]) for _, s in sides):
        return []
    return sides


def page_area(cfg, D):
    w = (cfg.get("page") or {}).get("words") or {}
    unknown = set(w) - {"title", "heading", "opening", "description", "item", "lenses", "sides", "by", "about", "made_by"}
    if unknown:
        print(f"page.words: {', '.join(sorted(unknown))} is not a key the page knows (docs/AREAS-PAGE.md)")
    lenses, streams = D["lenses"], D["streams"]
    title = str(w.get("title") or cfg.get("title") or cfg.get("area") or "Atlas")
    one, many = w.get("item") or ["work", "works"]
    sides = two_sides(cfg, D)
    side_of = {l: k for k, (_, s) in enumerate(sides) for l in s["lenses"]}

    def lens(l):
        s = (w.get("lenses") or {}).get(l) or {}
        head, o, m = LENS.get(l) or (cap(l), single(l), l)
        o = str(s.get("one") or (single(s["many"]) if s.get("many") else o))
        m = str(s.get("many") or (o + "s" if s.get("one") and o != single(m) else m))
        return {"head": str(s.get("head") or (cap(s["many"]) if s.get("many") else head)), "one": o, "many": m, "a": s.get("a") or article(o),
                "count": s.get("count"), "verb": s.get("verb"), "rank": s.get("rank", True), "release_news": s.get("release_news")}
    L = {l: lens(l) for l in lenses}
    series_n = [sum(1 for x in D["series"] if x["stream"] == j) for j in range(len(streams))]
    # titles that only announce a release are passed over as the work of a rising place: on for Hacker News
    release = {s.get("lens") for s in cfg.get("sources") or [] if "hn" in str(s.get("kind") or "") or s.get("label") == "Hacker News"}
    out_streams = []
    for j, k in enumerate(streams):
        x = L[k]
        s = {"key": k, "kind": lenses.index(k), "name": x["head"], "one": x["one"], "a": x["a"], "many": x["many"], "short": x["many"]}
        if k in release if x["release_news"] is None else x["release_news"]:
            s["release_news"] = True
        if x["count"]:
            c = str(x["count"])
            s["count"] = {"many": c, "one": single(c), "verb": x["verb"] or VERB.get(c, "counted"), "rank": "series" if x["rank"] else "",
                          "of": x["many"] if series_n[j] < 2 else x["many"] + " in {series}", "why": "{count}" if not x["rank"] else "{count} on Hacker News" if k in release and series_n[j] < 2 else "{count}, {group}", **({"round": True} if c == "views" else {})}
        out_streams.append(s)
    used = [j for j in range(len(streams)) if series_n[j]]
    counted = [out_streams[j] for j in used if out_streams[j].get("count")]
    uncounted = [out_streams[j] for j in used if not out_streams[j].get("count")]
    rank = "; ".join([f"{s['many']} by {s['count']['many']} within their own source" for s in counted] + ([and_list([s["many"] for s in uncounted]) + " newest first"] if counted and uncounted else []))
    I = D["items"]
    prefix = D["url_prefixes"]
    links = sum(1 for p, u in zip(I["p"], I["u"]) if prefix[p] + u)
    how = f"Each dot is one {one}" + (" and links to its source." if links == len(I["u"]) else ", with a link to its source where it has one." if links else ".")
    kinds_one = list(dict.fromkeys(f"{out_streams[j]['a']} {out_streams[j]['one']}" for j in used))
    sw = []
    for key, s in sides:
        ws = (w.get("sides") or {}).get(key) or {}
        name = str(ws.get("name") or s.get("label") or cap(key))
        sw.append({"key": key, "name": name, "words": mid(name), "what": str(ws.get("what") or ", ".join(mid(L[l]["head"]) for l in s["lenses"])), "title": None})
        sw[-1]["title"] = f"{name}: {and_list([L[l]['many'] for l in s['lenses']])}"
    nsrc = len([s for s in cfg.get("sources") or [] if s.get("topic_filter") != "drop"]) or len(D["sources"])
    ngrams = (cfg.get("phrases") or {}).get("kind") != "noun_phrases"
    A, B = [s["name"] for s in sw] or ("", "")
    return {
        "name": str(cfg.get("area") or ""), "title": title,
        "heading": [str(x) for x in w["heading"]] if isinstance(w.get("heading"), list) else [str(w.get("heading") or title)],
        "opening": str(w.get("opening") or ("{works} " + many + ", on one map.")),
        "description": str(w.get("description") or ("A map of {works} " + many + " from {from} to {to}.")),
        "how": how + f" {cap(many)} with similar text sit close together.",
        "item": [str(one), str(many)], "by": str(w.get("by") or "from"),
        "lean": "More from {side} than usual here: {a} of these " + many + ", against {b} on the whole map.",
        "lean_same": "{Side}: about the same share here as on the whole map ({a} against {b}).",
        "sides": sw, "sides_order": [0, 1] if sw else [],
        "kinds": [{"key": l, "name": L[l]["head"], "many": L[l]["many"], "side": side_of.get(l, 0)} for l in lenses],
        "kinds_order": sorted(range(len(lenses)), key=lambda k: (side_of.get(lenses[k], 0), k)),
        "streams": out_streams, "count_groups": None, "group_prefix": [],
        "presets": [{"key": "kind-" + l, "name": L[l]["head"], "words": L[l]["many"], "kind": k} for k, l in enumerate(lenses)] if len(lenses) > 1 else [],
        "sorted": ("most " + and_list(list(dict.fromkeys(s["count"]["verb"] for s in counted)), "or") if counted else "newest") + " first",
        "rank_note": cap(rank or "newest first") + ".",
        "findings": {"meet": f"Where {mid(A)} and {mid(B)} meet", "first": f"Mostly {mid(A)}", "second": f"Mostly {mid(B)}",
                     "line": "Places where " + mid(A) + " are {a} to {b} of the " + many + "."} if sw else None,
        "about": {"dot": f" is one {one}" + ("" if kinds_one == [f"{article(one)} {one}"] else ": " + and_list(kinds_one, "or")) + ". Near means similar text.",
                  "sources": f"{nsrc} source{'' if nsrc == 1 else 's'}", "read": f" each {one}’s {'title' if (cfg.get('text') or {}).get('fields') == ['title'] else 'text'} and turn it into a vector with ",
                  "phrases": (": runs of one to three words" if ngrams else ": short noun phrases") + f" that several {many} share, each set where its {many} crowd.",
                  "text": str(w["about"]) if w.get("about") else None},
        "maker": False, "made_by": str(w.get("made_by") or ""),
    }
