"""Freeze the round-1 seed into areas/ai-discourse/labels/seed-2026-11-30.jsonl (pipeline/DESIGN.md step 5, 5 Dec 2026).

The seed is data/derived/items.json (round 1, 30 Nov 2026) as build_corpus.py used to turn it into rows, with the
abstracts it took from data/derived/abstracts.json, news_text.json and the dead raw files venue-abstracts-s2.json and
arxiv-abstracts.json. build_corpus.py now reads the frozen file instead, so none of those files are read any more.
This script is the record of how the frozen file was made; it only needs to run again if the seed itself changes.
data/derived/ was made by build_derived.sh (it left the tree with attic/code, see ARCHIVE.md) from the round-1 data/
files; neither is public.

What each frozen row is for (its "_role", dropped when build_corpus reads the row):
  talk        the AI Engineer talks (1,359 rows; 1,339 reach the corpus). Kept whole: title only, no fetched text.
  uist        the UIST papers of the round-1 sample, which keep their old ids. When the abstract is the one in
              corpus/raw/uist-s2.json, the text is left out ("_text_from": "uist-s2") and filled in again on reading.
              The 81 adjunct papers leave the corpus at once (companion and adjunct filter), so their text is left out.
  replaced    HN stories, arXiv papers and CHI, DIS, IUI, C&C, PACM HCI papers that the whole-history and whole-venue
              fetches replace. Only what the replacement reads is kept: the id (so it stays with its story or paper),
              the old theme and currents overlay, and the url, lens, source group, venue and track that match it.
  newsletter  newsletter posts. They always leave the corpus (the clean-up of 1 Dec), but a Hacker News story whose
              title one of them shares lists it in also_in. Kept without their text.
Left out:     the 136 social posts. They came from a personal list, not an AI source, always left the
              corpus, and never set an also_in. (So corpus/work/dropped-not-ai.jsonl no longer lists them.)

  .venv/bin/python scripts/corpus/freeze_seed.py           # writes the file
  .venv/bin/python scripts/corpus/freeze_seed.py --check   # says whether the file on disk equals a fresh freeze
"""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_corpus import ROOT, RAW, LABELS, SEED, TRACK, doi_of, strip_talk_tail  # noqa: E402

REPLACED_KEEP = ("id", "lens", "source_group", "url", "venue", "track", "theme_old", "currents_old")


def seed_rows():
    """build_corpus.py's seed loop as it was on 5 Dec 2026 (commit 2a65b1e), unchanged."""
    old = json.load(open(os.path.join(ROOT, "data", "derived", "items.json")))
    abstracts = json.load(open(os.path.join(ROOT, "data", "derived", "abstracts.json")))
    news_text = json.load(open(os.path.join(ROOT, "data", "derived", "news_text.json")))
    s2 = json.load(open(os.path.join(RAW, "venue-abstracts-s2.json")))
    ax = json.load(open(os.path.join(RAW, "arxiv-abstracts.json")))
    uist = json.load(open(os.path.join(RAW, "uist-s2.json")))
    uist_by_doi = {(p.get("externalIds") or {}).get("DOI", "").lower(): p for p in uist}

    out, stats = [], collections.Counter()
    for it in old:
        r = {k: it.get(k) for k in ("id", "lens", "source", "source_label", "source_kind", "source_group", "date", "month",
                                    "url", "ext_url", "views", "cites", "hn_points", "speakers", "org")}
        r["title"] = it.get("clean_title") or it["title"]
        if it["lens"] == "talks" and not it.get("speakers"):
            r["title"] = strip_talk_tail(r["title"])
        r["raw_title"] = it["title"]
        r["theme_old"], r["currents_old"] = it.get("theme"), it.get("currents") or []
        if it["lens"] == "talks":
            r["text"], r["text_kind"] = "", "title only"
        elif it["lens"] == "news":
            r["text"] = news_text.get(it["id"], "")
            r["text_kind"] = "title and post" if r["text"] else "title only"
        else:
            doi = doi_of(it["url"])
            full = None
            if doi:
                full = (uist_by_doi.get(doi) or {}).get("abstract") or (s2.get(doi) or {}).get("abstract")
                r["track"] = TRACK.get(doi.split("/")[1].split(".")[0], "main")
                r["venue"] = it.get("source_label")
            else:
                aid = re.sub(r"v\d+$", "", it["url"].rsplit("/abs/", 1)[-1])
                full = (ax.get(aid) or {}).get("abstract")
                r["track"], r["venue"] = "preprint", "arXiv cs.HC"
            r["text"] = full or abstracts.get(it["id"], "")
            r["text_kind"] = "title and full abstract" if full else "title and abstract (cut at 700 characters)"
            stats["abstract full" if full else "abstract cut"] += 1
        out.append(r)
    return out, uist_by_doi


def frozen():
    rows, uist_by_doi = seed_rows()
    out = []
    for r in rows:
        if r["lens"] == "talks":
            out.append({"_role": "talk", **r})
        elif r.get("venue") == "UIST":
            f = dict(r)
            if r["track"] != "main":
                f["text"] = ""
            elif (uist_by_doi.get(doi_of(r["url"])) or {}).get("abstract") == r["text"]:
                f["text"], f["_text_from"] = None, "uist-s2"
            out.append({"_role": "uist", **f})
        elif r["lens"] == "research" or r.get("source_group") == "Hacker News":
            out.append({"_role": "replaced", **{k: r[k] for k in REPLACED_KEEP if k in r}})
        elif r.get("source_kind") == "newsletter":
            out.append({"_role": "newsletter", **dict(r, text="")})
        elif r.get("source_kind") == "Bluesky":
            continue
        else:
            sys.exit(f"freeze_seed: a seed row of no known kind: {r['id']} {r['lens']} {r.get('source_kind')}")
    return out


def main():
    rows = frozen()
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    if "--check" in sys.argv:
        same = os.path.exists(SEED) and open(SEED).read() == text
        print("seed file equals a fresh freeze" if same else "seed file differs from a fresh freeze")
        sys.exit(0 if same else 1)
    os.makedirs(LABELS, exist_ok=True)
    open(SEED, "w").write(text)
    print(len(rows), "rows:", dict(collections.Counter(r["_role"] for r in rows)),
          "inline texts:", sum(1 for r in rows if r.get("text")))


if __name__ == "__main__":
    main()
