"""Flaneur probe: can a visitor type a high-level term and have the unknown neighbour pop out by proximity?

Peter's example (3 Dec 2026): he works on "interfaces for agentic development environments" and wants "multiplayer with
agents" to show up without knowing to ask for it. This script measures, on the real corpus, how far that works today.

Run (from the project root, read-only on corpus/; writes only under research/flaneur/):
  systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \
      .venv/bin/python -I research/flaneur/probe.py [EMB.npy] [--model NAME] [--prefix TEXT] [--transform centre|none]
          [--map map.json --names names.json --phrase-map phrase_map.json] [--links map|space] [--out DIR]

With no argument it measures the space the map uses today: one title line per item
(corpus/work/emb-bge-base-en-v1.5-short.npy), and writes out/probe.txt and out/probe.json.

Another space (3 Dec 2026: Peter rejected title-only placement; a full-text space is being built in research/rich-space):
  ... probe.py research/rich-space/emb/bge-base-full.npy            -> out-bge-base-full/probe.txt
EMB is any .npy with one row per line of corpus/items.jsonl, in that order, not centred. The probe centres it per lens
itself (as the map does), embeds the queries with --model (which must be the model that made EMB, with the same --prefix
if the items had one), rebuilds the neighbour links from the space, and ends with KEY NUMBERS set next to the title-only
run. Until --map, --names and --phrase-map point at a layout made from the new space, every number about the drawn map
(pin, drawn distance, old regions, drawn phrase map) says how the OLD drawing shows the new space; the note at the top of
the output says so. What does not depend on the space: the target sets (regular expressions over the texts, split into
"visible in the title line" and "only in the longer text"), the codebook v2 regions and the corpus counts.

Model: BAAI/bge-base-en-v1.5 (fastembed) by default. Its files were fetched once through `polite` into
~/.cache/fastembed/manual--Qdrant--bge-base-en-v1.5-onnx-Q. The probe fetches nothing itself: another model must already
be in the fastembed cache (or pass --model-dir). No paid call, no Jev call: the codebook regions are read from the cached
store research/map-stability/codebook/v2/out/jev-v2c.json.

Placement of a free-text query. The map's space is centred per lens (each item minus its lens's mean vector, fitted
items only, then unit length). A query has no lens. Three placements are compared:
  asif   the query is centred once per lens and compared with that lens's items ("ask it as if it were a talk title,
         a paper title, a YC one-liner"); one merged ranking by cosine. Used for everything below unless said.
  raw    uncentred query against uncentred items.
  mean5  query minus the plain mean of the five lens centres, against centred items.
All rankings are over works (a preprint of a venue paper is left out, as on the map: 16,057 dots).
Every number in out/probe.txt and out/probe.json is computed here. The target sets are regular expressions, written
below; the split of the 11 "multiplayer" titles into agent work and games is by hand and is listed.
"""
import argparse, collections, hashlib, json, os, re, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, "research", "flaneur")
W = os.path.join(ROOT, "corpus", "work")
TITLE_EMB = os.path.join(W, "emb-bge-base-en-v1.5-short.npy")  # the map's space today: one title line per item
TITLE_CENTRED = os.path.join(W, "emb-bge-base-en-v1.5-short-centred.npy")
MAP0, NAMES0, PMAP0 = os.path.join(ROOT, "corpus", "map.json"), os.path.join(W, "names-map.json"), os.path.join(ROOT, "corpus", "phrase_map.json")
BGE_DIR = os.path.expanduser("~/.cache/fastembed/manual--Qdrant--bge-base-en-v1.5-onnx-Q")

ap = argparse.ArgumentParser(description="Flaneur probe. With no argument: the title-only space the map uses today.")
ap.add_argument("emb", nargs="?", default=TITLE_EMB,
                help="item embeddings (.npy): one row per line of corpus/items.jsonl, in that order, not centred")
ap.add_argument("--model", default="BAAI/bge-base-en-v1.5", help="the model that made EMB; the queries are embedded with it")
ap.add_argument("--model-dir", default=None, help="folder with the model's ONNX files, if it is not in the fastembed cache")
ap.add_argument("--prefix", default="", help="text put in front of each query before embedding (if the items had one)")
ap.add_argument("--transform", choices=["centre", "none"], default="centre",
                help="centre: each lens minus its own mean over the fitted items, then unit length (what the map does)")
ap.add_argument("--map", default=MAP0, help="drawn map: x, y, region (and cluster, nn, nn_other) per item")
ap.add_argument("--names", default=NAMES0, help="region names for --map")
ap.add_argument("--phrase-map", default=PMAP0, help="drawn phrase map")
ap.add_argument("--links", choices=["map", "space"], default=None,
                help="neighbour links for the walks. map: the lists stored in --map. space: rebuilt here from EMB the way "
                     "scripts/corpus/build_map.py does. Default: map for the title-only space, space for any other")
ap.add_argument("--out", default=None, help="output folder (default: research/flaneur/out, or out-<EMB name> for another space)")
A = ap.parse_args()
A.emb = os.path.abspath(A.emb)
TITLE = os.path.samefile(A.emb, TITLE_EMB)  # the stored title-line vectors
LINKS = A.links or ("map" if TITLE and A.transform == "centre" else "space")
BASELINE = TITLE and A.transform == "centre" and LINKS == "map" and all(
    os.path.samefile(a, b) for a, b in ((A.map, MAP0), (A.names, NAMES0), (A.phrase_map, PMAP0)))
OLD_DRAWING = not BASELINE and os.path.samefile(A.map, MAP0)
SPACE_NAME = os.path.splitext(os.path.basename(A.emb))[0] + ("" if A.transform == "centre" else "-" + A.transform)
OUT = os.path.abspath(A.out) if A.out else os.path.join(HERE, "out" if BASELINE else "out-" + SPACE_NAME)
os.makedirs(OUT, exist_ok=True)
LINES, J = [], {}


def say(*a):
    s = " ".join(str(x) for x in a)
    LINES.append(s)
    print(s, flush=True)


# ------------------------------------------------------------------ data
items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
N = len(items)
pos = {r["id"]: i for i, r in enumerate(items)}
lens = np.array([r["lens"] for r in items])
LENSES = ["talks", "research", "news", "yc", "podcasts"]
fit = np.array([bool(r.get("in_fit", True)) for r in items])
twin = np.array([bool(r.get("twin_of")) for r in items])  # preprint of a venue paper: not a dot
work = ~twin
assert np.isin(lens, LENSES).all()
U = np.load(A.emb).astype(np.float32)
assert U.ndim == 2 and U.shape[0] == N, f"{A.emb} has {U.shape[0]} rows, corpus/items.jsonl has {N}: one row per item, in that order"
if not TITLE:
    idf = os.path.join(os.path.dirname(A.emb), "ids.json")  # research/rich-space/embed.py writes the row order next to the vectors
    assert not os.path.exists(idf) or json.load(open(idf)) == [r["id"] for r in items], f"{idf} does not match corpus/items.jsonl"
    U /= np.linalg.norm(U, axis=1, keepdims=True)
if A.transform == "none":
    CENTRE = {L: np.zeros(U.shape[1]) for L in LENSES}
    C = U
else:
    CENTRE = {L: U[(lens == L) & fit].astype(np.float64).mean(0) for L in LENSES}
    if TITLE:  # the stored centred file is this same sum (checked 3 Dec 2026: largest difference 7.5e-09)
        C = np.load(TITLE_CENTRED).astype(np.float32)
    else:
        C = np.zeros_like(U)
        for L in LENSES:
            v = U[lens == L].astype(np.float64) - CENTRE[L]
            C[lens == L] = (v / np.linalg.norm(v, axis=1, keepdims=True)).astype(np.float32)
M = json.load(open(A.map))
mi = {m["id"]: m for m in M["items"]}
assert all(r["id"] in mi for r in items), f"{A.map} does not hold every item of corpus/items.jsonl"
XY = np.array([[mi[r["id"]]["x"], mi[r["id"]]["y"]] for r in items])
REG = np.array([mi[r["id"]]["region"] for r in items])
NAMES = json.load(open(A.names)) if os.path.exists(A.names) else {"regions": {}}
RNAME = {int(k): v["name"] for k, v in NAMES["regions"].items()}
for g in set(REG.tolist()):
    RNAME.setdefault(int(g), f"region {g}")
