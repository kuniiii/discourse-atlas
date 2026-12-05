"""Parsing for fetch_venues.py, with no network: Crossref work records into venue paper rows."""
import html, re

SKIP_TITLES = re.compile(r"^(front matter|session details|table of contents|keynote|welcome|message from)", re.I)


def plain(s):
    """Crossref titles and abstracts carry JATS tags and entities: plain text, one space between words."""
    s = re.sub(r"<[^>]+>", " ", s or "")
    return " ".join(html.unescape(s).split())


def date_of(x):
    """A Crossref record's published (or issued) date as YYYY, YYYY-MM or YYYY-MM-DD; None when it has none."""
    p = (x.get("published") or x.get("issued") or {}).get("date-parts", [[None]])[0]
    return "-".join(f"{v:02d}" if i else str(v) for i, v in enumerate(p) if v) if p and p[0] else None


def paper_row(x, volume_doi=None):
    """A Crossref record -> a paper row, or None for what is not a paper: other types, untitled records, the volume
    record itself, front matter and session pages."""
    doi = x["DOI"].lower()
    title = plain((x.get("title") or [""])[0])
    if x.get("type") not in ("proceedings-article", "journal-article") or not title or doi == (volume_doi or "").lower():
        return None
    if SKIP_TITLES.match(title):
        return None
    return {"doi": doi, "title": title, "date": date_of(x), "crossref_abstract": plain(x.get("abstract")),
            "volume": x.get("volume"), "issue": x.get("issue"), "pages": x.get("page")}
