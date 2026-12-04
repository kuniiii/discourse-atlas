"""Shared cleaning for spoken sources (talk descriptions, podcast show notes): free text in, structure out.

clean(text, drop, youtube) -> dict(prose, points, chapters, points_from)
  prose     the description with links, handles, sponsor blocks, "where to find" lines, link lists and boilerplate cut
  chapters  [(seconds, title)] from timestamp lines ("(00:00) Title", "00:12:34 - Title", "[12:34] Title"); for a
            YouTube description (youtube=True) only the lines YouTube itself would make chapters of: 3 or more, each
            later than the one before and before the video's end (see YT_MIN_LINES and yt_run); other timestamp
            lines stay in the prose, time cut
  points    the source's own key-point list when it has one ("We discuss:", "Some highlights:", "What you'll learn:",
            "Takeaways"), else empty
core_points(cleaned, duration, n=5) -> (points, how): the show's own list if any (first n), else the n longest chapters
  (by time to the next chapter) after dropping intro, sponsor, outro and similar, in time order. Never written by a model.
"""
import html, re

URL = re.compile(r"https?://\S+|www\.\S+|\b\S+\.(?:com|io|ai|co|dev|org|net|fm|xyz|app|so|me)(?:/\S*)?\b", re.I)
HANDLE = re.compile(r"(?<!\w)@\w[\w.]*")
TS = re.compile(r"^\s*[\(\[]?\s*((?:\d{1,2}:)?\d{1,2}:\d{2})\s*[\)\]]?\s*[-–—:|.]*\s*(.+?)\s*$")
# YouTube chapters (2 Dec 2026, research/spoken.md "Automatic chapters left"). A video's chapters are its creator's
# only when its description has 3 or more timestamp lines: YouTube's own rule for creator chapters ("at least three
# timestamps", first at 00:00; support.google.com/youtube/answer/9884579, opened for research/youtube-api.md).
# Otherwise YouTube may add automatic chapters, written by YouTube's machine and not by the channel, and yt-dlp
# returns those in the same "chapters" field (813 of the 1,936 cached videos). So yt-dlp's chapters are never used:
# chapters come only from the description's own timestamp lines. The YouTube Data API has no chapters field either,
# so this also holds after a switch to the API. YouTube finds a timestamp anywhere in a line, so in a description a
# line counts when a time stands at its start (also after a bullet or bold marks: "- 00:00 Intro", "* **0:12**
# Intro") or at its end ("Intro 05:28"), and, only in a description with fewer than 3 such lines, in brackets anywhere
# ("Intro [00:00]: ..."); where a description has its chapter list, a bracketed time in its prose (a pull quote's
# "(9:46)") stays prose. Clock times ("9:00 AM", "10:30-11:00") are a schedule, not a timestamp. Feed notes keep the
# plain TS rule above.
# YouTube also keeps a timestamp line only when its time is later than the last chapter's and before the video's
# end (2 Dec 2026, review S4): a pull quote after a chapter list ("(1:48) \"GitHub is ...\"") or a summary line out of
# order is not a chapter. Checked against yt-dlp's chapter list, which for these videos is the creator's: the times
# agree exactly for 1,068 of the 1,089 cached videos with a chapter list (1,039 without this order rule). yt-dlp's
# list is only the yardstick here, never an input. A timestamp line that is not a chapter is still the channel's
# words, so it stays in the prose with its time cut.
YT_MIN_LINES = 3
YT_TIME = r"(?:\d{1,2}:)?\d{1,2}:\d{2}"
YT_LEAD = re.compile(r"^\s*(?:[-*•●]+\s*)?(?:\*\*)?[\(\[]?\s*(" + YT_TIME + r")\s*[\)\]]?(?:\*\*)?\s*[-–—:|.]*\s*(.+?)\s*$")
YT_BRACKET = re.compile(r"\s*[\(\[]\s*(" + YT_TIME + r")\s*[\)\]]")
YT_END = re.compile(r"^(.+?)\s*[-–—|:]?\s*(?<![\d:])(" + YT_TIME + r")\s*$")
CLOCK = re.compile(r"\d{1,2}:\d{2}\s*(?:[AaPp]\.?[Mm]\b|[-–—]\s*\d{1,2}:\d{2})")
NOT_A_CHAPTER = re.compile(r"^\W*(time ?stamps?|chapters?|<?untitled chapter \d*>?)\W*$", re.I)


def yt_chapter(s, inline=True):
    """(seconds, title) when a YouTube description line is a timestamp line, else None. inline: also a line with the
    time in brackets anywhere."""
    if CLOCK.search(s):
        return None
    m = YT_LEAD.match(s)
    if m and len(m.group(2)) > 2:
        t, title = m.group(1), m.group(2)
    elif YT_END.match(s):
        t, title = YT_END.match(s).group(2), YT_END.match(s).group(1)
    elif inline and YT_BRACKET.search(s):
        t, title = YT_BRACKET.search(s).group(1), YT_BRACKET.sub("", s)
    else:
        return None
    title = re.sub(r"\*\*", "", title).strip(" -–—|:*•")
    return None if NOT_A_CHAPTER.match(title) else (secs(t), title)


