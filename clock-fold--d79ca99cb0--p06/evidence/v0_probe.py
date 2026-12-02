"""Minute-by-minute oracle for one overnight shift spanning the autumn rollback."""
from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

zone = ZoneInfo("America/New_York")
utc = timezone.utc
# Hand-labelled UTC instants. A lasts four hours, B and C occupy the repeated hour.
origin = datetime(2024, 11, 3, 3, 30, tzinfo=utc)
clocks = {"A": (0, 240), "B": (90, 150), "C": (120, 135)}
days = {}
for minute in range(240):
    local = (origin + timedelta(minutes=minute)).astimezone(zone)
    counts = days.setdefault(local.date().isoformat(), Counter())
    n = sum(lo <= minute < hi for lo, hi in clocks.values())
    counts.update(worked=int(n > 0), logged=n, contested=int(n > 1), excess=max(n-1, 0))
expected = {
    "2024-11-02": {"worked": 30, "logged": 30, "contested": 0, "excess": 0},
    "2024-11-03": {"worked": 210, "logged": 285, "contested": 60, "excess": 75},
}
assert days == expected, days
for day, metrics in days.items():
    print(day, " ".join(f"{k}={v}" for k, v in metrics.items()))
