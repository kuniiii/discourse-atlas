"""Step 4a: the text of each item for the map's space (moved here from research/rich-space/texts.py on 3 Dec 2026).

Each item is placed by its full text, not its one line (research/rich-space/notes.md has the test):
  paper: title plus abstract; YC: one-liner plus description; talk: title plus the conference abstract (high and
  medium matches in research/talk-abstracts/abstracts.jsonl) plus the YouTube text; podcast: title, first two key
  points, all key points plus show notes; Hacker News: title plus self text, the linked page (its description, or
  its page text when the description is weak) and the first five comments (research/hn-text/hn_text.jsonl).
Defaults are the map's: RICH_TALK_MODE=abstract+youtube, RICH_HN_MODE=self+link+comments (env overrides them, for
tests only). Read by embed_rich.py; nothing in corpus/ is written here.

The original docstring follows.
The text of each corpus item, in several shapes, for the rich-text space test (research/rich-space).

Every shape is built from corpus/items.jsonl (read-only). Talk text can be swapped: if an override file exists
(default research/talk-abstracts/overrides.json, or the path in env RICH_TALK_OVERRIDE), it maps item id to text
(re-keyed by item key through labels/id-keys.json when read)
and that text replaces the item's own `text` (for any lens, but meant for talks from conference sites).

Shapes:
  title    the item's one line (a YC one-liner, a podcast title with its first two key points)
  body     the item's own rich text: paper abstract, YC description, talk description, podcast key points plus
           show notes; empty for Hacker News (the corpus holds no HN post text: every news item is title only)
  full     title + body
  eqN      title + the first N words of body (same shape for every item that has a body)
  chunks   body cut into windows of about CHUNK words (each embedded alone, then mean-pooled)
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idkeys  # noqa: E402
import paths  # noqa: E402  the area's output folder (corpus/ for ai-discourse)
CHUNK = 60


def by_key(by_id, what):
    """A side file keyed by positional item id, re-keyed by the stable item key through labels/id-keys.json, so a
    rebuilt corpus whose ids moved cannot give one item another item's text."""
    M = idkeys.load()
    missing = sorted(i for i in by_id if i not in M)
    if missing:
        raise SystemExit(f"{what}: {len(missing)} ids are not in labels/id-keys.json (e.g. {missing[:3]}); the file is "
                         "newer than the id map: key it by item key, or add its ids with idkeys.add right after making it")
    return {M[i]: v for i, v in by_id.items() if M[i]}


def load_items():
    return [json.loads(l) for l in open(paths.out("items.jsonl"))]


def overrides():
    p = os.environ.get("RICH_TALK_OVERRIDE") or os.path.join(ROOT, "research", "talk-abstracts", "overrides.json")
    if os.path.exists(p):
        d = json.load(open(p))
        return by_key({k: v for k, v in d.items() if isinstance(v, str) and v.strip()}, p), p
    return {}, None


# Talk abstracts from conference sites (research/talk-abstracts/abstracts.jsonl: id, abstract, confidence).
# RICH_TALK_MODE: youtube (default: the corpus text), abstract (abstract replaces it), abstract+youtube (both).
# Only high and medium confidence matches are used; other talks keep the corpus text.
TALK_MODE = os.environ.get("RICH_TALK_MODE", "abstract+youtube")  # the map's choice (research: "youtube")


def _talk_abs():
    """by item key"""
    out = {}
    if TALK_MODE == "youtube":
        return out
    p = os.path.join(ROOT, "research", "talk-abstracts", "abstracts.jsonl")
    if not os.path.exists(p):
        raise SystemExit(f"{p} is missing: make it with research/talk-abstracts/fetch.py and match.py, or set "
                         "RICH_TALK_MODE=youtube (the map will then differ from the published one)")
    for line in open(p):
        d = json.loads(line)
        if d.get("confidence") in ("high", "medium") and (d.get("abstract") or "").strip():
            out[d["id"]] = d["abstract"]
    return by_key(out, "research/talk-abstracts/abstracts.jsonl")

# Hacker News text (another agent fetches it into research/hn-text/hn_text.jsonl: id, self_text, comments,
# link_desc, link_text). RICH_HN_MODE picks what goes into a news item's body, parts joined in this order:
#   none            title only (set on purpose: the map then differs)
#   link            the linked page's description (or its page text when the description is weak, see hn_link)
#   self+link       self-post text, then the link description
#   self+link+comments   ... then the first top-level comments (as many as the file holds, up to 5)
# The embed run's tag should carry the mode (run_all.sh does: bge-base-hnlink-full and so on).
HN_MODE = os.environ.get("RICH_HN_MODE", "self+link+comments")  # the map's choice (research: "none")


