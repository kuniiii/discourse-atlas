"""Build research/hn-bar/evidence.json from the raw HN data fetched through polite (Algolia HN Search API and the
HN Firebase API). Every quote is checked to be a verbatim substring of the comment text on disk.

  python3 research/hn-bar/scripts/build_evidence.py
"""
import os, sys, json, html, re
sys.path.insert(0, os.path.expanduser("~/dotclaude/skills/polite-fetch/scripts"))
import polite

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(HERE, "raw")
AG = "canon-atlas/0.4 (hn bar research)"

# Stories: close kin of the atlas (maps, atlases and data explorations of discourse, papers, HN), plus anti-slop
# signals and sub-150 near misses. kind: kin | near-miss | slop-signal | data-source
STORIES = {
    "40307519": "kin", "41069527": "kin", "31357314": "kin", "42426284": "kin", "35931402": "kin", "40817852": "kin",
    "10622437": "kin", "41473518": "kin", "46567400": "kin", "48673671": "kin", "24351073": "kin", "46512881": "kin",
    "45071722": "kin", "17470037": "kin", "2671733": "kin", "28288760": "kin", "4664005": "kin", "43000529": "kin",
    "50121179": "kin", "48947825": "kin", "39788322": "kin", "22328516": "kin", "17817627": "kin", "42897120": "kin",
    "42686457": "kin", "46442245": "kin", "40455478": "kin", "42507116": "kin", "48205699": "kin", "20048752": "kin",
    "48819608": "kin", "46720395": "kin",
    "46435308": "data-source", "47378781": "data-source", "46081053": "data-source",
    "49844497": "near-miss", "42511663": "near-miss", "31693314": "near-miss", "23166442": "near-miss",
    "47340079": "slop-signal", "45722069": "slop-signal", "49167113": "slop-signal", "48219992": "slop-signal",
    "48886741": "slop-signal",
}
READ = ["40307519", "41069527", "49844497", "31357314", "42426284", "35931402", "10622437", "41473518", "46567400",
        "43000529", "50121179", "46512881", "48673671", "48947825", "42511663", "39788322", "31693314"]