PH = {p["key"]: p for p in json.load(open(os.path.join(ROOT, "corpus", "phrases.json")))["phrases"]}
IP = json.load(open(os.path.join(ROOT, "corpus", "item_phrases.json")))
PM = json.load(open(A.phrase_map))["phrases"]
def _excluded():  # the maintainer's exclusion list: one regex per line in a gitignored local file (scripts/corpus/build_corpus.py)
    f = os.path.join(ROOT, "areas", "ai-discourse", "exclude_orgs.local.txt")
    pats = [l.strip() for l in open(f) if l.strip() and not l.lstrip().startswith("#")] if os.path.exists(f) else []
    return re.compile("|".join(pats)) if pats else None


EXCLUDED = _excluded()


def short(r):  # the one line that was embedded (scripts/corpus/embed.py)
    if r["lens"] == "yc" and r.get("one_liner"):
        return r["one_liner"]
    if r["lens"] == "podcasts":
        return r["title"] + ". " + "; ".join((r.get("core_points") or [])[:2])
    return r["title"]


def full(r):
    return " ".join([r.get("title") or "", r.get("one_liner") or "", r.get("text") or "", " ".join(r.get("core_points") or [])])


def label(i, n=92):
    r = items[i]
    t = (r["title"] + ": " + r["one_liner"]) if r["lens"] == "yc" and r.get("one_liner") else r["title"]
    return f"{r['id']:7} {r['lens']:8} {(r.get('source_label') or r.get('venue') or r.get('source') or '')[:18]:18} {t[:n]}"


SHORT = [short(r) for r in items]
FULL = [full(r) for r in items]
assert not (EXCLUDED and any(EXCLUDED.search(t) for t in FULL)), "an item on the exclusion list is in the corpus"

# codebook v2 regions (cached answers, keyed by the hash of the text that was asked; no call is made here)
HEAD = {"talks": "Conference talk", "research": "Research paper", "news": "News item", "yc": "Y Combinator company",
        "podcasts": "Podcast episode"}


def cb_text(r):  # copy of research/map-stability/alternatives/A-codebook-jev/common.py item_text
    head = HEAD[r["lens"]]
    if r["lens"] == "research":
        head += f" ({r.get('venue')})"
    elif r["lens"] in ("news", "podcasts"):
        head += f" ({r.get('source_label')})"
    body = (r.get("one_liner") or "") + (". " if r.get("one_liner") else "") + (r.get("text") or "")
    s = f"{head}: {r['title']}" + (f"\n{body[:600]}" if body.strip() else "")
    pts = [p for p in (r.get("core_points") or []) if p][:5]
    if pts:
        s += "\nKey points: " + "; ".join(pts)
    return s


CB = json.load(open(os.path.join(ROOT, "research", "map-stability", "codebook", "v2", "out", "jev-v2c.json")))["answers"]
CBP = [CB.get(hashlib.sha1(cb_text(r).encode()).hexdigest()[:16], {}).get("p") for r in items]
CBTOP = np.array([max(p, key=p.get) if p else "?" for p in CBP])
rel = lambda p: os.path.relpath(p, ROOT) if os.path.abspath(p).startswith(ROOT + os.sep) else os.path.abspath(p)
say(f"space: {rel(A.emb)} ({U.shape[1]} dims) | transform: {A.transform} | query model: {A.model}" + (f" with prefix {A.prefix!r}" if A.prefix else "")
    + f" | links: {LINKS} | drawn map: {rel(A.map)} | written to: {rel(OUT)}")
J["run"] = {"emb": rel(A.emb), "dims": int(U.shape[1]), "transform": A.transform, "model": A.model, "prefix": A.prefix, "links": LINKS,
            "map": rel(A.map), "phrase_map": rel(A.phrase_map), "baseline_title_only": bool(BASELINE), "old_drawing": bool(OLD_DRAWING)}
if BASELINE:
    say("this is the TITLE-ONLY space (one line per item). Peter rejected it on 3 Dec 2026; these numbers are the baseline to beat.")
if OLD_DRAWING:
    say("NOTE: the drawn map, its regions and the drawn phrase map are still the title-only layout. Every number below about the pin,\n"
        "      drawn distance, 'old' regions and the drawn phrase map says how the OLD drawing shows THIS space, not how a new map\n"
        "      would. Pass --map, --names and --phrase-map once a layout made from this space exists.")
say(f"corpus: {N} items, {int(work.sum())} works; codebook v2 answers found for {sum(1 for p in CBP if p)} items")

# ------------------------------------------------------------------ queries
from fastembed import TextEmbedding  # noqa: E402

SEED = "interfaces for agentic development environments"
VARIANTS = ["agentic IDE", "coding agent UI", "developer tools for AI agents"]
OTHER = ["multiplayer with agents", "multiplayer coding agents", "collaborating with a team of coding agents",
         "human-AI collaboration in software development", "mixed-initiative programming assistants",
         "multi-agent orchestration interface", "background agents", "pair programming with AI",
         "AI agents", "coding agents", "IDE", "user interfaces"]
QS = [SEED] + VARIANTS + OTHER
mdir = A.model_dir or (BGE_DIR if A.model == "BAAI/bge-base-en-v1.5" and os.path.isdir(BGE_DIR) else None)
try:  # never fetch from here: the model comes from a folder or from the fastembed cache
    model = TextEmbedding(model_name=A.model, threads=4, **({"specific_model_path": mdir} if mdir else {"local_files_only": True}))
except Exception as e:  # noqa: BLE001
    sys.exit(f"the model {A.model} is not on this machine ({type(e).__name__}: {e}). The probe fetches nothing itself: "
             "pass --model-dir, or fetch the model once (polite-fetch rules) and run again.")
chk = [0, 2000, 9000, 15000]
E = np.array(list(model.embed([A.prefix + q for q in QS] + ([SHORT[i] for i in chk] if TITLE else []))), dtype=np.float64)
assert E.shape[1] == U.shape[1], f"--model {A.model} gives {E.shape[1]} dims, {A.emb} has {U.shape[1]}: not the model that made it"
E /= np.linalg.norm(E, axis=1, keepdims=True)
if TITLE:
    agree = [float(E[len(QS) + k] @ U[i]) for k, i in enumerate(chk)]
    say("model check: cosine of re-embedded item lines with the stored vectors:", [round(a, 4) for a in agree])
    assert min(agree) > 0.999
else:
    say(f"model check: only the size ({E.shape[1]} dims) can be checked here; --model and --prefix must be the ones that made the space")
QV = {q: E[k] for k, q in enumerate(QS)}


def unit(v):
    return v / np.linalg.norm(v)


def sims_asif(q):  # each item scored against the query centred like the item's own lens
    s = np.zeros(N, dtype=np.float32)
    for L in LENSES:
        s[lens == L] = C[lens == L] @ unit(q - CENTRE[L]).astype(np.float32)
    return s


def sims_raw(q):
    return U @ q.astype(np.float32)


def sims_mean5(q):
    return C @ unit(q - np.mean([CENTRE[L] for L in LENSES], 0)).astype(np.float32)


def order(s):  # works only, best first
    o = np.argsort(-s)
    return o[work[o]]


def ranks(o):
    r = np.full(N, -1)
    r[o] = np.arange(1, len(o) + 1)
    return r


S = {q: sims_asif(QV[q]) for q in QS}
O = {q: order(S[q]) for q in QS}
RK = {q: ranks(O[q]) for q in QS}
NW = int(work.sum())


def pin(o, k=15):  # where a query lands on the drawn map: the median position of its k nearest works
    return np.median(XY[o[:k]], axis=0)


PIN = {q: pin(O[q]) for q in QS}
D2 = {q: np.sqrt(((XY - PIN[q]) ** 2).sum(1)) for q in QS}


def pct2(q, i):  # share of works that sit closer to the pin on the drawn map than item i
    return float((D2[q][work] < D2[q][i]).mean())


