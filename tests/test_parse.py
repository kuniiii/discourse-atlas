"""Source parsing on hand-written fixtures (tests/fixtures/), through the parse_* modules: no fetcher is imported."""
import json, pathlib

import pytest

import parse_history as H
import parse_html
import parse_podcasts
import parse_venues as V

FIX = pathlib.Path(__file__).parent / "fixtures"


def test_arxiv_atom_page():
    total, entries = H.arxiv_page((FIX / "arxiv_page.xml").read_bytes())
    rows = [H.arxiv_row(e) for e in entries]
    assert total == 2 and len(rows) == 2
    a, b = rows
    assert a["id"] == "2501.00001" and a["title"] == "A Made-Up Study of Typing" and a["summary"] == "We study typing. Twice."
    assert a["primary"] == "cs.HC" and a["categories"] == ["cs.HC", "cs.AI"]
    assert (a["doi"], a["journal_ref"], a["comment"]) == ("10.1145/0000000.0000001", "Proc. Imaginary 2025", "10 pages")
    assert b["primary"] == "cs.CL" and b["doi"] is None and b["published"] == "2025-01-03T10:00:00Z"


def test_arxiv_id_drops_the_version():
    assert H.arxiv_id("http://arxiv.org/abs/2501.01234v12") == "2501.01234"
    assert H.arxiv_id("http://arxiv.org/abs/cs/0101001v1") == "cs/0101001"


def test_hn_rows_keep_the_fields_and_guard_the_cap():
    res = json.loads((FIX / "hn_algolia.json").read_text())
    rows = H.hn_rows(res)
    assert [r["objectID"] for r in rows] == ["1001", "1002"] and set(rows[0]) == set(H.HN_FIELDS)
    with pytest.raises(AssertionError):
        H.hn_rows({"nbHits": 1001, "hits": []})


@pytest.mark.parametrize("s,want", [
    ("A <i>Made-Up</i> Paper &amp; Its Title", "A Made-Up Paper & Its Title"),
    ("<jats:p>Two   spaces\nand a line</jats:p>", "Two spaces and a line"),
    (None, ""),
])
def test_plain(s, want):
    assert V.plain(s) == want


@pytest.mark.parametrize("x,want", [
    ({"published": {"date-parts": [[2025, 4, 26]]}}, "2025-04-26"),
    ({"published": {"date-parts": [[2025, 4]]}}, "2025-04"),
    ({"issued": {"date-parts": [[2026]]}}, "2026"),
    ({"published": {"date-parts": [[None]]}}, None),
    ({}, None),
])
def test_date_of(x, want):
    assert V.date_of(x) == want


def test_crossref_records_to_papers():
    items = json.loads((FIX / "crossref_works.json").read_text())["items"]
    rows = [V.paper_row(x, "10.1145/0000000") for x in items]
    kept = [r for r in rows if r]
    assert [r["doi"] for r in kept] == ["10.1145/0000000.0000001", "10.1145/0000000.0000003", "10.1145/0000000.0000004"]
    assert kept[0]["title"] == "A Made-Up Paper & Its Title" and kept[0]["crossref_abstract"] == "An abstract with tags ."
    assert kept[1]["date"] == "2026" and kept[2]["date"] is None


def test_podcast_feed():
    eps = parse_podcasts.episodes((FIX / "podcast_feed.xml").read_bytes(), "2025-01-01")
    assert len(eps) == 1
    e = eps[0]
    assert (e["title"], e["date"], e["guid"], e["duration"]) == ("Agents in practice", "2025-02-04", "ep-2", 3723)
    assert e["transcript_url"] == "https://example.org/ep2.vtt" and "<b>HTML</b>" in e["notes_html"]
    assert parse_podcasts.dur("45:10") == 2710 and parse_podcasts.dur("3600") == 3600 and parse_podcasts.dur("") is None


def test_linked_page_text():
    body = (FIX / "linked_page.html").read_bytes()
    desc, text, title = parse_html.extract(parse_html.decode(body, "text/html"))
    assert desc == "The longer & better description of the post." and title == "A Made-Up Post"
    assert text.startswith("The first paragraph") and "Short." not in text and "navigation" not in text
    assert "Footer" not in text and "not text" not in text


def test_hn_comment_html():
    assert parse_html.strip_html("First<p>Second &amp; <i>third</i>") == "First\n\nSecond & third"
    assert parse_html.cut("one two three", 8) == "one two ..." and parse_html.cut("short", 8) == "short"
