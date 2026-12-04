"""(b) Products and companies named in text. No fetch. Uses the corpus's own typed phrases (product, org) and exact
matching of YC company names. Writes out/names_local.json."""
import collections, json, re, random
from common import *

its = items(); by_id = {it["id"]: it for it in its}; idx = {it["id"]: i for i, it in enumerate(its)}
LENS = {it["id"]: it["lens"] for it in its}
P = json.load(open(os.path.join(ROOT, "corpus", "phrases.json")))["phrases"]
IP = json.load(open(os.path.join(ROOT, "corpus", "item_phrases.json")))
PT = {p["key"]: p for p in P if p.get("keep")}
J = {}

def full(it):
    return (it.get("title") or "") + ". " + (it.get("text") or "")

# 1. how many items already carry a product or organisation phrase
row = {}
for lens in ("research", "talks", "news", "yc", "podcasts"):
    ids = [it["id"] for it in its if it["lens"] == lens]
    hasp = sum(1 for i in ids if any(PT.get(k, {}).get("type") == "product" for k in IP.get(i, [])))
    haso = sum(1 for i in ids if any(PT.get(k, {}).get("type") == "org" for k in IP.get(i, [])))
    either = sum(1 for i in ids if any(PT.get(k, {}).get("type") in ("product", "org") for k in IP.get(i, [])))
    row[lens] = dict(items=len(ids), with_product=hasp, with_org=haso, with_either=either, share_either=round(either / len(ids), 3))
J["items_with_named_things"] = row
print("items that carry a product or organisation phrase (the corpus's own typed phrases):")
for k, v in row.items():
    print("  ", k, v)

prod = [p for p in PT.values() if p["type"] in ("product", "org")]
cross = [p for p in prod if p["df_lens"].get("research", 0) >= 3 and sum(1 for l, c in p["df_lens"].items() if l != "research" and c >= 3) >= 1]
J["named_things"] = dict(kept=len(prod), in_research_3plus=sum(1 for p in prod if p["df_lens"].get("research", 0) >= 3),
                         in_research_and_another_lens_3plus=len(cross))
print("product and org phrases:", J["named_things"])
pairs = sum(1 for i, ks in IP.items() if LENS.get(i) == "research" for k in ks if PT.get(k, {}).get("type") in ("product", "org"))
J["research_item_to_named_thing_links"] = pairs
print("research item -> product/org links:", pairs)

# 2. ambiguity of names that are also words: capitalised inside a sentence against lower case, research text
amb = {}
for name in ["Cursor", "Claude", "Notion", "Copilot", "Gemini", "Bolt", "Devin", "Lovable", "Replit", "Warp", "Windsurf", "Linear", "Flash",
             "Meta", "Apple", "Ramp", "Slack", "Excel", "Fable", "Rust", "Whisper", "Sora", "Llama", "Manus", "Perplexity"]:
    cap = low = 0; capx = []
    for it in its:
        if it["lens"] != "research":
            continue
        t = full(it)
        c = len(re.findall(r"(?<![.!?:]\s)(?<!^)\b" + name + r"\b", t))
        l = len(re.findall(r"\b" + name.lower() + r"\b", t))
        cap += c > 0; low += l > 0
    amb[name] = dict(research_items_capitalised_mid_sentence=cap, research_items_lower_case_word=low,
                     phrase_type=PT.get(name.lower(), {}).get("type"), phrase_df_research=PT.get(name.lower(), {}).get("df_lens", {}).get("research"))
J["ambiguity"] = amb
print("names that are also words (research text): capitalised mid-sentence | lower-case word | phrase type | phrase count in research")
for k, v in amb.items():
    print(f"   {k:11s} {v['research_items_capitalised_mid_sentence']:5d} {v['research_items_lower_case_word']:5d}  {v['phrase_type']}  {v['phrase_df_research']}")