# ------------------------------------------------------------------ 1a. the seed's neighbourhood, per lens
say("\n== 1a. SEED:", repr(SEED), "(placement: asif)")
say(f"pin on the drawn map (median of the 15 nearest works): x {PIN[SEED][0]:.3f} y {PIN[SEED][1]:.3f}")
J["seed"] = {"query": SEED, "pin": PIN[SEED].round(4).tolist(), "per_lens": {}}
for L in LENSES:
    o = [i for i in O[SEED] if lens[i] == L][:8]
    say(f"-- {L} (cosine, overall rank among {NW} works)")
    J["seed"]["per_lens"][L] = []
    for i in o:
        say(f"   {S[SEED][i]:.3f} #{RK[SEED][i]:<5} {label(i)}")
        J["seed"]["per_lens"][L].append({"id": items[i]["id"], "cos": round(float(S[SEED][i]), 3), "rank": int(RK[SEED][i]),
                                         "title": items[i]["title"], "one_liner": items[i].get("one_liner"),
                                         "source": items[i].get("source_label"), "url": items[i].get("url")})
top = O[SEED]
for k in (30, 100, 300):
    say(f"lens mix of the top {k}:", dict(collections.Counter(lens[top[:k]].tolist())),
        "| old regions:", [(RNAME[a][:28], b) for a, b in collections.Counter(REG[top[:k]].tolist()).most_common(4)],
        "| codebook v2:", collections.Counter(CBTOP[top[:k]].tolist()).most_common(4))
J["seed"]["mix"] = {str(k): {"lens": dict(collections.Counter(lens[top[:k]].tolist())),
                             "region_old": {RNAME[a]: b for a, b in collections.Counter(REG[top[:k]].tolist()).items()},
                             "region_v2": dict(collections.Counter(CBTOP[top[:k]].tolist()))} for k in (30, 100, 300)}
say("codebook v2 regions of the top 100, in full:", collections.Counter(CBTOP[top[:100]].tolist()).most_common())
say("cosine of the 1st / 10th / 50th nearest work inside each lens (a merged list favours the lens with the higher scale):",
    {L: [round(float(S[SEED][[i for i in O[SEED] if lens[i] == L][k]]), 3) for k in (0, 9, 49)] for L in LENSES})
J["seed"]["cos_scale_per_lens"] = {L: [round(float(S[SEED][[i for i in O[SEED] if lens[i] == L][k]]), 3) for k in (0, 9, 49)] for L in LENSES}
say("first rank at which each lens appears in the merged list:", {L: int(min(RK[SEED][i] for i in O[SEED][:3000] if lens[i] == L)) for L in LENSES})
for k in (5, 50):
    say(f"pin from the {k} nearest instead of 15: moves {float(np.linalg.norm(pin(O[SEED], k) - PIN[SEED])):.3f} map widths")
dd = np.sort(D2[SEED][work])
say("radius around the pin that holds the nearest 100 / 300 / 1000 dots:", [round(float(dd[k - 1]), 3) for k in (100, 300, 1000)])
J["seed"]["pin_radius"] = {str(k): round(float(dd[k - 1]), 3) for k in (100, 300, 1000)}
say("top 100 by half-year:", dict(sorted(collections.Counter(items[i]["period"] for i in top[:100]).items())))

# wording: do the four ways to say it land in the same place?
say("\n-- wording: the seed against its variants (top-100 overlap, cosine of the raw queries, pin distance in map widths)")
J["wording"] = {}
for q in VARIANTS:
    ov = len(set(O[SEED][:100]) & set(O[q][:100]))
    d = float(np.linalg.norm(PIN[SEED] - PIN[q]))
    say(f"   {q:34} overlap {ov:3}/100  cos {float(QV[SEED] @ QV[q]):.3f}  pin distance {d:.3f}  top-30 lens mix {dict(collections.Counter(lens[O[q][:30]].tolist()))}")
    J["wording"][q] = {"overlap100": ov, "cos": round(float(QV[SEED] @ QV[q]), 3), "pin_dist": round(d, 3)}

# placement: how much does the centring choice change the list?
say("\n-- placement of a free query (seed): cosine of the raw query with each lens centre:",
    {L: round(float(QV[SEED] @ unit(CENTRE[L])), 3) for L in LENSES})
o_raw, o_m5 = order(sims_raw(QV[SEED])), order(sims_mean5(QV[SEED]))
J["placement"] = {}
for nm, o in (("asif", O[SEED]), ("raw", o_raw), ("mean5", o_m5)):
    mix = dict(collections.Counter(lens[o[:50]].tolist()))
    ov = len(set(o[:50]) & set(O[SEED][:50]))
    say(f"   {nm:6} top-50 lens mix {mix}  overlap with asif top-50: {ov}")
    J["placement"][nm] = {"mix50": mix, "overlap50_with_asif": ov}
say("   share of works per lens for comparison:", {L: round(float(((lens == L) & work).sum() / NW), 3) for L in LENSES})
per_lens_same = {}
for L in LENSES:  # inside one lens the order hardly depends on the centre
    a = [i for i in O[SEED] if lens[i] == L][:20]
    b = [i for i in o_raw if lens[i] == L][:20]
    per_lens_same[L] = len(set(a) & set(b))
say("   inside one lens, top-20 shared between asif and raw:", per_lens_same)
J["placement"]["per_lens_top20_shared_asif_raw"] = per_lens_same

# ------------------------------------------------------------------ targets: does the corpus hold the unknown neighbour?
say("\n== 1. TARGETS: collaboration and multiplayer with agents, in the corpus at all?")
FAM = {
    "multiplayer": r"multi-?player",
    "hci words (human-agent / human-AI collaboration, teaming, teammate, mixed-initiative, pair programming)":
        r"human[- ](ai|agent|llm|machine)[- ]?(agent )?(collaborat|team|co-?creat|partner)|human[- ]agent|"
        r"(collaborat\w*|team\w*) with (an? )?(ai |llm |coding |autonomous )?agents?|mixed[- ]initiative|pair[- ]programm|"
        r"(ai|agent)s? (as )?(an? )?(teammate|co-?worker|colleague|collaborator)",
    "builder words (multi-agent, orchestration, parallel / background / async agents, agent teams, fleets, swarms)":
        r"multi[- ]?agent|multiple agents|orchestrat|(background|parallel|async(hronous)?|cloud|remote) (coding |ai )?agents?|"
        r"agent (team|fleet|swarm)s?|(team|fleet|swarm|army|dozen)s? (of )?(ai |coding )?agents",
    "shared space (shared workspace / canvas / context, collaborative coding)":
        r"shared (workspace|canvas|context|session|drive|memory)|collaborative (coding|programming|editor|workspace|canvas|ide|ai engineering)",
}
DEV = re.compile(r"\b(coding agents?|coding assistants?|code generation|codebases?|code review|programm(ing|ers?)|"
                 r"software (engineer\w*|develop\w*)|developers?|repositor\w+|pull requests?|vibe cod\w+|"
                 r"agentic (coding|engineering|development))\b|\bIDEs?\b", re.I)
DEVM = np.array([bool(DEV.search(t)) for t in FULL])
J["targets"] = {}
TSETS = {}
for k, p in FAM.items():
    rx = re.compile(p, re.I)
    inF = np.array([bool(rx.search(t)) for t in FULL]) & work
    inS = np.array([bool(rx.search(t)) for t in SHORT]) & work
    TSETS[k] = {"full": inF, "short": inS, "dev_short": inS & DEVM, "dev_hidden": inF & ~inS & DEVM}
    say(f"-- {k}")
    say(f"   anywhere in the item's text: {int(inF.sum())} works {dict(collections.Counter(lens[inF].tolist()))}")
    say(f"   in the one embedded line:    {int(inS.sum())} | with a software-development word anywhere: line {int((inS & DEVM).sum())}, text only {int((inF & ~inS & DEVM).sum())}")
    J["targets"][k] = {"any_text": int(inF.sum()), "by_lens": dict(collections.Counter(lens[inF].tolist())),
                       "in_line": int(inS.sum()), "dev_in_line": int((inS & DEVM).sum()), "dev_text_only": int((inF & ~inS & DEVM).sum())}
