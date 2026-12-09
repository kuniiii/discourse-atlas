"""Fetch the official session abstracts for the talks in the corpus, from the conferences' own sites.

Every request goes through polite (shared rate limiter, stop on 403). Everything fetched is kept under raw/
and never fetched again (delete a file to refetch it). Run from anywhere:

    python3 research/talk-abstracts/fetch.py            # all sources
    python3 research/talk-abstracts/fetch.py aie hatch  # some

Sources (see notes.md for why each one):
  aie    ai.engineer: the public talk library (videoId -> event) and one structured schedule per event
  hatch  vault.hatchconference.com: one page per main-stage talk, abstract in JSON-LD, YouTube link
  figma  config.figma.com via the Wayback Machine (the live site now shows Config 2027 only)
  terms  terms of use and robots of each site, for terms.md
"""
import gzip, json, os, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "net"))  # scripts/net/polite.py
import polite  # noqa: E402

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
AGENT = "discourse-atlas/0.5 (+https://github.com/kuniiii/discourse-atlas) (talk abstracts)"
LOG = RAW / "fetch-log.tsv"


def fetch(url, path, quiet=False):
    """Fetch url to path unless it is already on disk. Returns the path or None on a refusal."""
    path = RAW / path
    if path.exists() and path.stat().st_size > 0:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        body = polite.get(url, agent=AGENT)
    except polite.Blocked:
        raise
    except Exception as e:  # 404 and the like: note and go on
        with open(LOG, "a") as f:
            f.write(f"{url}\t{path.relative_to(RAW)}\tREFUSED {' '.join(str(e)[:160].split())}\n")
        if not quiet:
            print("  refused:", url, str(e)[:120])
        return None
    if body[:2] == b"\x1f\x8b":  # the Wayback Machine sometimes hands over the gzip as is
        body = gzip.decompress(body)
    path.write_bytes(body)
    with open(LOG, "a") as f:
        f.write(f"{url}\t{path.relative_to(RAW)}\t{len(body)}\n")
    return path


# ---------------------------------------------------------------- AI Engineer
AIE = {
    # the talk library: one row per published recording, with its YouTube id and event
    "aie/talks.json": "https://ai.engineer/api/data/talks?format=json",
    "aie/data.md": "https://ai.engineer/data.md",
    "aie/status.json": "https://ai.engineer/api/data/status",
    # one structured schedule per event, the route the site's own data guide names (get_schedule sourceUrl)
    "aie/sessions_europe_2026.json": "https://ai.engineer/europe/2026/sessions.json",
    "aie/sessions_code_2026.json": "https://ai.engineer/code/2026/sessions.json",
    "aie/sessions_worldsfair_2026.json": "https://ai.engineer/worldsfair/2026/sessions.json",
    # World's Fair 2025: the schedule page links "For hackers: Get all sessions in JSON"
    "aie/sessions_worldsfair_2025.json": "https://ai.engineer/sessions-speakers-details.json",
    "aie/schedule_worldsfair_2025.html": "https://ai.engineer/worldsfair/2025/schedule",
    # the same page links Sessionize's raw JSON for the event (the hosted schedule tool AI Engineer used)
    "aie/sessionize_worldsfair_2025_all.json": "https://sessionize.com/api/v2/w3hd2z8a/view/All",
    # Summit NY 2025 and NYC 2026: the schedule page carries the sessions in __NEXT_DATA__
    "aie/schedule_summit_2025.html": "https://ai.engineer/summit/2025/schedule",
    "aie/schedule_nyc_2026.html": "https://ai.engineer/nyc/2026/schedule",
    # CODE 2025: the schedule is a JS module (the page offers it as "aie-code-summit-2025-schedule.json")
    "aie/schedule_code_2025.html": "https://ai.engineer/code/2025/schedule",
    # CODE 2025 event page: lists the online-track speakers by name only (no abstracts)
    "aie/code_2025.html": "https://ai.engineer/code/2025",
}


def fetch_aie():
    for path, url in AIE.items():
        fetch(url, path)
    # CODE 2025: find the chunk that holds the session list from the page's own script tags
    page = (RAW / "aie/schedule_code_2025.html").read_text()
    for src in re.findall(r'src="(/2025-static/_next/static/chunks/[^"]+\.js)"', page):
        name = src.rsplit("/", 1)[1]
        if "schedule" in src or re.match(r"[0-9a-f]{4,8}-[0-9a-f]{16}\.js|\d{3,4}-[0-9a-f]{16}\.js", name):
            fetch("https://ai.engineer" + src, f"aie/code2025_chunks/{name}")


# ---------------------------------------------------------------- Hatch
def fetch_hatch():
    fetch("https://vault.hatchconference.com/sitemap-0.xml", "hatch/vault_sitemap-0.xml")
    urls = re.findall(r"<loc>([^<]+)</loc>", (RAW / "hatch/vault_sitemap-0.xml").read_text())
    for u in urls:
        m = re.match(r"https://vault\.hatchconference\.com/(2025|2026)/([^/]+)/$", u)
        if m and m.group(2) != "speaker":
            fetch(u, f"hatch/vault/{m.group(1)}_{m.group(2)}.html")