# Coded quotes: (comment id, code, stance, verbatim substring)
QUOTES = [
    (49853282, "first-10s", "attack", "I thought it's a collection of maps (what an atlas is). Instead it's a list, 9 items per page, 23 pages - it's an index."),
    (49853282, "first-10s", "attack", "A map lets you see the full picture in a glance."),
    (42523437, "first-10s", "attack", "Looks nice, but I'm lost. What do the colors represent? What do the axes #s represent?"),
    (10623244, "axes", "request", "But what does (x,y) position mean? If two papers are close on the map are they also close in some other aspect?"),
    (42516102, "axes", "attack", "There's no need to include an X & Y axis, labels and gridlines if they all have no meaning."),
    (41491096, "finding", "attack", "what are the clustering shapes telling us?"),
    (46570547, "finding", "attack", "What meaningful connections did it uncover?"),
    (46570547, "llm-output", "attack", "Feeding a dataset into an LLM and getting it to output something is rather trivial. How is this particular output insightful or helpful?"),
    (49852594, "find-yourself", "request", "I'd like to be able to search if any of my content made the list."),
    (42429842, "find-yourself", "praise", "Very fun to be able to find my own project there"),
    (49852620, "interaction", "request", "please add scroll to zoom!"),
    (35933502, "method", "request", "how exactly did you name and cluster these things?"),
    (42430255, "openness-code", "attack", "Using what inputs? The repo seems to have only the frontend code."),
    (10622740, "openness-code", "request", "Is the codebase open-source?"),
    (40308147, "openness-data", "request", "there should be a monthly or weekly updates zip file or torrent with this data, which hackers can just download"),
    (43005408, "openness-data", "attack", "Only the metadata (i.e., LLM-generated task names and interaction classifications) have been made available."),
    (41499015, "stability", "admission", "There is no interpretation of the overall shapes or the global structure, those are more a result of a particular UMAP run than inherent in the data."),
    (39788951, "stability", "attack", "The continuum may rather be a function of the projection, chosen similarity metric and so on."),
    (39788951, "writeup", "praise", "the way you've documented this project is remarkable"),
    (39788673, "writeup", "praise", "Really nice writeup, I appreciate the work you've put into that in both the descriptive analysis of the data and the technical breakdown of the process."),
    (42427028, "honest-limits", "praise", "I think this is nice because it doesn’t overclaim. It’s just a view, not a thesis."),
    (49854448, "classifier-errors", "attack", "Your classifier thinks Sun (the company) is actually Sun (the star)"),
    (43002967, "classifier-errors", "attack", "I'm also very wary of their analysis method, given classifiers-gonna-classify."),
    (46570568, "llm-labels", "attack", "It kinda seems like the AI found a bunch of loosely related things and mislabeled the group."),
    (42426703, "llm-labels", "attack", "In many cases the names are not that clear, so one has to zoom in to understand what they represent."),
    (46514302, "constants", "attack", "OP's classifiers make two assumptions that I'd bet strongly influence the result"),
    (50122012, "constants", "attack", "I think “covered well” is being used here as a synonym for “covered at all”."),
    (48674995, "normalise", "request", "One useful feature would be to normalize by total so that I can see changes in something as opposed to just total site growth."),
    (43003108, "normalise", "attack", "and of course they crucially but understandably left off the denominator."),
    (43001696, "selection", "attack", "I wonder if that reflects a kind of selection bias."),
    (31698144, "selection", "attack", "Top voted tends to mostly be a function of early posting."),
    (50124003, "spot-check", "attack", "Under computer programmers there is \"Develop Websites\" at 0. Apparently AI cannot write web sites."),
    (48952585, "slop", "attack", "The prose is, of course, LLM-generated."),
    (48951088, "slop", "attack", "It's an LLM's idea of a CTO presentation. I'm overwhelmed by charts, only slightly connected to the text around them."),
    (46569769, "slop", "attack", "It’s interesting how many of the descriptions have a distinct LLM-style voice."),
    (46572820, "slop", "attack", "The website design and content are much nicer than the \"ideas\" here. Just standard LLM slop once if you actually have read some of these books."),
    (31694976, "disclosure", "attack", "The conflict of interest here concerns me."),
    (40315346, "title", "attack", "These are self promotional titles. The subject of each is \"I\""),
    (48674588, "hug-of-death", "attack", "/api/hn -> 504 An error occurred with your deployment FUNCTION_INVOCATION_TIMEOUT"),
    (41491096, "performance", "attack", "I can't keep the site open for more than 30-40 seconds before it crashes."),
    (41493071, "performance", "attack", "CPU fan almost launched off the troposphere about 30 seconds in."),
    (42429231, "performance", "praise", "Very well done, loads quickly and is usable even from mobile."),
    (39789149, "mobile", "admission", "Seeing as 59% of my readers are on mobile, I thought it'd be better to have a static image rather than an interactive map which would be pretty unusable on a phone."),
    (42512782, "mobile", "attack", "Filters are unreadable on mobile."),
    (40312573, "mobile", "attack", "on my iOS phone, once you select a dot on the map, there is no way to unselect it."),
    (41079536, "privacy", "attack", "I don't like the fact that I'm being analysed without my consent and put on public display."),
    (46575783, "rights", "request", "Where did you get the books from?"),
]

def clean(t):
    t = re.sub(r"<p>", "\n", t or ""); t = re.sub(r"<[^>]+>", "", t); return html.unescape(t).strip()

