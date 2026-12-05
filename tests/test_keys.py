"""Stable keys: item_key, doi_of, with_key, and the idkeys guard for files still keyed by positional id."""
import pytest

import idkeys
from build_corpus import doi_of, item_key, with_key


@pytest.mark.parametrize("url,want", [
    ("https://doi.org/10.1145/3706598.3713000", "doi:10.1145/3706598.3713000"),
    ("https://dx.doi.org/10.1145/ABC.D", "doi:10.1145/abc.d"),                    # lower case
    ("https://doi.org/10.1145/3706598.3713000.", "doi:10.1145/3706598.3713000"),  # sentence punctuation stripped
    ("https://doi.org/10.1145/3706598.3713000)", "doi:10.1145/3706598.3713000"),  # unbalanced bracket stripped
    ("https://doi.org/10.1002/(sici)1097(199806)49:8", "doi:10.1002/(sici)1097(199806)49:8"),  # balanced brackets kept
    ("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=5", "yt:dQw4w9WgXcQ"),
    ("https://m.youtube.com/watch?v=dQw4w9WgXcQ", "yt:dQw4w9WgXcQ"),
    # rejected on purpose: every talk in the corpus has a watch URL; other forms would need their own rule
    ("https://youtu.be/dQw4w9WgXcQ", None),
    ("https://www.youtube.com/embed/dQw4w9WgXcQ", None),
    ("https://arxiv.org/abs/2501.01234", None),   # arXiv items carry source_key; a bare URL is not enough
    ("", None),
])
def test_talk_and_paper_keys(url, want):
    assert item_key({"lens": "talks", "url": url}) == want


def test_yc_keys():
    assert item_key({"lens": "yc", "url": "https://www.ycombinator.com/companies/acme-ai?x=1"}) == "yc:acme-ai"
    assert item_key({"lens": "yc", "url": "https://www.ycombinator.com/companies/acme/"}) == "yc:acme"
    assert item_key({"lens": "yc", "url": "https://acme.com"}) is None


def test_key_and_source_key_win_over_the_url():
    assert item_key({"lens": "research", "url": "https://doi.org/10.1/x", "source_key": "arxiv:2501.1"}) == "arxiv:2501.1"
    assert item_key({"lens": "podcasts", "key": "rss:lenny#g1", "source_key": "x", "url": "https://doi.org/10.1/x"}) == "rss:lenny#g1"


def test_doi_of_ignores_other_links():
    assert doi_of("https://example.com/doi/10.1/x") is None
    assert doi_of(None) is None


def test_with_key_puts_the_key_after_the_id():
    r = {"lens": "talks", "id": "T1", "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "title": "t"}
    out = with_key(r)
    assert list(out) == ["lens", "id", "key", "url", "title"] and out["key"] == "yt:dQw4w9WgXcQ"


def test_with_key_moves_an_existing_key_next_to_the_id():
    r = {"lens": "podcasts", "key": "rss:lenny#g1", "id": "P1", "title": "t"}
    out = with_key(r)
    assert list(out) == ["lens", "id", "key", "title"] and out["key"] == "rss:lenny#g1"


@pytest.fixture
def idmap(monkeypatch):
    saved = []
    monkeypatch.setattr(idkeys, "_M", {"R1": "doi:10.1/a", "R2": None})
    monkeypatch.setattr(idkeys, "save", lambda M, made=None: saved.append(dict(M)))
    return saved


def test_idkeys_check_passes_and_fails(idmap):
    idkeys.check([("R1", "doi:10.1/a")], "t")
    with pytest.raises(SystemExit, match="R1: was doi:10.1/a, now doi:10.1/b"):
        idkeys.check([("R1", "doi:10.1/b")], "t")
    with pytest.raises(SystemExit, match="R9: not in id-keys.json"):
        idkeys.check([("R9", "doi:10.1/z")], "t")


def test_idkeys_add_records_new_and_guards_known(idmap):
    assert idkeys.add([("R1", "doi:10.1/a"), ("R3", "hn:1")]) == 1
    assert idmap[-1]["R3"] == "hn:1"
    with pytest.raises(SystemExit):
        idkeys.add([("R2", "hn:2")])   # a known id (left the corpus) may not take a new item
