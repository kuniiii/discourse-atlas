"""The phrase rule of a generic area (area.yaml phrases.kind: noun_phrases): which phrases its items share, by code,
with no model's review.

1. The text is cleaned: links, code, formulas, tags, file names and Hacker News's "Show HN:" go (clean).
2. It is cut into words by one pattern (so "open-source", "C++" and "GPT-5" stay whole), spaCy's small English model
   tags them, and every run of up to `max_words` adjectives and nouns that ends in a noun is a candidate (candidates).
3. Forms of one phrase are joined: plural and singular, a hyphen and a space, upper and lower case (key_of). It is
   shown in its commonest written form.
4. A candidate stays when it is in `min_items` items or more (`min_items_single` for one word) and at most `max_share`
   of them; when its words turn up together more than chance would have it; when no longer phrase holds nearly all of
   its items; when, being one word, it stands at the end of its run a quarter of the time or more ("Raspberry" does
   not, "Raspberry Pi" does); and when the items that carry it lie close together in the embedding. A word such as "year" or "result" is
   in items about anything: the one-word phrases are put in order of how close their items lie, and the last fifth
   (`general_share`) goes, with any longer phrase that scores half as much as the last word kept. The area's
   `stop_words` never start or end a phrase, and `drop` lists whole phrases that are not wanted.
"""
import collections, math, re

# ---------------- 1. clean ----------------
CLEAN = [(re.compile(p, f), r) for p, r, f in [
    (r"<(script|style|pre|code)\b.*?</\1>", " . ", re.S | re.I), (r"<[a-zA-Z/!][^>]{0,200}>", " ", 0),
    (r"```.*?```|`[^`\n]{1,200}`", " . ", re.S),                              # code
    (r"\$\$.*?\$\$|\$[^$\n]{1,120}\$|\\\(.*?\\\)", " . ", re.S),              # formulas
    (r"\\[a-zA-Z]+\{?|[{}]", " ", 0),                                        # LaTeX
    (r"(?:https?://|www\.)\S+|\b[\w.+-]+@[\w-]+\.\w+\S*", " . ", 0),         # links and addresses
    (r"\b(?:[\w-]+/){2,}[\w.-]+|(?<!\w)[~.]{0,2}/[\w./-]+", " . ", 0),         # paths
    (r"\b\w+(?:\.\w+)*\.(?:com|org|net|io|dev|html?|pdf|png|jpe?g|svg|md|py|tsx?|jsx?|mjs|css|json|ya?ml|toml|sh|txt|csv|sql|lock)\b", " . ", 0),
    (r"\b[0-9a-f]{7,40}\b", lambda m: " . " if re.search(r"\d", m.group(0)) and re.search(r"[a-f]", m.group(0)) else m.group(0), 0),
    (r"\b\w*[a-z]\w*_\w+|\b_\w+|\b[a-z]+[A-Z]\w*\(\)?|\b\w+\(\)", " . ", 0),  # identifiers
    (r"^\s*(?:show|ask|tell|launch) hn\s*[:\-]", " ", re.I | re.M),
    (r"\[[^\]]{0,12}\]|\((?:19|20)\d\d\)", " . ", 0),
    (r"&(?:[a-z]+|#\d+);", " ", 0),
    (r"\bU\.S\.(?:A\.)?", "US", 0), (r"\bU\.K\.", "UK", 0), (r"\bE\.U\.", "EU", 0),
]]


def clean(text):
    t = str(text or "").replace("\u2019", "'").replace("\u2018", "'").replace("\u2011", "-").replace("\u2010", "-")
    for rx, r in CLEAN:
        t = rx.sub(r, t)
    return re.sub(r"[ \t]+", " ", t)


