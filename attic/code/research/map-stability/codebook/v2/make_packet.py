#!/usr/bin/env python3
"""Write a persona packet: a codebook edition, its stats and real examples, from ../data.json.
Every number comes from data.json (built by ../build.py from Jev's answers).

  python make_packet.py            personas/packet.md from out/data-before-v2.json (v1, the first round)
  python make_packet.py v2         personas/packet-v2.md from ../data.json (the final persona pass)"""
import base64, json, pathlib, random, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
ED = sys.argv[1] if len(sys.argv) > 1 else "v1"
if ED == "v1":
    D = json.load(open(HERE / "out" / "data-before-v2.json"))
else:
    A = json.load(open(HERE.parent / "data.json"))
    D = dict(A, **A["ed"][ED]); D["meta"] = dict(A["meta"], **A["ed"][ED]["meta"]); D["dots"] = dict(A["dots"], **A["ed"][ED]["dots"])
RG, H, K = D["regions"], D["head"], len(D["regions"])
N = H["n"]
dots = D["dots"]
P = np.frombuffer(base64.b64decode(dots["p"]), np.uint8).reshape(N, K + 1) / 200
ST = D["streams"]
opts = D["options"]


def line(k, n=3):
    o = np.argsort(-P[k])[:n]
    pr = ", ".join(f"{opts[r] if r < K else 'None'} {P[k, r]:.2f}" for r in o)
    return f"- [{ST[dots['st'][k]]}, {D['sources'][dots['s'][k]]}] {dots['t'][k]}  \n  (Jev: {pr})"


out = [f"# Persona packet: the atlas's {K} written regions (codebook {ED})", "",
       "The AI discourse atlas maps what AI builders and HCI researchers say about AI interfaces, products and design, "
       "as one map. Its corpus: 16,967 items from 1 Jan 2025 to 30 Nov 2026: 1,539 AI Engineer conference talks "
       "(and design conference talks), 2,867 HCI venue papers (CHI, UIST, CSCW/PACM HCI, IUI, DIS, C&C), 6,359 arXiv "
       "HCI preprints, 4,696 Hacker News stories about AI, 1,322 Y Combinator AI companies, 184 podcast episodes. "
       f"Counted as {N:,} works (preprints of a venue paper share its dot). On the map, arXiv and HN are capped to 1,500 each "
       "('pooled'), so no single source dominates.", "",
       f"The map's regions are a written codebook: {K} regions plus 'None of these'. A classifier (Jev) reads each work "
       "(title, first 600 characters, key points) and gives a probability per region. The question it is asked:", "",
       f"> {D['meta']['instruction']}", "",
       "## Headline", "",
       f"- Clear home (top region p >= 0.7): {H['clear']:,} works ({100*H['clear']/N:.1f}%)",
       f"- Split between two (top two together >= 0.8): {H['split']:,} ({100*H['split']/N:.1f}%)",
       f"- Leaning (top 0.5 to 0.7): {H['lean']:,} ({100*H['lean']/N:.1f}%)",
       f"- No clear home (top < 0.5, not split): {H['nohome']:,} ({100*H['nohome']/N:.1f}%)",
       f"- 'None of these' on top: {H['none']:,} ({100*H['none']/N:.1f}%)", "",
       f"## The {K} regions, with stats and real examples", ""]
for i, r in enumerate(RG):
    tot = sum(r["raw"])
    mix = ", ".join(f"{ST[s]} {100*v/tot:.0f}%" for s, v in enumerate(r["raw"]) if v)
    ptot = sum(r["pool"])
    pmix = ", ".join(f"{ST[s]} {100*v/ptot:.0f}%" for s, v in enumerate(r["pool"]) if v)
    out += [f"### {i+1}. {r['name']}", "", f"Description: {r['desc']}", "",
            f"- Works with it on top: {r['n_top']:,} ({100*r['n_top']/N:.1f}% of all). Clear-cut (p >= 0.7): {100*r['clear_share']:.0f}%.",
            f"- Most often split with: {RG[r['partner']]['name']} ({r['partner_n']} works); split with any region: {r['split_n']}.",
            f"- Sources, raw: {mix}. Pooled: {pmix}.",
            "- Phrases that set it apart: " + ", ".join(p[0] for p in r["phrases"]), "",
            "Most typical:"] + [line(k, 1) for k in r["typical"]] + ["", "Most split (closest to even between two):"] + [line(k, 2) for k in r["splits"]]
    # a few random ordinary members (top region r, any band), to show what lands here
    rng = random.Random(i)
    mem = [k for k in range(N) if int(np.argmax(P[k])) == i]
    out += ["", "Random members:"] + [line(k, 2) for k in rng.sample(mem, min(6, len(mem)))] + [""]

pairs = sorted(((D["pairs"][a][b], a, b) for a in range(K) for b in range(a + 1, K)), reverse=True)[:10]
out += ["## Fuzziest borders (works split between two)", ""] + [f"- {RG[a]['name']} / {RG[b]['name']}: {v}" for v, a, b in pairs] + [""]
NH = D["nohome"]
out += ["## No clear home", "",
        f"{NH['n']:,} works: {NH['low']:,} with top region < 0.5 (not split), {NH['none']} with 'None' on top.", "",
        "Which region the low-top ones lean to: " + "; ".join(f"{RG[r]['name']} {n}" for r, n in NH["lean"]), "",
        "Phrases that set them apart: " + ", ".join(f"{p[0]} ({p[1]})" for p in NH["phrases_low"]), "",
        "Old map clusters where they gather most: " + "; ".join(f"{c['name']} ({100*c['share']:.0f}% no home)" for c in NH["clusters"][:8]), ""]
B = D["bands"]
rng = random.Random(7)
low = [k for k in range(N) if B[dots["b"][k]] == "nohome"]
non = [k for k in range(N) if B[dots["b"][k]] == "none"]
out += ["Random works with no clear home (top < 0.5):"] + [line(k, 3) for k in rng.sample(low, 30)] + [""]
out += ["Random works with 'None of these' on top:"] + [line(k, 3) for k in rng.sample(non, 10)] + [""]
out += ["## A random sample of all works (to see how labels land)", ""] + [line(k, 2) for k in rng.sample(range(N), 25)] + [""]
(HERE / "personas" / ("packet.md" if ED == "v1" else f"packet-{ED}.md")).write_text("\n".join(out))
print(len("\n".join(out)), "chars")
