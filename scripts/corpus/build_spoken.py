"""Spoken sources for corpus/items.jsonl (called by build_corpus.py; see research/spoken.md for the calls).

1. AI Engineer talks gain their YouTube description (cleaned) and chapter titles as text. An event whose first video
   went up more than LATE_MONTHS months after the seed's month for it takes the month of its first video (event_months).
2. Figma Config 2025-26 and Hatch 2025-26 talks join the talks lens, taken whole, AI flagged by code; Figma's own
   keynotes and deep dives are tagged host_own.
3. Podcasts become a fifth lens: one item per episode, text from the show's own notes, key points and chapters;
   AI episodes only (flag by code), at most `cap` per show per quarter (area.yaml; default 6), seeded draw; a show
   `taken_whole` keeps every episode in the window. A kept episode keeps the id it had (labels/id-keys.json); a new
   one gets the next free P number, so adding a show never renumbers the episodes already in the corpus.
4. A Latent Space post in news that is a kept podcast episode leaves news (also_in records it).
All text is the sources' own; core points are picked by code (spoken_text.core_points), never written by a model.
Chapters come only from a description's own timestamp lines, and from a YouTube description only the lines YouTube
itself makes chapters of (3 or more, each later than the last and before the video's end; spoken_text.yt_run); yt-dlp's "chapters" field is never used, because for 813 of the
1,936 cached videos it holds YouTube's automatic chapters, not the channel's (2 Dec 2026; spoken_text.YT_MIN_LINES).
"""
import collections, difflib, glob, json, os, random, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spoken_text import clean, core_points, repeated_lines, strip_repeated_sentences  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "corpus", "raw", "spoken")
import paths  # noqa: E402
SRC = paths.config()["spoken"]   # area.yaml: conference playlists and podcast feeds
from topic import SPOKEN_AI  # noqa: E402  in AI-heavy shows, a tool or "agents" in the title is enough (lexicon/topic-words.yaml)
import idkeys  # noqa: E402  labels/id-keys.json: the id each podcast episode had
import window  # noqa: E402  the corpus window (area.yaml)
CAP_DEFAULT = 6   # per show per quarter, unless area.yaml gives the show a `cap`
NAME = r"[A-Z][\w'’.-]+(?:\s+(?:de |van |von |da )?[A-Z][\w'’.-]+){0,3}"


def vids(name):
    out = {}
    for f in glob.glob(os.path.join(RAW, name, "v", "*.json")):
        v = json.load(open(f))
        out[v["id"]] = v
    return out


def norm(t):
    return re.sub(r"[^a-z0-9 ]", "", (t or "").lower())


def jacc(a, b):
    a, b = set(norm(a).split()), set(norm(b).split())
    return len(a & b) / max(1, len(a | b))


def spoken_text(c):
    """The text a spoken item contributes: cleaned prose, its own points, its chapter titles."""
    return {"text": c["prose"], "points": c["points"], "chapters": [t for _, t in c["chapters"]]}


def clean_conf_title(t):
    speakers, org = [], None
    t = re.sub(r"\s*\|\s*(Config( London| India)? 20\d\d|Figma|Schema( by Figma)? 20\d\d)\s*$", "", t)
    t = re.sub(r"^(Config( London| India)? 20\d\d|Schema( by Figma)? 20\d\d)\s*:\s*", "", t)
    m = re.search(r"\s+ft\.?\s+(" + NAME + r"(?:\s*(?:&|and|,)\s*" + NAME + r")*)\s*(?:\(([^)]+)\))?\s*$", t)
    if m:
        speakers, org, t = re.split(r"\s*(?:&|and|,)\s*", m.group(1)), m.group(2), t[:m.start()]
    m = re.search(r"\s+with\s+(" + NAME + r"(?:\s*(?:&|and|,)\s*" + NAME + r")*)\s*$", t)
    if m and not speakers:
        speakers, t = re.split(r"\s*(?:&|and|,)\s*", m.group(1)), t[:m.start()]
    m = re.match(r"^(" + NAME + r"):\s+(.+)$", t)
    if m and not speakers and len(m.group(1).split()) in (2, 3):
        speakers, t = [m.group(1)], m.group(2)
    return t.strip(" -|:"), speakers or None, org