def yt_run(stamps, duration=None):
    """The positions of the timestamp lines YouTube makes chapters of: in description order, each later than the last
    kept one and before the video's end; none when fewer than YT_MIN_LINES. stamps: [(position, seconds)]."""
    run, last = [], -1
    for pos, t in stamps:
        if t > last and not (duration and t >= duration):
            run.append(pos); last = t
    return set(run) if len(run) >= YT_MIN_LINES else set()


POINT_HEAD = re.compile(r"^\s*(we discuss|in this episode,? we discuss|some highlights|highlights|what you.ll learn|key takeaways|takeaways|topics discussed|in this (episode|conversation),? (we|you).{0,40}(cover|learn|discuss))\s*:?\s*$", re.I)
CUT_HEAD = re.compile(r"^\s*(supported by|our partners|brought to you by|this episode is brought|sponsor|sponsored by|thanks to our sponsors|where to find|find .{1,40} on|follow|subscribe|referenced|references|links|resources|mentioned in|production and marketing|produced by|get the newsletter|about the guest|timestamps|chapters|in this episode,? we cover|transcript|related|see also|connect with|listen on|watch on|support the show|newsletter|join |check out|read more|recommended)\b.*:?\s*$", re.I)
DROP_LINE = re.compile(r"(supported by our partners|is brought to you by|months free|using this link|(they.re|we.re) also hiring|\btix\b|bird tix|sell out|pre-register|register for|subscribe for|check out the full episode|join our upcoming|last call for|early bird|call for (papers|proposals|speakers)|\bcfps?\b|sponsoring this episode|thanks to .{1,40} for sponsoring|in sponsor offers|lenny.s list on maven|bootcamp|our next event|get your tickets|tickets booked|ai engineering survey|\$[\d,.]+k? in credits|watch the full show|full show notes|investor in some of the companies|for inquiries about sponsoring|lennyspodcast|podcast@|all rights reserved|subscribe to|follow (us|me|him|her)|leave a review|rate (us|the show)|patreon|discord\.gg|this episode is sponsored|promo code|% off)", re.I)
DROP_CHAPTER = re.compile(r"^(intro(duction)?\b.*|welcome\b.*|meet \w+.*|cold open.*|teaser.*|preview|trailer|sponsors?\b.*|ad( break)?|a word from.*|.*\bsponsor\b.*|.*\bour partners\b.*|outro.*|closing( thoughts| remarks)?.*|wrap[- ]?up.*|conclusion.*|final thoughts.*|thanks?( you)?\b.*|.*lightning round.*|where to find.*|.*\bfind (him|her|them)\b.*|start|beginning|recap|end|credits|q ?& ?a.*|audience q.*|questions|rapid fire.*)$", re.I)


def to_text(s):
    s = re.sub(r"<\s*(br|/p|/li|/h\d|/div)\s*/?>", "\n", s or "", flags=re.I)
    s = re.sub(r"<li[^>]*>", "\n- ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s).replace(" ", " ").replace("\r", "")
    s = re.sub("[⁠​‌‍﻿]", "", s)  # invisible joiners hide bullets from the rules
    return "\n".join(re.sub(r"[ \t]+", " ", l).strip() for l in s.split("\n"))


def secs(ts):
    p = [int(x) for x in ts.split(":")]
    return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1]


def line_key(l):
    return re.sub(r"[^a-z]+", " ", l.lower()).strip()


def repeated_lines(texts, at_least=15):
    """Lines that recur across many descriptions of one source (event ads, course promos, footers): boilerplate."""
    import collections
    c = collections.Counter(k for t in texts for k in {line_key(l) for l in to_text(t).split("\n")} if len(k) > 15)
    return {k for k, n in c.items() if n >= at_least}


