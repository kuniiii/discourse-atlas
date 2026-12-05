"""The corpus window from the area config (area.yaml `window:`): months, quarters, years and the settle days, derived
in one place instead of typed into each script."""
import datetime

from paths import config

_W = config()["window"]
START = _W["start"] if isinstance(_W["start"], datetime.date) else datetime.date.fromisoformat(str(_W["start"]))
END = _W["end"] if isinstance(_W["end"], datetime.date) else datetime.date.fromisoformat(str(_W["end"]))
SETTLE_DAYS = int(_W.get("settle_days", 14))


def months(start=START, end=END):
    """(year, month) for every month the window touches, in order."""
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        yield y, m
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)


MONTHS = [f"{y}-{m:02d}" for y, m in months()]                                  # "2025-01" ... "2026-11"
YEARS = sorted({mo[:4] for mo in MONTHS})                                       # "2025", "2026"
QUARTERS = [f"{y}-Q{q}" for y in YEARS for q in range(1, 5)]                     # every quarter of every year touched
LABEL = f"{START:%b %Y} to {END:%b %Y}"                                          # "Jan 2025 to Nov 2026", for messages


def in_window(date):
    """Is an ISO date (or a YYYY-MM month) inside the window?"""
    d = str(date)
    return START.isoformat()[:len(d)] <= d <= END.isoformat()
