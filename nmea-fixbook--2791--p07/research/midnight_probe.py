"""Compare same-date and circular UTC matching at the year boundary (milliseconds)."""
from datetime import datetime, timedelta

anchor = datetime(2024, 12, 31, 23, 59, 59, 900000)
for gga in ("00:00:00.100", "23:59:59.750", "12:00:00.000"):
    same = datetime.combine(anchor.date(), datetime.strptime(gga, "%H:%M:%S.%f").time())
    options = [same + timedelta(days=day) for day in (-1, 0, 1)]
    nearest = min(options, key=lambda x: abs(x - anchor))
    print(gga, "same_day_ms", int((same-anchor).total_seconds()*1000),
          "nearest_utc", nearest.isoformat(timespec="milliseconds"),
          "accept_at_350ms", abs(nearest-anchor) <= timedelta(milliseconds=350))
