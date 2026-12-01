"""Count actual civil-clock labels across London clock changes on a UTC axis."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from collections import Counter

london = ZoneInfo("Europe/London")
for date, expected in [("2023-03-26", [0, 0]), ("2023-10-29", [30, 30])]:
    origin = datetime.fromisoformat(date).replace(tzinfo=timezone.utc) - timedelta(hours=1)
    counts = Counter()
    for elapsed in range(240):
        local = (origin + timedelta(minutes=elapsed)).astimezone(london)
        if local.hour == 1 and 15 <= local.minute < 45:
            counts[local.fold] += 1
    assert [counts[0], counts[1]] == expected
    print(f"{date}: minutes in [01:15, 01:45) by fold = {expected}")
