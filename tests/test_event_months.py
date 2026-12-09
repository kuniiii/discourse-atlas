"""An AI Engineer event's month (build_spoken.event_months): the seed's month stands unless the event's first video went
up more than LATE_MONTHS months later; then every talk of the event takes the month of its first video."""
from build_spoken import LATE_MONTHS, event_months


def talk(i, source, month):
    return {"id": f"T{i}", "lens": "talks", "source": source, "date": month, "month": month,
            "url": f"https://www.youtube.com/watch?v=vid{i}"}


def run(rows, uploads):
    aie = {f"vid{i}": {"upload_date": u} for i, u in uploads.items()}
    stats = {}
    event_months(rows, aie, stats)
    return stats["AI Engineer events moved to the month of their first video"]


def test_late_event_takes_its_first_video_month():
    rows = [talk(1, "AI Engineer NYC", "2026-02"), talk(2, "AI Engineer NYC", "2026-02")]
    moved = run(rows, {1: "20261112", 2: "20261012"})
    assert [(r["date"], r["month"]) for r in rows] == [("2026-10", "2026-10")] * 2
    assert moved == {"AI Engineer NYC": "2026-02 -> 2026-10 (2 talks)"}


def test_videos_within_the_gap_keep_the_listed_month():
    first = f"2025-{6 + LATE_MONTHS:02d}"   # exactly LATE_MONTHS after June: not more
    rows = [talk(1, "AI Engineer World's Fair", "2025-06")]
    assert run(rows, {1: first.replace("-", "") + "15"}) == {}
    assert rows[0]["month"] == "2025-06"


def test_other_talks_and_events_without_videos_are_left_alone():
    rows = [talk(1, "AI Engineer CODE", "2025-01"), dict(talk(2, "Figma Config: Config 2025", "2025-01"), taken_whole=True)]
    assert run(rows, {2: "20251201"}) == {}
    assert [r["month"] for r in rows] == ["2025-01", "2025-01"]
