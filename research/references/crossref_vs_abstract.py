"""Do references name companies that the abstract does not? On the Crossref sample (cache only, no fetch): for each
paper whose reference list has a web page of a company, is that company or its product named in title or abstract?"""
import collections, glob, json, re
from common import *
its = {it["id"]: it for it in items()}
V = {r["doi"]: r["id"] for r in json.load(open(os.path.join(OUT, "oa-venue.json")))}
CO = {"OpenAI": (r"openai\.com|chatgpt\.com", r"openai|chatgpt|gpt-?\d|\bgpt\b|dall-?e|sora|whisper|codex"),
      "Anthropic": (r"anthropic\.com|claude\.ai|claude\.com", r"anthropic|claude"),
      "Google": (r"google\.com|deepmind\.google|ai\.google|blog\.google", r"google|gemini|bard|android|youtube|deepmind"),
      "Microsoft": (r"microsoft\.com", r"microsoft|copilot|hololens|azure|\bword\b|excel|teams|powerpoint"),
      "Apple": (r"apple\.com", r"apple|iphone|vision pro|siri|ios\b|watch"),
      "Meta": (r"meta\.com|facebook\.com|oculus\.com", r"\bmeta\b|quest|instagram|facebook|llama|oculus|whatsapp"),
      "GitHub": (r"github\.com/features|github\.blog|docs\.github\.com|copilot\.github", r"github|copilot")}
n = 0; cite = collections.Counter(); silent = collections.Counter(); ex = []
for f in glob.glob(os.path.join(CACHE, "crossref", "*.json")):
    for w in json.load(open(f))["message"]["items"]:
        i = V.get(w["DOI"].lower())
        if not i or not w.get("reference"):
            continue
        n += 1
        t = ((its[i].get("title") or "") + " " + (its[i].get("text") or "")).lower()
        blob = " ".join((x.get("unstructured") or "") for x in w["reference"] if not x.get("DOI")).lower()
        for c, (u, name) in CO.items():
            if re.search(r"https?://[^\s]*(" + u + ")", blob):
                cite[c] += 1
                if not re.search(name, t):
                    silent[c] += 1
                    if len(ex) < 12:
                        m = re.search(r"[^.]{0,80}https?://[^\s]*(?:" + u + r")[^\s]*", blob)
                        ex.append((c, i, its[i]["title"][:80], m.group(0)[-150:] if m else ""))
J = dict(papers=n, papers_citing_a_page_of={c: cite[c] for c in CO}, of_which_abstract_does_not_name_it={c: silent[c] for c in CO},
         total_links=sum(cite.values()), total_not_in_abstract=sum(silent.values()), examples=ex)
json.dump(J, open(os.path.join(OUT, "crossref_vs_abstract.json"), "w"), ensure_ascii=False, indent=1)
for k, v in J.items():
    if k != "examples":
        print(k, ":", v)
for e in ex:
    print("   ", e)
