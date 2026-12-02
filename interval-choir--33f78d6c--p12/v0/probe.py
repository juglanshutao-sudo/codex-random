"""Check strict UTC round trips on normal, missing, and repeated local times."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

for place, local, expected in [
    ("America/New_York", "2026-03-08T02:30", []),
    ("America/New_York", "2026-11-01T01:30", ["05:30", "06:30"]),
    ("Australia/Lord_Howe", "2026-04-05T01:45", ["14:45", "15:15"]),
    ("Asia/Kathmandu", "2026-11-01T12:00", ["06:15"]),
]:
    zone = ZoneInfo(place)
    wall = datetime.fromisoformat(local)
    actual = set()
    for fold in (0, 1):
        utc = wall.replace(tzinfo=zone, fold=fold).astimezone(timezone.utc)
        if utc.astimezone(zone).replace(tzinfo=None) == wall:
            actual.add(utc.strftime("%H:%M"))
    print(place, local, sorted(actual))
    assert sorted(actual) == expected