ANY_SHORT = np.any([v["dev_short"] for v in TSETS.values()], axis=0)
ANY_HID = np.any([v["dev_hidden"] for v in TSETS.values()], axis=0) & ~ANY_SHORT
say(f"all four families with a software-development word: visible in the embedded line {int(ANY_SHORT.sum())}, only in the longer text {int(ANY_HID.sum())}")
J["targets"]["all_dev_in_line"], J["targets"]["all_dev_text_only"] = int(ANY_SHORT.sum()), int(ANY_HID.sum())

# the atlas's own links: per item the 8 nearest and 3 per other lens (map.json)
if LINKS == "map":
    G8 = {r["id"]: mi[r["id"]]["nn"] for r in items}
    G20 = {r["id"]: mi[r["id"]]["nn"] + [x for v in mi[r["id"]]["nn_other"].values() for x in v] for r in items}
else:  # rebuilt from the space as scripts/corpus/build_map.py does: over all items; a preprint is never a neighbour
    G8, G20 = {}, {}
    LI = {L: np.where((lens == L) & ~twin)[0] for L in LENSES}
    for a in range(0, N, 1000):
        Sx = C[a:a + 1000] @ C.T
        Sx[:, twin] = -9
        for k in range(Sx.shape[0]):
            i = a + k
            Sx[k, i] = -9
            nn = np.argpartition(-Sx[k], 8)[:8]
            nn = nn[np.argsort(-Sx[k][nn])]
            oth = []
            for L in LENSES:
                if L != lens[i]:
                    v = Sx[k, LI[L]]
                    t = np.argpartition(-v, 3)[:3]
                    oth += [items[j]["id"] for j in LI[L][t[np.argsort(-v[t])]]]
            G8[items[i]["id"]] = [items[j]["id"] for j in nn]
            G20[items[i]["id"]] = G8[items[i]["id"]] + oth
    del Sx
    if all("nn" in m for m in mi.values()):
        same8 = np.mean([len(set(G8[r["id"]]) & set(mi[r["id"]]["nn"])) / 8 for r in items])
        say(f"links rebuilt from the space; share of each item's 8 links that are also in the drawn map's stored list: {same8:.1%}")
        J["run"]["links_shared_with_map"] = round(float(same8), 4)


def hops(G, start):
    d = {items[i]["id"]: 0 for i in start}
    fr = list(d)
    h = 0
    while fr:
        h += 1
        nx = []
        for a in fr:
            for b in G[a]:
                if b not in d:
                    d[b] = h
                    nx.append(b)
        fr = nx
    return d


S0 = O[SEED][:20]  # the landing spot: the 20 nearest works
H8, H20 = hops(G8, S0), hops(G20, S0)
HOP8 = np.array([H8.get(r["id"], 99) for r in items])
HOP20 = np.array([H20.get(r["id"], 99) for r in items])
say("\n-- hops from the landing spot (the seed's 20 nearest works), following the links " + ("stored per item" if LINKS == "map" else "rebuilt from the space"))
for nm, HH in (("8 nearest", HOP8), ("8 nearest + 3 per other lens", HOP20)):
    c = collections.Counter(HH[work].tolist())
    say(f"   {nm}: works reached at hop 0..5:", [c.get(h, 0) for h in range(6)], "never:", c.get(99, 0))
J["hops"] = {"start": 20, "nn8": {str(h): int((HOP8[work] == h).sum()) for h in range(7)},
             "nn20": {str(h): int((HOP20[work] == h).sum()) for h in range(7)}}

MULTI_AGENT = ["T1079", "T1083", "H16702", "Y863", "Y1139", "Y1157", "Y1373", "Y1445"]  # by hand: the 8 of 11 not about games
MULTI_GAME = [items[i]["id"] for i in np.where(TSETS["multiplayer"]["short"])[0] if items[i]["id"] not in MULTI_AGENT]
PINREG = collections.Counter(REG[S0].tolist()).most_common(1)[0][0]
say(f"\n-- the crux: the {len(MULTI_AGENT)} works with 'multiplayer' in the embedded line that are about agents (by hand; the {len(MULTI_GAME)} about games: {MULTI_GAME})")
say(f"   landing spot's main old region: {RNAME[PINREG]}")
say("   cols: cosine | rank overall | rank in own lens | hops (8 nn / +other lens) | map distance, share of works closer | old region | codebook v2")
J["multiplayer_items"] = []


def row(i):
    L = lens[i]
    rl = 1 + int(((S[SEED] > S[SEED][i]) & (lens == L) & work).sum())
    d = float(D2[SEED][i])
    out = {"id": items[i]["id"], "lens": L, "line": SHORT[i], "title": items[i]["title"], "source": items[i].get("source_label"),
           "cos": round(float(S[SEED][i]), 3), "rank": int(RK[SEED][i]), "rank_in_lens": rl, "hop8": int(HOP8[i]), "hop20": int(HOP20[i]),
           "map_dist": round(d, 3), "map_closer_share": round(pct2(SEED, i), 3), "region_old": RNAME[REG[i]], "region_v2": str(CBTOP[i])}
    say(f"   {out['cos']:.3f} #{out['rank']:<5} #{rl:<4} in {L:8} hops {out['hop8']}/{out['hop20']}  d {d:.2f} ({out['map_closer_share']:.0%} closer)  "
        f"[{RNAME[REG[i]][:26]} | {CBTOP[i]}]  {label(i, 70)}")
    return out


for x in MULTI_AGENT:
    J["multiplayer_items"].append(row(pos[x]))


def summary(mask, name):
    idx = np.where(mask & work)[0]
    if not len(idx):
        return None
    r = RK[SEED][idx]
    out = {"n": int(len(idx)), "median_rank": int(np.median(r)), "top100": int((r <= 100).sum()), "top500": int((r <= 500).sum()),
           "top1000": int((r <= 1000).sum()), "hop_le1_nn8": int((HOP8[idx] <= 1).sum()), "hop_le2_nn8": int((HOP8[idx] <= 2).sum()),
           "hop_le2_nn20": int((HOP20[idx] <= 2).sum()), "median_map_dist": round(float(np.median(D2[SEED][idx])), 3),
           "same_old_region_as_pin": int((REG[idx] == PINREG).sum()),
           "v2_top": collections.Counter(CBTOP[idx].tolist()).most_common(4),
           "old_top": [(RNAME[a], b) for a, b in collections.Counter(REG[idx].tolist()).most_common(4)]}
    say(f"   {name[:56]:56} n {out['n']:4} | median rank {out['median_rank']:5} | top 100/500/1000: {out['top100']}/{out['top500']}/{out['top1000']} | "
        f"hops<=1 {out['hop_le1_nn8']}, <=2 {out['hop_le2_nn8']} (8 nn), <=2 {out['hop_le2_nn20']} (+lens) | median map d {out['median_map_dist']:.2f} | in pin's region {out['same_old_region_as_pin']}")
    return out


say("\n-- target families (with a software-development word), measured from the seed")
J["target_summary"] = {}
J["target_summary"]["all works (baseline)"] = summary(work, "all works (baseline)")
for k, v in TSETS.items():
    J["target_summary"][k + " | in line"] = summary(v["dev_short"], k.split(" (")[0] + " | visible in the line")
    J["target_summary"][k + " | text only"] = summary(v["dev_hidden"], k.split(" (")[0] + " | only in the longer text")
J["target_summary"]["any family | in line"] = summary(ANY_SHORT, "any family | visible in the line")
J["target_summary"]["any family | text only"] = summary(ANY_HID, "any family | only in the longer text")

say("\n-- the first target the list reaches (rank in the seed's merged list), and the nearest ones per family")
J["first_hits"] = {}
for k, v in TSETS.items():
    idx = [i for i in O[SEED] if v["dev_short"][i]][:5]
    say(f"   {k.split(' (')[0]}:")
    J["first_hits"][k] = []
    for i in idx:
        say(f"      #{RK[SEED][i]:<5} {S[SEED][i]:.3f} hops {HOP8[i]}/{HOP20[i]} d {D2[SEED][i]:.2f}  {label(i, 80)}")
        J["first_hits"][k].append({"id": items[i]["id"], "rank": int(RK[SEED][i]), "cos": round(float(S[SEED][i]), 3), "title": items[i]["title"],
                                   "line": SHORT[i], "lens": lens[i], "source": items[i].get("source_label")})

