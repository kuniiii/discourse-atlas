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


def on(v):
    """A switch of area.yaml that is turned on (YAML reads a bare `on` as true)."""
    return v is True or str(v).strip().lower() in ("on", "yes", "true")


def off(v):
    """A switch of area.yaml that is turned off (YAML reads a bare `off` as false)."""
    return v is False or str(v).strip().lower() in ("off", "no", "false")


def sample_phrase(D):
    """The phrase the map's key shows as an example: one of the area's own with the most works around it, short enough
    for the key."""
    shown = [D["vocab"][t[0]][1] or D["vocab"][t[0]][0] for t in sorted(D.get("terms") or [], key=lambda t: (t[7], -t[3]))]
    return next((x for x in shown if len(x) <= 14), None) or (shown[0] if shown else None)


def side_what(name, kinds):
    """The few words beside a side's count: its kinds, a kind named as the side itself by its items alone ("Hacker News",
    4,696 "stories")."""
    out = []
    for k in kinds:
        w = k["head"]
        if w.lower() == name.lower():
            w = k["many"][len(w):].strip() if k["many"].lower().startswith(w.lower()) else k["many"]
        if w:
            out.append(mid(w))
    return ", ".join(out)


def all_stories(hn):
    """Whether (nearly) every Hacker News story is placed by its text and comments: text.hn_text is true, or the counts
    build_area.py makes of them."""
    return hn is True or hn["with"] >= .9 * hn["of"]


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
    unknown = set(w) - {"title", "heading", "opening", "description", "item", "lenses", "sides", "by", "about", "sources", "method", "sample", "made_by"}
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
        sw.append({"key": key, "name": name, "words": mid(name), "what": str(ws.get("what") or side_what(name, [L[l] for l in s["lenses"]])), "title": None})
        sw[-1]["title"] = f"{name}: {and_list([L[l]['many'] for l in s['lenses']])}"
    nsrc = len([s for s in cfg.get("sources") or [] if s.get("topic_filter") != "drop"]) or len(D["sources"])
    ngrams = (cfg.get("phrases") or {}).get("kind") != "noun_phrases"
    A, B = [s["name"] for s in sw] or ("", "")
    text = cfg.get("text") or {}
    read = "title" if text.get("fields") == ["title"] else "text"
    hn = text.get("hn_text")
    if hn and all_stories(hn):
        read += " and first comments" if read == "text" else ", text and first comments"
    elif hn:
        read += f" (for {hn['with']:,} of the {hn['of']:,} Hacker News stories also the text and first comments)"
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
                  "sources": str(w.get("sources") or f"{nsrc} source{'' if nsrc == 1 else 's'}"),
                  "read": f" each {one}’s {read} and turn {'them' if hn or ' and ' in read else 'it'} into a vector with ",
                  "phrases": (": runs of one to three words" if ngrams else ": short noun phrases") + f" that several {many} share, each set where its {many} crowd.",
                  "text": str(w["about"]) if w.get("about") else None},
        "sample": str(w.get("sample") or sample_phrase(D) or "phrase"),
        "rising": not off((cfg.get("page") or {}).get("rising")),   # the places rising in the last months: page.rising: off leaves them out
        "strong": 0.8,   # a pick is "new and strong" in the top fifth of its kind (the AI discourse area: the top half)
        "maker": False, "made_by": str(w.get("made_by") or ""),
    }