# ---------------- 2. words, tags, candidates ----------------
WORD = re.compile(r"[A-Za-z\u00c0-\u024f][\w\u00c0-\u024f]*(?:[-'.&/+][\w\u00c0-\u024f]+)*(?:\+\+|#)?|\d[\d.,]*\w*|[^\w\s]")
EDGE = set("""a an the and or but nor of in on at to for from by with without about into over after before under between
through during against among as is are was were be been being it its this that these those their our we you they he she i
me my your his her him them us do does did done not no so than then too very can could should would may might will shall
what which who whom whose why how when where again also more most less least many much several few various some any all both
each every other others another such same different similar certain own particular specific general common main major key
important possible potential new novel recent current existing previous prior next last first second third final early late
latest good better best bad worse worst big bigger biggest small smaller little large larger great high higher highest low lower
long longer short full whole entire single multiple different overall additional further certain able available
one two three four five six seven eight nine ten hundred thousand million billion half zero top only just even still yet
now today yesterday tomorrow here there back never always ever once really actually simply likely
year years month months week weeks hour hours minute minutes decade decades century moment
thing things something anything everything nothing way ways lot lots kind kinds sort sorts type types part parts piece
bit amount list case cases example examples fact end ends start side
person man woman someone anyone everyone nobody guy guys
paper papers article articles post posts piece result results finding findings
approach approaches method methods technique framework experiment experiments evaluation evidence insight insights
contribution contributions implication implications conclusion aim aims objective purpose focus question questions answer
issue issues challenge challenges solution solutions opportunity limitation limitations
impact impacts influence relationship factor factors aspect aspects degree range extent
form forms usage using way performance improvement state-of-the-art sota significantly effectively efficient effective robust comprehensive extensive
proposed propose based used making made get getting go going goes see seeing let know think thinking want say says said
show shows shown review thread comment update updates thanks idea ideas reason reasons sense kind stuff
show hn ask hn tell hn via vs etc e.g i.e et al ie eg pdf video hn part i'm it's don't doesn't isn't can't won't let's
i've we've you're they're what's here's there's didn't wasn't couldn't wouldn't
jan feb mar apr may jun jul aug sep sept oct nov dec january february march april june july august september october
november december monday tuesday wednesday thursday friday saturday sunday
author authors participant participants respondent respondents sample dataset respectively firstly finally furthermore moreover
deep-dive deep dive year-old built-in real-time brief inc net
however therefore thus hence although though while whereas despite""".split())
# no phrase alone and never its first word, but a good last one: "climate change", "Markov decision process"
NOT_ALONE = set("""process processes practice practices analysis people women men time times place places change changes problem problems group line lines day days set sets scale point points need needs work works use uses effect effects""".split())
EDGE |= set("study studies research level levels role roles number numbers".split())
NOT_FIRST = NOT_ALONE | set("e.g i.e thinking using based making getting used let's".split())
NEW = set("york orleans zealand jersey delhi hampshire mexico england urbanism deal haven".split())   # "new" is part of the name
SHORT_OK = set("ai ui ux ar vr xr ml db os js go c r 3d 2d 5g tv ip id uk eu us c++ c# f# gc qa pr ci cd".split())
KEEP_S = set("""analysis basis news physics ethics graphics robotics kubernetes aws status corpus bias canvas access series
species chess class glass gas lens bus plus thesis hypothesis diagnosis synthesis axis crisis emphasis ios macos windows
always vs alias atlas chaos ethos campus virus bonus census focus consensus apparatus stimulus genus nexus tennis economics
mathematics statistics linguistics semantics pragmatics dynamics mechanics analytics optics logistics metrics evals ops
devops mlops genomics haptics electronics politics athletics aerodynamics css dns gps rss sms tls gps https postgres redis
emacs less business mas sparse covid-19 paris texas kansas illinois arkansas las vegas los angeles netherlands stories'
james charles louis chris thomas nvidia's debris bios nios jenkins keras pandas jaws mars venus linus sans kudos tos
lidar's cypress express hermes zeus rails nodejs sas saas paas iaas cms aims das alps wales athens brussels dallas
headquarters means tokyo's homeless wireless lossless serverless stateless seamless process congress progress success
address mass loss cross boss press stress""".split())