# enrichment: what a list, a box on the map and a walk each catch
say("\n-- what three routes catch of the 'any family, visible' targets (base rate first)")
base = float(ANY_SHORT.sum() / NW)
J["routes"] = {"base_rate": round(base, 4)}
say(f"   base rate: {int(ANY_SHORT.sum())} of {NW} works = {base:.1%}")
o2d = np.argsort(D2[SEED])
o2d = o2d[work[o2d]]
for k in (100, 300, 1000):
    a, b = int(ANY_SHORT[O[SEED][:k]].sum()), int(ANY_SHORT[o2d[:k]].sum())
    say(f"   nearest {k} by meaning: {a} ({a / k:.1%}, lift {a / k / base:.1f}) | nearest {k} on the drawn map: {b} ({b / k:.1%}, lift {b / k / base:.1f})")
    J["routes"][f"top{k}"] = {"by_meaning": a, "on_map": b}
for nm, HH in (("8 nn", HOP8), ("8 nn + lens", HOP20)):
    for h in (1, 2):
        m = (HH <= h) & work
        a = int((ANY_SHORT & m).sum())
        say(f"   walk, {nm}, within {h} hop(s): {int(m.sum())} works, {a} targets ({a / max(1, int(m.sum())):.1%}, lift {a / max(1, int(m.sum())) / base:.1f})")
        J["routes"][f"walk_{nm}_{h}"] = {"works": int(m.sum()), "targets": a}

# ------------------------------------------------------------------ 1c. what pops out, ring by ring (phrases set apart)
KEPT = {k for k, p in PH.items() if p["keep"] and p["type"] in ("topic", "product", "method") and p["words"] >= 2 and p["df"] >= 5}
PW = np.array([float(r.get("pool_weight", 1.0)) for r in items])
tot = collections.Counter()
for i in np.where(work)[0]:
    for k in IP.get(items[i]["id"], []):
        if k in KEPT:
            tot[k] += 1
COLLAB_PH = re.compile(r"multiplayer|multi-agent|orchestrat|parallel agent|background agent|collaborat|human-agent|human-ai|teammate|swarm|mixed-initiative|pair programming|shared|subagent|agent team")


def set_apart(idx, top=14, min_n=3):
    idx = list(idx)
    cnt = collections.Counter(k for i in idx for k in IP.get(items[i]["id"], []) if k in KEPT)
    n_in, n_out = len(idx), NW - len(idx)
    sc = []
    for k, v in cnt.items():
        if v >= min_n:
            a, b = v + 0.5, tot[k] - v + 0.5
            sc.append((float(np.log(a / (n_in - v + 0.5)) - np.log(b / (n_out - (tot[k] - v) + 0.5))), k, v, tot[k]))
    sc.sort(reverse=True)
    return sc[:top], [(k, v, t) for s, k, v, t in sorted(sc, reverse=True) if COLLAB_PH.search(k)]


say("\n== 1c. WHAT POPS OUT: phrases (2+ words, kept) that set each ring apart, by log-odds; n in ring / n in corpus")
RINGS = {"nearest 1-30": O[SEED][:30], "ring 31-150": O[SEED][30:150], "ring 151-600": O[SEED][150:600], "ring 601-2000": O[SEED][600:2000],
         "walk: exactly 1 hop (8 nn)": np.where((HOP8 == 1) & work)[0], "walk: exactly 2 hops (8 nn)": np.where((HOP8 == 2) & work)[0],
         "drawn map: 300 nearest dots to the pin": o2d[:300]}
J["pops_out"] = {}
for nm, idx in RINGS.items():
    topk, coll = set_apart(idx)
    say(f"-- {nm} ({len(idx)} works; {int(ANY_SHORT[list(idx)].sum())} visible targets)")
    say("   " + "; ".join(f"{PH[k]['display']} {v}/{t}" for s, k, v, t in topk))
    say("   collaboration-type phrases with 3+ works here: " + ("; ".join(f"{PH[k]['display']} {v}/{t}" for k, v, t in coll[:12]) or "none"))
    J["pops_out"][nm] = {"n": len(idx), "top": [{"phrase": PH[k]["display"], "n": v, "df": t, "z": round(s, 2)} for s, k, v, t in topk],
                         "collab": [{"phrase": PH[k]["display"], "n": v, "df": t} for k, v, t in coll]}

# ------------------------------------------------------------------ 1b. the phrase map
say("\n== 1b. PHRASE MAP: the seed's phrases and their neighbours (3,475 phrases)")
PK = [p["key"] for p in PM]
PXY = np.array([[p["x"], p["y"]] for p in PM])
pk = {k: n for n, k in enumerate(PK)}
wt = np.maximum(PW, 1e-3).astype(np.float32)
PV = np.array([(C[[pos[i] for i in PH[k]["ids"]]] * wt[[pos[i] for i in PH[k]["ids"]]][:, None]).sum(0) for k in PK])
PNORM = np.linalg.norm(PV, axis=1)
PVn = PV / PNORM[:, None]
# the query against a phrase: the weighted mean of its items' own-lens cosines, over the phrase vector's length
qscore = np.array([float((S[SEED][[pos[i] for i in PH[k]["ids"]]] * wt[[pos[i] for i in PH[k]["ids"]]]).sum()) for k in PK]) / PNORM
oq = np.argsort(-qscore)
say("-- phrases nearest the seed query (cosine with the phrase's vector; works with the phrase):")
say("   " + "; ".join(f"{PH[PK[j]]['display']} {qscore[j]:.2f} ({PH[PK[j]]['df']})" for j in oq[:30]))
J["phrase_map"] = {"nearest_to_query": [{"phrase": PH[PK[j]]["display"], "cos": round(float(qscore[j]), 3), "df": PH[PK[j]]["df"]} for j in oq[:40]]}
qrank = np.empty(len(PK), int)
qrank[oq] = np.arange(1, len(PK) + 1)
ppin = np.median(PXY[oq[:10]], axis=0)  # where the query lands on the phrase map
pd2 = np.sqrt(((PXY - ppin) ** 2).sum(1))
o2 = np.argsort(pd2)
r2 = np.empty(len(PK), int)
r2[o2] = np.arange(1, len(PK) + 1)
say(f"   the query's 30 nearest phrases by meaning: {int((r2[oq[:30]] <= 30).sum())} are among the 30 nearest on the drawn phrase map, "
    f"{int((r2[oq[:30]] <= 100).sum())} among the 100 nearest; farthest sits at 2D rank {int(r2[oq[:30]].max())}")
J["phrase_map"]["top30_in_2d_top30"] = int((r2[oq[:30]] <= 30).sum())
J["phrase_map"]["top30_in_2d_top100"] = int((r2[oq[:30]] <= 100).sum())
say("   the 30 phrases nearest the query's spot on the drawn phrase map:")
say("   " + "; ".join(f"{PH[PK[j]]['display']} (#{qrank[j]})" for j in o2[:30]))
J["phrase_map"]["nearest_2d"] = [{"phrase": PH[PK[j]]["display"], "rank_by_meaning": int(qrank[j])} for j in o2[:30]]
say(f"   collaboration-type phrases (multi-agent, orchestration, collaboration, teams, swarms...) among the 30 nearest: {sum(1 for j in oq[:30] if COLLAB_PH.search(PK[j]))} by meaning, "
    f"{sum(1 for j in o2[:30] if COLLAB_PH.search(PK[j]))} on the drawn phrase map; share of all {len(PK)} phrases: {sum(1 for k in PK if COLLAB_PH.search(k)) / len(PK):.1%}")
J["phrase_map"]["collab_in_top30"] = {"by_meaning": sum(1 for j in oq[:30] if COLLAB_PH.search(PK[j])), "on_map": sum(1 for j in o2[:30] if COLLAB_PH.search(PK[j])),
                                      "share_all": round(sum(1 for k in PK if COLLAB_PH.search(k)) / len(PK), 4)}
# a walk over phrases: each phrase linked to its 10 nearest by meaning, started from the query's 10 nearest phrases
PNN = np.argsort(-(PVn @ PVn.T), axis=1)[:, 1:11]
phop = np.full(len(PK), 99)
phop[oq[:10]] = 0
fr, h = list(oq[:10]), 0
while fr:
    h += 1
    nx = []
    for a in fr:
        for b in PNN[a]:
            if phop[b] == 99:
                phop[b] = h
                nx.append(b)
    fr = nx
