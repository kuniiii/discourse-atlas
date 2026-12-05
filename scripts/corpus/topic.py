"""The area's word rule for "on topic" (here: about AI), compiled from areas/<area>/lexicon/topic-words.yaml.

ai_flag(*texts) -> (about AI by the word rule, the words found, most common first, at most 5). Strong words count
alone; weak words need a second, different word. The classifier (Jev) is combined with it later, in build_corpus.
"""
import collections, os, re, sys

import paths

PATH = os.path.join(paths.LEXICON, "topic-words.yaml")


def _load(path=PATH):
    import yaml
    if not os.path.exists(path):
        sys.exit(f"{paths.rel(path)} is missing: the area's topic words (README: Another area)")
    return yaml.safe_load(open(path)) or {}


W = _load()
alts = lambda k: "|".join(W.get(k) or ["(?!)"])   # an empty list matches nothing
AI_WORDS = re.compile(r"\b(" + alts("strong") + r")\b", re.I)
AI_ABBR = re.compile(r"\b(" + alts("abbreviations") + r")\b")
WEAK = re.compile(r"^(" + alts("weak") + r")$", re.I)
SPOKEN_AI = re.compile(r"\b(" + alts("spoken_title") + r")\b", re.I)
TALK_TITLE = re.compile(r"\b(" + alts("talk_title") + r")\b", re.I)
YC_TAGS = re.compile(W.get("yc_tags") or "(?!)", re.I)


def ai_flag(*texts):
    s = " ".join(t for t in texts if t)
    hits = [m.group(0).lower() for m in AI_WORDS.finditer(s)] + [m.group(0) for m in AI_ABBR.finditer(s)]
    c = collections.Counter(hits)
    strong = [w for w in c if not WEAK.match(w)]
    return bool(strong) or len(c) >= 2, [w for w, _ in c.most_common(5)]