def main():
    stories = []
    for sid, kind in STORIES.items():
        d = polite.get_json(f"https://hn.algolia.com/api/v1/search?tags=story,story_{sid}", agent=AG, cache=os.path.join(RAW, "cache"))
        h = d["hits"][0]
        stories.append({"id": int(sid), "kind": kind, "title": h["title"], "url": h.get("url"), "points": h["points"],
                        "comments": h.get("num_comments"), "date": h["created_at"][:10],
                        "hn": f"https://news.ycombinator.com/item?id={sid}", "threads_read": sid in READ})
    stories.sort(key=lambda s: (s["kind"], -s["points"]))
    comments = {}
    for sid in READ:
        t = json.load(open(os.path.join(RAW, "threads", f"{sid}.json")))
        for c in t["comments"]:
            comments[c["id"]] = (int(sid), c, t)
    quotes = []
    for cid, code, stance, q in QUOTES:
        sid, c, t = comments[cid]
        assert q in c["text"], f"quote not verbatim: {cid}: {q[:50]}"
        quotes.append({"comment": cid, "story": sid, "story_title": t["title"], "story_points": t["points"], "code": code,
                       "stance": stance, "quote": q, "author": c["author"], "depth": c["depth"], "replies": c["n_replies"],
                       "link": f"https://news.ycombinator.com/item?id={cid}"})
    # how often each code appears among all comments of the read threads (keyword proxy, for scale only)
    base = json.load(open(os.path.join(RAW, "showhn-2026.json")))
    tot = sum(m["show_hn_all"] for m in base["months"]); g150 = sum(m["ge150"] for m in base["months"]); g100 = sum(m["ge100"] for m in base["months"])
    import datetime as dt, collections
    hr = collections.Counter(); wd = collections.Counter()
    for r in base["ge100"]:
        if r["points"] >= 150:
            d = dt.datetime.fromtimestamp(r["t"], dt.timezone.utc); hr[d.hour] += 1; wd[d.strftime("%a")] += 1
    out = {
        "made": "2026-12-02",
        "how": "Algolia HN Search API (hn.algolia.com/api/v1, search, search_by_date, items) and the HN Firebase API (rank order of top-level comments), all through polite with agent 'canon-atlas/0.4 (hn bar research)'. Raw responses in raw/cache, threads in raw/threads. Quotes are verbatim and checked against the stored comment text.",
        "guidelines": [
            {"url": "https://news.ycombinator.com/showhn.html", "quote": "Show HN is for something you've made that other people can play with."},
            {"url": "https://news.ycombinator.com/showhn.html", "quote": "The project should be non-trivial. Don't post quickly-generated one-offs; anybody can do that now. Share something that is deeply personal and interesting to you. Explain how and why."},
            {"url": "https://news.ycombinator.com/showhn.html", "quote": "Please make it easy for users to try your thing out, ideally without barriers such as signups or emails."},
            {"url": "https://news.ycombinator.com/showhn.html", "quote": "The project must be something you've worked on personally and which you're around to discuss."},
            {"url": "https://news.ycombinator.com/newsguidelines.html", "quote": "Please don't put generated text in HN posts."},
            {"url": "https://news.ycombinator.com/newsguidelines.html", "quote": "Don't post generated text or AI-edited text. HN is for conversation between humans."},
            {"url": "https://news.ycombinator.com/newsguidelines.html", "quote": "If the title contains a gratuitous number or number + adjective, we'd appreciate it if you'd crop it."},
            {"url": "https://news.ycombinator.com/newsguidelines.html", "quote": "Please don't do things to make titles stand out, like using uppercase or exclamation points, or saying how great an article is."},
        ],
        "show_hn_2026": {"months": base["months"], "total": tot, "ge100": g100, "ge150": g150,
                         "share_ge150_pct": round(100 * g150 / tot, 2),
                         "ge150_by_utc_hour": {str(h): hr[h] for h in range(24)},
                         "ge150_by_weekday_utc": dict(wd.most_common()),
                         "note": "Counts of Show HN posts with 150+ points by posting hour; not a success rate per hour (the denominator by hour was not fetched)."},
        "stories": stories,
        "threads_read": [int(s) for s in READ],
        "quotes": quotes,
    }
    for g in out["guidelines"]:
        page = open(os.path.join(RAW, g["url"].rsplit("/", 1)[1])).read()
        flat = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page)))
        assert re.sub(r"\s+", " ", g["quote"]) in flat or g["quote"].split(".")[0] in flat, g["quote"][:40]
    json.dump(out, open(os.path.join(HERE, "evidence.json"), "w"), indent=1, ensure_ascii=False)
    print("stories", len(stories), "150+:", sum(1 for s in stories if s["points"] >= 150), "quotes", len(quotes))

main()
