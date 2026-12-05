"""Step 3: the phrase vocabulary, from the code candidates and the model's review.

Inputs: areas/ai-discourse/labels/candidates_merged.json (code), labels/review-out-*.tsv (a model's types and merges).
Fixes by code: a few heads the plural rule broke (HEADFIX), and "X of Y" phrases the noun chunker cannot see (OF).
Writes corpus/phrases.json: one row per phrase with its type (as reviewed by a model), the items that contain it,
counts per lens / half-year / quarter, and its place in the hierarchy (head parent: the shorter phrase it ends with,
"coding agent" -> "agent"; modifier parent: the shorter phrase it starts with, "harness engineering" -> "harness").
"""
import csv, json, os, re, sys, collections

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rich_text import phrase_text  # noqa: E402  the one text recipe for the phrase steps

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402  the area: areas/<name>/ (--area or DAP_AREA; default ai-discourse)
W = paths.out("work")
LABELS = paths.LABELS  # committed model and human answers (pipeline/DESIGN.md step 2)
# The area's phrase fixes (HEADFIX, FIX_KEYS, OF, TYPE_FIX, SYNONYMS, ACR, the self-name rules and the disambiguation
# rules) live in areas/<area>/lexicon/phrase-fixes.yaml; what they mean is written there.
LEX_PATH = os.path.join(paths.LEXICON, "phrase-fixes.yaml")


def lexicon(path=LEX_PATH):
    import yaml
    if not os.path.exists(path):
        sys.exit(f"{paths.rel(path)} is missing: the area's phrase fixes (an empty mapping is allowed)")
    return yaml.safe_load(open(path)) or {}


LEX = lexicon()
HEADFIX = LEX.get("headfix") or {}
FIX_KEYS = LEX.get("fix_keys") or {}
OF = LEX.get("of_phrases") or {}
KEEP = {"topic", "product", "method", "org"}  # person names are not kept (no speaker names in the vocabulary)
TYPE_FIX = LEX.get("type_fix") or {}
SYNONYMS = LEX.get("synonyms") or {}
ACR = set((LEX.get("acronyms") or "").split())
SELF_NAMES = re.compile(LEX["self_names"]) if LEX.get("self_names") else None
SELF_TOPICS = re.compile(LEX["self_topics"]) if LEX.get("self_topics") else None
DISAMBIGUATE = LEX.get("disambiguate") or []


def pretty(display):
    out = []
    for w in display.split():
        b = w[:-1] if w.endswith("s") and w[:-1] in ACR else w
        out.append(b.upper() + ("s" if b != w else "") if b in ACR else w)
    return " ".join(out)


def keeps_meaning(rule, r):
    """A disambiguate rule (lexicon/phrase-fixes.yaml) on one item: does its text carry the wanted meaning? The pattern
    must match the item's phrase text (case-sensitive); for the rule's `near` lenses a context pattern must also match
    within `chars` characters of a hit."""
    t = phrase_text(r)
    hits = list(re.finditer(rule["pattern"], t))
    near = rule.get("near")
    if not near or r["lens"] not in near.get("lenses", []):
        return bool(hits)
    ctx, n = re.compile(near["pattern"]), int(near.get("chars", 100))
    return any(ctx.search(t[max(0, m.start() - n):m.end() + n]) for m in hits)


def phrase_rx(key):
    w = key.split()
    last = w[-1]
    tail = (re.escape(last[:-1]) + r"(?:y|ies)") if last.endswith("y") else (re.escape(last) + r"(?:s|es)?")
    return re.compile(r"(?<![a-z0-9])" + r"[\s\-]+".join([re.escape(x) for x in w[:-1]] + [tail]) + r"(?![a-z0-9])")


def fix_key(k):
    if k in FIX_KEYS:
        return FIX_KEYS[k]
    w = k.split()
    if w[-1] in HEADFIX and w[-1] != HEADFIX[w[-1]] and not (w[-1] == "live" and len(w) == 1):
        w[-1] = HEADFIX[w[-1]]
    return " ".join(w)


