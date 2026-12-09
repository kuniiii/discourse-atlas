"""The topic rule of a generic area (area.yaml `topic:`): which items are on topic.

  topic:
    rule: words                     # all: every item stays (the default)
    include: [zoning, "bike lane*", "=BART"]   # on topic with one of these (min_hits: 2 asks for two different ones)
    exclude: [minecraft]            # ... and none of these
    fields: [title, text]           # where to look (the default)

A source can have its own `topic:` with the same keys; it then stands instead of the area's (so a journal can say
`topic: {rule: all}`). A word or phrase matches whole words, in any case, with a space also matching a hyphen; `*` at
its end also takes longer words (`cycl*`), and `=` before it keeps its case (`=BART` is the train, not Bart).
"""
import functools, re


def pattern(word):
    """One entry of a list as a regular expression."""
    cased = word.startswith("=")
    w = word.lstrip("=").strip()
    body = r"[\s\-]+".join(re.escape(x).replace(r"\*", r"\w*") for x in w.split())
    if not body:
        raise ValueError(f"an empty word in a topic list: {word!r}")
    return f"(?<![\\w])(?:{body})(?![\\w])" if cased else f"(?i:(?<![\\w])(?:{body})(?![\\w]))"


@functools.lru_cache(maxsize=None)
def _rx(words):
    return [re.compile(pattern(w)) for w in words]


def hits(words, text):
    """The entries of a list that a text has, in the list's order."""
    return [w for w, rx in zip(words, _rx(tuple(words))) if rx.search(text)]


def judge(rule, r):
    """None when record r is on topic by this rule, else why it is not."""
    rule = rule or {}
    kind = rule.get("rule", "all")
    if kind == "all":
        return None
    if kind != "words":
        raise SystemExit(f"area.yaml topic.rule {kind!r}: a generic area has `all` and `words` (the AI area's word rule "
                         "and classifier run in build_corpus.py)")
    text = "\n".join(str(r.get(f) or "") for f in rule.get("fields") or ["title", "text"])
    if rule.get("include") and len(hits(rule["include"], text)) < int(rule.get("min_hits", 1)):
        return rule.get("drop_reason", "not on topic by the word rule")
    out = hits(rule.get("exclude") or [], text)
    return f"left out by the word rule ({out[0]})" if out else None