say("   phrase walk (10 nearest phrases each, from the query's 10 nearest): phrases reached at hop 0..4:", [int((phop == x).sum()) for x in range(5)])
J["phrase_map"]["walk_sizes"] = [int((phop == x).sum()) for x in range(6)]
say("   works that carry the phrase 'multiplayer agents', with their rank from the seed:")
for i in sorted((pos[x] for x in PH["multiplayer agent"]["ids"] if work[pos[x]]), key=lambda i: RK[SEED][i]):
    say(f"      #{RK[SEED][i]:<5} {label(i, 80)}")
TP = ["multiplayer agent", "multiplayer", "parallel agent", "background agent", "agent orchestration", "multi-agent orchestration",
      "orchestration", "agent swarm", "multi-agent system", "agent collaboration", "collaborative agent", "human-agent collaboration",
      "human-ai collaboration", "ai teammate", "mixed-initiative system", "real-time collaboration", "team collaboration",
      "human-agent interaction", "agent interface", "generative ui", "agent harness", "agentic engineering", "agentic development",
      "coding agent", "agentic coding", "ide", "developer tool", "code editor", "terminal"]
say("-- target and seed phrases: works | rank by meaning from the query (of 3,475) | rank and distance on the drawn phrase map | hops in the phrase walk | lens mix")
J["phrase_map"]["targets"] = []
for k in TP:
    if k not in pk:
        say(f"   {k:28} not on the phrase map")
        continue
    j = pk[k]
    say(f"   {PH[k]['display'][:28]:28} {PH[k]['df']:4} | meaning #{qrank[j]:<5} cos {qscore[j]:.2f} | map #{r2[j]:<5} d {pd2[j]:.2f} | phrase hops {phop[j]} | {PH[k]['df_lens']}")
    J["phrase_map"]["targets"].append({"phrase": PH[k]["display"], "df": PH[k]["df"], "rank_by_meaning": int(qrank[j]), "cos": round(float(qscore[j]), 3),
                                       "rank_2d": int(r2[j]), "dist_2d": round(float(pd2[j]), 3), "phrase_hops": int(phop[j]), "df_lens": PH[k]["df_lens"]})
for a in ("coding agent", "multiplayer agent", "human-agent collaboration"):
    j = pk[a]
    s = PVn @ PVn[j]
    o = np.argsort(-s)[1:16]
    d = np.sqrt(((PXY - PXY[j]) ** 2).sum(1))
    od = np.argsort(d)[1:16]
    say(f"-- '{PH[a]['display']}': 15 nearest phrases by meaning: " + "; ".join(PH[PK[x]]["display"] for x in o))
    say(f"   15 nearest on the drawn phrase map ({len(set(o) & set(od))} shared): " + "; ".join(PH[PK[x]]["display"] for x in od))
    J["phrase_map"][f"nn_{a}"] = {"by_meaning": [PH[PK[x]]["display"] for x in o], "on_map": [PH[PK[x]]["display"] for x in od],
                                  "shared": len(set(o) & set(od))}
# bridges: specific phrases carried by the landing spot whose other works mostly sit far away
say("-- bridges: phrases with 8 to 400 works, in 3+ of the seed's 150 nearest (far = rank > 2000); where the far works are (codebook v2), their lens mix")
cnt = collections.Counter(k for i in O[SEED][:150] for k in IP.get(items[i]["id"], []) if k in KEPT)
br = []
for k, v in cnt.items():
    ids = [pos[i] for i in PH[k]["ids"] if work[pos[i]]]
    if v >= 3 and 8 <= len(ids) <= 400:
        far = [i for i in ids if RK[SEED][i] > 2000]
        br.append((len(far) / len(ids), k, v, len(ids), collections.Counter(CBTOP[far].tolist()).most_common(2), dict(collections.Counter(lens[far].tolist()))))
br.sort(reverse=True)
say(f"   {len(br)} such phrases; {sum(1 for b in br if b[0] >= 0.5)} have half or more of their works far away")
J["bridges"] = []
for sh, k, v, n, where, lm in br[:16]:
    say(f"   {PH[k]['display'][:30]:30} here {v:3} | all {n:4} | far {sh:.0%} -> {where} {lm}")
    J["bridges"].append({"phrase": PH[k]["display"], "here": v, "all": n, "far_share": round(sh, 2), "far_regions_v2": where, "far_lens": lm})
say("   the least far (the spot's own words): " + "; ".join(f"{PH[k]['display']} {v}/{n} far {sh:.0%}" for sh, k, v, n, w_, l_ in br[-8:]))

# ------------------------------------------------------------------ 1d. the drawn map against the space
say("\n== 1d. DRAWN MAP against the space")
for k in (30, 100, 300):
    d = D2[SEED][O[SEED][:k]]
    say(f"   the seed's {k} nearest works by meaning: median map distance from the pin {np.median(d):.3f}, 90th pct {np.percentile(d, 90):.3f} "
        f"(map is 1 x 1); old regions spanned {len(set(REG[O[SEED][:k]].tolist()))}, clusters {len(set(mi[items[i]['id']].get('cluster', -1) for i in O[SEED][:k]))}")
r_in = RK[SEED][o2d[:100]]
say(f"   the 100 dots nearest the pin on the map: median rank by meaning {int(np.median(r_in))}, {int((r_in <= 100).sum())} in the top 100, {int((r_in <= 500).sum())} in the top 500")
J["map_vs_space"] = {"seed_top100_median_map_dist": round(float(np.median(D2[SEED][O[SEED][:100]])), 3),
                     "seed_top100_p90_map_dist": round(float(np.percentile(D2[SEED][O[SEED][:100]], 90)), 3),
                     "map100_in_meaning_top100": int((r_in <= 100).sum()), "map100_in_meaning_top500": int((r_in <= 500).sum()),
                     "map100_median_rank": int(np.median(r_in))}
# corpus-wide: how many of a work's 15 nearest by meaning are also near on the drawn map
rng = np.random.default_rng(7)
widx = np.where(work)[0]
samp = rng.choice(widx, 2000, replace=False)
Cw, XYw = C[widx], XY[widx]
hit = {15: [], 50: [], 150: []}
for a in range(0, len(samp), 250):
    part = samp[a:a + 250]
    sm = C[part] @ Cw.T
    d2 = ((XY[part][:, None, :] - XYw[None, :, :]) ** 2).sum(-1)
    for n, i in enumerate(part):
        me = np.where(widx == i)[0][0]
        sm[n, me] = -9
        d2[n, me] = 9
        hd = np.argpartition(-sm[n], 15)[:15]
        rk2 = np.argsort(np.argsort(d2[n]))
        for k in hit:
            hit[k].append(float((rk2[hd] < k).mean()))
say("   corpus-wide (2,000 sampled works): share of a work's 15 nearest by meaning that are among its nearest on the drawn map: "
    + ", ".join(f"{np.mean(v):.0%} within {k}" for k, v in hit.items()))
J["map_vs_space"]["corpus_recall_of_15nn"] = {str(k): round(float(np.mean(v)), 3) for k, v in hit.items()}
say("   (twins sit on one dot, so identical positions count as near)")

# ------------------------------------------------------------------ 2. vocabulary: do the two ways of saying it meet?
say("\n== 2. VOCABULARY: other ways in, measured against the seed")
say("   cols: cosine of the two raw queries | top-100 overlap with the seed | median seed-rank of this query's 30 nearest | pin distance | pin's region (old) | top-30 lens mix")
J["vocabulary"] = {}
for q in OTHER:
    ov = len(set(O[SEED][:100]) & set(O[q][:100]))
    med = int(np.median(RK[SEED][O[q][:30]]))
    d = float(np.linalg.norm(PIN[SEED] - PIN[q]))
    pr = RNAME[collections.Counter(REG[O[q][:20]].tolist()).most_common(1)[0][0]]
    mix = dict(collections.Counter(lens[O[q][:30]].tolist()))
    cl = float((D2[SEED][work] < d).mean())
    say(f"   {q[:46]:46} cos {float(QV[SEED] @ QV[q]):.2f} | overlap {ov:3} | median seed-rank {med:5} | pin d {d:.2f} ({cl:.0%} of works closer) | {pr[:30]:30} | {mix}")
    J["vocabulary"][q] = {"cos": round(float(QV[SEED] @ QV[q]), 3), "overlap100": ov, "median_seed_rank_of_top30": med, "pin_dist": round(d, 3),
                          "pin_region_old": pr, "mix30": mix}