def singular(w):
    """The singular of a noun by rule (a short list of words that end in s and stay)."""
    l = w.lower()
    if l in KEEP_S or len(l) <= 3 or not l.endswith("s") or l.endswith(("ss", "us", "is", "'s", "ous")) or w.isupper():
        return w[:-1] if w[-1:] == "s" and w[:-1].isupper() and len(w) > 2 else w   # LLMs, GPUs
    if l.endswith("ies") and len(l) > 4:
        return w if l in ("movies", "series", "species", "cookies", "zombies", "calories") and l == "series" else \
            w[:-1] if l in ("movies", "cookies", "zombies", "calories", "selfies", "indies", "hippies") else w[:-3] + "y"
    if l.endswith(("ches", "shes", "xes", "sses", "zzes")) and l not in ("caches", "niches", "headaches", "axes"):
        return w[:-2]
    return w[:-1]


def key_of(words):
    """The key that joins a phrase's forms: lower case, its last word singular, hyphens as spaces."""
    k = " ".join(list(words[:-1]) + [singular(words[-1])]).lower().replace("'s", "")
    return re.sub(r"\s+", " ", re.sub(r"(?<=\w)-(?=\w)", " ", k)).strip()


def candidates(tokens, tags, max_words, stop):
    """Every candidate of one tagged text: (words, do they end their run?). A run never crosses punctuation."""
    out, run = [], []
    for w, t in [*zip(tokens, tags), (".", "PUNCT")]:
        if t in ("NOUN", "PROPN", "ADJ") and re.search(r"[^\W\d_]", w) and "/" not in w:
            run.append((w, t))
            continue
        if t == "NUM" and run and run[-1][1] == "PROPN":   # a version: "Python 3.14", "Opus 5"
            run.append((w, "VER"))
            continue
        for a in range(len(run)):
            for n in range(1, max_words + 1):
                part = run[a:a + n]
                if len(part) < n:
                    break
                ws = [x for x, _ in part]
                lo = [x.lower() for x in ws]
                last_w, last_t = part[-1]
                if last_t == "ADJ" or part[0][1] == "VER" or lo[0] in NOT_FIRST:
                    continue
                if lo[0] in stop and not (ws[0] == "New" and lo[1:2] and lo[1] in NEW):
                    continue
                if last_t == "VER":
                    if n < 2 or not re.fullmatch(r"\d{1,3}(\.\d{1,2})?", last_w):   # a bare year or sum is no version
                        continue
                elif lo[-1] in stop or singular(last_w).lower() in stop or (len(last_w) < 3 and lo[-1] not in SHORT_OK):
                    continue
                if any(x in stop for x in lo[1:-1]) or len(set(lo)) < n or any("'" in x for x in lo):
                    continue
                if n == 1 and (lo[0] in NOT_ALONE or singular(ws[0]).lower() in NOT_ALONE or len(ws[0]) < 2 or ws[0][0].isdigit() and lo[0] not in SHORT_OK):
                    continue
                out.append((ws, a + n == len(run) or run[a + n][1] == "VER"))
        run = []
    return out


def tagged(texts, batch=128):
    """(tokens, tags) of each text: our words, spaCy's part-of-speech tags."""
    import spacy
    from spacy.tokens import Doc
    nlp = spacy.load("en_core_web_sm", disable=["ner", "parser", "lemmatizer"])

    def docs():
        for t in texts:
            yield Doc(nlp.vocab, words=WORD.findall(t) or ["."])
    for d in nlp.pipe(docs(), batch_size=batch):
        yield [x.text for x in d], [x.pos_ if x.is_alpha or re.search(r"\w", x.text) else "PUNCT" for x in d]


