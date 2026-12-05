import json, csv
D = "/home/pk/Development/ai-canon-atlas/research/podcasts-2026-12-05/"
A = {o["key"]: o for o in json.load(open(D + "analysis.json"))}
R = json.load(open(D + "apple-ratings.json")); V = json.load(open(D + "vidiq.json")); Y = json.load(open(D + "ytrss.json"))
V.pop("diveclub", None)   # vidIQ's @diveclub is another channel
ch = {}
for g, nm in (("1318", "Tech"), ("1402", "Design")):
    for i, e in enumerate(json.load(open(D + f"cache/apple-top200-us-{g}.json"))["feed"]["entry"], 1):
        ch[e["id"]["attributes"]["im:id"]] = (nm, i)
HOST = {'thursdai': {'Alex Volkov', 'Wolfram Ravenwolf'}, 'syntax': {'Scott Tolinski', 'Wes Bos'}, 'interconnects': {'Nathan Lambert'},
        'changelog': {'Nick Nisi', 'Adam Stacoviak', 'Jerod Santo'}, 'behindthecraft': {'Peter Yang'}, 'every': {'Dan Shipper'},
        'nopriors': {'Sarah Guo', 'Elad Gil'}, 'lenny': {'Lenny Rachitsky'}}
REC = {  # key: (rec, why)
 "latentspace": ("in, now whole", "the reference AI-builder show; most crossover of any show (39 of our speakers); the cap had kept 48 of 197"),
 "lenny": ("keep", "reference product show; 30 of our speakers"),
 "diveclub": ("keep", "reference design show; 16 of our Config/Hatch/AIE speakers"),
 "pragmatic": ("keep", "already in; 21 of our speakers"),
 "howiai": ("drop", "Peter: too small; it is the floor for this table"),
 "nopriors": ("include", "comparable to Latent Space (chart above How I AI, more views per episode); 5 of our speakers"),
 "a16z": ("include", "top-15 Technology show, 316K subscribers; 22 of our speakers; broad, so the AI filter matters"),
 "syntax": ("include", "top-70, 514K subscribers; 11 of our speakers; web-dev builders, AI episodes only"),
 "designbetter": ("include", "#12 in Design, above Dive Club; the largest product-design interview show; little crossover (1)"),
 "dwarkesh": ("maybe", "far larger than any show we have, but 1 of our speakers: lab leaders and researchers, not the stage crowd"),
 "aidailybrief": ("skip", "large, but one host reading the news daily (604 episodes); 2 of our speakers"),
 "lex": ("skip", "huge and general; 4 of our speakers in 50 episodes"),
 "hardfork": ("skip", "large, but its public feed holds only 2 episodes of the window"),
 "cogrev": ("maybe", "15 of our speakers, but smaller than How I AI on YouTube and ratings"),
 "thursdai": ("maybe", "most crossover after Latent Space (38), but small (18 ratings, not charted)"),
 "trainingdata": ("maybe", "17 of our speakers; no chart place; its YouTube is Sequoia's channel, so its own reach is unknown"),
 "behindthecraft": ("skip", "16 of our speakers, but the size of How I AI (121K subscribers, 13K views)"),
 "changelog": ("skip", "19 of our speakers; smaller than How I AI (20K subscribers, under 1K views)"),
 "every": ("skip", "9 of our speakers; just below How I AI on the chart, 41 ratings"),
 "aia16z": ("skip", "11 of our speakers; merged into The a16z Show feed's reach, small alone"),
 "mad": ("skip", "10 of our speakers; #154"),
 "twiml": ("skip", "10 of our speakers; 31K subscribers, 2.7K views"),
 "practicalai": ("skip", "#64 but 4 of our speakers"),
 "lastweekinai": ("skip", "news recap; 2 of our speakers"),
 "mlst": ("skip", "222K subscribers, but #197 and 5 of our speakers; research talk"),
 "interconnects": ("skip", "mostly the host's essays read aloud; small"),
 "unsupervised": ("skip", "5 of our speakers; no chart place"),
 "gradientdissent": ("skip", "24 episodes; none of our speakers"),
 "lightcone": ("skip", "18 episodes; none of our speakers (YC's channel is large, the show is small)"),
 "bigtech": ("skip", "tech news; 4 of our speakers"),
 "deepmind": ("skip", "23 episodes; 1 of our speakers"),
 "msr": ("skip", "none of our speakers"),
 "aakash": ("skip", "8 of our speakers; 48K subscribers, 36 ratings"),
 "designmatters": ("skip", "#8 in Design, but brand and art design; none of our speakers"),
 "futureofux": ("skip", "#46 in Design, 23 ratings; none of our speakers"),
 "aianddesign": ("maybe", "the one HCI-research show (CMU's Saffer and Martelaro), #53 in Design, 5 of our paper authors; very small (2 ratings)"),
 "honestdesign": ("skip", "#124 in Design; none of our speakers"),
 "designdetails": ("skip", "no episode in the window"),
 "dialectic": ("skip", "3 of our speakers; 41 ratings"),
 "uibreakfast": ("skip", "6 episodes in the window"),
 "dsoh": ("skip", "#106 in Design; none of our speakers"),
 "uxpodcast": ("skip", "12 episodes; none of our speakers"),
 "nng": ("skip", "21 episodes; 1 of our speakers"),
 "awkward": ("skip", "2 of our speakers"),
 "productthinking": ("skip", "none of our speakers"),
 "rosenfeld": ("skip", "2 of our speakers"),
 "braveux": ("skip", "none of our speakers; 3.9K subscribers"),
 "hcideepdives": ("skip", "AI-generated summaries of HCI papers (already in the corpus as papers); 27 episodes"),
 "acmbytecast": ("skip", "32 episodes; none of our speakers"),
}
SIDE = {"builders": "builders", "design-product": "design-product", "research": "research"}
order = ["include", "in, now whole", "keep", "drop", "maybe", "skip"]
rows = []
for r in csv.DictReader(open(D + "candidates.tsv"), delimiter="\t"):
    k = r["key"]; a = A[k]
    spk = [n for n, _ in a["speakers_list"] if n not in HOST.get(k, set()) and n != "Figma Make"]
    c = ch.get(r["apple_id"])
    cal = []
    cal.append(f"[{c[0]} #{c[1]}](https://itunes.apple.com/us/rss/toppodcasts/limit=200/genre={'1318' if c[0]=='Tech' else '1402'}/json)" if c else "not in top 200")
    rt = R.get(k, {}).get("ratings_text")
    cal.append(f"[{rt} ratings]({R[k]['url']})" if rt else f"[no ratings]({R[k]['url']})")
    if k in V: cal.append(f"[{V[k]['subs']/1000:.0f}K subs]({V[k]['url']})")
    if k in Y and Y[k]["median_views"]: cal.append(f"[{Y[k]['median_views']/1000:.1f}K views]({Y[k]['url']}) (n {Y[k]['n']})")
    rec, why = REC.get(k, ("skip", ""))
    rows.append((order.index(rec), r["side"], -len(spk), f"| {r['label']} | {r['side']} | [{a['full']}]({r['feed']}) | {', '.join(cal)} | {len(spk)} | **{rec}** | {why} |", k, spk))
rows.sort()
print("| Show | Side | Episodes in window | Caliber | Our speakers as guests | Call | Why |\n|---|---|---|---|---|---|---|")
for *_, line, k, spk in rows:
    print(line)
print()
for *_, line, k, spk in rows:
    if REC.get(k, ("skip",))[0] in ("include", "in, now whole", "keep", "maybe") and spk:
        print(f"- **{k}**: " + ", ".join(spk[:12]) + (" ..." if len(spk) > 12 else ""))