def main():
    from preflight import need
    need("build_phrases.py", [(paths.out_rel("items.jsonl"), "make corpus"), (f"{paths.rel(paths.LABELS)}/candidates_merged.json", "committed (phrase_candidates.py and the review make it)"),
                              (f"{paths.rel(paths.LABELS)}/review-out-*.tsv", "committed: the model's phrase review")])
    items = {json.loads(l)["id"]: json.loads(l) for l in open(paths.out("items.jsonl"))}
    cands = json.load(open(os.path.join(LABELS, "candidates_merged.json")))
    # candidates_merged.json lists items by positional id: stop if an id now names another item
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import idkeys
    idkeys.check([(i, items[i]["key"] if i in items else None) for i in sorted({i for c in cands for i in c["ids"]})],
                 "labels/candidates_merged.json")
    for c in cands:   # an item that has left the corpus (a dropped source) leaves its candidates too
        c["ids"] = [i for i in c["ids"] if i in items]
    rev = {}
    import glob
    for f in sorted(glob.glob(os.path.join(LABELS, "review-out-*.tsv"))):  # first round 1..4, then new1..N for later sources
        for row in list(csv.reader(open(f), delimiter="\t"))[1:]:
            rev[row[0]] = {"type": row[1], "merge": row[2] if len(row) > 2 else "", "note": row[3] if len(row) > 3 else ""}
    P = {}
    for c in cands:
        r = rev.get(c["key"]) or {"type": "unreviewed", "merge": "", "note": "new after the review; not kept"}
        P[c["key"]] = {"key": c["key"], "display": c["display"], "type": r["type"], "merge": r["merge"], "note": r["note"],
                       "ids": set(c["ids"]), "variants": list(c.get("variants", []))}
    for k, t in TYPE_FIX.items():
        if k in P:
            P[k]["type"] = t
    for a, b in SYNONYMS.items():
        if a in P and b in P and not P[a]["merge"]:
            P[a]["merge"] = b
            P[b]["note"] = "synonyms merged by code: " + a
    # "X of Y" phrases by regex on title and text (hyphenated forms count too)
    for k, typ in OF.items():
        rx = re.compile(r"\b" + r"[\s\-]".join(map(re.escape, k.split())) + r"s?\b", re.I)
        ids = {i for i, it in items.items() if rx.search(" ".join(x for x in (it["title"], it.get("one_liner"), it.get("text")) if x))}
        if sum(items[i].get("pool_weight", 1.0) for i in ids) >= 3:  # weighted floor, as for every candidate
            P[k] = {"key": k, "display": k, "type": typ, "merge": "", "note": "X of Y phrase, added by code", "ids": ids, "variants": []}
    # follow merges to their end, union ids into the target
    def final(k, seen=()):
        m = P[k]["merge"]
        return k if not m or m not in P or m in seen else final(m, seen + (k,))
    for k in list(P):
        t = final(k)
        if t != k:
            P[t]["ids"] |= P[k]["ids"]
            P[t]["variants"] += [P[k]["display"]] + P[k]["variants"]
            P[k]["merged_into"] = t
    # head fixes: rename keys, merging on collision
    out = {}
    for k, p in P.items():
        if p.get("merged_into"):
            continue
        nk = fix_key(k)
        if nk in out:
            out[nk]["ids"] |= p["ids"]; out[nk]["variants"].append(p["display"])
        else:
            p = dict(p, key=nk)
            if nk != k and p["display"].lower().replace("-", " ") == k.replace("-", " "):
                p["display"] = nk
            out[nk] = p
    # recount multi-word kept phrases by text match, so a phrase used as a modifier counts too
    # ("virtual reality headset" counts for "virtual reality"); the noun-chunk ids stay, matches are added
    texts = {i: phrase_text(it).lower() for i, it in items.items()}
    merged_from = collections.defaultdict(list)  # target key -> multi-word keys merged into it ("large language model" -> "llm")
    for k0, p0 in P.items():
        if p0.get("merged_into") and " " in k0:
            merged_from[fix_key(p0["merged_into"])].append(k0)
    added = 0
    for k, p in out.items():
        if p["type"] in KEEP:
            for form in ([k] if " " in k else []) + merged_from.get(k, []):
                first = form.split()[0]
                rx = phrase_rx(form)
                hits = {i for i, t in texts.items() if first in t and rx.search(t)}
                added += len(hits - p["ids"])
                p["ids"] |= hits
    print("ids added by text match:", added)
    for p in out.values():
        p["display"] = pretty(p["display"])
    # a phrase found only in podcasts must appear in two shows, or it is one show's own boilerplate
    n_pod_only = 0
    for k, p in out.items():
        lenses = {items[i]["lens"] for i in p["ids"]}
        if lenses == {"podcasts"} and len({items[i]["source"] for i in p["ids"]}) < 2 and p["type"] in KEEP:
            p["type"], p["note"] = "generic", "podcast-only phrase from a single show"
            n_pod_only += 1
    print("podcast-only phrases from one show, not kept:", n_pod_only)
    # a reviewed phrase whose every item has left the corpus (a dropped source) has nothing to stand for
    n_empty = 0
    for k, p in out.items():
        if not p["ids"] and p["type"] in KEEP:
            p["type"], p["note"] = "generic", "no item left in the corpus"
            n_empty += 1
    print("kept phrases with no item left, not kept:", n_empty)
    # names of a show, its sponsors and its host: an org or product phrase whose spoken items come mostly from one
    # show (or one conference) is that source talking about itself, not a subject
    n_self = 0
    for k, p in out.items():
        if p["type"] in ("org", "product", "topic"):
            sp = [items[i] for i in p["ids"] if items[i]["lens"] in ("podcasts", "talks")]
            src = collections.Counter(it.get("source_group") or it["source"] for it in sp if it["lens"] == "podcasts" or it.get("taken_whole"))
            selfname = SELF_NAMES is not None and SELF_NAMES.search(k)
            if selfname or (sp and src and src.most_common(1)[0][1] > 0.5 * len(p["ids"]) and (p["type"] != "topic" or (SELF_TOPICS is not None and SELF_TOPICS.search(k)))):
                p["type"], p["note"] = "generic", "names its own show, conference or sponsor"
                n_self += 1
    print("show, conference or sponsor names, not kept:", n_self)
    # phrases with two meanings (lexicon disambiguate rules; "cursor", the AI code editor, also caught the mouse pointer)
    for rule in DISAMBIGUATE:
        k = rule["key"]
        if k in out and out[k]["type"] == rule.get("type", out[k]["type"]):
            before = set(out[k]["ids"])
            keep = {i for i in before if keeps_meaning(rule, items[i])}
            out[k]["ids"] = keep
            print(f"{k} as {rule.get('meaning', 'the wanted meaning')}:", len(keep), "of", len(before), "items; dropped:", sorted(before - keep))
    # counts and hierarchy
    periods = sorted({it["period"] for it in items.values()})
    denom = collections.Counter((it["lens"], it["period"]) for it in items.values())
    rows = []
    keys = set(out)
    solid = {k for k, p in out.items() if p["type"] != "fragment"}  # fragments are never parents
    for k, p in out.items():
        ids = sorted(p["ids"], key=lambda i: (i[0], int(re.sub(r"\D", "", i) or 0)))
        lens = collections.Counter(items[i]["lens"] for i in ids)
        lp = collections.Counter(f"{items[i]['lens']}|{items[i]['period']}" for i in ids)
        lq = collections.Counter(f"{items[i]['lens']}|{items[i]['quarter']}" for i in ids)
        w = k.split()
        head_parent = next((" ".join(w[j:]) for j in range(1, len(w)) if " ".join(w[j:]) in solid), None)
        mod_parent = next((" ".join(w[:j]) for j in range(len(w) - 1, 0, -1) if " ".join(w[:j]) in solid), None)
        rows.append({"key": k, "display": p["display"], "type": p["type"], "keep": p["type"] in KEEP, "words": len(w),
                     "head": w[-1], "head_parent": head_parent, "mod_parent": mod_parent, "df": len(ids),
                     "df_lens": dict(lens), "by_period": dict(lp), "by_quarter": dict(lq),
                     "variants": sorted(set(v for v in p["variants"] if v != p["display"]))[:12],
                     "note": p["note"], "ids": ids})
    kids_head, kids_mod = collections.defaultdict(list), collections.defaultdict(list)
    for r in rows:
        if r["head_parent"]:
            kids_head[r["head_parent"]].append(r["key"])
        if r["mod_parent"]:
            kids_mod[r["mod_parent"]].append(r["key"])
    by = {r["key"]: r for r in rows}
    for r in rows:
        r["children_head"] = sorted(kids_head[r["key"]], key=lambda k: -by[k]["df"])
        r["children_mod"] = sorted(kids_mod[r["key"]], key=lambda k: -by[k]["df"])
    rows.sort(key=lambda r: -r["df"])
    json.dump({"made_by": "code (spaCy noun chunks, rules) with types and merges reviewed by a model (Claude Opus, 1 Dec 2026)",
               "periods": periods, "items_per_lens_period": {f"{a}|{b}": n for (a, b), n in sorted(denom.items())},
               "phrases": rows}, open(paths.out("phrases.json"), "w"), ensure_ascii=False)
    ip = collections.defaultdict(list)
    for r in rows:
        if r["keep"]:
            for i in r["ids"]:
                ip[i].append(r["key"])
    json.dump(ip, open(paths.out("item_phrases.json"), "w"), ensure_ascii=False)
    tc = collections.Counter(r["type"] for r in rows)
    print(len(rows), "phrases", dict(tc), "| items with a kept phrase:", len(ip), "of", len(items))
    for k in ["agent", "harness", "engineering", "chatbot", "haptic"]:
        if k in by:
            r = by[k]
            print(f"\n{k} ({r['type']}, {r['df']}): head-children", [(c, by[c]["df"], by[c]["type"][:3]) for c in r["children_head"][:14]],
                  "\n   modifier-children", [(c, by[c]["df"]) for c in r["children_mod"][:8]])


if __name__ == "__main__":
    main()