# the 'cursor' phrase in research: product or pointer?
cur = [i for i in PT["cursor"]["ids"] if LENS.get(i) == "research"] if "cursor" in PT else []
J["cursor_in_research"] = [dict(id=i, title=by_id[i]["title"][:100], snippet=(re.search(r".{60}\b[Cc]ursors?\b.{60}", full(by_id[i])) or [None])[0]) for i in cur]
print("research items with the product phrase 'cursor':")
for r in J["cursor_in_research"]:
    print("   ", r["id"], "|", r["title"][:70], "|", r["snippet"])

# 3. YC company names in the text of the other lenses: exact, case-sensitive, whole word
words = set(w.strip().lower() for w in open("/usr/share/dict/words")) if os.path.exists("/usr/share/dict/words") else set()
yc = [it for it in its if it["lens"] == "yc"]
namec = collections.Counter(it["title"].strip() for it in yc)
names = [n for n, c in namec.items() if c == 1 and len(n) >= 3]
is_word = {n: (n.lower() in words or all(w.lower() in words for w in n.split())) for n in names}
others = [it for it in its if it["lens"] != "yc"]
texts = {it["id"]: full(it) for it in others}
big = "\n".join(texts.values())
present = [n for n in names if n in big]
hits = collections.defaultdict(list)
for n in present:
    rx = re.compile(r"(?<![\w-])" + re.escape(n) + r"(?![\w-])")
    for i, t in texts.items():
        if rx.search(t):
            hits[n].append(i)
tot = sum(len(v) for v in hits.values())
tot_word = sum(len(v) for n, v in hits.items() if is_word[n])
J["yc_names"] = dict(names_tried=len(names), names_that_are_dictionary_words=sum(is_word.values()), names_found=len(hits), links=tot,
                     links_from_dictionary_word_names=tot_word, links_from_other_names=tot - tot_word,
                     by_lens_other_names=collections.Counter(LENS[i] for n, v in hits.items() if not is_word[n] for i in v),
                     top_names=[(n, len(v), is_word[n]) for n, v in sorted(hits.items(), key=lambda x: -len(x[1]))[:40]])
print("YC names in other lenses' text:", {k: v for k, v in J["yc_names"].items() if k != "top_names"})
print("   most matched:", J["yc_names"]["top_names"])
random.seed(7)
flat = [(n, i) for n, v in hits.items() if not is_word[n] for i in v]
samp = random.sample(flat, min(40, len(flat)))
J["yc_name_sample"] = []
print("   40 random links from names that are not dictionary words (for a hand check):")
for n, i in samp:
    yi = next(y for y in yc if y["title"].strip() == n)
    m = re.search(r".{0,70}(?<![\w-])" + re.escape(n) + r"(?![\w-]).{0,70}", texts[i].replace("\n", " "))
    r = dict(name=n, yc_one_liner=(yi.get("one_liner") or "")[:80], item=i, lens=LENS[i], context=m.group(0) if m else "")
    J["yc_name_sample"].append(r)
    print("    ", n, "[", r["yc_one_liner"], "] <-", i, r["lens"], "|", r["context"])

# 4. HN title equals a paper title (a story about a corpus paper under another URL)
def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()
rt = {norm(it["title"]): it["id"] for it in its if it["lens"] == "research" and len(norm(it["title"])) > 25}
same = [(it["id"], rt[norm(re.sub(r"\s*\[pdf\]|\s*\(\d{4}\)", "", it["title"]))]) for it in its
        if it["lens"] == "news" and norm(re.sub(r"\s*\[pdf\]|\s*\(\d{4}\)", "", it["title"])) in rt]
J["hn_title_is_paper_title"] = [(a, b, by_id[a]["title"]) for a, b in same]
print("HN stories whose title is a corpus paper's title:", len(same), [by_id[a]["title"][:60] for a, b in same][:8])

json.dump(J, open(os.path.join(OUT, "names_local.json"), "w"), ensure_ascii=False, indent=1, default=str)
