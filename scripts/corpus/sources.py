"""The area's sources (area.yaml `sources:`): which items each entry covers, how the topic filter treats them, and
their caps. An entry's `match` names item fields; the first entry that matches an item is its source.

  topic_filter  required   items not on topic leave (dropped-not-ai.jsonl gives topic.drop_reason)
                always_in  on topic by their event (ai_by "event")
                off        kept whole
                drop       the whole source leaves, with the entry's drop_reason
"""
from paths import config

SOURCES = config().get("sources") or []
for _s in SOURCES:   # YAML 1.1 reads a bare off as false: take it as "off"
    if _s.get("topic_filter") is False:
        _s["topic_filter"] = "off"
    if "match" not in _s and _s.get("id"):   # a generic area's items carry their source's id (stages.py normalise)
        _s["match"] = {"source": _s["id"]}
TOPIC = config().get("topic") or {}
NONE = {"id": None, "topic_filter": "off"}


def matches(m, r):
    """Does item r carry every field in m? A boolean in m compares with the field's truth (a missing field is false)."""
    return all((bool(r.get(k)) is v) if isinstance(v, bool) else r.get(k) == v for k, v in m.items())


def source_of(r, sources=None):
    return next((s for s in (SOURCES if sources is None else sources) if matches(s.get("match") or {}, r)), NONE)


def by_id(i):
    s = next((s for s in SOURCES if s["id"] == i), None)
    if s is None:
        raise KeyError(f"area.yaml has no source with id {i!r}")
    return s


def capped():
    """The sources with a pooled-view cap, in config order."""
    return [s for s in SOURCES if s.get("cap")]