for q in ("multiplayer with agents", "human-AI collaboration in software development"):
    say(f"-- '{q}': 6 nearest works")
    for i in O[q][:6]:
        say(f"   {S[q][i]:.3f} seed #{RK[SEED][i]:<5} {label(i, 84)}")
# builders' words against HCI words, inside the target set
b_idx = np.where(TSETS[list(FAM)[2]]["dev_short"])[0]
h_idx = np.where(TSETS[list(FAM)[1]]["dev_short"])[0]
cross = C[b_idx] @ C[h_idx].T
allm = C[b_idx] @ C[widx].T
say(f"   builder-word targets ({len(b_idx)}) against HCI-word targets ({len(h_idx)}): mean cosine {cross.mean():.3f}; against all works {allm.mean():.3f}; "
    f"lens mix builder {dict(collections.Counter(lens[b_idx].tolist()))}, HCI {dict(collections.Counter(lens[h_idx].tolist()))}")
nb = 0
for n, i in enumerate(b_idx):  # is the nearest HCI-word target among a builder-word target's 50 nearest works?
    thr = np.sort(allm[n])[-51]
    nb += int(cross[n].max() >= thr)
say(f"   builder-word targets with an HCI-word target among their 50 nearest works: {nb} of {len(b_idx)}")
J["vocabulary"]["builder_vs_hci"] = {"n_builder": int(len(b_idx)), "n_hci": int(len(h_idx)), "mean_cos": round(float(cross.mean()), 3),
                                     "mean_cos_all": round(float(allm.mean()), 3), "builder_with_hci_in_50nn": nb}

# ------------------------------------------------------------------ 2. hubs
say("\n== 2. HUBS")
for q in ("AI agents", "coding agents", "IDE", "user interfaces"):
    say(f"   seed top-100 shared with '{q}' top-100: {len(set(O[SEED][:100]) & set(O[q][:100]))}; with its top-1000: {len(set(O[SEED][:100]) & set(O[q][:1000]))}")
AG = re.compile(r"\bagent", re.I)
UI = re.compile(r"\b(interfaces?|UI|UX|IDEs?|editors?|environments?|canvas|terminal|workspace|design\w*|interaction)\b", re.I)
DV = re.compile(r"\b(cod(e|ing|ebase)|develop\w+|programm\w+|software|IDEs?|engineer\w*)\b", re.I)
for k in (30, 100, 300):
    ix = O[SEED][:k]
    a = sum(1 for i in ix if AG.search(SHORT[i]))
    u = sum(1 for i in ix if UI.search(SHORT[i]))
    dv = sum(1 for i in ix if DV.search(SHORT[i]))
    al = sum(1 for i in ix if AG.search(SHORT[i]) and UI.search(SHORT[i]) and DV.search(SHORT[i]))
    say(f"   seed top {k}: line says agent {a}, an interface word {u}, a development word {dv}, all three {al}")
    J.setdefault("hubs", {})[f"top{k}"] = {"agent": a, "interface": u, "dev": dv, "all3": al}
say(f"   corpus: lines that say agent {sum(1 for i in widx if AG.search(SHORT[i]))} of {NW}; kept phrase 'AI agent' in {PH['ai agent']['df']} items, 'coding agent' in {PH['coding agent']['df']}")
indeg = collections.Counter(b for r in items if not r.get("twin_of") for b in G8[r["id"]])
v = np.array([indeg.get(items[i]["id"], 0) for i in widx])
say(f"   how often a work is in others' 8 nearest: median {int(np.median(v))}, 99th pct {int(np.percentile(v, 99))}, max {int(v.max())}, never {int((v == 0).sum())} of {NW}")
J["hubs"]["indegree"] = {"median": int(np.median(v)), "p99": int(np.percentile(v, 99)), "max": int(v.max()), "never": int((v == 0).sum())}
say("   most-listed works: " + " | ".join(f"{indeg[items[i]['id']]}x {SHORT[i][:50]}" for i in widx[np.argsort(-v)[:5]]))

# ------------------------------------------------------------------ 2. the corpus window and its gaps
say("\n== 2. CORPUS: who is in it as a competitor?")
PROD = ["Cursor", "Windsurf", "Zed", "Warp", "Devin", "Claude Code", "Codex", "Copilot", "Antigravity", "Kiro", "Cline", "OpenCode", "Conductor",
        "Jules", "Replit", "Lovable", "Bolt", "Amp", "Factory", "Augment", "Aider", "Goose", "Roo"]
J["products"] = {}
for p in PROD:
    rx = re.compile(r"(?<![A-Za-z])" + re.escape(p) + r"(?![A-Za-z])")
    c = collections.Counter(str(lens[i]) for i in widx if rx.search(SHORT[i]))
    yc_name = [items[i]["title"] for i in widx if lens[i] == "yc" and items[i]["title"].strip().lower() == p.lower()]
    J["products"][p] = {"lines": dict(c), "is_yc_company": bool(yc_name)}
say("   product name in the embedded line, by lens (a word match, so 'Cursor' or 'Bolt' can mean other things):")
say("   " + "; ".join(f"{p} {sum(v['lines'].values())} {v['lines']}" for p, v in J["products"].items() if sum(v["lines"].values())))
say("   of these, a YC company entry of that name: " + (", ".join(p for p, v in J["products"].items() if v["is_yc_company"]) or "none"))
ycn = [i for i in O[SEED] if lens[i] == "yc"]
say(f"   YC companies among the seed's nearest 100 / 300 / 1000 works: {sum(1 for i in O[SEED][:100] if lens[i] == 'yc')} / {sum(1 for i in O[SEED][:300] if lens[i] == 'yc')} / {sum(1 for i in O[SEED][:1000] if lens[i] == 'yc')}; "
    f"batches of the 30 nearest YC companies: {dict(collections.Counter(items[i]['source_label'] for i in ycn[:30]))}")

YCREF = re.compile(r"coding agents?|agentic (coding|engineering|development)|\bIDEs?\b|code editors?|(dev|development|coding) environments?|"
                   r"Claude Code|\bCursor\b|\bCodex\b|vibe cod", re.I)
ycall = [i for i in widx if lens[i] == "yc"]
ref_full = [i for i in ycall if YCREF.search(FULL[i])]
ref_line = [i for i in ref_full if YCREF.search(SHORT[i])]
comp = np.mean([S[q] for q in [SEED] + VARIANTS], axis=0)  # the four wordings together
ycr_seed = {i: n + 1 for n, i in enumerate(ycn)}
ycr_comp = {i: n + 1 for n, i in enumerate(sorted(ycall, key=lambda i: -comp[i]))}
say(f"   YC companies whose one-liner or description names coding agents, an IDE, a code editor, a dev environment, Claude Code, Cursor, Codex or vibe coding: {len(ref_full)} of {len(ycall)}; "
    f"{len(ref_line)} say so in the one-liner (the embedded line)")
for nm, rr in (("the seed", ycr_seed), ("the four wordings together", ycr_comp)):
    say(f"   of those {len(ref_full)}, in the YC list's top 20 / 50 / 100 for {nm}: {sum(1 for i in ref_full if rr[i] <= 20)} / {sum(1 for i in ref_full if rr[i] <= 50)} / {sum(1 for i in ref_full if rr[i] <= 100)}; "
        f"of the top 20, {sum(1 for i in ref_full if rr[i] <= 20)} are in the reference set")
J["competitors"] = {"yc_ref_full": len(ref_full), "yc_ref_line": len(ref_line), "yc_total": len(ycall),
                    "seed_top": {str(k): sum(1 for i in ref_full if ycr_seed[i] <= k) for k in (20, 50, 100)},
                    "four_wordings_top": {str(k): sum(1 for i in ref_full if ycr_comp[i] <= k) for k in (20, 50, 100)}}
say("   YC list for the four wordings together, top 12:")
for i in sorted(ycall, key=lambda i: -comp[i])[:12]:
    say(f"      {comp[i]:.3f} {'ref' if i in set(ref_full) else '   '} {label(i, 90)}")