def clean(text, drop=frozenset(), youtube=False, duration=None):
    keep_head = lambda l: bool(POINT_HEAD.match(l) or CUT_HEAD.match(l) or re.match(r"^\s*(supported by|brought to you by|sponsored by|our partners)\b", l, re.I))
    lines = [l for l in to_text(text).split("\n") if line_key(l) not in drop or keep_head(l)]  # headers stay: they open blocks
    prose, points, chapters, mode = [], [], [], "prose"
    if youtube:  # inline timestamps count only where the description has no list of its own (see YT_MIN_LINES)
        inline = sum(1 for l in lines if yt_chapter(l.strip(), inline=False)) < YT_MIN_LINES
        stamps = [(n, ch[0]) for n, ch in ((n, yt_chapter(l.strip(), inline)) for n, l in enumerate(lines) if l.strip()) if ch]
        run = yt_run(stamps, duration)
    for n, l in enumerate(lines):
        s = l.strip()
        if not s:
            if mode == "points" and points:
                mode = "prose"
            continue
        if youtube:
            ch = yt_chapter(s, inline)
            if ch and n not in run:  # not one of YouTube's chapters: the channel's words stay as prose, time cut
                t = HANDLE.sub("", URL.sub("", ch[1])).strip(" -\u2013\u2014|:")
                if len(re.findall(r"[A-Za-z]{2,}", t)) >= 4 and not DROP_LINE.search(t):
                    prose.append(t if re.search(r"[.!?\"\u201d)]$", t) else t + ".")
                continue
        else:
            m = TS.match(s)
            ch = (secs(m.group(1)), m.group(2)) if m and len(m.group(2)) > 2 else None
        if ch:
            chapters.append((ch[0], URL.sub("", ch[1]).strip(" -–—|")))
            continue
        if youtube and TS.match(s) and CLOCK.search(s):
            continue  # a livestream's schedule line ("9:07AM - Talk"): not a chapter, and out of the prose as before
        if POINT_HEAD.match(s):
            mode = "points"; continue
        if CUT_HEAD.match(s) and len(s) < 80:
            mode = "cut"; continue
        if re.match(r"^(supported by|brought to you by|sponsored by|thanks to our sponsors|our partners)\b", s, re.I):
            mode = "cut"; continue  # a sponsor block: the bullets under it go too
        if DROP_LINE.search(s) or re.search(r"\b[Uu]se (promo )?code [A-Z0-9]{4,}\b", s):
            continue
        if s.startswith(("•", "-", "*")) and len(re.findall(r"\s[—–-]\s", s)) >= 2:
            continue  # sponsor lists written as one line of bullets ("• Vanta — ... • Graphite — ...")
        item = re.match(r"^\s*(?:[-*•●]|\d{1,2}[.)])\s+(.+)$", s)
        if mode == "points":
            if item:
                points.append(item.group(1).strip()); continue
            mode = "prose"
        if mode == "cut":
            if item or URL.search(s) or len(s) < 60 or re.match(r"^[A-Z][\w.&'+ ]{1,40}\s?[\u2014\u2013-]\s?\S", s):
                continue  # links, bullets and "Sponsor \u2014Tagline" lines inside a sponsor or links block
            mode = "prose"
        t = re.sub(r"\(\s*\)|\[\s*\]|\(\s*(?=[,.;:]|$)", "", HANDLE.sub("", URL.sub("", s)))
        t = re.sub(r"\s*\U0001F39F.*$|\s*(?:join us (?:at|in) the next|purchase tickets|get tickets|join us in \w+ for|join our upcoming|next up:).*$", "", t, flags=re.I)
        t = re.sub(r"(?:\s*#\w+){2,}\s*$", "", t)  # trailing hashtag runs.strip(" -–—|:")
        if len(re.findall(r"[A-Za-z]{2,}", t)) >= 4:
            prose.append(t)
    chapters = [(t, c) for t, c in chapters if c and not URL.fullmatch(c)]
    return {"prose": " ".join(prose), "points": [HANDLE.sub("", URL.sub("", p)).strip() for p in points if len(p) > 3],
            "chapters": chapters}


BIO_CHAPTER = re.compile(r"\b(path into|journey|background|early (career|days|life)|growing up|origin story|how (he|she|they|i|we) got (into|started)|working at|career (path|advice|journey)|early years|personal story|bio)\b", re.I)


def core_points(c, duration=None, n=5):
    if len(c["points"]) >= 3:
        return c["points"][:n], "the show's own list"
    ch = c["chapters"]
    rows = []
    for i, (t, title) in enumerate(ch):
        end = ch[i + 1][0] if i + 1 < len(ch) else (duration or t)
        if DROP_CHAPTER.match(title.strip(" .!?")) or len(title) < 4 or BIO_CHAPTER.search(title):
            continue
        rows.append((end - t, t, title))
    if not rows:
        return [], "none"
    keep = sorted(sorted(rows, reverse=True)[:n], key=lambda r: r[1])
    return [r[2] for r in keep], "the longest chapters"


def strip_repeated_sentences(texts, at_least=5):
    """Second pass: sentences that recur in at least `at_least` texts of one source are boilerplate (event plugs,
    venue lines, 'Recorded live at ...'). Returns the texts without them, and how many sentence types were cut."""
    import collections
    split = lambda t: [x for x in re.split(r"(?<=[.!?\u2192])\s+", t or "") if x.strip()]
    key = lambda x: line_key(x)[:60]
    c = collections.Counter(k for t in texts for k in {key(x) for x in split(t)} if len(k) > 15)
    bad = {k for k, n in c.items() if n >= at_least}
    return [" ".join(x for x in split(t) if key(x) not in bad) for t in texts], len(bad)
