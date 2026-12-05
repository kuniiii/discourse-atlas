"""The area's sources (area.yaml via sources.py): which entry an item belongs to, and what its topic filter does."""
import pytest

import sources


@pytest.mark.parametrize("item,want_id,want_filter", [
    ({"lens": "news", "source_kind": "Bluesky", "source_group": "Bluesky"}, "bluesky", "drop"),
    ({"lens": "news", "source_group": "Hacker News"}, "hn", "required"),
    ({"lens": "news", "source_group": "Simon Willison"}, "newsletters", "drop"),
    ({"lens": "research", "source_group": "UIST", "venue": "UIST"}, "uist", "off"),
    ({"lens": "research", "source_group": "arXiv", "venue": "arXiv cs.HC"}, "arxiv-hc", "required"),
    ({"lens": "research", "source_group": "CHI", "venue": "CHI"}, "venues", "required"),
    ({"lens": "yc", "source_group": "Y Combinator"}, "yc", "required"),
    ({"lens": "talks", "source_group": "World's Fair"}, "aie-seed", "always_in"),
    ({"lens": "talks", "source_group": "Figma Config", "taken_whole": True}, "talks-whole", "off"),
    ({"lens": "podcasts", "source_group": "Lenny"}, "podcasts", "off"),
])
def test_source_of(item, want_id, want_filter):
    s = sources.source_of(item)
    assert (s["id"], s["topic_filter"]) == (want_id, want_filter)


def test_unknown_items_are_kept_whole():
    assert sources.source_of({"lens": "zines"}) == sources.NONE


def test_matches_booleans_by_truth():
    assert sources.matches({"taken_whole": False}, {}) and not sources.matches({"taken_whole": False}, {"taken_whole": True})


def test_caps_and_ids():
    assert [s["id"] for s in sources.capped()] == ["hn", "arxiv-hc"]
    assert sources.by_id("hn")["min_points"] == 150
    with pytest.raises(KeyError):
        sources.by_id("nope")