show = [i for i in widx if lens[i] == "news" and SHORT[i].startswith("Show HN")]
say(f"   Show HN launches (150+ points): {len(show)} in the corpus; {sum(1 for i in O[SEED][:300] if i in set(show))} in the seed's nearest 300: "
    + " | ".join(SHORT[i][9:70] for i in O[SEED][:300] if i in set(show)))
J["competitors"]["show_hn_total"], J["competitors"]["show_hn_top300"] = len(show), sum(1 for i in O[SEED][:300] if i in set(show))

# what a full-text space would have to work with: the text each lens holds beyond the one embedded line
say("-- text beyond the embedded line, per lens (works): share with 200+ more characters | median characters of the line | median characters of everything")
J["longer_text"] = {}
EXTRA = np.array([len(FULL[i].strip()) - len(SHORT[i]) for i in range(N)])
for L in LENSES:
    ix = np.array([i for i in widx if lens[i] == L])
    J["longer_text"][L] = {"works": len(ix), "share_200_more": round(float((EXTRA[ix] >= 200).mean()), 3),
                           "median_line_chars": int(np.median([len(SHORT[i]) for i in ix])), "median_all_chars": int(np.median([len(FULL[i].strip()) for i in ix]))}
    v = J["longer_text"][L]
    say(f"   {L:9} {v['works']:6} works | {v['share_200_more']:.0%} | {v['median_line_chars']:4} | {v['median_all_chars']:5}")
for nm, m in (("multiplayer-agent works (8, by hand)", np.isin(np.arange(N), [pos[x] for x in MULTI_AGENT])), ("targets visible in the line", ANY_SHORT), ("targets only in the longer text", ANY_HID)):
    ix = np.where(m & work)[0]
    J["longer_text"][nm] = {"n": len(ix), "with_200_more": int((EXTRA[ix] >= 200).sum()), "lens": dict(collections.Counter(lens[ix].tolist()))}
    say(f"   {nm}: {int((EXTRA[ix] >= 200).sum())} of {len(ix)} have 200+ more characters; lens mix {dict(collections.Counter(lens[ix].tolist()))}")
say("   the 8 multiplayer-agent works, more characters than the line: " + ", ".join(f"{x} {int(EXTRA[pos[x]])}" for x in MULTI_AGENT))

# expansion: does the landing spot's own centre pull the targets closer than the words did?
cen = unit(C[S0].astype(np.float64).mean(0)).astype(np.float32)
RK2 = ranks(order(C @ cen))
say("\n== 3. A TEST OF 'the place, not the words': rank from the centre of the 20 nearest works against rank from the query")
J["expansion"] = {}
for nm, m in (("multiplayer, agents (8 by hand)", np.isin(np.arange(N), [pos[x] for x in MULTI_AGENT])), ("any family, visible", ANY_SHORT)):
    idx = np.where(m & work)[0]
    say(f"   {nm}: median rank {int(np.median(RK[SEED][idx]))} from the query, {int(np.median(RK2[idx]))} from the place; in top 500: {int((RK[SEED][idx] <= 500).sum())} against {int((RK2[idx] <= 500).sum())} of {len(idx)}")
    J["expansion"][nm] = {"median_rank_query": int(np.median(RK[SEED][idx])), "median_rank_place": int(np.median(RK2[idx])),
                          "top500_query": int((RK[SEED][idx] <= 500).sum()), "top500_place": int((RK2[idx] <= 500).sum()), "n": int(len(idx))}

# ------------------------------------------------------------------ key numbers, to set two spaces side by side
ts, mp = J["target_summary"], {m["id"]: m for m in J["multiplayer_items"]}
trio = lambda d: f"median rank {d['median_rank']}, top 100 / 500 / 1000: {d['top100']} / {d['top500']} / {d['top1000']} of {d['n']}"
pt = {t["phrase"]: t["rank_by_meaning"] for t in J["phrase_map"]["targets"]}
KEY = {
    "seed top 30, lens mix": J["seed"]["mix"]["30"]["lens"],
    "seed top 100, lens mix": J["seed"]["mix"]["100"]["lens"],
    "seed top 100, share of the top-100 of each other wording": {q: v["overlap100"] for q, v in J["wording"].items()},
    "multiplayer-agent works (8, by hand): rank of each": {x: mp[x]["rank"] for x in MULTI_AGENT},
    "multiplayer-agent works: median rank | in the top 500": f"{int(np.median([mp[x]['rank'] for x in MULTI_AGENT]))} | {sum(1 for x in MULTI_AGENT if mp[x]['rank'] <= 500)} of 8",
    "multiplayer-agent works: hops over the 8 links": {x: mp[x]["hop8"] for x in MULTI_AGENT},
    "targets whose title line shows it": trio(ts["any family | in line"]),
    "targets that show it only in the longer text": trio(ts["any family | text only"]),
    "builder-worded targets (title line)": trio(ts[list(FAM)[2] + " | in line"]),
    "builder-worded targets (longer text only)": trio(ts[list(FAM)[2] + " | text only"]),
    "HCI-worded targets (title line)": trio(ts[list(FAM)[1] + " | in line"]),
    "HCI-worded targets (longer text only)": trio(ts[list(FAM)[1] + " | text only"]),
    "title-line targets in the nearest 100 / 300 / 1000 by meaning": [J["routes"][f"top{k}"]["by_meaning"] for k in (100, 300, 1000)],
    "title-line targets in the nearest 100 / 300 / 1000 dots of the drawn map": [J["routes"][f"top{k}"]["on_map"] for k in (100, 300, 1000)],
    "walk of 2 hops, 8 links: works reached | title-line targets": f"{J['routes']['walk_8 nn_2']['works']} | {J['routes']['walk_8 nn_2']['targets']}",
    "walk of 2 hops, 8 + lens links: works reached | title-line targets": f"{J['routes']['walk_8 nn + lens_2']['works']} | {J['routes']['walk_8 nn + lens_2']['targets']}",
    "phrase rank by meaning from the seed (of the kept phrases)": {k: pt.get(k) for k in ("multiplayer agents", "human-agent collaboration", "agent collaboration",
                                                                                         "human-ai collaboration", "AI teammate", "mixed-initiative system", "background agents")},
    "query 'human-AI collaboration in software development': top-100 shared with the seed": J["vocabulary"]["human-AI collaboration in software development"]["overlap100"],
    "query 'multiplayer with agents': top-100 shared with the seed": J["vocabulary"]["multiplayer with agents"]["overlap100"],
    "YC companies that name coding agents, IDEs etc. in their text (n) in the seed's YC top 20 / 50 / 100": f"{list(J['competitors']['seed_top'].values())} of {J['competitors']['yc_ref_full']}",
    "drawn map: share of a work's 15 nearest by meaning among its 15 / 50 / 150 nearest dots": list(J["map_vs_space"]["corpus_recall_of_15nn"].values()),
    "ranking from the place instead of the words (title-line targets): median rank": f"{J['expansion']['any family, visible']['median_rank_query']} -> {J['expansion']['any family, visible']['median_rank_place']}",
}
J["key"] = KEY
bpath = os.path.join(HERE, "out", "probe.json")
BASE = None if BASELINE or not os.path.exists(bpath) else json.load(open(bpath)).get("key")
say("\n== KEY NUMBERS" + (" (second line of each: the title-only run, research/flaneur/out/probe.json)" if BASE else " (the baseline another space is set against)"))
if OLD_DRAWING:
    say("   the drawn-map lines still use the title-only drawing (see the note at the top)")
for k, v in KEY.items():
    say(f"   {k}: {v}")
    if BASE and k in BASE:
        say(f"   {'title-only':>{len(k)}}: {BASE[k]}")
    elif BASE:
        say(f"   {'title-only':>{len(k)}}: (not in the baseline file; rerun probe.py with no argument)")

json.dump(J, open(os.path.join(OUT, "probe.json"), "w"), ensure_ascii=False, indent=1, default=str)
open(os.path.join(OUT, "probe.txt"), "w").write("\n".join(LINES) + "\n")
print("\nwrote", os.path.join(OUT, "probe.txt"), "and probe.json")