def youtube_text_check(stats):
    """The YouTube text (descriptions, chapters) comes from yt-dlp's cache, corpus/raw/spoken/<source>/v/*.json, which
    a fresh clone does not have and `make fetch` does not make (yt-dlp needs the maintainer's OK: README, Talks).
    Without it the AI Engineer talks keep their titles only, the conference talks drop out and the podcasts fall back
    to their feed notes: a different corpus. So an empty cache stops the build, unless --no-spoken-text says to go on."""
    names = ["aie-talks"] + list(SRC["conferences"]) + [s + "-yt" for s, c in SRC["podcasts"].items() if c.get("youtube")]
    have = {n: len(glob.glob(os.path.join(RAW, n, "v", "*.json"))) for n in names}
    stats["YouTube text files per spoken source"] = have
    empty = [n for n, k in have.items() if not k]
    if not empty:
        return
    msg = (f"no YouTube text for {len(empty)} of {len(names)} spoken sources ({', '.join(empty)}; files per source: {have}). "
           "The talks would keep titles only, the conference talks would drop out, and the podcasts would use feed notes.")
    if "--no-spoken-text" not in sys.argv:
        sys.exit(msg + "\nFetch them (README: Talks), or build without them on purpose: make corpus NO_SPOKEN_TEXT=1 "
                 "(build_corpus.py --no-spoken-text).")
    print("\n" + "!" * 100 + "\nWARNING: " + msg + "\n" + "!" * 100 + "\n")
    stats["WARNING spoken text missing"] = empty


LATE_MONTHS = 3   # an event whose first video went up more than this many months after its listed month is misdated


def months_apart(a, b):
    """Whole months from a to b, both "YYYY-MM"."""
    return (int(b[:4]) - int(a[:4])) * 12 + int(b[5:7]) - int(a[5:7])


def event_months(out, aie, stats):
    """An AI Engineer talk sits in its event's month, as the seed's talk list gives it. That month is checked against the
    event's own videos: when the first of them went up more than LATE_MONTHS months after it, the listed month is wrong
    and every talk of the event takes the month its first video went up. A month in the list was never fetched again
    (the seed is frozen), so the check runs on every build. On 9 Dec 2026 it moves one event: the list put AI Engineer
    NYC 2026 in 2026-02, and its videos went up in 2026-10 and 2026-11."""
    rows = collections.defaultdict(list)
    for r in out:
        if r["lens"] == "talks" and not r.get("taken_whole") and r["source"].startswith("AI Engineer"):
            rows[r["source"]].append(r)
    moved = {}
    for event, rs in sorted(rows.items()):
        listed = {r["month"] for r in rs}
        assert len(listed) == 1, f"{event}: its talks sit in more than one month in the seed ({sorted(listed)})"
        (listed,) = listed
        ups = sorted(v["upload_date"] for v in (aie.get((r["url"] or "").split("v=")[-1]) for r in rs) if v and v.get("upload_date"))
        if not ups:
            continue
        first = f"{ups[0][:4]}-{ups[0][4:6]}"
        if months_apart(listed, first) > LATE_MONTHS:
            for r in rs:
                r["date"] = r["month"] = first
            moved[event] = f"{listed} -> {first} ({len(rs)} talks)"
    stats["AI Engineer events moved to the month of their first video"] = moved


