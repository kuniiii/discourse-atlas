"""Step 1 of the phrase vocabulary: candidate phrases by code.

Noun chunks from spaCy (en_core_web_sm) over each item's title and text (talks: title only, speakers stripped;
news: title without HN points plus the post; papers: title and abstract; YC: one-liner and description, not the
name). Each chunk is trimmed of leading determiners, pronouns and stop words and cut to its last four words; then
every right-anchored part of it is a candidate ("large language model agents" gives "agents", "model agents",
"language model agents", "large language model agents"), so each phrase keeps its head noun. The head word is
singularised by rule so "agents" and "agent" count together. Writes corpus/work/candidates.json with document
frequency per lens and the item ids, keeping phrases in 3 or more items.

  .venv/bin/python -I scripts/corpus/phrase_candidates.py             all items: corpus/work/candidates.json
  .venv/bin/python -I scripts/corpus/phrase_candidates.py --add-new   items newer than the candidates join the
                                       reviewed candidates they hold, in labels/candidates_merged.json (add_new)
"""
import json, os, re, sys, collections
import spacy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rich_text import phrase_text  # noqa: E402  the one text recipe for the phrase steps

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORD = re.compile(r"[a-z0-9][a-z0-9\-\+\.']*[a-z0-9\+]|[a-z0-9]")
LEAD_STOP = set("""a an the this that these those our their its his her my your we they it i you he she them us
such each every any some many most more much several various both all other another own same few new novel
first second third one two three four five six seven eight nine ten its' how what which who whose why when where
there here also only even just very well e.g. i.e. etc via vs current existing different specific particular
potential possible key main major certain additional further prior previous recent""".split())
DROP_HEAD = set("""way ways thing things lot lots part parts kind kinds type types number numbers set sets
use uses case cases end ones one time times year years day days people person someone something anything everything
nothing paper papers work works study studies approach approaches result results finding findings insight insights
implication implications contribution contributions aspect aspects factor factors issue issues question questions
need needs level levels range form forms order example examples effect effects role roles impact impacts
challenge challenges opportunity opportunities direction directions area areas field fields context contexts
understanding knowledge process processes practice practices method methods participant participants user users
s t don won isn doesn can't let's""".split())
KEEP_S = set("analysis basis news process physics ethics graphics robotics kubernetes aws status corpus bias canvas access "
             "series species chess class glass gas lens bus plus thesis hypothesis diagnosis synthesis axis crisis "
             "emphasis ios macos windows always perhaps vs alias atlas chaos ethos campus virus bonus census focus "
             "consensus apparatus stimulus genus radius nexus tennis economics mathematics statistics linguistics "
             "semantics pragmatics dynamics mechanics analytics optics logistics metrics evals ops devops mlops llmops "
             "aiops genomics haptics electronics".split())


def singular(w):
    if w in KEEP_S or len(w) <= 3 or not w.endswith("s") or w.endswith(("ss", "us", "is", "'s")):
        return w
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith(("ches", "shes", "xes", "sses", "zes")):
        return w[:-2]
    return w[:-1]


def chunk_keys(doc, r, names):
    """The candidate keys of one parsed item, each with the surface form it came from (in order, keys repeat)."""
    out = []
    for ch in doc.noun_chunks:
        toks = WORD.findall(ch.text.lower())
        while toks and (toks[0] in LEAD_STOP or toks[0].isdigit()):
            toks = toks[1:]
        toks = [t for t in toks if t not in ("'s",)]
        if not toks:
            continue
        toks = toks[-4:]
        head = singular(toks[-1])
        if head in DROP_HEAD or head in LEAD_STOP or len(head) < 2 or head.isdigit():
            continue
        for k in range(1, len(toks) + 1):
            part = toks[-k:]
            if part[0] in LEAD_STOP or part[0].isdigit():
                continue
            key = " ".join(part[:-1] + [head])
            if key in names and r["lens"] == "yc":
                continue
            out.append((key, " ".join(part)))
    return out


def yc_names(items):
    return {r["title"].lower() for r in items if r["lens"] == "yc"}


def main():
    items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
    names = yc_names(items)
    nlp = spacy.load("en_core_web_sm", disable=["ner"])
    df = collections.defaultdict(lambda: collections.Counter())
    wdf = collections.Counter()  # weighted floor: arXiv and HN items count CAP / stream size, twins 0 (sources-history.md)
    ids = collections.defaultdict(set)
    surface = collections.defaultdict(collections.Counter)
    texts = [phrase_text(r).replace("’", "'")[:6000] for r in items]
    for r, doc in zip(items, nlp.pipe(texts, batch_size=64)):
        seen = set()
        for key, surf in chunk_keys(doc, r, names):
            if key not in seen:
                seen.add(key)
                df[key][r["lens"]] += 1
                wdf[key] += r.get("pool_weight", 1.0)
                ids[key].add(r["id"])
            surface[key][surf] += 1
    out = []
    for key, c in df.items():
        tot = sum(c.values())
        if wdf[key] >= 3:
            out.append({"key": key, "display": surface[key].most_common(1)[0][0], "n_words": len(key.split()),
                        "head": key.split()[-1], "df": tot, "df_lens": dict(c), "ids": sorted(ids[key])})
    out.sort(key=lambda x: -x["df"])
    json.dump(out, open(os.path.join(ROOT, "corpus", "work", "candidates.json"), "w"), ensure_ascii=False)
    print(len(out), "candidates;", collections.Counter(x["n_words"] for x in out))
    for x in out[:40]:
        print(x["df"], x["display"], x["df_lens"])


def add_new():
    """Items that came after the candidates were made (no id in labels/candidates_merged.json, e.g. the podcasts added
    on 5 Dec 2026) gain the candidates they hold, by the same noun-chunk rule. Only keys that are candidates already
    take new ids (those have the model's review); a key found only in the new items would be unreviewed and not kept,
    so it is not added. df and df_lens are recounted for the candidates that grew. The new ids go into
    labels/id-keys.json (idkeys.add), since candidates_merged.json is id-keyed."""
    import idkeys, paths
    path = os.path.join(paths.LABELS, "candidates_merged.json")
    cands = json.load(open(path))
    items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
    have = {i for c in cands for i in c["ids"]} | set(idkeys.load())
    new = [r for r in items if r["id"] not in have]
    by_key = {c["key"]: c for c in cands}
    nlp = spacy.load("en_core_web_sm", disable=["ner"])
    texts = [phrase_text(r).replace("’", "'")[:6000] for r in new]
    names, grew, added = yc_names(items), set(), 0
    for r, doc in zip(new, nlp.pipe(texts, batch_size=64)):
        for key in dict.fromkeys(k for k, _ in chunk_keys(doc, r, names)):
            c = by_key.get(key)
            if c and r["id"] not in c["ids"]:
                c["ids"].append(r["id"]); c["df_lens"][r["lens"]] = c["df_lens"].get(r["lens"], 0) + 1
                c["df"] += 1; grew.add(key); added += 1
    for key in grew:
        by_key[key]["ids"].sort()
    json.dump(cands, open(path, "w"), ensure_ascii=False)
    n = idkeys.add([(r["id"], r["key"]) for r in new])
    print(f"{len(new)} new items; {added} candidate memberships added to {len(grew)} candidates; {n} ids added to id-keys.json")


if __name__ == "__main__":
    add_new() if "--add-new" in sys.argv else main()