def _english(t):
    """bge models are English-only: drop page text that is mostly CJK or other non-Latin script."""
    letters = [c for c in t if c.isalpha()]
    return not letters or sum(c.isascii() for c in letters) / len(letters) > 0.8


def hn_link(d):
    """The linked page's text: its description, unless that is missing, flagged generic or under 100 characters
    (GitHub's "TITLE - owner/repo", site boilerplate); then the page's own text (first 1,200 characters)."""
    desc = (d.get("link_desc") or "").strip()
    if desc and not d.get("link_desc_generic") and len(desc) >= 100 and _english(desc):
        return desc
    txt = (d.get("link_text") or "").strip()[:1200]
    if txt and _english(txt):
        return txt
    return desc if desc and _english(desc) and not d.get("link_desc_generic") else ""


def _hn():
    p = os.environ.get("RICH_HN_TEXT") or os.path.join(ROOT, "research", "hn-text", "hn_text.jsonl")
    if HN_MODE == "none":
        return {}
    if not os.path.exists(p):
        raise SystemExit(f"{p} is missing: fetch it (scripts/corpus/fetch_hn_text.py hn, links, build), or set RICH_HN_MODE=none on purpose; "
                         "without it every Hacker News item is placed by its title alone and the map will differ")
    out = {}
    for line in open(p):
        d = json.loads(line)
        parts = []
        if "self" in HN_MODE and d.get("self_text"):
            parts.append(d["self_text"])
        if "link" in HN_MODE:
            parts.append(hn_link(d))
        if "comments" in HN_MODE:
            cs = d.get("comments") or []
            parts += [c if isinstance(c, str) else (c.get("text") or "") for c in cs[:5]]
        t = " ".join(" ".join(parts).split())
        if t:
            out["hn:" + str(d["hn_id"])] = t   # by the story's stable key, not the positional id
    return out


_SIDE = {}


def _side():
    """The side files, read once on first use (not at import, so phrase_text alone needs none of them)."""
    if not _SIDE:
        ovr, path = overrides()
        _SIDE.update(OVR=ovr, OVR_PATH=path, TALK_ABS=_talk_abs(), HN=_hn())
    return _SIDE


def __getattr__(name):   # T.OVR, T.OVR_PATH, T.TALK_ABS and T.HN, as embed_rich.py reads them
    if name in ("OVR", "OVR_PATH", "TALK_ABS", "HN"):
        return _side()[name]
    raise AttributeError(name)


def phrase_text(r):
    """The text the phrase steps read (phrase_candidates.py and build_phrases.py): talks and podcasts: title, cleaned
    description or notes, own points, chapter titles; YC: one-liner and description; others: title and text."""
    if r["lens"] in ("talks", "podcasts"):
        return ". ".join(x for x in (r["title"], r.get("text"), ". ".join(r.get("points") or []), ". ".join(r.get("chapters") or [])) if x)
    if r["lens"] == "yc":
        return ". ".join(x for x in (r.get("one_liner"), r.get("text")) if x)
    return ". ".join(x for x in (r["title"], r.get("text")) if x)


def title(r):
    if r["lens"] == "yc" and r.get("one_liner"):
        return r["one_liner"]
    if r["lens"] == "podcasts":
        return r["title"] + ". " + "; ".join((r.get("core_points") or [])[:2])
    return r["title"]


def body(r):
    S = _side()
    OVR, TALK_ABS, HN = S["OVR"], S["TALK_ABS"], S["HN"]
    k = r["key"]
    t = OVR.get(k) or r.get("text") or ""
    if k in TALK_ABS and k not in OVR:
        a = TALK_ABS[k]
        t = a if TALK_MODE == "abstract" else (a + " " + (r.get("text") or "")).strip()
    if r["lens"] == "news" and not t:
        t = HN.get(k, "")
    if r["lens"] == "podcasts":
        pts = [p for p in (r.get("core_points") or []) if p]
        t = ". ".join(pts) + (". " if pts and t else "") + t
    return " ".join(t.split())


def full(r):
    b = body(r)
    return title(r) + (". " + b if b else "")


def eq(r, n):
    b = body(r).split()[:n]
    return title(r) + (". " + " ".join(b) if b else "")


def chunks(r, n=CHUNK):
    w = body(r).split()
    if not w:
        return []
    k = max(1, round(len(w) / n))  # equal windows of about n words
    step = len(w) / k
    return [" ".join(w[round(i * step):round((i + 1) * step)]) for i in range(k)]


def shape(items, name):
    if name == "title":
        return [title(r) for r in items]
    if name == "body":
        return [body(r) or title(r) for r in items]  # no body: fall back to the title
    if name == "full":
        return [full(r) for r in items]
    if name.startswith("eq"):
        return [eq(r, int(name[2:])) for r in items]
    raise ValueError(name)