def add_spoken(out, ai_flag, period, stats):
    youtube_text_check(stats)
    # 1. AI Engineer talks: description and chapters
    aie = vids("aie-talks")
    drop_aie = repeated_lines([v.get("description") or "" for v in aie.values()])
    stats["boilerplate lines cut (AI Engineer)"] = len(drop_aie)
    n = 0
    for r in out:
        if r["lens"] != "talks":
            continue
        v = aie.get((r["url"] or "").split("v=")[-1])
        if not v:
            continue
        c = clean(v.get("description") or "", drop_aie, youtube=True, duration=v.get("duration"))
        st = spoken_text(c)
        r.update(st)
        r["core_points"], r["points_from"] = core_points(c, v.get("duration"))
        r["text_kind"] = "title and YouTube description" if st["text"] else "title only"
        r["duration"] = v.get("duration")
        n += 1
    stats["talks with description"] = n
    event_months(out, aie, stats)

    # 2. Conference talks
    k = 0
    for conf, cfg in SRC["conferences"].items():
        lp = os.path.join(RAW, conf, "list.json")
        if not os.path.exists(lp) and "--no-spoken-text" in sys.argv:
            continue   # youtube_text_check warned
        L = json.load(open(lp))["entries"]
        V = vids(conf)
        drop_c = repeated_lines([v.get("description") or "" for v in V.values()], 10)
        rows = []
        for e in L:
            v = V.get(e["id"])
            if not v or (v.get("duration") or 0) < 240:
                continue
            eds = e["editions"]
            ed = re.sub(r"\s*\(.*\)$", "", eds[0])
            desc0 = (v.get("description") or "")[:800]
            host_own = conf == "config" and bool(re.search(
                r"Figma deep dive|from the team at Figma|\bteam at Figma\b|\bat Figma\b(?!\s*(Config|Schema))|Figma.s (CEO|CPO|CMO|CRO|CTO|VP|head|chief|designer advocate|design team|product team)|"
                r"\bDylan Field\b|\bKris Rasmussen\b|\bYuhki Yamashita\b|\(Figma\)|Figma (Draw|Sites|Make|Buzz|Grid|Weave|Slides|Dev Mode|Code Connect)\b.{0,30}\b(team|deep dive)|"
                r"Figma product launch|^Keynote$",
                (v.get("title") or "") + " " + desc0, re.I))
            title, speakers, org = clean_conf_title(v.get("title") or e["title"])
            c = clean(v.get("description") or "", drop_c, youtube=True, duration=v.get("duration"))
            rows.append((ed, v, title, speakers, org, host_own, c))
        months = collections.defaultdict(collections.Counter)
        for ed, v, *_ in rows:
            months[ed][(v.get("upload_date") or "")[:6]] += 1
        for ed, v, title, speakers, org, host_own, c in sorted(rows, key=lambda x: (x[0], x[1].get("upload_date") or "", x[2])):
            ym = months[ed].most_common(1)[0][0]
            k += 1
            st = spoken_text(c)
            cp, how = core_points(c, v.get("duration"))
            out.append({"id": f"C{k}", "lens": "talks", "source": f"{cfg['label']}: {ed}", "source_label": ed,
                        "source_kind": "conference talk", "source_group": cfg["label"], "date": f"{ym[:4]}-{ym[4:]}",
                        "month": f"{ym[:4]}-{ym[4:]}", "url": f"https://www.youtube.com/watch?v={v['id']}", "ext_url": None,
                        "views": v.get("view_count"), "cites": None, "hn_points": None, "speakers": speakers, "org": org,
                        "title": title, "raw_title": v.get("title"), **st, "core_points": cp, "points_from": how,
                        "text_kind": "title and YouTube description" if st["text"] else "title only",
                        "duration": v.get("duration"), "host_own": host_own, "taken_whole": True,
                        "theme_old": None, "currents_old": []})
    stats["conference talks"] = k

    # 3. Podcasts
    eps = []
    for show, cfg in SRC["podcasts"].items():
        E = json.load(open(os.path.join(RAW, show, "episodes.json")))
        Y = vids(show + "-yt") if cfg.get("youtube") else {}
        drop_s = repeated_lines([e["notes_html"] for e in E] + [v.get("description") or "" for v in Y.values()], 10)
        ylist = [v for v in Y.values() if (v.get("upload_date") or "") >= "20241201"]
        for e in E:
            if not window.in_window(e["date"]):   # a feed fetched after the window ends holds later episodes
                continue
            yv, best = None, 0.0
            for v in ylist:
                s = max(jacc(e["title"], v.get("title")), difflib.SequenceMatcher(None, norm(e["title"]), norm(v.get("title"))).ratio() - 0.2)
                d = abs(int((v.get("upload_date") or "0")[:8] or 0) - int(e["date"].replace("-", "")))
                if s > best and s >= 0.5 and d < 40:
                    yv, best = v, s
            if yv:
                c = clean(yv.get("description") or "", drop_s, youtube=True, duration=yv.get("duration"))
                c0 = clean(e["notes_html"], drop=drop_s)
                if len(c0["points"]) > len(c["points"]):
                    c["points"] = c0["points"]
                url, views, dur = f"https://www.youtube.com/watch?v={yv['id']}", yv.get("view_count"), yv.get("duration") or e["duration"]
            else:
                c, url, views, dur = clean(e["notes_html"], drop=drop_s), e["link"], None, e["duration"]
            raw = e["title"]
            title = re.sub(r"^[⚡️\U0001F52C\s]+", "", raw)
            guest = None
            m = re.search(r"(?:\s*\|\s*|\s+[—–-]\s+(?:with\s+)?|,?\s+with\s+)(" + NAME + r"(?:\s*(?:&|and|,)\s*" + NAME + r")*)\s*(?:\(([^)]+)\))?\s*$", title)
            if m and len(title[:m.start()].split()) >= 3:
                guest, title = m.group(1), title[:m.start()]
            m2 = re.match(r"^(" + NAME + r")\s+[\u2014\u2013-]\s+(.+)$", title)  # Dive Club: "Guest - Topic"
            if not guest and m2 and len(m2.group(1).split()) in (2, 3):
                guest, title = m2.group(1), m2.group(2)
            st = spoken_text(c)
            cp, how = core_points(c, dur)
            # an episode counts as AI if its title is, or at least two of its core points are (a passing mention in
            # long notes is not enough)
            t_ai, why = ai_flag(title)
            if not t_ai and SPOKEN_AI.search(title):  # in AI-heavy shows, a builder tool or "agents" in the title is enough
                t_ai, why = True, [SPOKEN_AI.search(title).group(0).lower()]
            p_ai = [p for p in cp if ai_flag(p)[0]]
            is_ai = t_ai or len(p_ai) >= 2
            why = why or [w for p in p_ai for w in ai_flag(p)[1]][:5]
            eps.append({"lens": "podcasts", "source": cfg["label"], "source_label": cfg["label"], "source_kind": "podcast episode",
                        "source_group": cfg["family"], "date": e["date"], "month": e["date"][:7], "url": url,
                        "ext_url": e["link"], "views": views, "cites": None, "hn_points": None, "speakers": [guest] if guest else None,
                        "org": None, "title": title.strip(" -|:"), "raw_title": raw, **st, "core_points": cp, "points_from": how,
                        "text_kind": "show notes, key points and chapters" + (" (YouTube)" if yv else " (feed)"),
                        "duration": dur, "transcript_url": e.get("transcript_url"), "ai": is_ai, "ai_why": why,
                        "theme_old": None, "currents_old": [], "_show": show, "_whole": bool(cfg.get("taken_whole")),
                        "_cap": int(cfg.get("cap", CAP_DEFAULT)),
                        "key": f"rss:{show}#{e['guid'].strip()}"})  # the feed's own guid: stable across refetches
    stats["podcast episodes since 2025"] = len(eps)
    stats["podcast episodes AI by code"] = sum(1 for e in eps if e["ai"])
    groups = collections.defaultdict(list)
    for e in eps:
        if e["ai"] or e["_whole"]:
            groups[(e["source_group"], period(e["date"])[1])].append(e)
    kept = []
    for (fam, q), g in sorted(groups.items()):
        cap = g[0]["_cap"]
        g = sorted(g, key=lambda e: (e["date"], e["title"]))
        kept += g if g[0]["_whole"] or len(g) <= cap else random.Random(f"{fam}|{q}").sample(g, cap)
    kept.sort(key=lambda e: (e["date"], e["source"], e["title"]))
    # stable ids: an episode that had an id keeps it (labels/id-keys.json records the key each id named); a new one
    # takes the next P number after every id ever given, in date order
    old = {k: i for i, k in idkeys.load().items() if i.startswith("P") and k}
    nxt = max([int(i[1:]) for i in idkeys.load() if i.startswith("P")] + [0]) + 1
    for e in kept:
        if e["key"] in old:
            e["id"] = old[e["key"]]
        else:
            e["id"], nxt = f"P{nxt}", nxt + 1
    stats["podcast episodes with a new id"] = sum(1 for e in kept if e["key"] not in old)
    per = collections.Counter(e["source"] for e in kept)
    stats["podcast episodes kept (capped)"] = len(kept)
    stats["podcasts per show"] = dict(per)
    json.dump({"all": [{k: e[k] for k in ("source", "date", "title", "ai", "url")} for e in eps]},
              open(os.path.join(RAW, "podcast-episodes-all.json"), "w"), ensure_ascii=False)

    # 4. Latent Space posts in news that are kept episodes leave news
    ls = [e for e in kept if e["source"] == "Latent Space"]
    drop = set()
    for r in out:
        if r["lens"] == "news" and "Latent Space" in (r.get("source") or "") + (r.get("source_label") or ""):
            hit = max(ls, key=lambda e: jacc(e["raw_title"], r["title"]), default=None)
            if hit and jacc(hit["raw_title"], r["title"]) >= 0.6:
                hit.setdefault("also_in", []).append("news: " + r["id"])
                drop.add(r["id"])
    stats["Latent Space news posts moved to podcasts"] = len(drop)
    out[:] = [r for r in out if r["id"] not in drop]
    for e in kept:
        for k in ("_show", "_whole", "_cap"):
            e.pop(k, None)
    out.extend(kept)
    groups = collections.defaultdict(list)
    for r in out:
        if r["lens"] in ("talks", "podcasts"):
            groups[r.get("source_group") or r["source"]].append(r)
    cut = 0
    for g, rs in groups.items():
        new, n = strip_repeated_sentences([r.get("text") or "" for r in rs])
        cut += n
        for r, t in zip(rs, new):
            r["text"] = t
    stats["boilerplate sentence types cut"] = cut
