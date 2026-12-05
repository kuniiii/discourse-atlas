"""Link check and Hacker News refetch on a sample (data-embarrassments, 5 Dec 2026). Outside fetches, all through polite.

At most BUDGET requests in one run, split by link kind, each on the service's own route:
  hn      the official HN API (hacker-news.firebaseio.com item JSON): the story exists, is not dead or deleted, and
          its points now against the corpus snapshot. Half are likely picks, half random November 2026 stories,
          since November's points come from a 2 Dec snapshot.
  doi     the DOI handle API (doi.org/api/handles/DOI): the DOI resolves to a URL. The publisher's page is not fetched
          (ACM's site refuses bots, and a refusal would block the host for every agent).
  arxiv   a HEAD request on arxiv.org/abs/ID, at arxiv.org's 15 s crawl delay.
  yc      the company page on www.ycombinator.com.
  other   podcast episode pages, one request each.
YouTube links are not checked: the only keyless route (oEmbed) answers 401 for videos that cannot be embedded, and
polite treats 401 as a block of the whole host.

A result is kept per URL in launch-checks/data-embarrassments/links.json, and a URL already there is never fetched
again, so a run can stop and resume.

Run: .venv/bin/python scripts/launch/check_links.py [--root DIR] [--budget 195]
--root is the checkout whose data is read (default: this one). The untracked corpus files are not in git: from a
fresh worktree, pass the checkout that has them.
"""
import argparse
import json
import os
import pathlib
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "net"))  # scripts/net/polite.py
from common import OUT, link, load_atlas, title  # noqa: E402
try:
    import polite  # noqa: E402  every outside request goes through the shared limiter (scripts/net/polite.py)
except ImportError:
    sys.exit("check_links.py: scripts/net/polite.py is missing. It is the rate limiter every outside request goes "
             "through, and it ships with this repo: restore it (git checkout scripts/net/polite.py). "
             "This script does not fetch without it.")

AGENT = "discourse-atlas/0.5 (+https://github.com/kuniiii/discourse-atlas) (launch link check)"
SPLIT = {"hn_picks": 60, "hn_november": 40, "doi": 35, "arxiv": 25, "yc": 20, "other": 15}
SEED = 20261205


def plan(d, picks, split):
    """Which works to check, by kind. Picks come from names-sample.json (the likely picks of the 78 places)."""
    it = d["items"]
    rnd = random.Random(SEED)
    prefix = d["url_prefixes"]
    kind = lambda k: {0: "arxiv", 1: "hn", 2: "doi", 4: "yc"}.get(it["p"][k], "youtube" if "youtube.com" in prefix[it["p"][k]] else "other")
    twin = {a for a, _ in d["twins"]}
    works = [k for k in range(len(it["id"])) if k not in twin]
    pk = sorted(set(picks))
    out = []
    hn_p = [k for k in pk if kind(k) == "hn"]
    out += [("hn_picks", k) for k in rnd.sample(hn_p, min(split["hn_picks"], len(hn_p)))]
    nov = [k for k in works if kind(k) == "hn" and it["d"][k].startswith("2026-11") and k not in set(hn_p)]
    out += [("hn_november", k) for k in rnd.sample(nov, min(split["hn_november"], len(nov)))]
    doi_p = [k for k in pk if kind(k) == "doi"]
    out += [("doi", k) for k in rnd.sample(doi_p, min(split["doi"], len(doi_p)))]
    ax = [k for k in works if kind(k) == "arxiv"]
    out += [("arxiv", k) for k in rnd.sample(ax, split["arxiv"])]
    yc = [k for k in works if kind(k) == "yc"]
    out += [("yc", k) for k in rnd.sample(yc, split["yc"])]
    oth = [k for k in pk if kind(k) == "other"]
    out += [("other", k) for k in rnd.sample(oth, min(split["other"], len(oth)))]
    return out


def check(d, group, k):
    it = d["items"]
    url = link(d, k)
    r = {"group": group, "id": it["id"][k], "title": title(d, k)[:120], "url": url, "date": it["d"][k], "signal": it["sg"][k],
         "checked": time.strftime("%Y-%m-%dT%H:%M:%S")}
    try:
        if group.startswith("hn"):
            j = polite.get_json(f"https://hacker-news.firebaseio.com/v0/item/{it['u'][k]}.json", AGENT)
            if not j or j.get("deleted") or j.get("dead"):
                r.update(ok=False, why="gone" if not j else "deleted" if j.get("deleted") else "dead")
            else:
                r.update(ok=True, points_now=j.get("score"), points_then=it["sg"][k])
        elif group == "doi":
            doi = it["u"][k]
            j = polite.get_json(f"https://doi.org/api/handles/{doi}?type=URL", AGENT)
            urls = [v["data"]["value"] for v in j.get("values", []) if v.get("type") == "URL"]
            r.update(ok=j.get("responseCode") == 1 and bool(urls), resolves_to=(urls or [None])[0])
        elif group == "arxiv":
            polite.get(url, AGENT, method="HEAD")
            r.update(ok=True)
        else:
            polite.get(url, AGENT)
            r.update(ok=True)
    except polite.Blocked as e:
        r.update(ok=None, why="refused bots (host now marked blocked by polite): " + str(e)[:120])
    except polite.Refused as e:
        r.update(ok=False, why=str(e)[:160])
    except Exception as e:  # noqa: BLE001  a network failure is a result, not a crash
        r.update(ok=None, why=f"{type(e).__name__}: {str(e)[:120]}")
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parent.parent.parent))
    ap.add_argument("--budget", type=int, default=195)
    a = ap.parse_args()
    d = load_atlas(a.root)
    ix = {i: k for k, i in enumerate(d["items"]["id"])}
    sample = json.loads((OUT / "names-sample.json").read_text())
    picks = [ix[r["id"]] for p in sample["places"] for r in p["picks"]]
    path = OUT / "links.json"
    done = json.loads(path.read_text()) if path.exists() else {"agent": AGENT, "results": []}
    seen = {r["url"] for r in done["results"]}
    todo = [(g, k) for g, k in plan(d, picks, SPLIT) if link(d, k) not in seen]
    budget = a.budget - len(done["results"])
    print(f"planned {len(todo)} new, budget left {budget}")
    for g, k in todo[:max(0, budget)]:
        r = check(d, g, k)
        done["results"].append(r)
        path.write_text(json.dumps(done, ensure_ascii=False, indent=1))
        print(r["group"], r["id"], r.get("ok"), r.get("why", "")[:80], r.get("points_then"), r.get("points_now"), flush=True)


if __name__ == "__main__":
    main()