# ---------------------------------------------------------------- Figma Config (Wayback Machine)
WB = "https://web.archive.org"


def cdx(prefix, path, frm=None, to=None):
    q = f"{WB}/cdx/search/cdx?url={prefix}&output=json&fl=timestamp,original,statuscode,length&filter=statuscode:200&limit=5000"
    if frm:
        q += f"&from={frm}"
    if to:
        q += f"&to={to}"
    p = fetch(q, path)
    return json.loads(p.read_text())[1:] if p else []


def snapshot(ts, url, path):
    return fetch(f"{WB}/web/{ts}id_/{url}", path)


def latest_per_url(rows, pattern):
    """The latest capture of each distinct URL (query string dropped) that matches pattern."""
    best = {}
    for ts, orig, _st, length in rows:
        base = orig.split("?")[0].replace(":80/", "/").replace("http://", "https://")
        if re.search(pattern, base) and (base not in best or ts > best[base][0]):
            best[base] = (ts, orig, int(length or 0))
    return best


def fetch_figma():
    # Config 2026 San Francisco: the agenda page (after the event) holds every talk with its description
    snapshot("20260811", "https://config.figma.com/san-francisco/agenda/?_rsc=vovuo", "figma/wb_sf2026_agenda.txt")
    # Config 2025 San Francisco and London 2025: the agenda has no descriptions, so one page per session
    rows = cdx("config.figma.com/san-francisco/session/*", "figma/cdx_sf_session.json", "2025", "2025")
    for base, (ts, orig, _l) in sorted(latest_per_url(rows, r"/session/[0-9a-f-]{36}/$").items()):
        sid = base.rstrip("/").rsplit("/", 1)[1]
        snapshot(ts, base, f"figma/sf2025_session/{sid}.html")
    rows = cdx("config.figma.com/london/session/*", "figma/cdx_london_session.json")
    for base, (ts, orig, _l) in sorted(latest_per_url(rows, r"/session/[0-9a-f-]{36}/$").items()):
        sid = base.rstrip("/").rsplit("/", 1)[1]
        snapshot(ts, base, f"figma/london2025_session/{sid}.html")
    # speaker pages list each speaker's talk with its description: one capture per event
    for name, prefix, frm, to in [
        ("sf2025", "config.figma.com/san-francisco/speakers/*", "2025", "2025"),
        ("london2025", "config.figma.com/london/speakers/*", "2025", "2025"),
        ("india2026", "config.figma.com/india/speakers/*", "2026", "2026"),
    ]:
        rows = cdx(prefix, f"figma/cdx_{name}_speakers.json", frm, to)
        rows = [r for r in rows if "?" not in r[1] and int(r[3] or 0) > 30000]
        if rows:
            ts, orig, _s, _l = max(rows)
            snapshot(ts, orig, f"figma/wb_{name}_speakers.html")
    # Schema by Figma 2025 (28 Oct 2025): the live site still shows it; three block pages name talks and
    # speakers, with no abstracts
    for p in ["", "design-systems-powering-design-workflows", "design-systems-powering-dev-workflows", "session-popup"]:
        fetch(f"https://schema.figma.com/{p}", f"figma/schema2025/{p or 'index'}.html")
    rows = cdx("config.figma.com/india/session/*", "figma/cdx_india_session.json")
    for base, (ts, orig, _l) in sorted(latest_per_url(rows, r"/session/[0-9a-f-]{36}/$").items()):
        sid = base.rstrip("/").rsplit("/", 1)[1]
        snapshot(ts, base, f"figma/india2026_session/{sid}.html")


# ---------------------------------------------------------------- terms and robots
TERMS = {
    "terms/ai.engineer_robots.txt": "https://ai.engineer/robots.txt",
    "terms/ai.engineer_tos.html": "https://ai.engineer/tos",
    "terms/ai.engineer_llms.txt": "https://ai.engineer/llms.txt",
    "terms/config.figma.com_robots.txt": "https://config.figma.com/robots.txt",
    "terms/figma_events-tos.html": "https://www.figma.com/legal/events-tos/",
    "terms/figma_tos.html": "https://www.figma.com/legal/tos/",
    "terms/hatchconference_robots.txt": "https://www.hatchconference.com/robots.txt",
    "terms/vault.hatchconference_robots.txt": "https://vault.hatchconference.com/robots.txt",
    "terms/hatchconference_terms.html": "https://www.hatchconference.com/terms",
    "terms/vault.hatchconference_imprint.html": "https://vault.hatchconference.com/imprint/",
    "terms/sessionize_robots.txt": "https://sessionize.com/robots.txt",
    "terms/sessionize_terms-of-service.html": "https://sessionize.com/terms-of-service",
    "terms/archive.org_terms.html": "https://archive.org/about/terms.php",
    "terms/schema.figma.com_robots.txt": "https://schema.figma.com/robots.txt",
}


def fetch_terms():
    for path, url in TERMS.items():
        fetch(url, path)


if __name__ == "__main__":
    which = sys.argv[1:] or ["aie", "hatch", "terms", "figma"]
    for w in which:
        print("==", w)
        {"aie": fetch_aie, "hatch": fetch_hatch, "figma": fetch_figma, "terms": fetch_terms}[w]()