# ---------------- 3 and 4. join, choose ----------------
def coherence(X, rows):
    """The mean cosine between two items of a set (rows of unit vectors less their common mean)."""
    n = len(rows)
    s = X[rows].sum(0)
    return float((s @ s - n) / (n * (n - 1))) if n > 1 else 0.0


def lower_form(c):
    """The written form to show: the commonest, unless the same words in lower case are a fair share of all (a headline
    writes Every Word With A Capital)."""
    best, n = c.most_common(1)[0]
    low = collections.Counter({k: v for k, v in c.items() if k == k.lower()})
    if best != best.lower() and low:
        k, v = low.most_common(1)[0]
        if v >= 0.2 * sum(c.values()):
            return k
    return best


def choose(per_item, P, X=None, order=None):
    """per_item: {item id: [(words, do they end their run?)]}. Returns [(key, display, [ids])] by the rules at the top, and a count of what
    each rule left out. X: their vectors, rows in `order` (item ids); without them the coherence rule is skipped."""
    N = len(per_item)
    lo, hi = int(P.get("min_items", 4)), max(int(P.get("min_items", 4)), float(P.get("max_share", 0.25)) * N)
    drop = {key_of(d.split()) for d in P.get("drop") or []}
    ids, form = collections.defaultdict(set), collections.defaultdict(collections.Counter)
    ends = collections.defaultdict(set)
    for i, cands in per_item.items():
        for ws, at_end in cands:
            k = key_of(ws)
            if k:
                ids[k].add(i)
                if at_end:
                    ends[k].add(i)
                form[k][" ".join(ws)] += 1
    out = collections.Counter(seen=len(ids))
    df1 = {k: len(v) for k, v in ids.items()}
    keep = {}
    for k, v in ids.items():
        if len(v) < lo:
            out["too few items"] += 1
        elif " " not in k and len(v) < int(P.get("min_items_single", lo)):
            out["too few items"] += 1
        elif len(v) > hi:
            out["too many items"] += 1
        elif " " not in k and len(ends[k]) < 0.25 * len(v):
            out["only the start of longer phrases"] += 1
        elif k in drop:
            out["dropped by name"] += 1
        else:
            keep[k] = v
    for k in [k for k in keep if " " in k]:   # its words together more often than chance: log2 of observed over expected
        ws = k.split()
        a, b = df1.get(" ".join(ws[:-1])) or df1.get(ws[0]), df1.get(ws[-1])
        if a and b and math.log2(len(keep[k]) * N / (a * b)) < float(P.get("min_bond", 1.0)):
            del keep[k]
            out["its words meet by chance"] += 1
    if X is not None:
        import numpy as np
        row = {i: n for n, i in enumerate(order)}
        Y = X - X.mean(0)
        Y /= np.linalg.norm(Y, axis=1, keepdims=True)
        close = {k: coherence(Y, [row[i] for i in sorted(v)]) for k, v in keep.items()}
        single = sorted(c for k, c in close.items() if " " not in k)
        bar = single[int(float(P.get("general_share", 0.2)) * len(single))] if len(single) > 20 else -1.0
        for k in list(keep):
            if close[k] < (bar / 2 if " " in k else bar):
                del keep[k]
                out["in items about anything"] += 1
    for k in sorted(keep, key=lambda k: -len(k.split())):   # a shorter phrase that a longer one nearly replaces
        if k not in keep:
            continue
        ws = k.split()
        for n in range(1, len(ws)):
            for a in range(len(ws) - n + 1):
                s = " ".join(ws[a:a + n])
                if s in keep and len(keep[s] & keep[k]) >= float(P.get("absorb", 0.75)) * len(keep[s]):
                    del keep[s]
                    out["inside a longer phrase"] += 1
    rows = [(k, lower_form(form[k]), sorted(v)) for k, v in keep.items()]
    rows.sort(key=lambda r: (-len(r[2]), r[0]))
    out["kept"] = len(rows)
    return rows, dict(out)
